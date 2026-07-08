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
