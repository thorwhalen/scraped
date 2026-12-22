> built 2026-12-22 06:26 UTC from 9f80af3 (main) · scraped 0.0.37. Details: build_info.json

# index.html.md

# scraped

Tools for scraping: probe what a site will hand over, fetch it faithfully and politely (impersonating transport, robots-aware, challenges raised not saved), and turn a site into markdown.

```bash
pip install scraped
```

## `scraped.acquire` — get the bytes down, faithfully

Acquisition is one of three separable concerns in any information-extraction job: **acquire** the raw bytes, **extract** the target fields, **format** the result. This package owns the first and gives the other two a seam to hook into.

```python
from scraped.acquire import probe, fetch, scan_state_blobs

print(probe("https://example.com").summary())  # what will this site hand over?
capture = fetch("https://example.com")  # impersonating, polite, robots-aware
blobs = scan_state_blobs(capture.text())  # where is the structured data?
```

`probe` costs about three requests and usually decides the whole job:

```default
  status          200
  robots          allowed=True delay=None
  sitemaps        1
  serves JSON     False
  generator       next.js (pages router)
  best payload    state_blob
  state blobs     next_data(445784B)
  guarded by      datadome (not blocking; use an impersonating transport)
```

### The one idea worth internalizing

Payload shape and transport are **independent axes**, and you optimize payload first:

```default
payload:    api > internal api > state blob > sitemap > dom > text > vision
transport:  plain http > impersonating http > +session > browser > headful
```

Any payload rung is reachable from any transport rung. The highest-value cell on the grid — *drive a real browser, then read the page’s embedded state blob* — is the one a single cheap-to-expensive ladder hides, because it makes browser automation look like the bottom rather than an orthogonal cost.

This matters concretely. Scraping the DOM of a lazily-rendered listing returned 35/32/29 rows from pages that each held 35. Reading the same pages’ `__NEXT_DATA__` returned all of them, on every page, and kept working when the markup changed — because the blob *is* the data rather than a rendering of it.

### What you get without asking for it

- **Impersonating transport by default.** A plain client gets `403` from origins that fingerprint TLS; the marginal cost of not being one is a single argument.
- **Robots compliance on by default** via `default_fetcher()` (and therefore `fetch`/`probe`), with overrides recorded in the capture, so “were we allowed to take this” is a queryable fact. Constructing `HttpFetcher()` directly opts out — pass `robots=RobotsPolicy(...)` if you build your own.
- **Per-host politeness and full-jitter retries** — and a challenge is *never* retried, because the answer will not change and repeating it confirms automation.
- **Challenges detected and raised**, never silently saved as if they were data.
- **Provenance on every capture** — WARC-isomorphic, with the body content-addressed so deduplication, change detection, and free re-runs all fall out of one choice.

```python
from scraped.acquire import default_fetcher, cached, capture_store, Request

fetcher = cached(default_fetcher(), capture_store("~/.cache/my-job"))
capture = fetcher(Request(url))  # second run costs no network at all
```

### Browser rung (optional)

```bash
pip install 'scraped[browser]' && patchright install chromium
```

```python
from scraped.acquire import BrowserSession, BrowserFetcher, Request

with BrowserSession(artifact_dir="~/runs/job") as session:
    capture = BrowserFetcher(session=session)(Request(url))
    session.save_storage_state()  # then work at HTTP speed from here
    print(session.artifacts().har_path)  # every byte, on disk
```

The rule this rung enforces: **the browser writes to disk; you read the file path.** HAR and download paths are set at context creation and are not optional. Getting a payload *out* of an automated browser is its own expensive failure class — see [`misc/docs/browser-result-exfiltration.md`](misc/docs/browser-result-exfiltration.md).

### Agent skills and the acquisition subagent

`scraped` ships agent skills in `scraped/data/skills/`: a router, `scraped-acquire`, that hands each step to a focused sub-skill (`scraped-recon`, `scraped-http-rung`, `scraped-browser-rung`, `scraped-api-discovery`), and `scraped-acquirer`, a subagent that runs a whole job under numeric stop rules and **returns a report, never a payload**: artifacts stay in the capture store and file paths come back.

```bash
gh skill install thorwhalen/scraped scraped-acquire
gh skill install thorwhalen/scraped scraped-acquirer
```

