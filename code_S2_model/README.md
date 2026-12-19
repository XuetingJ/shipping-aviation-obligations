# Code S2. Model, optimization and verification

**Joint fuel production constrains the compatibility of sectoral obligations**

This package reproduces a ten-region, annual operating model at the 2050 reference state. It constructs the linear programs, solves them with SciPy's HiGHS dual simplex solver and checks the results against the reported tables and figure source values. No network connection, GAMS installation or proprietary solver is required to run the study LP after dependency installation.

## Run the full study

Use Python 3.12 in a clean environment. Extract the code, open a terminal in the directory containing this README and leave the regional input ZIP intact beside `reproduce.py` or in its parent directory.

```shell
python -m pip install -r requirements.txt
python reproduce.py --inputs regional_inputs.zip --out results
```

The explicit command above assumes that the ZIP is in the current directory. Paths containing spaces should be quoted. With the data file in either supported location, `python reproduce.py` also works. An extracted `regional_inputs.json` can be given in place of the ZIP. Use a new output directory for each run. The reference environment was Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and pandas 2.2.3. HiGHS is supplied by SciPy.

The expected final line reports **PASS regional, 581 of 581 comparisons, 552 LP calls**. These comparisons include status entries and repeated values across tables and figures. The run tests 10 matrix digests and the policy validator before optimization. In the reference environment, 512 calls reached an optimum. The other 40 were infeasible as expected, comprising the main G2 case, three outlet checks and 36 legacy sensitivity settings. The 144 legacy settings are distinct from the six main cases.

## Input options

The compact file contains full-precision model parameters. Its SHA-256 digest is in `inputs.sha256`. The raw GET-v11 reports and an installation of the upstream model are outside Code S2. For access to the regional inputs, see the article's data and code availability statement. Rounding in Table S3 precludes its use as the numerical input.

If you hold the four archived source CSVs described in [INPUTS.md](INPUTS.md), an independent input path reconstructs the regional file and performs the same calculations.

```shell
python reproduce.py --inputs path/to/source_csv_folder --out results_from_reports
```

To check the analytical implications without regional inputs, use the following command.

```shell
python reproduce.py --aggregate --out formulas
```

This mode performs 259 comparisons and zero LP calls. It checks bounds, aggregate equality conditions, process calculations and selected printed results. It cannot establish regional feasibility or reproduce regional ranges. In the absence of the regional file the default command stops and explains the two options.

## Optional replay of the original four-arm solver

```shell
python replay.py --inputs regional_inputs.zip --out historical
```

The replay prepares fresh matrices and a minimal execution descriptor, then runs the preserved solver for the exact-target experiments in a new folder. It checks SHA-256 digests for the primary, reverse, selected regional and 560-row range CSVs. All four matched in the reference environment. The 1,148 original optimization calls are additional to the default run. Numerical ties, solver changes and floating-point differences on another platform may change the bytes of a CSV. Use the tolerance-based checks in `reproduce.py` to investigate any such difference. Terminal labels and historical status strings in the replay folder are preserved from the original program. See `comparison.json` for the replay outcome.

## Results map

| Location in the article | Computation | Output |
|---|---|---|
| Table 1 and Tables S3–S8 | Parameters, six minimum-target cases, F2 range and certified differences | benchmark.csv, solver_log.csv, comparisons.csv |
| Tables S9–S11 | Exact target, two objective orders and selected electricity caps | solver_log.csv, comparisons.csv |
| Table S12, Figure 5 | Independent extrema in both AS biomass bands | regional_AS.csv, summary.json |
| Section S7 and Table S13 | Utility sensitivity, jet floor, retention, legacy outlets and service controls | summary.json, solver_log.csv |
| Tables S14–S15 | Pathway 2B coefficients and two aggregate constructions | comparisons.csv |
| Tables S19–S20 | Uncredited outlet, feasibility threshold, alternative optima and matched C2 | summary.json, solver_log.csv |
| Figures 2–5 | Numeric comparison with the plotting inputs in Code S1 | comparisons.csv |

The comparisons use the reported values in `reference/` and `figures/` only after solving. They never supply an LP bound. The four figures have 182 numerical entries in total. Figure 1 is schematic. Tables S1–S2 and S16–S18 describe designs, assumptions and literature. The scripts do not redraw figures, assess the literature, solve the upstream GET model or verify every sentence in the article.

## Methods and interpretation

* The main cases enforce a minimum net target. The supporting C, A, S and AS experiments use an exact net target and bounded withdrawal. Separate F floors are absolute credits. G prescribes the realized gross split. The auxiliary debit enters once. The legacy S7 road outlet displaces petroleum outside shipping. The uncredited S13 outlet earns zero credit.
* The main F2 row reports the upper-displacement optimum. Both endpoints are optimized at fixed minimum biomass. The reported 37.4479 Mt proxy/year with the S13 outlet is exhibited by fixing the cap at its minimum G2 threshold and maximizing ammonia at the F2 biomass minimum. That value is one attainable witness. The closed-outlet and matched runs have no diversion variables.
* The solver rescales each row by the maximum of one, the absolute right-hand side and the largest absolute coefficient. Both solver feasibility tolerances are 1e-10. Multipliers are returned to original units. The checks cover original balances, bounds, credit identities, dual signs, stationarity, complementarity and objective agreement. Section S12 gives the difference-interval convention. The G2 infeasibility check also uses the analytical ceiling. No general exact infeasibility certificate is claimed for solver status codes.
* Printed nonzero entries are compared at half the last displayed unit, with a small floating-point allowance. Printed zero entries allow 1e-8. Figure data use absolute tolerances of 2e-6 for Figures 2–4, where plotting code uses rounded intermediate values, and 1e-8 for Figure 5. See `comparisons.csv` for individual tolerances and differences. Outcomes depend on model assumptions rather than a statistical uncertainty distribution.
* `solver_log.csv` contains every LP status and the certificate diagnostics for successful runs. `primal.npz` and `dual.npz` contain detailed vectors for successful runs outside the 144-setting grid. Read with `numpy.load(..., allow_pickle=False)` and the row's tag. Dual entries concatenate equality, inequality, lower-bound and upper-bound marginals. `columns.csv` indexes variables from zero. Only models with an outlet use the final ten columns. Energies are EJ/year and credits are Mt petroleum-displacement proxy/year.

## Code provenance

The preserved four-arm solver, cellwise policy validator and primal–dual checker are `archive/run_pilot.py`, `archive/validate_independent.py` and `certify.py`. The historical policy-construction function is in `archive/cases.py`. The main solver driver adapts the archived scaling, tolerances and verification logic to a common interface. The report loader and physical matrix builder were reconstructed and tested against the archived numerical matrices. The S13 implementation was independently recreated from the published formulation and the archived benchmark constraints. The historical S13 execution script was unavailable. No selected primal solution is used to set the numerical model inputs.

The code contains no upstream GET program, original report CSVs or third-party licensing grant. See [INPUTS.md](INPUTS.md) for provenance and scope.
