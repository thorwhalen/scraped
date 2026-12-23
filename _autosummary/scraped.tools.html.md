# scraped.tools

Scraping tools

### Functions

| [`acquire_content`](#scraped.tools.acquire_content)(uri_to_content[, uris, ...])   | Downloads and stores content from a given set of URIs.    |
|-------------------------------------------------------------------------------------------------|-----------------------------------------------------------|
| `is_not_none`(x)                                                                                |                                                           |
| [`main`](#scraped.tools.main)()                                         | Run the command-line interface of scraped.                |
| [`scrape_multiple_sites`](#scraped.tools.scrape_multiple_sites)(name_and_url[, ...])     | Scrape multiple URLs and save the results to a directory. |

### scraped.tools.acquire_content(uri_to_content, uris=None, store='/home/runner/.config/scraped/data/Downloads', \*, save_condition=<function is_not_none>)

Downloads and stores content from a given set of URIs.

uri_to_content is a callable function that takes a URI and returns content. This is usually set to:

- a function that reads file content, like `open(filepath).read()`
- a function that fetches URL content, like `requests.get(url).content`

However, here, we demonstrate with a simple string operation (e.g., uppercasing strings) as a substitute
to show functionality.

Note that the uri_to_content function will usually be something giving you the
contents of a file or URL.

```pycon
>>> from pathlib import Path
>>> files_uri_to_content = lambda filepath: Path(filepath).read_text()
>>> urls_uri_to_content = lambda url: requests.get(url).content
```

Here, we use a simple `str.upper` to not have to deal with actual IO during tests:
Also, we’ll use a dict as a store, for test simplicity purposes.
Usually, though, you’ll want to use a directory or a MutableMapping as store,
or a function that stores content in a specific way.

```pycon
>>> store = {}
>>> uris = {'example1': 'hello', 'example2': 'world'}
>>> acquire_content(str.upper, uris, store)  # uri_to_content here is str.upper, to simulate content acquisition.
>>> store
{'example1': 'HELLO', 'example2': 'WORLD'}
```

Note that often you want to just fix the uri_to_content function and sometimes store.
The acquire_content acts as a function factory for your convenience. If you don’t
specify uris (but at least specify `uri_to_content`), you get a function that takes
uris as the first argument, and stores the content therefrom.

```pycon
>>> content_acquirer = acquire_content(str.upper, store=store)
>>> content_acquirer({'example3': 'foo', 'example4': 'bar'})
>>> store
{'example1': 'HELLO', 'example2': 'WORLD', 'example3': 'FOO', 'example4': 'BAR'}
```

# Examples that would be typical for uri_to_content:
# acquire_content(lambda filepath: open(filepath, ‘rb’).read(), uris, store)  # Reads file content +SKIP
# acquire_content(lambda url: requests.get(url).content, uris, store)  # Fetches URL content +SKIP

See:

* [A tiny flexible data acquisition python function](https://medium.com/@thorwhalen1/a-tiny-flexible-data-acquisition-python-function-518289dcd1e6) and
* [gist](https://gist.github.com/thorwhalen/e8fe6c0454ab2109d4713f886b38bbda)

### scraped.tools.main()

Run the command-line interface of scraped.

Returns the exit code. `cw.dispatch` returns it rather than exiting, so
the console script (`sys.exit(main())`) and the `__main__` guard below
are what turn it into a process status.

### scraped.tools.scrape_multiple_sites(name_and_url, save_dir='.', \*, url_scrape_function=functools.partial(<function markdown_of_site>, depth=3))

Scrape multiple URLs and save the results to a directory.

### Args

- name_and_url: a dictionary mapping names to URLs
- save_dir: the directory to save the results to
- url_scrape_function: the function to use to scrape the URLs

### scraped.tools.url_to_bytes(uris=None, \*, store=<bound method Store._\_setitem_\_ of Files(rootdir='/home/runner/.config/scraped/data/Downloads', subpath='', pattern_for_field=None, max_levels=None, include_hidden=False, assert_rootdir_existence=False)>, save_condition=<function is_not_none>)

Downloads and stores content from a given set of URIs.

uri_to_content is a callable function that takes a URI and returns content. This is usually set to:

- a function that reads file content, like `open(filepath).read()`
- a function that fetches URL content, like `requests.get(url).content`

However, here, we demonstrate with a simple string operation (e.g., uppercasing strings) as a substitute
to show functionality.

Note that the uri_to_content function will usually be something giving you the
contents of a file or URL.

```pycon
>>> from pathlib import Path
>>> files_uri_to_content = lambda filepath: Path(filepath).read_text()
>>> urls_uri_to_content = lambda url: requests.get(url).content
```

Here, we use a simple `str.upper` to not have to deal with actual IO during tests:
Also, we’ll use a dict as a store, for test simplicity purposes.
Usually, though, you’ll want to use a directory or a MutableMapping as store,
or a function that stores content in a specific way.

```pycon
>>> store = {}
>>> uris = {'example1': 'hello', 'example2': 'world'}
>>> acquire_content(str.upper, uris, store)  # uri_to_content here is str.upper, to simulate content acquisition.
>>> store
{'example1': 'HELLO', 'example2': 'WORLD'}
```

Note that often you want to just fix the uri_to_content function and sometimes store.
The acquire_content acts as a function factory for your convenience. If you don’t
specify uris (but at least specify `uri_to_content`), you get a function that takes
uris as the first argument, and stores the content therefrom.

```pycon
>>> content_acquirer = acquire_content(str.upper, store=store)
>>> content_acquirer({'example3': 'foo', 'example4': 'bar'})
>>> store
{'example1': 'HELLO', 'example2': 'WORLD', 'example3': 'FOO', 'example4': 'BAR'}
```

# Examples that would be typical for uri_to_content:
# acquire_content(lambda filepath: open(filepath, ‘rb’).read(), uris, store)  # Reads file content +SKIP
# acquire_content(lambda url: requests.get(url).content, uris, store)  # Fetches URL content +SKIP

See:

* [A tiny flexible data acquisition python function](https://medium.com/@thorwhalen1/a-tiny-flexible-data-acquisition-python-function-518289dcd1e6) and
* [gist](https://gist.github.com/thorwhalen/e8fe6c0454ab2109d4713f886b38bbda)
