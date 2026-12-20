# Contributing to the research preview

Start with QUICKSTART.md. Use a fork or local branch, synthetic fixtures and disposable storage. Never send credentials or real workflow records. Follow SECURITY.md for vulnerabilities.

## A useful first contribution
Find a release or migration case that the current fixtures miss. Explain the expected decision before changing the checker. Supply the smallest failing input, the relevant invariant and a test. Include both a legitimate action that should work and a prohibited action that must remain blocked.

## Local checks
Use Python 3.11-3.14 in a virtual environment. For lab parity use 3.14, Go 1.27.5 and a C compiler compatible with the Go race detector.

```sh
python -m pip install -r requirements-lab.txt .
langcordon test
python -m pytest
ruff check .
mypy .
go vet ./...
go test -race ./...
python release_demo.py
```

Without TEST_PG the PostgreSQL tests skip. Use the temporary cluster harness in RUNBOOK.md. Never reuse a real database. Use a scratch copy for research scripts that write CSV files.

Keep changes focused. Include reproduction commands, environment, failures, limitations and dependency licenses in your pull request. Do not change a baseline or an expected verdict to make a comparison favorable. Preserve prior measurements separately. Identify generated data and its source. Avoid changes to the CI trust boundary in a feature patch. Contributions are offered under Apache-2.0. Only contribute work you can license.
