"""A saved browser session is reused on the hosts its cookies belong to.

Every state file here is invented and written to `tmp_path`; the redirect tests talk
to local servers only.
"""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from scraped.acquire import Request, UrllibTransport, storage_state_headers


@pytest.fixture
def cookies_for(tmp_path):
    """The names of the cookies sent to a host, from a state holding `cookies`."""

    def names(cookies, url_host):
        path = tmp_path / "state.json"
        path.write_text(json.dumps({"cookies": cookies}))
        header = storage_state_headers(path, url_host=url_host).get("Cookie", "")
        return [pair.split("=")[0] for pair in header.split("; ") if pair]

    return names


def _cookie(name="sid", **attributes):
    return {"name": name, "value": "v", **attributes}


@pytest.mark.parametrize(
    "domain,url_host",
    [
        (".example.com", "example.com"),
        (".example.com", "www.example.com"),
        (".example.com", "a.b.example.com"),
        ("example.com", "example.com"),
        ("www.example.com", "www.example.com"),
        (".Example.COM", "www.example.com"),
        (".example.com", "WWW.Example.Com"),
        (".example.com", "www.example.com."),
        (".example.com.", "www.example.com"),
        ("127.0.0.1", "127.0.0.1"),
        ("localhost", "localhost"),
        ("[::1]", "[::1]"),
        ("[::1]", "::1"),
    ],
)
def test_cookie_goes_to_its_own_domain(cookies_for, domain, url_host):
    assert cookies_for([_cookie(domain=domain)], url_host) == ["sid"]


@pytest.mark.parametrize(
    "domain,url_host",
    [
        (".example.com", "notexample.com"),  # a dot must come before the domain
        ("example.com", "notexample.com"),
        (".www.example.com", "example.com"),  # never up to the parent
        (".example.com", "example.com.other.org"),
        ("example.com", "www.example.com"),  # no leading dot: that host only
        ("..example.com", "www.example.com"),
        ("", "example.com"),
        (".", "example.com"),
        (None, "example.com"),
        (".0.0.1", "127.0.0.1"),  # an address has no subdomains
    ],
)
def test_cookie_goes_nowhere_else(cookies_for, domain, url_host):
    assert cookies_for([_cookie(domain=domain)], url_host) == []


def test_cookie_without_a_domain_goes_nowhere(cookies_for):
    cookies = [_cookie("a"), _cookie("b", domain=""), _cookie("c", domain=".x.com")]
    assert cookies_for(cookies, "x.com") == ["c"]


def test_each_cookie_of_a_header_keeps_its_own_value(tmp_path):
    cookies = [
        {"name": "sid", "value": "abc", "domain": ".x.com"},
        {"name": "lang", "value": "fr", "domain": "x.com"},
    ]
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"cookies": cookies}))
    assert storage_state_headers(path, url_host="x.com") == {"Cookie": "sid=abc; lang=fr"}


@pytest.mark.parametrize(
    "url_host",
    [
        None,  # what urlsplit("www.example.com").hostname gives
        "",
        ".",
        "https://www.example.com",
        "https://other.org/.example.com",
        "www.example.com/path",
        "www.example.com:8080",
        "user@www.example.com",
        "other.org\\.example.com",
        "other.org\n.example.com",
        "bücher.example.com",
    ],
)
def test_url_host_must_be_a_host_name(cookies_for, url_host):
    with pytest.raises(ValueError, match="host name"):
        cookies_for([_cookie(domain=".example.com")], url_host)


def test_expired_cookies_are_left_out(cookies_for):
    now = time.time()
    cookies = [
        _cookie("session", domain="x.com", expires=-1),
        _cookie("undated", domain="x.com"),
        _cookie("null", domain="x.com", expires=None),
        _cookie("later", domain="x.com", expires=now + 3600),
        _cookie("past", domain="x.com", expires=now - 3600),
        _cookie("epoch", domain="x.com", expires=0),
    ]
    assert cookies_for(cookies, "x.com") == ["session", "undated", "null", "later"]


def test_secure_and_path_do_not_filter(cookies_for):
    """Only the host is known here, so these two are the caller's to respect."""
    cookies = [
        _cookie("a", domain="x.com", secure=True, path="/"),
        _cookie("b", domain="x.com", secure=False, path="/account"),
    ]
    assert cookies_for(cookies, "x.com") == ["a", "b"]


