"""
Step 1 tests, Windows only.

Rules under test:
  * Runnability is decided by EXTENSION (PATHEXT), not by a permission bit.
  * PATHEXT is split on ';', empty entries ignored, compared case-insensitively.
    If PATHEXT is unset the default is  .COM;.EXE;.BAT;.CMD
  * name already ends in a PATHEXT extension (git.exe)  -> try it as-is first,
    then try name + each extension, in PATHEXT order.
  * name does NOT end in a PATHEXT extension            -> ONLY name + ext is tried.
    So `foo.ex` is looked up as foo.ex.exe / foo.ex.cmd, never as a bare `foo.ex`,
    and `python3.11` resolves to python3.11.exe (".11" is not an extension).
  * A file with no extension is never runnable. Directories are never a match.
  * PATH directory order beats PATHEXT order.
  * Explicit paths (contain '\\' or '/') never search PATH.
  * Matching is case-insensitive (the filesystem is).

Run (from a normal prompt, after `cargo build`):
    python -m unittest -v test_step1_windows
Optionally:  set SHELL_BIN=C:\\path\\to\\codecrafters-shell.exe

Running tests copy C:\\Windows\\System32\\cmd.exe around as a stand-in "real .exe"
and invoke it as   <name> /c echo MARK.
"""

import os
import shutil
import unittest

from shelltest_common import (
    IS_WIN,
    BonusEmptyInputTests,
    EOFTests,
    RegressionTests,
    ShellTestCase,
)

if not IS_WIN:
    raise unittest.SkipTest("Windows-only suite")

KEEP_ENV = (
    "SYSTEMROOT",
    "SYSTEMDRIVE",
    "WINDIR",
    "COMSPEC",
    "TEMP",
    "TMP",
    "USERPROFILE",
    "HOMEDRIVE",
    "HOMEPATH",
)
DEFAULT_PATHEXT = ".COM;.EXE;.BAT;.CMD"


class WinCase(ShellTestCase):
    def base_env(self):
        env = {k: v for k, v in os.environ.items() if k.upper() in KEEP_ENV}
        env["HOME"] = self.tmp
        return env  # note: no PATHEXT unless a test sets it

    def np(self, s):
        # case-insensitive, slash-insensitive, ignore the \\?\ verbatim prefix
        return s.replace("\\\\?\\", "").replace("/", "\\").lower()

    def mkfile(self, directory, name, content=b""):
        p = os.path.join(directory, name)
        with open(p, "wb") as f:
            f.write(content)
        return p

    def mkcmd(self, directory, name, marker):
        """A runnable batch file that prints `marker`."""
        return self.mkfile(directory, name, f"@echo off\r\necho {marker}\r\n".encode())

    def mkexe(self, directory, name):
        """A real runnable .exe (copy of cmd.exe). Use as: <name> /c echo MARK"""
        src = os.path.join(os.environ["SystemRoot"], "System32", "cmd.exe")
        p = os.path.join(directory, name)
        shutil.copy(src, p)
        return p


class TestEOF(EOFTests, WinCase):
    pass


class TestRegression(RegressionTests, WinCase):
    pass


class TestBonusEmptyInput(BonusEmptyInputTests, WinCase):
    pass


