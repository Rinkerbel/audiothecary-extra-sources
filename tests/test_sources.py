"""Tests for the sources, with made-up books and answers. They never ask the real sites."""

from pathlib import Path

import pytest

from conftest import ROOT
from converter.audio.engine import Book
from converter.online import lookup, source_files
from converter.online.lookup import LookupFailed, Search
from sources import sevenseas, yenpress

PLACE = "https://raw.githubusercontent.com/Rinkerbel/audiothecary-extra-sources/main/"


def make_book(name="x.m4b", duration=664 * 60, **tags):
    book = Book(Path(name), duration=duration)
    for tag, text in tags.items():
        book.set(tag, text)
    return book


def test_every_source():
    files, problems = sorted(ROOT.glob("*.py")), {}
    source_files.load(ROOT, problems=problems)
    assert files and not problems
    for file in files:
        found = source_files.about(file.read_bytes())
        assert found.update_url == PLACE + file.name and found.name and found.about and found.needs <= lookup.INTERFACE
        assert f"[{file.name}]({file.name})" in (ROOT / "README.md").read_text("utf-8")


YEN_PAGE = """<a href="/genres?genre=horror" class="filter-item">Horror</a>
<p class="paragraph">Author: <span>Isuna &amp; Co</span></p><p>Read by: <span>J. Tatum</span></p>
<p>Author: <span>Isuna &amp; Co</span></p><p>Translated by: <span>Nobody</span></p>
<a href="/genres?category=x&genre=comedy" class="white-label">Comedy</a>
<a href="/genres?category=x&genre=drama" class="white-label"> Drama </a>
<img src="PICTURES/imgs/978.jpg?w=100&amp;s=a"><img data-src="PICTURES/imgs/978.jpg?w=408&amp;s=b">
<div><span class="type">Series</span> <p class="info">Spice and Wolf (audio)</p></div>
<div><span class="type">Release Date</span> <p class="info">Mar 15, 2022</p></div>
<div><span class="type">Imprint</span> <p class="info">Yen Audio</p></div>"""


def test_yen_press(server):
    source, key = yenpress.source, "search-" + "a1" * 12
    book = {name: {"raw": text} for name, text in {
        "title": "Spice and Wolf, Vol. 1", "isbn": "978", "url": "/titles/978-x", "image": "",
        "description": "One\nline.\n\nTwo."}.items()}
    server.answers = [(200, {}, f'<x key="{key}">'.encode()), (200, {}, {"results": [book]}),
                      (200, {}, YEN_PAGE.replace("PICTURES", yenpress.PICTURES).encode())]
    [found] = lookup.search(source, Search("title", "Spice"), "")
    assert server.asked[1][2]["Authorization"] == "Bearer " + key
    assert server.sent[0]["query"] == "Spice" and "books-audio" in str(server.sent[0]["filters"])
    found = lookup.details(source, found)
    assert server.asked[2][0] == "/titles/978-x"
    assert found.values == {
        "title": "Spice and Wolf, Vol. 1", "part": "1", "ISBN": "978",
        "DESCRIPTION": "One line.\n\nTwo.", "author": "Isuna & Co", "narrator": "J. Tatum",
        "series": "Spice and Wolf", "GENRE": "Comedy; Drama", "DATE": "2022-03-15",
        "PUBLISHER": "Yen Audio"}
    assert found.cover.endswith("w=408&s=b")
    assert "no chapter titles" in lookup.chapters(source, found, make_book()).note


def test_yen_press_without_its_key(server):
    server.answers = [(200, {}, b"<html>")]
    with pytest.raises(LookupFailed, match="has changed"):
        lookup.search(yenpress.source, Search("title", "Spice"), "")


SEVEN_PAGE = """<div id="volume-cover"> <img src="https://x.test/c.jpg" title="x"></div>
<div id="volume-meta"> <b>Series: </b><span><a href="/s/">Some Tale (Light Novel)</a></span>
<span class="creator"><a href="/a">Hitoma I.</a></span><span class="creator"><a>Artist</a></span>
<p><b>Release Date:</b> December 3, 2026</p><p><b>Length:</b> 4 hrs 4 mins</p>
<p><strong>Narrated by:</strong> A. Reader<br /> <strong>Produced by:</strong> JM</p>
<div id="single-book-retailers"><a href="https://www.audible.com/pd/Some-Tale/B0HMW1YZFJ">"""


def catalogue(server, *names):
    """The answer of Seven Seas with the list of its audiobooks."""
    return 200, {}, [{"id": number, "link": f"{server.address}/audio_books/{number}/", "title": {"rendered": name},
                      "content": {"rendered": f"<p>About {name}</p>"}} for number, name in enumerate(names)]


