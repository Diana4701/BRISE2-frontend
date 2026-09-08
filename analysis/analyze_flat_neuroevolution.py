#!/usr/bin/env python3
"""Analyze a completed flat BRISE neuroevolution YAML report.

Writes normalized configurations, descriptive and inferential tables,
cross-validated parameter importance, convergence diagnostics, a Markdown
summary, and plots.

Usage:
    python analysis/analyze_flat_neuroevolution.py REPORT.yaml
    python analysis/analyze_flat_neuroevolution.py REPORT.yaml --outdir analysis/output
"""

from __future__ import annotations

import argparse
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import r2_score
from sklearn.model_selection import KFold, cross_val_predict
import statsmodels.api as sm
import yaml


FITNESS = "fitness"
SEED = 42


def load_report(path: Path) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    with path.open(encoding="utf-8") as stream:
        report = yaml.safe_load(stream)

    rows: list[dict[str, object]] = []
    for search_index, configuration in enumerate(
        report.get("Evaluated Configurations", []), start=1
    ):
        if not configuration.get("status", {}).get("measured", False):
            continue
        row = dict(configuration.get("_parameters", {}))
        row.update(configuration.get("_results", {}))
        row["search_index"] = search_index
        row["unique_id"] = configuration.get("unique_id")
        prediction_info = configuration.get("prediction_info") or {}
        row["model_guided"] = any(bool(value.get("Model")) for value in prediction_info.values())
        row["configuration_type"] = configuration.get("type")
        row["failed_tasks"] = configuration.get("number_of_failed_tasks", 0)
        rows.append(row)

    data = pd.DataFrame(rows)
    if data.empty:
        raise ValueError("No measured configurations found in 'Evaluated Configurations'.")
    if FITNESS not in data:
        raise ValueError("Report contains no fitness objective.")

    best = report.get("Best found Configuration", {})
    generations = pd.DataFrame(best.get("parameter_control_info", {}).get("generations", []))
    return report, data, generations


def parameter_columns(data: pd.DataFrame) -> list[str]:
    excluded = {
        FITNESS,
        "search_index",
        "unique_id",
        "model_guided",
        "configuration_type",
        "failed_tasks",
    }
    return [
        column
        for column in data.columns
        if column not in excluded and pd.api.types.is_numeric_dtype(data[column])
    ]


def fitness_summary(data: pd.DataFrame) -> pd.DataFrame:
    values = data[FITNESS]
    return pd.DataFrame(
        [
            {
                "count": len(values),
                "mean": values.mean(),
                "median": values.median(),
                "std": values.std(),
                "minimum": values.min(),
                "q25": values.quantile(0.25),
                "q75": values.quantile(0.75),
                "maximum": values.max(),
            }
        ]
    )


def parameter_statistics(data: pd.DataFrame, parameters: list[str]) -> pd.DataFrame:
    threshold = data[FITNESS].quantile(0.9)
    top = data[data[FITNESS] >= threshold]
    rows = []
    for parameter in parameters:
        rho, p_value = spearmanr(data[parameter], data[FITNESS])
        rows.append(
            {
                "parameter": parameter,
                "minimum": data[parameter].min(),
                "maximum": data[parameter].max(),
                "median_all": data[parameter].median(),
                "median_top_10_percent": top[parameter].median(),
                "top10_minus_all_median": top[parameter].median() - data[parameter].median(),
                "spearman_rho": rho,
                "spearman_p_value": p_value,
            }
        )
    return pd.DataFrame(rows).sort_values("spearman_rho", key=abs, ascending=False)


def standardized_regression(data: pd.DataFrame, parameters: list[str]) -> pd.DataFrame:
    x = data[parameters].astype(float)
    x = (x - x.mean()) / x.std(ddof=0)
    y = (data[FITNESS] - data[FITNESS].mean()) / data[FITNESS].std(ddof=0)
    model = sm.OLS(y, sm.add_constant(x)).fit(cov_type="HC3")
    confidence = model.conf_int()
    rows = []
    for parameter in parameters:
        rows.append(
            {
                "parameter": parameter,
                "standardized_coefficient": model.params[parameter],
                "std_error_hc3": model.bse[parameter],
                "ci_95_low": confidence.loc[parameter, 0],
                "ci_95_high": confidence.loc[parameter, 1],
                "p_value": model.pvalues[parameter],
                "model_r_squared": model.rsquared,
            }
        )
    return pd.DataFrame(rows).sort_values(
        "standardized_coefficient", key=abs, ascending=False
    )


