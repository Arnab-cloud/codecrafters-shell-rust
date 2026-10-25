[![progress-banner](https://backend.codecrafters.io/progress/shell/a8850ae6-e0eb-4f41-a021-4ca0dd1cd545)](https://app.codecrafters.io/users/Arnab-cloud?r=2qF)

This is a starting point for Rust solutions to the
["Build Your Own Shell" Challenge](https://app.codecrafters.io/courses/shell/overview).

In this challenge, you'll build your own POSIX compliant shell that's capable of
interpreting shell commands, running external programs and builtin commands like
cd, pwd, echo and more. Along the way, you'll learn about shell command parsing,
REPLs, builtin commands, and more.

**Note**: If you're viewing this repo on GitHub, head over to
[codecrafters.io](https://codecrafters.io) to try the challenge.

# Passing the first stage

The entry point for your `shell` implementation is in `src/main.rs`. Study and
uncomment the relevant code, then run the command below to execute the tests on
our servers:

```sh
codecrafters submit
```

Time to move on to the next stage!

# Stage 2 & beyond

Note: This section is for stages 2 and beyond.

1. Ensure you have `cargo (1.96)` installed locally
1. Run `./your_program.sh` to run your program, which is implemented in
   `src/main.rs`. This command compiles your Rust project, so it might be slow
   the first time you run it. Subsequent runs will be fast.
1. Run `codecrafters submit` to submit your solution to CodeCrafters. Test
   output will be streamed to your terminal.

# SOME ISSUES with cd
-   cd with no args goes to $HOME (USERPROFILE on Windows), and cd ~ or ~/foo needs tilde expansion done by you.
-   cd - swaps with $OLDPWD and prints the new directory.
-   Logical vs physical paths: bash’s default is logical (cd .. after going through a symlink returns you to the symlink’s parent), while cd -P is physical. Rust’s current_dir() always returns the physical path, so if you want logical behavior you need to track $PWD yourself and normalize .. lexically before calling chdir.
-   CDPATH is optional, but some shells search it for relative targets.
-   Windows: set_current_dir handles drive-letter paths, but remember that the cwd is process-wide and paths like D:foo are drive-relative. Also, current_dir() may return \\?\-prefixed paths if you canonicalize, so avoid fs::canonicalize for display.
-   Child processes inherit the cwd automatically, so cd must be a builtin run in the shell process itself, not spawned as a child.
