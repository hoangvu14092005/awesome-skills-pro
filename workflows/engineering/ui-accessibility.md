# Frontend and accessibility

- **Input** User journeys, existing design conventions and target viewports.
- **Output** Implemented state/interaction matrix and observable accessibility evidence.
- **Owner** Coordinator.
- **Dependency** Existing UI conventions and browser access for runtime verification.
- **Exit** The main journey works with keyboard and relevant viewports, or missing observations are recorded.

1. Identify the user's main action and state transitions. Design loading, empty, error, success and disabled states where applicable, including retry and cancellation. Reuse native controls, semantic elements and the project's tokens. Label inputs visibly and connect descriptions and errors programmatically.
2. Check focus order, visible focus, escape/dismiss behavior, focus restoration, error announcements, repeated actions and readable names. Verify text contrast, text reflow and reduced motion when relevant. For dialogs include keyboard entry, focus containment and return to trigger. Support zoom and narrow viewports.
3. Pair an available automated accessibility scan with a walkthrough of the main keyboard journey. Inspect the resulting accessible names and roles. A scan finding no violations covers only its rules and observed page state. Record viewport, browser, state and relevant test gaps.
4. Add executable regression checks for changed behavior the project can observe. Use browser validation to collect actual runtime evidence for a consequential journey.
