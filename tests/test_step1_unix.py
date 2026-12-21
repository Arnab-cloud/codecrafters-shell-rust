"""
Step 1 tests, Linux / macOS.

Rules under test:
  * A command is runnable iff it is a REGULAR FILE with an execute bit.
  * The name is matched EXACTLY. Nothing is ever appended to it.
  * PATHEXT is ignored completely, even when set in the environment.
  * Explicit paths (containing '/') never search PATH.

Run:  python3 -m unittest -v test_step1_unix
"""

import os
import unittest

from shelltest_common import (
    IS_WIN,
    BonusEmptyInputTests,
    EOFTests,
    RegressionTests,
    ShellTestCase,
)

if IS_WIN:
    raise unittest.SkipTest("Unix-only suite")

SCRIPT = "#!/bin/sh\nprintf 'hi from %s\\n' \"$0\"\n"


class UnixCase(ShellTestCase):
    def mkexe(self, directory, name, mode=0o755, body=SCRIPT):
        p = os.path.join(directory, name)
        with open(p, "w") as f:
            f.write(body)
        os.chmod(p, mode)
        return p


class TestEOF(EOFTests, UnixCase):
    pass


class TestRegression(RegressionTests, UnixCase):
    pass


class TestBonusEmptyInput(BonusEmptyInputTests, UnixCase):
    pass


