"""Build the exported storefront for a static host with clean URLs."""
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, unquote, quote
import html
import json
import posixpath
import re
import shutil
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"
DOMAIN = "https://thenativesugar.com"
LOGO = "/images/cdn/shop/files/PHOTO-2025-09-21-20-18-44_59350f6e-606a-4c9e-9be2-e768cc64fe65-removebg-preview_4e7ab8c7.png"
SOURCES = [ROOT / "index.html", *sorted((ROOT / "pages").glob("*.html"))]
ALIASES = {"page.html": "/", "our-story.html": "/pages/about-us"}
OVERRIDES = {
    "index.html": "/",
    "contact.html": "/pages/contact",
    "about-us-1.html": "/pages/about-us-1",
}
META = {
    "index.html": ("The Native Sugar | Coconut & Palm Jaggery Powders", "Explore The Native Sugar’s coconut and palm jaggery powders for cooking, drinks and baking. Contact us for product and wholesale enquiries."),
    "contact.html": ("Contact The Native Sugar | Orders & Wholesale", "Contact The Native Sugar in Kochi for product information, order support and wholesale enquiries. Call or chat on WhatsApp at +91 96051 70712."),
    "palm-jaggery-powder.html": ("Palm Jaggery Powder | The Native Sugar", "Explore palm jaggery powder from The Native Sugar, including its flavour, pack information, storage and everyday uses."),
    "coconut-jaggery-powder.html": ("Coconut Jaggery Powder | The Native Sugar", "Discover The Native Sugar’s coconut jaggery powder, its caramel-like flavour, pack information and ways to use it."),
    "all.html": ("Products | The Native Sugar", "Browse The Native Sugar’s coconut and palm jaggery powders and explore their uses, pack information and product details."),
    "jaggery-powders.html": ("Jaggery Powders | The Native Sugar", "Explore coconut and palm jaggery powders from The Native Sugar for drinks, desserts and everyday cooking."),
    "about-us-1.html": ("About The Native Sugar", "Meet The Native Sugar and learn about our approach to coconut and palm jaggery powders, quality and food business partnerships."),
    "about-us.html": ("Our Story | The Native Sugar", "Read the story behind The Native Sugar and its focus on transparent natural sugar choices for homes and food businesses."),
    "news.html": ("Natural Sugar Blog | The Native Sugar", "Read The Native Sugar’s guides to palm sugar, coconut sugar and alternatives to refined sugar."),
    "privacy-policy.html": ("Privacy Policy | The Native Sugar", "Read how The Native Sugar handles personal information and privacy enquiries."),
    "refund-policy.html": ("Refund Policy | The Native Sugar", "Read The Native Sugar’s refund policy and find contact information for order enquiries."),
    "shipping-policy.html": ("Shipping Policy | The Native Sugar", "Read The Native Sugar’s shipping policy for order delivery information."),
    "terms-of-service.html": ("Terms of Service | The Native Sugar", "Read the terms governing use of The Native Sugar website."),
    "cart.html": ("Cart | The Native Sugar", "View your cart information."),
}

def first(pattern, text, default=""):
    match = re.search(pattern, text, re.I | re.S)
    return html.unescape(match.group(1)).strip() if match else default

def route_for(path, content):
    if path.name in ALIASES:
        return ALIASES[path.name]
    if path.name in OVERRIDES:
        return OVERRIDES[path.name]
    canonical = first(r'<link\b[^>]*href="([^"]+)"[^>]*rel="canonical"', content)
    if not canonical:
        canonical = first(r'<link\b[^>]*rel="canonical"[^>]*href="([^"]+)"', content)
    if not canonical.startswith(DOMAIN):
        raise ValueError(f"Missing canonical for {path}")
    return unquote(urlsplit(canonical).path).rstrip("/") or "/"

contents = {p: p.read_text(encoding="utf-8") for p in SOURCES}
routes = {p: route_for(p, s) for p, s in contents.items()}
by_source = {p.relative_to(ROOT).as_posix(): route for p, route in routes.items()}
by_route = {route: p for p, route in routes.items() if p.name not in ALIASES}

