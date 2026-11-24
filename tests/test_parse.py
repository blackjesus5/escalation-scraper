from scraper.parse import html_to_markdown, extract_fields, bytes_to_markdown


def test_bytes_to_markdown_converts_html_bytes():
    data = b"<html><body><h1>Hi</h1><p>Doc body.</p></body></html>"
    md = bytes_to_markdown(data, "https://x.com/page.html")
    assert "Hi" in md
    assert "Doc body." in md


def test_html_to_markdown_strips_chrome():
    html = "<html><body><h1>Title</h1><p>Body text here.</p></body></html>"
    md = html_to_markdown(html)
    assert "Title" in md
    assert "Body text here." in md
    assert "<h1>" not in md


def test_extract_fields_with_css():
    html = '<div class="price">$9.99</div><div class="name">Widget</div>'
    fields = extract_fields(html, {"price": ".price", "name": ".name"})
    assert fields == {"price": "$9.99", "name": "Widget"}


def test_extract_fields_missing_selector_is_none():
    html = "<div class='price'>$9.99</div>"
    fields = extract_fields(html, {"price": ".price", "sku": ".sku"})
    assert fields["price"] == "$9.99"
    assert fields["sku"] is None


from scraper.parse import extract_embedded, embedded_to_markdown

NEXT_SHELL = ('<html><body><div id="__next"></div>'
              '<script id="__NEXT_DATA__" type="application/json">'
              '{"props":{"pageProps":{"title":"Hut list","huts":[{"name":"Konkordia"}]}}}'
              '</script></body></html>')


def test_extracts_next_data():
    data = extract_embedded(NEXT_SHELL)
    assert data["next_data"]["props"]["pageProps"]["huts"][0]["name"] == "Konkordia"


def test_extracts_nuxt_data():
    html = '<script type="application/json" id="__NUXT_DATA__">[{"state":1},"hello"]</script>'
    assert extract_embedded(html)["nuxt_data"] == [{"state": 1}, "hello"]


def test_extracts_initial_state():
    html = '<script>window.__INITIAL_STATE__ = {"items": [1, 2]}; window.x = 1;</script>'
    assert extract_embedded(html)["initial_state"] == {"items": [1, 2]}


def test_extracts_json_ld_list():
    html = ('<script type="application/ld+json">{"@type":"Organization","name":"A"}</script>'
            '<script type="application/ld+json">{"@type":"Product","name":"B"}</script>')
    assert [d["name"] for d in extract_embedded(html)["json_ld"]] == ["A", "B"]


def test_invalid_json_is_skipped():
    html = '<script id="__NEXT_DATA__" type="application/json">{not json</script>'
    assert extract_embedded(html) is None


def test_nothing_embedded_returns_none():
    assert extract_embedded("<html><body><p>plain</p></body></html>") is None


def test_embedded_to_markdown_fences_json():
    md = embedded_to_markdown({"next_data": {"a": 1}})
    assert md.startswith("# Embedded page data")
    assert '"a": 1' in md and "```json" in md
