# About this build

This documentation was built on **2026-12-22 06:26 UTC** from commit 9f80af3 on branch main, for **scraped 0.0.37** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.37) is behind the latest release on PyPI (0.0.38): `pip install scraped` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 9f80af39df3db25274290077e2e08225b35ec062 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scraped    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scraped                                                            |
| Run          | 50989806380                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 9f80af39df3db25274290077e2e08225b35ec062 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #29559f                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.38, newer than the documented version (0.0.37).

## Reproduce

```bash
git clone https://github.com/thorwhalen/scraped && cd scraped
git checkout 9f80af39df3db25274290077e2e08225b35ec062
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
