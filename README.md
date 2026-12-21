# AC GlobalShop AI

Non-commercial product comparison concept and read-only catalogue preview. No orders, merchant referrals, affiliate links, or payments are enabled in study mode. The owner dashboard remains separate and protected by `PREVIEW_USER` and `PREVIEW_PASSWORD`. Credentials are never part of the repository.

## SEO and availability

- `GET /health` checks service availability without recording a campaign visit.
- `GET` and `HEAD /sitemap.xml` are independent of the external feed's initial synchronization. During a cold start, a scoped snapshot of previously public product URL IDs can be used for up to 24 hours. If no valid snapshot is available, the sitemap still returns the public informational pages.
- Successful imports refresh the URL-only local snapshot; the live approved catalogue remains authoritative. The sitemap seed contains no prices, merchant links or account credentials.
- The deployment keeps the existing serverless and commercial-mode settings.
