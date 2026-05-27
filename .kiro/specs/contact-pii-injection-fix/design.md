# Contact PII Injection Fix — Bugfix Design

## Overview

Contact PII (email, phone, address) from Ansible Vault fails to appear in the deployed frontend because the build pipeline sets `VITE_CONTACT_*` environment variables that the frontend no longer reads. In the new four-repo architecture, the frontend imports contact data from a static `resume.json` file — whose contact fields are intentionally empty in the content repo. The fix patches `resume.json` with Vault-sourced values in the Ansible playbook *before* running `npm run build`, keeping PII out of the content repo while ensuring it reaches the final bundle.

## Glossary

- **Bug_Condition (C)**: The condition where the deploy pipeline sets `VITE_CONTACT_*` env vars but the frontend reads contact data from `resume.json` (which has empty strings), resulting in blank contact fields in the built bundle
- **Property (P)**: After the fix, the built frontend bundle contains the actual Vault-sourced contact values (email, phone, address) in the rendered sidebar
- **Preservation**: All non-contact resume data, the local development workflow, the content repo's schema validity, and the overall deploy sequence remain unchanged
- **`resume.json`**: The static JSON file in `frontend/src/data/` that the frontend imports for all resume content including contact fields
- **`build-n-upload-frontend.yml`**: The Ansible playbook in `aws/playbook/` that installs dependencies, builds the frontend, and uploads to S3
- **Vault vars**: `vite_contact_email`, `vite_contact_phone`, `vite_contact_address` — encrypted PII loaded from `aws/playbook/environment/vault.yml`

## Bug Details

### Bug Condition

The bug manifests when the deploy pipeline runs `npm run build` with `VITE_CONTACT_*` environment variables set, but the frontend sources contact data from `resume.json` (a static import) rather than from `import.meta.env.VITE_CONTACT_*`. The env vars are set but never consumed; the JSON file's empty-string contact fields are bundled as-is.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type DeployPipelineExecution
  OUTPUT: boolean

  RETURN input.resumeJson.sidebar.contact.email == ""
         AND input.resumeJson.sidebar.contact.phone == ""
         AND input.resumeJson.sidebar.contact.location.address == ""
         AND input.vaultVars.vite_contact_email != ""
         AND input.vaultVars.vite_contact_phone != ""
         AND input.vaultVars.vite_contact_address != ""
         AND input.frontendSourcesContactFrom == "resume.json"
         AND NOT jsonPatchedBeforeBuild(input)
