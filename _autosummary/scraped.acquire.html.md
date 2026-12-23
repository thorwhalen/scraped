# scraped.acquire

Raw data acquisition: get the bytes down faithfully, with provenance.

An information-extraction job splits into three concerns. This package owns only
the first, and provides seams for the other two rather than implementing them:

1. **acquisition** — get the raw bytes, with enough provenance to know where they
   came from and whether you were allowed to take them. *This package.*
2. **extraction** — pull the target fields out. Hand `Capture` and the located
   state blobs to whatever does this (an LLM, a schema, hand-written code).
3. **formatting** — shape the result. Downstream entirely.

### The one idea worth internalizing

Payload shape and transport are **independent axes**. Optimize payload first:

> payload:    api > internal api > state blob > sitemap > dom > text > vision
> transport:  plain http > impersonating http > +session > browser > headful

Any payload rung is reachable from any transport rung, and the highest-value cell
on the grid — *drive a real browser, then read the embedded state blob* — is the
one the usual single-ladder framing hides. Reading a page’s own `__NEXT_DATA__`
beats parsing its DOM even when you had to pay for a browser to see it: the blob
is the data rather than a rendering of it, and it is complete even when the DOM
renders lazily.

See `misc/docs/acquisition-architecture.md` for the full design.

### Functions

