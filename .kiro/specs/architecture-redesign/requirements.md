# Requirements Document

## Introduction

Address ten identified architectural issues in the Cloud Resume Challenge codebase, and migrate the frontend to TypeScript. The changes span the Lambda backend, React frontend, CI/CD pipeline, infrastructure-as-code, and local development tooling. The primary goal is a secure, correct, maintainable, and well-tested system without changing the user-facing product behaviour. The secondary goal is to adopt TypeScript across all new and modified frontend files for better contract enforcement and type safety. The tertiary goal is to enforce a clear separation between business logic and framework integration so that pure logic functions are independently unit-testable without requiring a DOM, a React render, or an API Gateway event fixture.

---

## Requirements

### 1. Secure View Counter — Atomic Server-Side Increment

**User Story:** As the site owner, I want the view counter to be tamper-proof so that visitor counts reflect real page views and cannot be inflated by a malicious client.

#### Acceptance Criteria

- 1.1 The Lambda POST handler uses a DynamoDB `UpdateItem` with `ADD` expression to atomically increment the count by 1; it never reads a count value from the request body.
- 1.2 The Lambda GET handler returns the current count from DynamoDB without modifying it.
- 1.3 The frontend calls POST to increment and reads the returned count from the response; it never computes or sends a count value.
- 1.4 Any request body sent to the POST endpoint is ignored by the Lambda; the increment is always exactly 1.
- 1.5 The DynamoDB item is initialised to 0 on first write if it does not yet exist (upsert behaviour via `UpdateItem`).

---

### 2. Consistent CORS Policy

**User Story:** As the site owner, I want a single, authoritative CORS policy so that origin restrictions are actually enforced and there is no dead code.

#### Acceptance Criteria

- 2.1 API Gateway is configured with a specific allowed origin per environment (matching `WEB_PAGE_ORIGIN`) instead of the wildcard `'*'`.
- 2.2 The Lambda function no longer contains origin-validation logic; CORS is handled entirely at the API Gateway layer.
- 2.3 The SAM template `Cors.AllowOrigin` value is parameterised and set to the environment-specific origin for each deployment.
- 2.4 The `GatewayResponses` headers in the SAM template also use the parameterised origin value.

---

### 3. Per-Page View Counter Scoping

**User Story:** As the site owner, I want each page to have its own view count so that the counter reflects visits to a specific page, not the entire site.

#### Acceptance Criteria

- 3.1 The view counter fetch and increment logic is moved out of `Layout.jsx` and into `HomePage.jsx` (or a dedicated hook used only by `HomePage`).
- 3.2 The counter calls the endpoint with the `page_id` path parameter set to `"home"` (e.g. `POST /views/home`).
- 3.3 `Layout.jsx` no longer contains any view counter state or fetch logic.
- 3.4 The `viewCount` value is no longer passed through `useOutletContext`; `ViewCounter` reads it from local state within `HomePage` or a hook.
- 3.5 Adding a counter to another page in the future requires only adding the hook call to that page — no changes to `Layout`.

---

### 4. CI-Enforced Content Pipeline

**User Story:** As a content author, I want the CI pipeline to fail if committed JSON data files are out of sync with their Markdown sources so that stale content never reaches production.

#### Acceptance Criteria

- 4.1 The CI workflow runs `invoke convert-blogs-markdown-to-html` and `invoke convert-projects-markdown-to-html` and then checks whether the resulting JSON files differ from the committed versions.
- 4.2 If any JSON file differs, the CI job fails with a clear error message instructing the developer to run the pipeline locally and commit the updated JSON.
- 4.3 The check runs before the frontend build step so a stale-content failure is caught early.
- 4.4 The existing behaviour of regenerating JSON in CI (for the actual build artefact) is preserved; the check is additive.

---

### 5. PII Removed from JS Bundle

**User Story:** As the site owner, I want my phone number, email address, and physical address to not be shipped in the public JavaScript bundle so that they are not trivially scraped.

#### Acceptance Criteria

- 5.1 Phone number, email address, and physical address are removed from `ResumeData.js`.
- 5.2 These values are stored as Vite environment variables (in `.env.*` files, which are already gitignored for secrets or handled via Ansible Vault injection at build time).
- 5.3 The resume page reads contact details from `import.meta.env` at runtime and renders them identically to the current UI.
- 5.4 The `.env.*` files committed to the repo contain placeholder values; real values are injected by the CI/CD pipeline from Ansible Vault-encrypted variables.
- 5.5 No PII appears in the compiled JS bundle in a production build.

