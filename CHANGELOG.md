# Changelog

## Unreleased

### Changed

- **`storage_state_headers` requires `url_host`.** A call without it raises `TypeError`, and `None` raises `ValueError`. Make one header per host.

- **`download_site` and `markdown_of_site` raise `RuntimeError` when no page was saved** (the site is down or refuses), with what the server answered. `markdown_of_site` returned the path of its temporary folder as if it were the Markdown. The folder is now deleted at the end.

- **Links are followed on a site with a port in its address** (`localhost:8000`). As for a site without one, every port of the same host counts as the site.

- **On Windows, the files made from an address have no `:`, `?` or other character that is forbidden there**; each becomes `_`.

- **`storage_state_headers(path, url_host=host)` chooses cookies by host, as a browser does; `secure` and `path` do not filter.** A cookie saved with a leading dot goes to its domain and the hosts under it; one saved without goes only to that host, so `example.com` does not cover `www.example.com`. Expired cookies are left out. `url_host` must be a host name: a URL, a port or an empty string raises `ValueError`.

- **`UrllibTransport` repeats `Cookie` and `Authorization` after a redirect only on the same host, port and scheme** (http to https on the default ports counts as the same).

- **`html_to_markdown_str` / `html_to_markdown` clean the HTML before converting** (moved from `contaix.web.html_to_clean_markdown`, #25): permalink anchors (Sphinx `headerlink`, MkDocs `toclink`, ...) are dropped, single-child wrapper chains unwrapped, source whitespace collapsed outside `<pre>`, text that would open a list/heading/quote/rule at a line start escaped, inline text after a list kept as its own paragraph, a link wrapping a heading moved inside it, a `<pre>` holding backtick runs gets a longer fence, and a page nested too deeply for the recursion limit is retried in a big-stack thread. Blank-run collapsing now recognises fences at any indentation (in list items) and the CommonMark closing rule. `clean=False` converts the soup as parsed. New keywords on `html_to_markdown_str`: `clean`, `ignore_images`, `include_links`, `parser` (`"html.parser"` by default, `"lxml"` parses omitted end tags like a browser).

- **HTML→Markdown conversion now uses `markdownify` (MIT) instead of `html2text`
  (GPL-3.0-or-later).** `html2text` was imported at module scope in
  `scraped/util.py`, so `import scraped` required a copyleft distribution to be
  present — in an MIT-licensed package. `markdownify>=1.0` replaces it as a core
  dependency, and `beautifulsoup4` (which `markdownify` requires anyway) is now
  declared explicitly, since `util.py` imports it directly to strip
  `head`/`script`/`style`/`noscript` before converting.

- **Output is no longer hard-wrapped.** `html2text` was constructed with no
  options, so it ran at its default `body_width = 78` and reflowed every
  paragraph onto 78-column lines. `markdownify` does not wrap. This is the
  single largest textual difference in this release: regenerating any bundle
  produced by `markdown_of_site` will show every paragraph reflow onto one line.

- Other output differences: fenced code blocks instead of 4-space-indented ones,
  GitHub-flavoured tables instead of `html2text`'s non-standard table syntax,
  ATX headings, and `<title>` no longer leaking into the output. HTML entities
  and non-breaking spaces are now preserved rather than folded to ASCII —
  `&copy;` stays `©` instead of becoming `(C)`, `&mdash;` stays `—` instead of
  `--`, `caf&eacute;` stays `café`, and `&nbsp;` stays U+00A0 instead of
  becoming a plain space. Anything that diffs, greps or pattern-matches
  generated Markdown may need to re-baseline.

- Blank-line runs are normalised **outside fenced code blocks only**, so the two
  blank lines PEP 8 puts between top-level `def`s survive conversion of a
  technical page.

- **Breaking (keyword surface):** `html_to_markdown(..., **html2text_options)` is
  now `html_to_markdown(..., **markdownify_options)`. The options are
  `markdownify` `MarkdownConverter` options, not `html2text.HTML2Text`
  attributes — a different vocabulary, so the parameter was *renamed* rather
  than silently reinterpreted. Unknown option names now raise `TypeError` naming
  the valid ones, so an `html2text` option carried over from before (e.g.
  `body_width=0`) fails loudly instead of being silently ignored, which is what
  `MarkdownConverter` does on its own. Defaults live in the new
  `scraped.util.HTML_TO_MARKDOWN_DEFAULTS` and are overridable per call. No
  in-repo caller passed these options, and none was found anywhere in the
  surrounding package fleet.

- Conversion is roughly 2× slower per document, since every page now goes
  through a full BeautifulSoup parse. Negligible next to network latency for
  `markdown_of_site`; worth knowing for a deep crawl over thousands of pages.

### Fixed

- **`html_to_markdown` no longer raises `UnboundLocalError` for a list, tuple or
  generator of HTML strings** (#11). Only the `str` and `Mapping` branches ever
  bound `html_contents`; the iterable branch's assignment was commented out.
  Each item of an iterable now gets the same path / directory / raw-HTML
  dispatch a lone string gets, via the new `_html_contents_of` helper — so a
  list of N items behaves like N single-item calls. Anything that is neither a
  string, an iterable, nor a mapping raises `TypeError` naming the type it got.

- A raw HTML string longer than ~250 characters no longer raises
  `OSError: File name too long` from the path-vs-HTML sniff.

## [0.0.45] - 2026-12-23

### Added

- feat(acquire)!: storage_state_headers requires url_host ([#61](https://github.com/thorwhalen/scraped/pull/61))

## [0.0.44] - 2026-12-23

- A crawl that saved no page is an error ([#62](https://github.com/thorwhalen/scraped/pull/62))

## [0.0.43] - 2026-12-23

### Fixed

- fix(acquire): a cookie goes only to the host it belongs to ([#60](https://github.com/thorwhalen/scraped/pull/60))

## [0.0.42] - 2026-12-22

### Fixed

- fix: keep literal */_ at bold edges literal, and keep bold before a letter ([#58](https://github.com/thorwhalen/scraped/pull/58))

## [0.0.41] - 2026-12-22

### Fixed

- fix(html_markdown): look past emphasis and empty wrappers before escaping an edge run ([#57](https://github.com/thorwhalen/scraped/pull/57))

## [0.0.40] - 2026-12-22

### Fixed

- fix(acquire): site patterns default to the data folder, not the config folder ([#56](https://github.com/thorwhalen/scraped/pull/56))

## [0.0.39] - 2026-12-22

### Fixed

- fix(html_markdown): escape */_ runs that touch the converter's own markers ([#52](https://github.com/thorwhalen/scraped/pull/52))

## [0.0.38] - 2026-12-22

- test: isolate XDG_CONFIG_HOME in the default-paths test ([#54](https://github.com/thorwhalen/scraped/pull/54))