def test_seven_seas(server):
    source = sevenseas.source
    pictures = [{"post": 0, "source_url": f"{server.address}/x/{name}"} for name in (
        "retailer-kobo.jpg", "some_tale_ab_12.jpg", "some_tale_ab_13_450x450.jpg")]
    server.answers = [catalogue(server, "Some Tale (Audiobook) Vol. 13"), (200, {}, pictures + [None]),
                      (200, {}, SEVEN_PAGE.encode())]
    [found] = lookup.search(source, Search("title", "Some Tale, Vol. 13"), "")
    assert server.asked[0][1] == {"per_page": ["100"], "page": ["1"], "orderby": ["title"],
                                  "order": ["asc"], "_fields": ["id,link,title,content"]}
    assert server.asked[1][1]["parent"] == ["0"]
    assert found.cover.endswith("/x/some_tale_ab_13_450x450.jpg")       # already in the list of results
    found = lookup.details(source, found)
    assert (found.minutes, found.cover) == (244, "https://x.test/c.jpg")
    assert found.values == {
        "title": "Some Tale Vol. 13", "part": "13", "author": "Hitoma I.",
        "narrator": "A. Reader", "series": "Some Tale", "DATE": "2026-12-03",
        "PUBLISHER": "Seven Seas Siren",
        "DESCRIPTION": "About Some Tale (Audiobook) Vol. 13"}


def test_the_list_of_seven_seas(server):
    """Spelling, zeros and the order of the words do not matter, and the right volume is on top."""
    names = [f"Some Tale: {kind} Return (Audiobook) Vol. {n}" for kind in ("Redundant", "Jobless")
             for n in range(60, 0, -1)]
    names += [f"Other Book {n}" for n in range(79)] + ["86 (Audiobook) Vol. 1"]
    server.answers = [catalogue(server, *names[:100]), catalogue(server, *names[100:]),
                      (400, {}, {})]         # there is nothing after exactly 200

    def first(title, **tags):
        way, results = lookup.find(sevenseas.source, make_book(title=title, **tags), "")
        return results[0].values["title"] if results else None
    assert first("Some Tale: Jobless Return, Vol. 01", part="01", series="Some Tale") == (
        "Some Tale: Jobless Return Vol. 1")
    assert len(server.asked) == 3
    assert first("Some Tale: Jobless Return, Vol. 10") == "Some Tale: Jobless Return Vol. 10"
    assert first("Some Tale: Redundant Return 2", part="2") == "Some Tale: Redundant Return Vol. 2"
    assert first("Some Tale - Jobles Return", part="7") == "Some Tale: Jobless Return Vol. 7"
    assert first("86, Vol. 1") == "86 Vol. 1"
    # What somebody typed, also if it is only a part.
    typed = lookup.search(sevenseas.source, lookup.typed("jobl", sevenseas.source), "", make_book())
    assert len(typed) == 60 and all("Jobless" in result.values["title"] for result in typed)
    assert len(server.asked) == 3           # the list is kept


def test_seven_seas_without_the_list(server, monkeypatch):
    monkeypatch.setattr(lookup, "TRIES", 1)
    book = make_book(title="New Tale: Return, Vol. 01")
    server.answers = [catalogue(server, "Other Book"), catalogue(server),
                      catalogue(server, "New Tale: Return (Audiobook) Vol. 1")]
    way, [found] = lookup.find(sevenseas.source, book, "")
    assert found.values["title"] == "New Tale: Return Vol. 1"
    assert [asked[1].get("search") for asked in server.asked] == [
        None, ["New Tale Return Vol. 1"], ["New Tale Return"]]
    words = lambda text: list(sevenseas.source._words(Search("", text)))
    assert words("I, Robot: Tale 010 Vol. 1.5") == ["Robot Tale 10 Vol. 1.5", "Robot Tale 010"]


NEWER_PAGE = """<link rel="canonical" href="{0}/audio_books/x/"><h2 class="topper">Book<span
id="colon">:</span> Some Tale (Audiobook) Vol. 1</h2><div id="volume-cover"> <img
 src="Some%20Tale_files/cover-site.jpg" title="x"><br></div><div id="volume-meta"> <b>Series: </b><span><a
href="{0}/series/x/">Some Tale (Light Novel)</a></span><p><b>Story &amp; Art by:</b> <span
class="creator"><a href="{0}/c/">An Author</a></span></p><p><b>Release Date:</b> September 28, 2023</p>
<p><b>Length:</b> 7 hrs 18 min</p><p><b>Narrated by</b>: Some Reader<br> <b>Produced by</b>: A Studio</p>
<p style="text-align: center">▪ ▪ ▪ ▪</p><p><strong>First of all.</strong></p><p> </p><p>Then more.</p>
<audio src="Some%20Tale_files/9781470337582_some-sample_tY6k.mp3"></audio><a
href="{0}/uploads/9781470337581_x.mp3">x</a></div><div id="single-book-retailers"><a
href="https://www.amazon.com/Other/dp/B000000001/"><img src="a.png" alt="Kindle"></a> <a
href="https://www.amazon.com/Some-Tale/dp/B0CJWVFVHX/" target="_new"><img src="r.png" alt="Audible"></a></div>"""


