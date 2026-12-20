# Reproduction guide

Start with QUICKSTART.md. Use an isolated scratch copy for the research scripts. Several regenerate CSVs in the current directory. Preserve evidence/ and the original source archive. The wheel alone does not contain the runtime.

## Environment
The release validation machine used Windows amd64, Python 3.14.3, Go 1.27.5 and GCC 16.1. Python 3.11-3.14 are tested for the offline CLI. The lab has additional native dependencies. For the Windows reference environment use a new virtual environment and run

```sh
python -m pip install -r requirements-windows.lock .
python -m pip check
```

Other platforms can use `python -m pip install -r requirements-lab.txt .` with current transitive dependencies. Neither file verifies hashes. Use trusted package sources. Do not run with Python optimization enabled. Use only temporary synthetic accounts and stores.

## Core checks
```sh
langcordon test
python -m pytest -q
ruff check .
mypy .
go mod verify
go vet ./...
go test -race -count=1 ./...
python demo.py
python example.py
python formal.py
python graph_demo.py
python release_demo.py
python isolation.py
python crash_compare.py
```

A C toolchain is required for the race detector. PostgreSQL tests skip without a disposable database. For dependency scanning use `go run golang.org/x/vuln/cmd/govulncheck@v1.1.4 ./...` and `pip-audit --disable-pip --no-deps -r requirements-windows.lock` from a separate tools environment. Gitleaks 8.24.2 supports `gitleaks dir . --redact`.

## PostgreSQL
Provide initdb, postgres and pg_ctl 17.12 on PATH. Run `python postgres_check.py` as an ordinary user. The script starts its own SCRAM-authenticated temporary loopback cluster, runs Go race tests, interrupts a transaction by stopping the cluster, starts it again, checks recovery and stops it. Do not set TEST_PG, PG_READY, PG_STAGE or CORDON_POSTGRES for this command. The test code modifies real rows inside the dedicated cluster. Never point it at a shared database. This checks local recovery and same-format reopening only.

## Experiments
```sh
python release_study.py
python checkpoint_study.py
python repeat_runtime.py
python startup_profile.py
go test -run '^$' -bench BenchmarkComponents -benchmem -benchtime=300ms -count=3 .
```

The first two overwrite release-trials.csv and checkpoint-trials.csv. repeat_runtime.py checks Go 1.27.5, runs in a private directory and writes rerun-go1275.csv. Direct benchmark.py overwrites the original trials.csv. compare_runs.py reads trials.csv. Use a fresh copy for each independent rerun. Different timings are expected. See TECHNICAL_REPORT.md and RELEASE_STUDY.md.

## Optional model experiment
Use a dedicated loopback Ollama 0.40.25 service, with cloud features disabled. Obtain the model separately under its own terms using `ollama pull qwen2.5:0.5b`. Check `ollama list` for ID prefix a8b0c5157701. Tags may change. Run `python model_demo.py --fixture` for simulated consent or `python model_demo.py` for interactive review. The model is not needed for the CLI. No model weights or external service credentials ship with the release.

## Historical evidence
The original runtime pilot and release study used earlier dependencies. The release security refresh changed optional pins. Historical outputs are preserved for comparison, not as instructions to reinstall vulnerable versions. See DEPENDENCIES.md.
