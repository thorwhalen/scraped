"""The ``text_escape`` seam of :func:`scraped.html_markdown.html_to_markdown_str`, and the
line-start gaps a narrow escape (no ``escape_misc``) must not leave (thorwhalen/scraped#41).

The checks that matter parse the markdown back with a CommonMark parser and look at the
*structure*: text that merely displays ``<script>`` or ``[x](javascript:..)`` must come out
as text, never as raw html, a link, a heading, a list, a rule or a fenced block it did not
come with.
"""

import pytest

from scraped.html_markdown import html_to_markdown_str, narrow_text_escape

lxml = pytest.importorskip("lxml")
markdown_it = pytest.importorskip("markdown_it")

_PARSER = markdown_it.MarkdownIt("commonmark", {"html": True}).enable("table")
_LIVE = {"html_block", "html_inline", "link_open", "image", "heading_open", "hr"}


def convert(html, **kwargs):
    kwargs.setdefault("parser", "lxml")
    kwargs.setdefault("text_escape", narrow_text_escape)
    return html_to_markdown_str(html, **kwargs)


def structure(markdown):
    """The set of token types of the rendered markdown, inline ones included."""
    return {c.type for t in _PARSER.parse(markdown) for c in [t, *(t.children or [])]}


def test_the_narrow_escape_keeps_prose_and_escapes_what_markdown_acts_on():
    assert narrow_text_escape("a=b + c | e - f; 1.5") == "a=b + c | e - f; 1.5"
    assert narrow_text_escape("[x] <b> & `y` ~ \\z") == "\\[x\\] \\<b\\> \\& \\`y\\` \\~ \\\\z"


def test_the_default_is_unchanged():
    html = "<p>a=b [x] &lt;b&gt;</p>"
    assert html_to_markdown_str(html) == "a=b [x] <b>\n"
    assert convert(html) == "a=b \\[x\\] \\<b\\>\n"
    assert html_to_markdown_str(html, escape_misc=True) != convert(html)


def test_code_and_pre_text_stay_verbatim():
    out = convert("<p><code>a[1]&lt;b</code> <kbd>[x]</kbd></p><pre>x[0]\n&lt;y&gt;</pre>")
    assert "`a[1]<b`" in out and "`[x]`" in out and "x[0]\n<y>" in out and "\\" not in out


def test_text_escape_and_escape_misc_are_exclusive():
    with pytest.raises(ValueError, match="not both"):
        convert("<p>x</p>", escape_misc=True)


def test_it_needs_the_cleaning_passes_and_a_function_returning_text():
    with pytest.raises(ValueError, match="clean=True"):
        convert("<p>x</p>", clean=False)
    with pytest.raises(TypeError, match="str -> str"):
        convert("<p>x</p>", text_escape="no")
    with pytest.raises(TypeError, match="must return a str"):
        convert("<p>x</p>", text_escape=lambda text: None)


def test_html_to_markdown_takes_it_too():
    from scraped.util import html_to_markdown

    assert html_to_markdown("<p>[x]</p>", text_escape=narrow_text_escape).strip() == "\\[x\\]"


