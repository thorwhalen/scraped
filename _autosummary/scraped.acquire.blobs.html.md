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

| [`scan_state_blobs`](#scraped.acquire.blobs.scan_state_blobs)(html, \*[, ...])   | Find every embedded structured-data payload, largest first.               |
|--------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`state_blob_markers`](#scraped.acquire.blobs.state_blob_markers)(html)            | The marker names present, cheapest possible summary for capture metadata. |
| [`iter_script_texts`](#scraped.acquire.blobs.iter_script_texts)(html)             | Yield `(attributes, body)` for every `<script>` element.                  |

### Classes

| [`StateBlob`](#scraped.acquire.blobs.StateBlob)(kind, marker, raw, size[, ...])   | One embedded structured-data payload found in an HTML document.   |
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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`StateBlob`](#scraped.acquire.blobs.StateBlob)]

### scraped.acquire.blobs.state_blob_markers(html)

The marker names present, cheapest possible summary for capture metadata.

```pycon
>>> state_blob_markers('<script id="__NEXT_DATA__" type="application/json">{}</script>')
['__NEXT_DATA__']
```

* **Return type:**
  [`Sequence`](https://docs.python.org/3/library/typing.html#typing.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
