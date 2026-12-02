# Plan

- **Input** User outcome, limits, accepted criteria and observed baseline.
- **Output** One task plan with a next action and a stage.
- **Owner** Coordinator.
- **Dependency** State workflow for a durable task.
- **Exit** Each criterion has an ID, expected observation and planned artifact.

Use the short route for one localized, reversible change, lookup or check. Use durable state for several dependent steps, decisions that need sources, an experiment, a material migration, or work that must resume. Record the testable end result before breaking work into vertical slices. Put risky integration and learning steps early. Give each slice a concrete write scope and a verification command or observable result. Keep design facts and sources in findings and execution history in progress. Revise the plan when evidence changes a decision. Use one set of criteria throughout.

If delegation is allowed, assign independent evidence-gathering or non-overlapping write scopes. Provide the task goal, IDs and destination directory. The worker returns artifact paths, test evidence and blockers. The coordinator verifies worker output, integrates it and writes the plan. Escalate conflicting constraints or irreversible decisions to the user; record other assumptions and proceed.