END FUNCTION
```

### Examples

- **Email missing**: `resume.json` has `"email": ""`, Vault has `vite_contact_email: "boris@example.com"` → built site shows blank email in sidebar
- **Phone missing**: `resume.json` has `"phone": ""`, Vault has `vite_contact_phone: "+1-555-0123"` → built site shows blank phone in sidebar
- **Address missing**: `resume.json` has `"address": ""`, Vault has `vite_contact_address: "Waukee, Iowa"` → built site shows blank location in sidebar
- **All three missing simultaneously**: The most common manifestation — all contact fields are blank on the live site despite Vault containing correct values for all three

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- All non-contact fields in `resume.json` (header, intro, work experience, education, skills, certifications, interests, links) must render correctly from the JSON file without modification
- Local development builds using placeholder/empty contact fields must continue to build successfully without errors
- The content repo's `resume.json` must continue to pass its JSON schema validation with empty-string contact fields
- The deploy pipeline's overall sequence (CloudFormation stacks → frontend build → S3 upload → CloudFront invalidation) must remain unchanged
- The `VITE_CONTACT_*` environment variables may still be set during build (for backward compatibility) but are no longer the mechanism that injects PII

**Scope:**
All inputs that do NOT involve the contact PII injection step should be completely unaffected by this fix. This includes:
- Non-contact resume data flowing from `resume.json` to the bundle
- The content pipeline (`render_data/`) generating `blogsData.json` and `projectsData.json`
- Backend deployment (Lambda, API Gateway, DynamoDB)
- Base infrastructure deployment (Route 53, certificates)
- CloudFront invalidation behavior

## Hypothesized Root Cause

Based on the bug description, the root cause is a **data-flow mismatch** introduced during the monorepo-to-four-repo migration:

1. **Stale injection mechanism**: The Ansible playbook (`build-n-upload-frontend.yml`) still injects contact PII via `VITE_CONTACT_*` environment variables (lines 76-78), which was the correct approach when `ResumeData.ts` read from `import.meta.env`. In the new pipeline, the frontend reads from `resume.json` instead, making the env vars dead code.

2. **Missing pipeline step**: The deploy workflow downloads `resume.json` from the content release and copies it into `frontend/src/data/`, but there is no step between "copy JSON" and "run build" that patches the contact fields with Vault values.

3. **Design constraint conflict**: The content repo correctly omits PII (Requirement 1.8), and the frontend correctly reads from a single JSON file (Requirement 11). But no component bridges the gap — the Vault values exist in the Ansible context but are never written into the JSON file that the frontend actually reads.

4. **No build-time error**: Because `resume.json` has valid empty strings for contact fields, the build succeeds silently. There is no validation step that checks whether contact fields are non-empty in production builds.

## Correctness Properties

Property 1: Bug Condition - Contact PII Injected Into Bundle

_For any_ deploy pipeline execution where the Vault contains non-empty contact values (`vite_contact_email`, `vite_contact_phone`, `vite_contact_address`) and `resume.json` has empty-string contact fields, the fixed playbook SHALL patch `resume.json` with the Vault values before running `npm run build`, resulting in a bundle that contains the actual PII values in the rendered contact section.

**Validates: Requirements 2.1, 2.2, 2.3**

Property 2: Preservation - Non-Contact Data Unchanged

_For any_ deploy pipeline execution, the fixed playbook SHALL produce a `resume.json` where all fields outside of `sidebar.contact.email`, `sidebar.contact.phone`, and `sidebar.contact.location.address` are byte-for-byte identical to the original content-repo-sourced file, preserving all non-contact resume data.

**Validates: Requirements 3.1, 3.3, 3.5**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `aws/playbook/build-n-upload-frontend.yml`

**Location**: Between the "Install dependencies" task and the "Build frontend" task

**Specific Changes**:

1. **Add a JSON patching task**: Insert a new Ansible task that uses `jq` (or a Python one-liner) to write the Vault-sourced contact values into `resume.json` before the build runs. This task should:
   - Read `frontend/src/data/resume.json`
   - Set `.sidebar.contact.email` to `{{ vite_contact_email }}`
   - Set `.sidebar.contact.phone` to `{{ vite_contact_phone }}`
   - Set `.sidebar.contact.location.address` to `{{ vite_contact_address }}`
   - Write the result back to the same file

2. **Preferred implementation using jq**:
   ```yaml
   - name: Inject contact PII from Vault into resume.json
     ansible.builtin.shell: |
       jq --arg email "{{ vite_contact_email }}" \
          --arg phone "{{ vite_contact_phone }}" \
          --arg addr "{{ vite_contact_address }}" \
          '.sidebar.contact.email = $email |
           .sidebar.contact.phone = $phone |
           .sidebar.contact.location.address = $addr' \
          "{{ resume_json_path }}" > "{{ resume_json_path }}.tmp" \
       && mv "{{ resume_json_path }}.tmp" "{{ resume_json_path }}"
     args:
       chdir: "{{ frontend_dir }}"
   ```

3. **Define `resume_json_path` variable**: Add to the `vars` section:
   ```yaml
   resume_json_path: "{{ [frontend_dir, 'src', 'data', 'resume.json'] | path_join }}"
   ```

4. **Add jq availability check**: Ensure `jq` is available on the runner (it is pre-installed on `ubuntu-latest` GitHub Actions runners, but add a guard task):
   ```yaml
   - name: Ensure jq is available
     ansible.builtin.command: jq --version
     changed_when: false
   ```

5. **Keep existing VITE_CONTACT_* env vars** (optional, for backward compatibility): The existing `environment` block on the "Build frontend" task can remain — it does no harm and provides a fallback if any code path still reads `import.meta.env`. Alternatively, it can be removed in a follow-up cleanup.

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Run the Ansible playbook on a test environment with known Vault values and inspect the built bundle to confirm contact fields are empty. Alternatively, simulate the pipeline locally by:
1. Creating a `resume.json` with empty contact fields
2. Setting `VITE_CONTACT_*` env vars
3. Running `npm run build`
4. Inspecting the output bundle for the contact values

**Test Cases**:
1. **Env vars set but JSON empty**: Set `VITE_CONTACT_EMAIL=test@example.com` and build with empty `resume.json` contact fields — verify bundle has empty strings (will demonstrate bug on unfixed code)
2. **All three fields empty**: Confirm all three contact fields (email, phone, address) are empty in the built output despite env vars being set (will demonstrate bug on unfixed code)
3. **JSON pre-patched manually**: Manually edit `resume.json` to have non-empty contact fields and build — verify bundle contains those values (confirms the fix approach will work)
4. **Vault values with special characters**: Test with values containing quotes, ampersands, or unicode to ensure `jq` handles them correctly (may reveal edge cases)

**Expected Counterexamples**:
- Built bundle contains empty strings for contact fields despite `VITE_CONTACT_*` being set
- Confirms root cause: frontend reads from JSON file, not from `import.meta.env`

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed playbook produces a bundle with correct contact values.

**Pseudocode:**
```
FOR ALL input WHERE isBugCondition(input) DO
  result := runFixedPlaybook(input)
  patchedJson := readFile(input.resumeJsonPath)
  ASSERT patchedJson.sidebar.contact.email == input.vaultVars.vite_contact_email
  ASSERT patchedJson.sidebar.contact.phone == input.vaultVars.vite_contact_phone
  ASSERT patchedJson.sidebar.contact.location.address == input.vaultVars.vite_contact_address
  builtBundle := buildFrontend(patchedJson)
  ASSERT bundleContains(builtBundle, input.vaultVars.vite_contact_email)
  ASSERT bundleContains(builtBundle, input.vaultVars.vite_contact_phone)
  ASSERT bundleContains(builtBundle, input.vaultVars.vite_contact_address)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed playbook produces the same result as the original — specifically that non-contact data is unchanged.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  originalJson := readFile(input.resumeJsonPath)
  patchedJson := applyPatch(originalJson, input.vaultVars)
  ASSERT originalJson.header == patchedJson.header
  ASSERT originalJson.intro == patchedJson.intro
  ASSERT originalJson.sidebar.contact.links == patchedJson.sidebar.contact.links
  ASSERT originalJson.sidebar.education == patchedJson.sidebar.education
  ASSERT originalJson.sidebar.skills == patchedJson.sidebar.skills
  ASSERT originalJson.workExperience == patchedJson.workExperience
  ASSERT originalJson.projectsResearch == patchedJson.projectsResearch
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many `resume.json` variants with random non-contact data and verifies the patch only touches the three contact fields
- It catches edge cases like JSON keys with special characters or deeply nested structures
- It provides strong guarantees that the `jq` command does not inadvertently modify other fields

