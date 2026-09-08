#!/usr/bin/env python3
"""Analyze a BRISE Shared-vs-Separate activation hierarchy report.

The script reads BRISE's YAML result directly and writes reproducible CSV
tables, a Markdown report, and (when matplotlib is installed) PNG plots.

Usage:
    python analysis/analyze_hierarchical_activation.py REPORT.yaml
    python analysis/analyze_hierarchical_activation.py REPORT.yaml --outdir analysis/output
"""

from __future__ import annotations

import argparse
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import r2_score
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import statsmodels.formula.api as smf
import yaml


MODE = "controllerActivationMode"
FITNESS = "fitness"
SEED = 42


def short_name(value: object) -> object:
    """Strip BRISE's qualified enum path from a value."""
    return value.rsplit(".", 1)[-1] if isinstance(value, str) else value


def load_configurations(path: Path) -> pd.DataFrame:
    with path.open(encoding="utf-8") as stream:
        report = yaml.safe_load(stream)

    configurations = report.get("Evaluated Configurations", [])
    rows: list[dict[str, object]] = []
    for search_index, configuration in enumerate(configurations, start=1):
        status = configuration.get("status", {})
        if not status.get("measured", False):
            continue
        row = dict(configuration.get("_parameters", {}))
        row.update(configuration.get("_results", {}))
        row["search_index"] = search_index
        row["unique_id"] = configuration.get("unique_id")
        rows.append(row)

    data = pd.DataFrame(rows)
    if data.empty:
        raise ValueError("No measured configurations found in 'Evaluated Configurations'.")
    if MODE not in data or FITNESS not in data:
        raise ValueError(f"Report must contain {MODE!r} and {FITNESS!r}.")

    for column in data.select_dtypes(include=["object", "str"]):
        if column != "unique_id":
            data[column] = data[column].map(short_name)
    data["mode"] = data[MODE].astype(str)
    data["hidden_activation"] = np.where(
        data["mode"].eq("Shared"),
        data.get("sharedControllerActivation"),
        data.get("separateHiddenActivation"),
    )
    data["output_activation"] = np.where(
        data["mode"].eq("Shared"),
        data.get("sharedControllerActivation"),
        data.get("separateOutputActivation"),
    )
    data["activation_pair"] = (
        data["hidden_activation"].astype(str) + " / " + data["output_activation"].astype(str)
    )
    return data


def summarize(grouped: pd.core.groupby.generic.DataFrameGroupBy) -> pd.DataFrame:
    return grouped[FITNESS].agg(
        count="count",
        mean="mean",
        median="median",
        std="std",
        minimum="min",
        maximum="max",
    ).sort_values("median", ascending=False)


def bootstrap_difference(
    first: np.ndarray, second: np.ndarray, statistic: str, iterations: int
) -> tuple[float, float, float]:
    rng = np.random.default_rng(SEED)
    reducer = np.mean if statistic == "mean" else np.median
    observed = float(reducer(first) - reducer(second))
    samples = np.empty(iterations)
    for index in range(iterations):
        left = rng.choice(first, len(first), replace=True)
        right = rng.choice(second, len(second), replace=True)
        samples[index] = reducer(left) - reducer(right)
    low, high = np.quantile(samples, [0.025, 0.975])
    return observed, float(low), float(high)


