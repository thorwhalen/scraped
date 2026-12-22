# About this build

This documentation was built on **2026-12-22 07:28 UTC** from commit 1c27a86 on branch main, for **scraped 0.0.40** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.40) is behind the latest release on PyPI (0.0.41): `pip install scraped` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 1c27a86a3530700a72da6144c7ef9644d648d2fd |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scraped    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scraped                                                            |
| Run          | 50999899628                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 1c27a86a3530700a72da6144c7ef9644d648d2fd (in the history of the built commit) |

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

Latest release: 0.0.41, newer than the documented version (0.0.40).

## Reproduce

```bash
git clone https://github.com/thorwhalen/scraped && cd scraped
git checkout 1c27a86a3530700a72da6144c7ef9644d648d2fd
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
