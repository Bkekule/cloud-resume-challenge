# Tech Stack

## Python

- **Version:** Python 3.12 everywhere (Lambda runtime, local development, CI, content pipeline, mock backend, tests)
- Always use `python3.12` or a virtual environment created with Python 3.12
- **NEVER install Python packages system-wide.** Always use a virtual environment. For the backend tests, use `aws/.venv`. For the content pipeline, use `render_data/.venv`. Create with `python3.12 -m venv <path>` if it doesn't exist, then install deps with `<path>/bin/pip install -r <requirements-file>` and run commands with `<path>/bin/<command>`.

## Frontend

- **Framework:** React 19 with JSX
- **Bundler:** Vite (via `rolldown-vite` 7.2.5)
- **Routing:** React Router v7
- **Icons:** `@phosphor-icons/react`, `lucide-react`, `@fortawesome/fontawesome-free`
- **CSS:** Plain CSS with PostCSS pipeline (nesting, custom media queries, autoprefixer, cssnano minification)
- **Linting:** ESLint 9 (flat config), Stylelint with `stylelint-config-standard`
- **Sanitization:** DOMPurify (used when rendering HTML from markdown)

## Backend

- **Runtime:** Python 3.12 on AWS Lambda
- **API:** AWS API Gateway (REST) with a custom domain via Route 53
- **Database:** AWS DynamoDB (PAY_PER_REQUEST billing, SSE enabled)
- **IaC:** AWS CloudFormation / SAM (`AWS::Serverless::Function`, `AWS::Serverless::Api`)

## Infrastructure & Deployment

- **Configuration management:** Ansible with Ansible Vault for secrets
- **CI/CD:** GitHub Actions — three-environment pipeline defined in `.github/workflows/`
- **Secrets:** Ansible Vault-encrypted files committed to the repo; vault password injected via GitHub Actions secret `ANSIBLE_VAULT_PASSWORD`

## Data Pipeline (Content Generation)

- **Tool:** Python `invoke` tasks in `render_data/tasks.py`
- **Process:** Markdown files (with YAML frontmatter) in `render_data/data/` are converted to JSON using `python-frontmatter` + `markdown` + `Pygments`, then written to `frontend/src/data/`
- **Output files:** `frontend/src/data/blogsData.json`, `frontend/src/data/projectsData.json`
- This runs automatically in CI before the frontend build step

## Path Aliases (Vite)

Defined in `frontend/vite.config.js` — use these instead of relative paths:

| Alias   | Resolves to                        |
|---------|------------------------------------|
| `comps` | `src/components`                   |
| `css`   | `src/assets/stylesheets`           |
| `data`  | `src/data`                         |
| `imgs`  | `src/assets/images`                |
| `pages` | `src/pages`                        |

## Common Commands

All commands run from the `frontend/` directory unless noted.

```bash
# Development
npm run dev              # Start dev server (default mode)
npm run dev:dev          # Dev server with development env vars
npm run dev:qa           # Dev server with QA env vars

# Build
npm run build            # Production build
npm run build:dev        # Build with development env vars
npm run build:qa         # Build with QA env vars
npm run build:prod       # Build with production env vars

# Lint
npm run lint             # Run ESLint

# Preview built output
npm run preview
```

```bash
# Mock backend (from repo root) — use with npm run dev:dev
python mock_backend/mock-server.py   # Starts mock API on http://localhost:3001
```

```bash
# Content generation (from render_data/ directory)
invoke convert-blogs-markdown-to-html
invoke convert-projects-markdown-to-html
```

```bash
# Infrastructure deployment (from repo root, requires Ansible + vault password)
./aws/bin/deploy-base-infrastructure -e env=<ENV> --ask-vault-pass
./aws/bin/deploy-frontend -e env=<ENV> --ask-vault-pass
./aws/bin/build-n-upload-frontend -e env=<ENV> --ask-vault-pass
./aws/bin/deploy-backend-view-counter -e env=<ENV> --ask-vault-pass
```

## Environment Variables (Frontend)

Set per environment in `frontend/.env.<mode>` files. Key variable:

- `VITE_COUNTER_ENDPOINT` — URL of the view counter API endpoint
