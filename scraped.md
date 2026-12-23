> built 2026-12-23 19:00 UTC from 2105038 (main) · scraped 0.0.44. Details: build_info.json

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

The rule this rung enforces: **the browser writes to disk; you read the file path.** HAR and download paths are set at context creation and are not optional. Getting a payload *out* of an automated browser is its own expensive failure class — see [`misc/docs/browser-result-exfiltration.md`]().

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

[`misc/docs/`]() — [architecture]() (terminology, the two-axis model, the escalation ladder and its diagnostic signal table), [tooling survey]() (what to use, what is abandoned, and why), and [browser exfiltration]().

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

| [`scraped`](_autosummary/scraped.html.md#module-scraped)   | Tools for scraping.   |
|---------------------------------------------------------------------------|-----------------------|


# _autosummary/scraped.html.md

# scraped

Tools for scraping.

The top-level names are imported lazily: `import scraped` stays cheap, and the
crawler stack (`scrapy`, `hubcap`) only loads when a name that needs it is
first used. [`html_to_markdown_str()`](_autosummary/scraped.html.md#scraped.html_to_markdown_str) needs only `bs4` and `markdownify`.

### Functions

| [`html_to_markdown_str`](_autosummary/scraped.html.md#scraped.html_to_markdown_str)(html, \*[, clean, ...])      | Convert one HTML document to a clean Markdown string.                                           |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| [`download_site`](_autosummary/scraped.html.md#scraped.download_site)(url[, url_to_filepath, depth, ...]) | Recursively downloads contents from the given URL to a local folder.                            |
| [`markdown_of_site`](_autosummary/scraped.html.md#scraped.markdown_of_site)(url, \*[, depth, ...])           | Download a site and convert it to markdown.                                                     |
| [`html_to_markdown`](_autosummary/scraped.html.md#scraped.html_to_markdown)(htmls[, save_filepath, ...])     | Convert one or several HTML files into a single Markdown file or return the Markdown string(s). |
| [`scrape_multiple_sites`](_autosummary/scraped.html.md#scraped.scrape_multiple_sites)(name_and_url[, ...])        | Scrape multiple URLs and save the results to a directory.                                       |
| [`acquire_content`](_autosummary/scraped.html.md#scraped.acquire_content)(uri_to_content[, uris, ...])      | Downloads and stores content from a given set of URIs.                                          |

### scraped.acquire_content(uri_to_content, uris=None, store='/home/runner/.config/scraped/data/Downloads', \*, save_condition=<function is_not_none>)

Downloads and stores content from a given set of URIs.

uri_to_content is a callable function that takes a URI and returns content. This is usually set to:

- a function that reads file content, like `open(filepath).read()`
- a function that fetches URL content, like `requests.get(url).content`

However, here, we demonstrate with a simple string operation (e.g., uppercasing strings) as a substitute
to show functionality.

Note that the uri_to_content function will usually be something giving you the
contents of a file or URL.

```pycon
>>> from pathlib import Path
>>> files_uri_to_content = lambda filepath: Path(filepath).read_text()
>>> urls_uri_to_content = lambda url: requests.get(url).content
```

Here, we use a simple `str.upper` to not have to deal with actual IO during tests:
Also, we’ll use a dict as a store, for test simplicity purposes.
Usually, though, you’ll want to use a directory or a MutableMapping as store,
or a function that stores content in a specific way.

```pycon
>>> store = {}
>>> uris = {'example1': 'hello', 'example2': 'world'}
>>> acquire_content(str.upper, uris, store)  # uri_to_content here is str.upper, to simulate content acquisition.
>>> store
{'example1': 'HELLO', 'example2': 'WORLD'}
```

Note that often you want to just fix the uri_to_content function and sometimes store.
The acquire_content acts as a function factory for your convenience. If you don’t
specify uris (but at least specify `uri_to_content`), you get a function that takes
uris as the first argument, and stores the content therefrom.

```pycon
>>> content_acquirer = acquire_content(str.upper, store=store)
>>> content_acquirer({'example3': 'foo', 'example4': 'bar'})
>>> store
{'example1': 'HELLO', 'example2': 'WORLD', 'example3': 'FOO', 'example4': 'BAR'}
```

# Examples that would be typical for uri_to_content:
# acquire_content(lambda filepath: open(filepath, ‘rb’).read(), uris, store)  # Reads file content +SKIP
# acquire_content(lambda url: requests.get(url).content, uris, store)  # Fetches URL content +SKIP

See:

* [A tiny flexible data acquisition python function](https://medium.com/@thorwhalen1/a-tiny-flexible-data-acquisition-python-function-518289dcd1e6) and
* [gist](https://gist.github.com/thorwhalen/e8fe6c0454ab2109d4713f886b38bbda)

### scraped.download_site(url, url_to_filepath=<function url_to_localpath>, \*, depth=1, filter_urls=None, mk_missing_dirs=True, verbosity=0, rootdir='/home/runner/.config/scraped/data', \*\*extra_kwargs)

Recursively downloads contents from the given URL to a local folder.

* **Parameters:**
  * **start_url** – The URL to start downloading from.
  * **url_to_filepath** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – The function to convert URLs to local filepaths.
  * **depth** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The maximum depth to follow links.
  * **filter_urls** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – A function to filter URLs to download.
  * **mk_missing_dirs** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to create missing directories.
  * **verbosity** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The verbosity level.
  * **rootdir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The root directory to save the downloaded files.
  * **extra_kwargs** – Extra keyword arguments to pass to the Scrapy spider.

Raises `RuntimeError`, with what the server answered, when no page was saved, and
when the crawl stopped on an error.

### scraped.html_to_markdown(htmls, save_filepath=None, \*, content_filt=<function is_html_content>, markdown_contents_aggregator=<built-in method join of str object>, prefixes=None, clean=True, ignore_images=False, include_links=True, parser='html.parser', text_escape=None, \*\*markdownify_options)

Convert one or several HTML files into a single Markdown file or return the
Markdown string(s).

* **Parameters:**
  * **htmls** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – A string, an iterable of strings, or a mapping of names to
    HTML contents. Each string is dispatched by `_html_contents_of()`:
    a path ending in `.html` is read, an existing directory is walked
    recursively, and anything else is taken as literal HTML.
  * **save_filepath** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – The file path where the combined Markdown will be saved,
    or the folder path where it should be saved (a name will be generated based
    on the url).
    If None, returns the Markdown string.
  * **content_filt** – A function to filter the content to be converted to Markdown.
  * **markdown_contents_aggregator** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – A function to aggregate the Markdown strings.
  * **prefixes** – A list of prefixes to be woven with to each Markdown string
    (there must be the same number of prefixes as HTML files).
  * **clean** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Run the cleaning passes of [`html_to_markdown_str()`](_autosummary/scraped.html.md#scraped.html_to_markdown_str) on each
    document (default `True`); `False` converts each soup as parsed.
  * **ignore_images** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Drop images (default `False`: kept).
  * **include_links** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep hyperlinks (`False` keeps the link text only).
  * **parser** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The BeautifulSoup parser (`DFLT_HTML_PARSER`, or `"lxml"`).
  * **text_escape** – `str -> str` escaping the text of each page (see
    [`html_to_markdown_str()`](_autosummary/scraped.html.md#scraped.html_to_markdown_str)); default `None`.
  * **markdownify_options** – 

    Options overriding
    `HTML_TO_MARKDOWN_DEFAULTS`, passed to `markdownify`’s
    > `MarkdownConverter`. Unknown option names raise `TypeError` – in
    > particular the `html2text` options this function accepted before
    > (`body_width`, `ignore_links`, …) are no longer valid.
* **Returns:**
  Combined Markdown string if save_filepath is None, otherwise returns the
  path where the Markdown file was saved.

Tips:

- If you want to just get a list of Markdown strings, set `save_filepath=None`
  : and `markdown_contents_aggregator=list`.

### scraped.html_to_markdown_str(html, `*`, clean=True, ignore_images=False, include_links=True, parser='html.parser', text_escape=None, \*\*markdownify_options)

Convert one HTML document to a clean Markdown string.

The defaults are `HTML_TO_MARKDOWN_DEFAULTS` (ATX headings, `*`
bullets, no underscore/asterisk escaping); the `<head>`, scripts, styles
and `noscript` blocks are dropped, and runs of blank lines are collapsed
outside fenced code.

With `clean` (the default) the shapes `markdownify` renders badly are
fixed first: permalink anchors (Sphinx `headerlink`, MkDocs `toclink`,
…) are dropped, single-child wrapper chains unwrapped, source whitespace
collapsed outside `<pre>`, text that would open a list, heading, quote or
rule at a line start escaped, and a page nested too deeply for the
recursion limit retried in a big-stack thread. `clean=False` converts the
soup as parsed.

Unlike [`scraped.html_to_markdown()`](_autosummary/scraped.html.md#scraped.html_to_markdown), the input is always taken as HTML
text: a file path or directory is not read, and bytes that are not UTF-8
raise `UnicodeDecodeError` rather than being skipped.

* **Parameters:**
  * **html** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)) – The HTML, as `str` or UTF-8 `bytes`.
  * **clean** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Run the cleaning passes above (default `True`).
  * **ignore_images** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Drop images (default `False`: kept).
  * **include_links** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep hyperlinks (`False` keeps the link text only).
  * **parser** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The BeautifulSoup parser (`DFLT_HTML_PARSER`, or `"lxml"`).
  * **text_escape** – `str -> str`, how the text of the page is escaped (default
    `None`: markdownify’s own, i.e. none unless `escape_misc` is set). It runs
    on each text node outside `pre`, `code`, `kbd` and `samp` of the tree
    actually converted, so what the page merely *displays* (`<script>`,
    `[x](javascript:..)`) stays literal text. Use `narrow_text_escape()` to
    escape only `\ < > [ ] & ~` and the backtick, where `escape_misc` would also
    escape `= + | -` in plain prose. Needs `clean=True`; not together with
    `escape_misc`.
  * **markdownify_options** – `markdownify.MarkdownConverter` options
    overriding the defaults. Unknown names raise `TypeError`.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

```pycon
>>> html_to_markdown_str("<ul><li>a</li><li>b</li></ul>")
'* a\n* b\n'
>>> html_to_markdown_str(b"<h2>T</h2>", heading_style="UNDERLINED")
'T\n-\n'
>>> html_to_markdown_str('<h2>Usage<a class="headerlink" href="#usage">¶</a></h2>')
'## Usage\n'
>>> html_to_markdown_str("<p>a <a href='u'>c</a></p>", include_links=False)
'a c\n'
>>> html_to_markdown_str("<p>x = [y] &lt;b&gt;</p><pre>[z]</pre>", text_escape=narrow_text_escape)
'x = \\[y\\] \\<b\\>\n\n```\n[z]\n```\n'
```

### scraped.markdown_of_site(url, `*`, depth=1, filter_urls=None, save_filepath=None, deduplicate_lines_min_block_size=None, verbosity=0, dir_to_save_page_slurps=None, \*\*extra_kwargs)

Download a site and convert it to markdown.

This can be quite useful when you want to perform some NLP analysis on a site,
feed some information to an AI model, or simply want to read the site offline.
Markdown offers a happy medium between readability and simplicity, and is
supported by many tools and platforms.

### Args

- url: The URL of the site to download.
- depth: The maximum depth to follow links.
- filter_urls: A function to filter URLs to download.
- save_filepath: The file path where the combined Markdown will be saved.
- deduplicate_lines_min_block_size: The minimum block size to deduplicate lines.
- verbosity: The verbosity level.
- dir_to_save_page_slurps: The directory to save the downloaded pages.
- extra_kwargs: Extra keyword arguments to pass to the Scrapy spider.

### Returns

- The Markdown string of the site (if save_filepath is None), otherwise the save_filepath.

Raises RuntimeError when no page could be saved (see `download_site`).

#### NOTE
deduplicate_lines_min_block_size requires the hg package to be installed.

We advise you to install it using `pip install hg`, and use
`hg.deduplicate_string_lines` directly on the output markdown string if you
don’t know what the minimum block size should be. This will avoid having to
redowload the site if you want to change the minimum block size.

```pycon
>>> markdown_of_site(
...     "https://i2mint.github.io/dol/",
...     depth=2,
...     save_filepath='~/dol_documentation.md'
... )
'~/dol_documentation.md'
```

If you don’t specify a `save_filepath`, the function will return the Markdown
string, which you can then analyze directly, and/or store as you wish.

```pycon
>>> markdown_string = markdown_of_site("https://i2mint.github.io/dol/")
>>> print(f"{type(markdown_string).__name__} of length {len(markdown_string)}")
str of length 626439
```

### scraped.scrape_multiple_sites(name_and_url, save_dir='.', \*, url_scrape_function=functools.partial(<function markdown_of_site>, depth=3))

Scrape multiple URLs and save the results to a directory.

### Args

- name_and_url: a dictionary mapping names to URLs
- save_dir: the directory to save the results to
- url_scrape_function: the function to use to scrape the URLs

### Modules

| [`acquire`](_autosummary/scraped.acquire.html.md#module-scraped.acquire)             | Raw data acquisition: get the bytes down faithfully, with provenance.        |
|---------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`html_markdown`](_autosummary/scraped.html_markdown.html.md#module-scraped.html_markdown) | Light HTML -> Markdown conversion: one document in, one Markdown string out. |
| [`tools`](_autosummary/scraped.tools.html.md#module-scraped.tools)                 | Scraping tools                                                               |
| [`util`](_autosummary/scraped.util.html.md#module-scraped.util)                   | Utils for scraped.                                                           |


# _autosummary/scraped.acquire.html.md

# scraped.acquire

Raw data acquisition: get the bytes down faithfully, with provenance.

An information-extraction job splits into three concerns. This package owns only
the first, and provides seams for the other two rather than implementing them:

1. **acquisition** — get the raw bytes, with enough provenance to know where they
   came from and whether you were allowed to take them. *This package.*
2. **extraction** — pull the target fields out. Hand `Capture` and the located
   state blobs to whatever does this (an LLM, a schema, hand-written code).
3. **formatting** — shape the result. Downstream entirely.

### The one idea worth internalizing

Payload shape and transport are **independent axes**. Optimize payload first:

> payload:    api > internal api > state blob > sitemap > dom > text > vision
> transport:  plain http > impersonating http > +session > browser > headful

Any payload rung is reachable from any transport rung, and the highest-value cell
on the grid — *drive a real browser, then read the embedded state blob* — is the
one the usual single-ladder framing hides. Reading a page’s own `__NEXT_DATA__`
beats parsing its DOM even when you had to pay for a browser to see it: the blob
is the data rather than a rendering of it, and it is complete even when the DOM
renders lazily.

See `misc/docs/acquisition-architecture.md` for the full design.

### Functions

| [`recall`](_autosummary/scraped.acquire.html.md#scraped.acquire.recall)(host, \*[, public, local, seed])            | What is known about `host`, or None.                                                                                                              |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| [`remember`](_autosummary/scraped.acquire.html.md#scraped.acquire.remember)(pattern, \*[, public, local, ...])        | The post-run step: merge `pattern` into its file and return that file's path.                                                                     |
| [`pattern_from_run`](_autosummary/scraped.acquire.html.md#scraped.acquire.pattern_from_run)(profile, \*, transport, payload)  | A pattern from a run's [`SiteProfile`](_autosummary/scraped.acquire.html.md#scraped.acquire.SiteProfile) and what worked.                                              |
| [`is_private_host`](_autosummary/scraped.acquire.html.md#scraped.acquire.is_private_host)(host)                              | Whether `host` names a private network rather than a public site.                                                                                 |
| [`seed_path`](_autosummary/scraped.acquire.html.md#scraped.acquire.seed_path)()                                        | The `site-patterns.md` shipped beside the `scraped-acquire` skill: seed data.                                                                     |
| [`probe`](_autosummary/scraped.acquire.html.md#scraped.acquire.probe)(url, \*[, fetcher, check_json])              | Reconnoitre a URL: what is available, and what is in the way.                                                                                     |
| [`fetch`](_autosummary/scraped.acquire.html.md#scraped.acquire.fetch)(url, \*[, fetcher])                          | Fetch one URL into a `Capture`, using sensible defaults.                                                                                          |
| [`scan_state_blobs`](_autosummary/scraped.acquire.html.md#scraped.acquire.scan_state_blobs)(html, \*[, ...])                  | Find every embedded structured-data payload, largest first.                                                                                       |
| [`default_fetcher`](_autosummary/scraped.acquire.html.md#scraped.acquire.default_fetcher)(\*[, robots])                      | The recommended starting fetcher: impersonating, polite, robots-respecting.                                                                       |
| [`browser_check_requirements`](_autosummary/scraped.acquire.html.md#scraped.acquire.browser_check_requirements)(\*[, verbose])          | Report what the browser rung needs and what is actually present.                                                                                  |
| [`storage_state_headers`](_autosummary/scraped.acquire.html.md#scraped.acquire.storage_state_headers)(path, \*, url_host)          | Turn a saved `storage_state` into a `Cookie` header for cheap fetchers.                                                                           |
| [`capture_store`](_autosummary/scraped.acquire.html.md#scraped.acquire.capture_store)(rootdir)                             | A directory-backed store, creating the directories it needs.                                                                                      |
| [`cached`](_autosummary/scraped.acquire.html.md#scraped.acquire.cached)(fetcher, store, \*[, revalidate, ...])      | Wrap a fetcher so repeated requests are served from `store`.                                                                                      |
| [`har_captures`](_autosummary/scraped.acquire.html.md#scraped.acquire.har_captures)(source)                               | The entries of a HAR as [`Capture`](_autosummary/scraped.acquire.html.md#scraped.acquire.Capture) records, in recorded order.                                      |
| [`discover_api`](_autosummary/scraped.acquire.html.md#scraped.acquire.discover_api)(source, targets, \*[, ...])           | Recorded requests ranked by how well their responses carry `targets`.                                                                             |
| [`replay_request`](_autosummary/scraped.acquire.html.md#scraped.acquire.replay_request)(candidate, \*[, drop_headers, ...]) | The recorded request, ready to send again at rung 1, minus `drop_headers`.                                                                        |
| [`client_code`](_autosummary/scraped.acquire.html.md#scraped.acquire.client_code)(candidate, \*[, drop_headers, ...])    | A runnable Python snippet that sends the recorded request again through [`scraped.acquire.fetch()`](_autosummary/scraped.acquire.html.md#scraped.acquire.fetch). |
| [`graphql_operations`](_autosummary/scraped.acquire.html.md#scraped.acquire.graphql_operations)(request)                        | The GraphQL operations a request carries: a POST JSON body (one, or a batch), or GET parameters.                                                  |
| [`persisted_queries`](_autosummary/scraped.acquire.html.md#scraped.acquire.persisted_queries)(captures)                        | `{sha256Hash: query text}` recovered from recorded requests that sent both.                                                                       |
| [`persisted_query_misses`](_autosummary/scraped.acquire.html.md#scraped.acquire.persisted_query_misses)(captures)                   | Recorded requests the server answered with `PersistedQueryNotFound`: the client's next request for that hash carries the text.                    |
| [`pagination_shape`](_autosummary/scraped.acquire.html.md#scraped.acquire.pagination_shape)(capture, \*[, deep_page_cap])     | The paging style of a recorded request, its page size, and whether deep paging would hit a cap.                                                   |
| [`report_json_schema`](_autosummary/scraped.acquire.html.md#scraped.acquire.report_json_schema)()                               | JSON schema of `AcquisitionReport.to_dict`, for an agent's return contract.                                                                       |
| [`detect_challenge`](_autosummary/scraped.acquire.html.md#scraped.acquire.detect_challenge)(status, headers[, body])          | Identify a bot-protection challenge from cheap signals.                                                                                           |
| [`classify`](_autosummary/scraped.acquire.html.md#scraped.acquire.classify)(status, headers[, body])                  | One-word verdict driving the escalation decision.                                                                                                 |
| [`state_blob_markers`](_autosummary/scraped.acquire.html.md#scraped.acquire.state_blob_markers)(html)                           | The marker names present, cheapest possible summary for capture metadata.                                                                         |
| [`canonicalize_url`](_autosummary/scraped.acquire.html.md#scraped.acquire.canonicalize_url)(url, \*[, keep_fragment])         | Reduce a URL to a stable identity for deduplication.                                                                                              |
| [`request_digest`](_autosummary/scraped.acquire.html.md#scraped.acquire.request_digest)(request, \*[, vary_headers])        | Cache key for a request: what actually distinguishes one fetch from another.                                                                      |
| [`body_digest`](_autosummary/scraped.acquire.html.md#scraped.acquire.body_digest)(body)                                  | Content address of a payload.                                                                                                                     |
| [`robots_sitemaps`](_autosummary/scraped.acquire.html.md#scraped.acquire.robots_sitemaps)(robots_txt)                        | Sitemap URLs declared in a robots.txt.                                                                                                            |

### Classes

| [`SitePattern`](_autosummary/scraped.acquire.html.md#scraped.acquire.SitePattern)(host[, generator, transport, ...])     | What is known about one host.                                                           |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`Capture`](_autosummary/scraped.acquire.html.md#scraped.acquire.Capture)(request, response[, fetched_at, ...])      | One fetch, with provenance.                                                             |
| [`Request`](_autosummary/scraped.acquire.html.md#scraped.acquire.Request)(url[, method, headers, body])              | What we asked for.                                                                      |
| [`Response`](_autosummary/scraped.acquire.html.md#scraped.acquire.Response)(status, final_url[, headers, ...])        | What came back, minus the payload itself.                                               |
| [`SiteProfile`](_autosummary/scraped.acquire.html.md#scraped.acquire.SiteProfile)(url, host[, status, ...])              | What one site will hand over, and how hard it intends to make it.                       |
| [`StateBlob`](_autosummary/scraped.acquire.html.md#scraped.acquire.StateBlob)(kind, marker, raw, size[, ...])          | One embedded structured-data payload found in an HTML document.                         |
| [`FetcherInfo`](_autosummary/scraped.acquire.html.md#scraped.acquire.FetcherInfo)([client_name, client_version, ...])    | Which machinery produced this capture, and at what transport rung.                      |
| [`PolicyOutcome`](_autosummary/scraped.acquire.html.md#scraped.acquire.PolicyOutcome)([robots_checked, ...])               | Whether policy was consulted, and what it said.                                         |
| [`ProbeMarks`](_autosummary/scraped.acquire.html.md#scraped.acquire.ProbeMarks)([state_blob_markers, ...])              | Cheap structural facts noticed at capture time.                                         |
| [`Fetcher`](_autosummary/scraped.acquire.html.md#scraped.acquire.Fetcher)(\*args, \*\*kwargs)                        | The dependency-injection seam of the whole package.                                     |
| [`HttpFetcher`](_autosummary/scraped.acquire.html.md#scraped.acquire.HttpFetcher)([transport, timeout, headers, ...])    | A `Fetcher` that turns requests into provenance-bearing captures.                       |
| [`CurlCffiTransport`](_autosummary/scraped.acquire.html.md#scraped.acquire.CurlCffiTransport)([impersonate])                   | Browser-impersonating transport — the default, and where you should start.              |
| [`UrllibTransport`](_autosummary/scraped.acquire.html.md#scraped.acquire.UrllibTransport)()                                  | Stdlib transport.                                                                       |
| [`BrowserFetcher`](_autosummary/scraped.acquire.html.md#scraped.acquire.BrowserFetcher)(session[, wait_until, ...])         | A `Fetcher` that drives a real browser and writes its evidence to disk.                 |
| [`BrowserSession`](_autosummary/scraped.acquire.html.md#scraped.acquire.BrowserSession)([artifact_dir, headless, ...])      | A browser context configured so results cannot be lost.                                 |
| [`BrowserArtifacts`](_autosummary/scraped.acquire.html.md#scraped.acquire.BrowserArtifacts)([har_path, downloads_dir, ...])   | Where this fetch's evidence landed on disk.                                             |
| [`RobotsPolicy`](_autosummary/scraped.acquire.html.md#scraped.acquire.RobotsPolicy)(get_robots_txt[, user_agent, ...])    | Robots compliance, defaulting to on.                                                    |
| [`Politeness`](_autosummary/scraped.acquire.html.md#scraped.acquire.Politeness)([min_interval, jitter, \_last, \_lock]) | Per-host pacing.                                                                        |
| [`CaptureStore`](_autosummary/scraped.acquire.html.md#scraped.acquire.CaptureStore)(metadata, bodies)                     | A `Mapping[request_digest, Capture]` over two content stores.                           |
| [`ApiCandidate`](_autosummary/scraped.acquire.html.md#scraped.acquire.ApiCandidate)(capture, found, occurrences, ...)     | A recorded request whose response contains some of the target strings.                  |
| [`GraphQLOperation`](_autosummary/scraped.acquire.html.md#scraped.acquire.GraphQLOperation)(operation_name, query[, ...])     | One GraphQL operation as recorded: its name, text (if sent), variables, persisted hash. |
| [`Pagination`](_autosummary/scraped.acquire.html.md#scraped.acquire.Pagination)(kind[, params, page_size, total, ...])  | How a request pages through its results, as far as one request and response show.       |
| [`StopRules`](_autosummary/scraped.acquire.html.md#scraped.acquire.StopRules)([max_steps, max_failures, max_seconds])  | Numeric ceilings on one acquisition job.                                                |
| [`AcquisitionBudget`](_autosummary/scraped.acquire.html.md#scraped.acquire.AcquisitionBudget)([rules, clock, steps, ...])      | Counts steps, failures and elapsed time against `StopRules`.                            |
| [`AcquisitionReport`](_autosummary/scraped.acquire.html.md#scraped.acquire.AcquisitionReport)(stopped_reason[, claims, ...])   | What the acquisition subagent returns.                                                  |
| [`Claim`](_autosummary/scraped.acquire.html.md#scraped.acquire.Claim)(text[, validated, evidence])                 | One finding, with how far it was validated and where its evidence is on disk.           |
| [`Validated`](_autosummary/scraped.acquire.html.md#scraped.acquire.Validated)(\*values)                                | Whether a claim was checked against the captured bytes.                                 |
| [`SelfCritique`](_autosummary/scraped.acquire.html.md#scraped.acquire.SelfCritique)([gaps, skipped_steps, ...])           | What the report does not cover, and why it might be wrong.                              |

### Exceptions

| [`RobotsDisallowed`](_autosummary/scraped.acquire.html.md#scraped.acquire.RobotsDisallowed)                             | The robots policy forbids this URL and no override was given.             |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`BudgetExhausted`](_autosummary/scraped.acquire.html.md#scraped.acquire.BudgetExhausted)                              | Raised by `AcquisitionBudget.attempt` when a stop rule has already fired. |
| [`ChallengeEncountered`](_autosummary/scraped.acquire.html.md#scraped.acquire.ChallengeEncountered)(url, \*[, vendor, ...]) | A bot-protection challenge was served instead of content.                 |

### *class* scraped.acquire.AcquisitionBudget(rules=StopRules(), clock=<built-in function monotonic>, steps=0, failures=0, errors=list(), \_stopped=None, \_started=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Counts steps, failures and elapsed time against `StopRules`.

Use `attempt` for every unit of work. It counts the step before running it and
counts a failure for *any* exception, whatever its type, so there is exactly
one place a failure can be recorded. Exceptions are swallowed by default (the
loop goes on to its next move) and kept in `errors`; pass `reraise=True` to
propagate after counting.

```pycon
>>> clock = iter([0.0, 0.0, 400.0]).__next__
>>> b = AcquisitionBudget(StopRules(max_seconds=300), clock=clock)
>>> with b.attempt("probe"):
...     pass
>>> b.stopped_reason
'max_seconds'
```

#### attempt(label, `*`, reraise=False)

Run one step under the budget. Raises `BudgetExhausted` if already stopped.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### clock()

monotonic() -> float

Monotonic clock, cannot go backward.

#### record_failure(label, error)

The single place a failure is counted.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### stop(reason)

Stop for a caller-given reason (e.g. `"done"`, `"challenge"`).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### *property* stopped_reason *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

Why the job stopped, or None while it may continue.

### *class* scraped.acquire.AcquisitionReport(stopped_reason, claims=(), artifacts=(), critique=SelfCritique(), word_budget=400)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the acquisition subagent returns. Never a payload: paths to artifacts.

```pycon
>>> r = AcquisitionReport(
...     stopped_reason="done",
...     claims=[Claim("listing data is in __NEXT_DATA__", "YES", ["runs/a.json"])],
...     artifacts=["runs/a.json"],
... )
>>> r.check() is r
True
>>> print(r.to_markdown().splitlines()[0])
**Stopped:** done
```

#### check()

Raise ValueError if the report breaks its contract; return it otherwise.

* **Return type:**
  [`AcquisitionReport`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.AcquisitionReport)

#### *classmethod* from_budget(budget, \*\*kwargs)

Build a report whose `stopped_reason` comes from the budget that ran the job.

* **Return type:**
  [`AcquisitionReport`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.AcquisitionReport)

### *class* scraped.acquire.ApiCandidate(capture, found, occurrences, payload)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A recorded request whose response contains some of the target strings.

### *class* scraped.acquire.BrowserArtifacts(har_path=None, downloads_dir=None, storage_state_path=None, captured_json=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Where this fetch’s evidence landed on disk.

Paths, never payloads. The HAR in particular is both the safety net (every
byte the page received is on disk regardless of what the page did with it)
and the input to internal-API discovery.

### *class* scraped.acquire.BrowserFetcher(session, wait_until='domcontentloaded', settle_ms=0, robots=None, raise_on_challenge=True, rung=5)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that drives a real browser and writes its evidence to disk.

Same callable shape as the HTTP rungs, so callers do not know or care which
transport is underneath.

### *class* scraped.acquire.BrowserSession(artifact_dir=<factory>, headless=False, storage_state=None, record_har=True, har_url_filter=None, capture_json_responses=True, channel=None, viewport=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A browser context configured so results cannot be lost.

Use as a context manager. Artifacts go to `artifact_dir`; nothing of
consequence is returned through memory alone.

#### artifacts()

Where everything landed.

* **Return type:**
  [`BrowserArtifacts`](_autosummary/scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.BrowserArtifacts)

#### save_storage_state(path=None)

Persist cookies and origin storage so cheap rungs can reuse this session.

**Treat the result as a credential.** It carries live session cookies:
never commit it, and scope its lifetime deliberately.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### *exception* scraped.acquire.BudgetExhausted

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Raised by `AcquisitionBudget.attempt` when a stop rule has already fired.

### *class* scraped.acquire.Capture(request, response, fetched_at=utcnow(), elapsed_ms=0.0, fetcher=FetcherInfo(), policy=PolicyOutcome(), probe=ProbeMarks(), body=b'')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One fetch, with provenance.

The body is carried in memory here; stores persist it separately, keyed by
`response.body_sha256`.

#### *property* blocked *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether this looks like an access-control rejection rather than an error.

#### *classmethod* from_body(request, body, `*`, status=200, \*\*kwargs)

Build a capture from a payload, deriving the content address.

Convenience for tests, replays, and fetchers that already hold the bytes.

* **Return type:**
  [`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)

#### metadata()

Everything except the payload, JSON-ready.

This is what a store persists alongside the content-addressed body.

A `bytes` request body is base64-encoded rather than stringified. JSON’s
`default=str` turns bytes into their *repr*, which round-trips to a
corrupted `str` with no error at write time — and rung (b), calling a
site’s internal JSON/GraphQL API, is POST-shaped by definition, so this
is the common case rather than an exotic one.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

#### *property* ok *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the status is a success code.

#### text(`*`, encoding=None, errors='replace')

Decode the body, explicitly.

Decoding is the extraction layer’s concern; this is a convenience, and it
is deliberate about the fact that a choice is being made.

```pycon
>>> Capture.from_body(Request("u"), b"hi").text()
'hi'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### to_json(\*\*kwargs)

Serialize the metadata.

Deliberately no `default=` fallback: an unserializable field should fail
loudly here rather than be silently stringified into the store.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* scraped.acquire.CaptureStore(metadata, bodies)

Bases: [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)

A `Mapping[request_digest, Capture]` over two content stores.

`metadata` and `bodies` are any `MutableMapping` — a dict, a `dol` directory
store, an S3 store. That is the whole migration story: local-dir to cloud is a
constructor change and touches no acquisition logic.

#### add(capture)

Store a capture under its own request digest; return the digest.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### *classmethod* in_memory()

A store backed by dicts. For tests and one-shot jobs.

* **Return type:**
  [`CaptureStore`](_autosummary/scraped.acquire.cache.html.md#scraped.acquire.cache.CaptureStore)

### *exception* scraped.acquire.ChallengeEncountered(url, `*`, vendor=None, interactive=False, status=None)

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

A bot-protection challenge was served instead of content.

Raised rather than returned so that a challenge can never be mistaken for
data by a caller that forgot to check. Carries what is needed to decide what
to do next — and “solve it” is not among the options.

### *class* scraped.acquire.Claim(text, validated=Validated.NO, evidence=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One finding, with how far it was validated and where its evidence is on disk.

### *class* scraped.acquire.CurlCffiTransport(impersonate='chrome')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Browser-impersonating transport — the default, and where you should start.

Reproduces a real browser’s TLS ClientHello and HTTP/2 settings, which is what
makes the difference on origins that fingerprint the client rather than
reading the User-Agent.

### *class* scraped.acquire.Fetcher(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

The dependency-injection seam of the whole package.

Every transport rung — plain HTTP, impersonating HTTP, browser — is just a
callable of this shape. This is the generalization of the older
`acquire_content(uri_to_content, ...)` seam.

### *class* scraped.acquire.FetcherInfo(client_name='unknown', client_version='', impersonate_profile=None, transport_rung=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Which machinery produced this capture, and at what transport rung.

### *class* scraped.acquire.GraphQLOperation(operation_name, query, variables=dict(), persisted_hash=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One GraphQL operation as recorded: its name, text (if sent), variables, persisted hash.

### *class* scraped.acquire.HttpFetcher(transport=CurlCffiTransport(), timeout=30.0, headers=dict(), robots=None, politeness=None, max_attempts=4, max_retry_after=120.0, raise_on_challenge=True)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that turns requests into provenance-bearing captures.

Owns the concerns that must not be reimplemented per job: robots policy,
per-host politeness, jittered retries, challenge detection, and the automatic
state-blob scan that makes the result useful to the extraction layer.

### *class* scraped.acquire.Pagination(kind, params=dict(), page_size=None, total=None, next_cursor=None, pages_needed=None, deep_paging_capped=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

How a request pages through its results, as far as one request and response show.

`kind` is `"offset"`, `"page"`, `"cursor"` or `None` (no paging
seen). `params` names the request parameters that page (a `variables.`
prefix for GraphQL variables). `deep_paging_capped` is true when `total`
needs more than the cap’s pages at `page_size`: then partition the query
space instead of paging deeper.

### *class* scraped.acquire.PolicyOutcome(robots_checked=False, robots_allowed=None, robots_override_reason=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Whether policy was consulted, and what it said.

Recording the override *reason* is the point: “did we respect robots on this
capture” becomes a queryable fact rather than an archaeology exercise.

### *class* scraped.acquire.Politeness(min_interval=1.0, jitter=0.5, \_last=dict(), \_lock=allocate_lock())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-host pacing. Per-host, never global — one slow site must not throttle
every other one.

```pycon
>>> pace = Politeness(min_interval=0.0, jitter=0.0)
>>> pace.wait("https://example.com/a")  # returns immediately
0.0
```

#### wait(url, `*`, crawl_delay=None)

Sleep as long as politeness requires; return the seconds slept.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### *class* scraped.acquire.ProbeMarks(state_blob_markers=(), ld_json_count=0, truncated=False, challenge_vendor=None, challenge_serving=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Cheap structural facts noticed at capture time.

Filled in automatically for HTML captures. This is the seam to the extraction
layer: it says *where the structured data is* without extracting anything.

#### challenge_serving *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Whether a challenge was served *instead of* content. A `challenge_vendor`
without this only records who guards the origin.

#### truncated *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

a silent corruption that
otherwise only shows up downstream.

* **Type:**
  Body shorter than the declared Content-Length

### *class* scraped.acquire.Request(url, method='GET', headers=dict(), body=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What we asked for.

### *class* scraped.acquire.Response(status, final_url, headers=dict(), redirect_chain=(), body_sha256='', body_len=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What came back, minus the payload itself.

#### *property* content_type *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Lowercased `Content-Type`, or empty string when absent.

#### *property* is_textual *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the declared content type suggests text rather than binary.

```pycon
>>> Response(200, "u", {"Content-Type": "text/html"}).is_textual
True
>>> Response(200, "u", {"Content-Type": "image/png"}).is_textual
False
```

### *exception* scraped.acquire.RobotsDisallowed

Bases: [`PermissionError`](https://docs.python.org/3/builtins/exceptions.html#PermissionError)

The robots policy forbids this URL and no override was given.

### *class* scraped.acquire.RobotsPolicy(get_robots_txt, user_agent='scraped/acquire (+https://github.com/thorwhalen/scraped)', enabled=True, override_reason=None, \_cache=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Robots compliance, defaulting to on.

`get_robots_txt` is injected so this module never performs I/O itself — which
keeps it testable and avoids a circular dependency on the fetchers.

Set `override_reason` to proceed despite a disallow. The reason is recorded in
the capture; there is deliberately no way to override *silently*.

#### allowed(url)

Whether the policy permits this URL. `None` when unknown.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### check(url)

Evaluate the policy, without raising.

* **Return type:**
  [`PolicyOutcome`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.PolicyOutcome)

#### crawl_delay(url)

Any `Crawl-delay` the site asks for.

RFC 9309 deliberately excluded `Crawl-delay` from the standard, but it is
a widely honored convention and honoring it is free.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### enforce(url)

Evaluate the policy and raise if it forbids the URL.

```pycon
>>> policy = RobotsPolicy(get_robots_txt=lambda h: "User-agent: *\nDisallow: /")
>>> policy.enforce("https://example.com/a")
Traceback (most recent call last):
    ...
scraped.acquire.policy.RobotsDisallowed: robots.txt disallows https://example.com/a
```

* **Return type:**
  [`PolicyOutcome`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.PolicyOutcome)

### *class* scraped.acquire.SelfCritique(gaps=(), skipped_steps=(), assumptions=(), staleness_risk='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the report does not cover, and why it might be wrong.

### *class* scraped.acquire.SitePattern(host, generator='', transport='', payload='', pagination='', cap='', seen='', notes=(), authenticated=False, private=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What is known about one host. Every field but `host` is optional.

#### merged(newer)

This pattern updated by `newer`: its set fields win, notes accumulate.

* **Return type:**
  [`SitePattern`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)

### *class* scraped.acquire.SiteProfile(url, host, status=None, content_type='', robots_allowed=None, crawl_delay=None, sitemaps=(), serves_json=False, state_blobs=tuple(), challenge_vendor=None, challenge_interactive=False, challenge_serving=False, generator=None, notes=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What one site will hand over, and how hard it intends to make it.

#### *property* best_payload_rung *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The most structured payload available, named.

This is the recommendation: `api` beats `state_blob` beats `dom`.

#### summary()

A few lines a human or an agent can act on directly.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* scraped.acquire.StateBlob(kind, marker, raw, size, element_id=None, data=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One embedded structured-data payload found in an HTML document.

#### *property* parsed *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the payload was decodable as JSON.

`False` with a non-empty `raw` means the payload needs a format-specific
parser — React Flight chunks and Nuxt 2 function expressions are the
common cases.

### *class* scraped.acquire.StopRules(max_steps=12, max_failures=3, max_seconds=300.0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Numeric ceilings on one acquisition job. All three bind; the first hit wins.

### *class* scraped.acquire.UrllibTransport

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Stdlib transport. Zero dependencies, maximally detectable.

Useful for robots.txt, sitemaps, and any origin that does not care — but it
advertises an OpenSSL TLS fingerprint, so treat a `403` here as uninformative
until retried on the impersonating rung.

After a redirect, `Cookie` and `Authorization` are repeated only on the server they
were meant for. Give a proxy’s credentials in its address (`http://user:pass@proxy`):
a `Proxy-Authorization` header is not repeated. An opener set with
`urllib.request.install_opener` is not used.

### *class* scraped.acquire.Validated(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Whether a claim was checked against the captured bytes.

### scraped.acquire.body_digest(body)

Content address of a payload.

```pycon
>>> body_digest(b"")[:8]
'e3b0c442'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.browser_check_requirements(`*`, verbose=True)

Report what the browser rung needs and what is actually present.

Guides rather than fails: this rung is an optional extra, so the useful
behaviour is to say precisely what to install.

```pycon
>>> report = check_requirements(verbose=False)
>>> set(report) == {"driver", "browser_binary", "ready", "instructions"}
True
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scraped.acquire.cached(fetcher, store, \*, revalidate=False, should_cache=<function <lambda>>)

Wrap a fetcher so repeated requests are served from `store`.

Two modes:

- **fetch-once** (default) — a hit is returned as-is; a re-run costs nothing.
- **revalidate** — a hit’s validators are sent as `If-None-Match` /
  `If-Modified-Since`, and a `304` reuses the stored body. This is what makes
  incremental crawls cheap without going stale.

Only successful captures are cached by default: caching a `403` would make an
unblocked retry impossible without clearing the store.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Request`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Request)], [`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]

### scraped.acquire.canonicalize_url(url, `*`, keep_fragment=False)

Reduce a URL to a stable identity for deduplication.

Lowercases scheme and host, drops the default port, normalizes dot segments,
strips a trailing slash on non-root paths, removes tracking parameters, sorts
the query, and drops the fragment (which is client-side by definition).

```pycon
>>> canonicalize_url("https://example.com")
'https://example.com/'
>>> canonicalize_url("https://example.com/a/")
'https://example.com/a'
>>> canonicalize_url("https://example.com/a/./b/../c")
'https://example.com/a/c'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.capture_store(rootdir)

A directory-backed store, creating the directories it needs.

Uses `dol` so the same object works over a local directory, S3, or anything
else with a `Mapping` face.

`~` is expanded and both subdirectories are created up front: `dol.Files`
does neither, so without this the first write fails with a bare `KeyError`
from the underlying `open()`.

```pycon
>>> import tempfile, os
>>> store = capture_store(os.path.join(tempfile.mkdtemp(), "job"))
>>> from .capture import Capture, Request
>>> digest = store.add(Capture.from_body(Request("https://x.com/a"), b"hi"))
>>> store[digest].body
b'hi'
```

* **Return type:**
  [`CaptureStore`](_autosummary/scraped.acquire.cache.html.md#scraped.acquire.cache.CaptureStore)

### scraped.acquire.classify(status, headers, body='')

One-word verdict driving the escalation decision.

Returns one of: `ok`, `challenge`, `rate_limited`, `forbidden`, `not_found`,
`client_error`, `server_error`, `auth_required`, `empty`.

```pycon
>>> classify(429, {}, "")
'rate_limited'
>>> classify(200, {}, "")
'empty'
```

A bare 403 is the most common block there is, and must never read as success:

```pycon
>>> classify(403, {}, "nope")
'forbidden'
>>> classify(451, {}, "nope")
'client_error'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.client_code(candidate, `*`, drop_headers=frozenset({'accept-encoding', 'connection', 'content-length', 'host'}), keep_credentials=False)

A runnable Python snippet that sends the recorded request again through [`scraped.acquire.fetch()`](_autosummary/scraped.acquire.html.md#scraped.acquire.fetch).

```pycon
>>> code = client_code(Request("https://example.com/api/items", headers={"Cookie": "s=1"}))
>>> print(code)
from scraped.acquire import fetch

capture = fetch(
    'https://example.com/api/items',
    method='GET',
    headers={},
    body=None,
)
print(capture.response.status, capture.text()[:500])
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.default_fetcher(`*`, robots=True, \*\*kwargs)

The recommended starting fetcher: impersonating, polite, robots-respecting.

Robots compliance defaults to **on**, per the design: an override must be a
deliberate, attributable act. Pass a `RobotsPolicy(override_reason=...)` as
`robots=` to supply your own — the reason is recorded in every capture — or
`robots=False` to disable the check entirely.

Falls back to the stdlib transport when `curl_cffi` is unavailable, so the
package stays usable and is merely *less capable* without it.

* **Return type:**
  [`HttpFetcher`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.HttpFetcher)

### scraped.acquire.detect_challenge(status, headers, body='')

Identify a bot-protection challenge from cheap signals.

Checks headers and cookies before the body, since those are harder to fake
and cheaper to inspect. The body is scanned in full: an earlier version
truncated it, which hid widgets and challenge markers on large pages — and a
missed challenge is the expensive direction of this error.

```pycon
>>> bool(detect_challenge(200, {}, "<html>fine</html>"))
False
>>> detect_challenge(403, {"cf-mitigated": "challenge"}, "").serving
True
```

A protected site emits vendor headers on successful responses too. That
identifies the guard; it does not mean you were stopped:

```pycon
>>> verdict = detect_challenge(200, {"x-datadome": "protected"}, "<html>data</html>")
>>> verdict.vendor, verdict.serving
('datadome', False)
```

An interactive widget is terminal, not an escalation cue:

```pycon
>>> detect_challenge(200, {}, '<div class="cf-turnstile" data-sitekey="x">').interactive
True
```

* **Return type:**
  `ChallengeVerdict`

### scraped.acquire.discover_api(source, targets, `*`, min_found=1, include_assets=False, case_sensitive=False)

Recorded requests ranked by how well their responses carry `targets`.

`targets` are strings you can see on the page (a title, a price, a name).
Ranked by the number of distinct targets found, then payload kind
(structured before text before HTML), then total occurrences, then the
smallest body. Failed responses (status 400 and up, or no status) are left
out, and so are redirects (status 3xx: their bodies are not the data) and
script, style, image and font assets unless `include_assets`. A response
without a useful content type is sniffed (JSON, else text). Targets equal
after case folding count once.

```pycon
>>> har = {"log": {"entries": [
...   {"request": {"method": "GET", "url": "https://example.com/item/7"},
...    "response": {"status": 200, "content": {"mimeType": "text/html",
...                 "text": "<h1>Blue Kettle</h1><p>12.50</p>"}}},
...   {"request": {"method": "GET", "url": "https://example.com/api/item/7"},
...    "response": {"status": 200, "content": {"mimeType": "application/json",
...                 "text": '{"name": "Blue Kettle", "price": "12.50"}'}}}]}}
>>> [(c.request.url, c.payload) for c in discover_api(har, ["blue kettle", "12.50"])]
[('https://example.com/api/item/7', 'structured'), ('https://example.com/item/7', 'document')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`ApiCandidate`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.ApiCandidate)]

### scraped.acquire.fetch(url, `*`, fetcher=None, \*\*request_kwargs)

Fetch one URL into a `Capture`, using sensible defaults.

The simple thing made simple: an impersonating transport, per-host politeness,
jittered retries, challenge detection, and an automatic state-blob scan — none
of which you have to name to get.

For anything beyond one URL, build a fetcher once and reuse it, so politeness
and caching are shared across the job.

* **Return type:**
  [`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)

### scraped.acquire.graphql_operations(request)

The GraphQL operations a request carries: a POST JSON body (one, or a batch), or GET parameters.

```pycon
>>> body = b'{"operationName": "Items", "query": "query Items { items { id } }", "variables": {"first": 50}}'
>>> [op.operation_name for op in graphql_operations(Request("https://example.com/graphql", "POST", body=body))]
['Items']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`GraphQLOperation`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.GraphQLOperation)]

### scraped.acquire.har_captures(source)

The entries of a HAR as [`Capture`](_autosummary/scraped.acquire.html.md#scraped.acquire.Capture) records, in recorded order.

```pycon
>>> har = {"log": {"entries": [{
...     "request": {"method": "GET", "url": "https://example.com/api/items?page=1",
...                 "headers": [{"name": "Accept", "value": "application/json"}]},
...     "response": {"status": 200, "headers": [],
...                  "content": {"mimeType": "application/json", "text": '{"items": []}'}}}]}}
>>> [c.request.url for c in har_captures(har)]
['https://example.com/api/items?page=1']
```

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]

### scraped.acquire.is_private_host(host)

Whether `host` names a private network rather than a public site.

Conservative: a name whose last label is not a public top-level label (an IP
shorthand like `127.1`, a dotless name) counts as private.

```pycon
>>> [is_private_host(h) for h in ("example.com", "https://10.0.0.7:80", "intranet",
...                                "wiki.corp.", "127.1", "[::1]:8080")]
[False, True, True, True, True, True]
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scraped.acquire.pagination_shape(capture, `*`, deep_page_cap=100)

The paging style of a recorded request, its page size, and whether deep paging would hit a cap.

```pycon
>>> req = Request("https://example.com/api/items?offset=0&limit=50")
>>> shape = pagination_shape(Capture.from_body(req, b'{"total": 12000, "items": []}'))
>>> shape.kind, shape.page_size, shape.pages_needed, shape.deep_paging_capped
('offset', 50, 240, True)
```

* **Return type:**
  [`Pagination`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.Pagination)

### scraped.acquire.pattern_from_run(profile, `*`, transport, payload, pagination=None, cap='', notes=(), authenticated=False)

A pattern from a run’s [`SiteProfile`](_autosummary/scraped.acquire.html.md#scraped.acquire.SiteProfile) and what worked.

`pagination` is a [`pagination_shape()`](_autosummary/scraped.acquire.html.md#scraped.acquire.pagination_shape) result, or None.

* **Return type:**
  [`SitePattern`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)

### scraped.acquire.persisted_queries(captures)

`{sha256Hash: query text}` recovered from recorded requests that sent both.

Apollo’s hash is the sha256 of the exact query text, so a pair is kept only
when the text hashes to it (the text as sent; a client that reformats the
query would not match, and is left out rather than guessed).

```pycon
>>> q = "query Items { items { id } }"
>>> h = hashlib.sha256(q.encode()).hexdigest()
>>> body = json.dumps({"query": q, "extensions": {"persistedQuery": {"version": 1, "sha256Hash": h}}})
>>> c = Capture.from_body(Request("https://example.com/graphql", "POST", body=body.encode()), b"{}")
>>> persisted_queries([c]) == {h: q}
True
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scraped.acquire.persisted_query_misses(captures)

Recorded requests the server answered with `PersistedQueryNotFound`: the client’s next request for that hash carries the text.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]

### scraped.acquire.probe(url, `*`, fetcher=None, check_json=True)

Reconnoitre a URL: what is available, and what is in the way.

Performs at most three requests (robots.txt, a JSON-negotiation probe, and the
page itself) and never raises on a challenge — the whole point is to *report*
the obstacle rather than trip over it.

* **Return type:**
  [`SiteProfile`](_autosummary/scraped.acquire.html.md#scraped.acquire.SiteProfile)

### scraped.acquire.recall(host, `*`, public=None, local=None, seed=None)

What is known about `host`, or None.

The seed entry (`seed`, default [`seed_path()`](_autosummary/scraped.acquire.html.md#scraped.acquire.seed_path)), updated by the public entry,
updated by the local one. Pass `seed=""` to skip the seed. A result that drew on
the local file is marked `private`, so passing it back to [`remember()`](_autosummary/scraped.acquire.html.md#scraped.acquire.remember) can
never copy the local facts into the public file.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`SitePattern`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)]

### scraped.acquire.remember(pattern, `*`, public=None, local=None, private=None, today=None)

The post-run step: merge `pattern` into its file and return that file’s path.

It goes to the local file when `private` is true, or when it is left as None and
`is_private()` says so. Passing `private=False` for an authenticated or
internal pattern, or one holding secret-looking text, raises `ValueError`: that
is the leak this split exists to stop. The files default to `default_paths()`;
pass `public=seed_path()` to commit a public pattern back to the package.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.replay_request(candidate, `*`, drop_headers=frozenset({'accept-encoding', 'connection', 'content-length', 'host'}), keep_credentials=False)

The recorded request, ready to send again at rung 1, minus `drop_headers`.

Headers that look like credentials (any name matching
`CREDENTIAL_HEADER_RE`: cookies, authorization, tokens, API keys,
CSRF) are dropped unless `keep_credentials`: the recording’s session is
not yours to reuse silently. Credentials inside the URL are not touched.

* **Return type:**
  [`Request`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Request)

### scraped.acquire.report_json_schema()

JSON schema of `AcquisitionReport.to_dict`, for an agent’s return contract.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scraped.acquire.request_digest(request, `*`, vary_headers=('accept', 'accept-language', 'authorization', 'cookie'))

Cache key for a request: what actually distinguishes one fetch from another.

Canonicalized URL + method + the subset of headers that plausibly vary the
response + a hash of any body. Deliberately ignores headers that only add
noise (User-Agent, tracing ids), because fragmenting the cache on those makes
re-runs expensive for no correctness gain.

```pycon
>>> a = Request("https://x.com/p?b=2&a=1")
>>> b = Request("https://x.com/p?a=1&b=2")
>>> request_digest(a) == request_digest(b)  # query order is not meaningful
True
>>> c = Request("https://x.com/p?a=1&b=2", headers={"User-Agent": "whatever"})
>>> request_digest(b) == request_digest(c)  # noise headers ignored
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.robots_sitemaps(robots_txt)

Sitemap URLs declared in a robots.txt.

The `Sitemap:` directive is independent of any `User-agent` block, which is
why it is parsed separately from the access rules.

```pycon
>>> robots_sitemaps("User-agent: *\nSitemap: https://x.com/sitemap.xml")
['https://x.com/sitemap.xml']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scraped.acquire.scan_state_blobs(html, `*`, min_generic_size=2048, include_generic=True)

Find every embedded structured-data payload, largest first.

Recognizes framework-specific markers (Next.js, Nuxt, Apollo, Redux, Remix,
Angular TransferState), standardized JSON-LD, and — when `include_generic` —
any sufficiently large bare JSON script.

```pycon
>>> html = '''
... <script type="application/ld+json">{"@type":"Product"}</script>
... <script>window.__APOLLO_STATE__ = {"Product:1":{"name":"x"}};</script>
... '''
>>> sorted(b.kind for b in scan_state_blobs(html))
['apollo', 'ld_json']
```

JSON-LD is worth trying first when present: it is standardized, so it is the
most stable payload on the web.

```pycon
>>> blob = next(b for b in scan_state_blobs(html) if b.kind == 'ld_json')
>>> blob.data['@type']
'Product'
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`StateBlob`](_autosummary/scraped.acquire.blobs.html.md#scraped.acquire.blobs.StateBlob)]

### scraped.acquire.seed_path()

The `site-patterns.md` shipped beside the `scraped-acquire` skill: seed data.

[`recall()`](_autosummary/scraped.acquire.html.md#scraped.acquire.recall) reads it first; [`remember()`](_autosummary/scraped.acquire.html.md#scraped.acquire.remember) writes to it only when it is passed
explicitly as `public` (a contributor committing a pattern back to the package).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.state_blob_markers(html)

The marker names present, cheapest possible summary for capture metadata.

```pycon
>>> state_blob_markers('<script id="__NEXT_DATA__" type="application/json">{}</script>')
['__NEXT_DATA__']
```

* **Return type:**
  [`Sequence`](https://docs.python.org/3/library/typing.html#typing.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scraped.acquire.storage_state_headers(path, `*`, url_host)

Turn a saved `storage_state` into a `Cookie` header for cheap fetchers.

This is rung 4, and the reason the browser is worth paying for once: capture
the session in a browser, then do the actual work with an impersonating HTTP
client at a fraction of the cost.

`url_host` is the exact host the header is for: send the header to that host only,
and make one header per host. A cookie is included when it belongs to that host, as
a browser decides it: its domain is the host itself, or starts with a dot and the
host is under it. Cookies without a domain and expired cookies are left out.

The scheme and path of the later requests are not known here, so `secure` and
`path` do not filter: use the header over https, as those cookies expect.

```pycon
>>> import json, tempfile, pathlib
>>> state = {"cookies": [{"name": "a", "value": "1", "domain": "x.com"}]}
>>> path = pathlib.Path(tempfile.mkdtemp()) / "s.json"
>>> _ = path.write_text(json.dumps(state))
>>> storage_state_headers(path, url_host="x.com")
{'Cookie': 'a=1'}
>>> storage_state_headers(path, url_host="y.com")
{}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### Modules

| [`api_shape`](_autosummary/scraped.acquire.api_shape.html.md#module-scraped.acquire.api_shape)         | What a discovered API call is: its GraphQL operation and its pagination (scraped#5, part 2).   |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| [`blobs`](_autosummary/scraped.acquire.blobs.html.md#module-scraped.acquire.blobs)                 | Find the structured data a page already contains, without parsing its DOM.                     |
| [`cache`](_autosummary/scraped.acquire.cache.html.md#module-scraped.acquire.cache)                 | Caching: make a re-run free, and make change detection fall out for nothing.                   |
| [`capture`](_autosummary/scraped.acquire.capture.html.md#module-scraped.acquire.capture)             | The `Capture` record: an immutable, provenance-bearing result of one fetch.                    |
| [`fetchers`](_autosummary/scraped.acquire.fetchers.html.md#module-scraped.acquire.fetchers)           | Transport rungs: the interchangeable ways of actually getting bytes.                           |
| [`har`](_autosummary/scraped.acquire.har.html.md#module-scraped.acquire.har)                     | Internal-API discovery from a HAR: rung 3 of the payload ladder (scraped#5).                   |
| [`policy`](_autosummary/scraped.acquire.policy.html.md#module-scraped.acquire.policy)               | Policy: robots compliance, politeness, and retries.                                            |
| [`report`](_autosummary/scraped.acquire.report.html.md#module-scraped.acquire.report)               | The acquisition subagent's contract: bounded effort in, a report (never a payload) out.        |
| [`signals`](_autosummary/scraped.acquire.signals.html.md#module-scraped.acquire.signals)             | Diagnostic signals: reading what a response is actually telling you.                           |
| [`site_patterns`](_autosummary/scraped.acquire.site_patterns.html.md#module-scraped.acquire.site_patterns) | Site-pattern memory: what one job learned about a site, kept for the next one.                 |
| [`url`](_autosummary/scraped.acquire.url.html.md#module-scraped.acquire.url)                     | URL canonicalization — the dedup key for the frontier and the cache.                           |


# _autosummary/scraped.acquire.api_shape.html.md

# scraped.acquire.api_shape

What a discovered API call is: its GraphQL operation and its pagination (scraped#5, part 2).

Once [`discover_api()`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.discover_api) has found the request, two
questions decide whether it can be replayed for the whole dataset:

- **GraphQL persisted queries.** Clients using Apollo *Automatic Persisted
  Queries* send only a hash (`extensions.persistedQuery.sha256Hash`). A server
  that has not seen the hash answers `PersistedQueryNotFound`, and the client
  retries with the full query text, so a HAR that caught the first, uncached
  request, or that miss-and-retry, holds the text. [`persisted_queries()`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.persisted_queries)
  recovers `{hash: query}` from a HAR’s captures, keeping only text whose
  sha256 matches the hash.
- **Pagination.** [`pagination_shape()`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.pagination_shape) reads one request and its response for
  the paging style (offset/limit, page number, or cursor), the page size and any
  total. Deep paging is often capped (typically around page 100 to 200 at 50 per
  page); when the total implies more pages than `deep_page_cap`, the shape says
  so, because then the only complete strategy is partitioning the query space
  (by date, category, price range) into slices that each stay under the cap.

Everything here reads recorded requests; nothing touches the network.

### Module Attributes

| [`DFLT_DEEP_PAGE_CAP`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.DFLT_DEEP_PAGE_CAP)   | Pages beyond which a deep-paging cap is likely; see [`pagination_shape()`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.pagination_shape).   |
|-----------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`graphql_operations`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.graphql_operations)(request)                    | The GraphQL operations a request carries: a POST JSON body (one, or a batch), or GET parameters.                               |
|-------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------|
| [`persisted_queries`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.persisted_queries)(captures)                    | `{sha256Hash: query text}` recovered from recorded requests that sent both.                                                    |
| [`persisted_query_misses`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.persisted_query_misses)(captures)               | Recorded requests the server answered with `PersistedQueryNotFound`: the client's next request for that hash carries the text. |
| [`pagination_shape`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.pagination_shape)(capture, \*[, deep_page_cap]) | The paging style of a recorded request, its page size, and whether deep paging would hit a cap.                                |

### Classes

| [`GraphQLOperation`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.GraphQLOperation)(operation_name, query[, ...])    | One GraphQL operation as recorded: its name, text (if sent), variables, persisted hash.   |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| [`Pagination`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.Pagination)(kind[, params, page_size, total, ...]) | How a request pages through its results, as far as one request and response show.         |

### scraped.acquire.api_shape.DFLT_DEEP_PAGE_CAP *= 100*

Pages beyond which a deep-paging cap is likely; see [`pagination_shape()`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.pagination_shape).

### *class* scraped.acquire.api_shape.GraphQLOperation(operation_name, query, variables=dict(), persisted_hash=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One GraphQL operation as recorded: its name, text (if sent), variables, persisted hash.

### *class* scraped.acquire.api_shape.Pagination(kind, params=dict(), page_size=None, total=None, next_cursor=None, pages_needed=None, deep_paging_capped=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

How a request pages through its results, as far as one request and response show.

`kind` is `"offset"`, `"page"`, `"cursor"` or `None` (no paging
seen). `params` names the request parameters that page (a `variables.`
prefix for GraphQL variables). `deep_paging_capped` is true when `total`
needs more than the cap’s pages at `page_size`: then partition the query
space instead of paging deeper.

### scraped.acquire.api_shape.graphql_operations(request)

The GraphQL operations a request carries: a POST JSON body (one, or a batch), or GET parameters.

```pycon
>>> body = b'{"operationName": "Items", "query": "query Items { items { id } }", "variables": {"first": 50}}'
>>> [op.operation_name for op in graphql_operations(Request("https://example.com/graphql", "POST", body=body))]
['Items']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`GraphQLOperation`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.GraphQLOperation)]

### scraped.acquire.api_shape.pagination_shape(capture, `*`, deep_page_cap=100)

The paging style of a recorded request, its page size, and whether deep paging would hit a cap.

```pycon
>>> req = Request("https://example.com/api/items?offset=0&limit=50")
>>> shape = pagination_shape(Capture.from_body(req, b'{"total": 12000, "items": []}'))
>>> shape.kind, shape.page_size, shape.pages_needed, shape.deep_paging_capped
('offset', 50, 240, True)
```

* **Return type:**
  [`Pagination`](_autosummary/scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.Pagination)

### scraped.acquire.api_shape.persisted_queries(captures)

`{sha256Hash: query text}` recovered from recorded requests that sent both.

Apollo’s hash is the sha256 of the exact query text, so a pair is kept only
when the text hashes to it (the text as sent; a client that reformats the
query would not match, and is left out rather than guessed).

```pycon
>>> q = "query Items { items { id } }"
>>> h = hashlib.sha256(q.encode()).hexdigest()
>>> body = json.dumps({"query": q, "extensions": {"persistedQuery": {"version": 1, "sha256Hash": h}}})
>>> c = Capture.from_body(Request("https://example.com/graphql", "POST", body=body.encode()), b"{}")
>>> persisted_queries([c]) == {h: q}
True
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scraped.acquire.api_shape.persisted_query_misses(captures)

Recorded requests the server answered with `PersistedQueryNotFound`: the client’s next request for that hash carries the text.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]


# _autosummary/scraped.acquire.blobs.html.md

# scraped.acquire.blobs

Find the structured data a page already contains, without parsing its DOM.

Server-rendered sites routinely ship their own object graph inside the HTML —
`__NEXT_DATA__`, `__APOLLO_STATE__`, JSON-LD, and friends. Reading that blob is
strictly better than scraping the DOM: it is the data rather than a *rendering*
of the data, it is complete even when the DOM lazily renders only what is
visible, and it survives CSS and markup redesigns.

This module is the seam to the extraction layer. It does not extract anything; it
reports *where the structured data is* and how big it is, and leaves the choosing
to the caller.

```pycon
>>> html = '<html><script id="__NEXT_DATA__" type="application/json">{"a":1}</script></html>'
>>> blobs = scan_state_blobs(html)
>>> [(b.kind, b.data) for b in blobs]
[('next_data', {'a': 1})]
```

Lazily-rendered listings are the motivating case: a DOM scrape of a paginated
site returned 35/32/29 items on pages that each held 35, while the state blob
held all of them on every page.

### Functions

| [`scan_state_blobs`](_autosummary/scraped.acquire.blobs.html.md#scraped.acquire.blobs.scan_state_blobs)(html, \*[, ...])   | Find every embedded structured-data payload, largest first.               |
|--------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`state_blob_markers`](_autosummary/scraped.acquire.blobs.html.md#scraped.acquire.blobs.state_blob_markers)(html)            | The marker names present, cheapest possible summary for capture metadata. |
| [`iter_script_texts`](_autosummary/scraped.acquire.blobs.html.md#scraped.acquire.blobs.iter_script_texts)(html)             | Yield `(attributes, body)` for every `<script>` element.                  |

### Classes

| [`StateBlob`](_autosummary/scraped.acquire.blobs.html.md#scraped.acquire.blobs.StateBlob)(kind, marker, raw, size[, ...])   | One embedded structured-data payload found in an HTML document.   |
|----------------------------------------------------------------------------------------------|-------------------------------------------------------------------|

### *class* scraped.acquire.blobs.StateBlob(kind, marker, raw, size, element_id=None, data=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One embedded structured-data payload found in an HTML document.

#### *property* parsed *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the payload was decodable as JSON.

`False` with a non-empty `raw` means the payload needs a format-specific
parser — React Flight chunks and Nuxt 2 function expressions are the
common cases.

### scraped.acquire.blobs.iter_script_texts(html)

Yield `(attributes, body)` for every `<script>` element.

A regex rather than a DOM parse, deliberately: this must work on truncated,
malformed, and challenge-page HTML where a parser may bail.

```pycon
>>> list(iter_script_texts('<script type="x" id="y">B</script>'))
[({'type': 'x', 'id': 'y'}, 'B')]
```

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

### scraped.acquire.blobs.scan_state_blobs(html, `*`, min_generic_size=2048, include_generic=True)

Find every embedded structured-data payload, largest first.

Recognizes framework-specific markers (Next.js, Nuxt, Apollo, Redux, Remix,
Angular TransferState), standardized JSON-LD, and — when `include_generic` —
any sufficiently large bare JSON script.

```pycon
>>> html = '''
... <script type="application/ld+json">{"@type":"Product"}</script>
... <script>window.__APOLLO_STATE__ = {"Product:1":{"name":"x"}};</script>
... '''
>>> sorted(b.kind for b in scan_state_blobs(html))
['apollo', 'ld_json']
```

JSON-LD is worth trying first when present: it is standardized, so it is the
most stable payload on the web.

```pycon
>>> blob = next(b for b in scan_state_blobs(html) if b.kind == 'ld_json')
>>> blob.data['@type']
'Product'
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`StateBlob`](_autosummary/scraped.acquire.blobs.html.md#scraped.acquire.blobs.StateBlob)]

### scraped.acquire.blobs.state_blob_markers(html)

The marker names present, cheapest possible summary for capture metadata.

```pycon
>>> state_blob_markers('<script id="__NEXT_DATA__" type="application/json">{}</script>')
['__NEXT_DATA__']
```

* **Return type:**
  [`Sequence`](https://docs.python.org/3/library/typing.html#typing.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]


# _autosummary/scraped.acquire.cache.html.md

# scraped.acquire.cache

Caching: make a re-run free, and make change detection fall out for nothing.

This is what makes iterating on the *extraction* half tolerable — you should be
able to re-run an extraction a hundred times without touching the network once.

The cache is owned here rather than imported because the popular HTTP caches bind
to a specific client’s transport stack (`requests.Session`, httpx transports) and
none of them work with an impersonating libcurl-based client. Since cache entries
must also carry provenance and survive a client swap, the right shape is a plain
`Mapping` keyed by request digest.

Bodies are stored separately, keyed by their own SHA-256. That single choice buys
deduplication (the same payload at five URLs is stored once) and change detection
(a digest that did not change means the page did not change).

```pycon
>>> store = CaptureStore.in_memory()
>>> fetcher = cached(lambda request: Capture.from_body(request, b"hi"), store)
>>> first = fetcher(Request("https://example.com"))
>>> second = fetcher(Request("https://example.com"))   # served from the store
>>> first.response.body_sha256 == second.response.body_sha256
True
>>> len(store)
1
```

### Functions

| [`cached`](_autosummary/scraped.acquire.cache.html.md#scraped.acquire.cache.cached)(fetcher, store, \*[, revalidate, ...])   | Wrap a fetcher so repeated requests are served from `store`.   |
|--------------------------------------------------------------------------------------------------|----------------------------------------------------------------|
| [`capture_store`](_autosummary/scraped.acquire.cache.html.md#scraped.acquire.cache.capture_store)(rootdir)                          | A directory-backed store, creating the directories it needs.   |

### Classes

| [`CaptureStore`](_autosummary/scraped.acquire.cache.html.md#scraped.acquire.cache.CaptureStore)(metadata, bodies)   | A `Mapping[request_digest, Capture]` over two content stores.   |
|-----------------------------------------------------------------------------------|-----------------------------------------------------------------|

### *class* scraped.acquire.cache.CaptureStore(metadata, bodies)

Bases: [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)

A `Mapping[request_digest, Capture]` over two content stores.

`metadata` and `bodies` are any `MutableMapping` — a dict, a `dol` directory
store, an S3 store. That is the whole migration story: local-dir to cloud is a
constructor change and touches no acquisition logic.

#### add(capture)

Store a capture under its own request digest; return the digest.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### *classmethod* in_memory()

A store backed by dicts. For tests and one-shot jobs.

* **Return type:**
  [`CaptureStore`](_autosummary/scraped.acquire.cache.html.md#scraped.acquire.cache.CaptureStore)

### scraped.acquire.cache.cached(fetcher, store, \*, revalidate=False, should_cache=<function <lambda>>)

Wrap a fetcher so repeated requests are served from `store`.

Two modes:

- **fetch-once** (default) — a hit is returned as-is; a re-run costs nothing.
- **revalidate** — a hit’s validators are sent as `If-None-Match` /
  `If-Modified-Since`, and a `304` reuses the stored body. This is what makes
  incremental crawls cheap without going stale.

Only successful captures are cached by default: caching a `403` would make an
unblocked retry impossible without clearing the store.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Request`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Request)], [`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]

### scraped.acquire.cache.capture_store(rootdir)

A directory-backed store, creating the directories it needs.

Uses `dol` so the same object works over a local directory, S3, or anything
else with a `Mapping` face.

`~` is expanded and both subdirectories are created up front: `dol.Files`
does neither, so without this the first write fails with a bare `KeyError`
from the underlying `open()`.

```pycon
>>> import tempfile, os
>>> store = capture_store(os.path.join(tempfile.mkdtemp(), "job"))
>>> from .capture import Capture, Request
>>> digest = store.add(Capture.from_body(Request("https://x.com/a"), b"hi"))
>>> store[digest].body
b'hi'
```

* **Return type:**
  [`CaptureStore`](_autosummary/scraped.acquire.cache.html.md#scraped.acquire.cache.CaptureStore)


# _autosummary/scraped.acquire.capture.html.md

# scraped.acquire.capture

The `Capture` record: an immutable, provenance-bearing result of one fetch.

A `Capture` is deliberately isomorphic to a WARC (ISO 28500) request/response
pair, so that emitting real WARC later is a serialization change rather than a
redesign. It carries everything needed to answer “where did this byte string come
from, when, how, and were we allowed to take it” without re-reading the network.

Two invariants matter:

- **Raw bytes, never decoded text.** Decoding is a lossy interpretation and
  belongs to the extraction layer. `Capture.text()` exists for convenience but is
  explicit about the encoding it chose.
- **Body is content-addressed.** `body_sha256` is the identity of the payload,
  which buys deduplication, change detection, and cheap re-runs together.

```pycon
>>> capture = Capture.from_body(
...     Request("https://example.com"), b"<html></html>", status=200
... )
>>> capture.response.status
200
>>> capture.response.body_len
13
>>> capture.ok
True
```

### Functions

| [`body_digest`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.body_digest)(body)                           | Content address of a payload.                                                |
|----------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`request_digest`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.request_digest)(request, \*[, vary_headers]) | Cache key for a request: what actually distinguishes one fetch from another. |
| [`utcnow`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.utcnow)()                                    | Timezone-aware current time.                                                 |

### Classes

| [`Request`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Request)(url[, method, headers, body])           | What we asked for.                                                 |
|--------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|
| [`Response`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Response)(status, final_url[, headers, ...])     | What came back, minus the payload itself.                          |
| [`FetcherInfo`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.FetcherInfo)([client_name, client_version, ...]) | Which machinery produced this capture, and at what transport rung. |
| [`PolicyOutcome`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.PolicyOutcome)([robots_checked, ...])            | Whether policy was consulted, and what it said.                    |
| [`ProbeMarks`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.ProbeMarks)([state_blob_markers, ...])           | Cheap structural facts noticed at capture time.                    |
| [`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)(request, response[, fetched_at, ...])   | One fetch, with provenance.                                        |
| [`Fetcher`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Fetcher)(\*args, \*\*kwargs)                     | The dependency-injection seam of the whole package.                |

### *class* scraped.acquire.capture.Capture(request, response, fetched_at=utcnow(), elapsed_ms=0.0, fetcher=FetcherInfo(), policy=PolicyOutcome(), probe=ProbeMarks(), body=b'')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One fetch, with provenance.

The body is carried in memory here; stores persist it separately, keyed by
`response.body_sha256`.

#### *property* blocked *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether this looks like an access-control rejection rather than an error.

#### *classmethod* from_body(request, body, `*`, status=200, \*\*kwargs)

Build a capture from a payload, deriving the content address.

Convenience for tests, replays, and fetchers that already hold the bytes.

* **Return type:**
  [`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)

#### metadata()

Everything except the payload, JSON-ready.

This is what a store persists alongside the content-addressed body.

A `bytes` request body is base64-encoded rather than stringified. JSON’s
`default=str` turns bytes into their *repr*, which round-trips to a
corrupted `str` with no error at write time — and rung (b), calling a
site’s internal JSON/GraphQL API, is POST-shaped by definition, so this
is the common case rather than an exotic one.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

#### *property* ok *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the status is a success code.

#### text(`*`, encoding=None, errors='replace')

Decode the body, explicitly.

Decoding is the extraction layer’s concern; this is a convenience, and it
is deliberate about the fact that a choice is being made.

```pycon
>>> Capture.from_body(Request("u"), b"hi").text()
'hi'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### to_json(\*\*kwargs)

Serialize the metadata.

Deliberately no `default=` fallback: an unserializable field should fail
loudly here rather than be silently stringified into the store.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* scraped.acquire.capture.Fetcher(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

The dependency-injection seam of the whole package.

Every transport rung — plain HTTP, impersonating HTTP, browser — is just a
callable of this shape. This is the generalization of the older
`acquire_content(uri_to_content, ...)` seam.

### *class* scraped.acquire.capture.FetcherInfo(client_name='unknown', client_version='', impersonate_profile=None, transport_rung=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Which machinery produced this capture, and at what transport rung.

### *class* scraped.acquire.capture.PolicyOutcome(robots_checked=False, robots_allowed=None, robots_override_reason=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Whether policy was consulted, and what it said.

Recording the override *reason* is the point: “did we respect robots on this
capture” becomes a queryable fact rather than an archaeology exercise.

### *class* scraped.acquire.capture.ProbeMarks(state_blob_markers=(), ld_json_count=0, truncated=False, challenge_vendor=None, challenge_serving=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Cheap structural facts noticed at capture time.

Filled in automatically for HTML captures. This is the seam to the extraction
layer: it says *where the structured data is* without extracting anything.

#### challenge_serving *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

Whether a challenge was served *instead of* content. A `challenge_vendor`
without this only records who guards the origin.

#### truncated *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= False*

a silent corruption that
otherwise only shows up downstream.

* **Type:**
  Body shorter than the declared Content-Length

### *class* scraped.acquire.capture.Request(url, method='GET', headers=dict(), body=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What we asked for.

### *class* scraped.acquire.capture.Response(status, final_url, headers=dict(), redirect_chain=(), body_sha256='', body_len=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What came back, minus the payload itself.

#### *property* content_type *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Lowercased `Content-Type`, or empty string when absent.

#### *property* is_textual *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the declared content type suggests text rather than binary.

```pycon
>>> Response(200, "u", {"Content-Type": "text/html"}).is_textual
True
>>> Response(200, "u", {"Content-Type": "image/png"}).is_textual
False
```

### scraped.acquire.capture.body_digest(body)

Content address of a payload.

```pycon
>>> body_digest(b"")[:8]
'e3b0c442'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.capture.request_digest(request, `*`, vary_headers=('accept', 'accept-language', 'authorization', 'cookie'))

Cache key for a request: what actually distinguishes one fetch from another.

Canonicalized URL + method + the subset of headers that plausibly vary the
response + a hash of any body. Deliberately ignores headers that only add
noise (User-Agent, tracing ids), because fragmenting the cache on those makes
re-runs expensive for no correctness gain.

```pycon
>>> a = Request("https://x.com/p?b=2&a=1")
>>> b = Request("https://x.com/p?a=1&b=2")
>>> request_digest(a) == request_digest(b)  # query order is not meaningful
True
>>> c = Request("https://x.com/p?a=1&b=2", headers={"User-Agent": "whatever"})
>>> request_digest(b) == request_digest(c)  # noise headers ignored
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.capture.utcnow()

Timezone-aware current time. Provenance timestamps are always UTC.

```pycon
>>> utcnow().tzinfo is timezone.utc
True
```

* **Return type:**
  [`datetime`](https://docs.python.org/3/library/datetime.html#datetime.datetime)


# _autosummary/scraped.acquire.fetchers.html.md

# scraped.acquire.fetchers

Transport rungs: the interchangeable ways of actually getting bytes.

Every fetcher is a `Callable[[Request], Capture]`, so rungs are swappable without
any caller knowing which one is in play. Rung numbers follow the transport ladder
in `misc/docs/acquisition-architecture.md`.

The browser rung imports cleanly without a browser installed — the driver is
imported only when a session is actually opened — so `check_requirements()` can
tell you what is missing instead of an `ImportError` doing it badly.

### Functions

| [`default_fetcher`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.default_fetcher)(\*[, robots])             | The recommended starting fetcher: impersonating, polite, robots-respecting.   |
|--------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| [`robots_reader`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.robots_reader)(transport)                  | A `robots.txt` reader that bypasses policy, so checking cannot recurse.       |
| [`browser_check_requirements`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.browser_check_requirements)(\*[, verbose]) | Report what the browser rung needs and what is actually present.              |
| [`storage_state_headers`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.storage_state_headers)(path, \*, url_host) | Turn a saved `storage_state` into a `Cookie` header for cheap fetchers.       |

### Classes

| [`HttpFetcher`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.HttpFetcher)([transport, timeout, headers, ...])   | A `Fetcher` that turns requests into provenance-bearing captures.          |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------|
| [`UrllibTransport`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.UrllibTransport)()                                 | Stdlib transport.                                                          |
| [`CurlCffiTransport`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.CurlCffiTransport)([impersonate])                  | Browser-impersonating transport — the default, and where you should start. |
| [`BrowserFetcher`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.BrowserFetcher)(session[, wait_until, ...])        | A `Fetcher` that drives a real browser and writes its evidence to disk.    |
| [`BrowserSession`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.BrowserSession)([artifact_dir, headless, ...])     | A browser context configured so results cannot be lost.                    |
| [`BrowserArtifacts`](_autosummary/scraped.acquire.fetchers.html.md#scraped.acquire.fetchers.BrowserArtifacts)([har_path, downloads_dir, ...])  | Where this fetch's evidence landed on disk.                                |

### *class* scraped.acquire.fetchers.BrowserArtifacts(har_path=None, downloads_dir=None, storage_state_path=None, captured_json=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Where this fetch’s evidence landed on disk.

Paths, never payloads. The HAR in particular is both the safety net (every
byte the page received is on disk regardless of what the page did with it)
and the input to internal-API discovery.

### *class* scraped.acquire.fetchers.BrowserFetcher(session, wait_until='domcontentloaded', settle_ms=0, robots=None, raise_on_challenge=True, rung=5)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that drives a real browser and writes its evidence to disk.

Same callable shape as the HTTP rungs, so callers do not know or care which
transport is underneath.

### *class* scraped.acquire.fetchers.BrowserSession(artifact_dir=<factory>, headless=False, storage_state=None, record_har=True, har_url_filter=None, capture_json_responses=True, channel=None, viewport=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A browser context configured so results cannot be lost.

Use as a context manager. Artifacts go to `artifact_dir`; nothing of
consequence is returned through memory alone.

#### artifacts()

Where everything landed.

* **Return type:**
  [`BrowserArtifacts`](_autosummary/scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.BrowserArtifacts)

#### save_storage_state(path=None)

Persist cookies and origin storage so cheap rungs can reuse this session.

**Treat the result as a credential.** It carries live session cookies:
never commit it, and scope its lifetime deliberately.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### *class* scraped.acquire.fetchers.CurlCffiTransport(impersonate='chrome')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Browser-impersonating transport — the default, and where you should start.

Reproduces a real browser’s TLS ClientHello and HTTP/2 settings, which is what
makes the difference on origins that fingerprint the client rather than
reading the User-Agent.

### *class* scraped.acquire.fetchers.HttpFetcher(transport=CurlCffiTransport(), timeout=30.0, headers=dict(), robots=None, politeness=None, max_attempts=4, max_retry_after=120.0, raise_on_challenge=True)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that turns requests into provenance-bearing captures.

Owns the concerns that must not be reimplemented per job: robots policy,
per-host politeness, jittered retries, challenge detection, and the automatic
state-blob scan that makes the result useful to the extraction layer.

### *class* scraped.acquire.fetchers.UrllibTransport

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Stdlib transport. Zero dependencies, maximally detectable.

Useful for robots.txt, sitemaps, and any origin that does not care — but it
advertises an OpenSSL TLS fingerprint, so treat a `403` here as uninformative
until retried on the impersonating rung.

After a redirect, `Cookie` and `Authorization` are repeated only on the server they
were meant for. Give a proxy’s credentials in its address (`http://user:pass@proxy`):
a `Proxy-Authorization` header is not repeated. An opener set with
`urllib.request.install_opener` is not used.

### scraped.acquire.fetchers.browser_check_requirements(`*`, verbose=True)

Report what the browser rung needs and what is actually present.

Guides rather than fails: this rung is an optional extra, so the useful
behaviour is to say precisely what to install.

```pycon
>>> report = check_requirements(verbose=False)
>>> set(report) == {"driver", "browser_binary", "ready", "instructions"}
True
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scraped.acquire.fetchers.default_fetcher(`*`, robots=True, \*\*kwargs)

The recommended starting fetcher: impersonating, polite, robots-respecting.

Robots compliance defaults to **on**, per the design: an override must be a
deliberate, attributable act. Pass a `RobotsPolicy(override_reason=...)` as
`robots=` to supply your own — the reason is recorded in every capture — or
`robots=False` to disable the check entirely.

Falls back to the stdlib transport when `curl_cffi` is unavailable, so the
package stays usable and is merely *less capable* without it.

* **Return type:**
  [`HttpFetcher`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.HttpFetcher)

### scraped.acquire.fetchers.robots_reader(transport)

A `robots.txt` reader that bypasses policy, so checking cannot recurse.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]

### scraped.acquire.fetchers.storage_state_headers(path, `*`, url_host)

Turn a saved `storage_state` into a `Cookie` header for cheap fetchers.

This is rung 4, and the reason the browser is worth paying for once: capture
the session in a browser, then do the actual work with an impersonating HTTP
client at a fraction of the cost.

`url_host` is the exact host the header is for: send the header to that host only,
and make one header per host. A cookie is included when it belongs to that host, as
a browser decides it: its domain is the host itself, or starts with a dot and the
host is under it. Cookies without a domain and expired cookies are left out.

The scheme and path of the later requests are not known here, so `secure` and
`path` do not filter: use the header over https, as those cookies expect.

```pycon
>>> import json, tempfile, pathlib
>>> state = {"cookies": [{"name": "a", "value": "1", "domain": "x.com"}]}
>>> path = pathlib.Path(tempfile.mkdtemp()) / "s.json"
>>> _ = path.write_text(json.dumps(state))
>>> storage_state_headers(path, url_host="x.com")
{'Cookie': 'a=1'}
>>> storage_state_headers(path, url_host="y.com")
{}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### Modules

| [`browser`](_autosummary/scraped.acquire.fetchers.browser.html.md#module-scraped.acquire.fetchers.browser)   | Transport rungs 4–5: a real browser, with disk-first defaults.     |
|----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|
| [`http`](_autosummary/scraped.acquire.fetchers.http.html.md#module-scraped.acquire.fetchers.http)         | HTTP transport rungs 1–2: plain and browser-impersonating clients. |


# _autosummary/scraped.acquire.fetchers.browser.html.md

# scraped.acquire.fetchers.browser

Transport rungs 4–5: a real browser, with disk-first defaults.

The design constraint here is **not** stealth. It is that a payload must never
travel through the caller’s context. Getting results *out* of an automated
browser is a distinct and expensive failure class — three independent gates (the
agent harness’s tool-output cap, the 1 MB CDP frame limit, and Chrome’s Local
Network Access enforcement, which makes a page’s `fetch` to `127.0.0.1` stall
*silently*) block the obvious routes. See
`misc/docs/browser-result-exfiltration.md`.

So the rule this module enforces:

> The browser writes to disk; the caller reads the file path.

`record_har_path` and `downloads_path` are set at context creation and are not
optional. Every fetch returns a `Capture` plus paths to artifacts on the real
filesystem, and the HAR doubles as the discovery input for the internal-API rung.

**Caveat on provenance at this rung:** a `Capture.body` here is
`page.content()` — a re-serialized DOM, not the bytes the server sent — so
`body_sha256` hashes a *rendering*. The package-wide ‘raw bytes, never decoded
text’ invariant holds at the HTTP rungs; here the HAR is the byte-exact record.

Two traps worth knowing before reading the code:

- \*\*Patched drivers run `page.evaluate` in an isolated world\*\*, which cannot see
  main-world globals. `page.evaluate(() => window.__NEXT_DATA__)` returns
  `undefined` there. So state blobs are parsed from `page.content()` *text*, and
  evaluation is the fallback rather than the primary path.
- **Paying for a browser once is the point.** Capture `storage_state` and hand it
  back to a cheap HTTP fetcher (rung 4) rather than driving the browser for every
  page.

### Functions

| [`check_requirements`](_autosummary/scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.check_requirements)(\*[, verbose])         | Report what the browser rung needs and what is actually present.        |
|--------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`storage_state_headers`](_autosummary/scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.storage_state_headers)(path, \*, url_host) | Turn a saved `storage_state` into a `Cookie` header for cheap fetchers. |

### Classes

| [`BrowserArtifacts`](_autosummary/scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.BrowserArtifacts)([har_path, downloads_dir, ...])   | Where this fetch's evidence landed on disk.                             |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`BrowserFetcher`](_autosummary/scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.BrowserFetcher)(session[, wait_until, ...])         | A `Fetcher` that drives a real browser and writes its evidence to disk. |
| [`BrowserSession`](_autosummary/scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.BrowserSession)([artifact_dir, headless, ...])      | A browser context configured so results cannot be lost.                 |

### *class* scraped.acquire.fetchers.browser.BrowserArtifacts(har_path=None, downloads_dir=None, storage_state_path=None, captured_json=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Where this fetch’s evidence landed on disk.

Paths, never payloads. The HAR in particular is both the safety net (every
byte the page received is on disk regardless of what the page did with it)
and the input to internal-API discovery.

### *class* scraped.acquire.fetchers.browser.BrowserFetcher(session, wait_until='domcontentloaded', settle_ms=0, robots=None, raise_on_challenge=True, rung=5)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that drives a real browser and writes its evidence to disk.

Same callable shape as the HTTP rungs, so callers do not know or care which
transport is underneath.

### *class* scraped.acquire.fetchers.browser.BrowserSession(artifact_dir=<factory>, headless=False, storage_state=None, record_har=True, har_url_filter=None, capture_json_responses=True, channel=None, viewport=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A browser context configured so results cannot be lost.

Use as a context manager. Artifacts go to `artifact_dir`; nothing of
consequence is returned through memory alone.

#### artifacts()

Where everything landed.

* **Return type:**
  [`BrowserArtifacts`](_autosummary/scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.BrowserArtifacts)

#### save_storage_state(path=None)

Persist cookies and origin storage so cheap rungs can reuse this session.

**Treat the result as a credential.** It carries live session cookies:
never commit it, and scope its lifetime deliberately.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.fetchers.browser.check_requirements(`*`, verbose=True)

Report what the browser rung needs and what is actually present.

Guides rather than fails: this rung is an optional extra, so the useful
behaviour is to say precisely what to install.

```pycon
>>> report = check_requirements(verbose=False)
>>> set(report) == {"driver", "browser_binary", "ready", "instructions"}
True
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scraped.acquire.fetchers.browser.storage_state_headers(path, `*`, url_host)

Turn a saved `storage_state` into a `Cookie` header for cheap fetchers.

This is rung 4, and the reason the browser is worth paying for once: capture
the session in a browser, then do the actual work with an impersonating HTTP
client at a fraction of the cost.

`url_host` is the exact host the header is for: send the header to that host only,
and make one header per host. A cookie is included when it belongs to that host, as
a browser decides it: its domain is the host itself, or starts with a dot and the
host is under it. Cookies without a domain and expired cookies are left out.

The scheme and path of the later requests are not known here, so `secure` and
`path` do not filter: use the header over https, as those cookies expect.

```pycon
>>> import json, tempfile, pathlib
>>> state = {"cookies": [{"name": "a", "value": "1", "domain": "x.com"}]}
>>> path = pathlib.Path(tempfile.mkdtemp()) / "s.json"
>>> _ = path.write_text(json.dumps(state))
>>> storage_state_headers(path, url_host="x.com")
{'Cookie': 'a=1'}
>>> storage_state_headers(path, url_host="y.com")
{}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/scraped.acquire.fetchers.http.html.md

# scraped.acquire.fetchers.http

HTTP transport rungs 1–2: plain and browser-impersonating clients.

Start at the impersonating client, not a plain one. The marginal cost is a single
keyword argument and it removes an entire failure class — TLS (JA3/JA4), HTTP/2
and header-order fingerprinting — which otherwise presents as an unexplained
`403` on a URL that works fine in a browser.

Transports sit behind a facade because this corner of the ecosystem churns hard:
clients get abandoned, relicensed, and renamed on a yearly cadence. Swapping the
transport must never touch calling code.

```pycon
>>> fetcher = HttpFetcher(transport=_EchoTransport(b"<html>ok</html>"))
>>> capture = fetcher(Request("https://example.com"))
>>> capture.ok, capture.response.body_len
(True, 15)
>>> capture.fetcher.transport_rung
1
```

### Functions

| [`robots_reader`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.robots_reader)(transport)      | A `robots.txt` reader that bypasses policy, so checking cannot recurse.     |
|--------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`default_fetcher`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.default_fetcher)(\*[, robots]) | The recommended starting fetcher: impersonating, polite, robots-respecting. |

### Classes

| [`TransportResult`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.TransportResult)(status, headers, body, final_url)   | The raw outcome of one network call, before any policy or provenance.      |
|------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------|
| [`Transport`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.Transport)(\*args, \*\*kwargs)                       | A client that can perform one HTTP request.                                |
| [`UrllibTransport`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.UrllibTransport)()                                   | Stdlib transport.                                                          |
| [`CurlCffiTransport`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.CurlCffiTransport)([impersonate])                    | Browser-impersonating transport — the default, and where you should start. |
| [`HttpFetcher`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.HttpFetcher)([transport, timeout, headers, ...])     | A `Fetcher` that turns requests into provenance-bearing captures.          |

### *class* scraped.acquire.fetchers.http.CurlCffiTransport(impersonate='chrome')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Browser-impersonating transport — the default, and where you should start.

Reproduces a real browser’s TLS ClientHello and HTTP/2 settings, which is what
makes the difference on origins that fingerprint the client rather than
reading the User-Agent.

### *class* scraped.acquire.fetchers.http.HttpFetcher(transport=CurlCffiTransport(), timeout=30.0, headers=dict(), robots=None, politeness=None, max_attempts=4, max_retry_after=120.0, raise_on_challenge=True)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that turns requests into provenance-bearing captures.

Owns the concerns that must not be reimplemented per job: robots policy,
per-host politeness, jittered retries, challenge detection, and the automatic
state-blob scan that makes the result useful to the extraction layer.

### *class* scraped.acquire.fetchers.http.Transport(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

A client that can perform one HTTP request.

The narrow waist of the package: everything above it is policy, provenance,
and diagnosis; everything below it is somebody else’s library.

#### send(request, `*`, timeout)

Perform the request.

* **Return type:**
  [`TransportResult`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.TransportResult)

### *class* scraped.acquire.fetchers.http.TransportResult(status, headers, body, final_url, redirect_chain=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

The raw outcome of one network call, before any policy or provenance.

### *class* scraped.acquire.fetchers.http.UrllibTransport

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Stdlib transport. Zero dependencies, maximally detectable.

Useful for robots.txt, sitemaps, and any origin that does not care — but it
advertises an OpenSSL TLS fingerprint, so treat a `403` here as uninformative
until retried on the impersonating rung.

After a redirect, `Cookie` and `Authorization` are repeated only on the server they
were meant for. Give a proxy’s credentials in its address (`http://user:pass@proxy`):
a `Proxy-Authorization` header is not repeated. An opener set with
`urllib.request.install_opener` is not used.

### scraped.acquire.fetchers.http.default_fetcher(`*`, robots=True, \*\*kwargs)

The recommended starting fetcher: impersonating, polite, robots-respecting.

Robots compliance defaults to **on**, per the design: an override must be a
deliberate, attributable act. Pass a `RobotsPolicy(override_reason=...)` as
`robots=` to supply your own — the reason is recorded in every capture — or
`robots=False` to disable the check entirely.

Falls back to the stdlib transport when `curl_cffi` is unavailable, so the
package stays usable and is merely *less capable* without it.

* **Return type:**
  [`HttpFetcher`](_autosummary/scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.HttpFetcher)

### scraped.acquire.fetchers.http.robots_reader(transport)

A `robots.txt` reader that bypasses policy, so checking cannot recurse.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]


# _autosummary/scraped.acquire.har.html.md

# scraped.acquire.har

Internal-API discovery from a HAR: rung 3 of the payload ladder (scraped#5).

A browser session records a HAR (Phase 2 does this by default). Somewhere in it
is the request the page itself made for the data you want, usually a JSON or
GraphQL call. Finding it buys a stable, paginated, machine-readable endpoint
that outlives several DOM redesigns.

- [`har_captures()`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.har_captures) reads a HAR (a `.har` file, Playwright’s `.har.zip`
  with bodies stored beside it, or an already-parsed mapping) into
  [`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture) records: the same record every
  > fetcher produces, so the rest of the package applies unchanged.
- [`discover_api()`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.discover_api) ranks those captures by how many of your target strings
  their response bodies contain, a structured payload before an HTML one, and
  script or style assets last (a bundle that merely mentions a label is not the
  data).
- [`replay_request()`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.replay_request) and [`client_code()`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.client_code) turn the winner into a request
  you can send again at rung 1 (plain HTTP), as a value or as a runnable snippet.

Everything here reads files; nothing touches the network.

### Module Attributes

| [`DFLT_DROP_HEADERS`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.DFLT_DROP_HEADERS)    | Request headers a replay should not send because the transport sets them.                                                     |
|-----------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| [`CREDENTIAL_HEADER_RE`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.CREDENTIAL_HEADER_RE) | A header whose name matches this carries the recorded session's credentials, and a replay drops it unless `keep_credentials`. |

### Functions

| [`har_captures`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.har_captures)(source)                               | The entries of a HAR as `Capture` records, in recorded order.                                                                                                           |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`discover_api`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.discover_api)(source, targets, \*[, ...])           | Recorded requests ranked by how well their responses carry `targets`.                                                                                                   |
| [`replay_request`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.replay_request)(candidate, \*[, drop_headers, ...]) | The recorded request, ready to send again at rung 1, minus `drop_headers`.                                                                                              |
| [`client_code`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.client_code)(candidate, \*[, drop_headers, ...])    | A runnable Python snippet that sends the recorded request again through [`scraped.acquire.fetch()`](_autosummary/scraped.acquire.html.md#scraped.acquire.fetch). |

### Classes

| [`ApiCandidate`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.ApiCandidate)(capture, found, occurrences, ...)   | A recorded request whose response contains some of the target strings.   |
|---------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------|

### *class* scraped.acquire.har.ApiCandidate(capture, found, occurrences, payload)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A recorded request whose response contains some of the target strings.

### scraped.acquire.har.CREDENTIAL_HEADER_RE *= re.compile('cookie|auth|token|api[-_]?key|secret|session|csrf|xsrf|signature', re.IGNORECASE)*

A header whose name matches this carries the recorded session’s credentials,
and a replay drops it unless `keep_credentials`.

### scraped.acquire.har.DFLT_DROP_HEADERS *= frozenset({'accept-encoding', 'connection', 'content-length', 'host'})*

Request headers a replay should not send because the transport sets them.
HTTP/2 pseudo-headers (`:authority`) are always dropped too.

### scraped.acquire.har.client_code(candidate, `*`, drop_headers=frozenset({'accept-encoding', 'connection', 'content-length', 'host'}), keep_credentials=False)

A runnable Python snippet that sends the recorded request again through [`scraped.acquire.fetch()`](_autosummary/scraped.acquire.html.md#scraped.acquire.fetch).

```pycon
>>> code = client_code(Request("https://example.com/api/items", headers={"Cookie": "s=1"}))
>>> print(code)
from scraped.acquire import fetch

capture = fetch(
    'https://example.com/api/items',
    method='GET',
    headers={},
    body=None,
)
print(capture.response.status, capture.text()[:500])
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.har.discover_api(source, targets, `*`, min_found=1, include_assets=False, case_sensitive=False)

Recorded requests ranked by how well their responses carry `targets`.

`targets` are strings you can see on the page (a title, a price, a name).
Ranked by the number of distinct targets found, then payload kind
(structured before text before HTML), then total occurrences, then the
smallest body. Failed responses (status 400 and up, or no status) are left
out, and so are redirects (status 3xx: their bodies are not the data) and
script, style, image and font assets unless `include_assets`. A response
without a useful content type is sniffed (JSON, else text). Targets equal
after case folding count once.

```pycon
>>> har = {"log": {"entries": [
...   {"request": {"method": "GET", "url": "https://example.com/item/7"},
...    "response": {"status": 200, "content": {"mimeType": "text/html",
...                 "text": "<h1>Blue Kettle</h1><p>12.50</p>"}}},
...   {"request": {"method": "GET", "url": "https://example.com/api/item/7"},
...    "response": {"status": 200, "content": {"mimeType": "application/json",
...                 "text": '{"name": "Blue Kettle", "price": "12.50"}'}}}]}}
>>> [(c.request.url, c.payload) for c in discover_api(har, ["blue kettle", "12.50"])]
[('https://example.com/api/item/7', 'structured'), ('https://example.com/item/7', 'document')]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`ApiCandidate`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.ApiCandidate)]

### scraped.acquire.har.har_captures(source)

The entries of a HAR as `Capture` records, in recorded order.

```pycon
>>> har = {"log": {"entries": [{
...     "request": {"method": "GET", "url": "https://example.com/api/items?page=1",
...                 "headers": [{"name": "Accept", "value": "application/json"}]},
...     "response": {"status": 200, "headers": [],
...                  "content": {"mimeType": "application/json", "text": '{"items": []}'}}}]}}
>>> [c.request.url for c in har_captures(har)]
['https://example.com/api/items?page=1']
```

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Capture`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]

### scraped.acquire.har.replay_request(candidate, `*`, drop_headers=frozenset({'accept-encoding', 'connection', 'content-length', 'host'}), keep_credentials=False)

The recorded request, ready to send again at rung 1, minus `drop_headers`.

Headers that look like credentials (any name matching
[`CREDENTIAL_HEADER_RE`](_autosummary/scraped.acquire.har.html.md#scraped.acquire.har.CREDENTIAL_HEADER_RE): cookies, authorization, tokens, API keys,
CSRF) are dropped unless `keep_credentials`: the recording’s session is
not yours to reuse silently. Credentials inside the URL are not touched.

* **Return type:**
  [`Request`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.Request)


# _autosummary/scraped.acquire.policy.html.md

# scraped.acquire.policy

Policy: robots compliance, politeness, and retries.

Policy is an *injected object*, not a global setting, and its outcome is recorded
in every `Capture`. That is the whole point: “did we respect robots on this
capture” becomes a queryable fact rather than an archaeology exercise, and an
override is a deliberate, attributable act rather than a forgotten flag.

```pycon
>>> policy = RobotsPolicy(get_robots_txt=lambda host: "User-agent: *\nDisallow: /x")
>>> policy.check("https://example.com/ok").robots_allowed
True
>>> policy.check("https://example.com/x/1").robots_allowed
False
```

### Functions

| [`retry_delays`](_autosummary/scraped.acquire.policy.html.md#scraped.acquire.policy.retry_delays)([attempts, base, cap, rng])   | Full-jitter backoff delays.           |
|---------------------------------------------------------------------------------------------|---------------------------------------|
| [`should_retry`](_autosummary/scraped.acquire.policy.html.md#scraped.acquire.policy.should_retry)(status, \*[, challenge, ...]) | Whether another attempt is warranted. |

### Classes

| [`RobotsPolicy`](_autosummary/scraped.acquire.policy.html.md#scraped.acquire.policy.RobotsPolicy)(get_robots_txt[, user_agent, ...])    | Robots compliance, defaulting to on.   |
|-----------------------------------------------------------------------------------------------------|----------------------------------------|
| [`Politeness`](_autosummary/scraped.acquire.policy.html.md#scraped.acquire.policy.Politeness)([min_interval, jitter, \_last, \_lock]) | Per-host pacing.                       |

### Exceptions

| [`RobotsDisallowed`](_autosummary/scraped.acquire.policy.html.md#scraped.acquire.policy.RobotsDisallowed)   | The robots policy forbids this URL and no override was given.   |
|---------------------------------------------------------------------|-----------------------------------------------------------------|

### *class* scraped.acquire.policy.Politeness(min_interval=1.0, jitter=0.5, \_last=dict(), \_lock=allocate_lock())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-host pacing. Per-host, never global — one slow site must not throttle
every other one.

```pycon
>>> pace = Politeness(min_interval=0.0, jitter=0.0)
>>> pace.wait("https://example.com/a")  # returns immediately
0.0
```

#### wait(url, `*`, crawl_delay=None)

Sleep as long as politeness requires; return the seconds slept.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### *exception* scraped.acquire.policy.RobotsDisallowed

Bases: [`PermissionError`](https://docs.python.org/3/builtins/exceptions.html#PermissionError)

The robots policy forbids this URL and no override was given.

### *class* scraped.acquire.policy.RobotsPolicy(get_robots_txt, user_agent='scraped/acquire (+https://github.com/thorwhalen/scraped)', enabled=True, override_reason=None, \_cache=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Robots compliance, defaulting to on.

`get_robots_txt` is injected so this module never performs I/O itself — which
keeps it testable and avoids a circular dependency on the fetchers.

Set `override_reason` to proceed despite a disallow. The reason is recorded in
the capture; there is deliberately no way to override *silently*.

#### allowed(url)

Whether the policy permits this URL. `None` when unknown.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### check(url)

Evaluate the policy, without raising.

* **Return type:**
  [`PolicyOutcome`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.PolicyOutcome)

#### crawl_delay(url)

Any `Crawl-delay` the site asks for.

RFC 9309 deliberately excluded `Crawl-delay` from the standard, but it is
a widely honored convention and honoring it is free.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### enforce(url)

Evaluate the policy and raise if it forbids the URL.

```pycon
>>> policy = RobotsPolicy(get_robots_txt=lambda h: "User-agent: *\nDisallow: /")
>>> policy.enforce("https://example.com/a")
Traceback (most recent call last):
    ...
scraped.acquire.policy.RobotsDisallowed: robots.txt disallows https://example.com/a
```

* **Return type:**
  [`PolicyOutcome`](_autosummary/scraped.acquire.capture.html.md#scraped.acquire.capture.PolicyOutcome)

### scraped.acquire.policy.retry_delays(attempts=4, `*`, base=1.0, cap=30.0, rng=None)

Full-jitter backoff delays.

Full jitter does the least total work of the common strategies, at the cost of
slightly longer wall time — the right trade when being polite is the point.

```pycon
>>> delays = retry_delays(4, rng=random.Random(0))
>>> len(delays), all(0 <= d <= 8 for d in delays)
(3, True)
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

### scraped.acquire.policy.should_retry(status, `*`, challenge=False, vendor_guarded=False)

Whether another attempt is warranted.

A challenge is never retried — the answer will not change, and repeating it
confirms automation. Neither is a retriable-looking status on an origin known
to be behind a bot manager: a `503` from a guarded origin is far more likely
to be an interstitial than a genuine overload, and that is precisely the case
where hammering does the most damage.

```pycon
>>> should_retry(503)
True
>>> should_retry(503, vendor_guarded=True)
False
>>> should_retry(403)
False
>>> should_retry(429, challenge=True)
False
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)


# _autosummary/scraped.acquire.report.html.md

# scraped.acquire.report

The acquisition subagent’s contract: bounded effort in, a report (never a payload) out.

Two mechanical pieces the acquisition subagent (and anything else driving the
ladder in a loop) builds on:

- `AcquisitionBudget` — numeric stop rules bounded by steps, failures **and** wall
  clock. Every attempt goes through one context manager, so every failure path
  (a raised challenge, a robots refusal, a timeout, a bug) increments the *same*
  counter. A ceiling with holes in it — some failures counted, others not — is the
  known bug class this closes.
- `AcquisitionReport` — what comes back: a required `stopped_reason`, claims each
  marked `Validated? YES/PARTIAL/NO`, artifact *paths* (the bytes are in the store),
  a self-critique, and a hard word budget. Returning a summary rather than page text
  is also a security control: scraped content is hostile input, and it never
  crosses into the caller’s context.

```pycon
>>> budget = AcquisitionBudget(StopRules(max_steps=2))
>>> with budget.attempt("probe"):
...     pass
>>> with budget.attempt("fetch"):
...     raise ValueError("boom")
>>> budget.steps, budget.failures, budget.stopped_reason
(2, 1, 'max_steps')
```

### Module Attributes

| [`DEFAULT_WORD_BUDGET`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.DEFAULT_WORD_BUDGET)   | long enough for a table of claims and a critique, short enough that nobody is tempted to paste page text into it.   |
|------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------|

### Functions

| [`report_json_schema`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.report_json_schema)()   | JSON schema of `AcquisitionReport.to_dict`, for an agent's return contract.   |
|-------------------------------------------------------------------------|-------------------------------------------------------------------------------|

### Classes

| [`StopRules`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.StopRules)([max_steps, max_failures, max_seconds])   | Numeric ceilings on one acquisition job.                                      |
|------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| [`AcquisitionBudget`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.AcquisitionBudget)([rules, clock, steps, ...])       | Counts steps, failures and elapsed time against `StopRules`.                  |
| [`Validated`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.Validated)(\*values)                                 | Whether a claim was checked against the captured bytes.                       |
| [`Claim`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.Claim)(text[, validated, evidence])                  | One finding, with how far it was validated and where its evidence is on disk. |
| [`SelfCritique`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.SelfCritique)([gaps, skipped_steps, ...])            | What the report does not cover, and why it might be wrong.                    |
| [`AcquisitionReport`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.AcquisitionReport)(stopped_reason[, claims, ...])    | What the acquisition subagent returns.                                        |

### Exceptions

| [`BudgetExhausted`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.BudgetExhausted)   | Raised by `AcquisitionBudget.attempt` when a stop rule has already fired.   |
|--------------------------------------------------------------------|-----------------------------------------------------------------------------|

### *class* scraped.acquire.report.AcquisitionBudget(rules=StopRules(), clock=<built-in function monotonic>, steps=0, failures=0, errors=list(), \_stopped=None, \_started=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Counts steps, failures and elapsed time against `StopRules`.

Use `attempt` for every unit of work. It counts the step before running it and
counts a failure for *any* exception, whatever its type, so there is exactly
one place a failure can be recorded. Exceptions are swallowed by default (the
loop goes on to its next move) and kept in `errors`; pass `reraise=True` to
propagate after counting.

```pycon
>>> clock = iter([0.0, 0.0, 400.0]).__next__
>>> b = AcquisitionBudget(StopRules(max_seconds=300), clock=clock)
>>> with b.attempt("probe"):
...     pass
>>> b.stopped_reason
'max_seconds'
```

#### attempt(label, `*`, reraise=False)

Run one step under the budget. Raises `BudgetExhausted` if already stopped.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### clock()

monotonic() -> float

Monotonic clock, cannot go backward.

#### record_failure(label, error)

The single place a failure is counted.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### stop(reason)

Stop for a caller-given reason (e.g. `"done"`, `"challenge"`).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### *property* stopped_reason *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

Why the job stopped, or None while it may continue.

### *class* scraped.acquire.report.AcquisitionReport(stopped_reason, claims=(), artifacts=(), critique=SelfCritique(), word_budget=400)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the acquisition subagent returns. Never a payload: paths to artifacts.

```pycon
>>> r = AcquisitionReport(
...     stopped_reason="done",
...     claims=[Claim("listing data is in __NEXT_DATA__", "YES", ["runs/a.json"])],
...     artifacts=["runs/a.json"],
... )
>>> r.check() is r
True
>>> print(r.to_markdown().splitlines()[0])
**Stopped:** done
```

#### check()

Raise ValueError if the report breaks its contract; return it otherwise.

* **Return type:**
  [`AcquisitionReport`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.AcquisitionReport)

#### *classmethod* from_budget(budget, \*\*kwargs)

Build a report whose `stopped_reason` comes from the budget that ran the job.

* **Return type:**
  [`AcquisitionReport`](_autosummary/scraped.acquire.report.html.md#scraped.acquire.report.AcquisitionReport)

### *exception* scraped.acquire.report.BudgetExhausted

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Raised by `AcquisitionBudget.attempt` when a stop rule has already fired.

### *class* scraped.acquire.report.Claim(text, validated=Validated.NO, evidence=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One finding, with how far it was validated and where its evidence is on disk.

### scraped.acquire.report.DEFAULT_WORD_BUDGET *= 400*

long enough for a table of claims and a
critique, short enough that nobody is tempted to paste page text into it.

* **Type:**
  Default hard word budget for a report

### *class* scraped.acquire.report.SelfCritique(gaps=(), skipped_steps=(), assumptions=(), staleness_risk='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the report does not cover, and why it might be wrong.

### *class* scraped.acquire.report.StopRules(max_steps=12, max_failures=3, max_seconds=300.0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Numeric ceilings on one acquisition job. All three bind; the first hit wins.

### *class* scraped.acquire.report.Validated(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Whether a claim was checked against the captured bytes.

### scraped.acquire.report.report_json_schema()

JSON schema of `AcquisitionReport.to_dict`, for an agent’s return contract.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)


# _autosummary/scraped.acquire.signals.html.md

# scraped.acquire.signals

Diagnostic signals: reading what a response is actually telling you.

The escalation ladder is only useful if you can tell which rung you are on. These
are the cheap, mechanical tests that turn a response into a *move*.

The most expensive failure in acquisition is silent: saving a challenge page as
if it were data. Detecting that and stopping is worth more than any bypass.

```pycon
>>> classify(403, {"set-cookie": "datadome=abc"}, "")
'challenge'
>>> classify(200, {"content-type": "text/html"}, "<html><body>hi</body></html>")
'ok'
```

### Functions

| [`detect_challenge`](_autosummary/scraped.acquire.signals.html.md#scraped.acquire.signals.detect_challenge)(status, headers[, body])   | Identify a bot-protection challenge from cheap signals.   |
|----------------------------------------------------------------------------------------------|-----------------------------------------------------------|
| [`classify`](_autosummary/scraped.acquire.signals.html.md#scraped.acquire.signals.classify)(status, headers[, body])           | One-word verdict driving the escalation decision.         |
| [`looks_truncated`](_autosummary/scraped.acquire.signals.html.md#scraped.acquire.signals.looks_truncated)(body, headers)              | Whether the payload is shorter than the response claimed. |

### Exceptions

| [`ChallengeEncountered`](_autosummary/scraped.acquire.signals.html.md#scraped.acquire.signals.ChallengeEncountered)(url, \*[, vendor, ...])   | A bot-protection challenge was served instead of content.   |
|-------------------------------------------------------------------------------------------------|-------------------------------------------------------------|

### *exception* scraped.acquire.signals.ChallengeEncountered(url, `*`, vendor=None, interactive=False, status=None)

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

A bot-protection challenge was served instead of content.

Raised rather than returned so that a challenge can never be mistaken for
data by a caller that forgot to check. Carries what is needed to decide what
to do next — and “solve it” is not among the options.

### scraped.acquire.signals.classify(status, headers, body='')

One-word verdict driving the escalation decision.

Returns one of: `ok`, `challenge`, `rate_limited`, `forbidden`, `not_found`,
`client_error`, `server_error`, `auth_required`, `empty`.

```pycon
>>> classify(429, {}, "")
'rate_limited'
>>> classify(200, {}, "")
'empty'
```

A bare 403 is the most common block there is, and must never read as success:

```pycon
>>> classify(403, {}, "nope")
'forbidden'
>>> classify(451, {}, "nope")
'client_error'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.signals.detect_challenge(status, headers, body='')

Identify a bot-protection challenge from cheap signals.

Checks headers and cookies before the body, since those are harder to fake
and cheaper to inspect. The body is scanned in full: an earlier version
truncated it, which hid widgets and challenge markers on large pages — and a
missed challenge is the expensive direction of this error.

```pycon
>>> bool(detect_challenge(200, {}, "<html>fine</html>"))
False
>>> detect_challenge(403, {"cf-mitigated": "challenge"}, "").serving
True
```

A protected site emits vendor headers on successful responses too. That
identifies the guard; it does not mean you were stopped:

```pycon
>>> verdict = detect_challenge(200, {"x-datadome": "protected"}, "<html>data</html>")
>>> verdict.vendor, verdict.serving
('datadome', False)
```

An interactive widget is terminal, not an escalation cue:

```pycon
>>> detect_challenge(200, {}, '<div class="cf-turnstile" data-sitekey="x">').interactive
True
```

* **Return type:**
  `ChallengeVerdict`

### scraped.acquire.signals.looks_truncated(body, headers)

Whether the payload is shorter than the response claimed.

A `200` carrying a truncated body is a silent corruption that only shows up
downstream, so it is worth one cheap check here.

```pycon
>>> looks_truncated(b"abc", {"Content-Length": "3"})
False
>>> looks_truncated(b"abc", {"Content-Length": "99"})
True
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)


# _autosummary/scraped.acquire.site_patterns.html.md

# scraped.acquire.site_patterns

Site-pattern memory: what one job learned about a site, kept for the next one.

Each acquisition job rediscovers the same facts about a site: which generator
built it, which transport and payload rung worked, how it paginates and where
paging is capped. This module keeps them in Markdown files, one section per
host, which a person and an agent can both read:

- `site-patterns.md` – public: fingerprints, rungs, pagination shapes, known
  caps of public sites;
- `site-patterns.local.md` – beside it, never shared: anything private
  (authenticated flows, internal hosts, text that looks like a credential). The
  split is the point of the design.

Both live in a user data folder (see [`default_paths()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.default_paths)), since an installed
package’s own folder is read-only and replaced on upgrade. The `site-patterns.md`
shipped with the `scraped-acquire` skill is seed data ([`seed_path()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.seed_path)): read
first, never written unless passed explicitly as `public`, which is what a
contributor does to commit a pattern back to the package.

[`remember()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.remember) is the post-run step. It routes a pattern to the local file
whenever it is private (`SitePattern.authenticated`, an internal host, see
[`is_private_host()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.is_private_host), or a field that looks like a secret, see
[`secret_fields()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.secret_fields)), so a private fact cannot land in the public file by
default. [`recall()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.recall) reads the seed, then the public file, then the local one,
each later entry overriding the earlier.

```pycon
>>> import tempfile, os
>>> folder = tempfile.mkdtemp()
>>> public, local = (os.path.join(folder, n) for n in ("p.md", "p.local.md"))
>>> str(remember(SitePattern("shop.example.com", generator="Next.js", transport="http",
...                      payload="state blob"), public=public, local=local)) == public
True
>>> str(remember(SitePattern("shop.example.com", notes=("cookie: sid=9f8e7d6c5b4a",)),
...          public=public, local=local)) == local
True
>>> str(remember(SitePattern("wiki.corp", transport="browser", authenticated=True),
...          public=public, local=local)) == local
True
>>> recall("shop.example.com", public=public, local=local).payload
'state blob'
>>> "wiki.corp" in open(public).read()
False
```

### Module Attributes

| [`SITE_PATTERNS_NAME`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SITE_PATTERNS_NAME)       | The public file's name; the private overlay is the same name with `.local`.                                                            |
|---------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|
| [`SITE_PATTERNS_DIR_ENVVAR`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SITE_PATTERNS_DIR_ENVVAR) | Environment variable naming the folder of the user's two files (see [`default_paths()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.default_paths)). |
| [`SITE_PATTERNS_SUBDIR`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SITE_PATTERNS_SUBDIR)     | The app data subfolder holding them when the environment variable is unset.                                                            |
| [`PRIVATE_HOST_SUFFIXES`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.PRIVATE_HOST_SUFFIXES)    | Host suffixes that name a private network, never a public site.                                                                        |

### Functions

| [`default_paths`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.default_paths)()                                   | `(public, local)`: the user's own files, in a writable data folder.                                                              |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| [`is_private`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.is_private)(pattern)                               | Whether `pattern` belongs in the local file.                                                                                     |
| [`is_private_host`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.is_private_host)(host)                             | Whether `host` names a private network rather than a public site.                                                                |
| [`normalize_host`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.normalize_host)(host)                              | The bare, lower-case host name of `host`, which may be a URL or `host:port`.                                                     |
| [`pattern_from_run`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.pattern_from_run)(profile, \*, transport, payload) | A pattern from a run's [`SiteProfile`](_autosummary/scraped.acquire.html.md#scraped.acquire.SiteProfile) and what worked. |
| [`read_patterns`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.read_patterns)(path)                               | The patterns in one file, by host; empty when the file does not exist.                                                           |
| [`recall`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.recall)(host, \*[, public, local, seed])           | What is known about `host`, or None.                                                                                             |
| [`remember`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.remember)(pattern, \*[, public, local, ...])       | The post-run step: merge `pattern` into its file and return that file's path.                                                    |
| [`secret_fields`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.secret_fields)(pattern)                            | The names of `pattern`'s text fields (notes included) that look like secrets.                                                    |
| [`seed_path`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.seed_path)()                                       | The `site-patterns.md` shipped beside the `scraped-acquire` skill: seed data.                                                    |
| [`write_patterns`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.write_patterns)(path, patterns)                    | Write `patterns` to `path`, sorted by host, under the standard header.                                                           |

### Classes

| [`SitePattern`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)(host[, generator, transport, ...])   | What is known about one host.   |
|---------------------------------------------------------------------------------------------------|---------------------------------|

### scraped.acquire.site_patterns.PRIVATE_HOST_SUFFIXES *= ('.local', '.internal', '.intranet', '.private', '.lan', '.corp', '.home.arpa', '.localhost', '.test', '.invalid')*

Host suffixes that name a private network, never a public site.

### scraped.acquire.site_patterns.SITE_PATTERNS_DIR_ENVVAR *= 'SCRAPED_SITE_PATTERNS_DIR'*

Environment variable naming the folder of the user’s two files (see [`default_paths()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.default_paths)).

### scraped.acquire.site_patterns.SITE_PATTERNS_NAME *= 'site-patterns.md'*

The public file’s name; the private overlay is the same name with `.local`.

### scraped.acquire.site_patterns.SITE_PATTERNS_SUBDIR *= 'site-patterns'*

The app data subfolder holding them when the environment variable is unset.

### *class* scraped.acquire.site_patterns.SitePattern(host, generator='', transport='', payload='', pagination='', cap='', seen='', notes=(), authenticated=False, private=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What is known about one host. Every field but `host` is optional.

#### merged(newer)

This pattern updated by `newer`: its set fields win, notes accumulate.

* **Return type:**
  [`SitePattern`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)

### scraped.acquire.site_patterns.default_paths()

`(public, local)`: the user’s own files, in a writable data folder.

The folder is `$SCRAPED_SITE_PATTERNS_DIR` when set, else the `site-patterns`
subfolder of scraped’s app data folder (`~/.local/share/scraped` on Linux).
Nothing is created until [`remember()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.remember) writes.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]

### scraped.acquire.site_patterns.is_private(pattern)

Whether `pattern` belongs in the local file.

True when it is marked private, authenticated, names an internal host, or holds
text that looks like a credential.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scraped.acquire.site_patterns.is_private_host(host)

Whether `host` names a private network rather than a public site.

Conservative: a name whose last label is not a public top-level label (an IP
shorthand like `127.1`, a dotless name) counts as private.

```pycon
>>> [is_private_host(h) for h in ("example.com", "https://10.0.0.7:80", "intranet",
...                                "wiki.corp.", "127.1", "[::1]:8080")]
[False, True, True, True, True, True]
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scraped.acquire.site_patterns.normalize_host(host)

The bare, lower-case host name of `host`, which may be a URL or `host:port`.

```pycon
>>> normalize_host("https://user:pw@Shop.Example.com.:8443/path")
'shop.example.com'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.site_patterns.pattern_from_run(profile, `*`, transport, payload, pagination=None, cap='', notes=(), authenticated=False)

A pattern from a run’s [`SiteProfile`](_autosummary/scraped.acquire.html.md#scraped.acquire.SiteProfile) and what worked.

`pagination` is a [`pagination_shape()`](_autosummary/scraped.acquire.html.md#scraped.acquire.pagination_shape) result, or None.

* **Return type:**
  [`SitePattern`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)

### scraped.acquire.site_patterns.read_patterns(path)

The patterns in one file, by host; empty when the file does not exist.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`SitePattern`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)]

### scraped.acquire.site_patterns.recall(host, `*`, public=None, local=None, seed=None)

What is known about `host`, or None.

The seed entry (`seed`, default [`seed_path()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.seed_path)), updated by the public entry,
updated by the local one. Pass `seed=""` to skip the seed. A result that drew on
the local file is marked `private`, so passing it back to [`remember()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.remember) can
never copy the local facts into the public file.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`SitePattern`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)]

### scraped.acquire.site_patterns.remember(pattern, `*`, public=None, local=None, private=None, today=None)

The post-run step: merge `pattern` into its file and return that file’s path.

It goes to the local file when `private` is true, or when it is left as None and
[`is_private()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.is_private) says so. Passing `private=False` for an authenticated or
internal pattern, or one holding secret-looking text, raises `ValueError`: that
is the leak this split exists to stop. The files default to [`default_paths()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.default_paths);
pass `public=seed_path()` to commit a public pattern back to the package.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.site_patterns.secret_fields(pattern)

The names of `pattern`’s text fields (notes included) that look like secrets.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]

### scraped.acquire.site_patterns.seed_path()

The `site-patterns.md` shipped beside the `scraped-acquire` skill: seed data.

[`recall()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.recall) reads it first; [`remember()`](_autosummary/scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.remember) writes to it only when it is passed
explicitly as `public` (a contributor committing a pattern back to the package).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.site_patterns.write_patterns(path, patterns)

Write `patterns` to `path`, sorted by host, under the standard header.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/scraped.acquire.url.html.md

# scraped.acquire.url

URL canonicalization — the dedup key for the frontier and the cache.

The same content is routinely reachable at many URLs (tracking parameters,
session ids, `www` vs bare, trailing slashes, http vs https). Canonicalizing
before hashing is what stops a crawl from fetching the same page five times and
what makes a cache actually hit.

```pycon
>>> canonicalize_url("HTTPS://Example.COM:443/a/../b/?utm_source=x&z=1&a=2#frag")
'https://example.com/b?a=2&z=1'
```

### Functions

| [`canonicalize_url`](_autosummary/scraped.acquire.url.html.md#scraped.acquire.url.canonicalize_url)(url, \*[, keep_fragment])   | Reduce a URL to a stable identity for deduplication.   |
|-----------------------------------------------------------------------------------------------|--------------------------------------------------------|
| [`strip_tracking_params`](_autosummary/scraped.acquire.url.html.md#scraped.acquire.url.strip_tracking_params)(query, \*[, prefixes]) | Drop referral parameters and sort the rest.            |

### scraped.acquire.url.canonicalize_url(url, `*`, keep_fragment=False)

Reduce a URL to a stable identity for deduplication.

Lowercases scheme and host, drops the default port, normalizes dot segments,
strips a trailing slash on non-root paths, removes tracking parameters, sorts
the query, and drops the fragment (which is client-side by definition).

```pycon
>>> canonicalize_url("https://example.com")
'https://example.com/'
>>> canonicalize_url("https://example.com/a/")
'https://example.com/a'
>>> canonicalize_url("https://example.com/a/./b/../c")
'https://example.com/a/c'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.url.strip_tracking_params(query, `*`, prefixes=('utm_', 'gclid', 'fbclid', 'mc_', '_hs', 'msclkid', 'igshid'))

Drop referral parameters and sort the rest.

Sorting matters: query order is not semantically meaningful for the vast
majority of endpoints, and leaving it unsorted fragments the cache.

```pycon
>>> strip_tracking_params("b=2&utm_source=nl&a=1")
'a=1&b=2'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/scraped.html_markdown.html.md

# scraped.html_markdown

Light HTML -> Markdown conversion: one document in, one Markdown string out.

This module imports only `bs4` and `markdownify`, never `scrapy` or
`hubcap`, so a caller that only needs the converter (e.g. `contaix`) can use
it without paying for the crawler stack:

```default
>>> from scraped.html_markdown import html_to_markdown_str
>>> html_to_markdown_str("<h1>Title</h1><p>some_identifier</p>")
'# Title\n\nsome_identifier\n'
```

[`scraped.html_to_markdown()`](_autosummary/scraped.html.md#scraped.html_to_markdown) (several documents, files, directories, saving)
is built on the same helpers, so the two always agree on the defaults.

### Module Attributes

| [`NON_CONTENT_TAGS`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.NON_CONTENT_TAGS)             | Tags whose *content* is never part of the document text.                                                                                                                    |
|-------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`HTML_TO_MARKDOWN_DEFAULTS`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.HTML_TO_MARKDOWN_DEFAULTS)    | Defaults for the HTML->Markdown conversion.                                                                                                                                 |
| [`DFLT_HTML_PARSER`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.DFLT_HTML_PARSER)             | the stdlib one, no extra dependency.                                                                                                                                        |
| [`DEEP_HTML_RECURSION_LIMIT`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.DEEP_HTML_RECURSION_LIMIT)    | Recursion limit used (temporarily) to retry a page nested too deeply for the default one: `markdownify` recurses once per nesting level.                                    |
| [`DEEP_HTML_THREAD_STACK_BYTES`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.DEEP_HTML_THREAD_STACK_BYTES) | Windows refuses a thread stack of 256 MiB or more (CPython's `THREAD_MAX_STACKSIZE`).                                                                                       |
| [`NARROW_TEXT_SPECIALS`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.NARROW_TEXT_SPECIALS)         | a backslash, `<`, `>`, `[`, `]`, `&`, a backtick and `~` (a run of three, at a line start, opens a fence, and text can be split into pieces no line-start pass sees whole). |

### Functions

| [`html_to_markdown_str`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.html_to_markdown_str)(html, \*[, clean, ...])   | Convert one HTML document to a clean Markdown string.                                      |
|-------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| [`narrow_text_escape`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.narrow_text_escape)(text)                       | Backslash-escape the characters of text that markdown or html would act on, and no others. |

### scraped.html_markdown.DEEP_HTML_RECURSION_LIMIT *= 100000*

Recursion limit used (temporarily) to retry a page nested too deeply for the
default one: `markdownify` recurses once per nesting level. Python < 3.11
spends C stack on every Python call, so the retry runs in a thread with
[`DEEP_HTML_THREAD_STACK_BYTES`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.DEEP_HTML_THREAD_STACK_BYTES) of stack, which makes the high limit safe there too.

### scraped.html_markdown.DEEP_HTML_THREAD_STACK_BYTES *= 536870912*

Windows refuses a thread stack of 256 MiB or more (CPython’s `THREAD_MAX_STACKSIZE`).

### scraped.html_markdown.DFLT_HTML_PARSER *= 'html.parser'*

the stdlib one, no extra dependency.
`parser="lxml"` (when installed) parses leniently like a browser: omitted
`</li>` / `</td>` … work.

* **Type:**
  BeautifulSoup parser used by default

### scraped.html_markdown.HTML_TO_MARKDOWN_DEFAULTS *= {'bullets': '\*', 'escape_asterisks': False, 'escape_underscores': False, 'heading_style': 'ATX'}*

Defaults for the HTML->Markdown conversion. Override any of them by passing
the same keyword to [`html_to_markdown_str()`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.html_to_markdown_str) or [`scraped.html_to_markdown()`](_autosummary/scraped.html.md#scraped.html_to_markdown).

### scraped.html_markdown.NARROW_TEXT_SPECIALS *= '\\\\<>[]&\`~'*

a backslash, `<`,
`>`, `[`, `]`, `&`, a backtick and `~` (a run of three, at a line start,
opens a fence, and text can be split into pieces no line-start pass sees whole).
`= + | -` and the like stay as they are (`escape_misc` escapes them too, which
costs tokens and reads badly): a marker that opens a list, heading, quote, rule, fence
or table row at a line start is escaped by the line-start pass instead.

* **Type:**
  The characters of ordinary text that can turn into markdown or html

### scraped.html_markdown.NON_CONTENT_TAGS *= ('head', 'script', 'style', 'noscript')*

Tags whose *content* is never part of the document text. `markdownify`
already drops `script`/`style`, but not `<title>`, so the whole head is
removed before conversion (`html2text`, which this replaced, ignored it too).

### scraped.html_markdown.html_to_markdown_str(html, `*`, clean=True, ignore_images=False, include_links=True, parser='html.parser', text_escape=None, \*\*markdownify_options)

Convert one HTML document to a clean Markdown string.

The defaults are [`HTML_TO_MARKDOWN_DEFAULTS`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.HTML_TO_MARKDOWN_DEFAULTS) (ATX headings, `*`
bullets, no underscore/asterisk escaping); the `<head>`, scripts, styles
and `noscript` blocks are dropped, and runs of blank lines are collapsed
outside fenced code.

With `clean` (the default) the shapes `markdownify` renders badly are
fixed first: permalink anchors (Sphinx `headerlink`, MkDocs `toclink`,
…) are dropped, single-child wrapper chains unwrapped, source whitespace
collapsed outside `<pre>`, text that would open a list, heading, quote or
rule at a line start escaped, and a page nested too deeply for the
recursion limit retried in a big-stack thread. `clean=False` converts the
soup as parsed.

Unlike [`scraped.html_to_markdown()`](_autosummary/scraped.html.md#scraped.html_to_markdown), the input is always taken as HTML
text: a file path or directory is not read, and bytes that are not UTF-8
raise `UnicodeDecodeError` rather than being skipped.

* **Parameters:**
  * **html** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)) – The HTML, as `str` or UTF-8 `bytes`.
  * **clean** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Run the cleaning passes above (default `True`).
  * **ignore_images** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Drop images (default `False`: kept).
  * **include_links** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep hyperlinks (`False` keeps the link text only).
  * **parser** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The BeautifulSoup parser ([`DFLT_HTML_PARSER`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.DFLT_HTML_PARSER), or `"lxml"`).
  * **text_escape** – `str -> str`, how the text of the page is escaped (default
    `None`: markdownify’s own, i.e. none unless `escape_misc` is set). It runs
    on each text node outside `pre`, `code`, `kbd` and `samp` of the tree
    actually converted, so what the page merely *displays* (`<script>`,
    `[x](javascript:..)`) stays literal text. Use [`narrow_text_escape()`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.narrow_text_escape) to
    escape only `\ < > [ ] & ~` and the backtick, where `escape_misc` would also
    escape `= + | -` in plain prose. Needs `clean=True`; not together with
    `escape_misc`.
  * **markdownify_options** – `markdownify.MarkdownConverter` options
    overriding the defaults. Unknown names raise `TypeError`.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

```pycon
>>> html_to_markdown_str("<ul><li>a</li><li>b</li></ul>")
'* a\n* b\n'
>>> html_to_markdown_str(b"<h2>T</h2>", heading_style="UNDERLINED")
'T\n-\n'
>>> html_to_markdown_str('<h2>Usage<a class="headerlink" href="#usage">¶</a></h2>')
'## Usage\n'
>>> html_to_markdown_str("<p>a <a href='u'>c</a></p>", include_links=False)
'a c\n'
>>> html_to_markdown_str("<p>x = [y] &lt;b&gt;</p><pre>[z]</pre>", text_escape=narrow_text_escape)
'x = \\[y\\] \\<b\\>\n\n```\n[z]\n```\n'
```

### scraped.html_markdown.narrow_text_escape(text)

Backslash-escape the characters of text that markdown or html would act on, and no others.

A `text_escape` for [`html_to_markdown_str()`](_autosummary/scraped.html_markdown.html.md#scraped.html_markdown.html_to_markdown_str): it runs on each text node outside
`pre`, `code`, `kbd` and `samp` of the tree actually converted, so text that
merely *displays* `<script>` or `[x](javascript:..)` stays literal text.

```pycon
>>> narrow_text_escape("a=b + c | e - f; [x] <b> & `y` ~ \\z")
'a=b + c | e - f; \\[x\\] \\<b\\> \\& \\`y\\` \\~ \\\\z'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/scraped.tools.html.md

# scraped.tools

Scraping tools

### Functions

| [`acquire_content`](_autosummary/scraped.tools.html.md#scraped.tools.acquire_content)(uri_to_content[, uris, ...])   | Downloads and stores content from a given set of URIs.    |
|-------------------------------------------------------------------------------------------------|-----------------------------------------------------------|
| `is_not_none`(x)                                                                                |                                                           |
| [`main`](_autosummary/scraped.tools.html.md#scraped.tools.main)()                                         | Run the command-line interface of scraped.                |
| [`scrape_multiple_sites`](_autosummary/scraped.tools.html.md#scraped.tools.scrape_multiple_sites)(name_and_url[, ...])     | Scrape multiple URLs and save the results to a directory. |

### scraped.tools.acquire_content(uri_to_content, uris=None, store='/home/runner/.config/scraped/data/Downloads', \*, save_condition=<function is_not_none>)

Downloads and stores content from a given set of URIs.

uri_to_content is a callable function that takes a URI and returns content. This is usually set to:

- a function that reads file content, like `open(filepath).read()`
- a function that fetches URL content, like `requests.get(url).content`

However, here, we demonstrate with a simple string operation (e.g., uppercasing strings) as a substitute
to show functionality.

Note that the uri_to_content function will usually be something giving you the
contents of a file or URL.

```pycon
>>> from pathlib import Path
>>> files_uri_to_content = lambda filepath: Path(filepath).read_text()
>>> urls_uri_to_content = lambda url: requests.get(url).content
```

Here, we use a simple `str.upper` to not have to deal with actual IO during tests:
Also, we’ll use a dict as a store, for test simplicity purposes.
Usually, though, you’ll want to use a directory or a MutableMapping as store,
or a function that stores content in a specific way.

```pycon
>>> store = {}
>>> uris = {'example1': 'hello', 'example2': 'world'}
>>> acquire_content(str.upper, uris, store)  # uri_to_content here is str.upper, to simulate content acquisition.
>>> store
{'example1': 'HELLO', 'example2': 'WORLD'}
```

Note that often you want to just fix the uri_to_content function and sometimes store.
The acquire_content acts as a function factory for your convenience. If you don’t
specify uris (but at least specify `uri_to_content`), you get a function that takes
uris as the first argument, and stores the content therefrom.

```pycon
>>> content_acquirer = acquire_content(str.upper, store=store)
>>> content_acquirer({'example3': 'foo', 'example4': 'bar'})
>>> store
{'example1': 'HELLO', 'example2': 'WORLD', 'example3': 'FOO', 'example4': 'BAR'}
```

# Examples that would be typical for uri_to_content:
# acquire_content(lambda filepath: open(filepath, ‘rb’).read(), uris, store)  # Reads file content +SKIP
# acquire_content(lambda url: requests.get(url).content, uris, store)  # Fetches URL content +SKIP

See:

* [A tiny flexible data acquisition python function](https://medium.com/@thorwhalen1/a-tiny-flexible-data-acquisition-python-function-518289dcd1e6) and
* [gist](https://gist.github.com/thorwhalen/e8fe6c0454ab2109d4713f886b38bbda)

### scraped.tools.main()

Run the command-line interface of scraped.

Returns the exit code. `cw.dispatch` returns it rather than exiting, so
the console script (`sys.exit(main())`) and the `__main__` guard below
are what turn it into a process status.

### scraped.tools.scrape_multiple_sites(name_and_url, save_dir='.', \*, url_scrape_function=functools.partial(<function markdown_of_site>, depth=3))

Scrape multiple URLs and save the results to a directory.

### Args

- name_and_url: a dictionary mapping names to URLs
- save_dir: the directory to save the results to
- url_scrape_function: the function to use to scrape the URLs

### scraped.tools.url_to_bytes(uris=None, \*, store=<bound method Store._\_setitem_\_ of Files(rootdir='/home/runner/.config/scraped/data/Downloads', subpath='', pattern_for_field=None, max_levels=None, include_hidden=False, assert_rootdir_existence=False)>, save_condition=<function is_not_none>)

Downloads and stores content from a given set of URIs.

uri_to_content is a callable function that takes a URI and returns content. This is usually set to:

- a function that reads file content, like `open(filepath).read()`
- a function that fetches URL content, like `requests.get(url).content`

However, here, we demonstrate with a simple string operation (e.g., uppercasing strings) as a substitute
to show functionality.

Note that the uri_to_content function will usually be something giving you the
contents of a file or URL.

```pycon
>>> from pathlib import Path
>>> files_uri_to_content = lambda filepath: Path(filepath).read_text()
>>> urls_uri_to_content = lambda url: requests.get(url).content
```

Here, we use a simple `str.upper` to not have to deal with actual IO during tests:
Also, we’ll use a dict as a store, for test simplicity purposes.
Usually, though, you’ll want to use a directory or a MutableMapping as store,
or a function that stores content in a specific way.

```pycon
>>> store = {}
>>> uris = {'example1': 'hello', 'example2': 'world'}
>>> acquire_content(str.upper, uris, store)  # uri_to_content here is str.upper, to simulate content acquisition.
>>> store
{'example1': 'HELLO', 'example2': 'WORLD'}
```

Note that often you want to just fix the uri_to_content function and sometimes store.
The acquire_content acts as a function factory for your convenience. If you don’t
specify uris (but at least specify `uri_to_content`), you get a function that takes
uris as the first argument, and stores the content therefrom.

```pycon
>>> content_acquirer = acquire_content(str.upper, store=store)
>>> content_acquirer({'example3': 'foo', 'example4': 'bar'})
>>> store
{'example1': 'HELLO', 'example2': 'WORLD', 'example3': 'FOO', 'example4': 'BAR'}
```

# Examples that would be typical for uri_to_content:
# acquire_content(lambda filepath: open(filepath, ‘rb’).read(), uris, store)  # Reads file content +SKIP
# acquire_content(lambda url: requests.get(url).content, uris, store)  # Fetches URL content +SKIP

See:

* [A tiny flexible data acquisition python function](https://medium.com/@thorwhalen1/a-tiny-flexible-data-acquisition-python-function-518289dcd1e6) and
* [gist](https://gist.github.com/thorwhalen/e8fe6c0454ab2109d4713f886b38bbda)


# _autosummary/scraped.util.html.md

# scraped.util

Utils for scraped.

### Functions

| [`deduplicate_lines`](_autosummary/scraped.util.html.md#scraped.util.deduplicate_lines)(text[, min_block_size, key])    | Deduplicate text Deduplicate text lines.                                                              |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| [`download_file`](_autosummary/scraped.util.html.md#scraped.util.download_file)(url, save_directory, \*[, ...])     | Download a file from the given URL and save it to the specified directory with the correct extension. |
| [`download_site`](_autosummary/scraped.util.html.md#scraped.util.download_site)(url[, url_to_filepath, depth, ...]) | Recursively downloads contents from the given URL to a local folder.                                  |
| [`html_to_markdown`](_autosummary/scraped.util.html.md#scraped.util.html_to_markdown)(htmls[, save_filepath, ...])     | Convert one or several HTML files into a single Markdown file or return the Markdown string(s).       |
| [`is_html_content`](_autosummary/scraped.util.html.md#scraped.util.is_html_content)(content)                          | Check if the given content is HTML.                                                                   |
| [`markdown_of_site`](_autosummary/scraped.util.html.md#scraped.util.markdown_of_site)(url, \*[, depth, ...])           | Download a site and convert it to markdown.                                                           |
| [`url_to_filename`](_autosummary/scraped.util.html.md#scraped.util.url_to_filename)(url)                              | Convert a URL to a filename (getting rid of http header and slashes)                                  |
| [`url_to_localpath`](_autosummary/scraped.util.html.md#scraped.util.url_to_localpath)(url[, rootdir])                  | Convert a URL to a local file path, considering slashes as marking directories                        |

### Classes

| [`RecursiveDownloader`](_autosummary/scraped.util.html.md#scraped.util.RecursiveDownloader)(start_url[, rootdir, ...])   | A Scrapy spider that recursively downloads contents from a given URL to a local dir.   |
|---------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|

### *class* scraped.util.RecursiveDownloader(start_url, rootdir='/home/runner/.config/scraped/data', `*`, depth=1, filter_urls=None, mk_missing_dirs=True, verbosity=0, url_to_filepath=None, \*\*extra_kwargs)

Bases: `Spider`

A Scrapy spider that recursively downloads contents from a given URL to a local dir.

* **Parameters:**
  * **start_url** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The URL to start downloading from.
  * **url_to_filepath** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – The function to convert URLs to local filepaths.
  * **depth** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The maximum depth to follow links.
  * **filter_urls** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – A function to filter URLs to download.
  * **mk_missing_dirs** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to create missing directories.
  * **verbosity** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The verbosity level.
  * **rootdir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The root directory to save the downloaded files.
  * **extra_kwargs** – Extra keyword arguments to pass to the Scrapy spider.

#### name *= 'recursive_downloader'*

The name of this spider.

Every spider needs one: `Spider` raises [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError) on
initialization if it has no name. You usually define it as a class
attribute, but you can also pass it at initialization time instead, e.g.
`CrawlerProcess.crawl(MySpider, name="myspider")` when running
Scrapy from a script.

The name is also how Scrapy locates a spider: the default spider
loader indexes the spiders of your project by
name, which is what allows the **crawl** command to find them, and
the **runspider** command ignores spider classes that have no name.
Names should hence be unique within a project; the default spider loader
warns about duplicates and keeps only one of the matching spider classes.
Nothing prevents you from running more than one instance of the same
spider, though, and a custom spider loader (see

```
:setting:`SPIDER_LOADER_CLASS`
```

) may map names to spider classes in a
completely different way.

If the spider scrapes a single domain, a common practice is to name the
spider after that domain, replacing dots with underscores. For example, a
spider that crawls `books.toscrape.com` would often be called
`books_toscrape_com`.

#### parse(response)

Process *response*, i.e. extract data from it and generate new
requests.

This is the default [callback](https://docs.python.org/3/library/sys.monitoring.html#callbacks): Scrapy uses
it for the response to any request that does not define a
`callback`, such as the requests that
`start()` yields by default.

Any `cb_kwargs` of the request are passed as
keyword parameters.

Spiders must define this method, unless every request that they
send defines a callback.

See callback-output about the supported return values.

### scraped.util.deduplicate_lines(text, min_block_size=5, key=<built-in function hash>)

Deduplicate text Deduplicate text lines.

* **Returns:**
  deduplicated text (lines joined by newline)
  - removed_blocks: metadata about removed blocks
* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]
* **Parameters:**
  * **text** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The input string.
  * **min_block_size** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The size (in number of lines) for initial block match.
  * **key** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Optional key function mapping each line to a comparable/hashable value.
    If None, lines are hashed as-is.

### scraped.util.download_file(url, save_directory, \*, url_to_filename=<function url_to_localpath>, extension_cast=<function \_dflt_extension_cast>, custom_mime_map=None, content_attribute='content')

Download a file from the given URL and save it to the specified directory with the correct extension.

* **Parameters:**
  * **url** ([*str*](https://docs.python.org/3/builtins/stdtypes.html#str)) – The URL of the file to download.
  * **extension_cast** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – A function to cast the extension to a different format.
  * **save_directory** ([*str*](https://docs.python.org/3/builtins/stdtypes.html#str)) – The directory where the file will be saved.
  * **custom_mime_map** ([*dict*](https://docs.python.org/3/builtins/stdtypes.html#dict) *,* *optional*) – A dictionary mapping MIME types to file extensions. Defaults to None.
* **Raises:**
  [**Exception**](https://docs.python.org/3/builtins/exceptions.html#Exception) – If the file could not be downloaded successfully.

The reason to cast the extension is to allow for the possibility of making
the extension so that we recognize if it comes from the url or from the
content-type.

### scraped.util.download_site(url, url_to_filepath=<function url_to_localpath>, \*, depth=1, filter_urls=None, mk_missing_dirs=True, verbosity=0, rootdir='/home/runner/.config/scraped/data', \*\*extra_kwargs)

Recursively downloads contents from the given URL to a local folder.

* **Parameters:**
  * **start_url** – The URL to start downloading from.
  * **url_to_filepath** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – The function to convert URLs to local filepaths.
  * **depth** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The maximum depth to follow links.
  * **filter_urls** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – A function to filter URLs to download.
  * **mk_missing_dirs** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to create missing directories.
  * **verbosity** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – The verbosity level.
  * **rootdir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The root directory to save the downloaded files.
  * **extra_kwargs** – Extra keyword arguments to pass to the Scrapy spider.

Raises `RuntimeError`, with what the server answered, when no page was saved, and
when the crawl stopped on an error.

### scraped.util.html_to_markdown(htmls, save_filepath=None, \*, content_filt=<function is_html_content>, markdown_contents_aggregator=<built-in method join of str object>, prefixes=None, clean=True, ignore_images=False, include_links=True, parser='html.parser', text_escape=None, \*\*markdownify_options)

Convert one or several HTML files into a single Markdown file or return the
Markdown string(s).

* **Parameters:**
  * **htmls** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – A string, an iterable of strings, or a mapping of names to
    HTML contents. Each string is dispatched by `_html_contents_of()`:
    a path ending in `.html` is read, an existing directory is walked
    recursively, and anything else is taken as literal HTML.
  * **save_filepath** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – The file path where the combined Markdown will be saved,
    or the folder path where it should be saved (a name will be generated based
    on the url).
    If None, returns the Markdown string.
  * **content_filt** – A function to filter the content to be converted to Markdown.
  * **markdown_contents_aggregator** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – A function to aggregate the Markdown strings.
  * **prefixes** – A list of prefixes to be woven with to each Markdown string
    (there must be the same number of prefixes as HTML files).
  * **clean** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Run the cleaning passes of `html_to_markdown_str()` on each
    document (default `True`); `False` converts each soup as parsed.
  * **ignore_images** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Drop images (default `False`: kept).
  * **include_links** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep hyperlinks (`False` keeps the link text only).
  * **parser** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The BeautifulSoup parser (`DFLT_HTML_PARSER`, or `"lxml"`).
  * **text_escape** – `str -> str` escaping the text of each page (see
    `html_to_markdown_str()`); default `None`.
  * **markdownify_options** – 

    Options overriding
    `HTML_TO_MARKDOWN_DEFAULTS`, passed to `markdownify`’s
    > `MarkdownConverter`. Unknown option names raise `TypeError` – in
    > particular the `html2text` options this function accepted before
    > (`body_width`, `ignore_links`, …) are no longer valid.
* **Returns:**
  Combined Markdown string if save_filepath is None, otherwise returns the
  path where the Markdown file was saved.

Tips:

- If you want to just get a list of Markdown strings, set `save_filepath=None`
  : and `markdown_contents_aggregator=list`.

### scraped.util.is_html_content(content)

Check if the given content is HTML.

* **Parameters:**
  **content** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)) – The content to check, either a string or bytes.
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the content is HTML, otherwise False.

```pycon
>>> html_string = "<html><head><title>Test</title></head><body><p>Hello, World!</p></body></html>"
>>> non_html_string = "This is just a plain text."
>>> is_html_content(html_string)
True
>>> is_html_content(non_html_string)
False
```

### scraped.util.markdown_of_site(url, `*`, depth=1, filter_urls=None, save_filepath=None, deduplicate_lines_min_block_size=None, verbosity=0, dir_to_save_page_slurps=None, \*\*extra_kwargs)

Download a site and convert it to markdown.

This can be quite useful when you want to perform some NLP analysis on a site,
feed some information to an AI model, or simply want to read the site offline.
Markdown offers a happy medium between readability and simplicity, and is
supported by many tools and platforms.

### Args

- url: The URL of the site to download.
- depth: The maximum depth to follow links.
- filter_urls: A function to filter URLs to download.
- save_filepath: The file path where the combined Markdown will be saved.
- deduplicate_lines_min_block_size: The minimum block size to deduplicate lines.
- verbosity: The verbosity level.
- dir_to_save_page_slurps: The directory to save the downloaded pages.
- extra_kwargs: Extra keyword arguments to pass to the Scrapy spider.

### Returns

- The Markdown string of the site (if save_filepath is None), otherwise the save_filepath.

Raises RuntimeError when no page could be saved (see `download_site`).

#### NOTE
deduplicate_lines_min_block_size requires the hg package to be installed.

We advise you to install it using `pip install hg`, and use
`hg.deduplicate_string_lines` directly on the output markdown string if you
don’t know what the minimum block size should be. This will avoid having to
redowload the site if you want to change the minimum block size.

```pycon
>>> markdown_of_site(
...     "https://i2mint.github.io/dol/",
...     depth=2,
...     save_filepath='~/dol_documentation.md'
... )
'~/dol_documentation.md'
```

If you don’t specify a `save_filepath`, the function will return the Markdown
string, which you can then analyze directly, and/or store as you wish.

```pycon
>>> markdown_string = markdown_of_site("https://i2mint.github.io/dol/")
>>> print(f"{type(markdown_string).__name__} of length {len(markdown_string)}")
str of length 626439
```

### scraped.util.url_to_filename(url)

Convert a URL to a filename (getting rid of http header and slashes)

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.util.url_to_localpath(url, rootdir='/home/runner/.config/scraped/data')

Convert a URL to a local file path, considering slashes as marking directories

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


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


