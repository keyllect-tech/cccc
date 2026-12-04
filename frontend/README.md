# Anori storefront

React/Vite storefront. Categories and product data are loaded from the Django API; this frontend does not contain a demo catalog or seed products.

## Local development

From `frontend`, install dependencies with `npm ci`, set `VITE_API_URL` to the backend API root (for example `http://localhost:8000/api`), then run `npm run dev`.

## Cloudflare Pages

Configure the Pages project with:

- Root directory: `frontend`
- Build command: `npm run build`
- Build output directory: `dist`
- Environment variable `VITE_API_URL`: `https://<backend-host>/api`

Set `VITE_API_URL` in the Production environment and in Preview if preview deployments should use the API. Vite embeds this value during compilation, so save the variable and start a new deployment after changing it. Production builds fail if the variable is missing rather than silently targeting localhost.

The origin used by the deployed Pages site must also be listed in the backend's `CORS_ALLOWED_ORIGINS`.
