# scraped.acquire.har

Internal-API discovery from a HAR: rung 3 of the payload ladder (scraped#5).

A browser session records a HAR (Phase 2 does this by default). Somewhere in it
is the request the page itself made for the data you want, usually a JSON or
GraphQL call. Finding it buys a stable, paginated, machine-readable endpoint
that outlives several DOM redesigns.

- [`har_captures()`](#scraped.acquire.har.har_captures) reads a HAR (a `.har` file, Playwright’s `.har.zip`
  with bodies stored beside it, or an already-parsed mapping) into
  [`Capture`](scraped.acquire.capture.html.md#scraped.acquire.capture.Capture) records: the same record every
  > fetcher produces, so the rest of the package applies unchanged.
- [`discover_api()`](#scraped.acquire.har.discover_api) ranks those captures by how many of your target strings
  their response bodies contain, a structured payload before an HTML one, and
  script or style assets last (a bundle that merely mentions a label is not the
  data).
- [`replay_request()`](#scraped.acquire.har.replay_request) and [`client_code()`](#scraped.acquire.har.client_code) turn the winner into a request
  you can send again at rung 1 (plain HTTP), as a value or as a runnable snippet.

Everything here reads files; nothing touches the network.

### Module Attributes

| [`DFLT_DROP_HEADERS`](#scraped.acquire.har.DFLT_DROP_HEADERS)    | Request headers a replay should not send because the transport sets them.                                                     |
|-----------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------|
| [`CREDENTIAL_HEADER_RE`](#scraped.acquire.har.CREDENTIAL_HEADER_RE) | A header whose name matches this carries the recorded session's credentials, and a replay drops it unless `keep_credentials`. |

### Functions

| [`har_captures`](#scraped.acquire.har.har_captures)(source)                               | The entries of a HAR as `Capture` records, in recorded order.                                                                                                           |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`discover_api`](#scraped.acquire.har.discover_api)(source, targets, \*[, ...])           | Recorded requests ranked by how well their responses carry `targets`.                                                                                                   |
| [`replay_request`](#scraped.acquire.har.replay_request)(candidate, \*[, drop_headers, ...]) | The recorded request, ready to send again at rung 1, minus `drop_headers`.                                                                                              |
| [`client_code`](#scraped.acquire.har.client_code)(candidate, \*[, drop_headers, ...])    | A runnable Python snippet that sends the recorded request again through [`scraped.acquire.fetch()`](scraped.acquire.html.md#scraped.acquire.fetch). |

### Classes

| [`ApiCandidate`](#scraped.acquire.har.ApiCandidate)(capture, found, occurrences, ...)   | A recorded request whose response contains some of the target strings.   |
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

A runnable Python snippet that sends the recorded request again through [`scraped.acquire.fetch()`](scraped.acquire.html.md#scraped.acquire.fetch).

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`ApiCandidate`](#scraped.acquire.har.ApiCandidate)]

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
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Capture`](scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]

### scraped.acquire.har.replay_request(candidate, `*`, drop_headers=frozenset({'accept-encoding', 'connection', 'content-length', 'host'}), keep_credentials=False)

The recorded request, ready to send again at rung 1, minus `drop_headers`.

Headers that look like credentials (any name matching
[`CREDENTIAL_HEADER_RE`](#scraped.acquire.har.CREDENTIAL_HEADER_RE): cookies, authorization, tokens, API keys,
CSRF) are dropped unless `keep_credentials`: the recording’s session is
not yours to reuse silently. Credentials inside the URL are not touched.

* **Return type:**
  [`Request`](scraped.acquire.capture.html.md#scraped.acquire.capture.Request)
