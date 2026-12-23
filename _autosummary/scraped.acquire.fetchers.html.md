# scraped.acquire.fetchers

Transport rungs: the interchangeable ways of actually getting bytes.

Every fetcher is a `Callable[[Request], Capture]`, so rungs are swappable without
any caller knowing which one is in play. Rung numbers follow the transport ladder
in `misc/docs/acquisition-architecture.md`.

The browser rung imports cleanly without a browser installed — the driver is
imported only when a session is actually opened — so `check_requirements()` can
tell you what is missing instead of an `ImportError` doing it badly.

### Functions

| [`default_fetcher`](#scraped.acquire.fetchers.default_fetcher)(\*[, robots])             | The recommended starting fetcher: impersonating, polite, robots-respecting.   |
|--------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| [`robots_reader`](#scraped.acquire.fetchers.robots_reader)(transport)                  | A `robots.txt` reader that bypasses policy, so checking cannot recurse.       |
| [`browser_check_requirements`](#scraped.acquire.fetchers.browser_check_requirements)(\*[, verbose]) | Report what the browser rung needs and what is actually present.              |
| [`storage_state_headers`](#scraped.acquire.fetchers.storage_state_headers)(path, \*, url_host) | Turn a saved `storage_state` into a `Cookie` header for cheap fetchers.       |

### Classes

| [`HttpFetcher`](#scraped.acquire.fetchers.HttpFetcher)([transport, timeout, headers, ...])   | A `Fetcher` that turns requests into provenance-bearing captures.          |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------|
| [`UrllibTransport`](#scraped.acquire.fetchers.UrllibTransport)()                                 | Stdlib transport.                                                          |
| [`CurlCffiTransport`](#scraped.acquire.fetchers.CurlCffiTransport)([impersonate])                  | Browser-impersonating transport — the default, and where you should start. |
| [`BrowserFetcher`](#scraped.acquire.fetchers.BrowserFetcher)(session[, wait_until, ...])        | A `Fetcher` that drives a real browser and writes its evidence to disk.    |
| [`BrowserSession`](#scraped.acquire.fetchers.BrowserSession)([artifact_dir, headless, ...])     | A browser context configured so results cannot be lost.                    |
| [`BrowserArtifacts`](#scraped.acquire.fetchers.BrowserArtifacts)([har_path, downloads_dir, ...])  | Where this fetch's evidence landed on disk.                                |

### *class* scraped.acquire.fetchers.BrowserArtifacts(har_path=None, downloads_dir=None, storage_state_path=None, captured_json=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Where this fetch’s evidence landed on disk.

Paths, never payloads. The HAR in particular is both the safety net (every
byte the page received is on disk regardless of what the page did with it)
and the input to internal-API discovery.

### *class* scraped.acquire.fetchers.BrowserFetcher(session, wait_until='domcontentloaded', settle_ms=0, robots=None, raise_on_challenge=True, rung=5)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that drives a real browser and writes its evidence to disk.

Same callable shape as the HTTP rungs, so callers do not know or care which
transport is underneath.

### *class* scraped.acquire.fetchers.BrowserSession(artifact_dir=<factory>, headless=False, storage_state=None, record_har=True, har_url_filter=None, capture_json_responses=True, channel=None, viewport=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A browser context configured so results cannot be lost.

Use as a context manager. Artifacts go to `artifact_dir`; nothing of
consequence is returned through memory alone.

#### artifacts()

Where everything landed.

* **Return type:**
  [`BrowserArtifacts`](scraped.acquire.fetchers.browser.html.md#scraped.acquire.fetchers.browser.BrowserArtifacts)

#### save_storage_state(path=None)

Persist cookies and origin storage so cheap rungs can reuse this session.

**Treat the result as a credential.** It carries live session cookies:
never commit it, and scope its lifetime deliberately.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### *class* scraped.acquire.fetchers.CurlCffiTransport(impersonate='chrome')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Browser-impersonating transport — the default, and where you should start.

Reproduces a real browser’s TLS ClientHello and HTTP/2 settings, which is what
makes the difference on origins that fingerprint the client rather than
reading the User-Agent.

### *class* scraped.acquire.fetchers.HttpFetcher(transport=CurlCffiTransport(), timeout=30.0, headers=dict(), robots=None, politeness=None, max_attempts=4, max_retry_after=120.0, raise_on_challenge=True)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that turns requests into provenance-bearing captures.

Owns the concerns that must not be reimplemented per job: robots policy,
per-host politeness, jittered retries, challenge detection, and the automatic
state-blob scan that makes the result useful to the extraction layer.

### *class* scraped.acquire.fetchers.UrllibTransport

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Stdlib transport. Zero dependencies, maximally detectable.

Useful for robots.txt, sitemaps, and any origin that does not care — but it
advertises an OpenSSL TLS fingerprint, so treat a `403` here as uninformative
until retried on the impersonating rung.

After a redirect, `Cookie` and `Authorization` are repeated only on the server they
were meant for. Give a proxy’s credentials in its address (`http://user:pass@proxy`):
a `Proxy-Authorization` header is not repeated. An opener set with
`urllib.request.install_opener` is not used.

### scraped.acquire.fetchers.browser_check_requirements(`*`, verbose=True)

Report what the browser rung needs and what is actually present.

Guides rather than fails: this rung is an optional extra, so the useful
behaviour is to say precisely what to install.

```pycon
>>> report = check_requirements(verbose=False)
>>> set(report) == {"driver", "browser_binary", "ready", "instructions"}
True
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scraped.acquire.fetchers.default_fetcher(`*`, robots=True, \*\*kwargs)

The recommended starting fetcher: impersonating, polite, robots-respecting.

Robots compliance defaults to **on**, per the design: an override must be a
deliberate, attributable act. Pass a `RobotsPolicy(override_reason=...)` as
`robots=` to supply your own — the reason is recorded in every capture — or
`robots=False` to disable the check entirely.

Falls back to the stdlib transport when `curl_cffi` is unavailable, so the
package stays usable and is merely *less capable* without it.

* **Return type:**
  [`HttpFetcher`](scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.HttpFetcher)

### scraped.acquire.fetchers.robots_reader(transport)

A `robots.txt` reader that bypasses policy, so checking cannot recurse.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]

### scraped.acquire.fetchers.storage_state_headers(path, `*`, url_host)

Turn a saved `storage_state` into a `Cookie` header for cheap fetchers.

This is rung 4, and the reason the browser is worth paying for once: capture
the session in a browser, then do the actual work with an impersonating HTTP
client at a fraction of the cost.

`url_host` is the exact host the header is for: send the header to that host only,
and make one header per host. A cookie is included when it belongs to that host, as
a browser decides it: its domain is the host itself, or starts with a dot and the
host is under it. Cookies without a domain and expired cookies are left out.

The scheme and path of the later requests are not known here, so `secure` and
`path` do not filter: use the header over https, as those cookies expect.

```pycon
>>> import json, tempfile, pathlib
>>> state = {"cookies": [{"name": "a", "value": "1", "domain": "x.com"}]}
>>> path = pathlib.Path(tempfile.mkdtemp()) / "s.json"
>>> _ = path.write_text(json.dumps(state))
>>> storage_state_headers(path, url_host="x.com")
{'Cookie': 'a=1'}
>>> storage_state_headers(path, url_host="y.com")
{}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### Modules

| [`browser`](scraped.acquire.fetchers.browser.html.md#module-scraped.acquire.fetchers.browser)   | Transport rungs 4–5: a real browser, with disk-first defaults.     |
|----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------|
| [`http`](scraped.acquire.fetchers.http.html.md#module-scraped.acquire.fetchers.http)         | HTTP transport rungs 1–2: plain and browser-impersonating clients. |
