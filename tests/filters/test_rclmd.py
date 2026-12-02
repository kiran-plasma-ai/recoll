#!/usr/bin/env python3
"""Regression tests for src/filters/rclmd.py.

Run from the repository root:
    python3 -m unittest discover -s tests/filters -v
"""

import os
import sys
import tempfile
import unittest
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FILTERS = os.path.join(REPO, "src", "filters")
FIXTURES = os.path.join(HERE, "fixtures")
# The filter imports its sibling modules (rclexecm, rclbasehandler), so the
# test must put them on the path. This is test scaffolding only.
sys.path.insert(0, FILTERS)

import rclmd


class FakeEm:
    """Minimal stand-in for rclexecm.RclExecM."""

    def __init__(self):
        self.logs = []
        self.fields = {}

    def rclog(self, msg, level=2, doexit=0, exitvalue=1):
        self.logs.append(msg)

    def log(self, msg, level=2, doexit=0, exitvalue=1):
        self.logs.append(msg)

    def setfield(self, name, value):
        self.fields[name] = value


def fixture(name):
    return os.path.join(FIXTURES, name).encode("utf-8")


class MDHandlerTests(unittest.TestCase):
    def setUp(self):
        self.em = FakeEm()
        self.handler = rclmd.MDhandler(self.em)

    def render(self, name):
        return self.handler.html_text(fixture(name))

    def test_malformed_yaml_keeps_raw_body(self):
        # parse_md_file must return {}, text_content so the raw text is
        # still indexed, rather than raising and losing the body.
        with open(fixture("malformed-yaml.md"), "rb") as f:
            text = f.read().decode("utf-8")
        frontmatter, body = self.handler.parse_md_file(text)
        self.assertEqual(frontmatter, {})
        self.assertEqual(body, text)

        out = self.render("malformed-yaml.md")
        self.assertIn(b"malformed-body-marker-0f3a", out)

    def test_numeric_tags_do_not_crash(self):
        self.assertEqual(
            self.handler.extract_tags({"tags": [56, 58]}), ["56", "58"]
        )
        out = self.render("numeric-tags.md")
        self.assertIn(b"numeric-tags-body-marker-7c1d", out)
        self.assertIn(b'<meta name="tags" content="56">', out)
        self.assertIn(b'<meta name="tags" content="58">', out)

    def test_scalar_and_null_tags(self):
        self.assertEqual(self.handler.extract_tags({"tags": 56}), ["56"])
        self.assertEqual(self.handler.extract_tags({"tags": "#alpha"}), ["alpha"])
        self.assertEqual(self.handler.extract_tags({"tags": None}), [])
        self.assertEqual(self.handler.extract_tags({}), [])

    def test_non_dict_frontmatter_is_normalized(self):
        out = self.render("non-dict-frontmatter.md")
        self.assertIn(b"non-dict-frontmatter-body-marker-91be", out)
        # A list front matter must not crash extract_tags either.
        self.assertEqual(self.handler.extract_tags(["one", "two"]), [])

    def test_invalid_utf8_is_replaced_not_crashed(self):
        fd, path = tempfile.mkstemp(suffix=".md")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(
                    b"---\ntags: [x]\n---\n\ninvalid-byte-marker-\xff\n"
                )
            out = self.handler.html_text(path.encode("utf-8"))
            self.assertIn(b"invalid-byte-marker-", out)
        finally:
            os.unlink(path)

    def test_modified_env_and_field(self):
        old = {
            k: os.environ.get(k)
            for k in ("RCLMD_DATEFORMAT", "RCLMD_CREATED", "RCLMD_MODIFIED")
        }
        os.environ["RCLMD_DATEFORMAT"] = "1"
        os.environ["RCLMD_CREATED"] = "created"
        os.environ["RCLMD_MODIFIED"] = "modified"
        try:
            em = FakeEm()
            handler = rclmd.MDhandler(em)
            out = handler.html_text(fixture("modified-date.md"))
            self.assertIn(b"modified-date-body-marker", out)

            expected_created = str(
                round(
                    datetime.strptime(
                        "2024-01-02, 03:04:05", "%Y-%m-%d, %H:%M:%S"
                    ).timestamp()
                )
            )
            expected_modified = str(
                round(
                    datetime.strptime(
                        "2024-06-07, 08:09:10", "%Y-%m-%d, %H:%M:%S"
                    ).timestamp()
                )
            )
            self.assertEqual(em.fields.get("created"), expected_created)
            self.assertEqual(em.fields.get("modified"), expected_modified)
            self.assertNotEqual(
                em.fields.get("modified"), expected_created
            )
        finally:
            for key, value in old.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


if __name__ == "__main__":
    unittest.main(verbosity=2)
