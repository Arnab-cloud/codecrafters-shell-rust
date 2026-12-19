use std::env;
use std::io::{Stdout, Write};
use std::path::{Path, PathBuf};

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
        let candidate_path = PathBuf::from(executable);
        let path_exts: String = env::var_os("PATHEXT")
            .unwrap_or("".into())
            .to_str()
            .unwrap_or("")
            .into();
        if let Some(existing_path) = try_relative_or_absolute_path(&candidate_path, &path_exts) {
            return Some(existing_path);
        }
        try_env_paths(executable, &path_exts)
    }
}

fn check_ext_variants(path: &Path, path_exts: &str) -> Option<PathBuf> {
    let path_exts = path_exts.to_lowercase();
    if let Some(ext) = path.extension() {
        if path_exts.find(&ext.to_str().unwrap_or("")) != None && is_executable(path) {
            return Some(path.to_path_buf());
        }
    } else {
        #[cfg(not(target_os = "windows"))]
        {
            if is_executable(path) {
                return Some(path.to_path_buf());
            }
            return None;
        }
    }
    for ext in path_exts.split(';').into_iter() {
        let candidate_path = path.with_added_extension(ext[1..].to_string());
        if is_executable(&candidate_path) {
            return Some(candidate_path);
        }
    }
    None
}

fn try_relative_or_absolute_path(path: &Path, path_exts: &str) -> Option<PathBuf> {
    let path_str = path.to_str().unwrap_or("");
    if path_str.find('/') == None && path_str.find(r"\") == None {
        return None;
    }
    check_ext_variants(&path, &path_exts)
}

fn try_env_paths(cmd: &str, path_exts: &str) -> Option<PathBuf> {
    let Some(paths) = env::var_os("PATH") else {
        return None;
    };
    for path in env::split_paths(&paths) {
        if path.is_empty() {
            continue;
        }
        let mut candidate_path = path.to_owned();
        candidate_path.push(cmd);
        if let Some(existing_path) = check_ext_variants(&candidate_path, &path_exts) {
            return Some(existing_path);
        }
    }
    None
}
