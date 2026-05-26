# Product

Cloud Resume Challenge — a personal portfolio and resume website for Boris Atud Neye, deployed on AWS.

## What It Does

- Displays a personal resume, project portfolio, and blog posts
- Tracks and displays a live page view counter backed by a serverless API
- Serves content across three isolated environments: development, QA, and production

## Environments

| Environment | Trigger                    | Subdomain pattern              |
|-------------|----------------------------|--------------------------------|
| Development | Pull request to `main`     | `dev.borisatudn.online`        |
| QA          | Push to `main`             | `qa.borisatudn.online`         |
| Production  | Version tag (`v*`) on `main` | `borisatudn.online`          |

## Key User-Facing Pages

- `/` — Home page with profile, recent blog posts, social links, and view counter
- `/resume` — Full resume rendered from static data
- `/projects` — Project listing and individual project detail pages
- `/home/blog/:date/:handle` — Individual blog post pages
