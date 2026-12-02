# Performance and profiling

- **Input** A slow or costly path, representative workload and decision metric.
- **Output** Comparable baseline and follow-up measurements with limits.
- **Owner** Coordinator.
- **Dependency** Runnable baseline, target environment and a project profiler or benchmark tool.
- **Exit** Measurements support the recommended intervention, or a precise environmental block is recorded.

Agree on workload, data volume, environment, concurrency and metric before changing code. Use identical inputs for baseline and candidate. Separate cold start, warm-up and steady state where useful. Take multiple samples and report spread, sample count and errors with any percentile. Use a CPU/allocations profile, browser trace, DB query plan or service metrics to isolate the bottleneck. Keep time, memory, throughput and user-facing correctness in view.

Change one relevant factor. Measure the same cases again and inspect for tradeoffs such as load amplification, memory growth or correctness drift. When feasible retain a threshold-based regression check in the project. Otherwise keep a repeatable command and sample data recipe. For an existing benchmark with case-level results, the paired-evaluation helper can quantify differences on matching cases.
