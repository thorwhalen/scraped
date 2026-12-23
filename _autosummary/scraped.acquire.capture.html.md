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

| [`body_digest`](#scraped.acquire.capture.body_digest)(body)                           | Content address of a payload.                                                |
|----------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`request_digest`](#scraped.acquire.capture.request_digest)(request, \*[, vary_headers]) | Cache key for a request: what actually distinguishes one fetch from another. |
| [`utcnow`](#scraped.acquire.capture.utcnow)()                                    | Timezone-aware current time.                                                 |

### Classes

| [`Request`](#scraped.acquire.capture.Request)(url[, method, headers, body])           | What we asked for.                                                 |
|--------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|
| [`Response`](#scraped.acquire.capture.Response)(status, final_url[, headers, ...])     | What came back, minus the payload itself.                          |
| [`FetcherInfo`](#scraped.acquire.capture.FetcherInfo)([client_name, client_version, ...]) | Which machinery produced this capture, and at what transport rung. |
| [`PolicyOutcome`](#scraped.acquire.capture.PolicyOutcome)([robots_checked, ...])            | Whether policy was consulted, and what it said.                    |
| [`ProbeMarks`](#scraped.acquire.capture.ProbeMarks)([state_blob_markers, ...])           | Cheap structural facts noticed at capture time.                    |
| [`Capture`](#scraped.acquire.capture.Capture)(request, response[, fetched_at, ...])   | One fetch, with provenance.                                        |
| [`Fetcher`](#scraped.acquire.capture.Fetcher)(\*args, \*\*kwargs)                     | The dependency-injection seam of the whole package.                |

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
  [`Capture`](#scraped.acquire.capture.Capture)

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