@pytest.fixture
def redirecting_server():
    """Two local servers; the first redirects to whatever `target` is set to."""
    received = []

    class Final(BaseHTTPRequestHandler):
        def do_GET(self):
            received.append({k.lower(): v for k, v in self.headers.items()})
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, *args):
            pass

    class First(Final):
        def do_GET(self):
            if self.path == "/end":
                return super().do_GET()
            self.send_response(302)
            self.send_header("Location", first.target)
            self.end_headers()

    first, final = (HTTPServer(("127.0.0.1", 0), h) for h in (First, Final))
    first.received = received
    first.elsewhere = f"http://localhost:{final.server_port}/"
    first.url = f"http://127.0.0.1:{first.server_port}/"
    for server in (first, final):
        threading.Thread(target=server.serve_forever, daemon=True).start()
    yield first
    for server in (first, final):
        server.shutdown()
        server.server_close()


CREDENTIALS = {"Cookie": "demo=1", "authorization": "Basic demo", "X-Plain": "kept"}


def test_credentials_stay_on_the_host_they_were_sent_to(redirecting_server):
    redirecting_server.target = redirecting_server.elsewhere
    result = UrllibTransport().send(
        Request(redirecting_server.url, headers=CREDENTIALS), timeout=5
    )
    (headers,) = redirecting_server.received
    assert result.status == 200 and result.final_url == redirecting_server.elsewhere
    assert "cookie" not in headers and "authorization" not in headers
    assert headers["x-plain"] == "kept"


def test_credentials_need_a_redirect_to_a_plain_host_and_port():
    """The next request is the one urllib itself builds, from the address it is given."""
    import urllib.request

    from scraped.acquire.fetchers.http import _CredentialScopedRedirects

    first = urllib.request.Request("http://127.0.0.1:81/", headers=CREDENTIALS)
    first.add_header("Proxy-Authorization", "Basic demo")

    def headers_after(location):
        next_ = _CredentialScopedRedirects().redirect_request(
            first, None, 302, "Found", {}, location
        )
        return {name.lower() for name, _ in next_.header_items()}

    assert headers_after("http://127.0.0.1:81/b") == {
        "cookie",
        "authorization",
        "x-plain",
    }
    for location in ("http://::1%25@127.0.0.1:81/", "http://u:p@127.0.0.1:81/"):
        assert headers_after(location) == {"x-plain"}


def test_the_transport_can_be_copied_and_pickled():
    import copy
    import pickle

    for transport in (
        copy.deepcopy(UrllibTransport()),
        pickle.loads(pickle.dumps(UrllibTransport())),
    ):
        assert transport.name == "urllib"


def test_credentials_follow_a_redirect_on_the_same_host(redirecting_server):
    redirecting_server.target = "/end"
    UrllibTransport().send(
        Request(redirecting_server.url, headers=CREDENTIALS), timeout=5
    )
    (headers,) = redirecting_server.received
    assert headers["cookie"] == "demo=1" and headers["authorization"] == "Basic demo"


@pytest.mark.parametrize(
    "old,new,kept",
    [
        ("https://x.com/a", "https://x.com/b", True),
        ("https://x.com/a", "https://X.com:443/b", True),
        ("http://x.com/a", "https://x.com/a", True),  # the usual upgrade
        ("https://x.com/a", "http://x.com/a", False),
        ("https://x.com/a", "https://www.x.com/a", False),
        ("https://x.com/a", "https://x.com:8443/a", False),
        ("http://x.com:8080/a", "https://x.com/a", False),
        ("https://x.com/a", "https://user@x.com/a", False),
        ("https://x.com/a", "https://x%2ecom/a", True),  # the same name, escaped
        ("http://x.com:8080/a", "https://x.com:8080/a", False),
        ("http://[::1]/a", "http://[::1]:80/b", True),
        ("http://[::1]/a", "https://[::1]/a", True),
        ("http://[fe80::1%25en0]/a", "http://[fe80::1%25en0]/b", True),
    ],
)
def test_which_redirects_keep_credentials(old, new, kept):
    from scraped.acquire.fetchers.http import _may_keep_credentials

    assert _may_keep_credentials(old, new) is kept


@pytest.mark.parametrize(
    "old,new",
    [
        ("http://x.com/a", "http://[x.com].other.org/a"),
        ("http://x.com/a", "http://other.org[x.com]/a"),
        ("http://[::1]/a", "http://[::1].other.org/a"),
    ],
)
def test_text_around_a_bracketed_host_is_part_of_the_host(old, new):
    from scraped.acquire.fetchers.http import _may_keep_credentials

    try:
        kept = _may_keep_credentials(old, new)
    except ValueError:  # recent Pythons refuse such an address, so nothing is sent
        return
    assert kept is False
