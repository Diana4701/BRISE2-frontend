"""
Offline analysis of BRISE neuroevolution experiment results.

Parses experiment_output.txt, extracts configurations and fitness values,
and performs parameter importance analysis using Random Forest feature
importances and Spearman rank correlations.

Usage:
    python analyze_experiment.py [path_to_experiment_output.txt]
    (defaults to ../experiment_output.txt)
"""

import re
import ast
import sys
import os
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import partial_dependence
from sklearn.preprocessing import LabelEncoder
import matplotlib

matplotlib.use("Agg")  # non-interactive backend
import matplotlib.pyplot as plt


# ---------------------------------------------------------------------------
# 1. Parse experiment_output.txt
# ---------------------------------------------------------------------------

def parse_experiment_log(filepath: str) -> pd.DataFrame:
    """Extract configurations and fitness from BRISE experiment log."""
    pattern = re.compile(
        r"Configuration\(Params: (\{.*?\}), Tasks: \d+, Outliers: \d+, "
        r"Results: (\{.*?\}), STD:"
    )
    rows = []
    with open(filepath, "r") as f:
        for line in f:
            m = pattern.search(line)
            if m:
                params = ast.literal_eval(m.group(1))
                results = ast.literal_eval(m.group(2))
                row = {**params, "fitness": results.get("fitness", None)}
                rows.append(row)

    df = pd.DataFrame(rows)
    print(f"Parsed {len(df)} raw entries from {filepath}")

    # Drop entries with NaN fitness (logged before evaluation completed)
    df = df.dropna(subset=["fitness"])

    # Deduplicate: same params can appear multiple times in log; keep last
    param_cols = [c for c in df.columns if c != "fitness"]
    df = df.drop_duplicates(subset=param_cols, keep="last").reset_index(drop=True)

    print(f"After dedup: {len(df)} unique configurations")
    return df


# ---------------------------------------------------------------------------
# 2. Categorize and filter
# ---------------------------------------------------------------------------

# Activation function label mapping (strip BRISE enum prefix)
def clean_activation(val: str) -> str:
    """'Context.SearchSpace.hiddenNeuronActivationFunc.HTanh' -> 'HTanh'"""
    return val.rsplit(".", 1)[-1] if isinstance(val, str) else val


def categorize_fitness(df: pd.DataFrame, overflow_cap: float = 100000.0):
    """Split data into valid / overflow / failed."""
    df = df.copy()
    df["category"] = "valid"
    df.loc[df["fitness"] >= overflow_cap, "category"] = "overflow"
    df.loc[df["fitness"] <= 0, "category"] = "failed"

    counts = df["category"].value_counts()
    print(f"\nFitness categories:")
    for cat in ["valid", "overflow", "failed"]:
        print(f"  {cat:>10s}: {counts.get(cat, 0):>3d}")
    print(f"  {'total':>10s}: {len(df):>3d}")
    return df


# ---------------------------------------------------------------------------
# 3. Analysis
# ---------------------------------------------------------------------------

PARAM_COLS = [
    "population",
    "maxAgentSpeed",
    "maxAgentTurn",
    "pointSensorDistance",
    "raySensorDistance",
    "maxGen0ConnectionSize",
    "stepsPerGeneration",
    "hiddenNeuronActivationFunc",
    "outputNeuronActivationFunc",
    "crossoverRate",
    "mutateConnWeightRate",
    "mutateAddConnRate",
    "mutateAddNeuronRate",
    "mutateRemoveConnRate",
]

NUMERIC_COLS = [c for c in PARAM_COLS if "Func" not in c]
CATEGORICAL_COLS = [c for c in PARAM_COLS if "Func" in c]


