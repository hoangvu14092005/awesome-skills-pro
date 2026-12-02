# Browser runtime validation

- **Input** Runnable UI, expected journey, fixture and target browser.
- **Output** Reproduction steps, observations and one bounded regression case.
- **Owner** Coordinator.
- **Dependency** Authorized Codex browser or a project browser test runner.
- **Exit** The changed flow was observed in a real browser, or the missing environment is recorded.

Start the project's documented local entry point. Fix the browser, viewport, test fixture and expected observations before comparing runs. Recreate the failure using normal interactions. Inspect DOM state, accessible roles, console errors and the requests that explain the issue. Use a local fixture or mocked dependency already supported by the project to control error cases. Keep identifying information, session tokens and request bodies with secrets out of evidence.

Use a supported timeout and wait for an observable condition. Capture concrete outputs such as accessible button names, visible status, selected request status and relevant timing. Verify the main success path and one representative failure or retry. Preserve a trace or screenshot only when it helps reproduce the behavior. For visual changes test a desktop and mobile viewport where relevant. If browser tooling is missing, record that explicitly and verify the independent code path.
