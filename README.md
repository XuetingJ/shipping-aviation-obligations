# Joint fuel production constrains the compatibility of sectoral obligations

Repository: <https://github.com/XuetingJ/shipping-aviation-obligations>

Code accompanying the article of the same title (submitted to *Cell Reports Sustainability*).
The study uses a ten-region annual operating model at the 2050 reference state of GET-v11 to
test whether pooled, prescribed-share and separate-floor obligations for aviation and shipping
remain compatible when both sectors draw on joint Fischer–Tropsch production, biomass and electricity.

| Folder | Article item | What it does | Needs restricted inputs? |
|---|---|---|---|
| [`code_S1_figures/`](code_S1_figures) | Code S1 | Reproduces Figures 1–5 from the plotted values included in `data/`. Does not solve the model. | No |
| [`code_S2_model/`](code_S2_model) | Code S2 | Builds and solves the linear programs (SciPy/HiGHS) and checks results against the reported tables and figure values. | Only for the full regional run |

## Quick start

Figures (Python 3.11 or later):

```shell
cd code_S1_figures
python -m pip install -r requirements.txt
python run_all.py
```

Model checks without regional inputs (Python 3.12 recommended):

```shell
cd code_S2_model
python -m pip install -r requirements.txt
python reproduce.py --aggregate --out formulas
```

Expected final line: `PASS aggregate only 259 / 259 comparisons. 0 LP calls.`
The full regional run (581 comparisons) requires `regional_inputs.zip`; see below and
[`code_S2_model/README.md`](code_S2_model/README.md).

## Data availability

Values underlying Table 1 and Supplementary Tables S3–S15, S19 and S20 are provided in Data S1
of the article at the reported precision. The full-precision regional inputs derived from GET-v11
are **not** included in this repository. Requests concerning access should be directed to the
lead contact named in the article. The upstream model is available at
<https://github.com/fayaskanchiralla/Global-Energy-Transition-model-v11>.

## File encoding

All CSV files are UTF-8. Some labels contain non-ASCII characters (for example `ΔP` in Figure 5 values).
Excel may display these incorrectly if a file is opened by double-clicking; use *Data > From Text/CSV* and choose UTF-8.
Do not re-save the CSV files from Excel: Code S2 checks file digests, and re-saving changes the bytes.

## Citation

See [`CITATION.cff`](CITATION.cff). Please cite the article and the archived version of this code (Zenodo DOI to be added).

## Licence

Code is released under the MIT License (see [`LICENSE`](LICENSE)). Third-party material,
including GET-v11 and its outputs, remains subject to its own terms.