The Claude Code agent definition `.claude/agents/scraped-acquirer.md` is generated from that skill with [`coact`](https://github.com/thorwhalen/coact): `coact complete scraped/data/skills/scraped-acquirer --dest .claude/agents`.

The contract is code, so a manager can check it:

```python
from scraped.acquire import AcquisitionBudget, AcquisitionReport, StopRules

budget = AcquisitionBudget(StopRules(max_steps=12, max_failures=3, max_seconds=300))
with budget.attempt("probe"):  # any exception counts as a failure, one counter
    ...
report = AcquisitionReport.from_budget(budget, artifacts=["runs/a.json"]).check()
```

### Design docs

[`misc/docs/`](misc/docs/) — [architecture](misc/docs/acquisition-architecture.md) (terminology, the two-axis model, the escalation ladder and its diagnostic signal table), [tooling survey](misc/docs/acquisition-tooling-survey.md) (what to use, what is abandoned, and why), and [browser exfiltration](misc/docs/browser-result-exfiltration.md).

---

# Showcase of main functionalities

Note that when pip installed, `scraped` comes with a command line tool of that name. Run this in your terminal:

```bash
scraped -h
```

Output:

```default
usage: tools.py [-h] {markdown-of-site,download-site,scrape-multiple-sites} ...

...
```

These tools are written in python, so you can use them by importing

```python
from scraped import markdown_of_site, download_site, scrape_multiple_sites
```

`download_site` downloads one (by default, `depth=1`) or several (if you specify a larger `depth`) pages of a target url, saving them in files of a folder of your (optional) choice.

`scrape_multiple_sites` can be used to download several sites.

`markdown_of_site` uses `download_site` (by default, saving to a temporary folder), then aggregates all the pages into a single markdown string, which it can save for you if you ask for it (by specifying a `save_filepath`)

Below you’ll find more details on these functionalities.

You’ll find more useful functions in the code, but the three I mention here are the “top” ones I use most often.

## markdown_of_site

Download a site and convert it to markdown.

This can be quite useful when you want to perform some NLP analysis on a site, feed some information to an AI model, or simply want to read the site offline. Markdown offers a happy medium between readability and simplicity, and is supported by many tools and platforms.

Args:

- url: The URL of the site to download.
- depth: The maximum depth to follow links.
- filter_urls: A function to filter URLs to download.
- save_filepath: The file path where the combined Markdown will be saved.
- verbosity: The verbosity level.
- dir_to_save_page_slurps: The directory to save the downloaded pages.
- extra_kwargs: Extra keyword arguments to pass to the Scrapy spider.

Returns:

- The Markdown string of the site (if save_filepath is None), otherwise the save_filepath.

```python
>>> markdown_of_site(
...     "https://i2mint.github.io/dol/",
...     depth=2,
...     save_filepath='~/dol_documentation.md'
... )
'~/dol_documentation.md'
```

If you don’t specify a `save_filepath`, the function will return the Markdown string, which you can then analyze directly, and/or store as you wish.

```python
>>> markdown_string = markdown_of_site("https://i2mint.github.io/dol/")
>>> print(f"{type(markdown_string).__name__} of length {len(markdown_string)}")
str of length 626439
```

## download_site

```python
download_site("http://www.example.com")
```

will just download the page the url points to, storing it in the default rootdir, which, for example, on unix/mac, is `~/.config/scraped/data`, but can be configured through a `SCRAPED_DFLT_ROOTDIR` environment variable.

The `depth` argument will enable you to download more content starting from the url:

```python
download_site("http://www.example.com", depth=3)
```

And there’s more arguments:

* `start_url`: The URL to start downloading from.
* `url_to_filepath`: The function to convert URLs to local filepaths.
* `depth`: The maximum depth to follow links.
* `filter_urls`: A function to filter URLs to download.
* `mk_missing_dirs`: Whether to create missing directories.
* `verbosity`: The verbosity level.
* `rootdir`: The root directory to save the downloaded files.
* `extra_kwargs`: Extra keyword arguments to pass to the Scrapy spider.


# api.html.md

# API reference

| `scraped`   | Tools for scraping.   |
|-------------|-----------------------|


# ai-agents.html.md

# For AI agents

`scraped` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `scraped-acquire`

Get the raw data out of a website faithfully with the `scraped` package: decide what the site will hand over, pick the cheapest payload and transport, capture bytes with provenance, and find the JSON API behind a page. Router skill: it picks the step and loads the focused sub-skill (scraped-recon, scraped-http-rung, scraped-browser-rung, scraped-api-discovery). Use for “scrape this site”, “get the listings from this page”, “what is this site built on and where is its data”, “find the API behind this page”, “the scraper gets 403”, “the page only renders in a browser”, “read **NEXT_DATA**”. NOT for turning a library’s documentation into markdown (contaix-acquire-docs, acquire-references) and NOT for downloading files whose URLs you already have (download-resources, fetch-resources).

```bash
gh skill install thorwhalen/scraped scraped-acquire --agent claude-code
```

Source: [`scraped/data/skills/scraped-acquire`](https://github.com/thorwhalen/scraped/tree/HEAD/scraped/data/skills/scraped-acquire) (bundled with the pip package).

### `scraped-acquirer`

Acquisition subagent for a multi-step web scraping job with the scraped package: recon, fetch, escalate transport only when needed, find the internal API, under numeric stop rules (steps, failures, wall clock). Returns a short report — a stopped_reason, claims each marked Validated YES/PARTIAL/NO, artifact file paths, a self-critique — never page text or payloads. Use when a manager needs “acquire the data from this site and tell me where it is”. NOT for library documentation (contaix-acquire-docs, acquire-references) and NOT for downloading known file URLs (download-resources, fetch-resources).

```bash
gh skill install thorwhalen/scraped scraped-acquirer --agent claude-code
```

Source: [`scraped/data/skills/scraped-acquirer`](https://github.com/thorwhalen/scraped/tree/HEAD/scraped/data/skills/scraped-acquirer) (bundled with the pip package).

### `scraped-api-discovery`

Find the internal JSON API behind a web page from a recorded HAR with scraped.acquire: discover_api ranks recorded requests by how many on-page strings their responses carry, replay_request strips credentials for an HTTP replay, client_code emits a runnable snippet, and graphql_operations / persisted_queries / pagination_shape read GraphQL persisted queries and the pagination of a call. Use for “find the API this page calls”, “which request returns the listings”, “replay this XHR”, “how does this endpoint paginate”. Loaded by the scraped-acquire router.

```bash
gh skill install thorwhalen/scraped scraped-api-discovery --agent claude-code
```

Source: [`scraped/data/skills/scraped-api-discovery`](https://github.com/thorwhalen/scraped/tree/HEAD/scraped/data/skills/scraped-api-discovery) (bundled with the pip package).

### `scraped-browser-rung`

Drive a real browser with scraped.acquire’s BrowserSession and BrowserFetcher (patchright) when plain HTTP is refused or the data only appears after JavaScript runs: HAR recording, JSON response capture, saved storage state to drop back to HTTP, artifacts written to disk. Use for “the page needs a browser”, “record a HAR”, “log in once and reuse the session”, “headful browser”. Loaded by the scraped-acquire router.

```bash
gh skill install thorwhalen/scraped scraped-browser-rung --agent claude-code
```

Source: [`scraped/data/skills/scraped-browser-rung`](https://github.com/thorwhalen/scraped/tree/HEAD/scraped/data/skills/scraped-browser-rung) (bundled with the pip package).

### `scraped-http-rung`

Fetch pages and JSON over HTTP with scraped.acquire: fetch, default_fetcher (impersonating TLS, per-host politeness, jittered retries, robots-aware, challenge detection), cached capture stores for free re-runs, Capture provenance, and reading embedded state blobs with scan_state_blobs. Use for “fetch this page”, “the plain request gets 403”, “cache the captures”, “reuse a browser session’s cookies over HTTP”. Loaded by the scraped-acquire router.

```bash
gh skill install thorwhalen/scraped scraped-http-rung --agent claude-code
```

Source: [`scraped/data/skills/scraped-http-rung`](https://github.com/thorwhalen/scraped/tree/HEAD/scraped/data/skills/scraped-http-rung) (bundled with the pip package).

### `scraped-recon`

Reconnoitre a URL before scraping it, with scraped.acquire.probe: robots verdict and crawl delay, sitemaps, whether the origin serves JSON, the site generator (next.js, nuxt, …), embedded state blobs, the best payload rung, and which bot-protection vendor guards it. Use as the first step of any scraping job, for “what will this site give me”, “is this site scrapable”, “what is it built with”, “is there a **NEXT_DATA** blob”. Loaded by the scraped-acquire router.

```bash
gh skill install thorwhalen/scraped scraped-recon --agent claude-code
```

Source: [`scraped/data/skills/scraped-recon`](https://github.com/thorwhalen/scraped/tree/HEAD/scraped/data/skills/scraped-recon) (bundled with the pip package).

The bundled skills are also on disk after `pip install scraped`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Subagents

Subagents are Markdown files with a frontmatter (`name`, `description`, `tools`) and a system prompt as the body. Copy one into your project’s `.claude/agents/` (or your agent host’s equivalent) to delegate the task it describes.

### `scraped-acquirer`

Acquisition subagent for a multi-step web scraping job with the scraped package: recon, fetch, escalate transport only when needed, find the internal API, under numeric stop rules (steps, failures, wall clock). Returns a short report — a stopped_reason, claims each marked Validated YES/PARTIAL/NO, artifact file paths, a self-critique — never page text or payloads. Use when a manager needs “acquire the data from this site and tell me where it is”. NOT for library documentation (contaix-acquire-docs, acquire-references) and NOT for downloading known file URLs (download-resources, fetch-resources).

Source: [`.claude/agents/scraped-acquirer.md`](https://github.com/thorwhalen/scraped/tree/HEAD/.claude/agents/scraped-acquirer.md); tools: `Bash, Read, Write, Grep, Glob`.

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/scraped/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`scraped.md`](https://thorwhalen.github.io/scraped/scraped.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/scraped/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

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