---

### 6. Mock Backend Parity

**User Story:** As a developer, I want the local mock server to behave identically to the real API so that local development accurately reflects production behaviour.

#### Acceptance Criteria

- 6.1 The mock server routes on `page_id` using the same URL structure as the real API: `GET /views/{page_id}` and `POST /views/{page_id}`.
- 6.2 The mock server ignores any `count` field in the POST request body and increments its in-memory counter by 1 atomically.
- 6.3 The mock server maintains a separate in-memory counter per `page_id`.
- 6.4 The mock server returns a 404 JSON response for unrecognised routes.
- 6.5 The mock server validates that the POST body is valid JSON; it returns a 400 response if the body is missing or malformed.

---

### 7. OIDC-Based CI/CD Authentication

**User Story:** As the site owner, I want the CI/CD pipeline to authenticate to AWS using short-lived OIDC tokens instead of long-lived IAM credentials so that there are no persistent secrets that can be leaked or rotated.

#### Acceptance Criteria

- 7.1 The GitHub Actions workflow uses the `aws-actions/configure-aws-credentials` action with `role-to-assume` and OIDC instead of `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` secrets.
- 7.2 An IAM role with a trust policy scoped to the specific GitHub repository and branch/tag conditions is documented (CloudFormation or instructions) for the operator to create.
- 7.3 Long-lived AWS IAM access key credentials are removed from the Ansible Vault file and from GitHub Actions secrets.
- 7.4 The Ansible playbooks that currently use IAM key credentials are updated to rely on the ambient credentials provided by the OIDC role assumption.
- 7.5 The deployment still works for all three environments (dev, qa, prod) with appropriate role scoping per environment.

---

### 8. Test Suite

**User Story:** As a developer, I want a comprehensive test suite so that regressions are caught automatically before any change reaches production.

#### Acceptance Criteria

- 8.1 The Lambda function has pytest unit tests covering: GET returns current count, POST atomically increments by 1, POST ignores any body count value, unknown `page_id` returns 0, and method-not-allowed returns 405.
- 8.2 The React frontend has Vitest + React Testing Library tests covering: `ViewCounter` renders the count, `ViewCounter` renders `"—"` when count is null, `HomePage` calls the counter endpoint on mount, `Layout` does not call the counter endpoint, and the CSS class toggling in `Layout` sets the correct class per route. Test files for React components use the `.tsx` extension; test files for non-JSX modules (e.g. `useViewCounter`) use the `.ts` extension.
- 8.3 The content pipeline has a pytest test covering: valid Markdown with frontmatter produces correct JSON output, and missing frontmatter fields produce a predictable error or are handled gracefully.
- 8.4 All tests are runnable with a single command per layer (`pytest` for backend/pipeline, `vitest --run` for frontend).
- 8.5 The CI workflow runs all test suites before the deploy steps; a test failure blocks deployment.
- 8.6 Unit tests for pure business logic functions (e.g. response parsing, URL construction, DynamoDB operation helpers) call those functions directly with plain inputs; they do not use React Testing Library render calls or construct API Gateway event dictionaries.

---

### 9. CSS Class Toggling for Page Theming

**User Story:** As a developer, I want page-specific body styling to use CSS class toggling instead of a custom DOM attribute so that the approach is idiomatic and robust.

#### Acceptance Criteria

- 9.1 `Layout.jsx` replaces `document.body.setAttribute("location", pageName)` with `document.body.classList.add(pageName)`.
- 9.2 The corresponding cleanup in the `useEffect` return removes the class with `document.body.classList.remove(pageName)`.
- 9.3 All CSS selectors that currently target `body[location="..."]` are updated to target `body.<pageName>` class selectors.
- 9.4 Visual behaviour is identical to the current implementation across all pages.

---

### 10. ViewCounter Ownership — Move to HomePage

**User Story:** As a developer, I want the view counter logic to live in the component that actually uses it so that `Layout` remains a pure structural wrapper.

#### Acceptance Criteria

- 10.1 This requirement is satisfied by the implementation of Requirement 3 (per-page scoping). The two requirements share the same code change.
- 10.2 `Layout.jsx` contains no view-counter-related imports, state, or effects after the change.
- 10.3 `HomePage.jsx` owns the counter fetch lifecycle (mount → fetch+increment → display → unmount cleanup).

