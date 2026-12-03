# Security Testing Experiments

## Experiment 3 — Gitleaks synthetic-secret detection

**Objective:** Verify whether the configured Gitleaks GitHub Actions job detects
a synthetic, non-functional API-token-like value.

**Tool:** Gitleaks 8.30.1
**Workflow:** GitHub Actions security scanning workflow
**Pull request:** #3

### Test procedure

A temporary Python fixture containing a clearly labelled, synthetic,
non-functional token-like value was committed to the experiment branch.

The local isolated scan detected one finding using the `generic-api-key` rule
and returned exit code 1.

### CI results

The first pull-request scan detected:

- Rule: `generic-api-key`
- File: `testdata/synthetic-secret.py`
- Line: 3
- Introducing commit: `b08cbc7bf20009b6d0b5060b8900ac1d858e8176`
- Findings: 1

The Gitleaks job failed as expected. The pytest, Bandit and pip-audit jobs passed.

The fixture was subsequently removed in commit
`bfb5d32342e67657d246553daf9ca35383239d27`. The next Gitleaks scan still
reported the finding against the original introducing commit.

### Interpretation

The results demonstrate that Gitleaks detected the synthetic value both
locally and in the GitHub Actions workflow. They also demonstrate that deleting
a detected value from the latest working tree does not remove its earlier
introduction from the commit range examined by the scanner.

The experiment used only a synthetic, non-functional value. No operational
credential was used.

### Limitations

This experiment tests one generic API-key pattern. It does not establish that
Gitleaks detects every type of secret or that all credentials are protected
from exposure. A clean scan should not be treated as proof that a repository
contains no secrets.
