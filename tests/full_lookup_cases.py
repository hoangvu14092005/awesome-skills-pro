"""Task-shaped queries and the first-choice specialist expected from Full."""

CASES = (
    ("swiftui-frame-hitches", "engineering", "diagnose",
     "openai-build-ios-apps-ios-ettrace-performance",
     "Profile iOS SwiftUI frame hitches with ettrace on a physical iPhone"),
    ("swiftui-view-invalidation", "engineering", "implement",
     "openai-build-ios-apps-swiftui-performance-audit",
     "Audit SwiftUI performance and shrink repeated view invalidation during scrolling"),
    ("vercel-request-traces", "engineering", "diagnose",
     "openai-vercel-observability",
     "Use Vercel observability to trace slow serverless requests and errors"),
    ("android-startup-jank", "engineering", "diagnose",
     "openai-test-android-apps-android-performance",
     "Test Android apps for performance regressions with cold-start timing and frame jank"),
    ("signup-browser-traces", "engineering", "review",
     "addy-browser-testing-with-devtools",
     "Review signup browser testing with Chrome DevTools traces and console output"),
    ("dashboard-keyboard-access", "engineering", "review",
     "addy-accessibility-engineering",
     "Review accessibility engineering for a keyboard-only dashboard including focus order"),
)
