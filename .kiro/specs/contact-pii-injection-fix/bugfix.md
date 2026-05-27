# Bugfix Requirements Document

## Introduction

Contact PII fields (email, phone, address) do not render in the frontend when deployed via the new four-repo pipeline. The Ansible playbook correctly sets `VITE_CONTACT_EMAIL`, `VITE_CONTACT_PHONE`, and `VITE_CONTACT_ADDRESS` as environment variables before `npm run build`, but the frontend no longer reads `import.meta.env.VITE_CONTACT_*`. Instead, it imports contact data from `resume.json` — a static JSON file whose contact fields are empty strings by design (no PII in the content repo). The env vars are set but never consumed, resulting in blank contact information on the rendered site.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN the deploy pipeline sets `VITE_CONTACT_EMAIL`, `VITE_CONTACT_PHONE`, and `VITE_CONTACT_ADDRESS` as environment variables and runs `npm run build` THEN the system produces a frontend bundle where contact fields (email, phone, address) are empty strings because the frontend reads these values from `resume.json` rather than from `import.meta.env.VITE_CONTACT_*`

1.2 WHEN `resume.json` is copied from the content release into the frontend's `src/data/` directory with empty-string contact fields THEN the system bundles those empty strings into the production build with no mechanism to override them with Vault-sourced values

1.3 WHEN the rendered site is loaded by a user THEN the system displays blank/empty contact information (email, phone, address) in the resume sidebar despite the correct values existing in Ansible Vault

### Expected Behavior (Correct)

2.1 WHEN the deploy pipeline sets `VITE_CONTACT_EMAIL`, `VITE_CONTACT_PHONE`, and `VITE_CONTACT_ADDRESS` from Ansible Vault and runs `npm run build` THEN the system SHALL produce a frontend bundle where the contact fields contain the actual PII values from the Vault

2.2 WHEN `resume.json` is copied from the content release into the frontend's `src/data/` directory with empty-string contact fields THEN the system SHALL inject the Vault-sourced contact values into the JSON file's `sidebar.contact.email`, `sidebar.contact.phone`, and `sidebar.contact.location.address` fields before running `npm run build`

2.3 WHEN the rendered site is loaded by a user THEN the system SHALL display the correct contact information (email, phone, address) from Ansible Vault in the resume sidebar

### Unchanged Behavior (Regression Prevention)

3.1 WHEN `resume.json` contains non-contact data (header, intro, work experience, education, skills, certifications, interests, links) THEN the system SHALL CONTINUE TO render those fields correctly from the JSON file without modification

3.2 WHEN the frontend is built locally for development using placeholder JSON files with empty contact fields THEN the system SHALL CONTINUE TO build successfully without errors (empty contact fields are acceptable in local dev)

3.3 WHEN the content repo publishes a new release with updated non-contact resume data THEN the system SHALL CONTINUE TO deploy the updated content correctly through the existing pipeline without affecting the contact PII injection mechanism

3.4 WHEN the deploy pipeline runs for any environment (development, quality-assurance, production) THEN the system SHALL CONTINUE TO deploy all other CloudFormation stacks, upload frontend assets to S3, and invalidate CloudFront in the same sequence as before

3.5 WHEN the content repo's `resume.json` is validated against its JSON schema THEN the system SHALL CONTINUE TO pass schema validation (empty-string contact fields remain valid per the schema)
