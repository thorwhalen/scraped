# scraped.acquire.signals

Diagnostic signals: reading what a response is actually telling you.

The escalation ladder is only useful if you can tell which rung you are on. These
are the cheap, mechanical tests that turn a response into a *move*.

The most expensive failure in acquisition is silent: saving a challenge page as
if it were data. Detecting that and stopping is worth more than any bypass.

```pycon
>>> classify(403, {"set-cookie": "datadome=abc"}, "")
'challenge'
>>> classify(200, {"content-type": "text/html"}, "<html><body>hi</body></html>")
'ok'
```

### Functions

| [`detect_challenge`](#scraped.acquire.signals.detect_challenge)(status, headers[, body])   | Identify a bot-protection challenge from cheap signals.   |
|----------------------------------------------------------------------------------------------|-----------------------------------------------------------|
| [`classify`](#scraped.acquire.signals.classify)(status, headers[, body])           | One-word verdict driving the escalation decision.         |
| [`looks_truncated`](#scraped.acquire.signals.looks_truncated)(body, headers)              | Whether the payload is shorter than the response claimed. |

### Exceptions

| [`ChallengeEncountered`](#scraped.acquire.signals.ChallengeEncountered)(url, \*[, vendor, ...])   | A bot-protection challenge was served instead of content.   |
|-------------------------------------------------------------------------------------------------|-------------------------------------------------------------|

### *exception* scraped.acquire.signals.ChallengeEncountered(url, `*`, vendor=None, interactive=False, status=None)

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

A bot-protection challenge was served instead of content.

Raised rather than returned so that a challenge can never be mistaken for
data by a caller that forgot to check. Carries what is needed to decide what
to do next — and “solve it” is not among the options.

### scraped.acquire.signals.classify(status, headers, body='')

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

### scraped.acquire.signals.detect_challenge(status, headers, body='')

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

### scraped.acquire.signals.looks_truncated(body, headers)

Whether the payload is shorter than the response claimed.

A `200` carrying a truncated body is a silent corruption that only shows up
downstream, so it is worth one cheap check here.

```pycon
>>> looks_truncated(b"abc", {"Content-Length": "3"})
False
>>> looks_truncated(b"abc", {"Content-Length": "99"})
True
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
