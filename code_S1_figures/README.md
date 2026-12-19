# Code S1: Shipping–Aviation Figures 1–5

These Python scripts reproduce the schematic and redraw the quantitative figures
from the included plot values. They do not rebuild or solve the linear programme.
The code reflects the revised artwork supplied with this package.

Requirements: Python 3.11 or later; install the dependencies with
`python -m pip install -r requirements.txt`.

From the extracted directory, run `python run_all.py` to generate all five figures.
To run a single script, use:

    python draw_figure1.py
    python figure2.py
    python figure3.py
    python figure4.py
    python figure5.py

Output goes to `output/`. Figure 1 produces SVG; use `--render` for optional
PNG and PDF export with Inkscape. Figures 2–5 produce PDF, SVG and PNG.
The inputs in `data/` are plotted result values, not model input matrices.
Figure 5 includes regional result ranges from the associated analysis.

Figure 5 uses the revised panel layout with additional space in panel d.

The CSV files in `data/` are UTF-8. To view them in Excel, use Data > From Text/CSV and choose UTF-8 rather than double-clicking.
