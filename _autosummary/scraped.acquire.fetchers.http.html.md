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

| [`robots_reader`](#scraped.acquire.fetchers.http.robots_reader)(transport)      | A `robots.txt` reader that bypasses policy, so checking cannot recurse.     |
|--------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`default_fetcher`](#scraped.acquire.fetchers.http.default_fetcher)(\*[, robots]) | The recommended starting fetcher: impersonating, polite, robots-respecting. |

### Classes

| [`TransportResult`](#scraped.acquire.fetchers.http.TransportResult)(status, headers, body, final_url)   | The raw outcome of one network call, before any policy or provenance.      |
|------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------|
| [`Transport`](#scraped.acquire.fetchers.http.Transport)(\*args, \*\*kwargs)                       | A client that can perform one HTTP request.                                |
| [`UrllibTransport`](#scraped.acquire.fetchers.http.UrllibTransport)()                                   | Stdlib transport.                                                          |
| [`CurlCffiTransport`](#scraped.acquire.fetchers.http.CurlCffiTransport)([impersonate])                    | Browser-impersonating transport — the default, and where you should start. |
| [`HttpFetcher`](#scraped.acquire.fetchers.http.HttpFetcher)([transport, timeout, headers, ...])     | A `Fetcher` that turns requests into provenance-bearing captures.          |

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
  [`TransportResult`](#scraped.acquire.fetchers.http.TransportResult)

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
  [`HttpFetcher`](#scraped.acquire.fetchers.http.HttpFetcher)

### scraped.acquire.fetchers.http.robots_reader(transport)

A `robots.txt` reader that bypasses policy, so checking cannot recurse.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]