# Each case: html a hostile page could hold, and what its markdown must not contain.
HOSTILE = {
    # lxml closes <pre> at a list, table or definition: the escape works on the tree converted
    "pre-closed-by-list": "<pre><ul><li>&lt;img src=x onerror=alert(1)&gt;</li></ul></pre>",
    "pre-closed-by-table": "<pre><table><tr><td>&lt;script&gt;alert(1)&lt;/script&gt;</td></tr></table></pre>",
    "pre-closed-by-dl": "<pre><dl><dd>[x](javascript:alert(1))</dd></dl></pre>",
    # a ~~~ line opens a fence that swallows the next real fence's opening
    "tilde-fence": "<p>~~~</p><pre>~~~\n&lt;img src=x onerror=alert(1)&gt;\n[x](javascript:alert(1))\n</pre>",
    "backtick-fence": "<p>```js</p><pre>```\n&lt;img src=x onerror=alert(1)&gt;\n</pre>",
    # tags markdownify writes as bare text: the marker opens the line
    "bare-cite": "<p>x</p><cite>- item</cite>",
    "bare-header": "<header>1. step</header>",
    "bare-time": "<p>x</p><time>---</time>",
    "bare-aside": "<p>x</p><aside># Owned</aside>",
    "a-without-href": "<p>x</p><a># Owned</a>",
    # setext headings and table delimiter rows
    "setext-equals": "<p>Title<br>=</p>",
    "setext-dashes": "<p>Title<br>--</p>",
    "table-rows": "<p>| a | b |<br>|---|---|<br>| c | d |</p>",
    "table-no-pipes-at-ends": "<p>a | b<br>--|--<br>c | d</p>",
    # strings bs4 stores as subclasses (ruby text, template content, CDATA) are text too
    "ruby-text": "<ruby>a<rt>&lt;img src=x onerror=alert(1)&gt;</rt></ruby>",
    "template": "<template>&lt;img src=x onerror=alert(1)&gt; [a](http://evil)</template>",
    "cdata": "<p>a<![CDATA[<img src=x onerror=alert(1)>]]></p>",
    "rt-heading": "<ruby>a<rt>x\n# y</rt></ruby>",
    # the start of the document is the start of a line, and a ~~~ cannot be put together from pieces
    "root-tildes": "~~~<pre>~~~\n&lt;img src=x onerror=alert(1)&gt;\n</pre>",
    "root-list": "- x",
    "split-tildes": "<p>~<span>~~</span></p><pre>~~~\n&lt;img src=x onerror=alert(1)&gt;\n</pre>",
    "del-tildes": "<p>a</p><p><del>~x</del></p><pre>~~~\n&lt;img src=x onerror=alert(1)&gt;\n</pre>",
    "textarea-fence": "<textarea>x\n~~~\n</textarea><pre>~~~\n&lt;img src=x onerror=alert(1)&gt;\n</pre>",
    "textarea-heading": "<textarea>x\n# y\n- z</textarea>",
    "textarea-nbsp": "<p>a<textarea>b\n\xa0- x</textarea></p>",
    "video-no-source": "<video># x</video>",
    # tags whose content markdownify writes bare, and stray text in lists and tables
    "a-empty-href": '<p>x</p><a href=""># Owned</a>',
    "a-blank-href": '<p>x</p><a href=" ">~~~</a><pre>~~~\n&lt;img src=x onerror=alert(1)&gt;\n</pre>',
    "text-in-ul": "<ul>~~~<li>a</li></ul><pre>~~~\n&lt;img src=x onerror=alert(1)&gt;\n</pre>",
    "text-in-dl": "<dl>- x<dt>a</dt></dl>",
    "after-figcaption": "<figcaption>a</figcaption># x",
    "pipe-in-cell": "<table><tr><th>name</th><th>role</th></tr><tr><td>alice | admin</td><td>user</td></tr></table>",
    # `!` right before a link makes it an image: the renderer would fetch the link's address
    "bang-then-link": "<p>wow!<a href='http://a/'>x</a></p>",
    "bang-then-link-in-mark": "<p>a</p><mark>!<a href='http://a/'>``</a>#</mark>",
    # a cell outside a row opens no line of its own: it is a table cell
    "stray-cell-heading": "<table><td># x</td></table>",
    "stray-cell-list": "<td>- x</td>",
    "stray-header-cell": "<th># x</th>",
    "stray-cells-rule": "<td>a</td><td>b</td><br><td>---</td><td>---</td>",
    # a table with nothing around it runs on into the next line: a code span there becomes a row
    "cells-then-code": "<td>a</td><td>b</td><code>q|&lt;img src=x onerror=alert(1)&gt;</code>",
    "cells-then-kbd": "<div><td>a</td><td>b</td><kbd>|&lt;img src=x onerror=alert(1)&gt;</kbd></div>",
    "row-then-code": "<div><tr><td>a</td><td>b</td></tr><code>q|&lt;img src=x onerror=alert(1)&gt;</code></div>",
    "tbody-then-code": "<div><tbody><tr><td>a</td></tr></tbody><code>q|&lt;img src=x onerror=alert(1)&gt;</code></div>",
    "rule-cells-under-code": "<p>z</p><code>x|&lt;img src=x onerror=alert(1)&gt;</code><br><td>---</td><td>---</td>",
    # a pipe in a code span inside a cell splits the row in strict GFM
    "pipe-in-code-in-cell": "<table><tr><td><code>|&lt;img src=x onerror=alert(1)&gt;</code></td></tr></table>",
    # an inline code span is one line
    "code-two-brs": "<p><code>a<br><br>[x](javascript:alert(1))</code></p>",
    "code-div": "<code>a<div>[x](javascript:alert(1))</div></code>",
    "kbd-p": "<kbd>a<p>[x](javascript:alert(1))</p></kbd>",
}


