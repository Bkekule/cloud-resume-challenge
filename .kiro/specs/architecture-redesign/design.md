# Design Document: Architecture Redesign

## Overview

This document describes the technical approach for each of the twelve architectural fixes. Changes are grouped by layer: Backend (Lambda + DynamoDB), Frontend (React), Infrastructure (SAM / CloudFormation), CI/CD (GitHub Actions), and Tooling (mock server, content pipeline).

No new AWS services are introduced. The existing stack (Lambda, API Gateway, DynamoDB, S3, CloudFront, Route 53) is preserved.

---

## Architecture

The overall architecture is unchanged: a React SPA hosted on S3/CloudFront calls a REST API backed by API Gateway → Lambda → DynamoDB. The redesign corrects the security, correctness, and maintainability issues within that existing shape.

```
Browser (React SPA)
  │
  ├── POST /views/{page_id}  ──►  API Gateway (CORS enforced here)
  │                                    │
  │                                    ▼
  │                               Lambda (atomic UpdateItem)
  │                                    │
  │                                    ▼
  │                               DynamoDB (page_id → count)
  │
  └── Static assets ◄── S3 / CloudFront
                         (JS bundle contains no PII)

GitHub Actions (OIDC → IAM Role → AWS APIs)
```

---

## Components and Interfaces

### Backend: `view-counter-function.py`

**GET `/views/{page_id}`**
- Delegates to `get_count(table, page_id)` — reads item from DynamoDB with `get_item(Key={"page_id": page_id})`
- Returns `{"count": <int>}` (0 if item does not exist)
- No CORS headers in response (handled by API Gateway)

**POST `/views/{page_id}`**
- Delegates to `increment_count(table, page_id)` — calls `update_item` with `UpdateExpression="ADD #cnt :inc"`, `ExpressionAttributeValues={":inc": Decimal(1)}`, `ReturnValues="UPDATED_NEW"`
- Returns `{"count": <int>}` from `response["Attributes"]["count"]`
- Request body is not read or validated
- No CORS headers in response

**Extracted helper functions**

`lambda_handler` is a thin dispatcher. DynamoDB logic lives in two module-level functions:

```python
def get_count(table, page_id: str) -> int:
    response = table.get_item(Key={"page_id": page_id})
    return int(response.get("Item", {}).get("count", 0))

def increment_count(table, page_id: str) -> int:
    response = table.update_item(
        Key={"page_id": page_id},
        UpdateExpression="ADD #cnt :inc",
        ExpressionAttributeNames={"#cnt": "count"},
        ExpressionAttributeValues={":inc": Decimal(1)},
        ReturnValues="UPDATED_NEW",
    )
    return int(response["Attributes"]["count"])

def lambda_handler(event: dict, context) -> dict:
    page_id = event["pathParameters"]["page_id"]
    method = event["httpMethod"]
    if method == "GET":
        count = get_count(table, page_id)
        return {"statusCode": 200, "body": json.dumps({"count": count})}
    elif method == "POST":
        count = increment_count(table, page_id)
        return {"statusCode": 200, "body": json.dumps({"count": count})}
    return {"statusCode": 405, "body": json.dumps({"error": "Method not allowed"})}
```

**Removed from Lambda**
- `ALLOWED_ORIGINS` list
- `allowed_origin` computation
- All `Access-Control-Allow-Origin` headers in return dicts
- OPTIONS handler (API Gateway handles preflight)

### Frontend: `useViewCounter` hook

New file: `frontend/src/components/home/useViewCounter.ts`

Imports from `viewCounterApi.ts` instead of containing fetch logic inline:

```ts
import { useState, useEffect } from "react";
import { incrementPageView } from "lib/viewCounterApi";

export function useViewCounter(pageId: string): number | null {
  const [viewCount, setViewCount] = useState<number | null>(null);
  useEffect(() => {
    let cancelled = false;
    incrementPageView(pageId)
      .then((count) => { if (!cancelled) setViewCount(count); })
      .catch(() => { if (!cancelled) setViewCount(0); });
    return () => { cancelled = true; };
  }, [pageId]);
  return viewCount;
}
```

### Frontend: `viewCounterApi.ts`

New file: `frontend/src/lib/viewCounterApi.ts`

A pure TypeScript module with no React imports. Contains all fetch logic, URL construction, and response parsing:

