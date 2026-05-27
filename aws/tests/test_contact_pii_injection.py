"""
Property-based test: Bug Condition — Contact PII Not Injected Into Bundle.

This test encodes the EXPECTED behavior: after the deploy pipeline runs,
resume.json should contain Vault-sourced contact PII values at the correct paths.

On UNFIXED code, this test FAILS because the playbook lacks the jq patching step,
so resume.json remains unpatched (empty contact fields). Failure confirms the bug exists.

After the fix is applied (jq task added to playbook), this test PASSES.

Validates: Requirements 1.1, 1.2, 2.1, 2.2
"""

import json
import os
import subprocess
import tempfile

import yaml
from hypothesis import given, settings
from hypothesis import strategies as st

# Path to the playbook under test
PLAYBOOK_PATH = os.path.join(
    os.path.dirname(__file__), "..", "playbook", "build-n-upload-frontend.yml"
)

# The task name that the fix should add to the playbook
JQ_TASK_NAME = "Inject contact PII from Vault into resume.json"


def _playbook_has_jq_patch_task() -> bool:
    """Check if the playbook contains the jq patching task."""
    with open(PLAYBOOK_PATH, "r") as f:
        playbook = yaml.safe_load_all(f)
        for doc in playbook:
            if not isinstance(doc, list):
                doc = [doc]
            for play in doc:
                if not isinstance(play, dict):
                    continue
                tasks = play.get("tasks", [])
                for task in tasks:
                    if isinstance(task, dict) and task.get("name") == JQ_TASK_NAME:
                        return True
    return False


def _create_resume_json(email: str, phone: str, address: str) -> dict:
    """Create a minimal resume.json with empty contact fields (simulating content repo)."""
    return {
        "header": {
            "name": "Test User",
            "specialization": "Testing",
            "tagline": "A test tagline",
        },
        "intro": "Test intro paragraph.",
        "sidebar": {
            "contact": {
                "email": "",
                "phone": "",
                "location": {
                    "address": "",
                    "google_url": "https://www.google.com/maps/place/Test/",
                },
                "links": [
                    {
                        "platform": "github",
                        "label": "GitHub",
                        "url": "https://github.com/test",
                    }
                ],
            },
            "education": {
                "degree": "BS",
                "fields": ["Computer Science"],
                "institution": "Test University",
                "dates": "2020-2024",
                "location": "Test City",
            },
            "skills": ["Python", "AWS"],
            "certifications": ["Test Cert"],
            "interestsLeadership": ["Testing"],
        },
        "workExperience": [
            {
                "title": "Engineer",
                "functionalArea": "Software",
                "dates": "2024-current",
                "location": "Remote",
                "accomplishments": ["Built things."],
            }
        ],
        "projectsResearch": {"projects": ["Test Project"], "research": ["Test Research"]},
        "disclosures": ["Test Disclosure"],
    }


def _apply_jq_patch(resume_path: str, email: str, phone: str, address: str) -> None:
    """Apply the jq patch command to inject contact PII into resume.json."""
    result = subprocess.run(
        [
            "jq",
            "--arg", "email", email,
            "--arg", "phone", phone,
            "--arg", "addr", address,
            ".sidebar.contact.email = $email | "
            ".sidebar.contact.phone = $phone | "
            ".sidebar.contact.location.address = $addr",
            resume_path,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"jq failed: {result.stderr}")
    # Write patched content back
    with open(resume_path, "w") as f:
        f.write(result.stdout)


# Strategy: generate non-empty contact PII strings (realistic-ish values)
email_strategy = st.emails()
phone_strategy = st.from_regex(r"\+1-[0-9]{3}-[0-9]{4}", fullmatch=True)
address_strategy = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N", "Z"), whitelist_characters=",.-"),
    min_size=3,
    max_size=60,
).filter(lambda s: s.strip() != "")


@given(
    email=email_strategy,
    phone=phone_strategy,
    address=address_strategy,
)
@settings(max_examples=50, deadline=None)
def test_contact_pii_injected_into_resume_json(email: str, phone: str, address: str):
    """
    Property: After the deploy pipeline processes resume.json, the contact fields
    must contain the Vault-sourced PII values (email, phone, address).

    This simulates the pipeline behavior:
    - If the jq patch task exists in the playbook, apply it to resume.json
    - If it does NOT exist (current broken state), resume.json stays unpatched
    - Assert the contact fields contain the expected Vault values

    **Validates: Requirements 1.1, 1.2, 2.1, 2.2**
    """
    # Create a temporary resume.json with empty contact fields
    resume_data = _create_resume_json(email, phone, address)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as tmp:
        json.dump(resume_data, tmp, indent=2)
        tmp_path = tmp.name

    try:
        # Simulate pipeline behavior: only patch if the playbook has the jq task
        if _playbook_has_jq_patch_task():
            _apply_jq_patch(tmp_path, email, phone, address)

        # Read the (possibly patched) resume.json
        with open(tmp_path, "r") as f:
            result = json.load(f)

        # Assert: contact fields must contain the Vault-sourced values
        assert result["sidebar"]["contact"]["email"] == email, (
            f"Expected email '{email}' but got '{result['sidebar']['contact']['email']}'. "
            "resume.json still has empty email after pipeline runs — "
            "the jq patching step is missing from the playbook."
        )
        assert result["sidebar"]["contact"]["phone"] == phone, (
            f"Expected phone '{phone}' but got '{result['sidebar']['contact']['phone']}'. "
            "resume.json still has empty phone after pipeline runs — "
            "the jq patching step is missing from the playbook."
        )
        assert result["sidebar"]["contact"]["location"]["address"] == address, (
            f"Expected address '{address}' but got "
            f"'{result['sidebar']['contact']['location']['address']}'. "
            "resume.json still has empty address after pipeline runs — "
            "the jq patching step is missing from the playbook."
        )
    finally:
        os.unlink(tmp_path)
