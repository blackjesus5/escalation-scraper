"""Make an artifact HTML page work offline as a standalone file:
- inline its Google Fonts (latin subset, woff2) as base64 @font-face rules
- add the document shell the claude.ai viewer normally provides
  (doctype, charset, viewport, body margin reset, [hidden] rule)
Usage: python3 -I make_offline.py <in.html> <out.html> <font-cache-dir>"""
import base64
import re
import sys
import urllib.request
from pathlib import Path

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")  # makes Google serve woff2

src, dst, cache = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
cache.mkdir(parents=True, exist_ok=True)
html = src.read_text(encoding="utf-8")


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


css_url = re.search(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/css2[^"]+)">', html).group(1)
css = get(css_url.replace("&amp;", "&")).decode()

# Keep only the latin blocks (each @font-face is preceded by a /* subset */ comment).
faces = []
for subset, block in re.findall(r"/\* ([\w-]+) \*/\s*(@font-face\s*{[^}]+})", css):
    if subset != "latin":
        continue
    url = re.search(r"url\((https://[^)]+\.woff2)\)", block).group(1)
    f = cache / url.rsplit("/", 1)[1]
    if not f.exists():
        f.write_bytes(get(url))
    data = base64.b64encode(f.read_bytes()).decode()
    faces.append(block.replace(url, f"data:font/woff2;base64,{data}"))
if not faces:
    sys.exit("no latin font faces found")

# Drop the font <link> and preconnect tags; inject fonts + shell styles into the page's first <style>.
html = re.sub(r'<link rel="preconnect"[^>]*>\n?', "", html)
html = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>\n?', "", html)
shell_css = ("/* offline copy: fonts embedded; shell normally supplied by the claude.ai viewer */\n"
             + "\n".join(faces)
             + "\nhtml { -webkit-text-size-adjust: 100%; }\nbody { margin: 0; }\n"
               "img { max-width: 100%; }\n[hidden] { display: none !important; }\n")
html = html.replace("<style>", "<style>\n" + shell_css, 1)

title_end = html.index("</title>") + len("</title>")
head_part, body_part = html[:title_end], html[title_end:]
# Everything up to the first </style> belongs in <head>; the rest is body content.
style_end = body_part.index("</style>") + len("</style>")
head_extra, body = body_part[:style_end], body_part[style_end:]
doc = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
       '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
       + head_part.strip() + "\n" + head_extra.strip() + "\n</head>\n<body>\n"
       + body.strip() + "\n</body>\n</html>\n")
dst.write_text(doc, encoding="utf-8")
print(f"{dst.name}: {len(faces)} font faces, {len(doc) // 1024} KB")
