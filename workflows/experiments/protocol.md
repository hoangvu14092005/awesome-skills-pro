# Experiments and reproducibility

- **Input** Hypothesis, baseline, metric, data rights, runtime budget and stop conditions.
- **Output** `experiment_report` with commands, observations and reproducibility metadata.
- **Owner** Coordinator.
- **Dependency** A permitted runner, the selected data and compute.
- **Exit** Results support or fail to support the hypothesis according to the declared design.

Write a falsifiable hypothesis and make success, failure, budget, stopping and interpretation explicit. Freeze baseline and candidate settings before running. Record code revision or hash, platform/tool versions, model/config, dataset version and usage rights, data split, seed, metric and resource bounds. Establish a baseline with the same split, workload and measurement path. Prefer a CPU pilot for setup and correctness. Then execute only authorized comparisons. Capture exact commands, output, time and failures. Record negative results. Give ranges or repeat trials when the conclusion depends on variability. Preserve only permitted artifacts.

Run the included keyless local experiment with `cer.py experiment-smoke --seed 42`. It actually trains a rule on a seeded train split and compares held-out accuracy to a train-majority baseline. Start a larger report from `templates/experiment-report.md`. Outside the toy case a computed result must come from the requested environment. Mark unavailable resources as blocked and record independently verified preparation.