@pytest.mark.parametrize("parser", ["lxml", "html.parser"])
@pytest.mark.parametrize("name", sorted(HOSTILE))
def test_hostile_pages_come_out_as_text(name, parser):
    out = convert(HOSTILE[name], parser=parser)
    kinds = structure(out)
    live = _LIVE - {"link_open"} if name.startswith("bang") else _LIVE  # (these pages do have a link)
    assert not kinds & live, (name, parser, out, kinds)
    if name in ("root-list", "textarea-heading", "textarea-nbsp", "video-no-source", "text-in-dl", "after-figcaption", "a-empty-href", "rt-heading"):
        assert not kinds & {"bullet_list_open", "ordered_list_open", "heading_open"}, (name, parser, out)
    if name == "pipe-in-cell":
        assert "alice \\| admin" in out
    if name.startswith("stray-"):
        assert not kinds & {"bullet_list_open", "ordered_list_open", "heading_open", "hr"}, (name, parser, out)
    if name == "pipe-in-code-in-cell":
        assert "`\\|<img" in out  # the pipe is escaped inside the code span: GFM reads it back as a pipe
    # no heading, rule or link made of what the page only displayed; fences and code spans
    # are allowed only where the page itself had a <pre> / <code>
    if name.startswith(("bare", "a-without", "setext", "table")):
        assert not kinds & {"bullet_list_open", "ordered_list_open", "table_open", "fence"}, (name, out)
    if name.startswith(("code", "kbd")):
        assert "javascript" in next(t.content for t in _PARSER.parse(out)[1].children if t.type == "code_inline")


def test_cells_in_pre_are_text_and_a_comment_between_cells_keeps_one_row():
    assert convert("<pre><td>a</td><td>b</td></pre>").strip() == "```\n a | b |\n```"
    # html.parser keeps the table inside the <pre>: it is text there, with no pipe escaped
    assert convert("<pre><table><tr><td>a|b</td></tr></table></pre>", parser="html.parser").count("\\") == 0
    one_row = convert("<table><tr><td>a</td> <!-- c --> <td>b</td></tr></table><p>x</p>")
    assert one_row.count("\n| a | b |") == 1 or "| a | b |" in one_row
    stray = convert("<td>a</td> <!-- c --> <td>b</td>")
    assert "| a | b |" in stray and stray.count("---") == 2  # one header row, two columns


def test_wrapping_stray_cells_is_linear():
    import time

    html = "<div>" + "<td>abc</td><!--c-->" * 20000 + "</div>"
    start = time.perf_counter()
    convert(html)
    assert time.perf_counter() - start < 20  # was 24 s with a per-cell extract (and quadratic)


@pytest.mark.parametrize("parser", ["lxml", "html.parser"])
@pytest.mark.parametrize(
    "html",
    [
        "<p>a</p><b>*</b>",  # the converter's own ** around a * is a rule
        "<p>a</p><em><i>*</i></em>",
        "<p>a</p><strong> * </strong>",
        "<p>a</p><b>_</b><i>_</i>",
    ],
)
def test_a_lone_marker_between_the_converters_own_markers_is_not_a_rule(html, parser):
    out = convert(html, parser=parser)
    assert "hr" not in structure(out), out


@pytest.mark.parametrize("parser", ["lxml", "html.parser"])
def test_text_before_a_heading_in_a_link_does_not_open_a_list_or_heading(parser):
    one = convert("<a href='http://a/'>- item<h2>T</h2></a>", parser=parser)
    assert "bullet_list_open" not in structure(one), one
    two = convert("<p>x</p><a href='http://a/'># y<h2>T</h2></a>", parser=parser)
    assert sum(t.type == "heading_open" for t in _PARSER.parse(two)) == 1, two  # the h2 only


def test_prose_with_dashes_and_pipes_is_not_over_escaped():
    out = convert("<p>a - b | c = d; x --y</p><p>- one</p>")
    assert out.splitlines()[0] == "a - b | c = d; x --y" and "\\- one" in out


