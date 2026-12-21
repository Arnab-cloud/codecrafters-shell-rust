use std::io::{Stdout, Write};
use std::path::{Path, PathBuf};
use std::{env, str};

use crate::is_executable::is_executable;

pub struct Ctx {
    stdout: Stdout,
    pub should_exit: bool,
}

impl Ctx {
    pub fn new(stdout: Stdout) -> Ctx {
        Ctx {
            stdout,
            should_exit: false,
        }
    }

    pub fn write(&mut self, content: &[u8]) {
        self.stdout.write_all(content).unwrap();
        self.stdout.flush().unwrap();
    }

    pub fn find_executable(&self, executable: &str) -> Option<PathBuf> {
        if executable.is_empty() {
            return None;
        }
        #[cfg(target_os = "windows")]
        {
            find_executable_windows(executable)
        }
        #[cfg(not(target_os = "windows"))]
        {
            find_executable_unix(executable)
        }
    }
}

fn find_executable_unix(path: &str) -> Option<PathBuf> {
    let executable = PathBuf::from(path);
    if path.find("/") != None || path.find(r"\") != None {
        if is_executable(&executable) {
            return Some(executable);
        }
        return None;
    }
    try_env_paths_unix(&executable)
}

fn find_executable_windows(path: &str) -> Option<PathBuf> {
    let executable = PathBuf::from(path);
    let path_exts = env::var_os("PATHEXT")
        .and_then(|s| s.into_string().ok())
        .unwrap_or(".COM;.EXE;.BAT;.CMD".into());
    let path_exts: Vec<String> = path_exts
        .split(';')
        .filter(|&s| !s.is_empty())
        .map(|s| s.strip_prefix('.').unwrap_or(s).to_lowercase())
        .collect();
    if path.find("/") != None || path.find(r"\") != None {
        return check_ext_variants(&executable, &path_exts);
    }
    try_env_paths_windows(path, &path_exts)
}

fn try_env_paths_windows(cmd: &str, path_exts: &[String]) -> Option<PathBuf> {
    let Some(paths) = env::var_os("PATH") else {
        return None;
    };
    for path in env::split_paths(&paths) {
        if path.is_empty() {
            continue;
        }
        let mut candidate_path = path.to_owned();
        candidate_path.push(cmd);
        if let Some(existing_path) = check_ext_variants(&candidate_path, path_exts) {
            return Some(existing_path);
        }
    }
    None
}

fn try_env_paths_unix(executable: &Path) -> Option<PathBuf> {
    let Some(paths) = env::var_os("PATH") else {
        return None;
    };
    for path in env::split_paths(&paths) {
        if path.is_empty() {
            continue;
        }
        let mut candidate_path = path.to_owned();
        candidate_path.push(executable);
        if is_executable(&candidate_path) {
            return Some(candidate_path);
        }
    }
    None
}

fn check_ext_variants(path: &Path, path_exts: &[String]) -> Option<PathBuf> {
    if let Some(ext) = path.extension() {
        let ext = &ext.to_str().unwrap_or("");
        for valid_ext in path_exts {
            if !valid_ext.eq_ignore_ascii_case(ext) {
                continue;
            }
            if !is_executable(path) {
                continue;
            }
            return Some(path.to_path_buf());
        }
    }
    for ext in path_exts {
        if ext.is_empty() {
            continue;
        }
        let candidate_path = path.with_added_extension(ext);
        if is_executable(&candidate_path) {
            return Some(candidate_path);
        }
    }
    None
}
