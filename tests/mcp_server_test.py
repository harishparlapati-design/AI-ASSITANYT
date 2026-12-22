"""Security tests for the read-only HARRY MCP filesystem boundary."""
import sys
import tempfile
import unittest
from pathlib import Path

# Running this file directly sets sys.path[0] to tests/, not the repository root.
# Add the checkout root explicitly so CI and local invocation resolve harry_core.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from harry_core import mcp_server


class SafePathTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.addCleanup(self.temp.cleanup)
        self.old_root = mcp_server.ROOT
        mcp_server.ROOT = self.root
        self.addCleanup(setattr, mcp_server, "ROOT", self.old_root)

    def test_rejects_parent_traversal(self):
        with self.assertRaises(ValueError):
            mcp_server._safe_path("../outside.txt")

    def test_rejects_secret_directories_and_env_files(self):
        for relative in ("secrets/key.txt", ".env", "nested/.env.local", "logs/app.txt"):
            with self.subTest(relative=relative):
                with self.assertRaises(ValueError):
                    mcp_server._safe_path(relative)

    def test_rejects_symlink_escape(self):
        outside = Path(self.temp.name).parent / (Path(self.temp.name).name + "-outside.txt")
        outside.write_text("secret", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        link = self.root / "escape.txt"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation is unavailable on this runner")
        with self.assertRaises(ValueError):
            mcp_server._safe_path("escape.txt")

    def test_read_rejects_non_source_extension(self):
        (self.root / "payload.exe").write_bytes(b"no")
        with self.assertRaises(ValueError):
            mcp_server.read_harry_file("payload.exe")

    def test_read_rejects_oversized_file(self):
        target = self.root / "large.txt"
        target.write_text("x" * (mcp_server.MAX_FILE_BYTES + 1), encoding="utf-8")
        with self.assertRaises(ValueError):
            mcp_server.read_harry_file("large.txt")

    def test_lists_only_allowed_files(self):
        (self.root / "README.md").write_text("ok", encoding="utf-8")
        (self.root / "private.exe").write_bytes(b"no")
        (self.root / ".env").write_text("secret", encoding="utf-8")
        self.assertEqual(mcp_server.list_harry_files("."), ["README.md"])


if __name__ == "__main__":
    unittest.main()
