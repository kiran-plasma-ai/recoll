#!/usr/bin/env python3
"""Tests for src/recoll-json.

Self-contained: builds a throwaway Recoll index with recollindex.

Run from the repository root:
    python3 -m unittest discover -s tests/recoll-json -v
"""

import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SCRIPT = os.path.join(REPO, "src", "recoll-json")
RECOLLINDEX = shutil.which("recollindex")

loader = importlib.machinery.SourceFileLoader("recoll_json", SCRIPT)
spec = importlib.util.spec_from_loader("recoll_json", loader)
rcl = importlib.util.module_from_spec(spec)
loader.exec_module(rcl)

DOC1 = """---
title: Search Test One
description: first fixture description
tags: [56, 58]
---

alpha unique-marker-aaa recoll search document.
"""

DOC2 = """---
title: Search Test Two
tags: [beta]
---

beta unique-marker-bbb another search document. Az erdők védelme.
"""


class IndexFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not RECOLLINDEX:
            raise unittest.SkipTest("recollindex not available")
        cls.tmp = tempfile.mkdtemp(prefix="recoll-json-test-")
        cls.docs = os.path.join(cls.tmp, "docs")
        os.makedirs(cls.docs)
        for name, text in (("one.md", DOC1), ("two.md", DOC2)):
            with open(os.path.join(cls.docs, name), "w",
                      encoding="utf-8") as f:
                f.write(text)
        cls.conf = cls.tmp
        with open(os.path.join(cls.conf, "recoll.conf"), "w",
                  encoding="utf-8") as f:
            f.write(f"topdirs = {cls.docs}\n")
            f.write(f"dbdir = {os.path.join(cls.tmp, 'db')}\n")
            f.write("indexstemminglanguages = english hungarian\n")
        subprocess.run(
            [RECOLLINDEX, "-c", cls.conf, "-z"],
            check=True, capture_output=True,
        )

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)


class JsonApiTests(IndexFixture):
    def test_search_basic(self):
        out = rcl.search("unique-marker-aaa", confdir=self.conf, snippets=1)
        self.assertTrue(out["ok"])
        self.assertEqual(out["count"], 1)
        rec = out["results"][0]
        self.assertEqual(rec["title"], "Search Test One")
        self.assertEqual(rec["mime"], "text/markdown")
        self.assertTrue(rec["udi"].endswith("one.md|"))
        self.assertTrue(rec["path"].endswith("one.md"))
        self.assertIsInstance(rec["mtime"], dict)
        self.assertEqual(rec["snippets"][0]["term"], "unique-marker-aaa")

    def test_default_stemlang_comes_from_index(self):
        out = rcl.search("erdő", confdir=self.conf, snippets=0)
        self.assertEqual(out["count"], 1)
        out = rcl.search("erdő", confdir=self.conf, snippets=0, stemlang="")
        self.assertEqual(out["count"], 0)

    def test_limit_offset_and_rank(self):
        first = rcl.search("search", confdir=self.conf, limit=1)
        second = rcl.search("search", confdir=self.conf, limit=1, offset=1)
        self.assertEqual(len(first["results"]), 1)
        self.assertEqual(len(second["results"]), 1)
        self.assertEqual(second["results"][0]["rank"], 2)
        self.assertNotEqual(first["results"][0]["udi"],
                            second["results"][0]["udi"])

    def test_get_document_and_url(self):
        found = rcl.search("unique-marker-aaa", confdir=self.conf)
        rec = found["results"][0]
        for key in (rec["udi"], rec["url"]):
            doc = rcl.get_document(key, confdir=self.conf)
            self.assertIn("unique-marker-aaa", doc["text"])

    def test_get_document_missing(self):
        with self.assertRaises(rcl.FacadeError):
            rcl.get_document("/no/such/file|", confdir=self.conf)

    def test_max_bytes_and_passage(self):
        found = rcl.search("unique-marker-aaa", confdir=self.conf)
        udi = found["results"][0]["udi"]
        doc = rcl.get_document(udi, confdir=self.conf, max_bytes=10)
        self.assertLessEqual(len(doc["text"].encode("utf-8")), 10)
        self.assertTrue(doc["truncated"])

        full = rcl.get_document(udi, confdir=self.conf)
        raw = full["text"].encode("utf-8")
        idx = raw.find(b"unique-marker-aaa")
        passage = rcl.get_passage(udi, confdir=self.conf, offset=idx,
                                  length=17)
        self.assertEqual(passage["text"], "unique-marker-aaa")

    def test_allow_roots(self):
        inside = rcl.search("search", confdir=self.conf,
                            allow_roots=[self.docs])
        self.assertGreaterEqual(inside["count"], 2)
        outside = rcl.search("search", confdir=self.conf,
                             allow_roots=[self.tmp + "/nope"])
        self.assertEqual(outside["count"], 0)
        self.assertGreaterEqual(outside["filtered_out"], 2)

    def test_errors(self):
        with self.assertRaises(rcl.FacadeError):
            rcl.search("", confdir=self.conf)
        with self.assertRaises(rcl.FacadeError):
            rcl.search("x", confdir=self.tmp + "/missing")


class CliTests(IndexFixture):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, SCRIPT, *args],
            capture_output=True, text=True, check=False,
        )

    def test_compact_and_option_order(self):
        for args in (
            ("search", "unique-marker-aaa", "-c", self.conf),
            ("-c", self.conf, "search", "unique-marker-aaa"),
        ):
            proc = self.run_cli(*args, "--compact", "--snippets", "1")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(len(proc.stdout.strip().splitlines()), 1)
            out = json.loads(proc.stdout)
            self.assertTrue(out["ok"])
            self.assertEqual(out["schema_version"], "1")

    def test_error_is_json(self):
        proc = self.run_cli("search", " ", "-c", self.conf, "--compact")
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(json.loads(proc.stdout)["ok"])
        self.assertIn("recoll-json:", proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