def encode_categoricals(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Label-encode activation function columns; return encoded df + encoders."""
    df = df.copy()
    encoders = {}
    for col in CATEGORICAL_COLS:
        le = LabelEncoder()
        df[col + "_enc"] = le.fit_transform(df[col].astype(str))
        encoders[col] = le
    return df, encoders


def get_feature_cols(encoded: bool = True) -> list[str]:
    """Return column names for modeling."""
    cols = list(NUMERIC_COLS)
    if encoded:
        cols += [c + "_enc" for c in CATEGORICAL_COLS]
    return cols


def random_forest_importance(df: pd.DataFrame) -> pd.Series:
    """Train RF on valid data, return feature importances."""
    feature_cols = get_feature_cols()
    X = df[feature_cols].values
    y = df["fitness"].values

    rf = RandomForestRegressor(n_estimators=500, random_state=42, n_jobs=-1)
    rf.fit(X, y)

    importances = pd.Series(rf.feature_importances_, index=feature_cols)
    # Rename encoded cols back
    importances.index = [c.replace("_enc", "") for c in importances.index]
    score = rf.score(X, y)
    print(f"\nRandom Forest R^2 (in-sample): {score:.3f}")
    return importances.sort_values(ascending=False), rf


def spearman_correlations(df: pd.DataFrame) -> pd.Series:
    """Compute Spearman correlation between each numeric param and fitness."""
    correlations = {}
    for col in NUMERIC_COLS:
        rho, pval = spearmanr(df[col], df["fitness"])
        correlations[col] = rho
    # Also do encoded categoricals
    for col in CATEGORICAL_COLS:
        rho, pval = spearmanr(df[col + "_enc"], df["fitness"])
        correlations[col] = rho

    corr = pd.Series(correlations).sort_values(key=abs, ascending=False)
    return corr


# ---------------------------------------------------------------------------
# 4. Plotting
# ---------------------------------------------------------------------------

def plot_importance(rf_imp: pd.Series, spearman: pd.Series, outdir: str):
    """Side-by-side bar chart: RF importance vs Spearman |rho|."""
    params = rf_imp.index.tolist()
    n = len(params)

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # RF importance
    ax = axes[0]
    colors = plt.cm.viridis(np.linspace(0.3, 0.9, n))
    ax.barh(range(n), rf_imp.values, color=colors)
    ax.set_yticks(range(n))
    ax.set_yticklabels(params, fontsize=9)
    ax.set_xlabel("Feature Importance")
    ax.set_title("Random Forest Feature Importance")
    ax.invert_yaxis()

    # Spearman correlation
    ax = axes[1]
    spearman_aligned = spearman.reindex(params)
    bar_colors = ["#2ca02c" if v > 0 else "#d62728" for v in spearman_aligned.values]
    ax.barh(range(n), spearman_aligned.values, color=bar_colors)
    ax.set_yticks(range(n))
    ax.set_yticklabels(params, fontsize=9)
    ax.set_xlabel("Spearman rho")
    ax.set_title("Spearman Rank Correlation with Fitness")
    ax.axvline(x=0, color="black", linewidth=0.5)
    ax.invert_yaxis()

    plt.tight_layout()
    path = os.path.join(outdir, "parameter_importance.png")
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"Saved: {path}")


def plot_partial_dependence(rf, df: pd.DataFrame, top_params: list, outdir: str):
    """Partial dependence plots for top-N parameters."""
    feature_cols = get_feature_cols()
    X = df[feature_cols]

    # Map param names to column indices
    col_name_map = {c.replace("_enc", ""): c for c in feature_cols}
    top_indices = []
    top_labels = []
    for p in top_params:
        col = col_name_map.get(p)
        if col and col in feature_cols:
            top_indices.append(feature_cols.index(col))
            top_labels.append(p)

    n = len(top_indices)
    fig, axes = plt.subplots(1, n, figsize=(4 * n, 4))
    if n == 1:
        axes = [axes]

    for i, (idx, label) in enumerate(zip(top_indices, top_labels)):
        pdp = partial_dependence(rf, X, features=[idx], kind="average")
        axes[i].plot(pdp["grid_values"][0], pdp["average"][0], linewidth=2)
        axes[i].set_xlabel(label, fontsize=10)
        axes[i].set_ylabel("Partial Dependence" if i == 0 else "")
        axes[i].set_title(label)
        axes[i].grid(True, alpha=0.3)

    plt.suptitle("Partial Dependence Plots (Top Parameters)", y=1.02)
    plt.tight_layout()
    path = os.path.join(outdir, "partial_dependence.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {path}")


def plot_speed_vs_fitness(df_all: pd.DataFrame, outdir: str):
    """Scatter plot of maxAgentSpeed vs fitness, color-coded by category."""
    fig, ax = plt.subplots(figsize=(8, 5))

    cat_styles = {
        "valid":    {"color": "#2ca02c", "marker": "o", "alpha": 0.7, "zorder": 3},
        "overflow": {"color": "#d62728", "marker": "X", "alpha": 0.8, "zorder": 4},
        "failed":   {"color": "#ff7f0e", "marker": "s", "alpha": 0.8, "zorder": 4},
    }

    for cat, style in cat_styles.items():
        subset = df_all[df_all["category"] == cat]
        if len(subset) == 0:
            continue
        ax.scatter(
            subset["maxAgentSpeed"], subset["fitness"],
            label=f"{cat.capitalize()} (n={len(subset)})",
            s=50, edgecolors="white", linewidths=0.5,
            **style,
        )

    # Trend line on valid data only
    valid = df_all[df_all["category"] == "valid"]
    if len(valid) > 2:
        z = np.polyfit(valid["maxAgentSpeed"], valid["fitness"], 1)
        x_line = np.linspace(valid["maxAgentSpeed"].min(), valid["maxAgentSpeed"].max(), 100)
        ax.plot(x_line, np.polyval(z, x_line), "--", color="gray", linewidth=1.5,
                label=f"Linear trend (valid)", zorder=2)

        rho, _ = spearmanr(valid["maxAgentSpeed"], valid["fitness"])
        ax.text(0.03, 0.95, f"Spearman rho = {rho:+.2f}",
                transform=ax.transAxes, fontsize=10, verticalalignment="top",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))

    ax.set_xlabel("maxAgentSpeed", fontsize=11)
    ax.set_ylabel("Fitness", fontsize=11)
    ax.set_title("Agent Speed vs Fitness (100 BRISE Configurations)", fontsize=12)
    ax.legend(loc="lower right")
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    path = os.path.join(outdir, "speed_vs_fitness.png")
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"Saved: {path}")


def plot_fitness_distribution(df_all: pd.DataFrame, outdir: str):
    """Histogram of fitness values with category coloring."""
    fig, ax = plt.subplots(figsize=(10, 5))

    valid = df_all[df_all["category"] == "valid"]["fitness"]
    overflow = df_all[df_all["category"] == "overflow"]["fitness"]
    failed = df_all[df_all["category"] == "failed"]["fitness"]

    if len(valid) > 0:
        ax.hist(valid, bins=25, color="#2ca02c", alpha=0.8, label=f"Valid (n={len(valid)})")
    if len(overflow) > 0:
        ax.axvline(x=100000, color="#d62728", linewidth=2, linestyle="--",
                   label=f"Overflow cap (n={len(overflow)})")
    if len(failed) > 0:
        ax.axvline(x=0, color="#ff7f0e", linewidth=2, linestyle="--",
                   label=f"Failed (n={len(failed)})")

    ax.set_xlabel("Fitness")
    ax.set_ylabel("Count")
    ax.set_title("Fitness Distribution (100 BRISE Configurations)")
    ax.legend()
    plt.tight_layout()
    path = os.path.join(outdir, "fitness_distribution.png")
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"Saved: {path}")


# ---------------------------------------------------------------------------
# 5. Summary table
# ---------------------------------------------------------------------------

def print_summary(df_valid: pd.DataFrame, rf_imp: pd.Series, spearman: pd.Series):
    """Print a text summary of the analysis."""
    print("\n" + "=" * 70)
    print("PARAMETER IMPORTANCE SUMMARY (valid configs only, excluding overflow/failed)")
    print("=" * 70)

    print(f"\nDataset: {len(df_valid)} valid configurations")
    print(f"Fitness range: {df_valid['fitness'].min():.0f} - {df_valid['fitness'].max():.0f}")
    print(f"Fitness mean:  {df_valid['fitness'].mean():.0f}")
    print(f"Fitness std:   {df_valid['fitness'].std():.0f}")

    print(f"\n{'Parameter':<30s} {'RF Importance':>14s} {'Spearman rho':>14s}")
    print("-" * 60)
    for param in rf_imp.index:
        sp = spearman.get(param, float("nan"))
        print(f"{param:<30s} {rf_imp[param]:>14.4f} {sp:>14.4f}")

    # Top-5 most important
    print(f"\nTop 5 most important (RF):")
    for i, (param, val) in enumerate(rf_imp.head(5).items(), 1):
        print(f"  {i}. {param} ({val:.4f})")

    # Strongest correlations
    print(f"\nStrongest correlations (|rho| > 0.15):")
    for param, val in spearman.items():
        if abs(val) > 0.15:
            direction = "higher param -> lower fitness" if val < 0 else "higher param -> higher fitness"
            print(f"  {param}: rho={val:+.4f} ({direction})")
            # Note: lower fitness = better (closer to goal), so negative
            # correlation means the param helps


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    log_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(__file__), "..", "experiment_output.txt"
    )
    outdir = os.path.dirname(__file__) or "."

    # Parse
    df = parse_experiment_log(log_path)
    if df.empty:
        print("ERROR: No configurations found in log file.")
        sys.exit(1)

    # Clean activation function names
    for col in CATEGORICAL_COLS:
        df[col] = df[col].apply(clean_activation)

    # Categorize
    df = categorize_fitness(df)

    # Plot fitness distribution (all data)
    plot_fitness_distribution(df, outdir)

    # Plot speed vs fitness scatter (all data)
    plot_speed_vs_fitness(df, outdir)

    # Filter to valid only
    df_valid = df[df["category"] == "valid"].copy()
    if len(df_valid) < 10:
        print(f"WARNING: Only {len(df_valid)} valid configs. Results may be unreliable.")

    # Encode categoricals
    df_valid, encoders = encode_categoricals(df_valid)

    # Activation function value counts
    print("\nActivation function distribution (valid configs):")
    for col in CATEGORICAL_COLS:
        print(f"\n  {col}:")
        for val, count in df_valid[col].value_counts().items():
            print(f"    {val}: {count}")

    # Random Forest importance
    rf_imp, rf_model = random_forest_importance(df_valid)

    # Spearman correlations
    spearman = spearman_correlations(df_valid)

    # Plots
    plot_importance(rf_imp, spearman, outdir)

    top5 = rf_imp.head(5).index.tolist()
    plot_partial_dependence(rf_model, df_valid, top5, outdir)

    # Summary
    print_summary(df_valid, rf_imp, spearman)

    # Print activation function insights
    print("\n\nActivation function analysis (valid configs):")
    for col in CATEGORICAL_COLS:
        print(f"\n  {col} - mean fitness by value:")
        grouped = df_valid.groupby(col)["fitness"].agg(["mean", "std", "count"])
        for idx, row in grouped.iterrows():
            print(f"    {idx}: mean={row['mean']:.0f}, std={row['std']:.0f}, n={row['count']:.0f}")


if __name__ == "__main__":
    main()
