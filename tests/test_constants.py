"""Every physical constant in the library names its source and access date (lesson: copy a constant from the primary
table, never from memory; process-sim-lab#42).

Convention, checked here:

- A physical constant is a module-level UPPER_CASE name bound to a float literal (``GAS_CONSTANT = 8.314...``). Its
  comment, on the same line or in the comment block directly above it, holds ``Source:``, the URL of the primary
  table and ``accessed YYYY-MM-DD``. Numerical settings are not physical constants: their names end in ``TOL``.
  Neither are the limits of the range in which a test checks a correlation: their names end in ``_CHECKED_MIN`` or
  ``_CHECKED_MAX``, and their source is that test.
- A data record in the library with a ``source`` attribute (for example each ``AntoineConstants`` in ``ANTOINE``)
  names the URL of its table and ``accessed YYYY-MM-DD`` in that attribute.
"""

import ast
import importlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "process_sim_lab"

URL = re.compile(r"https?://\S+")
ACCESSED = re.compile(r"\baccessed \d{4}-\d{2}-\d{2}\b")
UPPER = re.compile(r"^_?[A-Z][A-Z0-9_]*$")
EXEMPT = re.compile(r"(TOL|_CHECKED_(MIN|MAX))$")  # numerical tolerances and tested ranges, not physical constants


def library_modules():
    return sorted(p for p in PACKAGE.rglob("*.py") if p.name != "__init__.py")


def float_literal(node):
    """True when ``node`` is a float literal, signed or not (``1e5``, ``-53.2``, ``101_325.0``)."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        node = node.operand
    return isinstance(node, ast.Constant) and type(node.value) is float


def constant_names(tree):
    """(name, line) of every module-level UPPER_CASE name bound to a float literal."""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        if not float_literal(value):
            continue
        for target in targets:
            if isinstance(target, ast.Name) and UPPER.match(target.id) and not EXEMPT.search(target.id):
                yield target.id, node.lineno


def comment_near(lines, lineno):
    """The same-line comment plus the comment block directly above line ``lineno`` (1-based)."""
    parts = []
    line = lines[lineno - 1]
    if "#" in line:
        parts.append(line.split("#", 1)[1])
    i = lineno - 2
    while i >= 0 and lines[i].lstrip().startswith("#"):
        parts.insert(0, lines[i].lstrip()[1:])
        i -= 1
    return " ".join(p.strip() for p in parts)


def missing_sources(text):
    """Names of float constants in ``text`` without ``Source:``, a URL and an access date next to them."""
    lines = text.splitlines()
    bad = []
    for name, lineno in constant_names(ast.parse(text)):
        note = comment_near(lines, lineno)
        if not ("Source:" in note and URL.search(note) and ACCESSED.search(note)):
            bad.append(name)
    return bad


def records(value):
    """Objects with a ``source`` string inside a module-level value (itself, or a dict, list or tuple of them)."""
    if isinstance(value, dict):
        for item in value.values():
            yield from records(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from records(item)
    elif isinstance(getattr(value, "source", None), str):
        yield value


class DetectorTest(unittest.TestCase):
    """The checks below catch what they should, on synthetic text."""

    def test_flags_a_constant_without_a_source(self):
        self.assertEqual(missing_sources("GAS_CONSTANT = 8.314  # J/(mol K)\n"), ["GAS_CONSTANT"])

    def test_flags_a_source_without_an_access_date_or_url(self):
        text = "# Source: a handbook, https://example.com/table\nG = 9.80665\n# Source: a handbook (accessed 2026-01-02)\nH = -1.5\n"
        self.assertEqual(missing_sources(text), ["G", "H"])

    def test_accepts_a_comment_block_above_or_on_the_line(self):
        text = (
            "# Source: Example table, https://example.com/table\n"
            "# (accessed 2026-12-18)\n"
            "G = 9.80665  # m/s2\n"
            "\n"
            "P = 1e5  # Source: https://example.com/bar (accessed 2026-12-18)\n"
        )
        self.assertEqual(missing_sources(text), [])

    def test_ignores_tolerances_ints_and_lower_case(self):
        text = "TOL = 1e-10\n_EQUAL_DT_REL_TOL = 1e-6\nDEFAULT_PORT = 7860\nscale = 2.5\n"
        self.assertEqual(missing_sources(text), [])

    def test_ignores_the_limits_of_a_tested_range_only(self):
        text = "X_CHECKED_MIN = 0.01\nX_CHECKED_MAX = 0.9\nT_MIN = 278.7\n"
        self.assertEqual(missing_sources(text), ["T_MIN"])


class ConstantSourcesTest(unittest.TestCase):

    def test_every_float_constant_names_its_source_and_access_date(self):
        found = []
        for path in library_modules():
            text = path.read_text(encoding="utf-8")
            found.extend(name for name, _ in constant_names(ast.parse(text)))
            with self.subTest(module=str(path.relative_to(PACKAGE))):
                self.assertEqual(missing_sources(text), [], "add '# Source: <primary table>, <URL> (accessed YYYY-MM-DD)'")
        # the scan sees the constants that exist today
        self.assertTrue({"GAS_CONSTANT", "PA_PER_BAR", "STANDARD_ATMOSPHERE"} <= set(found), found)

    def test_every_data_record_names_its_source_url_and_access_date(self):
        seen = 0
        for path in library_modules():
            name = ".".join(path.relative_to(PACKAGE.parent).with_suffix("").parts)
            try:
                module = importlib.import_module(name)
            except ModuleNotFoundError as exc:
                if (exc.name or "").startswith("process_sim_lab"):
                    raise
                continue  # an optional extra (mcp, gradio) is not installed
            for attr, value in vars(module).items():
                if attr.startswith("__") or getattr(value, "__module__", name) not in (name, None):
                    continue
                for record in records(value):
                    seen += 1
                    with self.subTest(module=name, record=attr):
                        self.assertRegex(record.source, URL)
                        self.assertRegex(record.source, ACCESSED)
        self.assertGreaterEqual(seen, 3)  # the three Antoine sets


if __name__ == "__main__":
    unittest.main()
