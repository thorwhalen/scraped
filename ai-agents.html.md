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