def branch_comparison(data: pd.DataFrame, bootstrap_iterations: int) -> pd.DataFrame:
    separate = data.loc[data["mode"] == "Separate", FITNESS].to_numpy()
    shared = data.loc[data["mode"] == "Shared", FITNESS].to_numpy()
    if not len(separate) or not len(shared):
        raise ValueError("Both Shared and Separate configurations are required.")

    u_result = mannwhitneyu(separate, shared, alternative="two-sided")
    probability = float(u_result.statistic / (len(separate) * len(shared)))
    mean = bootstrap_difference(separate, shared, "mean", bootstrap_iterations)
    median = bootstrap_difference(separate, shared, "median", bootstrap_iterations)
    return pd.DataFrame(
        [
            {
                "contrast": "Separate - Shared mean",
                "estimate": mean[0],
                "ci_95_low": mean[1],
                "ci_95_high": mean[2],
                "p_value": np.nan,
            },
            {
                "contrast": "Separate - Shared median",
                "estimate": median[0],
                "ci_95_low": median[1],
                "ci_95_high": median[2],
                "p_value": np.nan,
            },
            {
                "contrast": "P(Separate > Shared), Mann-Whitney",
                "estimate": probability,
                "ci_95_low": np.nan,
                "ci_95_high": np.nan,
                "p_value": float(u_result.pvalue),
            },
        ]
    )


