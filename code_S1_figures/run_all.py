"""Render all five figures from the supplied plot values."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    parser.add_argument("--render-figure1", action="store_true",
                        help="Also export Figure 1 PNG and PDF with Inkscape")
    args = parser.parse_args()
    output = str(args.out.resolve())
    fig1 = [sys.executable, str(ROOT / "draw_figure1.py"), "--out-dir", output]
    if args.render_figure1:
        fig1.append("--render")
    subprocess.run(fig1, check=True)
    for figure in range(2, 6):
        subprocess.run([sys.executable, str(ROOT / f"figure{figure}.py"),
                        "--out", output], check=True)

if __name__ == "__main__":
    main()
