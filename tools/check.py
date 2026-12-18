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
        self.home_links = []
        self.anchors = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h1":
            self.headings += 1
        if tag == "a" and "site-brand" in attrs.get("class", "").split():
            self.home_links.append(attrs.get("href", ""))
        if tag == "a":
            self.anchor = [attrs.get("href", ""), ""]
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
        if self.anchor is not None:
            self.anchor[1] += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_schema = False
        if tag == "a" and self.anchor is not None:
            self.anchors.append(self.anchor)
            self.anchor = None

errors = []
sitemap = ET.parse(DIST / "sitemap.xml")
urls = [unquote(node.text) for node in sitemap.findall(".//{*}loc")]
domain = "https://thenativesugar.com"
routes = [urlsplit(url).path.strip("/") for url in urls] + ["cart"]
for endpoint in ("/llm.txt", "/llms.txt", "/llm-full.txt", "/llms-full.txt",
                 "/.well-known/llm.txt", "/.well-known/llms.txt"):
    if rules.get(endpoint) != ["/404.html", "404!"]:
        errors.append(f"{endpoint}: missing forced 404 rule")
    if (DIST / endpoint.lstrip("/")).exists():
        errors.append(f"{endpoint}: unexpected published file")
for route in routes:
    file = DIST / route / "index.html"
    if not file.is_file():
        errors.append(f"{route}: missing {file}")
        continue
    content = file.read_text()
    page = Page()
    page.feed(content)
    if len(page.home_links) != 1 or (file.parent / unquote(urlsplit(page.home_links[0]).path)).resolve() != (DIST / "index.html").resolve():
        errors.append(f"{route}: brand link does not point to home")
    home_links = [href for href, label in page.anchors if label.strip() == "Home"]
    if not home_links or any((file.parent / unquote(urlsplit(href).path)).resolve() != (DIST / "index.html").resolve() for href in home_links):
        errors.append(f"{route}: Home navigation does not point to home")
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
        resolved = (file.parent / path).resolve()
        if path.startswith("/") or not resolved.is_relative_to(DIST.resolve()) or not resolved.is_file():
            errors.append(f"{route}: missing {link}")
    for _, link in re.findall(r"""url\((["']?)([^)"']+)\1\)""", content, re.I):
        parsed = urlsplit(link)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        path = unquote(parsed.path)
        resolved = (DIST / path.lstrip("/")) if path.startswith("/") else (file.parent / path)
        if not resolved.is_file():
            errors.append(f"{route}: missing CSS asset {link}")

if len(urls) != len(set(urls)) or domain + "/" not in urls:
    errors.append("Sitemap has duplicates or is missing home")
for url in urls:
    if not url.startswith(domain + "/") or not url.endswith("/") or url == domain + "/cart/":
        errors.append(f"Invalid sitemap URL: {url}")
if not (DIST / "index.html").is_file():
    errors.append("Missing physical home page")
physical_routes = {str(p.parent.relative_to(DIST)) for p in DIST.rglob("index.html")}
expected_routes = {route or "." for route in routes}
if physical_routes != expected_routes:
    errors.append("Physical pages and sitemap routes differ")
if errors:
    raise SystemExit("\n".join(errors))
print(f"Validated {len(routes)} pages and {len(urls)} sitemap URLs.")
