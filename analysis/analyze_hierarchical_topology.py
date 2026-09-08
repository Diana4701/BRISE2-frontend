#!/usr/bin/env python3
"""Analyze a BRISE Fixed-vs-Random initial-topology experiment report.

The branch parameter means a fixed initial connection count for Fixed and a
maximum random-initialization bound for Random. The Unity worker truncates
BRISE's proposed values to integers; both values are retained in the output.

Usage:
    python analysis/analyze_hierarchical_topology.py REPORT.yaml
    python analysis/analyze_hierarchical_topology.py REPORT.yaml --outdir analysis/output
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


MODE = "initialTopologyStrategy"
FITNESS = "fitness"
SEED = 42
BRANCHES = ["Fixed", "Random"]


def short_name(value: object) -> object:
    return value.rsplit(".", 1)[-1] if isinstance(value, str) else value


def load_configurations(path: Path) -> pd.DataFrame:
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
    unknown = sorted(set(data["mode"]) - set(BRANCHES))
    if unknown:
        raise ValueError(f"Unknown topology branches: {unknown}")

    data["proposed_topology_parameter"] = np.where(
        data["mode"].eq("Fixed"),
        data.get("fixedInitialConnectionCount"),
        data.get("randomMaximumConnectionCount"),
    ).astype(float)
    # This reproduces int(...) in worker.neuroevolution_hie_topology.
    data["effective_topology_parameter"] = data["proposed_topology_parameter"].astype(int)
    data["topology_parameter_meaning"] = np.where(
        data["mode"].eq("Fixed"), "fixed count", "random maximum bound"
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
        samples[index] = reducer(rng.choice(first, len(first), replace=True)) - reducer(
            rng.choice(second, len(second), replace=True)
        )
    low, high = np.quantile(samples, [0.025, 0.975])
    return observed, float(low), float(high)


def branch_comparison(data: pd.DataFrame, iterations: int) -> pd.DataFrame:
    fixed = data.loc[data["mode"] == "Fixed", FITNESS].to_numpy()
    random = data.loc[data["mode"] == "Random", FITNESS].to_numpy()
    if not len(fixed) or not len(random):
        raise ValueError("Both Fixed and Random configurations are required.")
    u_result = mannwhitneyu(fixed, random, alternative="two-sided")
    mean = bootstrap_difference(fixed, random, "mean", iterations)
    median = bootstrap_difference(fixed, random, "median", iterations)
    return pd.DataFrame(
        [
            {
                "contrast": "Fixed - Random mean",
                "estimate": mean[0],
                "ci_95_low": mean[1],
                "ci_95_high": mean[2],
                "p_value": np.nan,
            },
            {
                "contrast": "Fixed - Random median",
                "estimate": median[0],
                "ci_95_low": median[1],
                "ci_95_high": median[2],
                "p_value": np.nan,
            },
            {
                "contrast": "P(Fixed > Random), Mann-Whitney",
                "estimate": float(u_result.statistic / (len(fixed) * len(random))),
                "ci_95_low": np.nan,
                "ci_95_high": np.nan,
                "p_value": float(u_result.pvalue),
            },
        ]
    )


def parameter_trends(data: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for mode, subset in data.groupby("mode"):
        rho, p_value = spearmanr(subset["effective_topology_parameter"], subset[FITNESS])
        rows.append(
            {
                "mode": mode,
                "spearman_parameter_vs_fitness": rho,
                "p_value": p_value,
                "count": len(subset),
            }
        )
    return pd.DataFrame(rows)


def search_trends(data: pd.DataFrame) -> pd.DataFrame:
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


def adjusted_models(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    excluded = {
        FITNESS,
        MODE,
        "mode",
        "fixedInitialConnectionCount",
        "randomMaximumConnectionCount",
        "proposed_topology_parameter",
        "effective_topology_parameter",
        "topology_parameter_meaning",
        "unique_id",
        "search_index",
    }
    controls = [
        column
        for column in data.columns
        if column not in excluded and pd.api.types.is_numeric_dtype(data[column])
    ]
    numeric = ["effective_topology_parameter", *controls]
    model_data = data[[FITNESS, "mode", *numeric]].dropna()
    formula = f"{FITNESS} ~ C(mode)" + "".join(f" + {column}" for column in numeric)
    ols = smf.ols(formula, data=model_data).fit(cov_type="HC3")
    coefficient = "C(mode)[T.Random]"
    adjusted = pd.DataFrame(
        [
            {
                "term": coefficient,
                "estimate": ols.params[coefficient],
                "std_error_hc3": ols.bse[coefficient],
                "ci_95_low": ols.conf_int().loc[coefficient, 0],
                "ci_95_high": ols.conf_int().loc[coefficient, 1],
                "p_value": ols.pvalues[coefficient],
                "model_r_squared": ols.rsquared,
                "n": int(ols.nobs),
            }
        ]
    )

    features = ["mode", *numeric]
    preprocessor = ColumnTransformer(
        [("mode", OneHotEncoder(drop="if_binary", handle_unknown="ignore"), ["mode"])],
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
        "proposed_topology_parameter",
        "effective_topology_parameter",
        FITNESS,
    ]
    return data.nlargest(count, FITNESS)[columns].reset_index(drop=True)


def make_plots(data: pd.DataFrame, importance: pd.DataFrame, outdir: Path) -> list[str]:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        warnings.warn("matplotlib is unavailable; plots were skipped.", stacklevel=2)
        return []

    colors = {"Fixed": "#356f85", "Random": "#d18438"}
    files = []
    groups = [data.loc[data["mode"] == mode, FITNESS] for mode in BRANCHES]

    fig, ax = plt.subplots(figsize=(8, 5))
    parts = ax.violinplot(groups, positions=[1, 2], showmedians=True, showextrema=False)
    for body, mode in zip(parts["bodies"], BRANCHES):
        body.set_facecolor(colors[mode])
        body.set_alpha(0.65)
    rng = np.random.default_rng(SEED)
    for position, (mode, values) in enumerate(zip(BRANCHES, groups), start=1):
        ax.scatter(rng.normal(position, 0.035, len(values)), values, s=14, alpha=0.45, color=colors[mode])
    ax.set_xticks([1, 2], BRANCHES)
    ax.set_ylabel("Fitness (higher is better)")
    ax.set_title("Fitness by initial-topology strategy")
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    path = outdir / "branch_fitness_distribution.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    files.append(path.name)

    fig, ax = plt.subplots(figsize=(9, 5))
    for mode, subset in data.groupby("mode"):
        ax.scatter(
            subset["effective_topology_parameter"], subset[FITNESS],
            s=24, alpha=0.5, color=colors[mode], label=mode,
        )
        medians = subset.groupby("effective_topology_parameter")[FITNESS].median()
        ax.plot(medians.index, medians.values, color=colors[mode], linewidth=2)
    ax.set_xlabel("Effective fixed count / random maximum bound")
    ax.set_ylabel("Fitness")
    ax.set_title("Topology parameter versus fitness")
    ax.legend()
    ax.grid(alpha=0.2)
    fig.tight_layout()
    path = outdir / "topology_parameter_vs_fitness.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    files.append(path.name)

    fig, ax = plt.subplots(figsize=(10, 5))
    for mode, subset in data.groupby("mode"):
        ordered = subset.sort_values("search_index")
        ax.scatter(ordered["search_index"], ordered[FITNESS], s=18, alpha=0.45, color=colors[mode], label=mode)
        ax.plot(ordered["search_index"], ordered[FITNESS].rolling(15, min_periods=5).median(), color=colors[mode], linewidth=2)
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
    branch_summary: pd.DataFrame,
    parameter_summary: pd.DataFrame,
    comparison: pd.DataFrame,
    parameter_trend: pd.DataFrame,
    search_trend: pd.DataFrame,
    adjusted: pd.DataFrame,
    top: pd.DataFrame,
    plots: list[str],
    outdir: Path,
) -> None:
    fixed_median = branch_summary.loc["Fixed", "median"]
    random_median = branch_summary.loc["Random", "median"]
    probability = comparison.iloc[2]
    best = top.iloc[0]
    coefficient = adjusted.iloc[0]
    fractional = int((data["proposed_topology_parameter"] % 1 != 0).sum())
    lines = [
        "# Hierarchical Topology Analysis",
        "",
        f"Source: `{source}`  ",
        f"Measured configurations: **{len(data)}**. Fitness is treated as **higher is better**.",
        "",
        "## Main Insights",
        "",
        f"- Fixed has median fitness {fixed_median:.1f}; Random has median fitness {random_median:.1f}.",
        f"- The raw branch comparison gives P(Fixed > Random)={probability['estimate']:.3f} with a two-sided Mann-Whitney p={probability['p_value']:.4g}.",
        f"- The best configuration is {best['mode']} with effective topology parameter {int(best['effective_topology_parameter'])} and fitness {best[FITNESS]:.1f}.",
        f"- After linear adjustment for the topology parameter and other sampled numeric controls, Random's coefficient relative to Fixed is {coefficient['estimate']:.1f} (95% CI {coefficient['ci_95_low']:.1f} to {coefficient['ci_95_high']:.1f}, p={coefficient['p_value']:.4g}).",
        f"- {fractional} proposed branch values were fractional and were truncated by the worker before Unity execution. Analyses involving the topology parameter use that effective integer.",
        "- For Random, the topology parameter is a maximum initialization bound, not the realized number of initial connections for each network.",
        "- This was an adaptive optimization, not a randomized controlled comparison. Results are associational and jointly confounded by the other tuned parameters and evaluation order.",
        "",
        "## Branch Summary",
        "",
        markdown_table(branch_summary.reset_index()),
        "",
        "## Raw Branch Comparison",
        "",
        markdown_table(comparison),
        "",
        "## Effective Parameter Summary",
        "",
        markdown_table(parameter_summary.reset_index()),
        "",
        "## Parameter Trends",
        "",
        markdown_table(parameter_trend),
        "",
        "## Best Configurations",
        "",
        markdown_table(top),
        "",
        "## Search-Order Check",
        "",
        markdown_table(search_trend),
        "",
        "## Adjusted Strategy Model",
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
            "- Fixed count and Random maximum bound are related configuration parameters, but they do not describe identical network distributions.",
            "- The report does not record each randomly initialized network's realized connection count.",
            "- BRISE selected later configurations based on earlier results, so observations are not an independent random sample.",
            "- Each configuration has one recorded task; within-configuration stochastic uncertainty cannot be estimated.",
            "- Confidence intervals and p-values describe this search sample and do not establish a causal topology-strategy effect.",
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
    outdir = args.outdir or Path(__file__).with_name(f"topology_analysis_{source.stem}")
    outdir.mkdir(parents=True, exist_ok=True)

    data = load_configurations(source)
    branch_summary = summarize(data.groupby("mode"))
    parameter_summary = summarize(data.groupby(["mode", "effective_topology_parameter"]))
    comparison = branch_comparison(data, args.bootstrap)
    parameter_trend = parameter_trends(data)
    search_trend = search_trends(data)
    adjusted, importance = adjusted_models(data)
    top = top_configurations(data)

    data.to_csv(outdir / "configurations.csv", index=False)
    branch_summary.to_csv(outdir / "branch_summary.csv")
    parameter_summary.to_csv(outdir / "topology_parameter_summary.csv")
    comparison.to_csv(outdir / "branch_comparison.csv", index=False)
    parameter_trend.to_csv(outdir / "topology_parameter_trends.csv", index=False)
    search_trend.to_csv(outdir / "search_order_trends.csv", index=False)
    adjusted.to_csv(outdir / "adjusted_strategy_model.csv", index=False)
    importance.to_csv(outdir / "adjusted_parameter_importance.csv", index=False)
    top.to_csv(outdir / "top_configurations.csv", index=False)
    plots = make_plots(data, importance, outdir)
    write_report(
        source, data, branch_summary, parameter_summary, comparison,
        parameter_trend, search_trend, adjusted, top, plots, outdir,
    )
    print(f"Analyzed {len(data)} measured configurations.")
    print(f"Outputs: {outdir.resolve()}")
    print(f"Summary: {(outdir / 'analysis_report.md').resolve()}")


if __name__ == "__main__":
    main()