| [`recall`](#scraped.acquire.recall)(host, \*[, public, local, seed])            | What is known about `host`, or None.                                                                                                              |
|-----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| [`remember`](#scraped.acquire.remember)(pattern, \*[, public, local, ...])        | The post-run step: merge `pattern` into its file and return that file's path.                                                                     |
| [`pattern_from_run`](#scraped.acquire.pattern_from_run)(profile, \*, transport, payload)  | A pattern from a run's [`SiteProfile`](#scraped.acquire.SiteProfile) and what worked.                                              |
| [`is_private_host`](#scraped.acquire.is_private_host)(host)                              | Whether `host` names a private network rather than a public site.                                                                                 |
| [`seed_path`](#scraped.acquire.seed_path)()                                        | The `site-patterns.md` shipped beside the `scraped-acquire` skill: seed data.                                                                     |
| [`probe`](#scraped.acquire.probe)(url, \*[, fetcher, check_json])              | Reconnoitre a URL: what is available, and what is in the way.                                                                                     |
| [`fetch`](#scraped.acquire.fetch)(url, \*[, fetcher])                          | Fetch one URL into a `Capture`, using sensible defaults.                                                                                          |
| [`scan_state_blobs`](#scraped.acquire.scan_state_blobs)(html, \*[, ...])                  | Find every embedded structured-data payload, largest first.                                                                                       |
| [`default_fetcher`](#scraped.acquire.default_fetcher)(\*[, robots])                      | The recommended starting fetcher: impersonating, polite, robots-respecting.                                                                       |
| [`browser_check_requirements`](#scraped.acquire.browser_check_requirements)(\*[, verbose])          | Report what the browser rung needs and what is actually present.                                                                                  |
| [`storage_state_headers`](#scraped.acquire.storage_state_headers)(path, \*, url_host)          | Turn a saved `storage_state` into a `Cookie` header for cheap fetchers.                                                                           |
| [`capture_store`](#scraped.acquire.capture_store)(rootdir)                             | A directory-backed store, creating the directories it needs.                                                                                      |
| [`cached`](#scraped.acquire.cached)(fetcher, store, \*[, revalidate, ...])      | Wrap a fetcher so repeated requests are served from `store`.                                                                                      |
| [`har_captures`](#scraped.acquire.har_captures)(source)                               | The entries of a HAR as [`Capture`](#scraped.acquire.Capture) records, in recorded order.                                      |
| [`discover_api`](#scraped.acquire.discover_api)(source, targets, \*[, ...])           | Recorded requests ranked by how well their responses carry `targets`.                                                                             |
| [`replay_request`](#scraped.acquire.replay_request)(candidate, \*[, drop_headers, ...]) | The recorded request, ready to send again at rung 1, minus `drop_headers`.                                                                        |
| [`client_code`](#scraped.acquire.client_code)(candidate, \*[, drop_headers, ...])    | A runnable Python snippet that sends the recorded request again through [`scraped.acquire.fetch()`](#scraped.acquire.fetch). |
| [`graphql_operations`](#scraped.acquire.graphql_operations)(request)                        | The GraphQL operations a request carries: a POST JSON body (one, or a batch), or GET parameters.                                                  |
| [`persisted_queries`](#scraped.acquire.persisted_queries)(captures)                        | `{sha256Hash: query text}` recovered from recorded requests that sent both.                                                                       |
| [`persisted_query_misses`](#scraped.acquire.persisted_query_misses)(captures)                   | Recorded requests the server answered with `PersistedQueryNotFound`: the client's next request for that hash carries the text.                    |
| [`pagination_shape`](#scraped.acquire.pagination_shape)(capture, \*[, deep_page_cap])     | The paging style of a recorded request, its page size, and whether deep paging would hit a cap.                                                   |
| [`report_json_schema`](#scraped.acquire.report_json_schema)()                               | JSON schema of `AcquisitionReport.to_dict`, for an agent's return contract.                                                                       |
| [`detect_challenge`](#scraped.acquire.detect_challenge)(status, headers[, body])          | Identify a bot-protection challenge from cheap signals.                                                                                           |
| [`classify`](#scraped.acquire.classify)(status, headers[, body])                  | One-word verdict driving the escalation decision.                                                                                                 |
| [`state_blob_markers`](#scraped.acquire.state_blob_markers)(html)                           | The marker names present, cheapest possible summary for capture metadata.                                                                         |
| [`canonicalize_url`](#scraped.acquire.canonicalize_url)(url, \*[, keep_fragment])         | Reduce a URL to a stable identity for deduplication.                                                                                              |
| [`request_digest`](#scraped.acquire.request_digest)(request, \*[, vary_headers])        | Cache key for a request: what actually distinguishes one fetch from another.                                                                      |
| [`body_digest`](#scraped.acquire.body_digest)(body)                                  | Content address of a payload.                                                                                                                     |
| [`robots_sitemaps`](#scraped.acquire.robots_sitemaps)(robots_txt)                        | Sitemap URLs declared in a robots.txt.                                                                                                            |

### Classes

| [`SitePattern`](#scraped.acquire.SitePattern)(host[, generator, transport, ...])     | What is known about one host.                                                           |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| [`Capture`](#scraped.acquire.Capture)(request, response[, fetched_at, ...])      | One fetch, with provenance.                                                             |
| [`Request`](#scraped.acquire.Request)(url[, method, headers, body])              | What we asked for.                                                                      |
| [`Response`](#scraped.acquire.Response)(status, final_url[, headers, ...])        | What came back, minus the payload itself.                                               |
| [`SiteProfile`](#scraped.acquire.SiteProfile)(url, host[, status, ...])              | What one site will hand over, and how hard it intends to make it.                       |
| [`StateBlob`](#scraped.acquire.StateBlob)(kind, marker, raw, size[, ...])          | One embedded structured-data payload found in an HTML document.                         |
| [`FetcherInfo`](#scraped.acquire.FetcherInfo)([client_name, client_version, ...])    | Which machinery produced this capture, and at what transport rung.                      |
| [`PolicyOutcome`](#scraped.acquire.PolicyOutcome)([robots_checked, ...])               | Whether policy was consulted, and what it said.                                         |
| [`ProbeMarks`](#scraped.acquire.ProbeMarks)([state_blob_markers, ...])              | Cheap structural facts noticed at capture time.                                         |
| [`Fetcher`](#scraped.acquire.Fetcher)(\*args, \*\*kwargs)                        | The dependency-injection seam of the whole package.                                     |
| [`HttpFetcher`](#scraped.acquire.HttpFetcher)([transport, timeout, headers, ...])    | A `Fetcher` that turns requests into provenance-bearing captures.                       |
| [`CurlCffiTransport`](#scraped.acquire.CurlCffiTransport)([impersonate])                   | Browser-impersonating transport — the default, and where you should start.              |
| [`UrllibTransport`](#scraped.acquire.UrllibTransport)()                                  | Stdlib transport.                                                                       |
| [`BrowserFetcher`](#scraped.acquire.BrowserFetcher)(session[, wait_until, ...])         | A `Fetcher` that drives a real browser and writes its evidence to disk.                 |
| [`BrowserSession`](#scraped.acquire.BrowserSession)([artifact_dir, headless, ...])      | A browser context configured so results cannot be lost.                                 |
| [`BrowserArtifacts`](#scraped.acquire.BrowserArtifacts)([har_path, downloads_dir, ...])   | Where this fetch's evidence landed on disk.                                             |
| [`RobotsPolicy`](#scraped.acquire.RobotsPolicy)(get_robots_txt[, user_agent, ...])    | Robots compliance, defaulting to on.                                                    |
| [`Politeness`](#scraped.acquire.Politeness)([min_interval, jitter, \_last, \_lock]) | Per-host pacing.                                                                        |
| [`CaptureStore`](#scraped.acquire.CaptureStore)(metadata, bodies)                     | A `Mapping[request_digest, Capture]` over two content stores.                           |
| [`ApiCandidate`](#scraped.acquire.ApiCandidate)(capture, found, occurrences, ...)     | A recorded request whose response contains some of the target strings.                  |
| [`GraphQLOperation`](#scraped.acquire.GraphQLOperation)(operation_name, query[, ...])     | One GraphQL operation as recorded: its name, text (if sent), variables, persisted hash. |
| [`Pagination`](#scraped.acquire.Pagination)(kind[, params, page_size, total, ...])  | How a request pages through its results, as far as one request and response show.       |
| [`StopRules`](#scraped.acquire.StopRules)([max_steps, max_failures, max_seconds])  | Numeric ceilings on one acquisition job.                                                |
| [`AcquisitionBudget`](#scraped.acquire.AcquisitionBudget)([rules, clock, steps, ...])      | Counts steps, failures and elapsed time against `StopRules`.                            |
| [`AcquisitionReport`](#scraped.acquire.AcquisitionReport)(stopped_reason[, claims, ...])   | What the acquisition subagent returns.                                                  |
| [`Claim`](#scraped.acquire.Claim)(text[, validated, evidence])                 | One finding, with how far it was validated and where its evidence is on disk.           |
| [`Validated`](#scraped.acquire.Validated)(\*values)                                | Whether a claim was checked against the captured bytes.                                 |
| [`SelfCritique`](#scraped.acquire.SelfCritique)([gaps, skipped_steps, ...])           | What the report does not cover, and why it might be wrong.                              |

### Exceptions

| [`RobotsDisallowed`](#scraped.acquire.RobotsDisallowed)                             | The robots policy forbids this URL and no override was given.             |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`BudgetExhausted`](#scraped.acquire.BudgetExhausted)                              | Raised by `AcquisitionBudget.attempt` when a stop rule has already fired. |
| [`ChallengeEncountered`](#scraped.acquire.ChallengeEncountered)(url, \*[, vendor, ...]) | A bot-protection challenge was served instead of content.                 |

### *class* scraped.acquire.AcquisitionBudget(rules=StopRules(), clock=<built-in function monotonic>, steps=0, failures=0, errors=list(), \_stopped=None, \_started=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Counts steps, failures and elapsed time against `StopRules`.

Use `attempt` for every unit of work. It counts the step before running it and
counts a failure for *any* exception, whatever its type, so there is exactly
one place a failure can be recorded. Exceptions are swallowed by default (the
loop goes on to its next move) and kept in `errors`; pass `reraise=True` to
propagate after counting.

```pycon
>>> clock = iter([0.0, 0.0, 400.0]).__next__
>>> b = AcquisitionBudget(StopRules(max_seconds=300), clock=clock)
>>> with b.attempt("probe"):
...     pass
>>> b.stopped_reason
'max_seconds'
```

#### attempt(label, `*`, reraise=False)

Run one step under the budget. Raises `BudgetExhausted` if already stopped.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### clock()

monotonic() -> float

Monotonic clock, cannot go backward.

#### record_failure(label, error)

The single place a failure is counted.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### stop(reason)

Stop for a caller-given reason (e.g. `"done"`, `"challenge"`).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### *property* stopped_reason *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

Why the job stopped, or None while it may continue.

### *class* scraped.acquire.AcquisitionReport(stopped_reason, claims=(), artifacts=(), critique=SelfCritique(), word_budget=400)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the acquisition subagent returns. Never a payload: paths to artifacts.

```pycon
>>> r = AcquisitionReport(
...     stopped_reason="done",
...     claims=[Claim("listing data is in __NEXT_DATA__", "YES", ["runs/a.json"])],
...     artifacts=["runs/a.json"],
... )
>>> r.check() is r
True
>>> print(r.to_markdown().splitlines()[0])
**Stopped:** done
```

#### check()

Raise ValueError if the report breaks its contract; return it otherwise.

* **Return type:**
  [`AcquisitionReport`](scraped.acquire.report.html.md#scraped.acquire.report.AcquisitionReport)

#### *classmethod* from_budget(budget, \*\*kwargs)

Build a report whose `stopped_reason` comes from the budget that ran the job.

* **Return type:**
  [`AcquisitionReport`](scraped.acquire.report.html.md#scraped.acquire.report.AcquisitionReport)

### *class* scraped.acquire.ApiCandidate(capture, found, occurrences, payload)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A recorded request whose response contains some of the target strings.

### *class* scraped.acquire.BrowserArtifacts(har_path=None, downloads_dir=None, storage_state_path=None, captured_json=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Where this fetch’s evidence landed on disk.

Paths, never payloads. The HAR in particular is both the safety net (every
byte the page received is on disk regardless of what the page did with it)
and the input to internal-API discovery.

### *class* scraped.acquire.BrowserFetcher(session, wait_until='domcontentloaded', settle_ms=0, robots=None, raise_on_challenge=True, rung=5)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that drives a real browser and writes its evidence to disk.

Same callable shape as the HTTP rungs, so callers do not know or care which
transport is underneath.

### *class* scraped.acquire.BrowserSession(artifact_dir=<factory>, headless=False, storage_state=None, record_har=True, har_url_filter=None, capture_json_responses=True, channel=None, viewport=None)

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

### *exception* scraped.acquire.BudgetExhausted

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Raised by `AcquisitionBudget.attempt` when a stop rule has already fired.

### *class* scraped.acquire.Capture(request, response, fetched_at=utcnow(), elapsed_ms=0.0, fetcher=FetcherInfo(), policy=PolicyOutcome(), probe=ProbeMarks(), body=b'')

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
  [`Capture`](scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)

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

### *class* scraped.acquire.CaptureStore(metadata, bodies)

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
  [`CaptureStore`](scraped.acquire.cache.html.md#scraped.acquire.cache.CaptureStore)

### *exception* scraped.acquire.ChallengeEncountered(url, `*`, vendor=None, interactive=False, status=None)

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

A bot-protection challenge was served instead of content.

Raised rather than returned so that a challenge can never be mistaken for
data by a caller that forgot to check. Carries what is needed to decide what
to do next — and “solve it” is not among the options.

### *class* scraped.acquire.Claim(text, validated=Validated.NO, evidence=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One finding, with how far it was validated and where its evidence is on disk.

### *class* scraped.acquire.CurlCffiTransport(impersonate='chrome')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Browser-impersonating transport — the default, and where you should start.

Reproduces a real browser’s TLS ClientHello and HTTP/2 settings, which is what
makes the difference on origins that fingerprint the client rather than
reading the User-Agent.

### *class* scraped.acquire.Fetcher(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

The dependency-injection seam of the whole package.

Every transport rung — plain HTTP, impersonating HTTP, browser — is just a
callable of this shape. This is the generalization of the older
`acquire_content(uri_to_content, ...)` seam.

### *class* scraped.acquire.FetcherInfo(client_name='unknown', client_version='', impersonate_profile=None, transport_rung=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Which machinery produced this capture, and at what transport rung.

### *class* scraped.acquire.GraphQLOperation(operation_name, query, variables=dict(), persisted_hash=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One GraphQL operation as recorded: its name, text (if sent), variables, persisted hash.

### *class* scraped.acquire.HttpFetcher(transport=CurlCffiTransport(), timeout=30.0, headers=dict(), robots=None, politeness=None, max_attempts=4, max_retry_after=120.0, raise_on_challenge=True)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `Fetcher` that turns requests into provenance-bearing captures.

Owns the concerns that must not be reimplemented per job: robots policy,
per-host politeness, jittered retries, challenge detection, and the automatic
state-blob scan that makes the result useful to the extraction layer.

### *class* scraped.acquire.Pagination(kind, params=dict(), page_size=None, total=None, next_cursor=None, pages_needed=None, deep_paging_capped=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

How a request pages through its results, as far as one request and response show.

`kind` is `"offset"`, `"page"`, `"cursor"` or `None` (no paging
seen). `params` names the request parameters that page (a `variables.`
prefix for GraphQL variables). `deep_paging_capped` is true when `total`
needs more than the cap’s pages at `page_size`: then partition the query
space instead of paging deeper.

### *class* scraped.acquire.PolicyOutcome(robots_checked=False, robots_allowed=None, robots_override_reason=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Whether policy was consulted, and what it said.

Recording the override *reason* is the point: “did we respect robots on this
capture” becomes a queryable fact rather than an archaeology exercise.

### *class* scraped.acquire.Politeness(min_interval=1.0, jitter=0.5, \_last=dict(), \_lock=allocate_lock())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-host pacing. Per-host, never global — one slow site must not throttle
every other one.

```pycon
>>> pace = Politeness(min_interval=0.0, jitter=0.0)
>>> pace.wait("https://example.com/a")  # returns immediately
0.0
```

#### wait(url, `*`, crawl_delay=None)

Sleep as long as politeness requires; return the seconds slept.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### *class* scraped.acquire.ProbeMarks(state_blob_markers=(), ld_json_count=0, truncated=False, challenge_vendor=None, challenge_serving=False)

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

### *class* scraped.acquire.Request(url, method='GET', headers=dict(), body=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What we asked for.

### *class* scraped.acquire.Response(status, final_url, headers=dict(), redirect_chain=(), body_sha256='', body_len=0)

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

### *exception* scraped.acquire.RobotsDisallowed

Bases: [`PermissionError`](https://docs.python.org/3/builtins/exceptions.html#PermissionError)

The robots policy forbids this URL and no override was given.

### *class* scraped.acquire.RobotsPolicy(get_robots_txt, user_agent='scraped/acquire (+https://github.com/thorwhalen/scraped)', enabled=True, override_reason=None, \_cache=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Robots compliance, defaulting to on.

`get_robots_txt` is injected so this module never performs I/O itself — which
keeps it testable and avoids a circular dependency on the fetchers.

Set `override_reason` to proceed despite a disallow. The reason is recorded in
the capture; there is deliberately no way to override *silently*.

#### allowed(url)

Whether the policy permits this URL. `None` when unknown.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### check(url)

Evaluate the policy, without raising.

* **Return type:**
  [`PolicyOutcome`](scraped.acquire.capture.html.md#scraped.acquire.capture.PolicyOutcome)

#### crawl_delay(url)

Any `Crawl-delay` the site asks for.

RFC 9309 deliberately excluded `Crawl-delay` from the standard, but it is
a widely honored convention and honoring it is free.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### enforce(url)

Evaluate the policy and raise if it forbids the URL.

```pycon
>>> policy = RobotsPolicy(get_robots_txt=lambda h: "User-agent: *\nDisallow: /")
>>> policy.enforce("https://example.com/a")
Traceback (most recent call last):
    ...
scraped.acquire.policy.RobotsDisallowed: robots.txt disallows https://example.com/a
```

* **Return type:**
  [`PolicyOutcome`](scraped.acquire.capture.html.md#scraped.acquire.capture.PolicyOutcome)

### *class* scraped.acquire.SelfCritique(gaps=(), skipped_steps=(), assumptions=(), staleness_risk='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the report does not cover, and why it might be wrong.

### *class* scraped.acquire.SitePattern(host, generator='', transport='', payload='', pagination='', cap='', seen='', notes=(), authenticated=False, private=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What is known about one host. Every field but `host` is optional.

#### merged(newer)

This pattern updated by `newer`: its set fields win, notes accumulate.

* **Return type:**
  [`SitePattern`](scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)

### *class* scraped.acquire.SiteProfile(url, host, status=None, content_type='', robots_allowed=None, crawl_delay=None, sitemaps=(), serves_json=False, state_blobs=tuple(), challenge_vendor=None, challenge_interactive=False, challenge_serving=False, generator=None, notes=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What one site will hand over, and how hard it intends to make it.

#### *property* best_payload_rung *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The most structured payload available, named.

This is the recommendation: `api` beats `state_blob` beats `dom`.

#### summary()

A few lines a human or an agent can act on directly.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* scraped.acquire.StateBlob(kind, marker, raw, size, element_id=None, data=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One embedded structured-data payload found in an HTML document.

#### *property* parsed *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the payload was decodable as JSON.

`False` with a non-empty `raw` means the payload needs a format-specific
parser — React Flight chunks and Nuxt 2 function expressions are the
common cases.

### *class* scraped.acquire.StopRules(max_steps=12, max_failures=3, max_seconds=300.0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Numeric ceilings on one acquisition job. All three bind; the first hit wins.

### *class* scraped.acquire.UrllibTransport

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Stdlib transport. Zero dependencies, maximally detectable.

Useful for robots.txt, sitemaps, and any origin that does not care — but it
advertises an OpenSSL TLS fingerprint, so treat a `403` here as uninformative
until retried on the impersonating rung.

After a redirect, `Cookie` and `Authorization` are repeated only on the server they
were meant for. Give a proxy’s credentials in its address (`http://user:pass@proxy`):
a `Proxy-Authorization` header is not repeated. An opener set with
`urllib.request.install_opener` is not used.

### *class* scraped.acquire.Validated(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Whether a claim was checked against the captured bytes.

### scraped.acquire.body_digest(body)

Content address of a payload.

```pycon
>>> body_digest(b"")[:8]
'e3b0c442'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.browser_check_requirements(`*`, verbose=True)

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

### scraped.acquire.cached(fetcher, store, \*, revalidate=False, should_cache=<function <lambda>>)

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

### scraped.acquire.canonicalize_url(url, `*`, keep_fragment=False)

Reduce a URL to a stable identity for deduplication.

Lowercases scheme and host, drops the default port, normalizes dot segments,
strips a trailing slash on non-root paths, removes tracking parameters, sorts
the query, and drops the fragment (which is client-side by definition).

```pycon
>>> canonicalize_url("https://example.com")
'https://example.com/'
>>> canonicalize_url("https://example.com/a/")
'https://example.com/a'
>>> canonicalize_url("https://example.com/a/./b/../c")
'https://example.com/a/c'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.capture_store(rootdir)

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
  [`CaptureStore`](scraped.acquire.cache.html.md#scraped.acquire.cache.CaptureStore)

### scraped.acquire.classify(status, headers, body='')

One-word verdict driving the escalation decision.

Returns one of: `ok`, `challenge`, `rate_limited`, `forbidden`, `not_found`,
`client_error`, `server_error`, `auth_required`, `empty`.

```pycon
>>> classify(429, {}, "")
'rate_limited'
>>> classify(200, {}, "")
'empty'
```

A bare 403 is the most common block there is, and must never read as success:

```pycon
>>> classify(403, {}, "nope")
'forbidden'
>>> classify(451, {}, "nope")
'client_error'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.client_code(candidate, `*`, drop_headers=frozenset({'accept-encoding', 'connection', 'content-length', 'host'}), keep_credentials=False)

A runnable Python snippet that sends the recorded request again through [`scraped.acquire.fetch()`](#scraped.acquire.fetch).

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

### scraped.acquire.default_fetcher(`*`, robots=True, \*\*kwargs)

The recommended starting fetcher: impersonating, polite, robots-respecting.

Robots compliance defaults to **on**, per the design: an override must be a
deliberate, attributable act. Pass a `RobotsPolicy(override_reason=...)` as
`robots=` to supply your own — the reason is recorded in every capture — or
`robots=False` to disable the check entirely.

Falls back to the stdlib transport when `curl_cffi` is unavailable, so the
package stays usable and is merely *less capable* without it.

* **Return type:**
  [`HttpFetcher`](scraped.acquire.fetchers.http.html.md#scraped.acquire.fetchers.http.HttpFetcher)

### scraped.acquire.detect_challenge(status, headers, body='')

Identify a bot-protection challenge from cheap signals.

Checks headers and cookies before the body, since those are harder to fake
and cheaper to inspect. The body is scanned in full: an earlier version
truncated it, which hid widgets and challenge markers on large pages — and a
missed challenge is the expensive direction of this error.

```pycon
>>> bool(detect_challenge(200, {}, "<html>fine</html>"))
False
>>> detect_challenge(403, {"cf-mitigated": "challenge"}, "").serving
True
```

A protected site emits vendor headers on successful responses too. That
identifies the guard; it does not mean you were stopped:

```pycon
>>> verdict = detect_challenge(200, {"x-datadome": "protected"}, "<html>data</html>")
>>> verdict.vendor, verdict.serving
('datadome', False)
```

An interactive widget is terminal, not an escalation cue:

```pycon
>>> detect_challenge(200, {}, '<div class="cf-turnstile" data-sitekey="x">').interactive
True
```

* **Return type:**
  `ChallengeVerdict`

### scraped.acquire.discover_api(source, targets, `*`, min_found=1, include_assets=False, case_sensitive=False)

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`ApiCandidate`](scraped.acquire.har.html.md#scraped.acquire.har.ApiCandidate)]

### scraped.acquire.fetch(url, `*`, fetcher=None, \*\*request_kwargs)

Fetch one URL into a `Capture`, using sensible defaults.

The simple thing made simple: an impersonating transport, per-host politeness,
jittered retries, challenge detection, and an automatic state-blob scan — none
of which you have to name to get.

For anything beyond one URL, build a fetcher once and reuse it, so politeness
and caching are shared across the job.

* **Return type:**
  [`Capture`](scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)

### scraped.acquire.graphql_operations(request)

The GraphQL operations a request carries: a POST JSON body (one, or a batch), or GET parameters.

```pycon
>>> body = b'{"operationName": "Items", "query": "query Items { items { id } }", "variables": {"first": 50}}'
>>> [op.operation_name for op in graphql_operations(Request("https://example.com/graphql", "POST", body=body))]
['Items']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`GraphQLOperation`](scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.GraphQLOperation)]

### scraped.acquire.har_captures(source)

The entries of a HAR as [`Capture`](#scraped.acquire.Capture) records, in recorded order.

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

### scraped.acquire.is_private_host(host)

Whether `host` names a private network rather than a public site.

Conservative: a name whose last label is not a public top-level label (an IP
shorthand like `127.1`, a dotless name) counts as private.

```pycon
>>> [is_private_host(h) for h in ("example.com", "https://10.0.0.7:80", "intranet",
...                                "wiki.corp.", "127.1", "[::1]:8080")]
[False, True, True, True, True, True]
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scraped.acquire.pagination_shape(capture, `*`, deep_page_cap=100)

The paging style of a recorded request, its page size, and whether deep paging would hit a cap.

```pycon
>>> req = Request("https://example.com/api/items?offset=0&limit=50")
>>> shape = pagination_shape(Capture.from_body(req, b'{"total": 12000, "items": []}'))
>>> shape.kind, shape.page_size, shape.pages_needed, shape.deep_paging_capped
('offset', 50, 240, True)
```

* **Return type:**
  [`Pagination`](scraped.acquire.api_shape.html.md#scraped.acquire.api_shape.Pagination)

### scraped.acquire.pattern_from_run(profile, `*`, transport, payload, pagination=None, cap='', notes=(), authenticated=False)

A pattern from a run’s [`SiteProfile`](#scraped.acquire.SiteProfile) and what worked.

`pagination` is a [`pagination_shape()`](#scraped.acquire.pagination_shape) result, or None.

* **Return type:**
  [`SitePattern`](scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)

### scraped.acquire.persisted_queries(captures)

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

### scraped.acquire.persisted_query_misses(captures)

Recorded requests the server answered with `PersistedQueryNotFound`: the client’s next request for that hash carries the text.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Capture`](scraped.acquire.capture.html.md#scraped.acquire.capture.Capture)]

### scraped.acquire.probe(url, `*`, fetcher=None, check_json=True)

Reconnoitre a URL: what is available, and what is in the way.

Performs at most three requests (robots.txt, a JSON-negotiation probe, and the
page itself) and never raises on a challenge — the whole point is to *report*
the obstacle rather than trip over it.

* **Return type:**
  [`SiteProfile`](#scraped.acquire.SiteProfile)

### scraped.acquire.recall(host, `*`, public=None, local=None, seed=None)

What is known about `host`, or None.

The seed entry (`seed`, default [`seed_path()`](#scraped.acquire.seed_path)), updated by the public entry,
updated by the local one. Pass `seed=""` to skip the seed. A result that drew on
the local file is marked `private`, so passing it back to [`remember()`](#scraped.acquire.remember) can
never copy the local facts into the public file.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`SitePattern`](scraped.acquire.site_patterns.html.md#scraped.acquire.site_patterns.SitePattern)]

### scraped.acquire.remember(pattern, `*`, public=None, local=None, private=None, today=None)

The post-run step: merge `pattern` into its file and return that file’s path.

It goes to the local file when `private` is true, or when it is left as None and
`is_private()` says so. Passing `private=False` for an authenticated or
internal pattern, or one holding secret-looking text, raises `ValueError`: that
is the leak this split exists to stop. The files default to `default_paths()`;
pass `public=seed_path()` to commit a public pattern back to the package.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.replay_request(candidate, `*`, drop_headers=frozenset({'accept-encoding', 'connection', 'content-length', 'host'}), keep_credentials=False)

The recorded request, ready to send again at rung 1, minus `drop_headers`.

Headers that look like credentials (any name matching
`CREDENTIAL_HEADER_RE`: cookies, authorization, tokens, API keys,
CSRF) are dropped unless `keep_credentials`: the recording’s session is
not yours to reuse silently. Credentials inside the URL are not touched.

* **Return type:**
  [`Request`](scraped.acquire.capture.html.md#scraped.acquire.capture.Request)

### scraped.acquire.report_json_schema()

JSON schema of `AcquisitionReport.to_dict`, for an agent’s return contract.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### scraped.acquire.request_digest(request, `*`, vary_headers=('accept', 'accept-language', 'authorization', 'cookie'))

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

### scraped.acquire.robots_sitemaps(robots_txt)

Sitemap URLs declared in a robots.txt.

The `Sitemap:` directive is independent of any `User-agent` block, which is
why it is parsed separately from the access rules.

```pycon
>>> robots_sitemaps("User-agent: *\nSitemap: https://x.com/sitemap.xml")
['https://x.com/sitemap.xml']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scraped.acquire.scan_state_blobs(html, `*`, min_generic_size=2048, include_generic=True)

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
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`StateBlob`](scraped.acquire.blobs.html.md#scraped.acquire.blobs.StateBlob)]

### scraped.acquire.seed_path()

The `site-patterns.md` shipped beside the `scraped-acquire` skill: seed data.

[`recall()`](#scraped.acquire.recall) reads it first; [`remember()`](#scraped.acquire.remember) writes to it only when it is passed
explicitly as `public` (a contributor committing a pattern back to the package).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.state_blob_markers(html)

The marker names present, cheapest possible summary for capture metadata.

```pycon
>>> state_blob_markers('<script id="__NEXT_DATA__" type="application/json">{}</script>')
['__NEXT_DATA__']
```

* **Return type:**
  [`Sequence`](https://docs.python.org/3/library/typing.html#typing.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### scraped.acquire.storage_state_headers(path, `*`, url_host)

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

| [`api_shape`](scraped.acquire.api_shape.html.md#module-scraped.acquire.api_shape)         | What a discovered API call is: its GraphQL operation and its pagination (scraped#5, part 2).   |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| [`blobs`](scraped.acquire.blobs.html.md#module-scraped.acquire.blobs)                 | Find the structured data a page already contains, without parsing its DOM.                     |
| [`cache`](scraped.acquire.cache.html.md#module-scraped.acquire.cache)                 | Caching: make a re-run free, and make change detection fall out for nothing.                   |
| [`capture`](scraped.acquire.capture.html.md#module-scraped.acquire.capture)             | The `Capture` record: an immutable, provenance-bearing result of one fetch.                    |
| [`fetchers`](scraped.acquire.fetchers.html.md#module-scraped.acquire.fetchers)           | Transport rungs: the interchangeable ways of actually getting bytes.                           |
| [`har`](scraped.acquire.har.html.md#module-scraped.acquire.har)                     | Internal-API discovery from a HAR: rung 3 of the payload ladder (scraped#5).                   |
| [`policy`](scraped.acquire.policy.html.md#module-scraped.acquire.policy)               | Policy: robots compliance, politeness, and retries.                                            |
| [`report`](scraped.acquire.report.html.md#module-scraped.acquire.report)               | The acquisition subagent's contract: bounded effort in, a report (never a payload) out.        |
| [`signals`](scraped.acquire.signals.html.md#module-scraped.acquire.signals)             | Diagnostic signals: reading what a response is actually telling you.                           |
| [`site_patterns`](scraped.acquire.site_patterns.html.md#module-scraped.acquire.site_patterns) | Site-pattern memory: what one job learned about a site, kept for the next one.                 |
| [`url`](scraped.acquire.url.html.md#module-scraped.acquire.url)                     | URL canonicalization — the dedup key for the frontier and the cache.                           |
