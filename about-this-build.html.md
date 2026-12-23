# About this build

This documentation was built on **2026-12-23 19:00 UTC** from commit 2105038 on branch main, for **scraped 0.0.44** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.44) is behind the latest release on PyPI (0.0.45): `pip install scraped` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 2105038bca87cfeee5e8d9e66f6e9ede066aaa72 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scraped    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scraped                                                            |
| Run          | 51412770678                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 2105038bca87cfeee5e8d9e66f6e9ede066aaa72 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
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

Latest release: 0.0.45, newer than the documented version (0.0.44).

## Reproduce

```bash
git clone https://github.com/thorwhalen/scraped && cd scraped
git checkout 2105038bca87cfeee5e8d9e66f6e9ede066aaa72
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
