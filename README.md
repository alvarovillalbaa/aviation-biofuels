# Aviation biofuels

[AE-09 · Supply, lifecycle emissions and energy cost](studies/AE-09/README.md)
compares three potential blend pathways. The continuous follow-up corrects
a decision error exposed by the original grid. The original cases and
30% mixture cards remain available for the AE-03 comparison.

## Replay

Run both checks from the repository root with Python 3.12.

```sh
python3.12 -B studies/AE-09/run.py --verify
python3.12 -B studies/AE-09/blend.py --verify
```

All inputs are local. This research offers no fuel approval or procurement
decision.
