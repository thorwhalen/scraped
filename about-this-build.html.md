# About this build

This documentation was built on **2026-12-22 07:03 UTC** from commit 67e1523 on branch main, for **scraped 0.0.39** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 67e15230945ad8cb7546780b2323fa417d1c28cb |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scraped    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scraped                                                            |
| Run          | 50995622129                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 67e15230945ad8cb7546780b2323fa417d1c28cb (in the history of the built commit) |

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

Latest release: 0.0.39, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/scraped && cd scraped
git checkout 67e15230945ad8cb7546780b2323fa417d1c28cb
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