def rewrite(value, source, asset=False):
    value = html.unescape(value)
    u = urlsplit(value)
    if not value or value.startswith(("#", "data:", "mailto:", "tel:", "javascript:")):
        return value
    if u.scheme or u.netloc:
        if u.netloc not in ("thenativesugar.com", "www.thenativesugar.com") or asset:
            return value
        target = unquote(u.path).rstrip("/") or "/"
        if target in by_route:
            return urlunsplit(("", "", target, u.query, u.fragment))
        return value
    path = unquote(u.path)
    if not path:
        return value
    if path.startswith("/"):
        relative = path.lstrip("/")
    else:
        import posixpath
        relative = posixpath.normpath((source.parent.relative_to(ROOT) / path).as_posix())
    if not asset and relative in by_source:
        target = by_source[relative]
    elif not asset and ("/" + relative).rstrip("/") in by_route:
        target = ("/" + relative).rstrip("/") or "/"
    else:
        target = "/" + relative
    return urlunsplit(("", "", quote(target, safe="/-._~%"), u.query, u.fragment))

ATTR = re.compile(r'(?P<name>\b(?:href|src|srcset|poster|data-src))="(?P<value>[^"]*)"', re.I)

def rewrite_markup(text, source):
    def tag_replace(tag):
        def attr_replace(m):
            name, val = m.group("name"), m.group("value")
            if name.lower() == "srcset":
                val = ", ".join(
                    rewrite(part.strip().split()[0], source, True) + (" " + " ".join(part.strip().split()[1:]) if len(part.strip().split()) > 1 else "")
                    for part in val.split(",") if part.strip()
                )
            else:
                val = rewrite(val, source, name.lower() != "href")
            return name + '="' + html.escape(val, quote=True) + '"'
        return ATTR.sub(attr_replace, tag.group())
    return re.sub(r'<[a-zA-Z][^>]*>', tag_replace, text)

def page_file(route):
    """Physical directory indexes also work on hosts without rewrites."""
    return (route.strip("/") + "/" if route != "/" else "") + "index.html"

def public_path(route):
    return "/" if route == "/" else route.rstrip("/") + "/"

def portable_page(text, route):
    """Make links and assets relative to the generated page's directory."""
    directory = posixpath.dirname(page_file(route)) or "."

    def relative_url(value, is_link=False):
        value = html.unescape(value)
        parsed = urlsplit(value)
        if parsed.scheme or parsed.netloc or not parsed.path.startswith("/") or parsed.path.startswith("//"):
            return value
        path = unquote(parsed.path)
        if is_link and path.rstrip("/") in by_route:
            path = "/" + page_file(path.rstrip("/"))
        elif is_link and path == "/":
            path = "/index.html"
        relative = posixpath.relpath(path.lstrip("/") or ".", directory)
        return urlunsplit(("", "", quote(relative, safe="/-._~%"), parsed.query, parsed.fragment))

    def tag_replace(tag):
        def attr_replace(match):
            name, value = match.group("name"), match.group("value")
            if name.lower() == "srcset":
                value = ", ".join(
                    relative_url(part.strip().split()[0]) + (" " + " ".join(part.strip().split()[1:]) if len(part.strip().split()) > 1 else "")
                    for part in value.split(",") if part.strip()
                )
            else:
                value = relative_url(value, name.lower() == "href")
            return name + '="' + html.escape(value, quote=True) + '"'
        return ATTR.sub(attr_replace, tag.group())

    # Inline styles were already normalized to site-root URLs by rewrite_css.
    text = re.sub(r'(<style\b[^>]*>)(.*?)(</style>)',
                  lambda m: m.group(1) + re.sub(r'url\("([^"]+)"\)',
                      lambda u: 'url("' + relative_url(u.group(1)) + '")', m.group(2)) + m.group(3),
                  text, flags=re.I | re.S)
    return re.sub(r'<[a-zA-Z][^>]*>', tag_replace, text)

