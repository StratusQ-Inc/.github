"""Tests for check_deny_config.py (run: python3 -m unittest discover -s supply-chain)."""

import tempfile
import unittest
from pathlib import Path

from check_deny_config import check

BASELINE = Path(__file__).with_name("deny.toml")


class CheckDenyConfig(unittest.TestCase):
    def write(self, text: str) -> Path:
        directory = tempfile.mkdtemp()
        path = Path(directory) / "deny.toml"
        path.write_text(text, encoding="utf-8")
        return path

    def test_missing_deny_toml_fails(self):
        errors, _ = check(Path(tempfile.mkdtemp()) / "deny.toml")
        self.assertEqual(errors, ["deny.toml not found"])

    def test_advisory_exception_without_reason_is_rejected(self):
        path = self.write('[advisories]\nignore = ["RUSTSEC-2024-0001"]\n')
        errors, _ = check(path)
        self.assertEqual(errors, ["advisory exception RUSTSEC-2024-0001 needs a reason"])

    def test_advisory_exception_with_empty_reason_is_rejected(self):
        path = self.write('[advisories]\nignore = [{ id = "RUSTSEC-2024-0001", reason = " " }]\n')
        errors, _ = check(path)
        self.assertEqual(errors, ["advisory exception RUSTSEC-2024-0001 needs a reason"])

    def test_crate_exception_without_reason_is_rejected(self):
        path = self.write('[advisories]\nignore = [{ crate = "yanked@0.1.1" }]\n')
        errors, _ = check(path)
        self.assertEqual(errors, ["advisory exception yanked@0.1.1 needs a reason"])

    def test_reasoned_exceptions_are_passed_to_cargo_audit(self):
        path = self.write(
            "[advisories]\nignore = [\n"
            '  { id = "RUSTSEC-2024-0001", reason = "Not reachable. AB#1" },\n'
            '  { id = "GHSA-abcd-efgh-ijkl", reason = "No fix yet. AB#2" },\n'
            '  { crate = "yanked@0.1.1", reason = "Pinned by a dependency. AB#3" },\n'
            "]\n"
        )
        errors, ignored = check(path)
        self.assertEqual(errors, [])
        self.assertEqual(ignored, ["RUSTSEC-2024-0001", "GHSA-abcd-efgh-ijkl"])

    def test_invalid_toml_fails(self):
        errors, _ = check(self.write("[advisories\n"))
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("deny.toml is not valid TOML"))

    def test_baseline_is_valid(self):
        errors, ignored = check(BASELINE)
        self.assertEqual(errors, [])
        self.assertEqual(ignored, [])

    def test_self_test_fixture_uses_the_baseline(self):
        fixture = BASELINE.parent.parent / "tests" / "fixture-crate" / "deny.toml"
        self.assertEqual(fixture.read_text(encoding="utf-8"), BASELINE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
