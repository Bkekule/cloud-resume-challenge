# Implementation Plan: Architecture Redesign

## Overview

Twelve architectural issues are addressed across five layers: Lambda backend, React frontend, SAM/CloudFormation infrastructure, GitHub Actions CI/CD, and local tooling. Tasks are ordered so that foundational changes (TypeScript setup, business logic extraction) land first, followed by the core fixes, then tests and CI wiring. All new frontend files use TypeScript; all new test files follow the `.tsx`/`.ts` extension convention from Requirement 11.6.

## Tasks

- [x] 1. Set up TypeScript and path alias for the frontend
  - [x] 1.1 Add `frontend/tsconfig.json` with `"compilerOptions": { "jsx": "react-jsx", "strict": true, "moduleResolution": "bundler" }`. Verify the build still passes with `npm run build`.
    - _Requirements: 11.1, 11.7_
  - [x] 1.2 Add `lib: path.resolve(__dirname, "src/lib")` to the `resolve.alias` object in `frontend/vite.config.js` alongside the existing `comps`, `css`, `data`, `imgs`, `pages` aliases.
    - _Requirements: 11.1_

- [x] 2. Extract frontend business logic into `viewCounterApi.ts`
  - [x] 2.1 Create `frontend/src/lib/viewCounterApi.ts` with three exports: `buildCounterUrl(pageId: string): string`, `parseCountResponse(data: unknown): number`, and `incrementPageView(pageId: string): Promise<number>`. This file must contain no React imports.
    - _Requirements: 12.1, 12.2, 12.3_
  - [x] 2.2 Write property test for `parseCountResponse` — Property 6: for any input value, the return is always a finite integer ≥ 0, never `NaN`, `Infinity`, or a non-number type.
    - **Property 6: `parseCountResponse` always returns a finite non-negative integer**
    - **Validates: Requirements 12.2, 12.3**
    - Create `frontend/src/lib/viewCounterApi.test.ts`. Test cases: numeric input returns that number; object with `count` key returns the count; object with `value` key returns the value; `null` input returns `0`; non-finite number returns `0`. Also test `buildCounterUrl` returns the correct URL string for a given `pageId`. No React, no `render`, no MSW.
    - _Requirements: 8.2, 8.6, 12.6_

- [x] 3. Rewrite the Lambda backend — atomic counter and helper extraction
  - [x] 3.1 Extract `get_count(table, page_id: str) -> int` and `increment_count(table, page_id: str) -> int` as module-level functions in `aws/functions/view-counter-function.py`. Update `lambda_handler` to delegate to these functions; it must contain no inline DynamoDB logic.
    - `get_count`: calls `table.get_item(Key={"page_id": page_id})`, returns `int(response.get("Item", {}).get("count", 0))`
    - `increment_count`: calls `table.update_item` with `UpdateExpression="ADD #cnt :inc"`, `ExpressionAttributeValues={":inc": Decimal(1)}`, `ReturnValues="UPDATED_NEW"`, returns `int(response["Attributes"]["count"])`
    - _Requirements: 1.1, 1.2, 1.5, 12.4, 12.5_
  - [x] 3.2 Remove `ALLOWED_ORIGINS`, `allowed_origin` computation, and all `Access-Control-Allow-Origin` headers from every return statement in `view-counter-function.py`. Lambda returns only `statusCode` and `body`.
    - _Requirements: 2.2_
  - [x] 3.3 Write unit tests for Lambda helper functions — create `aws/tests/__init__.py` (empty) and `aws/tests/test_counter_helpers.py`. Tests call `get_count` and `increment_count` directly with a mocked `table` object via `moto`; no `lambda_handler` invocation, no API Gateway event dict.
    - Test `test_get_count_returns_zero_for_missing_item`: calls `get_count` with mocked table, asserts 0.
    - Test `test_increment_count_returns_one_for_new_item`: calls `increment_count` directly, asserts 1.
    - Test `test_increment_count_is_additive`: two calls return 1 then 2.
    - _Requirements: 8.1, 12.7_

