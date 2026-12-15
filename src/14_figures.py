"""Fig. 1 register overlap (UpSet-style), Fig. 2 reported national consumption, Fig. 3 evidence map, Fig. 4 PRISMA
2020 flow. PNG (600 dpi), TIFF (1200 dpi, LZW) and EPS, all within 6.75 inches.
Run: PYTHONPATH=src python src/14_figures.py
"""
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from vio import figures  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIG = OUT / "figures"
BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"
RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]  # sequential blue 100-700
os.environ.setdefault("SOURCE_DATE_EPOCH", "1796947200")
plt.rcParams.update({"font.family": "Arial", "font.size": 7.5, "ps.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.labelcolor": INK, "text.color": INK})
LABELS = {"crop": "Crop (agriculture)", "public_health": "Public health (vector control)",
          "household": "Household"}


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", dpi=600, bbox_inches="tight")
    fig.savefig(FIG / f"{name}.tif", dpi=1200, bbox_inches="tight", pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(FIG / f"{name}.eps", bbox_inches="tight")
    plt.close(fig)


def fig1_overlap(sets):
    up = figures.upset_counts(sets)
    fig, (top, bot) = plt.subplots(2, 1, figsize=(5.2, 3.4), gridspec_kw={"height_ratios": [2.2, 1]}, sharex=True)
    x = np.arange(len(up))
    top.bar(x, up["n"], width=0.6, color=BLUE)
    for xi, n in zip(x, up["n"]):
        top.text(xi, n + 1.5, str(n), ha="center", va="bottom", fontsize=7)
    top.set_ylabel("Active ingredients")
    top.set_ylim(0, up["n"].max() * 1.15)
    top.grid(axis="y", color=GRID, lw=0.6)
    top.set_axisbelow(True)
    top.tick_params(axis="x", length=0)
    for row, name in enumerate(figures.SETS):
        bot.scatter(x, [row] * len(x), s=28, color=GRID, zorder=1)
        on = up[name].values
        bot.scatter(x[on], [row] * on.sum(), s=28, color=INK, zorder=2)
    for xi, r in zip(x, up.to_dict("records")):
        rows = [i for i, n in enumerate(figures.SETS) if r[n]]
        if len(rows) > 1:
            bot.plot([xi, xi], [min(rows), max(rows)], color=INK, lw=1.2, zorder=1)
    size = sets[figures.SETS].astype(bool).sum()
    bot.set_yticks(range(3), [f"{LABELS[n]} (n = {size[n]})" for n in figures.SETS])
    bot.set_ylim(-0.6, 2.6)
    bot.invert_yaxis()
    bot.set_xticks([])
    for side in ("left", "bottom"):
        bot.spines[side].set_visible(False)
    bot.tick_params(axis="y", length=0)
    save(fig, "fig1_register_overlap")
    return up


def fig2_consumption(consumption, actives):
    panel = figures.consumption_panels(consumption, actives)
    prov = consumption[consumption["provisional"]].year.unique()
    years = list(panel.index)
    cols = 4
    rows = int(np.ceil(len(actives) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(6.75, 1.55 * rows + 0.3))
    for ax, active in zip(axes.flat, actives):
        y = panel[active].values.astype(float)
        x = np.arange(len(years))
        firm = [yr not in prov for yr in years]
        xf, yf = x[firm], y[firm]
        ax.plot(xf, yf, color=BLUE, lw=1.2, marker="o", ms=3)
        last_firm = max(i for i, f in enumerate(firm) if f)
        for i, yr in enumerate(years):
            if yr in prov and not np.isnan(y[i]):
                if not np.isnan(y[last_firm]):
                    ax.plot([last_firm, i], [y[last_firm], y[i]], color=BLUE, lw=0.9, ls=(0, (3, 2)))
                ax.plot([i], [y[i]], marker="o", ms=3, color=BLUE, mfc="white", ls="none")
        ax.set_title(active, fontsize=7.5, loc="left", pad=3)
        ax.set_xticks(x, [yr[2:] for yr in years], fontsize=6, rotation=45, ha="right", rotation_mode="anchor")
        ax.set_xlim(-0.4, len(years) - 0.6)
        top = np.nanmax(y) if np.isfinite(y).any() else 1
        ax.set_ylim(0, top * 1.2 if top > 0 else 1)
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.tick_params(labelsize=6.5, length=2)
        if np.isnan(y).all():
            ax.text(0.5, 0.5, "not reported", transform=ax.transAxes, ha="center", va="center", color=MUTED,
                    fontsize=7)
            ax.set_yticks([])
    for ax in axes.flat[len(actives):]:
        ax.axis("off")
    axes.flat[len(actives)].text(0, 0.9, "Tonnes (technical grade), reported\nnational consumption, all uses.\n"
                                 "Open marker and dashed line:\n2025-26, provisional.\nGap: not reported.",
                                 va="top", fontsize=6.8, color=MUTED, transform=axes.flat[len(actives)].transAxes)
    fig.supylabel("Tonnes", fontsize=7.5, x=0.005)
    fig.tight_layout(h_pad=1.0, w_pad=0.8)
    save(fig, "fig2_consumption")
    return panel


def fig3_map(table2):
    tests, share = figures.map_grid(table2)
    cmap = LinearSegmentedColormap.from_list("blue", RAMP)
    n_rows, n_cols = tests.shape
    fig, ax = plt.subplots(figsize=(6.75, 0.24 * n_rows + 1.5))
    data = np.ma.masked_invalid(share.values.astype(float))
    image = ax.imshow(data, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    for i in range(n_rows):
        for j in range(n_cols):
            n = tests.iat[i, j]
            if n:
                dark = share.iat[i, j] > 0.55
                ax.text(j, i, str(n), ha="center", va="center", fontsize=5.6, color="white" if dark else INK)
    ax.set_xticks(np.arange(n_cols) - 0.5, minor=True)
    ax.set_yticks(np.arange(n_rows) - 0.5, minor=True)
    ax.grid(which="minor", color="white", lw=1.2)
    ax.tick_params(which="both", length=0)
    short = {"up to 2005": "≤2005", "2006-2010": "06-10", "2011-2015": "11-15", "2016-2020": "16-20",
             "2021 onwards": "≥2021", "not stated": "n.s."}
    ax.set_xticks(range(n_cols), [short[p] for _, p in tests.columns], rotation=90, fontsize=6)
    ax.set_yticks(range(n_rows), [f"{r} (sand fly)" if r.startswith("Phlebotomus") else r for r in tests.index],
                  fontsize=6.8, style="italic")
    groups = [g for g, _ in figures.CLASS_GROUPS]
    per = len(figures.PERIODS)
    for k, g in enumerate(groups):
        ax.text(k * per + per / 2 - 0.5, -0.9, g, ha="center", va="bottom", fontsize=7)
        if k:
            ax.axvline(k * per - 0.5, color=INK, lw=0.8)
    sand = [i for i, r in enumerate(tests.index) if r.startswith("Phlebotomus")]
    if sand:
        ax.axhline(sand[0] - 0.5, color=INK, lw=0.8)
    for side in ax.spines.values():
        side.set_visible(False)
    bar = fig.colorbar(image, ax=ax, orientation="horizontal", fraction=0.04, pad=0.16, aspect=40)
    bar.set_label("Share of tests showing resistance (number in cell = tests with a status)", fontsize=7)
    bar.ax.tick_params(labelsize=6.5)
    save(fig, "fig3_evidence_map")
    return tests, share


def _box(ax, x, y, w, h, text):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.01", fc="white", ec=INK,
                                lw=0.7))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=6.8, linespacing=1.25)


