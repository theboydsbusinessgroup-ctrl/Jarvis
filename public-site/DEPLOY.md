# Deploy to Cloudflare Pages

## Setup

1. In the Cloudflare dashboard, go to Workers & Pages and create a Pages project. Connect the GitHub repo.
2. Set the production branch (the branch you release from).
3. Set the root directory to `public-site`.
4. Leave the build command empty.
5. Set the output directory to `public`.
6. Functions are detected automatically from `public-site/functions`. No extra setting.
7. Under Settings, Environment variables (Production), add:
   - `ANTHROPIC_API_KEY` as a secret (encrypted).
   - Optional `CHAT_MODEL` to override the chat model.
   - Optional `LEAD_WEBHOOK_URL` to send lead-form submissions to a webhook.
8. Save and deploy. Redeploy after changing variables.
9. Add a rate-limiting rule for `/api/*` (Security, WAF, Rate limiting rules; menu names may differ). Match URI path starting with `/api/` and limit requests per IP per minute.
10. Under Custom domains, attach the domain and wait for DNS and the certificate.

## Go-live checklist

1. Put the purchased phone numbers into `public/assets/config.js` (`phone` in E.164, `phoneDisplay`).
2. Test the chat in fallback mode (no API key set or the key removed).
3. Test the chat in AI mode (key set).
4. Submit the lead form on each live page and confirm the email or webhook receives it.
5. Confirm the pre-launch pages (EventMatch, Flyer Design, Digital Estate Protection) still have `<meta name="robots" content="noindex">` and are not in the main nav.
6. Check pages at 380px wide, in light and dark.
7. Run the voice test script in `voice/README.md`.