- [x] 4. Checkpoint — ensure backend tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Fix CORS policy in the SAM template
  - [x] 5.1 Update `aws/backend-view-counter.yml`: change `Cors.AllowOrigin` from `"'*'"` to `!Sub "'${WebPageOrigin}'"`. Update both `DEFAULT_4XX` and `DEFAULT_5XX` `GatewayResponses` CORS headers to use the same `!Sub` substitution.
    - _Requirements: 2.1, 2.3, 2.4_

- [x] 6. Scope the view counter to `HomePage` and clean up `Layout`
  - [x] 6.1 Create `frontend/src/components/home/useViewCounter.ts` — a custom hook that calls `incrementPageView` from `lib/viewCounterApi` on mount and returns the result as `number | null`. Include a cancellation flag to prevent state updates after unmount.
    - _Requirements: 3.1, 3.5, 11.3_
  - [x] 6.2 Rename `frontend/src/pages/HomePage.jsx` → `HomePage.tsx`. Update it to call `useViewCounter("home")` and pass the returned `viewCount` as a prop to `<ViewCounter />`. Remove any counter-related imports from the old file.
    - _Requirements: 3.1, 3.2, 10.3, 11.4_
  - [x] 6.3 Rename `frontend/src/components/home/ViewCounter.jsx` → `ViewCounter.tsx`. Declare `interface ViewCounterProps { viewCount: number | null }` and accept `viewCount` as a prop instead of reading from `useOutletContext`. Render `viewCount ?? "—"`.
    - _Requirements: 3.4, 11.4, 11.5_
  - [x] 6.4 Rename `frontend/src/Layout.jsx` → `Layout.tsx`. Remove both view-counter `useEffect` blocks, `viewCount` state, and the `useOutletContext` counter pass. `Layout` retains only the body-class effect and the `<Header /> + <Outlet />` render.
    - _Requirements: 3.3, 10.2, 11.4_

- [x] 7. Fix CSS class toggling in `Layout.tsx`
  - [x] 7.1 In `frontend/src/Layout.tsx`, replace `document.body.setAttribute("location", pageName)` with `document.body.classList.add(pageName)` and the cleanup `removeAttribute` with `classList.remove(pageName)`.
    - _Requirements: 9.1, 9.2_
  - [x] 7.2 Audit `frontend/src/assets/stylesheets/default.css` and all four page stylesheets (`home.css`, `resume.css`, `projects.css`, `posts.css`) for `body[location="..."]` selectors and replace them with `body.<pageName>` class selectors.
    - _Requirements: 9.3, 9.4_

- [x] 8. Checkpoint — verify frontend builds with no TypeScript errors
  - Run `npm run build` from `frontend/`. Ensure all renamed `.tsx` files compile cleanly. Ask the user if questions arise.

- [x] 9. Remove PII from the JS bundle
  - [x] 9.1 Remove `email`, `phone`, and `location.address` string literals from `frontend/src/data/ResumeData.js`. Replace them with `import.meta.env.VITE_CONTACT_EMAIL ?? ""`, `import.meta.env.VITE_CONTACT_PHONE ?? ""`, and `import.meta.env.VITE_CONTACT_ADDRESS ?? ""`.
    - _Requirements: 5.1, 5.3_
  - [x] 9.2 Add `VITE_CONTACT_EMAIL=`, `VITE_CONTACT_PHONE=`, and `VITE_CONTACT_ADDRESS=` placeholder entries to `frontend/.env.development`, `frontend/.env.qa`, and `frontend/.env.production`.
    - _Requirements: 5.2, 5.4_
  - [x] 9.3 Add `vite_contact_email`, `vite_contact_phone`, and `vite_contact_address` to the Ansible Vault-encrypted variable file. Update `aws/playbook/build-n-upload-frontend.yml` to pass these as environment variables to the `npm run build` command.
    - _Requirements: 5.2, 5.5_

- [x] 10. Rewrite the mock backend for API parity
  - [x] 10.1 Rewrite `mock_backend/mock-server.py` to route on `page_id` using the path `/views/{page_id}` (parsed via `urllib.parse`). Maintain a per-`page_id` counter dict. POST increments by 1 (ignores body content). GET returns current count (0 for unknown `page_id`). Unknown paths return 404 JSON. Malformed POST body returns 400 JSON.
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

