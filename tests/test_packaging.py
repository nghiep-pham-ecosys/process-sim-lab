"""Checks of what a user of the published package sees: version, metadata, changelog and the README as the PyPI page.

Standard library only; the built files are checked in .github/workflows/release.yml.
"""

import re
import tomllib
import unittest
from pathlib import Path

import process_sim_lab

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = "https://github.com/nghiep-pham-ecosys/process-sim-lab"
FENCE = re.compile(r"^```.*?^```[^\S\n]*$", re.DOTALL | re.MULTILINE)
# Link targets: inline link or image, reference definition, HTML href or src.
TARGETS = (
    re.compile(r"\]\(\s*<?([^)\s>]+)"),
    re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)", re.MULTILINE),
    re.compile(r"""\b(?:href|src)\s*=\s*["']?([^"'\s>]+)""", re.IGNORECASE),
)


def link_targets(markdown):
    text = FENCE.sub("", markdown)
    return [target for pattern in TARGETS for target in pattern.findall(text)]


def relative_targets(markdown):
    """Targets that work on GitHub but not on PyPI: everything except a full URL and an anchor of the page."""
    return [t for t in link_targets(markdown) if not re.match(r"https?://|mailto:|#", t)]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


class MetadataTest(unittest.TestCase):
    def setUp(self):
        self.config = tomllib.loads(read("pyproject.toml"))
        self.project = self.config["project"]

    def test_version_has_one_home(self):
        self.assertNotIn("version", self.project)
        self.assertIn("version", self.project["dynamic"])
        self.assertEqual(
            self.config["tool"]["setuptools"]["dynamic"]["version"], {"attr": "process_sim_lab.__version__"}
        )

    def test_newest_changelog_entry_is_this_version(self):
        heading = re.compile(r"^## (\S+) \((?:not released yet|\d{4}-\d{2}-\d{2})\)$", re.MULTILINE)
        entries = heading.findall(read("CHANGELOG.md"))
        self.assertEqual(entries[0], process_sim_lab.__version__)

    def test_readme_names_this_version(self):
        section = read("README.md").split("### Version\n", 1)[1].split("\n### ", 1)[0]
        self.assertIn(process_sim_lab.__version__, section)

    def test_python_classifiers_are_the_versions_ci_tests(self):
        tested = set(re.findall(r'python-version: "(\d+\.\d+)"', read(".github/workflows/ci.yml")))
        named = {c.rsplit(" ", 1)[1] for c in self.project["classifiers"] if re.search(r":: 3\.\d+$", c)}
        self.assertEqual(named, tested)

    def test_license_is_an_expression_without_a_classifier(self):
        self.assertEqual(self.project["license"], "MIT")
        self.assertFalse([c for c in self.project["classifiers"] if c.startswith("License ::")])


class ReadmeLinksTest(unittest.TestCase):
    """The README is also the PyPI page, where a relative link or image does not resolve."""

    def test_no_relative_link(self):
        self.assertEqual(relative_targets(read("README.md")), [], f"use {REPO_URL}/blob/main/<path>")

    def test_repository_links_name_an_existing_path(self):
        found = 0
        for target in link_targets(read("README.md")):
            match = re.match(re.escape(REPO_URL) + r"/(blob|tree)/main/([^#]+)", target)
            if match:
                found += 1
                with self.subTest(target=target):
                    path = ROOT / match.group(2)
                    self.assertTrue(path.is_file() if match.group(1) == "blob" else path.is_dir())
        self.assertGreater(found, 0)

    def test_the_check_finds_every_form(self):
        for text in ("[a](docs/spec.md)", "![a](img/a.png)", "[a](/docs/x.md)", "[a]: docs/spec.md",
                     '<img src="img/a.png">', "<a href='docs/x.md'>x</a>", "[a](../x.md#part)"):
            with self.subTest(text=text):
                self.assertEqual(len(relative_targets(text)), 1)
        for text in ("[a](https://example.com/x)", "[a](#install)", "```\n[a](docs/spec.md)\n```"):
            with self.subTest(text=text):
                self.assertEqual(relative_targets(text), [])


if __name__ == "__main__":
    unittest.main()
