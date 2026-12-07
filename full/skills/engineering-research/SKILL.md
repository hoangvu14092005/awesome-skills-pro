---
name: engineering-research
description: "Use for software implementation, bug fixes, technical research briefs, evidence reviews, and turning findings into tested software changes. Also use for named public research databases, equity analysis or specifically requested business, design and connector workflows. Covers sửa lỗi, triển khai tính năng, nghiên cứu kỹ thuật, và dùng bằng chứng để sửa code."
---

Choose the next action from the requested deliverable and the evidence already available.

- Engineering: use `diagnose` when the cause is unclear and `implement` when the expected behavior and affected code are understood. Use `design`, `review`, `map`, `plan` or `evaluate` when the user needs that outcome. For a small repair, reproduce the issue, make the smallest complete change, and run a check that would catch it again.
- Research: use `evidence` for a source-backed answer, `literature` for a body of studies, `recent` for a time-bounded search, or `evaluate` for a comparison with explicit criteria. Reuse supplied primary sources when they answer the question. Report source, access date and limits for consequential claims.
- Hybrid: when evidence determines what to build, start with `find hybrid evidence`. Record source → decision → testable acceptance criterion before calling `find hybrid implement`. Reuse the recorded evidence and run the tests against those criteria.

From the task workspace, run `python -B "<skill-dir>/select_skill.py" find MODE INTENT "domain terms" --apply` using the installed absolute path. Omit the query for the standard method. For a specific technology use concise English terms and include a named method when the request names one. Lookup and checksum-verified reading happen in one call. If the result does not fit, run `find` without `--apply`, then `read ID` for a suitable candidate using the same task authorization. Use `read ID` to consult a selected method's full text when the short guidance is insufficient.

Keep one coordinator and one plan for long work. Reuse the selected method until the phase or required expertise changes. When practical, combine lookup and initial inspection, read targeted sections, and reuse earlier results. When blocked, record the missing input, tool or permission and continue independent work. Report executed checks, results and remaining gaps. Selection is read-only and grants no authority to run installers, nested orchestration, recurring jobs or external actions.

For conditional specialists include the named service/domain and exact operation in the query (e.g. “Dropbox share”, “equity DCF model builder”). Repeat `--allow SCOPE` only for a matching authorized action and available resource: public-query (public data lookup), private-read (authorized private inputs), external-write, external-delete, external-share, billing-operation or system-change. Scope flags attest existing task authorization; credentials alone grant none. Match the target, recipient, operation and budget before any effect. For local analysis/drafts keep external actions out of scope. The helper returns guidance only; enforce host approval and scope again at execution.

For requests to simplify or reuse existing code choose engineering minimize. A connected-diff review, whole-repo audit or shortcut ledger can use change-review, repo-audit or debt respectively. Scope Ponytail to the current deliverable. Preserve existing requirements and use no upstream session hooks or config writes.
