# Shopify DE — private sample

Disabled by default. Only after verifying ownership, set AC_SHOPIFY_PREVIEW_DOMAIN in the private preview to the store's actual bare myshopify.com hostname. No URL scheme, path or credential. Clear the variable to disable. No admin scope required.

Run python -m unittest -q before staging. Sign in to /owner. The panel requests the first 12 Storefront products and first five variants each, caches the result for 60 seconds per process, and requires DE context, EUR and availableForSale. Verify against the store. Check a logged-out session and public catalog for isolation. No shipping quotes, inventory counts, affiliate tracking, supplier onboarding, cart or checkout. Empty results cannot establish supplier availability. Collective access and supplier permissions must be checked separately. No live activation or spending authorized.

Reference: https://shopify.dev/docs/api/storefront/2026-10
