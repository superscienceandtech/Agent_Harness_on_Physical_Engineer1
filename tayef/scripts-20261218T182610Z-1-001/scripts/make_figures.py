# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "pandas", "matplotlib"]
# ///
"""Draws the two required Writeup figures from the ledger (real data only).

  figures/fig2_score_vs_cost.png    one point per experiment x model; Pareto frontier
  figures/fig3_failure_breakdown.png failure codes on the 29 dev tasks, split by discipline

Each figure also gets a .csv with the exact numbers plotted (the table view).

Usage:
  uv run scripts/make_figures.py [--exp E0-baseline] [--model gemini-3.8-flash] [--banner "..."]
    --exp     experiment whose failures go in Figure 3 (default: latest labeled one)
    --banner  text stamped on both figures (use it for any non-final data)
"""

from __future__ import annotations

import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

import common  # noqa: E402

plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 10, "axes.edgecolor": common.AXIS,
    "axes.labelcolor": common.INK_2, "xtick.color": common.INK_2, "ytick.color": common.INK_2,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150,
})


def model_colors(models: list[str]) -> dict[str, str]:
    # Fixed order (alphabetical) so a model keeps its color across every figure.
    return {m: common.SERIES[i % len(common.SERIES)] for i, m in enumerate(sorted(models))}


def pareto(points: pd.DataFrame, x: str) -> pd.DataFrame:
    """Points no other point beats on both lower cost and higher score."""
    pts = points.sort_values([x, "score"], ascending=[True, False])
    best, keep = -1.0, []
    for i, r in pts.iterrows():
        if r["score"] > best:
            keep.append(i)
            best = r["score"]
    return pts.loc[keep]


def title(ax, fig, head: str, sub: str, banner: str) -> None:
    fig.text(0.02, 0.97, head, fontsize=13, fontweight="bold", color=common.INK, va="top")
    fig.text(0.02, 0.915, sub, fontsize=9.5, color=common.INK_2, va="top")
    if banner:
        fig.text(0.98, 0.97, banner, fontsize=10, fontweight="bold", color="#dc3c3d",
                 ha="right", va="top")