def rewrite_css(text, source):
    def css_url(match):
        value = match.group(2)
        if value == "./sparkle.gif":
            value = "/images/cdn/shop/t/12/assets/sparkle.gif"
        return 'url("' + rewrite(value, source, True) + '")'
    return re.sub(r'url\((["\']?)([^)"\']+)\1\)', css_url, text, flags=re.I)

def navigation(route):
    links = [("/", "Home"), ("/collections/all", "Products"), ("/pages/about-us-1", "About us"), ("/pages/about-us", "Our story"), ("/blogs/news", "Blog"), ("/pages/contact", "Contact")]
    items = "".join('<a href="' + url + '"' + (' aria-current="page"' if url == route else '') + '>' + label + '</a>' for url, label in links)
    return f'''<a class="site-skip" href="#main-content">Skip to content</a>
<header class="site-header"><div class="site-header__inner">
<a class="site-brand" href="/" aria-label="The Native Sugar home"><img src="{LOGO}" alt="The Native Sugar" width="90" height="90"></a>
<nav class="site-nav" aria-label="Main navigation">{items}</nav>
<details class="site-menu"><summary>Menu</summary><nav aria-label="Mobile navigation">{items}</nav></details>
</div></header>'''

FOOTER = '''<footer class="site-footer"><div><strong>The Native Sugar</strong><p>Kochi, Kerala</p><a href="mailto:thenativesugar@gmail.com">thenativesugar@gmail.com</a></div>
<nav aria-label="Footer navigation"><a href="/pages/contact">Contact</a><a href="/policies/privacy-policy">Privacy</a><a href="/policies/shipping-policy">Shipping</a><a href="/policies/refund-policy">Refunds</a><a href="/policies/terms-of-service">Terms</a></nav></footer>
<a class="site-whatsapp" href="https://wa.me/919605170712" target="_blank" rel="noopener noreferrer" aria-label="Chat with The Native Sugar on WhatsApp"><svg width="24" height="24" fill="currentColor" aria-hidden="true" focusable="false" viewBox="0 0 32 32">
<path d="M16.04 3.2A12.6 12.6 0 0 0 5.23 22.3L3.2 28.8l6.72-1.96A12.64 12.64 0 1 0 16.04 3.2Zm0 22.98c-2.02 0-3.98-.58-5.66-1.68l-.4-.24-3.98 1.16 1.2-3.86-.26-.4a10.3 10.3 0 1 1 9.1 5.02Zm5.64-7.72c-.3-.16-1.82-.9-2.1-1-.28-.1-.48-.16-.68.16-.2.3-.78 1-.96 1.2-.18.2-.36.22-.66.08-1.8-.9-2.98-1.6-4.18-3.64-.32-.54.32-.5.9-1.68.1-.2.04-.38-.02-.54-.08-.16-.68-1.64-.94-2.24-.24-.6-.5-.52-.68-.52h-.58c-.2 0-.52.08-.8.38-.28.3-1.06 1.04-1.06 2.54s1.1 2.94 1.24 3.14c.16.2 2.14 3.28 5.2 4.6.72.32 1.3.5 1.74.64.74.24 1.4.2 1.92.12.6-.08 1.82-.74 2.08-1.46.26-.72.26-1.34.18-1.46-.06-.14-.26-.22-.56-.38Z"></path>
</svg><span>WhatsApp</span></a>'''

