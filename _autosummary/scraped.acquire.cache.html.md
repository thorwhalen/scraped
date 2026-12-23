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

| [`cached`](#scraped.acquire.cache.cached)(fetcher, store, \*[, revalidate, ...])   | Wrap a fetcher so repeated requests are served from `store`.   |
|--------------------------------------------------------------------------------------------------|----------------------------------------------------------------|
| [`capture_store`](#scraped.acquire.cache.capture_store)(rootdir)                          | A directory-backed store, creating the directories it needs.   |

### Classes

| [`CaptureStore`](#scraped.acquire.cache.CaptureStore)(metadata, bodies)   | A `Mapping[request_digest, Capture]` over two content stores.   |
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
  [`CaptureStore`](#scraped.acquire.cache.CaptureStore)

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
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Request`](scraped.acquire.capture.html.md#scraped.acquire.capture.Request)], [`Capture`](scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]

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
  [`CaptureStore`](#scraped.acquire.cache.CaptureStore)
