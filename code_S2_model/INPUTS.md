# Numerical inputs and provenance

The calibration uses the 2050 reference state associated with the [GET-v11 repository version cited in the article](https://github.com/fayaskanchiralla/Global-Energy-Transition-model-v11/commit/cc5ee5ac5ec914d52f676a7cd6136d3c6cd9b639). The reference to a repository version identifies the upstream model. It does not establish that a new upstream run will produce the archived tables.

## Report-based reconstruction

The four files in the table must be in one folder. Their original byte digests are in `sources.json`. Keep the original line endings and decimal representation. The two ancillary files encode regional reference biomass and supply restrictions. Two 2050 reports alone do not provide the 2040-based supply limits.

| File | Use |
|---|---|
| report_transport_energy_2050.csv | Sector totals, petroleum and methanol by mode, pilot margins and legacy road bounds |
| report_en_conv_2050.csv | Reference feed withdrawal, refinery input and crude supply bounds, regional biomass check |
| regional_resource_interface.csv | Frozen regional biomass totals, cross-checked against the conversion report |
| tier_ramp_screen.csv | Each grade's supply limit, checked against the smaller of its 2050 potential and 2040 supply times 1.1 to the tenth power plus 4 EJ/year |

The report reader uses the archived parsing convention. Sector totals accumulate all petroleum observations in the selected modes in CSV order. Individual mode limits use engine type 0. The reconstructed pilot margin is petroleum plus ship methanol minus 0.05 times the sum of the four ship fuels LCH4, LH2, CH2 and NH3 in the same mode and engine group. All 60 margins and all bounds match the stored matrices. No small positive limit is truncated.

## Compact regional file

`regional_inputs.json` stores annual energy values in EJ/year. The global keys `aviation` and `shipping` are reference petroleum totals. Each entry in `region` has the fields below.

| Field | Definition |
|---|---|
| B0 | Reference biomass supplied |
| s | Three biomass grade ceilings, bio1 through bio3 |
| b | Maximum reduction in reference methanol feed |
| q, rho | Maximum refinery input reduction and three crude-grade reductions |
| a | Four aviation petroleum displacement bounds |
| u | Six shipping methanol withdrawal bounds |
| petro | Six nonnegative petroleum quantities, negated to obtain lower bounds on signed changes |
| pilot | Six right-hand sides for equation S6 |
| road | Regional road outlet limit used only for the separate S7 comparison |

Mode and region order are fixed in `inputs.py`. Aviation modes are short, medium and long passenger flights and freight. Shipping modes are containers, bulk cargo, oil tankers, gas tankers, short-distance cargo and other freight. The ten regions are AFR, CPA, EUR, FSU, LAM, MEA, NAM, PAO, PAS and SAS.

## Fixed parameters and checks

`coefficients.json` records the archived FT, methanol and Pathway 2B process parameters and the legacy S7 jet-delivery floor. That floor is an inherited design input. The six-case sector floors are computed separately. Energy conversion ratios are per unit feed. Acetic acid is kg/GJ. The ammonia, auxiliary diesel and proxy conventions follow Table S4 and Section S2.

`model.py` states the aggregate reference constants at full precision for the analytical mode. The regional mode independently checks them against the input totals. Model fingerprints are computed over the ordered variable names, objective and credit vectors, bounds, coefficients and right-hand sides. Signed zeros are normalized and missing bounds are represented as floating-point NaN for hashing only. `matrix_digests.json` was generated from the archived numerical cases. These fingerprints exclude administrative metadata.

The compact file omits raw GET-v11 source files and reports. The numerical scope starts from the saved operating state. No re-estimation of process yields or simulation of the upstream investment pathway is included.
