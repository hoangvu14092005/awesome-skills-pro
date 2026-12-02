# AI/ML method selection

- **Input** Task, data modality and quantity, existing baseline, model and serving constraints.
- **Output** Method and comparison plan with training, evaluation and inference decisions.
- **Owner** Coordinator.
- **Dependency** Evidence from the research gate and the experiment protocol.
- **Exit** The smallest viable method serves the goal and has a fair, bounded evaluation.

Match the baseline to the data and metric. Separate data preparation, training, evaluation and inference decisions. For learning, check label quality, leakage, duplicates and split by unit of generalization; place all preprocessing learned from data inside training. Explain whether classical models, prompting, retrieval, adaptation or training are suitable. If comparing model architecture, optimizer, batch size, fine-tuning or quantization, hold unrelated variables fixed and record model/dataset versions and rights.

For evaluation choose representative slices, a held-out set, metrics that match the decision and uncertainty estimates when needed. For serving account for latency and throughput under the same batching, context length and load, with resource ceilings and behavior on failures. Assess accuracy changes when optimizing inference. Report skipped accelerator checks as unavailable or unverified and preserve realistic replication instructions.