```ts
const BASE_URL = import.meta.env.VITE_COUNTER_ENDPOINT as string;

export function buildCounterUrl(pageId: string): string {
  return `${BASE_URL}/${pageId}`;
}

export function parseCountResponse(data: unknown): number {
  if (typeof data === "number") return data;
  if (data !== null && typeof data === "object") {
    const obj = data as Record<string, unknown>;
    const val = obj["count"] ?? obj["value"];
    const n = Number(val);
    if (Number.isFinite(n)) return n;
  }
  return 0;
}

export async function incrementPageView(pageId: string): Promise<number> {
  const res = await fetch(buildCounterUrl(pageId), { method: "POST" });
  const json: unknown = await res.json();
  return parseCountResponse(json);
}
```

### Frontend: `ViewCounter.tsx`

Accepts `viewCount` as a prop via a typed interface. No longer uses `useOutletContext`.

```tsx
interface ViewCounterProps { viewCount: number | null }

export default function ViewCounter({ viewCount }: ViewCounterProps) {
  return (
    <div className="view-counter">
      <span className="view-logo"><EyeIcon size={24} /></span>
      <span className="view-count">{viewCount ?? "—"}</span>
    </div>
  );
}
```

### Frontend: `HomePage.tsx`

Calls `useViewCounter("home")` and passes result to `<ViewCounter>`.

### Frontend: `Layout.tsx`

After changes, `Layout` contains only:
1. A single `useEffect` that toggles a CSS class on `document.body` based on the current route.
2. The JSX render: `<Header />` + `<Outlet />` (no context value passed).

### Frontend: TypeScript Setup

**`frontend/tsconfig.json`**

```json
{
  "compilerOptions": {
    "jsx": "react-jsx",
    "strict": true,
    "moduleResolution": "bundler"
  }
}
```

- Vite handles TypeScript compilation via esbuild — no separate `tsc` build step is needed.
- `@types/react` and `@types/react-dom` are already present in `devDependencies`; no additional type packages are required for files touched by this spec.

**Path alias — `lib`**

The `lib` alias (`src/lib`) must be added to `vite.config.js` alongside the existing aliases so that `import { incrementPageView } from "lib/viewCounterApi"` resolves correctly:

```js
resolve: {
  alias: {
    comps: path.resolve(__dirname, "src/components"),
    css:   path.resolve(__dirname, "src/assets/stylesheets"),
    data:  path.resolve(__dirname, "src/data"),
    imgs:  path.resolve(__dirname, "src/assets/images"),
    pages: path.resolve(__dirname, "src/pages"),
    lib:   path.resolve(__dirname, "src/lib"),   // ← new
  },
},
```

### Infrastructure: `backend-view-counter.yml`

CORS configuration change:
```yaml
Cors:
  AllowOrigin: !Sub "'${WebPageOrigin}'"
  AllowMethods: "'GET,POST,OPTIONS'"
  AllowHeaders: "'Content-Type'"

GatewayResponses:
  DEFAULT_4XX:
    ResponseParameters:
      Headers:
        Access-Control-Allow-Origin: !Sub "'${WebPageOrigin}'"
  DEFAULT_5XX:
    ResponseParameters:
      Headers:
        Access-Control-Allow-Origin: !Sub "'${WebPageOrigin}'"
```

### CI/CD: `deploy-template.yml`

New steps added (in order):
1. `aws-actions/configure-aws-credentials@v4` (OIDC) — before all Ansible steps
2. `pytest aws/tests/ -v` — after dependency install, before deploy
3. `pytest render_data/tests/ -v` — after dependency install, before deploy
4. `npx vitest --run` (from `frontend/`) — after dependency install, before deploy
5. `git diff --exit-code` on generated JSON files — after `invoke` steps, before build

### Mock Server: `mock_backend/mock-server.py`

Rewritten to mirror the real API:
- Routes on `/views/{page_id}` using `urllib.parse`
- Per-`page_id` counter dict
- POST increments by 1, ignores body content
- GET returns current count (0 for unknown `page_id`)
- Unknown paths → 404 JSON
- Malformed POST body → 400 JSON

---

## Data Models

### DynamoDB Item

```
{
  "page_id": String  (partition key, e.g. "home")
  "count":   Number  (integer, starts at 1 on first POST)
}
```

No schema change. The `UpdateItem ADD` expression creates the item with `count=1` on first POST if it does not exist.

### Environment Variables (Frontend)

New variables added to all `.env.*` files:

