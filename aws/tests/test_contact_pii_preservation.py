"""
Property-based test: Non-Contact Resume Data Unchanged After Patch.

Validates: Requirements 3.1, 3.3, 3.5

For any deploy pipeline execution, the jq patch command SHALL produce a
resume.json where all fields outside of sidebar.contact.email,
sidebar.contact.phone, and sidebar.contact.location.address are
byte-for-byte identical to the original file.
"""

import json
import os
import subprocess
import tempfile

from hypothesis import given, settings
from hypothesis import strategies as st


# --- Hypothesis strategies for generating resume.json structures ---

def contact_link_strategy():
    """Generate a random contact link object."""
    return st.fixed_dictionaries({
        "platform": st.text(min_size=1, max_size=20),
        "label": st.text(min_size=1, max_size=30),
        "url": st.text(min_size=5, max_size=100),
    })


def education_strategy():
    """Generate a random education object."""
    return st.fixed_dictionaries({
        "degree": st.text(min_size=1, max_size=50),
        "fields": st.lists(st.text(min_size=1, max_size=40), min_size=1, max_size=4),
        "institution": st.text(min_size=1, max_size=60),
        "dates": st.text(min_size=4, max_size=20),
        "location": st.text(min_size=1, max_size=40),
    })


def work_experience_strategy():
    """Generate a random work experience entry."""
    return st.fixed_dictionaries({
        "title": st.text(min_size=1, max_size=50),
        "functionalArea": st.text(min_size=1, max_size=80),
        "dates": st.text(min_size=4, max_size=30),
        "location": st.text(min_size=1, max_size=40),
        "accomplishments": st.lists(
            st.text(min_size=5, max_size=200), min_size=1, max_size=5
        ),
    })


def projects_research_strategy():
    """Generate a random projectsResearch object."""
    return st.fixed_dictionaries({
        "projects": st.lists(st.text(min_size=1, max_size=80), min_size=0, max_size=5),
        "research": st.lists(st.text(min_size=1, max_size=200), min_size=0, max_size=3),
    })


def header_strategy():
    """Generate a random header object."""
    return st.fixed_dictionaries({
        "name": st.text(min_size=1, max_size=50),
        "specialization": st.text(min_size=1, max_size=60),
        "tagline": st.text(min_size=1, max_size=150),
    })


def resume_json_strategy():
    """Generate a full resume.json structure with random non-contact data."""
    return st.fixed_dictionaries({
        "header": header_strategy(),
        "intro": st.text(min_size=10, max_size=500),
        "sidebar": st.fixed_dictionaries({
            "contact": st.fixed_dictionaries({
                "email": st.just("placeholder@example.com"),
                "phone": st.just("+1-555-0000"),
                "location": st.fixed_dictionaries({
                    "address": st.just("Somewhere, USA"),
                    "google_url": st.text(min_size=10, max_size=100),
                }),
                "links": st.lists(contact_link_strategy(), min_size=0, max_size=5),
            }),
            "education": education_strategy(),
            "skills": st.lists(st.text(min_size=1, max_size=30), min_size=1, max_size=10),
            "certifications": st.lists(
                st.text(min_size=1, max_size=40), min_size=0, max_size=5
            ),
            "interestsLeadership": st.lists(
                st.text(min_size=1, max_size=40), min_size=0, max_size=5
            ),
        }),
        "workExperience": st.lists(
            work_experience_strategy(), min_size=1, max_size=4
        ),
        "projectsResearch": projects_research_strategy(),
        "disclosures": st.lists(st.text(min_size=1, max_size=80), min_size=0, max_size=3),
    })


def pii_value_strategy():
    """Generate random non-empty PII values for injection.

    Uses Letters, Numbers, Punctuation, Symbols, and Separators (spaces) to
    produce realistic contact strings (e.g. "boris+tag@example.com",
    "+1 (555) 012-3456"). Null bytes are excluded because jq's --arg treats
    them as string terminators, which would silently truncate values.
    """
    return st.text(
        alphabet=st.characters(
            whitelist_categories=("L", "N", "P", "S", "Z"),
            blacklist_characters="\x00",
        ),
        min_size=1,
        max_size=60,
    )


