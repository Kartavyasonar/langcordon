# 60-second terminal demonstration

Before recording, open the full source folder, activate a fresh virtual environment and run `python -m pip install .`. Keep a wide terminal. Use the four commands below individually. No network is needed during the demonstration.

**0-12 seconds** - "An agent paused a refund. Before we deploy a new release, should that operation continue? First compare the current policy with itself."

```sh
langcordon verify-release release.json release.json inventory.json
```

**12-28 seconds** - "The baseline passes. The proposed release raises the ceiling from 1,000 to 1,500 cents. Here is the smallest newly permitted amount, 1,001 cents. Approval still applies."

```sh
langcordon diff release.json expansion.json
```

**28-43 seconds** - "The planner identifies op-0. Its old authorization cannot carry forward automatically. This recommendation leaves the checkpoint untouched."

```sh
langcordon migration-plan release.json expansion.json inventory.json
```

**43-60 seconds** - "The gate blocks the change with exit one. You can use that status in CI. This preview checks declared policies. Our comparisons found no detection advantage over competent custom checks."

```sh
langcordon verify-release release.json expansion.json inventory.json
```

Optional live exit check immediately afterward - POSIX `echo $?` or PowerShell `$LASTEXITCODE`.