- [x] 11. Switch CI/CD to OIDC authentication
  - [x] 11.1 Add an `aws-actions/configure-aws-credentials@v4` step to `.github/workflows/deploy-template.yml` using `role-to-assume: ${{ vars.AWS_DEPLOY_ROLE_ARN }}` and `aws-region: ${{ vars.AWS_REGION }}`. Place this step immediately after the checkout step and before all Ansible steps. Remove any `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` secret references.
    - _Requirements: 7.1, 7.3_
  - [x] 11.2 Document the required IAM OIDC role (trust policy scoped to `repo:Bkekule/cloud-resume-challenge:*`, required permissions, and setup instructions) in `aws/README.md`. Include the GitHub OIDC provider URL (`token.actions.githubusercontent.com`) and the `sub` condition format.
    - _Requirements: 7.2, 7.5_
  - [x] 11.3 Remove AWS IAM access key variables from the Ansible Vault file. Update any Ansible tasks that explicitly reference `aws_access_key` / `aws_secret_key` variables to rely on ambient environment credentials instead.
    - _Requirements: 7.3, 7.4_

- [x] 12. Wire test suites into CI and install frontend test dependencies
  - [x] 12.1 Add `pytest` and `moto[dynamodb]` to a new `aws/requirements-test.txt`. Add a `pytest aws/tests/ -v` step to `deploy-template.yml` that runs after Python dependency installation and before any deploy step.
    - _Requirements: 8.4, 8.5_
  - [x] 12.2 Add a `pytest render_data/tests/ -v` step to `deploy-template.yml` that runs after Python dependency installation and before any deploy step. Ensure `pytest` is listed in `render_data/requirements.txt`.
    - _Requirements: 8.4, 8.5_
  - [x] 12.3 Install `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, and `msw` as dev dependencies in `frontend/package.json`. Add a `"test": "vitest --run"` script.
    - _Requirements: 8.4_
  - [x] 12.4 Add an `npx vitest --run` step to `deploy-template.yml` that runs from the `frontend/` directory before any deploy step.
    - _Requirements: 8.5_
  - [x] 12.5 Add a `git diff --exit-code frontend/src/data/blogsData.json frontend/src/data/projectsData.json` step in `deploy-template.yml` immediately after the `invoke` content generation steps. On failure, print an error message instructing the developer to run the pipeline locally and commit the result. This step runs before the frontend build step.
    - The `invoke` commands must run inside a Python virtual environment: create `render_data/.venv` with `python -m venv .venv`, install dependencies with `.venv/bin/pip install -r requirements.txt`, then run `invoke` via `.venv/bin/invoke convert-blogs-markdown-to-html` and `.venv/bin/invoke convert-projects-markdown-to-html`. The same venv approach applies anywhere these commands are executed locally or in CI.
    - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [x] 13. Write backend Lambda integration tests
  - [x] 13.1 Create `aws/tests/test_view_counter.py`. Add a `pytest` fixture that creates a mocked DynamoDB table using `moto` and patches the Lambda's `table` reference.
    - _Requirements: 8.1_
  - [x] 13.2 Write property test for atomic counter — Property 1: for any sequence of N POST requests to `/views/{page_id}`, the final count equals N regardless of request body content.
    - **Property 1: Sequential POSTs produce count equal to N**
    - **Validates: Requirements 1.1, 1.4, 1.5**
    - _Requirements: 8.1_
  - [x] 13.3 Write test `test_get_returns_zero_for_new_page` — GET on a new `page_id` returns status 200 and `{"count": 0}`.
    - _Requirements: 8.1_
  - [x] 13.4 Write test `test_post_increments_from_zero` — POST on a new `page_id` returns status 200 and `{"count": 1}`.
    - _Requirements: 8.1_
  - [x] 13.5 Write test `test_post_increments_existing` — two sequential POSTs return `{"count": 1}` then `{"count": 2}`.
    - _Requirements: 8.1_
  - [x] 13.6 Write test `test_post_ignores_body_count` — POST with `{"count": 999}` in body still returns `{"count": 1}`.
    - _Requirements: 8.1, 1.4_
  - [x] 13.7 Write test `test_get_after_post` — GET after a POST returns the incremented value.
    - _Requirements: 8.1_
  - [x] 13.8 Write test `test_method_not_allowed` — PUT request returns status 405.
    - _Requirements: 8.1_

- [x] 14. Write frontend component tests
  - [x] 14.1 Create `frontend/src/components/home/ViewCounter.test.tsx`. Write test: renders the numeric count when provided as a prop. Write test: renders `"—"` when `viewCount` prop is `null`.
    - _Requirements: 8.2_
  - [x] 14.2 Create `frontend/src/components/home/useViewCounter.test.ts`. Write test: hook calls `POST /views/home` on mount. Write test: hook sets `viewCount` from the response `count` field. Write test: hook sets `viewCount` to `0` on fetch error.
    - _Requirements: 8.2_
  - [x] 14.3 Create `frontend/src/pages/HomePage.test.tsx`. Write test: `<ViewCounter>` is present in the rendered output. Write test: the counter POST endpoint is called on mount.
    - _Requirements: 8.2_
  - [x] 14.4 Create `frontend/src/Layout.test.tsx`. Write test: no counter fetch is made on mount. Write test: body class is set to `"home"` when route is `/`. Write test: body class is removed on unmount.
    - _Requirements: 8.2, 9.1, 9.2_

- [x] 15. Write content pipeline tests
  - [x] 15.1 Create `render_data/tests/__init__.py` (empty) and `render_data/tests/test_tasks.py`.
    - All `render_data` Python work (running tests, running `invoke` tasks) must be done inside a virtual environment: `python -m venv render_data/.venv && render_data/.venv/bin/pip install -r render_data/requirements.txt`. Run pytest as `render_data/.venv/bin/pytest render_data/tests/ -v`.
    - _Requirements: 8.3_
  - [x] 15.2 Write test `test_valid_markdown_produces_correct_json` — a single `.md` file with YAML frontmatter and body content produces a JSON array with one entry containing the expected keys and a non-empty `body_html`.
    - _Requirements: 8.3_
  - [x] 15.3 Write test `test_multiple_files_all_included` — two `.md` files produce a JSON array with two entries.
    - _Requirements: 8.3_
  - [x] 15.4 Write test `test_missing_optional_frontmatter_field` — a file without an optional frontmatter field does not raise an exception and produces a JSON entry without that key.
    - _Requirements: 8.3_

- [x] 16. Final checkpoint — ensure all tests pass
  - Run `pytest aws/tests/ -v`, `render_data/.venv/bin/pytest render_data/tests/ -v` (inside the render_data venv), and `vitest --run` from `frontend/`. Ensure all tests pass. Ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP.
- Tasks 1 and 2 (TypeScript setup and `viewCounterApi.ts`) are prerequisites for all new `.ts`/`.tsx` files — complete them first.
- Task 3.1 (Lambda helper extraction) must follow Task 3.1's atomic counter rewrite — both are in the same task to keep the file consistent.
- Group 9 (PII removal) requires coordination with the Ansible Vault update before deploying to any environment; otherwise the resume contact section will render empty.
- Group 11 (OIDC) requires the operator to create the IAM OIDC provider and role in AWS before the workflow change is merged. The `AWS_DEPLOY_ROLE_ARN` GitHub Actions variable must be set per environment.
- Property tests (Properties 1 and 6) validate universal correctness invariants; unit tests validate specific examples and edge cases. Both are complementary.
- **Content pipeline (`render_data/`)**: All `invoke` commands and `pytest` runs for the content pipeline must execute inside a dedicated virtual environment. Create it with `python -m venv render_data/.venv`, install with `render_data/.venv/bin/pip install -r render_data/requirements.txt`, then run commands as `render_data/.venv/bin/invoke ...` and `render_data/.venv/bin/pytest ...`. This applies both locally and in CI.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["2.1", "3.1", "3.2", "5.1", "7.1", "9.1", "10.1", "11.1", "11.2", "11.3", "12.3", "12.5", "15.1"] },
    { "id": 2, "tasks": ["2.2", "3.3", "6.1", "7.2", "9.2", "12.1", "12.2", "12.4", "13.1"] },
    { "id": 3, "tasks": ["6.2", "6.3", "6.4", "9.3", "13.2", "13.3", "13.4", "13.5", "13.6", "13.7", "13.8"] },
    { "id": 4, "tasks": ["14.1", "14.2", "14.3", "14.4", "15.2", "15.3", "15.4"] }
  ]
}
```
