# scraped.acquire.api_shape

What a discovered API call is: its GraphQL operation and its pagination (scraped#5, part 2).

Once [`discover_api()`](scraped.acquire.har.html.md#scraped.acquire.har.discover_api) has found the request, two
questions decide whether it can be replayed for the whole dataset:

- **GraphQL persisted queries.** Clients using Apollo *Automatic Persisted
  Queries* send only a hash (`extensions.persistedQuery.sha256Hash`). A server
  that has not seen the hash answers `PersistedQueryNotFound`, and the client
  retries with the full query text, so a HAR that caught the first, uncached
  request, or that miss-and-retry, holds the text. [`persisted_queries()`](#scraped.acquire.api_shape.persisted_queries)
  recovers `{hash: query}` from a HAR’s captures, keeping only text whose
  sha256 matches the hash.
- **Pagination.** [`pagination_shape()`](#scraped.acquire.api_shape.pagination_shape) reads one request and its response for
  the paging style (offset/limit, page number, or cursor), the page size and any
  total. Deep paging is often capped (typically around page 100 to 200 at 50 per
  page); when the total implies more pages than `deep_page_cap`, the shape says
  so, because then the only complete strategy is partitioning the query space
  (by date, category, price range) into slices that each stay under the cap.

Everything here reads recorded requests; nothing touches the network.

### Module Attributes

| [`DFLT_DEEP_PAGE_CAP`](#scraped.acquire.api_shape.DFLT_DEEP_PAGE_CAP)   | Pages beyond which a deep-paging cap is likely; see [`pagination_shape()`](#scraped.acquire.api_shape.pagination_shape).   |
|-----------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`graphql_operations`](#scraped.acquire.api_shape.graphql_operations)(request)                    | The GraphQL operations a request carries: a POST JSON body (one, or a batch), or GET parameters.                               |
|-------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------|
| [`persisted_queries`](#scraped.acquire.api_shape.persisted_queries)(captures)                    | `{sha256Hash: query text}` recovered from recorded requests that sent both.                                                    |
| [`persisted_query_misses`](#scraped.acquire.api_shape.persisted_query_misses)(captures)               | Recorded requests the server answered with `PersistedQueryNotFound`: the client's next request for that hash carries the text. |
| [`pagination_shape`](#scraped.acquire.api_shape.pagination_shape)(capture, \*[, deep_page_cap]) | The paging style of a recorded request, its page size, and whether deep paging would hit a cap.                                |

### Classes

| [`GraphQLOperation`](#scraped.acquire.api_shape.GraphQLOperation)(operation_name, query[, ...])    | One GraphQL operation as recorded: its name, text (if sent), variables, persisted hash.   |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| [`Pagination`](#scraped.acquire.api_shape.Pagination)(kind[, params, page_size, total, ...]) | How a request pages through its results, as far as one request and response show.         |

### scraped.acquire.api_shape.DFLT_DEEP_PAGE_CAP *= 100*

Pages beyond which a deep-paging cap is likely; see [`pagination_shape()`](#scraped.acquire.api_shape.pagination_shape).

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`GraphQLOperation`](#scraped.acquire.api_shape.GraphQLOperation)]

### scraped.acquire.api_shape.pagination_shape(capture, `*`, deep_page_cap=100)

The paging style of a recorded request, its page size, and whether deep paging would hit a cap.

```pycon
>>> req = Request("https://example.com/api/items?offset=0&limit=50")
>>> shape = pagination_shape(Capture.from_body(req, b'{"total": 12000, "items": []}'))
>>> shape.kind, shape.page_size, shape.pages_needed, shape.deep_paging_capped
('offset', 50, 240, True)
```

* **Return type:**
  [`Pagination`](#scraped.acquire.api_shape.Pagination)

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Capture`](scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]