def schema_for(path, route, title, description, content):
    org = {"@type": "Organization", "@id": DOMAIN + "/#organization", "name": "The Native Sugar", "url": DOMAIN + "/", "logo": DOMAIN + LOGO,
           "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "telephone": "+919605170712", "email": "thenativesugar@gmail.com", "areaServed": "IN"}}
    url = DOMAIN + quote(public_path(route), safe="/-._~%")
    page_type = "ContactPage" if route == "/pages/contact" else "CollectionPage" if route.startswith("/collections/") or route == "/blogs/news" else "AboutPage" if route.startswith("/pages/about-us") else "WebPage"
    graph = [org, {"@type": page_type, "@id": url + "#webpage", "url": url, "name": title, "description": description, "isPartOf": {"@id": DOMAIN + "/#website"}}]
    if route == "/":
        graph.append({"@type": "WebSite", "@id": DOMAIN + "/#website", "url": DOMAIN + "/", "name": "The Native Sugar", "publisher": {"@id": org["@id"]}})
    if route.startswith("/products/"):
        match = re.search(r'<script type="application/ld\+json">(.*?)</script>', content, re.S)
        if match:
            product = json.loads(match.group(1))
            if product.get("@type") == "Product":
                product["url"] = url
                graph.append(product)
    if route.startswith("/blogs/news/"):
        graph.append({"@type": "BlogPosting", "headline": title, "description": description,
                      "mainEntityOfPage": {"@id": url + "#webpage"}, "publisher": {"@id": org["@id"]}})
    main = first(r'<main\b[^>]*>(.*?)</main>', content)
    questions = []
    for summary, answer in re.findall(r'<details\b[^>]*>\s*<summary\b[^>]*>(.*?)</summary>(.*?)</details>', main, re.I | re.S):
        plain = lambda value: " ".join(html.unescape(re.sub(r'<[^>]+>', ' ', value)).split())
        question, text = plain(summary), plain(answer)
        if question.endswith("?") and text:
            questions.append({"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": text}})
    if questions:
        graph[1]["@type"] = [page_type, "FAQPage"]
        graph[1]["mainEntity"] = questions
    return {"@context": "https://schema.org", "@graph": graph}

def build_page(path, content, route):
    title, description = META.get(path.name, (
        first(r'<title[^>]*>(.*?)</title>', content).replace("\n", " "),
        first(r'<meta\b[^>]*content="([^"]*)"[^>]*name="description"', content,
              first(r'<meta\b[^>]*name="description"[^>]*content="([^"]*)"', content))
    ))
    title = " ".join(title.split())
    if path.name.startswith("coconut-sugar-your-guide"):
        title, description = "Coconut Sugar Guide | The Native Sugar", "Learn what coconut sugar is and how to use its caramel-like sweetness in drinks, baking and everyday recipes."
    elif path.name.startswith("top-10-healthier"):
        title, description = "Alternatives to Refined Sugar | The Native Sugar", "Explore common alternatives to refined sugar, their flavours and uses, including palm and coconut sugar."
    elif path.name.startswith("what-is-palm-sugar"):
        title, description = "What Is Palm Sugar? | The Native Sugar", "Learn how palm sugar is made, what it tastes like and how to use palm jaggery powder in everyday cooking."
    description = " ".join(description.split())[:160].rsplit(" ", 1)[0] if len(description) > 160 else description
    if not title or not description:
        raise ValueError(f"Missing metadata: {path}")
    main_match = re.search(r'<main\b.*?</main>', content, re.I | re.S)
    if not main_match:
        raise ValueError(f"Missing main: {path}")
    main = main_match.group().replace('<main ', '<main id="main-content" ', 1)
    main = re.sub(r'\s+id="(?:MainContent|main)"', '', main, count=1)
    main = re.sub(r'<script\b.*?</script>', '', main, flags=re.I | re.S)
    main = re.sub(r'<style\b.*?</style>', '', main, flags=re.I | re.S)
    main = rewrite_markup(main, path)
    segment_count = 0
    def hide_repeated_segment(match):
        nonlocal segment_count
        segment_count += 1
        return match.group() if segment_count == 1 else '<div class="press-slider__marquee-segment" aria-hidden="true">'
    main = re.sub(r'<div class="press-slider__marquee-segment">', hide_repeated_segment, main)
    logos = {"up-18_": "UP18 News", "OneBusiness-India": "OneBusiness India", "HBT_": "Hindustan Business Times", "loktej_": "Loktej"}
    for filename, label in logos.items():
        main = re.sub(r'<img\b[^>]*src="[^"]*' + re.escape(filename) + r'[^"]*"[^>]*>',
                      lambda m: m.group().replace('alt="Publication logo"', 'alt="' + label + '"'), main)
    if route == "/cart":
        main = '<main id="main-content" class="site-enquire"><h1>Cart</h1><p>Online checkout is unavailable on this site. Contact us for help placing an order.</p><a href="/pages/contact">Contact us</a></main>'
    if route.startswith("/products/"):
        main = main.replace('</main>', '<section class="site-enquire"><h2>Interested in this product?</h2><p>Ask about availability, orders or bulk supply.</p><a href="/pages/contact">Contact us</a> · <a href="https://wa.me/919605170712">Chat on WhatsApp</a></section></main>')
    styles = re.findall(r'<style\b[^>]*>(.*?)</style>', content, re.I | re.S)
    # Only retain styles from the document head and main content.
    head = content.split('</head>', 1)[0]
    main_end = main_match.end()
    style_source = content[:content.find('<body')] + main_match.group()
    styles = re.findall(r'<style\b[^>]*>(.*?)</style>', style_source, re.I | re.S)
    styles = "".join("<style>" + rewrite_css(s, path) + "</style>" for s in styles)
    structured = json.dumps(schema_for(path, route, title, description, content), ensure_ascii=False).replace("<", "\\u003c")
    robots = '<meta name="robots" content="noindex,follow">' if route == "/cart" else '<meta name="robots" content="index,follow,max-image-preview:large">'
    esc = html.escape
    canonical = DOMAIN + quote(public_path(route), safe="/-._~%")
    return f'''<!doctype html>
<html lang="en" class="js brand-native-sugar"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}">{robots}
<link rel="canonical" href="{canonical}"><meta property="og:type" content="website"><meta property="og:site_name" content="The Native Sugar"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{canonical}"><meta property="og:image" content="{DOMAIN}{LOGO}"><meta name="twitter:card" content="summary">
{styles}
<link rel="stylesheet" href="/compact-spacing.css"><link rel="stylesheet" href="/site.css">
<script type="application/ld+json">{structured}</script>
<script defer src="/site.js"></script><script defer src="/contact-enquiry.js"></script>
</head><body>{navigation(route)}{main}{FOOTER}</body></html>'''

