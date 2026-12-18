# AE-09 · Which biofuel blend makes the biggest difference?

**Used cooking oil HEFA wins the base constrained case.** Its modeled
29.18% volume blend reduces lifecycle emissions by 24.13% at fixed
delivered energy. At equal blend volume, forestry-residue Fischer–Tropsch
(FT) instead gives the biggest reduction on the reference intensities.
The distinction comes from supply and cost constraints.

## Why the first ranking failed

The first comparison permitted 0%, 10%, 30% and 50% volume blends. It
selected 10% FT with an 8.84% reduction. But the earlier 20% HEFA pilot
had already achieved 16.50%, and 20% was missing from the main grid.
The grid winner gives a misleading answer to the continuous question.
We retained [all 60 cases](result.json), including 27 failures, then
registered a [separate refinement](blend-protocol.json).

For one million MJ at a maximum 35% cost premium, the [continuous result](blend-result.json)
is as follows. Each pathway draws from a separate supply scenario.

| Pathway | Reference intensity, gCO₂e/MJ | Volume blend | Reduction | Binding constraint |
|---|---:|---:|---:|---|
| Used cooking oil HEFA | 13.9 | 29.18% | 24.13% | Feedstock |
| Forestry FT | 8.3 | 18.36% | 16.26% | Cost |
| Forestry isobutanol to jet (ATJ) | 23.8 | 27.68% | 19.86% | Cost |

Reducing the assumed FT cost from €2.40/kg to €1.35/kg moves the optimum
to 50% FT and 44.69% reduction. Cutting available used oil by 75% makes
ATJ the winner at 19.86%. Assuming €1.20/kg ATJ instead yields a 50% ATJ
blend with a 36.10% reduction. Increasing hypothetical FT process emissions
to 24 gCO₂e/MJ reverses the equal-volume preference. Engineering priorities
depend on the binding constraint. Quantifying usable yield under limited
oil supply and lowering the cost of residue conversion warrant different
experiments.

## Method and evidence

The [ICAO March 2024 CORSIA tables 1–3](https://www.icao.int/sites/default/files/sp-files/environmental-protection/CORSIA/Documents/CORSIA_Eligible_Fuels/ICAO%20document%2006%20-%20Default%20Life%20Cycle%20Emissions%20-%20March%202024.pdf)
provide the three global reference lifecycle intensities.
[ICAO's worked baseline](https://www.icao.int/sites/default/files/sp-files/environmental-protection/CORSIA/Documents/CORSIA%20Brochure/2023%20Edition/CORSIA-Leaflet2023-EN-WEB-9.pdf)
provides the conventional 89 gCO₂e/MJ comparison.
[ICAO's process table](https://www.icao.int/SAF/saf-conversion-processes)
motivates the 50% ceiling for the A1, A2 and A5 pathways considered.
These historical reference values do not qualify a fuel, batch, engine,
or present-day emissions credit. Density, lower heating value, price,
yield and supply are authored sensitivity inputs dated 13 December 2026.

Assume additive volume and a fixed energy requirement. Weight lifecycle
intensity by energy share. Use masses to compute cost. Divide the required
biofuel mass by assumed net product yield to estimate feedstock. An
independent Decimal mass-ratio calculation checks the volume formulation.
In energy-share coordinates, cost premium and feedstock requirement are
linear, and all three alternatives lower intensity. The minimum of the
three limits therefore gives the exact constrained optimum.
[The refinement](blend.py) verifies this solution by bisection in volume
coordinates against the original evaluator.

AE-03 receives the base 30% mixture properties via the `main.comparators`
object. Its engine study is conditional on compatibility, irrespective of
these supply and price failures. The next comparison needs supplier-specific
traceability, conversion energy, process hydrogen source, allocation,
local land-use effects and full property testing before interpreting the
results as real production improvements.

## Reproduction

From this directory, run `python3.12 -B run.py --verify`. The command recomputes
the pilot and main results, checks the registered invariants and compares all
bytes with [the first capture](result.json). The [protocol](protocol.json)
precedes that capture. The result records SHA-256 digests of the local inputs.
The calculations use the Python standard library offline. Each sensitivity case
is a point in the specified grid. Repeated conditions provide no additional
independent measurements.

Also run `python3.12 -B blend.py --verify` to check the original digest
and all 15 continuous optima.