class TestLookupBasic(WinCase):
    def test_finds_exe_with_default_pathext_when_unset(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe")
        r = self.run_shell("type tool\n", path=[d])  # PATHEXT not in env
        self.assert_type_found(r, "tool", p)

    def test_default_pathext_includes_bat_and_cmd(self):
        d = self.mkdir("bin")
        p1 = self.mkfile(d, "a.bat")
        p2 = self.mkfile(d, "b.cmd")
        p3 = self.mkfile(d, "c.com")
        r = self.run_shell("type a\ntype b\ntype c\n", path=[d])
        self.assert_type_found(r, "a", p1)
        self.assert_type_found(r, "b", p2)
        self.assert_type_found(r, "c", p3)

    def test_default_pathext_order_is_com_exe_bat_cmd(self):
        d = self.mkdir("bin")
        self.mkfile(d, "t.cmd")
        self.mkfile(d, "t.bat")
        p = self.mkfile(d, "t.exe")
        r = self.run_shell("type t\n", path=[d])
        self.assert_type_found(r, "t", p)

    def test_not_found(self):
        d = self.mkdir("bin")
        self.assert_type_missing(self.run_shell("type nope\n", path=[d]), "nope")

    def test_extensionless_file_is_not_runnable(self):
        d = self.mkdir("bin")
        self.mkfile(d, "plain")
        r = self.run_shell("type plain\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_missing(r, "plain")

    def test_directory_named_like_an_exe_is_not_a_match(self):
        d = self.mkdir("bin")
        os.makedirs(os.path.join(d, "tool.exe"))
        r = self.run_shell("type tool\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_missing(r, "tool")

    def test_directory_exe_does_not_hide_later_real_file(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        os.makedirs(os.path.join(d1, "tool.exe"))
        p = self.mkfile(d2, "tool.exe")
        r = self.run_shell("type tool\n", path=[d1, d2], pathext=DEFAULT_PATHEXT)
        self.assert_type_found(r, "tool", p)

    def test_first_path_dir_wins(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        p1 = self.mkfile(d1, "tool.exe")
        self.mkfile(d2, "tool.exe")
        r = self.run_shell("type tool\n", path=[d1, d2], pathext=DEFAULT_PATHEXT)
        self.assert_type_found(r, "tool", p1)

    def test_skips_missing_and_empty_path_entries(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe")
        r = self.run_shell(
            "type tool\n",
            path=[r"Z:\definitely\not\here", "", d],
            pathext=DEFAULT_PATHEXT,
        )
        self.assert_type_found(r, "tool", p)

    def test_builtin_beats_path(self):
        d = self.mkdir("bin")
        self.mkfile(d, "echo.exe")
        r = self.run_shell("type echo\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assertIn("echo is a shell builtin", r.out, r.info())

    def test_path_variable_unset_entirely(self):
        r = self.run_shell("type foo\n", unset_path=True)
        self.assert_type_missing(r, "foo")

    def test_name_is_case_insensitive(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe")
        r = self.run_shell("type TOOL\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_found(r, "TOOL", p)


class TestPathext(WinCase):
    def test_appends_extension(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe")
        r = self.run_shell("type tool\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_found(r, "tool", p)

    def test_custom_pathext_only_lists_what_it_says(self):
        d = self.mkdir("bin")
        self.mkfile(d, "tool.exe")  # not in this PATHEXT
        p = self.mkfile(d, "tool.cmd")
        r = self.run_shell("type tool\n", path=[d], pathext=".CMD")
        self.assert_type_found(r, "tool", p)

    def test_order_exe_first(self):
        d = self.mkdir("bin")
        self.mkfile(d, "tool.cmd")
        p = self.mkfile(d, "tool.exe")
        r = self.run_shell("type tool\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_found(r, "tool", p)

    def test_order_cmd_first(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.cmd")
        self.mkfile(d, "tool.exe")
        r = self.run_shell("type tool\n", path=[d], pathext=".CMD;.EXE")
        self.assert_type_found(r, "tool", p)

    def test_path_dir_order_beats_pathext_order(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        p1 = self.mkfile(d1, "tool.cmd")
        self.mkfile(d2, "tool.exe")
        r = self.run_shell("type tool\n", path=[d1, d2], pathext=".EXE;.CMD")
        self.assert_type_found(r, "tool", p1)

    def test_pathext_value_case_variants(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe")
        for val in (".exe", ".EXE", ".ExE"):
            with self.subTest(pathext=val):
                r = self.run_shell("type tool\n", path=[d], pathext=val)
                self.assert_type_found(r, "tool", p)

    def test_file_extension_case_variant(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.EXE")
        r = self.run_shell("type tool\n", path=[d], pathext=".exe")
        self.assert_type_found(r, "tool", p)

    def test_empty_entries_are_ignored(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.cmd")
        r = self.run_shell("type tool\n", path=[d], pathext=".EXE;;.CMD;")
        self.assert_type_found(r, "tool", p)

    def test_garbage_pathext_does_not_panic(self):
        d = self.mkdir("bin")
        for val in ("", ";", ";;", " ", "EXE", ".."):
            with self.subTest(pathext=val):
                r = self.run_shell("type tool\n", path=[d], pathext=val)
                self.assert_no_panic(r)
                self.assertFalse(r.timed_out, r.info())

    def test_unlisted_extension_not_matched(self):
        d = self.mkdir("bin")
        self.mkfile(d, "tool.txt")
        r = self.run_shell("type tool\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_missing(r, "tool")

    # ---- name already carries an extension ---------------------------
    def test_name_with_listed_extension_found_as_is(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "git.exe")
        r = self.run_shell("type git.exe\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_found(r, "git.exe", p)

    def test_name_with_listed_extension_different_case(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "git.exe")
        r = self.run_shell("type GIT.EXE\n", path=[d], pathext=".exe;.cmd")
        self.assert_type_found(r, "GIT.EXE", p)

    def test_as_is_wins_over_appended(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe")
        self.mkfile(d, "tool.exe.cmd")
        r = self.run_shell("type tool.exe\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_found(r, "tool.exe", p)

    def test_listed_extension_falls_back_to_appending(self):
        # `tool.exe` does not exist as-is, but `tool.exe.cmd` does
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe.cmd")
        r = self.run_shell("type tool.exe\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_found(r, "tool.exe", p)

    # ---- name carries an extension that is NOT in PATHEXT ------------
    def test_unlisted_extension_in_name_is_not_runnable_as_is(self):
        d = self.mkdir("bin")
        self.mkfile(d, "foo.ex")
        r = self.run_shell("type foo.ex\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_missing(r, "foo.ex")

    def test_unlisted_extension_in_name_gets_extension_appended(self):
        d = self.mkdir("bin")
        self.mkfile(d, "foo.ex")  # decoy, must not be picked
        p = self.mkfile(d, "foo.ex.exe")
        r = self.run_shell("type foo.ex\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_found(r, "foo.ex", p)

    def test_script_extension_in_name_is_not_runnable_as_is(self):
        d = self.mkdir("bin")
        self.mkfile(d, "build.ps1")
        r = self.run_shell("type build.ps1\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_missing(r, "build.ps1")

    def test_versioned_name_resolves_to_versioned_exe(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "python3.11.exe")
        r = self.run_shell("type python3.11\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_found(r, "python3.11", p)

    def test_stem_before_dot_does_not_match(self):
        d = self.mkdir("bin")
        self.mkfile(d, "python3.exe")
        r = self.run_shell("type python3.11\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_missing(r, "python3.11")

    def test_prefix_does_not_match(self):
        d = self.mkdir("bin")
        self.mkfile(d, "python3.11.exe")
        r = self.run_shell("type python3\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_missing(r, "python3")

    def test_multiple_dots(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "a.b.c.exe")
        r = self.run_shell("type a.b.c\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_found(r, "a.b.c", p)

    def test_missing_dotted_name_does_not_panic(self):
        d = self.mkdir("bin")
        r = self.run_shell("type nothere.sh\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assert_type_missing(r, "nothere.sh")


class TestExplicitPaths(WinCase):
    def test_absolute_with_extension(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe")
        r = self.run_shell(f"type {p}\n", path=[], pathext=DEFAULT_PATHEXT)
        self.assertNotIn("not found", r.out, r.info())
        self.assertIn(self.np(p), self.np(r.out), r.info())

    def test_absolute_without_extension_appends_pathext(self):
        d = self.mkdir("bin")
        p = self.mkfile(d, "tool.exe")
        r = self.run_shell(
            "type " + os.path.join(d, "tool") + "\n", path=[], pathext=DEFAULT_PATHEXT
        )
        self.assertNotIn("not found", r.out, r.info())
        self.assertIn(self.np(p), self.np(r.out), r.info())
        self.assert_no_panic(r)

    def test_relative_backslash(self):
        d = self.mkdir("work")
        self.mkfile(d, "tool.exe")
        r = self.run_shell("type .\\tool\n", path=[], cwd=d, pathext=DEFAULT_PATHEXT)
        self.assertNotIn("not found", r.out, r.info())
        self.assertIn("tool.exe", self.np(r.out), r.info())

    def test_relative_forward_slash(self):
        d = self.mkdir("work")
        self.mkfile(d, "tool.exe")
        r = self.run_shell("type ./tool\n", path=[], cwd=d, pathext=DEFAULT_PATHEXT)
        self.assertNotIn("not found", r.out, r.info())
        self.assertIn("tool.exe", self.np(r.out), r.info())

    def test_relative_subdir_mixed_separators(self):
        d = self.mkdir("work")
        sub = os.path.join(d, "sub")
        os.makedirs(sub)
        self.mkfile(sub, "tool.cmd")
        r = self.run_shell("type sub/tool\n", path=[], cwd=d, pathext=DEFAULT_PATHEXT)
        self.assertNotIn("not found", r.out, r.info())

    def test_explicit_path_does_not_search_path(self):
        bin_, work = self.mkdir("bin"), self.mkdir("work")
        self.mkfile(bin_, "ghost.exe")
        r = self.run_shell(
            "type .\\ghost\n", path=[bin_], cwd=work, pathext=DEFAULT_PATHEXT
        )
        self.assertIn(
            "not found", r.out, "explicit path wrongly resolved via PATH\n" + r.info()
        )

    def test_explicit_path_with_unlisted_extension(self):
        d = self.mkdir("work")
        self.mkfile(d, "notes.txt")
        r = self.run_shell(
            "type .\\notes.txt\n", path=[], cwd=d, pathext=DEFAULT_PATHEXT
        )
        self.assertIn("not found", r.out, r.info())

    def test_explicit_missing_path(self):
        r = self.run_shell(
            "type C:\\no\\such\\tool\n", path=[], pathext=DEFAULT_PATHEXT
        )
        self.assertIn("not found", r.out, r.info())
        self.assert_no_panic(r)

    def test_explicit_path_to_directory(self):
        d = self.mkdir("work")
        os.makedirs(os.path.join(d, "sub.exe"))
        r = self.run_shell("type .\\sub.exe\n", path=[], cwd=d, pathext=DEFAULT_PATHEXT)
        self.assertIn("not found", r.out, r.info())


class TestRunning(WinCase):
    def test_run_exe_from_path(self):
        d = self.mkdir("bin")
        self.mkexe(d, "hello.exe")
        r = self.run_shell("hello /c echo MARK\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assertIn("MARK", r.out, r.info())

    def test_run_cmd_script_via_pathext(self):
        d = self.mkdir("bin")
        self.mkcmd(d, "hello.cmd", "CMD-MARK")
        r = self.run_shell("hello\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assertIn("CMD-MARK", r.out, r.info())

    def test_run_bat_script_with_default_pathext(self):
        d = self.mkdir("bin")
        self.mkcmd(d, "hello.bat", "BAT-MARK")
        r = self.run_shell("hello\n", path=[d])  # PATHEXT unset
        self.assertIn("BAT-MARK", r.out, r.info())

    def test_run_follows_pathext_order(self):
        d = self.mkdir("bin")
        self.mkcmd(d, "hello.cmd", "CMD-MARK")
        self.mkcmd(d, "hello.bat", "BAT-MARK")
        r = self.run_shell("hello\n", path=[d], pathext=".BAT;.CMD")
        self.assertIn("BAT-MARK", r.out, r.info())
        self.assertNotIn("CMD-MARK", r.out, r.info())

    def test_run_explicit_absolute_path_not_on_path(self):
        d = self.mkdir("bin")
        p = self.mkcmd(d, "hello.cmd", "ABS-MARK")
        r = self.run_shell(f"{p}\n", path=[], pathext=DEFAULT_PATHEXT)
        self.assertIn(
            "ABS-MARK", r.out, "resolved path not used to run program\n" + r.info()
        )

    def test_run_explicit_absolute_path_without_extension(self):
        d = self.mkdir("bin")
        self.mkcmd(d, "hello.cmd", "ABS-MARK")
        r = self.run_shell(
            os.path.join(d, "hello") + "\n", path=[], pathext=DEFAULT_PATHEXT
        )
        self.assertIn("ABS-MARK", r.out, r.info())

    def test_run_explicit_relative_path_not_on_path(self):
        d = self.mkdir("work")
        self.mkcmd(d, "hello.cmd", "REL-MARK")
        r = self.run_shell(".\\hello\n", path=[], cwd=d, pathext=DEFAULT_PATHEXT)
        self.assertIn("REL-MARK", r.out, r.info())

    def test_explicit_path_wins_over_same_name_on_path(self):
        bin_, work = self.mkdir("bin"), self.mkdir("work")
        self.mkcmd(bin_, "hello.cmd", "FROM-PATH")
        sub = os.path.join(work, "sub")
        os.makedirs(sub)
        self.mkcmd(sub, "hello.cmd", "FROM-SUB")
        r = self.run_shell(
            "sub\\hello\n", path=[bin_], cwd=work, pathext=DEFAULT_PATHEXT
        )
        self.assertIn("FROM-SUB", r.out, r.info())
        self.assertNotIn("FROM-PATH", r.out, r.info())

    def test_runs_the_same_file_type_reports(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        self.mkcmd(d1, "who.cmd", "MARK-A")
        self.mkcmd(d2, "who.cmd", "MARK-B")
        r = self.run_shell("who\n", path=[d1, d2], pathext=DEFAULT_PATHEXT)
        self.assertIn("MARK-A", r.out, r.info())
        self.assertNotIn("MARK-B", r.out, r.info())

    def test_extensionless_file_is_not_run(self):
        d = self.mkdir("bin")
        self.mkfile(d, "plain", b"not a program")
        r = self.run_shell("plain\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assertIn("plain: command not found", r.out, r.info())

    def test_command_not_found_message(self):
        d = self.mkdir("bin")
        r = self.run_shell("nonexistent_cmd\n", path=[d], pathext=DEFAULT_PATHEXT)
        self.assertIn("nonexistent_cmd: command not found", r.out, r.info())

    def test_shell_survives_failed_command(self):
        d = self.mkdir("bin")
        r = self.run_shell(
            "nonexistent_cmd\necho still-alive\n", path=[d], pathext=DEFAULT_PATHEXT
        )
        self.assertIn("still-alive", r.out, r.info())


if __name__ == "__main__":
    unittest.main(verbosity=2)
