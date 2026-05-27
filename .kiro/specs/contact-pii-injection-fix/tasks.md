# Implementation Plan

## Overview

Fix the contact PII injection bug where email, phone, and address fields from Ansible Vault are not rendered in the deployed frontend. The fix adds a jq-based JSON patching step to `aws/playbook/build-n-upload-frontend.yml` that injects Vault-sourced contact values into `resume.json` before running `npm run build`.

## Tasks

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - Contact PII Not Injected Into Bundle
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Scope the property to concrete failing cases — apply the jq patch command to a `resume.json` with empty contact fields and Vault values set, then assert the patched file contains the Vault values
  - Create test file `aws/tests/test_contact_pii_injection.py`
  - Use Hypothesis to generate random non-empty contact PII strings (email, phone, address)
  - Create a minimal `resume.json` fixture with empty `sidebar.contact.email`, `sidebar.contact.phone`, and `sidebar.contact.location.address` fields
  - Simulate the jq patch command (the command from the design: `jq --arg email ... --arg phone ... --arg addr ... '.sidebar.contact.email = $email | .sidebar.contact.phone = $phone | .sidebar.contact.location.address = $addr'`)
  - Assert that after patching, the JSON contains the injected Vault values at the correct paths
  - Run test on UNFIXED code (no jq task exists in playbook yet)
  - **EXPECTED OUTCOME**: Test FAILS because the jq patching step does not exist yet — the resume.json remains unpatched
  - Document counterexamples found (e.g., "resume.json still has empty email after pipeline runs")
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.2, 2.1, 2.2_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Non-Contact Resume Data Unchanged After Patch
  - **IMPORTANT**: Follow observation-first methodology
  - Create test in `aws/tests/test_contact_pii_preservation.py`
  - Use Hypothesis to generate random `resume.json` structures with arbitrary non-contact data (header, intro, workExperience, sidebar.education, sidebar.skills, sidebar.contact.links, sidebar.contact.location.google_url)
  - Observe: Apply the jq patch command to a sample `resume.json` with known non-contact data and verify non-contact fields are unchanged
  - Write property-based test: for all generated resume.json variants, applying the jq command `jq --arg email "$email" --arg phone "$phone" --arg addr "$addr" '.sidebar.contact.email = $email | .sidebar.contact.phone = $phone | .sidebar.contact.location.address = $addr'` preserves all fields except the three contact PII fields
  - Specifically assert these fields are byte-identical before and after patch:
    - `.header` (all subfields)
    - `.intro` (all subfields)
    - `.workExperience` (all entries)
    - `.sidebar.education` (all entries)
    - `.sidebar.skills` (all entries)
    - `.sidebar.contact.links` (entire array)
    - `.sidebar.contact.location.google_url`
    - `.projectsResearch` (all entries, if present)
  - Verify test passes by running the jq command against generated JSON (jq must be available on the test machine)
  - **EXPECTED OUTCOME**: Tests PASS on unfixed code (jq correctly only modifies the three target fields)
  - Mark task complete when tests are written, run, and passing
  - _Requirements: 3.1, 3.3, 3.5_

