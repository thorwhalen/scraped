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

[`scraped.html_to_markdown()`](scraped.html.md#scraped.html_to_markdown) (several documents, files, directories, saving)
is built on the same helpers, so the two always agree on the defaults.

### Module Attributes

| [`NON_CONTENT_TAGS`](#scraped.html_markdown.NON_CONTENT_TAGS)             | Tags whose *content* is never part of the document text.                                                                                                                    |
|-------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`HTML_TO_MARKDOWN_DEFAULTS`](#scraped.html_markdown.HTML_TO_MARKDOWN_DEFAULTS)    | Defaults for the HTML->Markdown conversion.                                                                                                                                 |
| [`DFLT_HTML_PARSER`](#scraped.html_markdown.DFLT_HTML_PARSER)             | the stdlib one, no extra dependency.                                                                                                                                        |
| [`DEEP_HTML_RECURSION_LIMIT`](#scraped.html_markdown.DEEP_HTML_RECURSION_LIMIT)    | Recursion limit used (temporarily) to retry a page nested too deeply for the default one: `markdownify` recurses once per nesting level.                                    |
| [`DEEP_HTML_THREAD_STACK_BYTES`](#scraped.html_markdown.DEEP_HTML_THREAD_STACK_BYTES) | Windows refuses a thread stack of 256 MiB or more (CPython's `THREAD_MAX_STACKSIZE`).                                                                                       |
| [`NARROW_TEXT_SPECIALS`](#scraped.html_markdown.NARROW_TEXT_SPECIALS)         | a backslash, `<`, `>`, `[`, `]`, `&`, a backtick and `~` (a run of three, at a line start, opens a fence, and text can be split into pieces no line-start pass sees whole). |

### Functions

| [`html_to_markdown_str`](#scraped.html_markdown.html_to_markdown_str)(html, \*[, clean, ...])   | Convert one HTML document to a clean Markdown string.                                      |
|-------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| [`narrow_text_escape`](#scraped.html_markdown.narrow_text_escape)(text)                       | Backslash-escape the characters of text that markdown or html would act on, and no others. |

### scraped.html_markdown.DEEP_HTML_RECURSION_LIMIT *= 100000*

Recursion limit used (temporarily) to retry a page nested too deeply for the
default one: `markdownify` recurses once per nesting level. Python < 3.11
spends C stack on every Python call, so the retry runs in a thread with
[`DEEP_HTML_THREAD_STACK_BYTES`](#scraped.html_markdown.DEEP_HTML_THREAD_STACK_BYTES) of stack, which makes the high limit safe there too.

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
the same keyword to [`html_to_markdown_str()`](#scraped.html_markdown.html_to_markdown_str) or [`scraped.html_to_markdown()`](scraped.html.md#scraped.html_to_markdown).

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

The defaults are [`HTML_TO_MARKDOWN_DEFAULTS`](#scraped.html_markdown.HTML_TO_MARKDOWN_DEFAULTS) (ATX headings, `*`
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

Unlike [`scraped.html_to_markdown()`](scraped.html.md#scraped.html_to_markdown), the input is always taken as HTML
text: a file path or directory is not read, and bytes that are not UTF-8
raise `UnicodeDecodeError` rather than being skipped.

* **Parameters:**
  * **html** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)) – The HTML, as `str` or UTF-8 `bytes`.
  * **clean** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Run the cleaning passes above (default `True`).
  * **ignore_images** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Drop images (default `False`: kept).
  * **include_links** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Keep hyperlinks (`False` keeps the link text only).
  * **parser** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The BeautifulSoup parser ([`DFLT_HTML_PARSER`](#scraped.html_markdown.DFLT_HTML_PARSER), or `"lxml"`).
  * **text_escape** – `str -> str`, how the text of the page is escaped (default
    `None`: markdownify’s own, i.e. none unless `escape_misc` is set). It runs
    on each text node outside `pre`, `code`, `kbd` and `samp` of the tree
    actually converted, so what the page merely *displays* (`<script>`,
    `[x](javascript:..)`) stays literal text. Use [`narrow_text_escape()`](#scraped.html_markdown.narrow_text_escape) to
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

A `text_escape` for [`html_to_markdown_str()`](#scraped.html_markdown.html_to_markdown_str): it runs on each text node outside
`pre`, `code`, `kbd` and `samp` of the tree actually converted, so text that
merely *displays* `<script>` or `[x](javascript:..)` stays literal text.

```pycon
>>> narrow_text_escape("a=b + c | e - f; [x] <b> & `y` ~ \\z")
'a=b + c | e - f; \\[x\\] \\<b\\> \\& \\`y\\` \\~ \\\\z'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