def place_labels(fig, ax, pts: pd.DataFrame, x: str) -> None:
    """Direct labels; each tries 4 spots and takes the first free one."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    taken = []  # pixel boxes of labels already placed
    spots = [(7, 5, "left"), (7, -14, "left"), (-7, 5, "right"), (-7, -14, "right")]
    for _, r in pts.sort_values("score", ascending=False).iterrows():
        for dx, dy, ha in spots:
            t = ax.annotate(f"{r['experiment']}  {r['score']:.2f}", (r[x], r["score"]),
                            xytext=(dx, dy), textcoords="offset points", ha=ha,
                            fontsize=8.5, color=common.INK)
            bb = t.get_window_extent(renderer).expanded(1.04, 1.15)
            inside = ax.get_window_extent(renderer).contains(bb.x0, bb.y0) and \
                ax.get_window_extent(renderer).contains(bb.x1, bb.y1)
            if inside and not any(bb.overlaps(o) for o in taken):
                taken.append(bb)
                break
            t.remove()
        else:  # no free spot: keep the default one
            taken.append(ax.annotate(f"{r['experiment']}  {r['score']:.2f}", (r[x], r["score"]),
                                     xytext=(7, 5), textcoords="offset points", fontsize=8.5,
                                     color=common.INK).get_window_extent(renderer))


def fig2(df: pd.DataFrame, banner: str) -> None:
    pts = (df.groupby(["experiment", "model"], sort=False)
             .agg(score=("score", "mean"), tasks=("task_id", "nunique"),
                  cost=("cost_usd", "mean"), tokens=("total_tokens", "mean")).reset_index())
    use_cost = pts["cost"].notna().all()
    x = "cost" if use_cost else "tokens"
    if not use_cost:
        pts["tokens"] = pts["tokens"] / 1e6
    xlabel = "Mean cost per task (USD)" if use_cost else "Mean tokens per task (millions)"
    colors = model_colors(pts["model"].unique().tolist())

    fig, ax = plt.subplots(figsize=(8, 5.2))
    fig.subplots_adjust(top=0.82, left=0.1, right=0.97, bottom=0.12)
    ax.grid(True, color=common.GRID, linewidth=0.8)
    ax.set_axisbelow(True)

    front = pareto(pts, x)
    ax.step(front[x], front["score"], where="post", color=common.NEUTRAL, linewidth=2,
            zorder=1, label="Pareto frontier")
    for m, sub in pts.groupby("model", sort=False):
        ax.scatter(sub[x], sub["score"], s=90, color=colors[m], edgecolor="white",
                   linewidth=2, zorder=3, label=m.replace("google-cloud/", ""))
    xmax = pts[x].max()
    ax.set_xlim(0, xmax * 1.08)
    ax.set_ylim(0, max(0.1, min(1.0, pts["score"].max() * 1.25)))
    place_labels(fig, ax, pts, x)

    ax.set_xlabel(xlabel)
    ax.set_ylabel("Mean dev score (0–1)")
    if pts["model"].nunique() > 1 or len(front) > 1:
        ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    best = pts.loc[pts["score"].idxmax()]
    title(ax, fig, "Dev score vs. compute",
          f"Best: {best['experiment']} on {best['model'].replace('google-cloud/', '')} = "
          f"{best['score']:.2f}  ·  {len(pts)} configurations  ·  29 public dev tasks", banner)
    save(fig, "fig2_score_vs_cost")
    pts.rename(columns={"tokens": "tokens_per_task_M" if not use_cost else "tokens_per_task",
                        "cost": "cost_per_task_usd"}).to_csv(
        common.FIGURES / "fig2_score_vs_cost.csv", index=False)


def fig3(exp: str | None, model: str | None, banner: str) -> None:
    if not common.FAILURES.exists():
        print("fig3: no data/failures.csv yet, skipped")
        return
    f = pd.read_csv(common.FAILURES, dtype=str)
    f["failure_code"] = f["failure_code"].fillna("").str.strip()
    labeled = f[f["failure_code"] != ""]
    if labeled.empty:
        print("fig3: no failure labels yet. Fill failure_code in data/failures.csv, then re-run.")
        return
    exp = exp or labeled["experiment"].iloc[-1]
    models = labeled[labeled["experiment"] == exp]["model"].unique().tolist()
    if not models:
        print(f"fig3: no labeled failures for {exp!r}")
        return
    model = model if model else models[0]
    if not model.startswith("google-cloud/") and f"google-cloud/{model}" in models:
        model = f"google-cloud/{model}"
    if len(models) > 1 and model == models[0]:
        print(f"fig3: {exp} has labels for {len(models)} models; drawing {model} (choose with --model)")
    keep = (f["experiment"] == exp) & (f["model"] == model)
    all_fail = f[keep]
    labeled = labeled[keep[labeled.index]]
    sub = labeled[labeled["failure_code"] != "OK"]
    if sub.empty:
        print(f"fig3: no labeled failures for {exp!r}")
        return
    names = {k: v["name"] for k, v in common.load_yaml(common.CONFIG / "failure_codes.yaml")["codes"].items()}
    tab = (sub.groupby(["failure_code", "discipline"]).size().unstack(fill_value=0)
              .reindex(columns=common.DISCIPLINES, fill_value=0))
    tab["total"] = tab.sum(axis=1)
    tab = tab.sort_values("total")

    fig, ax = plt.subplots(figsize=(8, 0.42 * len(tab) + 2.2))
    fig.subplots_adjust(top=1 - 1.15 / fig.get_figheight(), left=0.3, right=0.95,
                        bottom=0.6 / fig.get_figheight())
    labels = [f"{c}  {names.get(c, '')}" for c in tab.index]
    left = pd.Series(0, index=tab.index)
    for i, d in enumerate(common.DISCIPLINES):
        ax.barh(labels, tab[d], left=left, color=common.SERIES[i], edgecolor="white",
                linewidth=2, height=0.62, label=d)
        left += tab[d]
    for y, (code, r) in enumerate(tab.iterrows()):
        ax.text(r["total"] + 0.1, y, str(int(r["total"])), va="center", fontsize=9, color=common.INK)
    ax.xaxis.grid(True, color=common.GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, labelcolor=common.INK)
    ax.set_xlabel("Tasks (primary failure)")
    ax.set_xlim(0, tab["total"].max() + 1)
    ax.xaxis.get_major_locator().set_params(integer=True)
    ax.legend(frameon=False, ncol=4, fontsize=8.5, loc="lower right",
              bbox_to_anchor=(1, 1.0))
    ok = int((labeled["failure_code"] == "OK").sum())
    todo = int((all_fail["failure_code"] == "").sum())
    title(ax, fig, f"Where the agent fails: {exp}",
          f"{model.replace('google-cloud/', '')} · {len(sub)} failed tasks labeled · {ok} marked OK · {todo} unlabeled", banner)
    save(fig, "fig3_failure_breakdown")
    tab.reset_index().to_csv(common.FIGURES / "fig3_failure_breakdown.csv", index=False)


def save(fig, name: str) -> None:
    common.FIGURES.mkdir(exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(common.FIGURES / f"{name}.{ext}", dpi=200, facecolor="white")
    plt.close(fig)
    print(f"Wrote figures/{name}.png (+ .svg, .csv)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exp", default=None)
    ap.add_argument("--model", default=None, help="model for Figure 3 when an experiment ran on several")
    ap.add_argument("--banner", default="")
    a = ap.parse_args()
    if not common.LEDGER.exists():
        raise SystemExit("data/ledger.csv is empty. Run scripts/collect.py first.")
    df = pd.read_csv(common.LEDGER)
    for c in ("score", "cost_usd", "total_tokens"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    fig2(df, a.banner)
    fig3(a.exp, a.model, a.banner)


if __name__ == "__main__":
    main()