def write_json_to_tempfile(resume_json: dict) -> str:
    """Write a resume JSON dict to a temporary file and return its path.

    Uses delete=False so the path remains valid after the handle is closed
    (required for passing to jq as a file argument on macOS/Windows).
    """
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as tmp:
        json.dump(resume_json, tmp, ensure_ascii=False)
        return tmp.name


def run_jq_patch(tmp_path: str, email: str, phone: str, addr: str) -> str:
    """Run the jq patch command against a JSON file and return stdout."""
    cmd = [
        "jq",
        "--arg", "email", email,
        "--arg", "phone", phone,
        "--arg", "addr", addr,
        ".sidebar.contact.email = $email | "
        ".sidebar.contact.phone = $phone | "
        ".sidebar.contact.location.address = $addr",
        tmp_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, f"jq failed: {result.stderr}"
    return result.stdout


def apply_jq_patch(resume_json: dict, email: str, phone: str, addr: str) -> dict:
    """Apply the jq patch command to a resume JSON dict and return the result.

    Mirrors the real Ansible task which operates on a file path (not stdin).
    """
    tmp_path = write_json_to_tempfile(resume_json)
    try:
        stdout = run_jq_patch(tmp_path, email, phone, addr)
    finally:
        os.unlink(tmp_path)

    return json.loads(stdout)


class TestPreservationProperty:
    """
    **Validates: Requirements 3.1, 3.3, 3.5**

    Property 2: Preservation - Non-Contact Resume Data Unchanged After Patch

    For all generated resume.json variants, applying the jq command preserves
    all fields except the three contact PII fields (email, phone, address).
    """

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_header_preserved(self, resume, email, phone, addr):
        """Header fields are unchanged after jq patch."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert patched["header"] == resume["header"]

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_intro_preserved(self, resume, email, phone, addr):
        """Intro field is unchanged after jq patch."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert patched["intro"] == resume["intro"]

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_work_experience_preserved(self, resume, email, phone, addr):
        """All workExperience entries are unchanged after jq patch."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert patched["workExperience"] == resume["workExperience"]

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_sidebar_education_preserved(self, resume, email, phone, addr):
        """Sidebar education is unchanged after jq patch."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert patched["sidebar"]["education"] == resume["sidebar"]["education"]

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_sidebar_skills_preserved(self, resume, email, phone, addr):
        """Sidebar skills are unchanged after jq patch."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert patched["sidebar"]["skills"] == resume["sidebar"]["skills"]

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_sidebar_contact_links_preserved(self, resume, email, phone, addr):
        """Sidebar contact links array is unchanged after jq patch."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert patched["sidebar"]["contact"]["links"] == resume["sidebar"]["contact"]["links"]

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_sidebar_contact_location_google_url_preserved(self, resume, email, phone, addr):
        """Sidebar contact location google_url is unchanged after jq patch."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert (
            patched["sidebar"]["contact"]["location"]["google_url"]
            == resume["sidebar"]["contact"]["location"]["google_url"]
        )

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_projects_research_preserved(self, resume, email, phone, addr):
        """projectsResearch entries are unchanged after jq patch."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert patched["projectsResearch"] == resume["projectsResearch"]

    @given(
        resume=resume_json_strategy(),
        email=pii_value_strategy(),
        phone=pii_value_strategy(),
        addr=pii_value_strategy(),
    )
    @settings(max_examples=50)
    def test_contact_pii_fields_are_updated(self, resume, email, phone, addr):
        """The three contact PII fields ARE updated to the injected values."""
        patched = apply_jq_patch(resume, email, phone, addr)
        assert patched["sidebar"]["contact"]["email"] == email
        assert patched["sidebar"]["contact"]["phone"] == phone
        assert patched["sidebar"]["contact"]["location"]["address"] == addr
