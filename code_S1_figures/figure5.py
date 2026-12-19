"""Generate clean Figure 5 (no gridlines, extra breathing room in panel d)."""
from matplotlib.lines import Line2D
from common import plt, values, save, PALETTE


def make_figure5():
    v = values(5)
    regions = "AFR CPA EUR FSU LAM MEA NAM PAO PAS SAS".split()
    fig, axs = plt.subplots(2, 2, figsize=(7.09, 5.5), layout="constrained")

    specs = [
        ("FT", "a  New Fischer–Tropsch feedstock", PALETTE["ft"]),
        ("NH3", "b  Ammonia fuel", PALETTE["ammonia"]),
        ("B", "c  Biomass supply", PALETTE["biomass"]),
        ("ΔP", "d  Shipping petroleum change", PALETTE["shipping"]),
    ]
    for ax, (key, title, col) in zip(axs.flat, specs):
        # Highlight MEA and PAO.
        ax.axvspan(4.56, 5.44, color="#F2F2F2", zorder=0)
        ax.axvspan(6.56, 7.44, color="#F2F2F2", zorder=0)

        for i, r in enumerate(regions):
            lo, hi = [v[f"{r} {key} {edge}"] for edge in ("minimum", "maximum")]
            ax.vlines(i, lo, hi, color=col, lw=4, alpha=0.38)
            ax.scatter(i, lo, s=20, facecolor="white", edgecolor=col, linewidth=1.1, zorder=3)
            ax.scatter(i, hi, s=20, color=col, zorder=4)

        if key == "ΔP":
            ax.axhline(0, c="#555555", lw=0.8)
            ax.set_ylim(-0.185, 0.065)  # Leave space above and below the intervals.

        ax.set(xlim=(-0.5, 9.5), xticks=range(10), xticklabels=regions, ylabel="EJ/year")
        ax.tick_params(axis="x", labelrotation=45, labelsize=8)
        ax.set_title(title, loc="left", fontsize=9, fontweight="bold")
        ax.grid(False)

    fig.legend(
        handles=[
            Line2D([], [], marker="o", ls="", mfc="white", mec="#364657", label="Minimum"),
            Line2D([], [], marker="o", ls="", mfc="#364657", mec="#364657", label="Maximum"),
        ],
        loc="outside upper center",
        fontsize=8,
        ncol=2,
        frameon=False,
    )
    save(fig, 5)


if __name__ == "__main__":
    make_figure5()