def _arrow(ax, a, b):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", lw=0.7, color=INK, shrinkA=0, shrinkB=0))


def fig4_prisma(root):
    p = figures.prisma_counts(root)
    reasons = {"laboratory_strain": "laboratory strain only", "no_eligible_test": "no eligible test result",
               "review": "review", "not_india": "not India", "vector_out_of_scope": "vector out of scope",
               "retracted": "retracted", "notice": "correction or retraction notice"}
    lines = [f"{reasons.get(k, k)} (n = {v})" for k, v in sorted(p["excluded_reasons"].items(), key=lambda kv: -kv[1])]
    fig, ax = plt.subplots(figsize=(6.75, 5.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    L, R, W, WR = 0.03, 0.56, 0.42, 0.41
    _box(ax, L, 0.84, W, 0.13, f"Records from databases (n = {p['identified_databases']:,})\nPubMed and Europe PMC,\n"
         "mosquito and sand-fly searches")
    _box(ax, R, 0.84, WR, 0.13, f"Records from other methods (n = {p['identified_other']})\n"
         f"WHO Malaria Threats Map sources (n = {p['other_mtm']})\nReference lists of reviews (n = {p['other_reviews']})")
    _box(ax, L, 0.69, W, 0.08, f"Duplicates removed (n = {p['duplicates']:,})")
    _box(ax, L, 0.54, W, 0.08, f"Records screened, title and abstract (n = {p['screened']:,})")
    _box(ax, R, 0.54, WR, 0.08, f"Records excluded (n = {p['excluded_ta']:,})")
    _box(ax, L, 0.39, W, 0.08, f"Reports sought for retrieval (n = {p['sought']})")
    _box(ax, R, 0.39, WR, 0.08, f"Reports not retrieved (n = {p['not_retrieved']})")
    _box(ax, L, 0.24, W, 0.08, f"Reports assessed for eligibility (n = {p['assessed']})")
    _box(ax, R, 0.13, WR, 0.21, f"Reports excluded (n = {sum(p['excluded_reasons'].values())}):\n" + "\n".join(lines))
    _box(ax, L, 0.04, W, 0.1, f"Studies included (n = {p['included']})\n"
         f"Test records in the evidence map (n = {len(pd.read_csv(root / 'outputs' / 'tests.csv')):,})")
    cx = L + W / 2
    _arrow(ax, (cx, 0.84), (cx, 0.77))
    _arrow(ax, (cx, 0.69), (cx, 0.62))
    elbow_x = L + W * 0.8
    ax.plot([R + WR / 2, R + WR / 2, elbow_x], [0.84, 0.655, 0.655], color=INK, lw=0.7)
    _arrow(ax, (elbow_x, 0.655), (elbow_x, 0.62))
    _arrow(ax, (L + W, 0.58), (R, 0.58))
    _arrow(ax, (cx, 0.54), (cx, 0.47))
    _arrow(ax, (L + W, 0.43), (R, 0.43))
    _arrow(ax, (cx, 0.39), (cx, 0.32))
    _arrow(ax, (L + W, 0.28), (R, 0.28))
    _arrow(ax, (cx, 0.24), (cx, 0.14))
    for y, label in ((0.905, "Identification"), (0.58, "Screening"), (0.09, "Included")):
        ax.text(0.005, y, label, rotation=90, ha="center", va="center", fontsize=7, color=MUTED)
    save(fig, "fig4_prisma")
    return p


def main():
    sets = pd.read_csv(OUT / "overlap_sets.csv")
    fig1_overlap(sets)
    ov = pd.read_csv(OUT / "overlap.csv")
    ph_crop = sorted(ov[ov.public_health & ov.crop].active)
    fig2_consumption(pd.read_csv(OUT / "consumption.csv"), ph_crop)
    fig3_map(pd.read_csv(OUT / "table2.csv"))
    print(fig4_prisma(ROOT))


if __name__ == "__main__":
    main()
