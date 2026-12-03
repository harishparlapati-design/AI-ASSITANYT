"""Deterministic safety tests for Harry's autonomous coding engine."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harry_core import autonomous_coder


class GeneratedCodeSafetyTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="harry-coder-test-")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.root, ignore_errors=True)

    def test_valid_implementation_and_test_are_written(self):
        files = [
            {"path": "harry_core/example_feature.py",
             "content": "def answer():\n    return 42\n"},
            {"path": "tests/example_feature_test.py",
             "content": "from harry_core.example_feature import answer\nassert answer() == 42\n"},
        ]
        changed = autonomous_coder.validate_generated_files(self.root, files)
        self.assertEqual(set(changed), {
            "harry_core/example_feature.py", "tests/example_feature_test.py"})
        self.assertTrue(os.path.isfile(os.path.join(
            self.root, "harry_core", "example_feature.py")))

    def test_path_traversal_is_rejected(self):
        files = [
            {"path": "../outside.py", "content": "x = 1\n"},
            {"path": "tests/example_test.py", "content": "assert True\n"},
        ]
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)

    def test_non_python_and_unapproved_roots_are_rejected(self):
        for path in ("README.md", "data/personal.py", ".github/workflows/ci.py"):
            with self.subTest(path=path):
                files = [
                    {"path": path, "content": "x = 1\n"},
                    {"path": "tests/example_test.py", "content": "assert True\n"},
                ]
                with self.assertRaises(autonomous_coder.CodeGenerationError):
                    autonomous_coder.validate_generated_files(self.root, files)

    def test_protected_security_files_are_rejected(self):
        files = [
            {"path": "harry_core/admin.py", "content": "x = 1\n"},
            {"path": "tests/example_test.py", "content": "assert True\n"},
        ]
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)

    def test_syntax_errors_are_rejected_before_write(self):
        files = [
            {"path": "harry_core/example_feature.py", "content": "def broken(:\n"},
            {"path": "tests/example_test.py", "content": "assert True\n"},
        ]
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)
        self.assertFalse(os.path.exists(os.path.join(
            self.root, "harry_core", "example_feature.py")))

    def test_dynamic_execution_is_rejected(self):
        files = [
            {"path": "harry_core/example_feature.py", "content": "eval('1 + 1')\n"},
            {"path": "tests/example_test.py", "content": "assert True\n"},
        ]
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)

    def test_forbidden_import_is_rejected(self):
        files = [
            {"path": "harry_core/example_feature.py", "content": "import ctypes\n"},
            {"path": "tests/example_test.py", "content": "assert True\n"},
        ]
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)

    def test_subprocess_import_is_rejected(self):
        files = [
            {"path": "harry_core/example_feature.py", "content": "import subprocess\n"},
            {"path": "tests/example_test.py", "content": "assert True\n"},
        ]
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)

    def test_secret_shaped_value_is_rejected(self):
        files = [
            {"path": "harry_core/example_feature.py",
             "content": "API_KEY = '" + "ghp_" + "a" * 28 + "'\n"},
            {"path": "tests/example_test.py", "content": "assert True\n"},
        ]
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)

    def test_both_source_and_test_files_are_required(self):
        files = [
            {"path": "harry_core/example_feature.py", "content": "VALUE = 1\n"},
            {"path": "harry_core/another_feature.py", "content": "VALUE = 2\n"},
        ]
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)

    def test_file_count_is_bounded(self):
        files = [
            {"path": f"harry_core/feature_{i}.py", "content": f"VALUE = {i}\n"}
            for i in range(6)
        ]
        files.append({"path": "tests/feature_test.py", "content": "assert True\n"})
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder.validate_generated_files(self.root, files)

    def test_model_payload_parser_accepts_json_and_rejects_invalid(self):
        payload = autonomous_coder._parse_payload(
            '{"summary":"ok","files":[],"risks":[]}')
        self.assertEqual(payload["summary"], "ok")
        with self.assertRaises(autonomous_coder.CodeGenerationError):
            autonomous_coder._parse_payload("not json")


if __name__ == "__main__":
    unittest.main()
