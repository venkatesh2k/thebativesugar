"""Check built pages, local links, structured data and sitemap consistency."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re
import xml.etree.ElementTree as ET

DIST = Path(__file__).resolve().parents[1] / "dist"
rules = {unquote(line.split()[0]): line.split()[1:] for line in (DIST / "_redirects").read_text().splitlines()}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.canonicals = []
        self.schemas = []
        self.headings = 0
        self.in_schema = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h1":
            self.headings += 1
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href"))
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.in_schema = True
            self.schemas.append("")
        for key in ("href", "src", "poster", "data-src"):
            if attrs.get(key):
                self.links.append(attrs[key])
        if attrs.get("srcset"):
            self.links.extend(part.strip().split()[0] for part in attrs["srcset"].split(",") if part.strip())

    def handle_data(self, data):
        if self.in_schema:
            self.schemas[-1] += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_schema = False

errors = []
for endpoint in ("/llm.txt", "/llms.txt", "/llm-full.txt", "/llms-full.txt",
                 "/.well-known/llm.txt", "/.well-known/llms.txt"):
    if rules.get(endpoint) != ["/404.html", "404!"]:
        errors.append(f"{endpoint}: missing forced 404 rule")
    if (DIST / endpoint.lstrip("/")).exists():
        errors.append(f"{endpoint}: unexpected published file")
for route, (target, status) in rules.items():
    if status != "200":
        continue
    file = DIST / target.lstrip("/")
    if not file.is_file():
        errors.append(f"{route}: missing {file}")
        continue
    content = file.read_text()
    page = Page()
    page.feed(content)
    if page.headings != 1:
        errors.append(f"{route}: {page.headings} h1 headings")
    if len(page.canonicals) != 1:
        errors.append(f"{route}: expected one canonical")
    for schema in page.schemas:
        try:
            json.loads(schema)
        except ValueError as error:
            errors.append(f"{route}: invalid JSON-LD: {error}")
    for link in page.links:
        parsed = urlsplit(link)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        path = unquote(parsed.path)
        if path not in rules and not (DIST / path.lstrip("/")).is_file():
            errors.append(f"{route}: missing {link}")
    for _, link in re.findall(r"""url\((["']?)([^)"']+)\1\)""", content, re.I):
        parsed = urlsplit(link)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        if not (DIST / unquote(parsed.path).lstrip("/")).is_file():
            errors.append(f"{route}: missing CSS asset {link}")

sitemap = ET.parse(DIST / "sitemap.xml")
urls = [unquote(node.text) for node in sitemap.findall(".//{*}loc")]
expected = {"https://thenativesugar.com" + route for route, (_, status) in rules.items() if status == "200" and route != "/cart"}
if set(urls) != expected or len(urls) != len(expected):
    errors.append("Sitemap does not match indexable routes")
if errors:
    raise SystemExit("\n".join(errors))
print(f"Validated {sum(status == '200' for _, status in rules.values())} pages and {len(urls)} sitemap URLs.")
