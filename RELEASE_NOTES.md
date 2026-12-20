# LangCordon 0.1.0.dev1 - experimental research preview

A suspended agent may wake up with different permissions. LangCordon compares a release and its predecessor, points to an example of changed authority and recommends what to do with pending operations.

### Try it
Download the full lab archive and extract it. In a Python 3.11-3.14 virtual environment at the repository root run

```sh
python -m pip install .
langcordon test
langcordon verify-release release.json expansion.json inventory.json
```

Expect 34 passing scenarios and an intentional exit 1 for a proposed ceiling increase. Look for the 1,001-cent witness. QUICKSTART.md walks through a passing comparison too. The Python wheel contains the offline CLI and SDK. The full source archive includes fixtures, Go runtime and research evidence.

### What we learned
All four compared approaches agreed on 26 holds and eight passes in the release study. LangCordon did not outperform competent durable middleware on measured runtime safety. It was slower in our setup. Engineering time savings remain unmeasured. See TECHNICAL_REPORT.md and the raw data before drawing conclusions.

### Before use
Synthetic evaluation only. The checker cannot verify arbitrary code, authenticate exports, migrate live workflows or prevent deployment on its own. No production isolation, failover or compatibility guarantees. Use SECURITY.md to report concerns privately.

We welcome independent counterexamples and feedback through EVALUATION.md. Apache-2.0. This is a prerelease.
