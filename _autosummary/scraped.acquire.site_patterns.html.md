# scraped.acquire.site_patterns

Site-pattern memory: what one job learned about a site, kept for the next one.

Each acquisition job rediscovers the same facts about a site: which generator
built it, which transport and payload rung worked, how it paginates and where
paging is capped. This module keeps them in Markdown files, one section per
host, which a person and an agent can both read:

- `site-patterns.md` – public: fingerprints, rungs, pagination shapes, known
  caps of public sites;
- `site-patterns.local.md` – beside it, never shared: anything private
  (authenticated flows, internal hosts, text that looks like a credential). The
  split is the point of the design.

Both live in a user data folder (see [`default_paths()`](#scraped.acquire.site_patterns.default_paths)), since an installed
package’s own folder is read-only and replaced on upgrade. The `site-patterns.md`
shipped with the `scraped-acquire` skill is seed data ([`seed_path()`](#scraped.acquire.site_patterns.seed_path)): read
first, never written unless passed explicitly as `public`, which is what a
contributor does to commit a pattern back to the package.

[`remember()`](#scraped.acquire.site_patterns.remember) is the post-run step. It routes a pattern to the local file
whenever it is private (`SitePattern.authenticated`, an internal host, see
[`is_private_host()`](#scraped.acquire.site_patterns.is_private_host), or a field that looks like a secret, see
[`secret_fields()`](#scraped.acquire.site_patterns.secret_fields)), so a private fact cannot land in the public file by
default. [`recall()`](#scraped.acquire.site_patterns.recall) reads the seed, then the public file, then the local one,
each later entry overriding the earlier.

```pycon
>>> import tempfile, os
>>> folder = tempfile.mkdtemp()
>>> public, local = (os.path.join(folder, n) for n in ("p.md", "p.local.md"))
>>> str(remember(SitePattern("shop.example.com", generator="Next.js", transport="http",
...                      payload="state blob"), public=public, local=local)) == public
True
>>> str(remember(SitePattern("shop.example.com", notes=("cookie: sid=9f8e7d6c5b4a",)),
...          public=public, local=local)) == local
True
>>> str(remember(SitePattern("wiki.corp", transport="browser", authenticated=True),
...          public=public, local=local)) == local
True
>>> recall("shop.example.com", public=public, local=local).payload
'state blob'
>>> "wiki.corp" in open(public).read()
False
```

### Module Attributes

| [`SITE_PATTERNS_NAME`](#scraped.acquire.site_patterns.SITE_PATTERNS_NAME)       | The public file's name; the private overlay is the same name with `.local`.                                                            |
|---------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|
| [`SITE_PATTERNS_DIR_ENVVAR`](#scraped.acquire.site_patterns.SITE_PATTERNS_DIR_ENVVAR) | Environment variable naming the folder of the user's two files (see [`default_paths()`](#scraped.acquire.site_patterns.default_paths)). |
| [`SITE_PATTERNS_SUBDIR`](#scraped.acquire.site_patterns.SITE_PATTERNS_SUBDIR)     | The app data subfolder holding them when the environment variable is unset.                                                            |
| [`PRIVATE_HOST_SUFFIXES`](#scraped.acquire.site_patterns.PRIVATE_HOST_SUFFIXES)    | Host suffixes that name a private network, never a public site.                                                                        |

### Functions

| [`default_paths`](#scraped.acquire.site_patterns.default_paths)()                                   | `(public, local)`: the user's own files, in a writable data folder.                                                              |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| [`is_private`](#scraped.acquire.site_patterns.is_private)(pattern)                               | Whether `pattern` belongs in the local file.                                                                                     |
| [`is_private_host`](#scraped.acquire.site_patterns.is_private_host)(host)                             | Whether `host` names a private network rather than a public site.                                                                |
| [`normalize_host`](#scraped.acquire.site_patterns.normalize_host)(host)                              | The bare, lower-case host name of `host`, which may be a URL or `host:port`.                                                     |
| [`pattern_from_run`](#scraped.acquire.site_patterns.pattern_from_run)(profile, \*, transport, payload) | A pattern from a run's [`SiteProfile`](scraped.acquire.html.md#scraped.acquire.SiteProfile) and what worked. |
| [`read_patterns`](#scraped.acquire.site_patterns.read_patterns)(path)                               | The patterns in one file, by host; empty when the file does not exist.                                                           |
| [`recall`](#scraped.acquire.site_patterns.recall)(host, \*[, public, local, seed])           | What is known about `host`, or None.                                                                                             |
| [`remember`](#scraped.acquire.site_patterns.remember)(pattern, \*[, public, local, ...])       | The post-run step: merge `pattern` into its file and return that file's path.                                                    |
| [`secret_fields`](#scraped.acquire.site_patterns.secret_fields)(pattern)                            | The names of `pattern`'s text fields (notes included) that look like secrets.                                                    |
| [`seed_path`](#scraped.acquire.site_patterns.seed_path)()                                       | The `site-patterns.md` shipped beside the `scraped-acquire` skill: seed data.                                                    |
| [`write_patterns`](#scraped.acquire.site_patterns.write_patterns)(path, patterns)                    | Write `patterns` to `path`, sorted by host, under the standard header.                                                           |

### Classes

| [`SitePattern`](#scraped.acquire.site_patterns.SitePattern)(host[, generator, transport, ...])   | What is known about one host.   |
|---------------------------------------------------------------------------------------------------|---------------------------------|

### scraped.acquire.site_patterns.PRIVATE_HOST_SUFFIXES *= ('.local', '.internal', '.intranet', '.private', '.lan', '.corp', '.home.arpa', '.localhost', '.test', '.invalid')*

Host suffixes that name a private network, never a public site.

### scraped.acquire.site_patterns.SITE_PATTERNS_DIR_ENVVAR *= 'SCRAPED_SITE_PATTERNS_DIR'*

Environment variable naming the folder of the user’s two files (see [`default_paths()`](#scraped.acquire.site_patterns.default_paths)).

### scraped.acquire.site_patterns.SITE_PATTERNS_NAME *= 'site-patterns.md'*

The public file’s name; the private overlay is the same name with `.local`.

### scraped.acquire.site_patterns.SITE_PATTERNS_SUBDIR *= 'site-patterns'*

The app data subfolder holding them when the environment variable is unset.

### *class* scraped.acquire.site_patterns.SitePattern(host, generator='', transport='', payload='', pagination='', cap='', seen='', notes=(), authenticated=False, private=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What is known about one host. Every field but `host` is optional.

#### merged(newer)

This pattern updated by `newer`: its set fields win, notes accumulate.

* **Return type:**
  [`SitePattern`](#scraped.acquire.site_patterns.SitePattern)

### scraped.acquire.site_patterns.default_paths()

`(public, local)`: the user’s own files, in a writable data folder.

The folder is `$SCRAPED_SITE_PATTERNS_DIR` when set, else the `site-patterns`
subfolder of scraped’s app data folder (`~/.local/share/scraped` on Linux).
Nothing is created until [`remember()`](#scraped.acquire.site_patterns.remember) writes.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]

### scraped.acquire.site_patterns.is_private(pattern)

Whether `pattern` belongs in the local file.

True when it is marked private, authenticated, names an internal host, or holds
text that looks like a credential.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### scraped.acquire.site_patterns.is_private_host(host)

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

### scraped.acquire.site_patterns.normalize_host(host)

The bare, lower-case host name of `host`, which may be a URL or `host:port`.

```pycon
>>> normalize_host("https://user:pw@Shop.Example.com.:8443/path")
'shop.example.com'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### scraped.acquire.site_patterns.pattern_from_run(profile, `*`, transport, payload, pagination=None, cap='', notes=(), authenticated=False)

A pattern from a run’s [`SiteProfile`](scraped.acquire.html.md#scraped.acquire.SiteProfile) and what worked.

`pagination` is a [`pagination_shape()`](scraped.acquire.html.md#scraped.acquire.pagination_shape) result, or None.

* **Return type:**
  [`SitePattern`](#scraped.acquire.site_patterns.SitePattern)

### scraped.acquire.site_patterns.read_patterns(path)

The patterns in one file, by host; empty when the file does not exist.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`SitePattern`](#scraped.acquire.site_patterns.SitePattern)]

### scraped.acquire.site_patterns.recall(host, `*`, public=None, local=None, seed=None)

What is known about `host`, or None.

The seed entry (`seed`, default [`seed_path()`](#scraped.acquire.site_patterns.seed_path)), updated by the public entry,
updated by the local one. Pass `seed=""` to skip the seed. A result that drew on
the local file is marked `private`, so passing it back to [`remember()`](#scraped.acquire.site_patterns.remember) can
never copy the local facts into the public file.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`SitePattern`](#scraped.acquire.site_patterns.SitePattern)]

### scraped.acquire.site_patterns.remember(pattern, `*`, public=None, local=None, private=None, today=None)

The post-run step: merge `pattern` into its file and return that file’s path.

It goes to the local file when `private` is true, or when it is left as None and
[`is_private()`](#scraped.acquire.site_patterns.is_private) says so. Passing `private=False` for an authenticated or
internal pattern, or one holding secret-looking text, raises `ValueError`: that
is the leak this split exists to stop. The files default to [`default_paths()`](#scraped.acquire.site_patterns.default_paths);
pass `public=seed_path()` to commit a public pattern back to the package.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.site_patterns.secret_fields(pattern)

The names of `pattern`’s text fields (notes included) that look like secrets.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]

### scraped.acquire.site_patterns.seed_path()

The `site-patterns.md` shipped beside the `scraped-acquire` skill: seed data.

[`recall()`](#scraped.acquire.site_patterns.recall) reads it first; [`remember()`](#scraped.acquire.site_patterns.remember) writes to it only when it is passed
explicitly as `public` (a contributor committing a pattern back to the package).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### scraped.acquire.site_patterns.write_patterns(path, patterns)

Write `patterns` to `path`, sorted by host, under the standard header.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)