def random_forest_importance(
    data: pd.DataFrame, parameters: list[str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    x = data[parameters]
    y = data[FITNESS]
    folds = KFold(n_splits=5, shuffle=True, random_state=SEED)
    model = RandomForestRegressor(
        n_estimators=750,
        min_samples_leaf=3,
        random_state=SEED,
        n_jobs=-1,
    )
    predictions = cross_val_predict(model, x, y, cv=folds, n_jobs=-1)
    cv_r2 = r2_score(y, predictions)
    model.fit(x, y)
    importance = permutation_importance(
        model, x, y, n_repeats=40, random_state=SEED, n_jobs=-1
    )
    table = pd.DataFrame(
        {
            "parameter": parameters,
            "permutation_importance_mean": importance.importances_mean,
            "permutation_importance_std": importance.importances_std,
            "random_forest_cv_r_squared": cv_r2,
        }
    ).sort_values("permutation_importance_mean", ascending=False)
    predictions_table = pd.DataFrame(
        {
            "search_index": data["search_index"],
            "observed_fitness": y,
            "cross_validated_prediction": predictions,
            "residual": y - predictions,
        }
    )
    return table, predictions_table


def search_diagnostics(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rho, p_value = spearmanr(data["search_index"], data[FITNESS])
    first_half = data.iloc[: len(data) // 2][FITNESS]
    second_half = data.iloc[len(data) // 2 :][FITNESS]
    summary = pd.DataFrame(
        [
            {
                "spearman_search_index_vs_fitness": rho,
                "p_value": p_value,
                "first_half_median": first_half.median(),
                "second_half_median": second_half.median(),
                "second_minus_first_median": second_half.median() - first_half.median(),
                "best_first_half": first_half.max(),
                "best_second_half": second_half.max(),
                "model_guided_count": int(data["model_guided"].sum()),
                "sampled_count": int((~data["model_guided"]).sum()),
            }
        ]
    )
    source = data.groupby("model_guided")[FITNESS].agg(
        count="count", mean="mean", median="median", std="std", maximum="max"
    )
    source.index = source.index.map({False: "sampled/fallback", True: "model-guided"})
    source.index.name = "proposal_source"
    return summary, source


def top_configurations(data: pd.DataFrame, parameters: list[str], count: int = 10) -> pd.DataFrame:
    return data.nlargest(count, FITNESS)[
        ["search_index", "model_guided", FITNESS, *parameters]
    ].reset_index(drop=True)


def boundary_usage(data: pd.DataFrame, parameters: list[str]) -> pd.DataFrame:
    rows = []
    tolerance = 1e-9
    for parameter in parameters:
        low = data[parameter].min()
        high = data[parameter].max()
        top = data.nlargest(max(1, int(np.ceil(len(data) * 0.1))), FITNESS)
        rows.append(
            {
                "parameter": parameter,
                "observed_minimum": low,
                "observed_maximum": high,
                "top10_at_observed_minimum": int(np.isclose(top[parameter], low, atol=tolerance).sum()),
                "top10_at_observed_maximum": int(np.isclose(top[parameter], high, atol=tolerance).sum()),
            }
        )
    return pd.DataFrame(rows)


def make_plots(
    data: pd.DataFrame,
    parameters: list[str],
    statistics: pd.DataFrame,
    importance: pd.DataFrame,
    generations: pd.DataFrame,
    outdir: Path,
) -> list[str]:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        warnings.warn("matplotlib is unavailable; plots were skipped.", stacklevel=2)
        return []

    files = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    axes[0].hist(data[FITNESS], bins=24, color="#47788a", edgecolor="white")
    axes[0].axvline(data[FITNESS].median(), color="#c86b31", linestyle="--", label="median")
    axes[0].set_xlabel("Fitness")
    axes[0].set_ylabel("Configurations")
    axes[0].set_title("Fitness distribution")
    axes[0].legend()
    axes[1].scatter(data["search_index"], data[FITNESS], s=18, alpha=0.45, color="#47788a")
    axes[1].plot(
        data["search_index"], data[FITNESS].rolling(20, min_periods=5).median(),
        color="#c86b31", linewidth=2, label="rolling median",
    )
    axes[1].plot(data["search_index"], data[FITNESS].cummax(), color="#34495e", linewidth=1.5, label="best so far")
    axes[1].set_xlabel("Evaluation order")
    axes[1].set_ylabel("Fitness")
    axes[1].set_title("Adaptive-search convergence")
    axes[1].legend()
    axes[1].grid(alpha=0.2)
    fig.tight_layout()
    path = outdir / "fitness_distribution_and_convergence.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    files.append(path.name)

    columns = 3
    rows = int(np.ceil(len(parameters) / columns))
    fig, axes = plt.subplots(rows, columns, figsize=(14, 3.6 * rows))
    axes = np.asarray(axes).reshape(-1)
    for ax, parameter in zip(axes, parameters):
        ax.scatter(data[parameter], data[FITNESS], s=16, alpha=0.4, color="#47788a")
        order = np.argsort(data[parameter].to_numpy())
        x = data[parameter].to_numpy()[order]
        y = data[FITNESS].to_numpy()[order]
        if len(x) >= 20:
            window = max(10, len(x) // 10)
            smooth = pd.Series(y).rolling(window, center=True, min_periods=5).median()
            ax.plot(x, smooth, color="#c86b31", linewidth=2)
        rho = statistics.set_index("parameter").loc[parameter, "spearman_rho"]
        ax.set_title(f"{parameter}\nSpearman rho={rho:+.2f}")
        ax.set_xlabel(parameter)
        ax.set_ylabel("Fitness")
        ax.grid(alpha=0.15)
    for ax in axes[len(parameters):]:
        ax.axis("off")
    fig.tight_layout()
    path = outdir / "parameter_relationships.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    files.append(path.name)

    shown = importance.sort_values("permutation_importance_mean")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(shown["parameter"], shown["permutation_importance_mean"], color="#486b7a")
    ax.set_xlabel("Training-set permutation importance")
    ax.set_title("Random-forest parameter importance")
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    path = outdir / "parameter_importance.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    files.append(path.name)

    if not generations.empty:
        fig, axes = plt.subplots(2, 2, figsize=(11, 7))
        metrics = [
            ("successRate", "Success rate"),
            ("medianStepsToGoal", "Median steps to goal"),
            ("meanPathEfficiency", "Mean path efficiency"),
            ("top10MeanFitness", "Top-10% mean fitness"),
        ]
        for ax, (metric, label) in zip(axes.reshape(-1), metrics):
            if metric in generations:
                ax.plot(generations["generation"], generations[metric], marker="o", markersize=3, color="#47788a")
            ax.set_xlabel("Generation")
            ax.set_ylabel(label)
            ax.grid(alpha=0.2)
        fig.suptitle("Best configuration learning dynamics")
        fig.tight_layout()
        path = outdir / "best_configuration_generations.png"
        fig.savefig(path, dpi=180)
        plt.close(fig)
        files.append(path.name)
    return files


def markdown_table(frame: pd.DataFrame, digits: int = 4) -> str:
    printable = frame.copy()
    for column in printable.select_dtypes(include=np.number):
        printable[column] = printable[column].map(
            lambda value: "" if pd.isna(value) else f"{value:.{digits}f}"
        )
    headers = [str(column) for column in printable.columns]
    rows = [[str(value) for value in row] for row in printable.itertuples(index=False, name=None)]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return "\n".join(lines)


def write_report(
    source: Path,
    report: dict,
    data: pd.DataFrame,
    summary: pd.DataFrame,
    statistics: pd.DataFrame,
    regression: pd.DataFrame,
    importance: pd.DataFrame,
    search: pd.DataFrame,
    source_summary: pd.DataFrame,
    top: pd.DataFrame,
    boundaries: pd.DataFrame,
    generations: pd.DataFrame,
    plots: list[str],
    outdir: Path,
) -> None:
    best = top.iloc[0]
    best_record = report["Best found Configuration"]
    diagnostics = best_record.get("parameter_control_info", {})
    strongest = importance.iloc[0]
    trend = search.iloc[0]
    lines = [
        "# Flat Neuroevolution Analysis",
        "",
        f"Source: `{source}`  ",
        f"Measured configurations: **{len(data)}**. Fitness is treated as **higher is better**.",
        "",
        "## Main Insights",
        "",
        f"- Fitness ranged from {summary.iloc[0]['minimum']:.1f} to {summary.iloc[0]['maximum']:.1f}, with median {summary.iloc[0]['median']:.1f}.",
        f"- The best configuration appeared at evaluation {int(best['search_index'])} with fitness {best[FITNESS]:.1f}.",
        f"- The most important random-forest feature was `{strongest['parameter']}` (permutation importance {strongest['permutation_importance_mean']:.3f}); 5-fold cross-validated R-squared was {strongest['random_forest_cv_r_squared']:.3f}.",
        f"- Fitness versus evaluation order had Spearman rho={trend['spearman_search_index_vs_fitness']:+.3f} (p={trend['p_value']:.4g}); the second-half median changed by {trend['second_minus_first_median']:+.1f}.",
        f"- BRISE produced {int(trend['model_guided_count'])} model-guided and {int(trend['sampled_count'])} sampled/fallback configurations.",
        "- Parameter associations and importance describe this adaptive search sample; they are not isolated causal effects because parameters changed jointly and later proposals depended on earlier outcomes.",
        "",
        "## Fitness Summary",
        "",
        markdown_table(summary),
        "",
        "## Parameter Associations",
        "",
        markdown_table(statistics),
        "",
        "## Standardized Robust Regression",
        "",
        markdown_table(regression),
        "",
        "## Random-Forest Importance",
        "",
        markdown_table(importance),
        "",
        "## Search Diagnostics",
        "",
        markdown_table(search),
        "",
        markdown_table(source_summary.reset_index()),
        "",
        "## Best Configurations",
        "",
        markdown_table(top),
        "",
        "## Top-Decile Boundary Usage",
        "",
        "Counts indicate how many of the top 20 configurations used an observed search boundary.",
        "",
        markdown_table(boundaries),
        "",
        "## Best-Run Diagnostics",
        "",
        f"- Final success rate: {diagnostics.get('finalSuccessRate', float('nan')):.4f}",
        f"- Final median steps to goal: {diagnostics.get('finalMedianStepsToGoal', float('nan')):.1f}",
        f"- Final median time efficiency: {diagnostics.get('finalMedianTimeEfficiency', float('nan')):.4f}",
        f"- Final mean path efficiency: {diagnostics.get('finalMeanPathEfficiency', float('nan')):.4f}",
        f"- First goal generation: {diagnostics.get('firstGoalGeneration', 'not recorded')}",
        f"- Recorded generations: {len(generations)}",
        "",
    ]
    if plots:
        lines.extend(["## Plots", ""] + [f"![{name}]({name})" for name in plots] + [""])
    lines.extend(
        [
            "## Interpretation Limits",
            "",
            "- BRISE adaptively selected later configurations using earlier fitness results, so observations are not independent random samples.",
            "- Each configuration has one recorded Unity task, so stochastic robustness across independent seeds cannot be estimated.",
            "- Spearman correlations are marginal associations and can differ from multivariable or nonlinear model results.",
            "- Random-forest permutation importance is computed after fitting all observed data; its cross-validated R-squared is reported separately as a generalization check.",
            "- Only the current best configuration retains detailed generation diagnostics in the BRISE report.",
            "",
        ]
    )
    (outdir / "analysis_report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="BRISE YAML result report")
    parser.add_argument("--outdir", type=Path, help="output directory")
    args = parser.parse_args()
    source = args.report.expanduser().resolve()
    outdir = args.outdir or Path(__file__).with_name(f"flat_analysis_{source.stem}")
    outdir.mkdir(parents=True, exist_ok=True)

    report, data, generations = load_report(source)
    parameters = parameter_columns(data)
    summary = fitness_summary(data)
    statistics = parameter_statistics(data, parameters)
    regression = standardized_regression(data, parameters)
    importance, predictions = random_forest_importance(data, parameters)
    search, source_summary = search_diagnostics(data)
    top = top_configurations(data, parameters)
    boundaries = boundary_usage(data, parameters)

    data.to_csv(outdir / "configurations.csv", index=False)
    summary.to_csv(outdir / "fitness_summary.csv", index=False)
    statistics.to_csv(outdir / "parameter_statistics.csv", index=False)
    regression.to_csv(outdir / "standardized_regression.csv", index=False)
    importance.to_csv(outdir / "parameter_importance.csv", index=False)
    predictions.to_csv(outdir / "cross_validated_predictions.csv", index=False)
    search.to_csv(outdir / "search_diagnostics.csv", index=False)
    source_summary.to_csv(outdir / "proposal_source_summary.csv")
    top.to_csv(outdir / "top_configurations.csv", index=False)
    boundaries.to_csv(outdir / "boundary_usage.csv", index=False)
    if not generations.empty:
        generations.to_csv(outdir / "best_configuration_generations.csv", index=False)
    plots = make_plots(data, parameters, statistics, importance, generations, outdir)
    write_report(
        source, report, data, summary, statistics, regression, importance,
        search, source_summary, top, boundaries, generations, plots, outdir,
    )
    print(f"Analyzed {len(data)} measured configurations.")
    print(f"Outputs: {outdir.resolve()}")
    print(f"Summary: {(outdir / 'analysis_report.md').resolve()}")


if __name__ == "__main__":
    main()