---

### 11. TypeScript Migration

**User Story:** As a developer, I want all new and modified frontend files to use TypeScript so that the codebase has consistent type safety and contract enforcement going forward.

#### Acceptance Criteria

- 11.1 A `tsconfig.json` is added to `frontend/` with settings appropriate for a Vite + React project (`"jsx": "react-jsx"`, `"strict": true`, `"moduleResolution": "bundler"`).
- 11.2 `@types/react` and `@types/react-dom` are confirmed present in `devDependencies` (they are already listed); no additional type packages are required unless a new dependency lacks bundled types.
- 11.3 The new `useViewCounter` hook is created as `useViewCounter.ts` (not `.js`); it exports a typed return value of `number | null`.
- 11.4 All React component files touched by this spec (`Layout.jsx`, `ViewCounter.jsx`, `HomePage.jsx`) are renamed to `.tsx` as part of the change that modifies them.
- 11.5 The `ViewCounter` component declares a typed props interface: `interface ViewCounterProps { viewCount: number | null }`.
- 11.6 New test files for React components use the `.tsx` extension; new test files for non-JSX modules use the `.ts` extension.
- 11.7 THE Frontend Build SHALL produce no TypeScript compiler errors for any file created or modified by this spec.
- 11.8 Existing `.jsx` / `.js` files that are not touched by this spec are not required to be migrated; migration is scoped to files modified as part of this spec.

---

### 12. Separation of Business Logic from Framework Integration

**User Story:** As a developer, I want business logic to be isolated from framework integration code so that pure functions are independently unit-testable without requiring a DOM, a React render, or an API Gateway event fixture.

#### Acceptance Criteria

- 12.1 THE Frontend SHALL contain no raw `fetch` calls, data transformation logic, or URL construction inside React component files (`.jsx` / `.tsx`); those responsibilities belong exclusively to hook or utility files.
- 12.2 Pure frontend logic functions (data transformation, URL construction, API response parsing) SHALL reside in plain `.ts` files that contain no `import` statements referencing React or any React hook.
- 12.3 WHEN the Lambda POST response is received, THE response-parsing logic (numeric coercion from the API response body) SHALL be extracted to a typed pure function in a `.ts` file that accepts a plain value and returns `number`; it SHALL NOT reference any React API.
- 12.4 THE `lambda_handler` function SHALL act as a thin dispatcher: it parses the incoming API Gateway event, delegates to a business logic function, and returns the formatted response; it SHALL contain no DynamoDB operation logic inline.
- 12.5 THE DynamoDB increment and get operations SHALL be implemented as separate Python functions that accept a `table` object and a `page_id` string; they SHALL be callable in tests without constructing an API Gateway event dictionary.
- 12.6 WHEN a pure business logic function exists on the frontend, THE Test Suite SHALL include at least one unit test for that function that imports and calls it directly with a plain JavaScript value — no `render`, no `screen`, and no MSW handler required.
- 12.7 WHEN a DynamoDB helper function exists on the backend, THE Test Suite SHALL include at least one pytest test that calls that function directly with a mocked `table` object — no `lambda_handler` invocation and no API Gateway event dict required.

---

## Glossary

| Term | Definition |
|------|------------|
| `page_id` | DynamoDB partition key and URL path parameter identifying a specific page (e.g. `"home"`) |
| OIDC | OpenID Connect — used here for keyless GitHub Actions → AWS authentication |
| Atomic increment | A DynamoDB `UpdateItem ADD` operation that increments a counter without a read-modify-write race condition |
| PII | Personally Identifiable Information — phone, email, and address in this context |
| Ansible Vault | Encrypted YAML files committed to the repo; decrypted at deploy time using a password injected via GitHub Actions secret |
| TypeScript | A statically-typed superset of JavaScript; source files use `.ts` (non-JSX) or `.tsx` (JSX) extensions and are compiled to JavaScript by Vite/esbuild at build time |
| `tsconfig.json` | TypeScript compiler configuration file placed at `frontend/tsconfig.json`; controls strict mode, module resolution, and JSX transform settings |
| Business logic layer | Code that implements domain rules (counting, parsing, URL construction) independently of any framework; on the frontend this means plain `.ts` files with no React imports, and on the backend this means Python functions that do not reference the Lambda event structure |
