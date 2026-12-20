# Dependency and license review

This project uses Apache-2.0. LICENSE was compared against the Apache Software Foundation text ignoring whitespace. The preview contains project source and intentionally retained synthetic evidence. It does not bundle third-party code, wheels, databases, model weights, vendored Go modules or native libraries. No additional third-party redistribution permission is asserted. Review again before distributing a linked runtime binary or bundling dependencies.

## Package and Go laboratory

The CLI and SDK have no required third-party Python runtime dependencies. The build backend is setuptools 84.2.1 (MIT). The graph extra requests langgraph and langgraph-checkpoint-sqlite, both MIT. Graph activation and the lab install external packages separately. Go module license files were inspected in the verified module cache.

| Go module | Version | License |
|---|---|---|
| github.com/lib/pq | 1.10.9 | MIT |
| go.etcd.io/bbolt | 1.4.3 | MIT |
| golang.org/x/sys | 0.29.0 | BSD-3-Clause |

## Optional laboratory

Resolved versions and declared licenses below are from the installed Windows Python 3.14 environment. Declarations were read from distribution metadata or classifiers, with colorama checked against its three-clause text. The sqlite-vec metadata lists two licenses without an explicit selection rule. It is not bundled. MPL obligations can apply to covered files if redistributed. Do not assume Apache-2.0 relicenses any third-party code. No declared license conflict was identified for this source-only distribution. This is a metadata and packaging review, not a provenance audit of every native component.

The previous resolved environment had advisory hits for langgraph-checkpoint-sqlite, langgraph-sdk, orjson, pytest and wasmtime. The optional stack was refreshed. All 53 resolved versions and the build backend were checked against PyPI advisory data without a remaining finding at review time. This is a point-in-time result. The lock has versions only, no package hashes. Go module verification passed. The Go symbol scanner found no reachable vulnerability and reported one advisory in an imported package without an identified call path.

| Distribution | Version | Declared license |
|---|---|---|
| aiosqlite | 0.22.1 | MIT |
| annotated-types | 0.8.0 | MIT |
| anyio | 4.16.0 | MIT |
| certifi | 2026.11.20 | MPL-2.0 |
| charset-normalizer | 3.5.3 | MIT |
| colorama | 0.4.6 | BSD-3-Clause |
| distro | 1.9.0 | Apache-2.0 |
| h11 | 0.16.0 | MIT |
| httpcore | 1.0.9 | BSD-3-Clause |
| httpcore2 | 2.18.1 | BSD-3-Clause |
| httpx | 0.29.0 | BSD-3-Clause |
| httpx2 | 2.18.1 | BSD-3-Clause |
| idna | 3.22 | BSD-3-Clause |
| iniconfig | 2.3.1 | MIT |
| jsonpatch | 1.49 | BSD-3-Clause |
| jsonpointer | 3.12 | BSD-3-Clause |
| langchain-core | 1.9.5 | MIT |
| langchain-protocol | 0.0.22 | MIT |
| langgraph | 1.3.5 | MIT |
| langgraph-checkpoint | 4.4.1 | MIT |
| langgraph-checkpoint-sqlite | 3.2.0 | MIT |
| langgraph-prebuilt | 1.2.0 | MIT |
| langgraph-sdk | 0.4.17 | MIT |
| langsmith | 0.18.0 | MIT |
| librt | 0.17.0 | MIT |
| meteorjson | 3.13.0 | MPL-2.0 AND (Apache-2.0 OR MIT) |
| mypy | 1.19.1 | MIT |
| mypy-extensions | 1.2.0 | MIT |
| ormsgpack | 1.13.1 | Apache-2.0 OR MIT |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pathspec | 1.1.1 | MPL-2.0 |
| pluggy | 1.7.0 | MIT |
| pydantic | 2.14.4 | MIT |
| pydantic-core | 2.50.5 | MIT |
| pygments | 2.21.0 | BSD-2-Clause |
| pytest | 9.2.0 | MIT |
| pyyaml | 6.0.5 | MIT |
| requests | 2.34.2 | Apache-2.0 |
| requests-toolbelt | 1.0.0 | Apache-2.0 |
| ruff | 0.14.10 | MIT |
| sniffio | 1.3.1 | MIT OR Apache-2.0 |
| sqlite-vec | 0.1.9 | MIT and Apache-2.0 listed |
| tenacity | 9.2.1 | Apache-2.0 |
| truststore | 0.10.5 | MIT |
| typing-extensions | 4.16.0 | PSF-2.0 |
| typing-inspection | 0.4.5 | MIT |
| urllib3 | 2.8.1 | MIT |
| uuid-utils | 1.3.0 | BSD-3-Clause |
| wasmtime | 51.0.0 | Apache-2.0 WITH LLVM-exception |
| websockets | 17.4 | BSD-3-Clause |
| xxhash | 4.1.0 | BSD-2-Clause |
| z3-solver | 4.15.4.0 | MIT |
| zstandard | 0.26.0 | BSD-3-Clause |