def test_an_emphasis_only_text_is_escaped_once():
    # regression (scraped#49): the specials pass used to escape the backslash just written
    assert narrow_text_escape("*") == "\\*"
    assert narrow_text_escape("_") == "\\_"
    assert narrow_text_escape(" * _ ") == " \\* \\_ "


def test_a_lone_star_between_bold_runs_renders_without_a_stray_backslash():
    md = convert("<p><b>a</b>*<b>b</b></p>")
    assert "\\\\" not in md
    assert "*" in md
    assert "em" not in {c for c in structure(md)}


@pytest.mark.parametrize(
    "html",
    [
        "<p><b><i>Price*</i></b>s</p>",
        "<p>a<b><i>*Price</i></b></p>",
        "<p><b>Price*</b><span></span>s</p>",
        "<p><b>Price*</b><!-- c -->s</p>",
    ],
)
def test_a_letter_further_outside_the_marked_tag_keeps_the_bold(html):
    rendered = _PARSER.render(convert(html))
    assert "<strong>" in rendered and "**" not in rendered


@pytest.mark.parametrize(
    "html",
    [
        "<div>Intro<hr><b>* Note</b> text</div>",
        "<div><p>Intro</p><b><i>* Note</i></b> text</div>",
        "<div><p>Intro</p><i><b>* Note:</b> all</i> text</div>",
        "<div><b><i>Price*</i></b><p>Terms</p></div>",
        "<p>See<b><i> * Note</i></b> text</p>",
        "<p><b><i>Price* </i></b>s</p>",
        "<p><a href='u'><b>Price*</b></a>s</p>",
    ],
)
def test_what_is_not_adjacent_to_the_markers_does_not_stop_the_escape(html):
    markdown = convert(html)
    rendered = _PARSER.render(markdown)
    assert "<strong>" in rendered and "**" not in rendered
    assert "\\*" in markdown


@pytest.mark.parametrize(
    "html",
    [
        "<div><s><i>Price.*</i></s><span><code>s</code></span></div>",
        "<div><i>Price.*</i><span></span><s>s</s></div>",
        "<div><b><s>Price*</s></b><a href='u'>s</a></div>",
        "<div><b><i>Price*</i></b><code>s</code></div>",
        "<div><b><i>Price*</i></b><span><br>s</span></div>",
        "<div><b>Price*</b><span></span><span><a href='u'>s</a></span></div>",
    ],
)
def test_something_that_already_separates_keeps_the_escape(html):
    assert "\\*" in convert(html)


@pytest.mark.parametrize("parser", ["lxml", "html.parser"])
@pytest.mark.parametrize(
    "html",
    [
        "<div><p>Intro</p><b>*Note*</b><p>Terms</p></div>",
        "<div><b>Price*</b><p>Terms</p></div>",
        "<div><b>Price*</b><span><p>Terms</p></span></div>",
        "<p><!--x--><b>*Note*</b><!--x--></p>",
        "<p>a<b> *Note* </b>s</p>",
        "<p><b>Price* </b>s</p>",
        "<p><b> *Note* </b></p>",  # spaces on both sides: both runs are escaped
    ],
)
def test_a_block_a_comment_or_a_space_outside_does_not_stop_the_escape(html, parser):
    markdown = convert(html, parser=parser)
    rendered = _PARSER.render(markdown)
    assert "\\*" in markdown and "<strong>" in rendered and "**" not in rendered
    assert "<em>" not in rendered  # the page's stars stay stars


@pytest.mark.parametrize(
    "html, kwargs",
    [
        ("<p><u><b>Price*</b></u>s</p>", {}),
        ("<p><ins><b>Price*</b></ins>s</p>", {}),
        ("<p><mark><i><b>Price*</b></i></mark>s</p>", {}),
        ("<p><a name='k'><b>Price*</b></a>s</p>", {}),
        ("<p><a href='u'><b>Price*</b></a>s</p>", {"include_links": False}),
        ("<p>a<u><b>*Price</b></u></p>", {}),
        ("<p><u><b>Price*</b></u><mark>s</mark></p>", {}),
        ("<p><!--x--><b>Price*</b><!--x-->s</p>", {}),
        ("<p><b>Price*\xa0</b>s</p>", {}),  # the converter drops it: no space is written
    ],
)
def test_a_letter_beyond_tags_written_bare_keeps_the_bold(html, kwargs):
    rendered = _PARSER.render(convert(html, **kwargs))
    assert "<strong>" in rendered and "**Price" not in rendered
