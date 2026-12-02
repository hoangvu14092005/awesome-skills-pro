"""Report paired per-case effects and deterministic bootstrap uncertainty."""
from __future__ import annotations

import math
import random
import statistics

from .core import digest, fail_if, parse_json


def results(path):
    maximum = 8 * 1024 * 1024
    with path.open("rb") as stream:
        raw = stream.read(maximum + 1)
    fail_if(len(raw) > maximum, "evaluation input exceeds the 8 MiB limit")
    rows = parse_json(raw.decode("utf-8"))
    fail_if(not isinstance(rows, list) or not 2 <= len(rows) <= 20000,
            "each evaluation input must contain between 2 and 20,000 cases")
    by_id = {}
    for row in rows:
        fail_if(not isinstance(row, dict), "expected one object per case")
        key, score, label = row.get("id"), row.get("score"), row.get("slice", "all")
        fail_if(not isinstance(key, str) or not key.strip() or len(key) > 200, "invalid case ID")
        fail_if(type(score) not in (int, float) or abs(score) > 1e100 or not math.isfinite(score),
                f"finite score required for {key}")
        fail_if(not isinstance(label, str) or not label.strip() or len(label) > 200, "invalid slice label")
        fail_if(key in by_id, f"duplicate case ID: {key}")
        by_id[key] = (float(score), label)
    return by_id, digest(raw)


def summary(values):
    return {"cases": len(values), "effect": statistics.fmean(values),
            "better": sum(v > 0 for v in values), "worse": sum(v < 0 for v in values),
            "equal": sum(v == 0 for v in values)}


def evaluate(baseline, candidate, direction, min_effect, seed, resamples):
    fail_if(direction not in ("higher", "lower"), "invalid evaluation direction")
    before, before_sha = results(baseline)
    after, after_sha = results(candidate)
    fail_if(before.keys() != after.keys(), "baseline and candidate must have matching case IDs")
    fail_if(not math.isfinite(min_effect) or min_effect < 0, "minimum effect must be finite and nonnegative")
    fail_if(not 100 <= resamples <= 10000 or len(before) * resamples > 5000000,
            "bootstrap budget exceeded; use 100–10,000 resamples and at most 5 million draws")
    slices = {}
    changes = []
    sign = 1 if direction == "higher" else -1
    for key in sorted(before):
        old, label = before[key]
        new, other_label = after[key]
        fail_if(label != other_label, f"slice differs for case {key}")
        effect = (new - old) * sign
        changes.append(effect)
        slices.setdefault(label, []).append(effect)
    rng = random.Random(seed)
    distribution = sorted(statistics.fmean(rng.choices(changes, k=len(changes))) for _ in range(resamples))
    low, high = (distribution[round((resamples - 1) * p)] for p in (0.025, 0.975))
    all_results = summary(changes)
    if not any(changes):
        assessment = "no_observed_effect"
    elif low >= min_effect and low > 0:
        assessment = "threshold_supported"
    elif high < min_effect:
        assessment = "below_threshold"
    else:
        assessment = "inconclusive"
    return {"schema_version": 1, "cases": len(changes), "direction": direction, "min_effect": min_effect,
            "effect": all_results["effect"], "interval_95": [low, high], "assessment": assessment,
            "counts": {key: all_results[key] for key in ("better", "worse", "equal")},
            "slices": {key: summary(values) for key, values in sorted(slices.items())},
            "seed": seed, "resamples": resamples, "interval_method": "paired case percentile bootstrap",
            "input_sha256": {"baseline": before_sha, "candidate": after_sha},
            "limits": "Case-level interval assumes independent, representative held-out observations."}
