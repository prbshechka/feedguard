# Contributing

Bug reports, reproducible examples, explanations of feed edge cases and small pull requests are welcome.

1. Open an issue describing the problem, expected behavior, actual behavior and CLI version.
2. Use synthetic or anonymized XML files. Never submit credentials, customer data, private catalog exports or API tokens.
3. For a patch, add a test under tests/ and run `python -m unittest discover -s tests -v`.
4. Explain any changed rule, default, exit status or output format in the pull request.
5. Keep runtime dependencies minimal. Document why a dependency is necessary.

Prefer narrow, deterministic rules over opaque scores. A finding should explain what triggered it and should not imply platform compliance. Proposed features are prioritized by real use cases and maintainability.
