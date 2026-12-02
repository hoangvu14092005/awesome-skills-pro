"""A small deterministic experiment with an actual trained one-dimensional rule."""
from __future__ import annotations

import platform
import random
from pathlib import Path

from .core import digest

DATA_VERSION = "synthetic-offset-threshold/v1"
MODEL_VERSION = "empirical-threshold/v1"


def smoke(seed):
    rng = random.Random(seed)
    samples = [(value, int(value >= 18)) for value in range(-48, 48)]
    rng.shuffle(samples)
    train, holdout = samples[:64], samples[64:]
    majority = int(sum(label for _, label in train) > len(train) / 2)

    def correct(samples, predict):
        return sum(predict(value) == label for value, label in samples)

    candidates = sorted({value for value, _ in train} | {max(value for value, _ in train) + 1})
    threshold = max(candidates, key=lambda t: (correct(train, lambda value: int(value >= t)), -t))
    baseline = correct(holdout, lambda value: majority)
    trained = correct(holdout, lambda value: int(value >= threshold))
    return {"hypothesis": "A trained threshold beats the train-majority baseline on the held-out split.",
            "dataset": {"version": DATA_VERSION, "license": "generated integers", "train": len(train),
                        "holdout": len(holdout), "split": "seeded Random.shuffle; first 64 train"},
            "seed": seed, "model": {"version": MODEL_VERSION, "threshold": threshold},
            "code_sha256": digest(Path(__file__).read_bytes()), "python": platform.python_version(),
            "metric": "holdout_accuracy", "baseline": {"rule": "train majority", "label": majority,
            "correct": baseline, "value": baseline / len(holdout)},
            "candidate": {"correct": trained, "value": trained / len(holdout)},
            "hypothesis_supported": trained > baseline, "stop": "one bounded train/holdout comparison",
            "limits": ["Synthetic noiseless toy data, one split and one seed; no production conclusion."]}
