# scraped.acquire.url

URL canonicalization — the dedup key for the frontier and the cache.

The same content is routinely reachable at many URLs (tracking parameters,
session ids, `www` vs bare, trailing slashes, http vs https). Canonicalizing
before hashing is what stops a crawl from fetching the same page five times and
what makes a cache actually hit.

```pycon
>>> canonicalize_url("HTTPS://Example.COM:443/a/../b/?utm_source=x&z=1&a=2#frag")
'https://example.com/b?a=2&z=1'
```

### Functions

| [`canonicalize_url`](#scraped.acquire.url.canonicalize_url)(url, \*[, keep_fragment])   | Reduce a URL to a stable identity for deduplication.   |
|-----------------------------------------------------------------------------------------------|--------------------------------------------------------|
| [`strip_tracking_params`](#scraped.acquire.url.strip_tracking_params)(query, \*[, prefixes]) | Drop referral parameters and sort the rest.            |

### scraped.acquire.url.canonicalize_url(url, `*`, keep_fragment=False)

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

### scraped.acquire.url.strip_tracking_params(query, `*`, prefixes=('utm_', 'gclid', 'fbclid', 'mc_', '_hs', 'msclkid', 'igshid'))

Drop referral parameters and sort the rest.

Sorting matters: query order is not semantically meaningful for the vast
majority of endpoints, and leaving it unsorted fragments the cache.

```pycon
>>> strip_tracking_params("b=2&utm_source=nl&a=1")
'a=1&b=2'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
