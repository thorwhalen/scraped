"""A real crawl, of a small site served by this computer."""

import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from scraped import download_site, markdown_of_site, util
from scraped.tools import scrape_multiple_sites

PAGES = {
    "/": "<html><body><h1>Home</h1><a href='/more.html'>More</a></body></html>",
    "/more.html": "<html><body><p>The other page</p></body></html>",
}


class _Site(BaseHTTPRequestHandler):
    def do_GET(self):
        page = PAGES.get(self.path)
        self.send_response(200 if page else 403)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write((page or "<p>No</p>").encode())

    def log_message(self, *args):
        pass


@pytest.fixture
def site():
    with ThreadingHTTPServer(("127.0.0.1", 0), _Site) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{server.server_port}"
        server.shutdown()


@pytest.fixture
def temporary_folders(tmp_path, monkeypatch):
    folder = tmp_path / "temporary"
    folder.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    return lambda: list(folder.glob("scraped_*"))


def test_the_pages_of_a_site_become_markdown(site, temporary_folders, tmp_path):
    markdown = markdown_of_site(f"{site}/")
    assert "# Home" in markdown and "The other page" in markdown
    assert temporary_folders() == []
    saved = tmp_path / "site.md"
    assert markdown_of_site(f"{site}/", depth=0, save_filepath=str(saved)) == str(saved)
    assert "# Home" in saved.read_text()


def test_a_site_that_refuses_is_an_error(site, temporary_folders, tmp_path):
    with pytest.raises(RuntimeError, match="No page of .*403 x 1"):
        markdown_of_site(f"{site}/refused")
    assert temporary_folders() == []
    old = tmp_path / "pages"
    old.mkdir()
    (old / "old.html").write_text(PAGES["/"])
    with pytest.raises(RuntimeError, match="403"):
        markdown_of_site(f"{site}/refused", dir_to_save_page_slurps=str(old))


def test_a_site_that_is_down_is_an_error(tmp_path):
    with ThreadingHTTPServer(("127.0.0.1", 0), _Site) as server:
        port = server.server_port
    with pytest.raises(RuntimeError, match="No page of .*ConnectionRefusedError x"):
        download_site(f"http://127.0.0.1:{port}/", rootdir=str(tmp_path))


def test_an_address_without_a_scheme_is_an_error(tmp_path):
    with pytest.raises(RuntimeError, match=r"No page of example.com was saved \(ValueError x 1\)"):
        download_site("example.com", rootdir=str(tmp_path))


def test_names_are_valid_on_windows(monkeypatch):
    url = "http://localhost:80/a?b=1"
    monkeypatch.setattr(util, "_ON_WINDOWS", False)
    assert util.url_to_filename(url) == "localhost:80__a?b=1"
    monkeypatch.setattr(util, "_ON_WINDOWS", True)
    assert util.url_to_filename(url) == "localhost_80__a_b=1"
    folder = "C:/pages"
    path = util.url_to_localpath(url, folder)
    assert path.startswith(folder) and not set(path.removeprefix(folder)) & set(':?')


def _exit(url):
    import os

    os._exit(3)


def test_a_crawl_that_stops_is_an_error(site, tmp_path):
    with pytest.raises(RuntimeError, match="exit code 3"):
        download_site(f"{site}/", rootdir=str(tmp_path), filter_urls=_exit)


def test_one_site_that_is_down_does_not_stop_the_others(site, tmp_path):
    sites = {"down": f"{site}/refused", "up": f"{site}/"}
    assert scrape_multiple_sites(sites, str(tmp_path)) == {"down": sites["down"]}
    assert sorted(p.name for p in Path(tmp_path).glob("*.md")) == ["up.md"]
