"""Compare single-source blends on a matched LHV energy budget."""

from decimal import Decimal
from math import isclose
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PLAN = json.loads((HERE / "protocol.json").read_bytes())
INPUTS = [Path(__file__).resolve(), HERE / "protocol.json"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(data):
    return (json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n").encode()



def blend(name, spec, fraction):
    require(0 <= fraction <= 0.5, "outside comparison envelope")
    jet = PLAN["pathways"]["jet"]
    mj = PLAN["fleet_MJ"]
    # Component masses per cubic metre of mixture, assuming additive volumes.
    bio = spec["kg_m3"] * fraction
    fossil = jet["kg_m3"] * (1 - fraction)
    total = bio * spec["MJ_kg"] + fossil * jet["MJ_kg"]
    share = bio * spec["MJ_kg"] / total
    lca = share * spec["gCO2e_MJ"] + (1 - share) * jet["gCO2e_MJ"]
    volume = mj / total
    cost = volume * (bio * spec["EUR_kg"] + fossil * jet["EUR_kg"])
    reference = mj * jet["EUR_kg"] / jet["MJ_kg"]
    premium = cost / reference - 1
    feed = volume * bio / spec["yield_kg_kg"]
    failures = []
    if feed > spec["feedstock_kg"]:
        failures.append("feedstock")
    if premium > PLAN["max_premium_fraction"]:
        failures.append("cost")
    row = dict(path=name, volume_fraction=fraction, energy_fraction=share, m3=volume,
               density_kg_m3=bio + fossil, LHV_J_kg=total * 1e6 / (bio + fossil),
               gCO2e_MJ=lca, reduction_pct=100 * (1 - lca / jet["gCO2e_MJ"]),
               EUR_kg=cost / (volume * (bio + fossil)), cost_EUR=cost,
               premium_pct=premium * 100, feedstock_kg=feed, failed=failures)
    audit(row, spec, jet)
    return row


def audit(row, spec, jet):
    # Reconstruct using the mass ratio rather than unit mixed volume.
    def d(x):
        return Decimal(str(x))

    x = d(row["volume_fraction"])
    ratio = x / (1 - x) * d(spec["kg_m3"]) / d(jet["kg_m3"])
    f = d(PLAN["fleet_MJ"]) / (d(jet["MJ_kg"]) + ratio * d(spec["MJ_kg"]))
    b = f * ratio
    carbon = (b * d(spec["MJ_kg"]) * d(spec["gCO2e_MJ"]) +
              f * d(jet["MJ_kg"]) * d(jet["gCO2e_MJ"]))
    expected = {"m3": f / d(jet["kg_m3"]) + b / d(spec["kg_m3"]),
                "gCO2e_MJ": carbon / d(PLAN["fleet_MJ"]),
                "cost_EUR": f * d(jet["EUR_kg"]) + b * d(spec["EUR_kg"]),
                "feedstock_kg": b / d(spec["yield_kg_kg"]),
                "LHV_J_kg": d(PLAN["fleet_MJ"]) * 1000000 / (f + b)}
    for key, value in expected.items():
        require(isclose(row[key], float(value), rel_tol=1e-10), key)
    require(isclose(row["density_kg_m3"] * row["m3"], float(f + b), rel_tol=1e-10), "mass")


def campaign(pilot):
    grid = PLAN["pilot_volume_fraction" if pilot else "main_volume_fraction"]
    rows, winners, leaders, export = [], {}, {}, {}
    for case, changes in PLAN["scenarios"].items():
        if pilot and case != "base":
            continue
        block = []
        for name, card in PLAN["pathways"].items():
            if name == "jet":
                continue
            for x in grid:
                row = blend(name, card | changes.get(name, {}), x)
                block.append(row | {"case": case})
                if x == 0.3 and case == "base":
                    export[name] = {k: row[k] for k in ("volume_fraction", "density_kg_m3",
                                                        "LHV_J_kg", "EUR_kg", "gCO2e_MJ")}
        rows.extend(block)
        best = min((r for r in block if not r["failed"]), key=lambda r: r["gCO2e_MJ"])
        winners[case] = [best["path"], best["volume_fraction"], round(best["reduction_pct"], 3)]
        leaders[case] = {str(x): min((r for r in block if r["volume_fraction"] == x),
                                     key=lambda r: r["gCO2e_MJ"])["path"] for x in grid if x}
    require(len(rows) == (6 if pilot else 60), "scheduled denominator")
    return {"summary": {"scheduled": len(rows), "failed": sum(bool(r["failed"]) for r in rows),
                        "constrained": winners, "lowest_intensity": leaders},
            "rows": rows, "comparators": export}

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
    path = HERE / "result.json"
    payload = encode(data)
    if args.capture:
        with path.open("xb") as file:
            file.write(payload)
    require(path.read_bytes() == payload, "replay differs from first capture")
    print(json.dumps(data["main"]["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