def main():
    # Refuse to overwrite an unrelated directory.
    if OUT.exists():
        if not (OUT / ".native-sugar-build").is_file():
            raise SystemExit("dist exists without the build marker; move it before building.")
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / ".native-sugar-build").touch()
    for directory in ("images", "vdo"):
        shutil.copytree(ROOT / directory, OUT / directory)
    (OUT / "reference file").mkdir()
    for name in ("Founderphotograph.png", "cartoon-reference-img.png"):
        shutil.copy2(ROOT / "reference file" / name, OUT / "reference file" / name)
    for name in ("compact-spacing.css", "site.css", "site.js", "contact-enquiry.js"):
        shutil.copy2(ROOT / name, OUT / name)
    # These optional AI discovery files are not published. Force a 404 even
    # if a file with one of these names is accidentally added to the build.
    redirects = [f"{path} /404.html 404!" for path in (
        "/llm.txt", "/llms.txt", "/llm-full.txt", "/llms-full.txt",
        "/.well-known/llm.txt", "/.well-known/llms.txt",
    )]
    for route, path in sorted(by_route.items()):
        output_file = page_file(route)
        dest = OUT / output_file
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(portable_page(build_page(path, contents[path], route), route), encoding="utf-8")
    for path in SOURCES:
        if path.parent == ROOT / "pages":
            redirects.append(f"/pages/{path.stem}.html {quote(public_path(routes[path]), safe='/-._~%')} 301")
    redirects.append("/index.html / 301")
    (OUT / "_redirects").write_text("\n".join(redirects) + "\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8")
    (OUT / "404.html").write_text('''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Page not found | The Native Sugar</title><link rel="stylesheet" href="/site.css"></head>
<body><main class="site-enquire"><h1>Page not found</h1><p>We couldn’t find that page.</p>
<a href="/">Return home</a> · <a href="/pages/contact">Contact us</a></main></body></html>''', encoding="utf-8")
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for route in sorted(by_route):
        if route == "/cart":
            continue
        ET.SubElement(ET.SubElement(root, "url"), "loc").text = DOMAIN + quote(public_path(route), safe="/-._~%")
    ET.ElementTree(root).write(OUT / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    print(f"Built {len(by_route)} routes in {OUT}")

if __name__ == "__main__":
    main()