| Variable | Purpose | Committed value |
|---|---|---|
| `VITE_CONTACT_EMAIL` | Resume contact email | `""` (empty placeholder) |
| `VITE_CONTACT_PHONE` | Resume contact phone | `""` (empty placeholder) |
| `VITE_CONTACT_ADDRESS` | Resume contact address | `""` (empty placeholder) |

Real values injected at build time from Ansible Vault.

### Ansible Vault Variables (new)

| Variable | Used by |
|---|---|
| `vite_contact_email` | Frontend build step |
| `vite_contact_phone` | Frontend build step |
| `vite_contact_address` | Frontend build step |

Existing AWS IAM key variables removed from vault.

---

## Error Handling

| Scenario | Current behaviour | New behaviour |
|---|---|---|
| POST body contains `{"count": 999}` | Lambda sets count to 999 | Lambda ignores body; count increments by 1 |
| POST to unknown `page_id` | Creates item with client-supplied count | Creates item with count=1 |
| GET on unknown `page_id` | Returns 0 | Returns 0 (unchanged) |
| Fetch error in `useViewCounter` | `viewCount` set to 0 | `viewCount` set to 0 (unchanged) |
| Malformed POST body to mock server | Unhandled exception | Returns 400 JSON |
| Unknown route to mock server | Unhandled | Returns 404 JSON |
| VITE_CONTACT_* env var missing | N/A (was hardcoded) | Falls back to `""` via `?? ""` |
| OIDC role assumption fails | N/A (used static keys) | GitHub Actions step fails with clear error |

---

## Testing Strategy

### Backend (`aws/tests/`)
- Framework: `pytest` + `moto[dynamodb]`
- Each test creates a fresh mocked DynamoDB table via a `pytest` fixture
- Tests call `lambda_handler` directly with synthetic API Gateway event dicts
- No network calls; fully offline

**Business Logic Unit Tests**
- `aws/tests/test_counter_helpers.py` — tests `get_count` and `increment_count` directly with a mocked `table` object (using `moto`); no `lambda_handler` call, no API Gateway event dict required

### Frontend (`frontend/src/`)
- Framework: `vitest` + `@testing-library/react` + `msw` (Mock Service Worker) for fetch interception
- Tests render components in a jsdom environment
- MSW handlers intercept `POST /views/home` and return `{"count": 42}`
- Layout tests use `MemoryRouter` with controlled `initialEntries` to test route-based class toggling

**Business Logic Unit Tests**
- `frontend/src/lib/viewCounterApi.test.ts` — tests `parseCountResponse` and `buildCounterUrl` directly with plain JS values; no React, no MSW, no DOM required
- `parseCountResponse` test cases: numeric input, object with `count` key, object with `value` key, `null`/`undefined` input → `0`, non-finite number → `0`

### Content Pipeline (`render_data/tests/`)
- Framework: `pytest` with `tmp_path` fixture
- Tests call `convert_markdown_to_html` directly with temporary input/output paths
- No file system side effects outside `tmp_path`

### CI Integration
All three test suites run in `deploy-template.yml` before any deploy step. A failure in any suite blocks the deployment.

---

## Correctness Properties

Property 1: For any sequence of N POST requests to `/views/{page_id}`, the final count returned equals N, regardless of concurrency or request body content.
**Validates: Requirements 1.1, 1.4, 1.5**

Property 2: For any value of `WebPageOrigin` parameter, the API Gateway CORS `AllowOrigin` header in all responses equals exactly that value — never `*`.
**Validates: Requirements 2.1, 2.3, 2.4**

Property 3: For any `page_id` value A and a different `page_id` value B, a POST to `/views/A` does not change the count for `/views/B`.
**Validates: Requirements 3.2, 3.5**

Property 4: A production Vite build with empty `VITE_CONTACT_*` env vars produces a JS bundle that contains no phone number, email address, or street address strings from `ResumeData.js`.
**Validates: Requirements 5.1, 5.5**

Property 5: For any valid `page_id`, the sequence GET → POST → GET against the mock server returns counts `(n, n+1, n+1)` where `n` is the count before the POST — matching the behaviour of the real Lambda.
**Validates: Requirements 6.1, 6.2, 6.3**

Property 6: For any input value passed to `parseCountResponse`, the return value is always a finite integer ≥ 0 — never `NaN`, `Infinity`, or a non-number type.
**Validates: Requirements 12.2, 12.3**
