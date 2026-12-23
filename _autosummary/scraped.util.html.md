# scraped.util

Utils for scraped.

### Functions

| [`deduplicate_lines`](#scraped.util.deduplicate_lines)(text[, min_block_size, key])    | Deduplicate text Deduplicate text lines.                                                              |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| [`download_file`](#scraped.util.download_file)(url, save_directory, \*[, ...])     | Download a file from the given URL and save it to the specified directory with the correct extension. |
| [`download_site`](#scraped.util.download_site)(url[, url_to_filepath, depth, ...]) | Recursively downloads contents from the given URL to a local folder.                                  |
| [`html_to_markdown`](#scraped.util.html_to_markdown)(htmls[, save_filepath, ...])     | Convert one or several HTML files into a single Markdown file or return the Markdown string(s).       |
| [`is_html_content`](#scraped.util.is_html_content)(content)                          | Check if the given content is HTML.                                                                   |
| [`markdown_of_site`](#scraped.util.markdown_of_site)(url, \*[, depth, ...])           | Download a site and convert it to markdown.                                                           |
| [`url_to_filename`](#scraped.util.url_to_filename)(url)                              | Convert a URL to a filename (getting rid of http header and slashes)                                  |
| [`url_to_localpath`](#scraped.util.url_to_localpath)(url[, rootdir])                  | Convert a URL to a local file path, considering slashes as marking directories                        |

### Classes

| [`RecursiveDownloader`](#scraped.util.RecursiveDownloader)(start_url[, rootdir, ...])   | A Scrapy spider that recursively downloads contents from a given URL to a local dir.   |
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
