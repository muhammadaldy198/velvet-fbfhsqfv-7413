import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MAIN_PY = REPO_ROOT / "main.py"


class TestMainCopiesSheet(unittest.TestCase):
    def run_main(self, extra_env=None):
        tmp = tempfile.mkdtemp(prefix="makefun-main-test-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        work = Path(tmp) / "work"
        work.mkdir()
        out_dir = Path(tmp) / "out"
        shutil.copyfile(MAIN_PY, work / "main.py")
        (work / "keyframes.jpg").write_bytes(b"fake-jpeg-sheet-bytes")
        env = dict(os.environ)
        env["MAKEFUN_OUTPUT_DIR"] = str(out_dir)
        if extra_env:
            env.update(extra_env)
        proc = subprocess.run(
            [sys.executable, str(work / "main.py")],
            capture_output=True, text=True, env=env, cwd=str(work),
        )
        return proc, out_dir

    def test_copies_keyframes_to_output_entry_png_and_prints_path(self):
        proc, out_dir = self.run_main()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        expected = out_dir / "entry.png"
        self.assertEqual(proc.stdout.strip(), str(expected))
        self.assertTrue(expected.is_file())
        self.assertEqual(expected.read_bytes(), b"fake-jpeg-sheet-bytes")

    def test_output_dir_is_created_when_missing(self):
        proc, out_dir = self.run_main()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((out_dir / "entry.png").is_file())


if __name__ == "__main__":
    unittest.main()