def test_newer_pages_of_seven_seas(server, tmp_path):
    path, folder = tmp_path / "Some Tale.htm", tmp_path / "Some Tale_files"
    page = NEWER_PAGE.replace("{0}", server.address)
    path.write_text(page, encoding="utf-8")
    folder.mkdir()
    (folder / "cover-site.jpg").write_bytes(b"picture")
    found = lookup.saved_page(sevenseas.source, path.read_bytes(), path)
    assert found.values == {
        "title": "Some Tale Vol. 1", "part": "1", "author": "An Author", "narrator": "Some Reader",
        "series": "Some Tale", "DATE": "2023-09-28", "PUBLISHER": "Seven Seas Siren",
        "DESCRIPTION": "First of all.\n\nThen more."}      # the link of Audible goes to Amazon
    assert found.minutes == 438 and lookup.download_cover(sevenseas.source, found) == b"picture"
    assert server.asked == []
    # Only a picture that belongs to the page.
    (tmp_path / "secret.jpg").write_bytes(b"other")
    (folder / "text.txt").write_bytes(b"other")
    for name in ("missing_files/cover.jpg", "Some%20Tale_files/../secret.jpg", "secret.jpg",
                 "../secret.jpg", "Some%20Tale_files/text.txt", "/secret.jpg", "C:/secret.jpg"):
        data = page.replace("Some%20Tale_files/cover-site.jpg", name).encode()
        assert lookup.saved_page(sevenseas.source, data, path).cover == ""
    assert lookup.saved_page(sevenseas.source, path.read_bytes()).cover == ""


FACTS_OF_SEVEN = """<div id="volume-meta"> <b>Series: </b><a href="/s/">Some Tale (Light Novel)</a><p><b>Story & Art by:</b> <span
class="creator"><a>A</a></span></p><div style="display:none;">artist? NULL</div> </br><p><b>Release Date:</b> May 1, 2024</p>
<p><b>Length:</b> 3 hrs 56 mins</p><p><b>Narrated by</b>: R<br /> <b>Produced by</b>: JM</p>"""
SQUARES = '<p style="text-align: center;">&#9642; &#9642; &#9642;</p>'
LISTED = "Come back!\n\nIt has:\n\n\u2022 32 stories\n\u2022 A gallery\n\nEnjoy."


@pytest.mark.parametrize("html, text", [
    # Only the last paragraph is marked as one of the editor of the site, and the list is no paragraph at all.
    ("<p>Come back!</p><p>It <em>has</em>:</p><ul><li>32 stories</li><li>A gallery</li></ul>"
     '<p class="wp-block-paragraph">Enjoy.</p><p class="wp-block-paragraph"></p>', LISTED),
    ('<p class="wp-block-paragraph">Come\nback!</p>\n<p class="wp-block-paragraph">It has:</p>\n\n<ul class="wp-block-list">\n'
     '<li>32 stories</li>\n\n<li>A gallery</li>\n</ul><p>Enjoy.</p>', LISTED),
    # No paragraphs at all.
    ("\n\n<strong>UNREST</strong>\n\n \n\nThe dust has settled&#8217;s end.\n", "UNREST\n\nThe dust has settled\u2019s end."),
    (" <strong>UNREST</strong> The dust.", "UNREST The dust."),
    ("<h5>Head</h5><div>Never</div>", "Head"), ("", "")])
def test_descriptions_of_seven_seas(html, text):
    end = ' <audio><a href="x.mp3">x.mp3</a></audio><div style="clear: both;"></div>'
    for squares in (SQUARES, ""):
        assert sevenseas._description(FACTS_OF_SEVEN + squares + html + end) == text
    if "<div>" not in html:
        assert sevenseas._text(html) == text        # as the list of all books has it


def test_the_key_of_yen_press_is_not_kept(server, tmp_path, monkeypatch):
    monkeypatch.setattr(lookup.Kept, "folder", tmp_path / "cache")
    server.answers = [(200, {}, b"<p>search-abcdefghij0123456789xyz</p>")]
    lookup.Web(yenpress.source).page(server.address + "/y")
    assert [b"search-" in p.read_bytes() for p in lookup.Kept.files()] == [False]


def test_what_is_a_page_of_seven_seas():
    assert sevenseas.source.is_page('<div id="volume-meta">') and not sevenseas.source.is_page("<p>Are you there?</p>")
