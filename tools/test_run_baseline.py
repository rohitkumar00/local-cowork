"""Exercise the setup command without network access or real tools."""
import hashlib
import io
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import run_baseline as setup


class SetupTests(unittest.TestCase):
    def test_download_verified_before_install_and_reused(self):
        def download(args, check):
            Path(args[args.index("--output") + 1]).write_bytes(b"example")

        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), \
                patch.object(setup.subprocess, "run", side_effect=download) as run:
            dest = Path(tmp) / "models/test"
            sha = hashlib.sha256(b"example").hexdigest()
            with self.assertRaises(ValueError):
                setup.verified_download("https://example.invalid", dest, "0" * 64)
            self.assertFalse(dest.exists())
            setup.verified_download("https://example.invalid", dest, sha)
            setup.verified_download("https://example.invalid", dest, sha)
            with self.assertRaises(ValueError):
                setup.verified_download("https://example.invalid", dest, "0" * 64)
            self.assertEqual(dest.read_bytes(), b"example")
            self.assertEqual(run.call_count, 2)

    def test_wrong_budget_fails_but_profile_still_runs(self):
        log = io.StringIO()
        with redirect_stdout(io.StringIO()), patch.object(setup.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, stdout="selected_indices=[0]\n")
            self.assertFalse(setup.run_checks(log))
            self.assertIn("FAIL", log.getvalue())
            self.assertIn("evals/runtime_baseline.py", log.getvalue())
