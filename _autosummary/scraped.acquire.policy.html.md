# scraped.acquire.policy

Policy: robots compliance, politeness, and retries.

Policy is an *injected object*, not a global setting, and its outcome is recorded
in every `Capture`. That is the whole point: “did we respect robots on this
capture” becomes a queryable fact rather than an archaeology exercise, and an
override is a deliberate, attributable act rather than a forgotten flag.

```pycon
>>> policy = RobotsPolicy(get_robots_txt=lambda host: "User-agent: *\nDisallow: /x")
>>> policy.check("https://example.com/ok").robots_allowed
True
>>> policy.check("https://example.com/x/1").robots_allowed
False
```

### Functions

| [`retry_delays`](#scraped.acquire.policy.retry_delays)([attempts, base, cap, rng])   | Full-jitter backoff delays.           |
|---------------------------------------------------------------------------------------------|---------------------------------------|
| [`should_retry`](#scraped.acquire.policy.should_retry)(status, \*[, challenge, ...]) | Whether another attempt is warranted. |

### Classes

| [`RobotsPolicy`](#scraped.acquire.policy.RobotsPolicy)(get_robots_txt[, user_agent, ...])    | Robots compliance, defaulting to on.   |
|-----------------------------------------------------------------------------------------------------|----------------------------------------|
| [`Politeness`](#scraped.acquire.policy.Politeness)([min_interval, jitter, \_last, \_lock]) | Per-host pacing.                       |

### Exceptions

| [`RobotsDisallowed`](#scraped.acquire.policy.RobotsDisallowed)   | The robots policy forbids this URL and no override was given.   |
|---------------------------------------------------------------------|-----------------------------------------------------------------|

### *class* scraped.acquire.policy.Politeness(min_interval=1.0, jitter=0.5, \_last=dict(), \_lock=allocate_lock())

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

### *exception* scraped.acquire.policy.RobotsDisallowed

Bases: [`PermissionError`](https://docs.python.org/3/builtins/exceptions.html#PermissionError)

The robots policy forbids this URL and no override was given.

### *class* scraped.acquire.policy.RobotsPolicy(get_robots_txt, user_agent='scraped/acquire (+https://github.com/thorwhalen/scraped)', enabled=True, override_reason=None, \_cache=dict())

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

### scraped.acquire.policy.retry_delays(attempts=4, `*`, base=1.0, cap=30.0, rng=None)

Full-jitter backoff delays.

Full jitter does the least total work of the common strategies, at the cost of
slightly longer wall time — the right trade when being polite is the point.

```pycon
>>> delays = retry_delays(4, rng=random.Random(0))
>>> len(delays), all(0 <= d <= 8 for d in delays)
(3, True)
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

### scraped.acquire.policy.should_retry(status, `*`, challenge=False, vendor_guarded=False)

Whether another attempt is warranted.

A challenge is never retried — the answer will not change, and repeating it
confirms automation. Neither is a retriable-looking status on an origin known
to be behind a bot manager: a `503` from a guarded origin is far more likely
to be an interstitial than a genuine overload, and that is precisely the case
where hammering does the most damage.

```pycon
>>> should_retry(503)
True
>>> should_retry(503, vendor_guarded=True)
False
>>> should_retry(403)
False
>>> should_retry(429, challenge=True)
False
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
