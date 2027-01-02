# Security

[Português](SECURITY.md)

Personal portfolio project. Fixes are made only to the current version of `main`.

## How to report a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/samuelmaia-analytics/azure-databricks-governed-lakehouse/security/advisories/new). Do not open a public issue.

Describe the affected file or function, how to reproduce the problem and what it allows. Do not send passwords, tokens or real personal data. There is no guaranteed response time and no reward.

## What already protects the project

- **Changes to `main`:** only through pull requests, with the test and browser checks passing. Force pushes and branch deletion are blocked.
- **Dashboard data:** each file is read only if its SHA-256 matches the manifest ([`serving_layer.py`](src/serving_layer.py)).
- **OpenAI diagnostics:** optional, and data is sent only with explicit consent. Recognized keys and paths are removed from the question ([`openai_provider.py`](src/diagnostics/openai_provider.py)).
- **On GitHub:** CodeQL, secret scanning with push protection and alerts for vulnerable libraries are enabled.

## Known limits

- The dashboard has no login and shows synthetic data. Add access control before using real data.
- The manifest shows that a file changed, but it is not signed. Anyone able to change both the file and the manifest passes the check.

Checked on January 2, 2027.
