"""Shared I/O and clean journal style for Figure 2–5."""
import argparse
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib as mpl

ROOT = Path(__file__).resolve().parent

# Shared colour palette.
PALETTE = {
    "ft": "#239682",
    "ammonia": "#8562A1",
    "biomass": "#507EAA",
    "shipping": "#BF813A",
    "methanol": "#5E8B98",
    "spill": "#9AA4A9",
    "surplus": "#E3D3B8",
    "credit": "#BDDCD4",
    "edge": "#354756",
}

# Global typography and axes styling.
mpl.rcParams.update({
    "font.size": 9,
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "axes.edgecolor": PALETTE["edge"],
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
})


def values(number):
    with (ROOT / "data" / f"figure{number}_values.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        return {r["series"]: float(r["value"]) for r in csv.DictReader(f)}


def save(fig, number):
    parser = argparse.ArgumentParser(
        description=f"Reconstruct Figure {number} from the supplied plot inputs."
    )
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    args, _ = parser.parse_known_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(args.out / f"Figure_{number}_clean.{suffix}", dpi=600)
    print(f"Saved Figure_{number}_clean (pdf/svg/png) -> {args.out}")