def adjusted_models(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    excluded = {
        FITNESS,
        MODE,
        "mode",
        "sharedControllerActivation",
        "separateHiddenActivation",
        "separateOutputActivation",
        "hidden_activation",
        "output_activation",
        "activation_pair",
        "unique_id",
        "search_index",
    }
    numeric = [
        column
        for column in data.columns
        if column not in excluded and pd.api.types.is_numeric_dtype(data[column])
    ]
    model_data = data[[FITNESS, "mode", *numeric]].dropna()
    formula = f"{FITNESS} ~ C(mode)" + "".join(f" + {column}" for column in numeric)
    ols = smf.ols(formula, data=model_data).fit(cov_type="HC3")
    coefficient = "C(mode)[T.Shared]"
    adjusted = pd.DataFrame(
        [
            {
                "term": coefficient,
                "estimate": ols.params.get(coefficient, np.nan),
                "std_error_hc3": ols.bse.get(coefficient, np.nan),
                "ci_95_low": ols.conf_int().loc[coefficient, 0],
                "ci_95_high": ols.conf_int().loc[coefficient, 1],
                "p_value": ols.pvalues.get(coefficient, np.nan),
                "model_r_squared": ols.rsquared,
                "n": int(ols.nobs),
            }
        ]
    )

    features = ["mode", *numeric]
    categorical = ["mode"]
    preprocessor = ColumnTransformer(
        [("mode", OneHotEncoder(drop="if_binary", handle_unknown="ignore"), categorical)],
        remainder=StandardScaler(),
    )
    forest = RandomForestRegressor(
        n_estimators=500, min_samples_leaf=3, random_state=SEED, n_jobs=-1
    )
    pipeline = make_pipeline(preprocessor, forest)
    folds = KFold(n_splits=5, shuffle=True, random_state=SEED)
    predictions = cross_val_predict(pipeline, model_data[features], model_data[FITNESS], cv=folds)
    cv_r2 = r2_score(model_data[FITNESS], predictions)
    pipeline.fit(model_data[features], model_data[FITNESS])
    importance = permutation_importance(
        pipeline,
        model_data[features],
        model_data[FITNESS],
        n_repeats=30,
        random_state=SEED,
        n_jobs=-1,
    )
    importance_table = pd.DataFrame(
        {
            "feature": features,
            "permutation_importance_mean": importance.importances_mean,
            "permutation_importance_std": importance.importances_std,
            "random_forest_cv_r_squared": cv_r2,
        }
    ).sort_values("permutation_importance_mean", ascending=False)
    return adjusted, importance_table


def top_configurations(data: pd.DataFrame, count: int = 10) -> pd.DataFrame:
    columns = [
        "search_index",
        "mode",
        "hidden_activation",
        "output_activation",
        FITNESS,
    ]
    return data.nlargest(count, FITNESS)[columns].reset_index(drop=True)


def search_trend(data: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for mode, subset in data.groupby("mode"):
        rho, p_value = spearmanr(subset["search_index"], subset[FITNESS])
        rows.append(
            {
                "mode": mode,
                "spearman_search_index_vs_fitness": rho,
                "p_value": p_value,
                "count": len(subset),
            }
        )
    return pd.DataFrame(rows)


def make_plots(data: pd.DataFrame, importance: pd.DataFrame, outdir: Path) -> list[str]:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        warnings.warn(
            "matplotlib is not installed; CSV and Markdown outputs were created, "
            "but plots were skipped. Install it with: conda install -c conda-forge matplotlib",
            stacklevel=2,
        )
        return []

    colors = {"Shared": "#3b82a0", "Separate": "#d17b33"}
    files = []

    fig, ax = plt.subplots(figsize=(8, 5))
    groups = [data.loc[data["mode"] == mode, FITNESS] for mode in ["Shared", "Separate"]]
    parts = ax.violinplot(groups, positions=[1, 2], showmedians=True, showextrema=False)
    for body, mode in zip(parts["bodies"], ["Shared", "Separate"]):
        body.set_facecolor(colors[mode])
        body.set_alpha(0.65)
    rng = np.random.default_rng(SEED)
    for position, (mode, values) in enumerate(zip(["Shared", "Separate"], groups), start=1):
        ax.scatter(rng.normal(position, 0.035, len(values)), values, s=14, alpha=0.45, color=colors[mode])
    ax.set_xticks([1, 2], ["Shared", "Separate"])
    ax.set_ylabel("Fitness (higher is better)")
    ax.set_title("Fitness by activation hierarchy branch")
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    path = outdir / "branch_fitness_distribution.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    files.append(path.name)

    pairs = summarize(data.groupby("activation_pair")).head(20).sort_values("median")
    fig, ax = plt.subplots(figsize=(9, max(5, 0.3 * len(pairs))))
    ax.barh(pairs.index, pairs["median"], color="#66788a")
    ax.set_xlabel("Median fitness")
    ax.set_title("Top activation pairs by median fitness (up to 20)")
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    path = outdir / "activation_pair_medians.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    files.append(path.name)

    fig, ax = plt.subplots(figsize=(10, 5))
    for mode, subset in data.groupby("mode"):
        ordered = subset.sort_values("search_index")
        ax.scatter(ordered["search_index"], ordered[FITNESS], s=18, alpha=0.5, label=mode, color=colors[mode])
        ax.plot(
            ordered["search_index"],
            ordered[FITNESS].rolling(15, min_periods=5).median(),
            color=colors[mode],
            linewidth=2,
        )
    ax.set_xlabel("Evaluation order")
    ax.set_ylabel("Fitness")
    ax.set_title("Fitness over adaptive search order")
    ax.legend()
    ax.grid(alpha=0.2)
    fig.tight_layout()
    path = outdir / "fitness_over_search.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    files.append(path.name)

    shown = importance.head(12).sort_values("permutation_importance_mean")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(shown["feature"], shown["permutation_importance_mean"], color="#486b7a")
    ax.set_xlabel("Training-set permutation importance")
    ax.set_title("Adjusted random-forest feature importance")
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    path = outdir / "adjusted_parameter_importance.png"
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
    data: pd.DataFrame,
    mode_summary: pd.DataFrame,
    activation_summary: pd.DataFrame,
    comparison: pd.DataFrame,
    adjusted: pd.DataFrame,
    top: pd.DataFrame,
    trends: pd.DataFrame,
    plots: list[str],
    outdir: Path,
) -> None:
    separate_median = mode_summary.loc["Separate", "median"]
    shared_median = mode_summary.loc["Shared", "median"]
    best = top.iloc[0]
    probability = comparison.iloc[2]
    coefficient = adjusted.iloc[0]
    significant = probability["p_value"] < 0.05
    lines = [
        "# Hierarchical Activation Analysis",
        "",
        f"Source: `{source}`  ",
        f"Measured configurations: **{len(data)}**. Fitness is treated as **higher is better**.",
        "",
        "## Main Insights",
        "",
        f"- Separate has the higher typical fitness: median {separate_median:.1f} versus {shared_median:.1f} for Shared.",
        f"- The raw branch difference is {'statistically detectable' if significant else 'not statistically detectable'} by a two-sided Mann-Whitney test (p={probability['p_value']:.4g}); estimated P(Separate > Shared)={probability['estimate']:.3f}.",
        f"- The best individual is {best['mode']} {best['hidden_activation']} / {best['output_activation']} with fitness {best[FITNESS]:.1f}.",
        f"- After linear adjustment for the other sampled numeric parameters, Shared's coefficient relative to Separate is {coefficient['estimate']:.1f} (95% CI {coefficient['ci_95_low']:.1f} to {coefficient['ci_95_high']:.1f}, p={coefficient['p_value']:.4g}).",
        "- This is an adaptively sampled optimization report, not a randomized controlled experiment. Branch frequencies, activation choices, numeric parameters, and evaluation order are confounded; adjusted models are sensitivity analyses, not causal estimates.",
        "",
        "## Branch Summary",
        "",
        markdown_table(mode_summary.reset_index()),
        "",
        "## Raw Branch Comparison",
        "",
        markdown_table(comparison),
        "",
        "## Activation Summary",
        "",
        markdown_table(activation_summary.reset_index().head(30)),
        "",
        "## Best Configurations",
        "",
        markdown_table(top),
        "",
        "## Search-Order Check",
        "",
        markdown_table(trends),
        "",
        "## Adjusted Mode Model",
        "",
        markdown_table(adjusted),
        "",
    ]
    if plots:
        lines.extend(["## Plots", ""] + [f"![{name}]({name})" for name in plots] + [""])
    lines.extend(
        [
            "## Interpretation Limits",
            "",
            "- Multiple configurations share neither identical numeric controls nor identical activation options across branches.",
            "- BRISE selected later configurations using results from earlier ones, violating independent random-sample assumptions.",
            "- Each configuration has one recorded task, so within-configuration stochastic uncertainty cannot be estimated.",
            "- P-values and confidence intervals describe this observed search sample and should not be read as proof that hierarchy alone caused the difference.",
            "",
        ]
    )
    (outdir / "analysis_report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="BRISE YAML result report")
    parser.add_argument("--outdir", type=Path, help="output directory")
    parser.add_argument("--bootstrap", type=int, default=20_000, help="bootstrap resamples")
    args = parser.parse_args()
    source = args.report.expanduser().resolve()
    outdir = args.outdir or Path(__file__).with_name(f"activation_analysis_{source.stem}")
    outdir.mkdir(parents=True, exist_ok=True)

    data = load_configurations(source)
    mode_summary = summarize(data.groupby("mode"))
    activation_summary = summarize(data.groupby(["mode", "hidden_activation", "output_activation"]))
    comparison = branch_comparison(data, args.bootstrap)
    adjusted, importance = adjusted_models(data)
    top = top_configurations(data)
    trends = search_trend(data)

    data.to_csv(outdir / "configurations.csv", index=False)
    mode_summary.to_csv(outdir / "branch_summary.csv")
    activation_summary.to_csv(outdir / "activation_summary.csv")
    comparison.to_csv(outdir / "branch_comparison.csv", index=False)
    adjusted.to_csv(outdir / "adjusted_mode_model.csv", index=False)
    importance.to_csv(outdir / "adjusted_parameter_importance.csv", index=False)
    top.to_csv(outdir / "top_configurations.csv", index=False)
    trends.to_csv(outdir / "search_order_trends.csv", index=False)
    plots = make_plots(data, importance, outdir)
    write_report(
        source,
        data,
        mode_summary,
        activation_summary,
        comparison,
        adjusted,
        top,
        trends,
        plots,
        outdir,
    )
    print(f"Analyzed {len(data)} measured configurations.")
    print(f"Outputs: {outdir.resolve()}")
    print(f"Summary: {(outdir / 'analysis_report.md').resolve()}")


if __name__ == "__main__":
    main()
