# Paired evaluation and reproducibility

- **Input** Baseline and candidate result arrays for matching held-out case IDs.
- **Output** Per-case paired effect, uncertainty estimate, slice counts and a reproducibility receipt.
- **Owner** Coordinator.
- **Dependency** Python and comparable outputs from real runs.
- **Exit** Every case aligns, and interpretation uses the predeclared metric and effect threshold.

Choose a metric with a declared direction and meaningful minimum improvement before reviewing results. Keep prompts, seed, splits, model configuration, tool versions and compute limits in the experiment report. Export matching case IDs, finite scores and optional slice labels from each run.

Run `cer.py evaluate BASELINE.json CANDIDATE.json --direction higher --min-effect 0.02 --seed 42`. For lower-is-better metrics use `--direction lower`. Keep the resulting receipt beside the experiment. Inspect per-slice counts and direction, plus wins and regressions. Compare missing or failed case counts before calculating estimates. The bootstrap interval estimates uncertainty under independent cases; clustered or correlated data need a method that respects the grouping. A tiny or synthetic sample is useful for a smoke check and requires a larger representative test for important decisions.

Each file is a JSON array with at least two cases, for example `[{"id":"A","score":0.5,"slice":"short"},{"id":"B","score":0.7,"slice":"long"}]`. Use the same IDs and slice labels in the candidate file. The receipt includes both input checksums so the comparison can be replayed.
