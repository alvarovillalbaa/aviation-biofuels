"""Find the exact constrained optimum between the pre-existing blend grid points."""

from fractions import Fraction
import run as grid
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PLAN = json.loads((HERE / "blend-protocol.json").read_bytes())
INPUTS = [Path(__file__).resolve(), HERE / "blend-protocol.json"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(data):
    return (json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n").encode()


PARENT = HERE / "result.json"
INPUTS.extend([PARENT, HERE / "run.py", HERE / "protocol.json"])
require(digest(PARENT) == PLAN["parent_sha256"], "parent result binding")
ARCHIVE = json.loads(PARENT.read_bytes())
require(digest(HERE / "protocol.json") == ARCHIVE["inputs_sha256"]["studies/AE-09/protocol.json"],
        "parent protocol")
require(digest(HERE / "run.py") == ARCHIVE["inputs_sha256"]["studies/AE-09/run.py"], "parent code")


def q(x):
    return Fraction(str(x))


def optimize(case, name, card):
    jet = grid.PLAN["pathways"]["jet"]
    base = q(jet["EUR_kg"]) / q(jet["MJ_kg"])
    premium = q(card["EUR_kg"]) / q(card["MJ_kg"]) / base - 1
    bio_density = q(card["kg_m3"]) * q(card["MJ_kg"])
    jet_density = q(jet["kg_m3"]) * q(jet["MJ_kg"])
    require(premium > 0 and jet["gCO2e_MJ"] > card["gCO2e_MJ"], "monotonic domain")
    # At equal MJ, both feedstock and incremental cost are linear in the bioenergy share.
    limits = {"cost": q(grid.PLAN["max_premium_fraction"]) / premium,
              "feedstock": q(card["feedstock_kg"]) * q(card["yield_kg_kg"]) *
                           q(card["MJ_kg"]) / q(grid.PLAN["fleet_MJ"]),
              "blend": bio_density / (bio_density + jet_density)}
    share = min(limits.values())
    x = share * jet_density / ((1 - share) * bio_density + share * jet_density)
    reduction = 100 * share * (1 - q(card["gCO2e_MJ"]) / q(jet["gCO2e_MJ"]))
    lo, hi = 0, .5
    for _ in range(52):
        mid = (lo + hi) / 2
        if grid.blend(name, card, mid)["failed"]:
            hi = mid
        else:
            lo = mid
    observed = grid.blend(name, card, lo)
    require(not observed["failed"] and abs(float(x) - lo) < 1e-10, "independent cap")
    require(abs(float(reduction) - observed["reduction_pct"]) < 1e-10, "reduction")
    discrete = max(r["reduction_pct"] for r in ARCHIVE["main"]["rows"]
                   if r["case"] == case and r["path"] == name and not r["failed"])
    require(float(reduction) + 1e-10 >= discrete, "discrete result dominated continuous")
    return {"case": case, "path": name, "exact_volume_fraction": str(x),
            "volume_pct": round(float(x) * 100, 4), "reduction_pct": round(float(reduction), 4),
            "binding": [k for k, v in limits.items() if v == share]}


def campaign(pilot):
    rows, leaders = [], {}
    for case, changes in grid.PLAN["scenarios"].items():
        if (case == "base") != pilot:
            continue
        block = [optimize(case, name, card | changes.get(name, {}))
                 for name, card in grid.PLAN["pathways"].items() if name != "jet"]
        leaders[case] = max(block, key=lambda r: r["reduction_pct"])["path"]
        rows.extend(block)
    require(len(rows) == (3 if pilot else 12), "all paths")
    return {"summary": {"winners": leaders}, "rows": rows}

def main():
    parser = argparse.ArgumentParser(description=PLAN["hypothesis"])
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("pilot", "capture", "verify"):
        mode.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    bindings = {str(f.relative_to(REPO)): digest(f) for f in INPUTS}
    data = {"study": PLAN["study"], "version": PLAN["version"], "inputs_sha256": bindings,
            "evidence": PLAN["evidence"], "pilot": campaign(True)}
    if args.pilot:
        print(json.dumps(data["pilot"]["summary"], sort_keys=True))
        return
    data["main"] = campaign(False)
    require(bindings == {str(f.relative_to(REPO)): digest(f) for f in INPUTS}, "inputs changed")
    path = HERE / "blend-result.json"
    payload = encode(data)
    if args.capture:
        with path.open("xb") as file:
            file.write(payload)
    require(path.read_bytes() == payload, "replay differs from first capture")
    print(json.dumps(data["main"]["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
