# scraped

Tools for scraping.

The top-level names are imported lazily: `import scraped` stays cheap, and the
crawler stack (`scrapy`, `hubcap`) only loads when a name that needs it is
first used. [`html_to_markdown_str()`](#scraped.html_to_markdown_str) needs only `bs4` and `markdownify`.

### Functions

| [`html_to_markdown_str`](#scraped.html_to_markdown_str)(html, \*[, clean, ...])      | Convert one HTML document to a clean Markdown string.                                           |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| [`download_site`](#scraped.download_site)(url[, url_to_filepath, depth, ...]) | Recursively downloads contents from the given URL to a local folder.                            |
| [`markdown_of_site`](#scraped.markdown_of_site)(url, \*[, depth, ...])           | Download a site and convert it to markdown.                                                     |
| [`html_to_markdown`](#scraped.html_to_markdown)(htmls[, save_filepath, ...])     | Convert one or several HTML files into a single Markdown file or return the Markdown string(s). |
| [`scrape_multiple_sites`](#scraped.scrape_multiple_sites)(name_and_url[, ...])        | Scrape multiple URLs and save the results to a directory.                                       |
| [`acquire_content`](#scraped.acquire_content)(uri_to_content[, uris, ...])      | Downloads and stores content from a given set of URIs.                                          |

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
  * **clean** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Run the cleaning passes of [`html_to_markdown_str()`](#scraped.html_to_markdown_str) on each
    document (default `True`); `False` converts each soup as parsed.
  * **ignore_images** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Drop images (default `False`: kept).
  * **include_links** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep hyperlinks (`False` keeps the link text only).
  * **parser** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The BeautifulSoup parser (`DFLT_HTML_PARSER`, or `"lxml"`).
  * **text_escape** – `str -> str` escaping the text of each page (see
    [`html_to_markdown_str()`](#scraped.html_to_markdown_str)); default `None`.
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

Unlike [`scraped.html_to_markdown()`](#scraped.html_to_markdown), the input is always taken as HTML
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

| [`acquire`](scraped.acquire.html.md#module-scraped.acquire)             | Raw data acquisition: get the bytes down faithfully, with provenance.        |
|---------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`html_markdown`](scraped.html_markdown.html.md#module-scraped.html_markdown) | Light HTML -> Markdown conversion: one document in, one Markdown string out. |
| [`tools`](scraped.tools.html.md#module-scraped.tools)                 | Scraping tools                                                               |
| [`util`](scraped.util.html.md#module-scraped.util)                   | Utils for scraped.                                                           |
