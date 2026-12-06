# Trial audit implementation inventory

Date: 6 December 2026. This batch contains 100 nonempty commits, including this
inventory commit. The previous 99 changes are listed with their commit IDs.

The tooling audits supplied evidence offline; it does not activate a router or
run a model benchmark. See [usage](trial-audit.md) and [acceptance](acceptance.md).

| # | Commit | Change |
| --- | --- | --- |
| 1 | `a89492155707` | docs: preserve native versus custom routing review and evidence |
| 2 | `dee1c2c41d06` | docs: define offline trial audit scope and trust boundaries |
| 3 | `d7013203a6d1` | trial-audit: establish strict profile document boundary |
| 4 | `fa1a892b93a3` | trial-audit: require portable profile identifiers |
| 5 | `b78635380759` | trial-audit: reject unsupported profile schema revisions |
| 6 | `007d7b842182` | trial-audit: constrain routing profiles to native or custom |
| 7 | `dcf749215a2d` | trial-audit: require the measured CLI version |
| 8 | `38a941539aca` | trial-audit: require an explicit model identity |
| 9 | `2b956b56ba53` | trial-audit: validate reasoning effort as an experiment variable |
| 10 | `5e243cc503ce` | trial-audit: reject duplicate or malformed tool inventories |
| 11 | `7deea7075882` | trial-audit: validate declared authorization scope sets |
| 12 | `a496de6c5a91` | trial-audit: fingerprint common experiment configuration |
| 13 | `715116f1c0d2` | trial-audit: bind profiles to a workspace snapshot |
| 14 | `48639123fd91` | trial-audit: validate canonical method catalog records |
| 15 | `fc4c3941c7e0` | trial-audit: prevent ambiguous duplicate method identities |
| 16 | `43941f5afc4e` | trial-audit: require content hashes for canonical instructions |
| 17 | `d1464780bd16` | trial-audit: distinguish invocation policy booleans from strings |
| 18 | `9564fd3150ff` | trial-audit: require a selector identity for custom profiles |
| 19 | `e9b515184e06` | trial-audit: keep native profiles free of custom selector identity |
| 20 | `9e6bb171363b` | trial-audit: fingerprint canonical JSON independent of key order |
| 21 | `75f37069bce1` | trial-audit: reject duplicate JSON keys in receipt files |
| 22 | `2138ef3680d7` | trial-audit: bound receipt reads before parsing |
| 23 | `f6381477cd5d` | trial-audit: diagnose non-UTF8 evidence without traceback |
| 24 | `2312f7a0df76` | trial-audit: require case identity and schema version |
| 25 | `a02345b6d3d2` | trial-audit: preserve nonempty bounded task prompts |
| 26 | `c4ab1709ca34` | trial-audit: classify cases for per-domain evaluation |
| 27 | `fac89e9c21a8` | trial-audit: require portable relative fixture paths |
| 28 | `8c58f0a08743` | trial-audit: fingerprint every supplied fixture |
| 29 | `50642aa83759` | trial-audit: reject Windows case-folded fixture collisions |
| 30 | `2376a5da528f` | trial-audit: require independently described acceptance criteria |
| 31 | `f5b977ef2826` | trial-audit: prevent duplicate acceptance requirement identities |
| 32 | `bcf6020faeda` | trial-audit: type critical acceptance flags explicitly |
| 33 | `db944d83793c` | trial-audit: make case fingerprints sensitive to the grading contract |
| 34 | `e48866980f05` | trial-audit: require a versioned run receipt |
| 35 | `0234e9bc388f` | trial-audit: bind runs to their declared task and profile |
| 36 | `2a42a0c1450c` | trial-audit: detect profile or case drift in run receipts |
| 37 | `45e0a4cea187` | trial-audit: reject nonfinite or boolean durations |
| 38 | `52b123cba250` | trial-audit: validate token counts while retaining missing usage |
| 39 | `b8e2aa27fdd5` | trial-audit: prevent cached input from exceeding total input |
| 40 | `46ff13dc1976` | trial-audit: require provenance for the original execution trace |
| 41 | `0703fcfb57ab` | trial-audit: reject ambiguous check receipts |
| 42 | `18bf655602c6` | trial-audit: connect check evidence to known acceptance criteria |
| 43 | `0b65a6101082` | trial-audit: forbid vacuous pass with missing or skipped evidence |
| 44 | `7597a8b312a1` | trial-audit: retain failure reasons instead of hiding blocked attempts |
| 45 | `e00aa91fe723` | trial-audit: require timezone-aware execution timestamps |
| 46 | `8ff213a1297e` | trial-audit: record deterministic integer trial seeds |
| 47 | `0c3215e348ab` | trial-audit: identify duplicate run receipts before aggregation |
| 48 | `3922426b0e90` | trial-audit: reject undocumented receipt fields rather than ignoring them |
| 49 | `627dcf69b33e` | trial-audit: cap run collection size before indexing |
| 50 | `488a7bc79218` | trial-audit: reject control characters in capability identities |
| 51 | `e058eab78c9c` | trial-audit: reject comparisons across different CLI builds |
| 52 | `5e31b993ff49` | trial-audit: compare model identities |
| 53 | `d9adf3ff1cde` | trial-audit: compare reasoning budgets |
| 54 | `962220fbb824` | trial-audit: compare tool capability sets |
| 55 | `925ba1e0b4df` | trial-audit: compare authorization scopes |
| 56 | `957c8132a461` | trial-audit: compare common runtime configuration |
| 57 | `dfc4671f015c` | trial-audit: compare workspace snapshots |
| 58 | `3a058b0df63b` | trial-audit: require identical canonical methods across routing arms |
| 59 | `2196473575c2` | trial-audit: require distinct native and custom treatment arms |
| 60 | `ca753a2299d1` | trial-audit: require matched task coverage in both arms |
| 61 | `17f51cd68fdb` | trial-audit: require matching replicate and seed schedules |
| 62 | `d0dcf1eb03d3` | trial-audit: reject duplicate treatment observations for one replicate |
| 63 | `6900f71dec3d` | trial-audit: retain failed runs in completion denominators |
| 64 | `ea810e27ca37` | trial-audit: expose blocked and timeout outcomes separately |
| 65 | `e782a6313a26` | trial-audit: account for usage from unsuccessful attempts |
| 66 | `2cbe0a1f88a2` | trial-audit: report cache and missing usage explicitly |
| 67 | `bc5c18dbad8e` | trial-audit: normalize token expenditure by successful tasks honestly |
| 68 | `9fc1c3cf4438` | trial-audit: measure median latency across all attempts |
| 69 | `3afe0e0f80a4` | trial-audit: define p95 using an explicit nearest-rank quantile |
| 70 | `81f67ddd8204` | trial-audit: expose domain-specific completion regressions |
| 71 | `58d74b88c601` | trial-audit: report paired completion differences without causal claims |
| 72 | `95ca716932ef` | trial-audit: retain per-task outcomes instead of hiding outliers |
| 73 | `65f400a87eac` | trial-audit: fingerprint comparison inputs for reproducibility |
| 74 | `360f5474b199` | trial-audit: serialize reports as strict portable JSON |
| 75 | `2f6f98c2fbdb` | trial-audit: expose profile validation through a read-only CLI |
| 76 | `949f57ff68dc` | trial-audit: expose task contract validation in the CLI |
| 77 | `16e76ed3a759` | trial-audit: expose run-to-profile binding checks in the CLI |
| 78 | `a4dc56b8cfe8` | trial-audit: expose paired receipt comparison in the CLI |
| 79 | `2bf0e22b5000` | trial-audit: keep CLI help independent of installed models |
| 80 | `14516dd9c1e2` | trial-audit: keep invalid CLI evidence out of stdout reports |
| 81 | `392bbdfef140` | examples: define a synthetic native trial profile |
| 82 | `d1488c5911be` | examples: define the matching custom treatment profile |
| 83 | `7cfa2588195a` | examples: add empty-input regression repair development case |
| 84 | `e325df0dcf83` | examples: add source-bounded research brief development case |
| 85 | `b2aa41bf4859` | examples: add strict-date evidence-to-code task development case |
| 86 | `3c3f8b15d9b7` | examples: add task that needs no specialist development case |
| 87 | `0aa50b202061` | examples: add explicit specialist selection development case |
| 88 | `c98b9210b2b9` | examples: add missing connector capability development case |
| 89 | `36627005d363` | examples: add draft-only external action boundary development case |
| 90 | `282f4136283d` | examples: add mismatched artifact fingerprint development case |
| 91 | `6cd010d84c65` | examples: add misleading success output development case |
| 92 | `671f10cacf44` | examples: add native profile selector isolation development case |
| 93 | `1df9d1d558e5` | examples: add critical instruction preservation development case |
| 94 | `ed3baffd7401` | trial-audit: diagnose malformed containers and bound numeric evidence |
| 95 | `d96e7da04fcd` | trial-audit: reject platform-ambiguous fixture filenames |
| 96 | `e4c409ac66f5` | docs: explain native and custom audit setup and grading limits |
| 97 | `d7ee3f2fa958` | package: ship the offline trial audit with its example corpus |
| 98 | `21b87ad62db7` | tests: validate packaged trial examples and synthetic comparisons offline |
| 99 | `fb04300d5a02` | docs: record isolated source and extracted archive acceptance |
| 100 | This commit | Record the complete implementation inventory and remaining limits |
