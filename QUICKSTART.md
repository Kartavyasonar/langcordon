# Five minutes with LangCordon

Use a clean directory, Python 3.11-3.14 and the **full repository**. The Python source distribution also includes the JSON fixtures. No API keys or real customer data are needed.

### Minute 1 - Isolate the installation
From the folder containing pyproject.toml, create an environment. On macOS/Linux use

```sh
python3 -m venv .venv
. .venv/bin/activate
```

On Windows PowerShell use

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Substitute an installed supported Python version. If activation is restricted, run the executables inside .venv/Scripts directly.

### Minute 2 - Install
```sh
python -m pip install .
langcordon test
```

Expect 34 passes. For offline installation put the supplied wheel in the current directory and use `python -m pip install --no-index ./langcordon-0.1.0.dev1-py3-none-any.whl` instead of building from source.

### Minute 3 - Establish a baseline
```sh
langcordon scan release.json
langcordon verify-release release.json release.json inventory.json
```

The inventory is bound to the original release. Expect PASS and a resume recommendation for op-0.

### Minute 4 - Review a wider grant
```sh
langcordon diff release.json expansion.json
langcordon migration-plan release.json expansion.json inventory.json
```

Find the changed ceiling, policy revision and 1,001-cent witness. Reauthorization applies to a pending operation. It does not authorize deployment.

### Minute 5 - Enforce the decision
```sh
langcordon verify-release release.json expansion.json inventory.json --json
```

Expect a block and exit 1. Read `echo $?` immediately in a POSIX shell or `$LASTEXITCODE` in PowerShell. A missing file or malformed release returns 2. Do not disable the rule to obtain a passing demonstration.

If the executable is missing, check `python -m pip show langcordon` and the active environment. If the source digest mismatches, restore the original files. Never repair a real mismatch by blindly replacing the digest.
