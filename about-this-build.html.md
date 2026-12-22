# About this build

This documentation was built on **2026-12-22 21:46 UTC** from commit 34f5caf on branch main, for **scraped 0.0.41** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 34f5caf6e7fc69e5a232b790958f73c0ae53d8ec |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scraped    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scraped                                                            |
| Run          | 51177416449                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 34f5caf6e7fc69e5a232b790958f73c0ae53d8ec (in the history of the built commit) |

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

Latest release: 0.0.41, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/thorwhalen/scraped && cd scraped
git checkout 34f5caf6e7fc69e5a232b790958f73c0ae53d8ec
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