**Test Plan**: Create a Python test using Hypothesis that generates random `resume.json` content, applies the `jq` patch command, and asserts all non-contact fields are unchanged.

**Test Cases**:
1. **Non-contact fields preserved**: Generate random resume data, apply the patch, verify header/intro/education/skills/experience are byte-identical
2. **Contact links preserved**: Verify `sidebar.contact.links` array is not modified by the patch
3. **Google Maps URL preserved**: Verify `sidebar.contact.location.google_url` is not modified
4. **JSON formatting preserved**: Verify the patched file is valid JSON and maintains consistent formatting

### Unit Tests

- Test the `jq` command with various input JSON structures to verify only contact fields are modified
- Test edge cases: empty Vault values, values with special characters (quotes, backslashes, unicode)
- Test with missing `resume.json` fields (graceful failure)
- Test idempotency: running the patch twice produces the same result

### Property-Based Tests

- Generate random `resume.json` content and verify the `jq` patch only modifies the three target fields
- Generate random Vault values (including special characters) and verify they are correctly injected
- Generate random JSON structures and verify the patch command does not corrupt the file

### Integration Tests

- Run the full Ansible playbook on a test environment and verify the deployed site shows correct contact info
- Run the playbook with different environment configurations (dev, qa, prod) and verify consistent behavior
- Verify the CloudFront-invalidated site reflects the patched contact values
