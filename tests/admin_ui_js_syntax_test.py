"""Parse the admin panel JavaScript with Node when it is available."""
import os
import shutil
import subprocess
import tempfile
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harry_core.adminui import PAGE

node = shutil.which("node")
if not node:
    print("SKIP: Node.js is not installed; Python and API tests still run.")
else:
    script = PAGE.split("<script>", 1)[1].split("</script>", 1)[0]
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8",
                                     delete=False) as f:
        f.write(script)
        path = f.name
    try:
        result = subprocess.run([node, "--check", path], check=False,
                                capture_output=True, text=True)
        if result.returncode:
            raise SystemExit(result.stderr or result.stdout or "Node syntax check failed")
        print("Admin panel JavaScript syntax: OK")
    finally:
        os.unlink(path)