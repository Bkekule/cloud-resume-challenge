"""Tests for the content pipeline (render_data/tasks.py).

Tests call convert_markdown_to_html directly with temporary input/output paths.
No file system side effects outside tmp_path.
"""

import json
import sys
from pathlib import Path

# Add render_data/ to sys.path so we can import tasks directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tasks import convert_markdown_to_html


def test_valid_markdown_produces_correct_json(tmp_path: Path) -> None:
    """A single .md file with YAML frontmatter and body content produces a JSON
    array with one entry containing the expected keys and a non-empty body_html."""
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    md_content = """\
---
title: Test Post
date: "2025-01-01"
---

# Hello World

This is a test post.
"""
    (input_dir / "post.md").write_text(md_content)

    output_file = tmp_path / "output.json"
    convert_markdown_to_html(input_dir, output_file, "*.md")

    data = json.loads(output_file.read_text())
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["title"] == "Test Post"
    assert data[0]["date"] == "2025-01-01"
    assert "<h1>" in data[0]["body_html"] or "<h1" in data[0]["body_html"]
    assert len(data[0]["body_html"]) > 0


def test_multiple_files_all_included(tmp_path: Path) -> None:
    """Two .md files produce a JSON array with two entries."""
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    for i in range(2):
        md_content = f"""\
---
title: Post {i}
---

Content for post {i}.
"""
        (input_dir / f"post{i}.md").write_text(md_content)

    output_file = tmp_path / "output.json"
    convert_markdown_to_html(input_dir, output_file, "*.md")

    data = json.loads(output_file.read_text())
    assert isinstance(data, list)
    assert len(data) == 2


def test_missing_optional_frontmatter_field(tmp_path: Path) -> None:
    """A file without an optional frontmatter field does not raise an exception
    and produces a JSON entry without that key."""
    input_dir = tmp_path / "input"
    input_dir.mkdir()

    # Only 'title' is present; 'date' and 'tags' are absent
    md_content = """\
---
title: Minimal Post
---

Some content.
"""
    (input_dir / "minimal.md").write_text(md_content)

    output_file = tmp_path / "output.json"
    convert_markdown_to_html(input_dir, output_file, "*.md")

    data = json.loads(output_file.read_text())
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["title"] == "Minimal Post"
    assert "date" not in data[0]
    assert "tags" not in data[0]
    assert len(data[0]["body_html"]) > 0
