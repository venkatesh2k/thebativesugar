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

The included `vercel.json` builds `dist/` with Python and serves the root `api/contact.js` as a Vercel Function. Connect this repository to the existing Vercel project with the framework preset set to Other. The contact form sends enquiries through Resend.

### Contact email setup

1. Create a [Resend](https://resend.com/) account and verify the sending domain `thenativesugar.com` using the DNS records Resend provides.
2. Create a sending-only API key in Resend.
3. In the Vercel project, open Settings > Environment Variables. Add `RESEND_API_KEY` as a secret, `CONTACT_FROM_EMAIL` as `The Native Sugar <enquiries@thenativesugar.com>`, and `CONTACT_TO_EMAIL` as `am@thenativesugar.com`. Use a sender on the verified domain. Select Production and optionally Preview for testing.
4. Redeploy after saving the variables. Submit a test enquiry on the deployed website and verify the recipient receives it. Replies go to the visitor's email.

The example values are in `.env.example`. Never commit the real key. No Netlify credentials are needed. Local static previews cannot run the API; use Vercel's development environment for end-to-end testing. Configure Vercel Firewall rate limiting for `/api/contact` to reduce spam and email abuse. The function also validates fields and uses a honeypot.

The form is not live until the new code is deployed and the email service is configured. Confirm product information, contact details and legal policies before launch.

## Graphify

Graphify’s structural code graph and report are in `graphify-out/`. The directory is ignored by Git because the export includes large third-party Shopify bundles. The graph covers code extraction; images, video and HTML content were inspected separately. The graph exceeds 5,000 nodes, so HTML visualization was skipped. Run `graphify update . --no-cluster` and `graphify cluster-only . --no-viz --no-label` to refresh the code report.
