"""
Shared helpers + tests that behave identically on every platform.
Not run directly: test_step1_unix.py and test_step1_windows.py pull these in.

The shell is driven only through stdin/stdout (black box), so you can restructure
your code freely.

Binary location: set SHELL_BIN, or build with `cargo build` so that
<repo>/target/debug/codecrafters-shell[.exe] exists (this folder may sit inside <repo>).
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

IS_WIN = sys.platform == "win32"


def _default_shell_bin():
    exe = "codecrafters-shell" + (".exe" if IS_WIN else "")
    here = Path(__file__).resolve().parent
    for base in (here, here.parent):
        cand = base / "target" / "debug" / exe
        if cand.exists():
            return str(cand)
    return str(here.parent / "target" / "debug" / exe)


SHELL_BIN = os.environ.get("SHELL_BIN") or _default_shell_bin()


class Result:
    def __init__(self, rc, raw_out, err, timed_out=False):
        self.rc = rc
        self.raw = raw_out  # untouched stdout
        self.out = raw_out.replace("\r\n", "\n")  # normalised for assertions
        self.err = err
        self.timed_out = timed_out

    def info(self):
        return (
            f"rc={self.rc} timed_out={self.timed_out}\n"
            f"stdout={self.raw!r}\nstderr={self.err!r}"
        )


class ShellTestCase(unittest.TestCase):
    # ---- platform hooks (overridden in the Windows suite) -------------
    def base_env(self):
        return {"HOME": self.tmp}

    def np(self, s):
        """Normalise a path/output string before comparing."""
        return s

    # ---- plumbing ------------------------------------------------------
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="shtest_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def mkdir(self, name):
        d = os.path.join(self.tmp, name)
        os.makedirs(d, exist_ok=True)
        return d

    def run_shell(
        self, stdin, path=None, pathext=None, cwd=None, timeout=5, unset_path=False
    ):
        env = self.base_env()
        if not unset_path:
            env["PATH"] = os.pathsep.join(path or [])
        if pathext is not None:
            env["PATHEXT"] = pathext
        try:
            p = subprocess.run(
                [SHELL_BIN],
                input=stdin.encode(),
                capture_output=True,
                env=env,
                cwd=cwd or self.tmp,
                timeout=timeout,
            )
            return Result(
                p.returncode,
                p.stdout.decode(errors="replace"),
                p.stderr.decode(errors="replace"),
            )
        except subprocess.TimeoutExpired as e:
            partial = e.stdout or b""
            if isinstance(partial, bytes):
                partial = partial.decode(errors="replace")
            return Result(None, partial[:200], "", timed_out=True)

    # ---- assertions ----------------------------------------------------
    def assert_type_found(self, r, name, full_path):
        self.assertFalse(r.timed_out, r.info())
        self.assertNotIn("panicked", r.err, r.info())
        self.assertIn(self.np(f"{name} is {full_path}\n"), self.np(r.out), r.info())

    def assert_type_missing(self, r, name):
        self.assertFalse(r.timed_out, r.info())
        self.assertNotIn("panicked", r.err, r.info())
        self.assertIn(f"{name}: not found", r.out, r.info())

    def assert_no_panic(self, r):
        self.assertNotIn("panicked", r.err, r.info())


# =======================================================================
# Mixins: combine with a platform ShellTestCase subclass to run them
# =======================================================================
class EOFTests:
    def test_eof_on_empty_stdin_exits_zero(self):
        r = self.run_shell("")
        self.assertFalse(r.timed_out, "shell hangs/spins on EOF\n" + r.info())
        self.assertEqual(r.rc, 0, r.info())

    def test_eof_prints_newline_after_prompt(self):
        r = self.run_shell("")
        self.assertFalse(r.timed_out, r.info())
        self.assertEqual(r.out, "$ \n", r.info())

    def test_eof_after_commands(self):
        r = self.run_shell("echo hi\n")
        self.assertFalse(r.timed_out, r.info())
        self.assertEqual(r.rc, 0, r.info())
        self.assertIn("hi\n", r.out)

    def test_eof_without_trailing_newline_still_runs_last_line(self):
        r = self.run_shell("echo last")
        self.assertFalse(r.timed_out, r.info())
        self.assertIn("last\n", r.out, r.info())
        self.assertEqual(r.rc, 0, r.info())

    def test_no_panic_on_eof(self):
        self.assert_no_panic(self.run_shell(""))

    def test_exit_builtin_still_works(self):
        r = self.run_shell("exit\necho should-not-run\n")
        self.assertFalse(r.timed_out, r.info())
        self.assertEqual(r.rc, 0, r.info())
        self.assertNotIn("should-not-run", r.out)


class RegressionTests:
    def test_echo(self):
        self.assertIn("a b\n", self.run_shell("echo a b\n").out)

    def test_pwd(self):
        r = self.run_shell("pwd\n", cwd=self.tmp)
        self.assertIn(self.np(self.tmp), self.np(r.out), r.info())

    def test_cd_then_pwd(self):
        d = self.mkdir("sub")
        r = self.run_shell(f"cd {d}\npwd\n")
        self.assertIn(self.np(d), self.np(r.out), r.info())

    def test_cd_missing(self):
        r = self.run_shell("cd " + os.path.join(self.tmp, "no_such_dir") + "\n")
        self.assertIn("No such file or directory", r.out, r.info())

    def test_type_builtins(self):
        r = self.run_shell("type cd\ntype pwd\ntype exit\ntype type\ntype echo\n")
        for b in ("cd", "pwd", "exit", "type", "echo"):
            self.assertIn(f"{b} is a shell builtin", r.out, r.info())


class BonusEmptyInputTests:
    """Outside Step 1 scope. Reported separately; do not block Step 1."""

    def test_empty_line_is_silent(self):
        r = self.run_shell("\necho x\n")
        self.assertNotIn("command not found", r.out, r.info())

    def test_whitespace_only_line_is_silent(self):
        r = self.run_shell("   \necho x\n")
        self.assertNotIn("command not found", r.out, r.info())

    def test_crlf_line_endings(self):
        # Windows consoles deliver \r\n. No stray \r may leak into arguments/output.
        r = self.run_shell("echo hi\r\n")
        self.assertIn("hi", r.out, r.info())
        self.assertNotIn("hi\r", r.raw, "stray \\r left in argument\n" + r.info())
