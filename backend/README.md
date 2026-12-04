# Anori backend

Django REST Framework API and Django Admin for the Anori storefront. The catalog is intentionally empty until an administrator adds categories and products; no demo data is seeded.

## Local development

1. Change to `backend` and install `requirements.txt`.
2. Copy `.env.example` to `.env` and set a local-only `SECRET_KEY`.
3. Run `python manage.py migrate`, then `python manage.py createsuperuser`.
4. Start the server with `python manage.py runserver`.

The local configuration uses SQLite for development. Do not copy the local SQLite database into production or replace the configured PostgreSQL service.

## API

- `GET /api/catalog/health/`: health check.
- `GET /api/catalog/categories/`: paginated public category list.
- `GET /api/catalog/products/`: paginated public active-product list.
- `GET /api/catalog/products/<id>/`: public product detail.
- `POST /api/auth/login/` and `POST /api/auth/refresh/`: JWT authentication.

Product list filters: `category=<category-slug>` (also accepts `category__slug`), `is_new`, `min_price`, `max_price`, and `search`. Ordering accepts `price` or `created_at`; use `-` for descending. Pagination uses `page`.

Catalog GET requests are public. Catalog writes require a staff account; the separate admin image API also requires staff access. Django Admin is available at `/admin/`.

## Koyeb production configuration

Use the existing PostgreSQL service and its existing `DATABASE_URL`. Do not reset or replace the database. Set:

- `DEBUG=0`
- `SECRET_KEY` to the existing strong production secret; do not rotate it as part of this setup.
- `DATABASE_URL` to the existing PostgreSQL connection string.
- `ALLOWED_HOSTS` to the exact backend hostname, without a scheme or path.
- `CORS_ALLOWED_ORIGINS` to the exact Cloudflare Pages origin(s), comma-separated, including `https://` and without a trailing slash.
- `CORS_ALLOW_ALL_ORIGINS=0`
- `CSRF_TRUSTED_ORIGINS` to any exact cross-origin site that uses Django session/CSRF authentication. Public storefront API calls use JWT-free GETs; Admin is same-origin with the backend.
- `MEDIA_ROOT=/var/media`

In the Koyeb backend service, create or attach a **Persistent Volume** and mount it at exactly `/var/media`. Ensure it is attached to the backend instance before it starts. Django stores uploaded files on that volume; PostgreSQL stores only the file paths. Without the volume, redeploys can remove uploaded images while leaving their database records.

After configuration, deploy the backend and verify `GET /api/catalog/health/`, then upload one test image in Django Admin, open its returned `/media/...` URL, restart/redeploy the service, and open the same URL again. Do not delete, replace, or detach a volume containing existing images. Koyeb volume attachment and persistence cannot be verified from this repository.

`ADMIN_USER` and `ADMIN_PASSWORD` are optional and only create a superuser if that username does not exist. The container entrypoint no longer changes the password or privileges of an existing account. For an existing installation, keep the current administrator credentials unchanged. If no administrator exists, create one through Koyeb's one-off console/command facility with `python manage.py createsuperuser`; do not commit credentials.

## Managing catalog data

Sign in at `https://<backend-host>/admin/`. Add categories first, then products. Product images can be uploaded in the Images inline on the product form; a category image can be uploaded on the category form. Use either an uploaded image or an external image URL for each image entry, not both. Deleting a category that still has products is blocked to protect catalog references.

## Frontend deployment

For Cloudflare Pages, set `VITE_API_URL=https://<backend-host>/api` for the relevant build environment. Set the value before triggering a deployment because Vite embeds it at build time. See `frontend/README.md` for build settings.
