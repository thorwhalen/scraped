# scraped.acquire.fetchers.browser

Transport rungs 4–5: a real browser, with disk-first defaults.

The design constraint here is **not** stealth. It is that a payload must never
travel through the caller’s context. Getting results *out* of an automated
browser is a distinct and expensive failure class — three independent gates (the
agent harness’s tool-output cap, the 1 MB CDP frame limit, and Chrome’s Local
Network Access enforcement, which makes a page’s `fetch` to `127.0.0.1` stall
*silently*) block the obvious routes. See
`misc/docs/browser-result-exfiltration.md`.

So the rule this module enforces:

> The browser writes to disk; the caller reads the file path.

`record_har_path` and `downloads_path` are set at context creation and are not
optional. Every fetch returns a `Capture` plus paths to artifacts on the real
filesystem, and the HAR doubles as the discovery input for the internal-API rung.

**Caveat on provenance at this rung:** a `Capture.body` here is
`page.content()` — a re-serialized DOM, not the bytes the server sent — so
`body_sha256` hashes a *rendering*. The package-wide ‘raw bytes, never decoded
text’ invariant holds at the HTTP rungs; here the HAR is the byte-exact record.

Two traps worth knowing before reading the code:

- \*\*Patched drivers run `page.evaluate` in an isolated world\*\*, which cannot see
  main-world globals. `page.evaluate(() => window.__NEXT_DATA__)` returns
  `undefined` there. So state blobs are parsed from `page.content()` *text*, and
  evaluation is the fallback rather than the primary path.
- **Paying for a browser once is the point.** Capture `storage_state` and hand it
  back to a cheap HTTP fetcher (rung 4) rather than driving the browser for every
  page.

### Functions

| [`check_requirements`](#scraped.acquire.fetchers.browser.check_requirements)(\*[, verbose])         | Report what the browser rung needs and what is actually present.        |
|--------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`storage_state_headers`](#scraped.acquire.fetchers.browser.storage_state_headers)(path, \*, url_host) | Turn a saved `storage_state` into a `Cookie` header for cheap fetchers. |

### Classes

| [`BrowserArtifacts`](#scraped.acquire.fetchers.browser.BrowserArtifacts)([har_path, downloads_dir, ...])   | Where this fetch's evidence landed on disk.                             |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`BrowserFetcher`](#scraped.acquire.fetchers.browser.BrowserFetcher)(session[, wait_until, ...])         | A `Fetcher` that drives a real browser and writes its evidence to disk. |
| [`BrowserSession`](#scraped.acquire.fetchers.browser.BrowserSession)([artifact_dir, headless, ...])      | A browser context configured so results cannot be lost.                 |

### *class* scraped.acquire.fetchers.browser.BrowserArtifacts(har_path=None, downloads_dir=None, storage_state_path=None, captured_json=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Where this fetch’s evidence landed on disk.

Paths, never payloads. The HAR in particular is both the safety net (every
byte the page received is on disk regardless of what the page did with it)
and the input to internal-API discovery.

### *class* scraped.acquire.fetchers.browser.BrowserFetcher(session, wait_until='domcontentloaded', settle_ms=0, robots=None, raise_on_challenge=True, rung=5)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that drives a real browser and writes its evidence to disk.

Same callable shape as the HTTP rungs, so callers do not know or care which
transport is underneath.

### *class* scraped.acquire.fetchers.browser.BrowserSession(artifact_dir=<factory>, headless=False, storage_state=None, record_har=True, har_url_filter=None, capture_json_responses=True, channel=None, viewport=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A browser context configured so results cannot be lost.

Use as a context manager. Artifacts go to `artifact_dir`; nothing of
consequence is returned through memory alone.

#### artifacts()

Where everything landed.

* **Return type:**
  [`BrowserArtifacts`](#scraped.acquire.fetchers.browser.BrowserArtifacts)

#### save_storage_state(path=None)

Persist cookies and origin storage so cheap rungs can reuse this session.

**Treat the result as a credential.** It carries live session cookies:
never commit it, and scope its lifetime deliberately.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.fetchers.browser.check_requirements(`*`, verbose=True)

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

### scraped.acquire.fetchers.browser.storage_state_headers(path, `*`, url_host)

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
