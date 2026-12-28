# Django Products API

[![CI](https://github.com/Mehalilsafi/django_crud-/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Mehalilsafi/django_crud-/actions/workflows/ci.yml)

A small products CRUD API, built to learn the **whole path of a backend**: from an empty folder to an app running in production, with staging, automatic deploys and error monitoring.

The API is simple on purpose. The interesting part is everything around it.

## Contents

- [Stack](#stack)
- [How it all fits together](#how-it-all-fits-together)
- [Run it on your laptop](#run-it-on-your-laptop)
- [API](#api)
- [How it was built, phase by phase](#how-it-was-built-phase-by-phase)
- [Environment variables](#environment-variables)
- [Project structure](#project-structure)
- [Known limits](#known-limits)

## Stack

| Part | Tool |
|---|---|
| API | Python 3.13, Django 5.2, Django REST Framework |
| Packages | uv |
| Database | PostgreSQL 17 (Docker locally, Neon online) |
| Uploaded images | Local folder in dev, Supabase Storage (S3 API) online |
| Static files | WhiteNoise |
| App server | gunicorn |
| Containers | Docker and Docker Compose |
| CI/CD | GitHub Actions |
| Hosting | Render |
| Error monitoring | Sentry |

## How it all fits together

```mermaid
flowchart LR
    F[feature branch] -->|pull request| D[develop]
    D -->|checks pass| S[Staging on Render]
    D -->|release pull request| M[main]
    M -->|checks pass| P[Production on Render]
    S --> SD[(Neon: staging branch)]
    S --> SB[Supabase: staging bucket]
    P --> PD[(Neon: production branch)]
    P --> PB[Supabase: production bucket]
    S -.errors.-> E[Sentry]
    P -.errors.-> E
```

Staging and production run the **same code and the same settings file**. Only their environment variables are different.

| | Dev | Staging | Production |
|---|---|---|---|
| Runs on | Laptop (Docker) | Render | Render |
| Git branch | any | `develop` | `main` |
| Settings | `config.settings.dev` | `config.settings.prod` | `config.settings.prod` |
| Database | Postgres container | Neon, staging | Neon, production |
| Images | `media/` folder | Supabase, staging | Supabase, production |

## Run it on your laptop

You only need [Docker](https://www.docker.com/).

```bash
git clone https://github.com/Mehalilsafi/django_crud-.git
cd django_crud-
cp .env.example .env
docker compose up --build
```

The database starts first, the migrations run, then the API is ready at <http://localhost:8000/api/products/>.

To use the admin at <http://localhost:8000/admin/>, create a user in a second terminal:

```bash
docker compose exec web python manage.py createsuperuser
```

Stop everything with `docker compose down`. Your data is kept in a Docker volume.

## API

| Method | URL | What it does |
|---|---|---|
| `GET` | `/api/products/` | List products |
| `POST` | `/api/products/` | Create a product |
| `GET` | `/api/products/{id}/` | Get one product |
| `PUT` / `PATCH` | `/api/products/{id}/` | Update a product |
| `DELETE` | `/api/products/{id}/` | Delete a product |
| `GET` | `/healthz/` | Is the app up and connected to its database? |

Search with `?search=mug`. Sort with `?ordering=price`, or `?ordering=-price` for highest first.

```bash
curl -X POST http://localhost:8000/api/products/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Mug", "price": "9.90", "stock": 5}'
```

To upload an image, send form data instead. Include `is_active`, because a form without it counts as "not active":

```bash
curl -X POST http://localhost:8000/api/products/ \
  -F "name=Mug" -F "price=9.90" -F "is_active=true" -F "image=@photo.jpg"
```

## How it was built, phase by phase

### Phase 1: the API

A `Product` model, a serializer that turns it into JSON, a `ModelViewSet` that provides the five CRUD actions, and a router that creates the URLs. PostgreSQL is used from day one, so development behaves like production.

### Phase 2: settings and environment variables

The settings are split into `base.py` (shared), `dev.py` and `prod.py`. Everything that is secret or changes between environments comes from environment variables. `.env` is never committed; `.env.example` shows what is needed.

### Phase 3: Docker

One `Dockerfile` builds the image used everywhere. `compose.yaml` runs the app and a database for development, with the code mounted so that changes reload. `compose.prod.yaml` runs the production settings on a laptop, to catch problems before deploying.

`entrypoint.sh` runs the migrations when `RUN_MIGRATIONS=1`, then starts the app.

### Phase 4: safe migrations

During a deploy, the old and the new version of the code share one database for a moment. So every migration must also work with the previous version of the code. A risky change is split into steps:

1. **Expand:** add the new column, optional or with a database default.
2. **Backfill:** fill it for the existing rows.
3. **Contract:** make it required, in a later release.

The `stock` and `sku` migrations (`0002` to `0004`) show the first two steps.

### Phase 5: static files and uploaded images

They look similar but are handled differently. **Static files** (CSS, JavaScript) are part of the code, so they are collected into the image and served by WhiteNoise. **Uploaded images** belong to users and would disappear with the container, so online they go to a storage bucket through the S3 API.

### Phase 6: ready for production

- Debug mode off, HTTPS forced, secure cookies and HSTS
- The container runs as a normal user, not root
- Logs go to the console, where the hosting platform collects them

### Phase 7: automated tests

Not done yet. The pipeline has a place ready for them. See [Known limits](#known-limits).

### Phase 8: continuous integration

Every pull request to `develop` or `main` runs the `checks` job in [`ci.yml`](.github/workflows/ci.yml):

- Dependencies install from the lockfile
- Django's system check passes
- No model change is missing its migration
- All migrations apply to an empty database
- The Docker image builds

Both branches are protected: changes need a pull request with green checks, and force pushes are blocked.

### Phase 9: deployment

After a merge, the `deploy` job calls a secret Render URL (a deploy hook), but only if `checks` passed. A merge into `develop` updates staging, and a merge into `main` updates production. Render's own automatic deploy is off, so nothing goes online without passing the checks.

Render builds the image, starts it, and calls `/healthz/` before sending users to the new version.

### Phase 10: running it in production

| Problem | Answer |
|---|---|
| A bad version is online | **Roll back** to the previous deploy in Render, then fix the code in Git too. A rollback does not undo migrations. |
| Data is lost | **Restore a backup** (`pg_dump` / `pg_restore`) into a separate database, check it, then copy back what is missing. |
| Users get errors | **Sentry** reports each unhandled error with its line of code, environment and commit. Personal data is not collected. |
| A secret leaked | **Rotate it:** create a new one, switch the app to it, remove the old one. Deleting it from Git is not enough. |

`/sentry-test/` crashes on purpose to check that Sentry works. It is behind a feature flag and only exists when `SENTRY_TEST=1`.

## Environment variables

| Variable | Needed | Purpose |
|---|---|---|
| `SECRET_KEY` | Always | Signs sessions and tokens. Use a long random value online. |
| `DATABASE_URL` | Always | Database address. Compose sets it for you. |
| `ALLOWED_HOSTS` | Dev | Accepted domains. Render's own domain is added automatically. |
| `DJANGO_SETTINGS_MODULE` | Online | `config.settings.prod`. The default is the dev settings. |
| `RUN_MIGRATIONS` | Online | `1` runs the migrations at startup. |
| `S3_BUCKET_NAME`, `S3_ENDPOINT_URL`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_PUBLIC_DOMAIN` | Online | Image storage. |
| `CSRF_TRUSTED_ORIGINS` | Online | Site address with `https://`, needed for the admin forms. |
| `SENTRY_DSN` | Optional | Where errors are sent. Empty means Sentry is off. |
| `SENTRY_ENVIRONMENT` | With `SENTRY_DSN` | `staging` or `production`. |
| `SENTRY_TEST` | Optional | `1` turns on `/sentry-test/`. |
| `HTTPS_ONLY` | Optional | On by default with the production settings. `0` only for testing them on a laptop. |

GitHub also needs the secret `RENDER_DEPLOY_HOOK` in each of its two environments, `staging` and `production`.

## Project structure

```text
config/
  settings/        base.py, dev.py, prod.py
  urls.py          main routes
  views.py         home, health check, Sentry test
products/          the model, serializer, views, routes and migrations
.github/workflows/ CI/CD pipeline
Dockerfile         the image
entrypoint.sh      migrations, then the app
compose.yaml       development
compose.prod.yaml  production settings on a laptop
```

## Known limits

This is a learning project. Before real use, it would need:

- **Authentication.** The API is open: anyone who can reach it can create, change or delete products.
- **Automated tests** (pytest) and linting (ruff) in the pipeline.
- **Pagination** on the product list.
- **Automatic backups** of the database and the images.
- **Always-on hosting.** Render's free plan sleeps when unused, so the first request can take about a minute.
