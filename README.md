# The Native Sugar storefront

The repository contains the original HTML export and a static production build. The build supplies clean URLs, shared navigation, accessible media controls, contact links, page metadata, JSON-LD, a sitemap and robots.txt.

## Build and preview

```sh
python3 tools/build.py
python3 tools/check.py
python3 tools/serve.py
```

Open http://localhost:8000. Generated pages live in `dist/` as directory indexes, including `dist/index.html` for Home. Navigation and assets use relative links so they also work under a hosting subdirectory.

## Deployment

Deploy with the included `netlify.toml` or configure a static host to serve `dist/` with directory indexes and the redirects in `dist/_redirects`. Keep Netlify Pretty URLs enabled. Set the production domain to `thenativesugar.com` or update `DOMAIN` in `tools/build.py` before building for another domain. Verify HTTPS, canonical URLs, the sitemap and redirects on the deployed host. Submit the sitemap to Search Console after launch.

The Netlify build returns 404 for `/llm.txt`, `/llms.txt`, their full-text variants and the listed `.well-known` variants. These optional files are not published. Public page titles, descriptions, structured data and content remain visible to visitors and crawlers. Other hosts must configure equivalent 404 rules.

The static build is an enquiry storefront. WhatsApp opens a chat with +91 96051 70712. The enquiry form opens the visitor’s email application with a prefilled message. A server-side email service is needed for direct form delivery, and a commerce integration is needed for live checkout. Confirm product information, contact details and legal policies before launch.

## Graphify

Graphify’s structural code graph and report are in `graphify-out/`. The directory is ignored by Git because the export includes large third-party Shopify bundles. The graph covers code extraction; images, video and HTML content were inspected separately. The graph exceeds 5,000 nodes, so HTML visualization was skipped. Run `graphify update . --no-cluster` and `graphify cluster-only . --no-viz --no-label` to refresh the code report.