class TestLookupBasic(UnixCase):
    def test_finds_exact_name_in_path(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "foo")
        self.assert_type_found(self.run_shell("type foo\n", path=[d]), "foo", p)

    def test_not_found(self):
        d = self.mkdir("bin")
        self.assert_type_missing(self.run_shell("type nope\n", path=[d]), "nope")

    def test_file_without_exec_bit_is_not_a_match(self):
        d = self.mkdir("bin")
        self.mkexe(d, "foo", mode=0o644)
        self.assert_type_missing(self.run_shell("type foo\n", path=[d]), "foo")

    def test_directory_is_never_a_match(self):
        d = self.mkdir("bin")
        os.makedirs(os.path.join(d, "foo"), mode=0o755)
        self.assert_type_missing(self.run_shell("type foo\n", path=[d]), "foo")

    def test_exec_dir_does_not_hide_later_real_binary(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        os.makedirs(os.path.join(d1, "foo"), mode=0o755)
        p = self.mkexe(d2, "foo")
        self.assert_type_found(self.run_shell("type foo\n", path=[d1, d2]), "foo", p)

    def test_non_exec_file_does_not_hide_later_real_binary(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        self.mkexe(d1, "foo", mode=0o644)
        p = self.mkexe(d2, "foo")
        self.assert_type_found(self.run_shell("type foo\n", path=[d1, d2]), "foo", p)

    def test_first_path_dir_wins(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        p1 = self.mkexe(d1, "foo")
        self.mkexe(d2, "foo")
        self.assert_type_found(self.run_shell("type foo\n", path=[d1, d2]), "foo", p1)

    def test_skips_missing_and_empty_path_entries(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "foo")
        r = self.run_shell("type foo\n", path=["/definitely/not/here", "", d])
        self.assert_type_found(r, "foo", p)

    def test_unreadable_path_dir_does_not_panic(self):
        if os.geteuid() == 0:
            self.skipTest("root ignores permission bits; run as a normal user")
        bad, good = self.mkdir("bad"), self.mkdir("good")
        os.chmod(bad, 0o000)
        self.addCleanup(os.chmod, bad, 0o755)
        p = self.mkexe(good, "foo")
        self.assert_type_found(self.run_shell("type foo\n", path=[bad, good]), "foo", p)

    def test_symlink_to_executable_is_found(self):
        d = self.mkdir("bin")
        real = self.mkexe(d, "real")
        link = os.path.join(d, "alias")
        os.symlink(real, link)
        self.assert_type_found(self.run_shell("type alias\n", path=[d]), "alias", link)

    def test_builtin_beats_path(self):
        d = self.mkdir("bin")
        self.mkexe(d, "echo")
        r = self.run_shell("type echo\n", path=[d])
        self.assertIn("echo is a shell builtin", r.out, r.info())

    def test_path_variable_unset_entirely(self):
        r = self.run_shell("type foo\n", unset_path=True)
        self.assert_type_missing(r, "foo")


class TestDottedNames(UnixCase):
    """Dots are ordinary characters. Nothing may be split on them."""

    def test_name_with_extension(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "foo.sh")
        self.assert_type_found(self.run_shell("type foo.sh\n", path=[d]), "foo.sh", p)

    def test_versioned_name(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "python3.11")
        self.assert_type_found(
            self.run_shell("type python3.11\n", path=[d]), "python3.11", p
        )

    def test_multiple_dots(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "a.b.c.d")
        self.assert_type_found(self.run_shell("type a.b.c.d\n", path=[d]), "a.b.c.d", p)

    def test_stem_does_not_match_dotted_file(self):
        d = self.mkdir("bin")
        self.mkexe(d, "foo.sh")
        self.assert_type_missing(self.run_shell("type foo\n", path=[d]), "foo")

    def test_prefix_does_not_match(self):
        d = self.mkdir("bin")
        self.mkexe(d, "python3.11")
        self.assert_type_missing(self.run_shell("type python3\n", path=[d]), "python3")

    def test_missing_dotted_name(self):
        d = self.mkdir("bin")
        self.assert_type_missing(
            self.run_shell("type nothere.sh\n", path=[d]), "nothere.sh"
        )

    def test_leading_dot_name(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, ".hidden")
        self.assert_type_found(self.run_shell("type .hidden\n", path=[d]), ".hidden", p)


class TestPathextIsIgnored(UnixCase):
    """PATHEXT means nothing on Unix, even if it happens to be in the environment."""

    def test_extension_not_appended_even_when_pathext_set(self):
        d = self.mkdir("bin")
        self.mkexe(d, "tool.exe")
        r = self.run_shell("type tool\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_missing(r, "tool")

    def test_exact_name_still_found_when_pathext_set(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "tool")
        r = self.run_shell("type tool\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_found(r, "tool", p)

    def test_full_name_with_listed_extension_found_by_exact_name(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "tool.exe")
        r = self.run_shell("type tool.exe\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_found(r, "tool.exe", p)

    def test_exec_bit_still_required_when_pathext_set(self):
        d = self.mkdir("bin")
        self.mkexe(d, "tool.exe", mode=0o644)
        r = self.run_shell("type tool.exe\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_missing(r, "tool.exe")

    def test_unlisted_extension_exec_file_is_found_by_exact_name(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "foo.ex")
        r = self.run_shell("type foo.ex\n", path=[d], pathext=".EXE;.CMD")
        self.assert_type_found(r, "foo.ex", p)

    def test_garbage_pathext_does_not_panic(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "foo")
        for val in ("", ";", ";;", ".EXE;;.CMD;", "EXE", "..", " "):
            with self.subTest(pathext=val):
                r = self.run_shell("type foo\n", path=[d], pathext=val)
                self.assert_type_found(r, "foo", p)


class TestExplicitPaths(UnixCase):
    def test_absolute_path(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "tool")
        r = self.run_shell(f"type {p}\n", path=[])
        self.assertFalse(r.timed_out, r.info())
        self.assertIn(p, r.out, r.info())
        self.assertNotIn("not found", r.out, r.info())

    def test_relative_dot_slash(self):
        d = self.mkdir("work")
        self.mkexe(d, "tool")
        r = self.run_shell("type ./tool\n", path=[], cwd=d)
        self.assertNotIn("not found", r.out, r.info())
        self.assertIn("tool", r.out, r.info())

    def test_relative_subdir(self):
        d = self.mkdir("work")
        sub = os.path.join(d, "sub")
        os.makedirs(sub)
        self.mkexe(sub, "tool")
        r = self.run_shell("type sub/tool\n", path=[], cwd=d)
        self.assertNotIn("not found", r.out, r.info())

    def test_explicit_path_does_not_search_path(self):
        bin_, work = self.mkdir("bin"), self.mkdir("work")
        self.mkexe(bin_, "ghost")
        r = self.run_shell("type ./ghost\n", path=[bin_], cwd=work)
        self.assertIn(
            "not found", r.out, "explicit path wrongly resolved via PATH\n" + r.info()
        )

    def test_subdir_form_does_not_search_path(self):
        bin_, work = self.mkdir("bin"), self.mkdir("work")
        os.makedirs(os.path.join(bin_, "sub"))
        self.mkexe(os.path.join(bin_, "sub"), "ghost")
        r = self.run_shell("type sub/ghost\n", path=[bin_], cwd=work)
        self.assertIn("not found", r.out, r.info())

    def test_explicit_path_without_exec_bit(self):
        d = self.mkdir("work")
        self.mkexe(d, "tool", mode=0o644)
        r = self.run_shell("type ./tool\n", path=[], cwd=d)
        self.assertIn("not found", r.out, r.info())

    def test_explicit_missing_path(self):
        r = self.run_shell("type /no/such/tool\n", path=[])
        self.assertIn("not found", r.out, r.info())
        self.assert_no_panic(r)

    def test_explicit_path_to_directory(self):
        d = self.mkdir("work")
        os.makedirs(os.path.join(d, "sub"), mode=0o755)
        r = self.run_shell("type ./sub\n", path=[], cwd=d)
        self.assertIn("not found", r.out, r.info())

    def test_explicit_path_ignores_pathext(self):
        d = self.mkdir("work")
        self.mkexe(d, "tool.exe")
        r = self.run_shell("type ./tool\n", path=[], cwd=d, pathext=".EXE")
        self.assertIn("not found", r.out, r.info())


class TestRunning(UnixCase):
    def test_run_from_path(self):
        d = self.mkdir("bin")
        self.mkexe(d, "hello")
        r = self.run_shell("hello\n", path=[d])
        self.assertIn("hi from", r.out, r.info())

    def test_run_explicit_relative_path_not_on_path(self):
        d = self.mkdir("work")
        self.mkexe(d, "hello")
        r = self.run_shell("./hello\n", path=[], cwd=d)
        self.assertIn("hi from", r.out, r.info())

    def test_run_explicit_absolute_path_not_on_path(self):
        d = self.mkdir("bin")
        p = self.mkexe(d, "hello")
        r = self.run_shell(f"{p}\n", path=[], cwd=self.tmp)
        self.assertIn(
            "hi from", r.out, "resolved path not used to run program\n" + r.info()
        )

    def test_run_explicit_path_in_subdir_with_path_set_elsewhere(self):
        # Another `hello` sits on PATH; the explicit path must win.
        bin_, work = self.mkdir("bin"), self.mkdir("work")
        self.mkexe(bin_, "hello", body="#!/bin/sh\nprintf 'FROM-PATH\\n'\n")
        sub = os.path.join(work, "sub")
        os.makedirs(sub)
        self.mkexe(sub, "hello", body="#!/bin/sh\nprintf 'FROM-SUB\\n'\n")
        r = self.run_shell("sub/hello\n", path=[bin_], cwd=work)
        self.assertIn("FROM-SUB\n", r.out, r.info())
        self.assertNotIn("FROM-PATH", r.out, r.info())

    def test_runs_the_same_file_type_reports(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        self.mkexe(d1, "who", body="#!/bin/sh\nprintf 'A\\n'\n")
        self.mkexe(d2, "who", body="#!/bin/sh\nprintf 'B\\n'\n")
        r = self.run_shell("who\n", path=[d1, d2])
        self.assertIn("A\n", r.out, r.info())
        self.assertNotIn("B\n", r.out, r.info())

    def test_non_exec_file_earlier_in_path_is_skipped_when_running(self):
        d1, d2 = self.mkdir("a"), self.mkdir("b")
        self.mkexe(d1, "who", mode=0o644, body="#!/bin/sh\nprintf 'A\\n'\n")
        self.mkexe(d2, "who", body="#!/bin/sh\nprintf 'B\\n'\n")
        r = self.run_shell("who\n", path=[d1, d2])
        self.assertIn("B\n", r.out, r.info())

    def test_command_not_found_message(self):
        d = self.mkdir("bin")
        r = self.run_shell("nonexistent_cmd\n", path=[d])
        self.assertIn("nonexistent_cmd: command not found", r.out, r.info())

    def test_shell_survives_failed_command(self):
        d = self.mkdir("bin")
        r = self.run_shell("nonexistent_cmd\necho still-alive\n", path=[d])
        self.assertIn("still-alive", r.out, r.info())

    def test_shell_survives_running_a_directory(self):
        d = self.mkdir("work")
        os.makedirs(os.path.join(d, "sub"))
        r = self.run_shell("./sub\necho still-alive\n", path=[], cwd=d)
        self.assertIn("still-alive", r.out, r.info())


if __name__ == "__main__":
    unittest.main(verbosity=2)