- [x] 3. Fix for contact PII not rendering in deployed frontend

  - [x] 3.1 Define `resume_json_path` variable in playbook
    - Add `resume_json_path: "{{ [frontend_dir, 'src', 'data', 'resume.json'] | path_join }}"` to the `vars` section of `aws/playbook/build-n-upload-frontend.yml`
    - _Bug_Condition: isBugCondition(input) where input.resumeJson has empty contact fields AND Vault has non-empty values AND no JSON patch step exists_
    - _Expected_Behavior: Variable defined so subsequent tasks can reference the resume.json path_
    - _Preservation: No change to existing vars or behavior_
    - _Requirements: 2.1, 2.2_

  - [x] 3.2 Add jq availability check task
    - Insert a new task after "Install dependencies" in `aws/playbook/build-n-upload-frontend.yml`:
      ```yaml
      - name: Ensure jq is available
        ansible.builtin.command: jq --version
        changed_when: false
      ```
    - This ensures the runner has jq installed (pre-installed on ubuntu-latest GitHub Actions runners)
    - _Bug_Condition: jq is required for the patch step; if missing, the fix cannot work_
    - _Expected_Behavior: Task fails fast with a clear error if jq is not available_
    - _Preservation: No modification to existing tasks_
    - _Requirements: 2.1, 2.2_

  - [x] 3.3 Add jq JSON patching task to inject Vault contact PII into resume.json
    - Insert a new task between "Install dependencies" and "Build frontend" in `aws/playbook/build-n-upload-frontend.yml`:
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
    - This patches the three contact fields with Vault-sourced values before the build runs
    - _Bug_Condition: isBugCondition(input) where resumeJson has empty contact fields AND Vault has values AND no patch step exists_
    - _Expected_Behavior: After this task runs, resume.json contains Vault-sourced email, phone, and address values_
    - _Preservation: Only .sidebar.contact.email, .sidebar.contact.phone, and .sidebar.contact.location.address are modified; all other fields remain unchanged_
    - _Requirements: 1.1, 1.2, 2.1, 2.2, 2.3, 3.1, 3.3, 3.5_

  - [x] 3.4 Keep existing VITE_CONTACT_* environment variables on Build task
    - Do NOT remove the existing `environment` block on the "Build frontend" task — keep `VITE_CONTACT_EMAIL`, `VITE_CONTACT_PHONE`, `VITE_CONTACT_ADDRESS` for backward compatibility
    - These env vars are no longer the primary injection mechanism but do no harm
    - _Preservation: Existing environment block unchanged; no regression for any code path that might still read import.meta.env_
    - _Requirements: 3.4_

  - [x] 3.5 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - Contact PII Injected Into Bundle
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior (patched resume.json contains Vault values)
    - Now that the jq patch task exists, simulate the pipeline again and confirm the test passes
    - Run: `aws/.venv/bin/pytest aws/tests/test_contact_pii_injection.py -v`
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed — contact PII is injected into resume.json)
    - _Requirements: 2.1, 2.2, 2.3_

  - [x] 3.6 Verify preservation tests still pass
    - **Property 2: Preservation** - Non-Contact Resume Data Unchanged
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run: `aws/.venv/bin/pytest aws/tests/test_contact_pii_preservation.py -v`
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions — non-contact data is unchanged)
    - Confirm all preservation properties still hold after the fix is applied
    - _Requirements: 3.1, 3.3, 3.5_

- [x] 4. Checkpoint - Ensure all tests pass
  - Run full test suite: `aws/.venv/bin/pytest aws/tests/ -v`
  - Ensure both `test_contact_pii_injection.py` and `test_contact_pii_preservation.py` pass
  - Verify no regressions in existing tests (`test_counter_helpers.py`, `test_view_counter.py`)
  - Ensure all tests pass, ask the user if questions arise.


## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1", "2"] },
    { "id": 1, "tasks": ["3.1", "3.2", "3.3", "3.4"] },
    { "id": 2, "tasks": ["3.5", "3.6"] },
    { "id": 3, "tasks": ["4"] }
  ]
}
```

## Notes

- The jq command is pre-installed on `ubuntu-latest` GitHub Actions runners, but the availability check task provides a clear error if it's missing
- The existing `VITE_CONTACT_*` environment variables are kept for backward compatibility — they do no harm and provide a fallback
- Property-based tests use Hypothesis to generate random resume data and contact PII values, providing stronger guarantees than example-based tests
- Tests run in the `aws/.venv` virtual environment with pytest and hypothesis installed via `aws/requirements-test.txt`
- The jq patch uses `--arg` flags to safely handle special characters in Vault values (quotes, ampersands, unicode)
