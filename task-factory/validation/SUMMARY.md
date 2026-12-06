# Validation summary

Local pytest reproduction of the Harbor reward semantics (no Docker on this machine; see TECHNICAL_EXPLANATION.md).

- **nop**: baseline + feature tests — feature tests must FAIL, regression tests must PASS (reward 0.0).
- **oracle**: baseline + reference patch + all tests — ALL must PASS (reward 1.0).
- **mutation**: oracle + one deliberate break — at least one feature test must FAIL.

| task | nop (feature / regression) | oracle (all tests) | mutation (feature) | verdict |
|---|---|---|---|---|
| command-aliases | 13 failed / 177 passed | 190 passed, 0 failed | 8 failed | PASS |
| duration-type | 27 failed / 68 passed | 95 passed, 0 failed | 4 failed | PASS |
| choice-prefix-matching | 10 failed / 744 passed | 754 passed, 0 failed | 5 failed | PASS |
| toml-config-defaults | 11 failed / 722 passed | 733 passed, 0 failed | 6 failed | PASS |
| json-schema-export | 2 failed / 39 passed | 49 passed, 0 failed | 1 failed | PASS |
