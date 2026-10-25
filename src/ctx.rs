use crate::is_executable::is_executable;
use std::env;
use std::fs;
use std::io::{Stdout, Write};
use std::path::{Path, PathBuf};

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
        find_executable_in_path(executable)
    }
}

fn find_executable_in_path(cmd: &str) -> Option<PathBuf> {
    let Some(paths) = env::var_os("PATH") else {
        return None;
    };

    for path in env::split_paths(&paths) {
        if path.is_dir() {
            for filepath in fs::read_dir(&path).unwrap() {
                let Ok(filepath) = filepath else {
                    continue;
                };
                let filepath = filepath.path();
                let Some(file_stem) = get_file_stem(&filepath) else {
                    continue;
                };
                if file_stem.eq(cmd) && is_executable(&filepath) {
                    return Some(filepath);
                }
            }
        }
        if let Some(file_stem) = get_file_stem(&path)
            && file_stem.eq(cmd)
        {
            return Some(path);
        }
    }
    None
}

fn get_file_stem(path: &Path) -> Option<String> {
    if !path.is_file() {
        return None;
    }
    let Some(filename) = path.file_name() else {
        return None;
    };
    let Some(filename) = filename.to_str() else {
        return None;
    };
    Some(filename.split('.').next().unwrap_or("").to_string())
}
