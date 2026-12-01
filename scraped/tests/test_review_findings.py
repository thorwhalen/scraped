"""Failing tests for the review, at scraped's level (scraped/tests/test_text_escape.py)."""
import time
import pytest
from scraped.html_markdown import html_to_markdown_str, narrow_text_escape

LIVE = ("<script", "<img", 'href="javascript')  # (the word onerror shown inside a code span is text)


def _md(html, parser):
    return html_to_markdown_str(html, parser=parser, text_escape=narrow_text_escape)


def _shown(md):
    mdit = pytest.importorskip("markdown_it").MarkdownIt("commonmark", {"html": True}).enable("table")
    markdown = pytest.importorskip("markdown")
    return [mdit.render(md), markdown.markdown(md, extensions=["fenced_code", "tables"])]


@pytest.mark.parametrize("parser", ["html.parser", "lxml"])
@pytest.mark.parametrize("html", [
    "<b><pre>&lt;script&gt;alert(1)&lt;/script&gt;</pre></b>",                       # chomp glues ** to the fence
    "<a href='http://a/'><pre>&lt;script&gt;alert(1)&lt;/script&gt;</pre></a>",
    "<p><s><s>x</s></s></p><pre>~~~~\n&lt;script&gt;alert(1)&lt;/script&gt;\n</pre>",  # ~~~~ opens a fence
    "<p><code>a</code><code>`&lt;img src=x onerror=alert(1)&gt;`</code></p>",          # ` + `` = ```
    "<a href=\"http://a/'\" title=\"' ) [z](javascript:alert(1)) '\">t</a>",           # python-markdown reads ' as a title quote
])
def test_markup_the_converter_writes_cannot_free_page_text(html, parser):
    md = _md(html, parser)
    for shown in _shown(md):
        assert not any(p in shown.replace("&lt;", "") for p in LIVE), (md, shown)


@pytest.mark.parametrize("shape", [
    lambda n: "<p>" + "[<br>" * n + "</p>",
    lambda n: "<div>" + "<div><div><p>x</p></div></div>" * n + "</div>",
    lambda n: "<ul><li>a</li></ul>text" * n,
])
def test_many_siblings_convert_in_linear_time(shape):
    """Four times the page must cost about four times, not sixteen (quadratic): a ratio, so a slow runner cannot fail it."""

    def seconds(n):
        best = None
        for _ in range(2):
            html = shape(n)
            t = time.perf_counter()
            _md(html, "lxml")
            took = time.perf_counter() - t
            best = took if best is None else min(best, took)
        return best

    small, large = seconds(4000), seconds(16000)
    assert large < 9 * max(small, 0.05), (small, large)  # linear ~4x, quadratic ~16x
