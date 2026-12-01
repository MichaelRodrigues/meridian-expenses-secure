# Meridian Expenses — Security Remediation and CI Assessment

**Educational project | Python, Flask and SQLite | CCT MSc Cybersecurity**

## 1. Project overview

Meridian Expenses is a demonstration expense-claim application originally containing multiple security vulnerabilities. This project examines the application from a secure-coding perspective, implements security remediations and evaluates their effectiveness through automated security testing and continuous integration.

The `main` branch contains the corrected application. The original vulnerable baseline is preserved in Git history, while separate experimental branches and pull requests document controlled vulnerability reintroductions and their detection by the security pipeline.

**Important:** This is an educational application, not production software. Use synthetic data and run it locally only. Do not expose it to public networks or use real credentials or personal information.

## 2. Security remediations

The application was reviewed and corrected to address 13 distinct vulnerability categories:

| CWE | Vulnerability | Remediation |
|---|---|---|
| CWE-306 | Missing authentication | Authentication enforced on claim creation |
| CWE-639 | Insecure direct object reference | Claim ownership enforced at database query level |
| CWE-862 | Missing authorisation | Administrative access restrictions |
| CWE-200 | Exposure of sensitive information | Debug configuration endpoint removed |
| CWE-489 | Active debug code | Debug mode disabled |
| CWE-89 | SQL injection | Parameterised SQL queries |
| CWE-204 | Observable response discrepancy | Generic authentication errors |
| CWE-759 | Use of a one-way hash without a salt | Password storage migrated to scrypt |
| CWE-78 | OS command injection | Unsafe shell command execution removed |
| CWE-502 | Unsafe deserialisation | Untrusted pickle deserialisation removed |
| CWE-321 | Hard-coded cryptographic key | Flask secret key supplied through environment configuration |
| CWE-22 | Path traversal | Receipt paths validated and constrained |
| CWE-79 | Cross-site scripting | Stored claim content safely escaped |

**Password migration note:** A transitional legacy MD5 verification path remains to support existing accounts. Successful authentication upgrades the stored password hash to scrypt. The legacy verification path should be removed after all remaining legacy accounts have migrated.

## 3. Security testing and CI pipeline

The project uses GitHub Actions to execute four automated security checks during pushes and pull requests.

| Tool | Purpose |
|---|---|
| pytest | Application-specific security regression testing |
| Bandit | Static Application Security Testing (SAST) |
| pip-audit | Software Composition Analysis (SCA) |
| Gitleaks | Secret and credential-pattern detection |

The workflow is defined in `.github/workflows/security.yml`.

### Running the tests locally

Create a Python virtual environment and install the application and development dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt -r requirements-dev.txt
```

Set a fresh application secret key:

```bash
export FLASK_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

Initialise the demonstration database and run the application:

```bash
python seed.py
python app.py
```

Open the application at:

`http://127.0.0.1:5000`

**Database warning:** `seed.py` recreates the demonstration database. Do not run it against a database containing information that needs to be retained.

### Running security checks

```bash
python -m pytest -v
bandit -r app.py seed.py
pip-audit -r requirements.txt
gitleaks dir .
```

Bandit, pip-audit and Gitleaks must be installed separately if they are not already available in the environment.

## 4. Controlled security experiments

Five controlled experiments evaluated the effectiveness and limitations of the security pipeline. Each experiment used an isolated branch and was followed by a corrective commit.

| Experiment | Security objective | Outcome |
|---|---|---|
| [PR #1 — Unsafe deserialisation](https://github.com/MichaelRodrigues/meridian-expenses-secure/pull/1) | Verify Bandit's detection of CWE-502 | Detected by Bandit |
| [PR #2 — Vulnerable dependency](https://github.com/MichaelRodrigues/meridian-expenses-secure/pull/2) | Verify pip-audit's dependency vulnerability detection | Detected by pip-audit |
| [PR #3 — Secret detection](https://github.com/MichaelRodrigues/meridian-expenses-secure/pull/3) | Verify Gitleaks detection of a synthetic API-key pattern | Detected by Gitleaks |
| [PR #4 — IDOR](https://github.com/MichaelRodrigues/meridian-expenses-secure/pull/4) | Verify application-specific access-control regression testing | Detected by pytest |
| [PR #5 — Missing authentication](https://github.com/MichaelRodrigues/meridian-expenses-secure/pull/5) | Evaluate detection of unauthenticated claim creation | Not detected by the original pipeline |

The experiments demonstrated that the pipeline can detect specific vulnerability classes but cannot guarantee the absence of security weaknesses. In particular, Experiment 5 demonstrated that unauthenticated claim creation could occur despite all four CI jobs passing.

The missing authentication control was subsequently restored and verified through a direct unauthenticated request test. The experimental pull requests preserve the controlled testing history and should not be merged into the main branch.

## 5. Repository structure

```text
meridian-expenses-secure/
├── .github/
│   └── workflows/
│       └── security.yml
├── receipts/
├── templates/
├── tests/
│   └── test_security.py
├── .gitignore
├── app.py
├── seed.py
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## 6. Known limitations

- The current regression suite contains two security tests covering cross-user claim access and exposure of the debug configuration endpoint. It does not yet include a dedicated regression test for unauthenticated claim creation.
- The transitional MD5 password-verification path remains until legacy accounts have migrated to scrypt.
- Automated scanners have different detection capabilities and coverage. A successful CI execution must not be interpreted as proof that the application is free of vulnerabilities.
- The project has not undergone a formal independent penetration test or a complete production-readiness assessment.

## 7. Educational and safety considerations

The project is intended exclusively for secure-programming education and controlled local security testing. The original vulnerable baseline and experimental vulnerable commits are retained for assessment and demonstration purposes. The corrected `main` branch is the reference implementation.

All demonstration accounts and application data are synthetic. No real credentials or financial records should be used.
