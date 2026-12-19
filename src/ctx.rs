use std::env;
use std::io::{Stdout, Write};
use std::path::PathBuf;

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
    if cmd.is_empty() {
        return None;
    }

    let path_exts = env::var_os("PATHEXT")
        .unwrap_or(".COM;.EXE;.BAT;.CMD".into())
        .to_str()
        .unwrap_or("")
        .to_owned();

    if cmd.find('/') != None || cmd.find(r"\") != None {
        let candidate_path = PathBuf::from(cmd);

        #[cfg(target_os = "windows")]
        {
            if let Some(ext) = candidate_path.extension() {
                if let Some(_) = path_exts.find(&ext.to_str().unwrap().to_uppercase()) {
                    if candidate_path.is_file() {
                        return Some(candidate_path);
                    }
                }
            }
            for ext in path_exts.split(';').into_iter() {
                let candidate_path_ext =
                    candidate_path.with_added_extension(ext[1..].to_lowercase());
                if candidate_path_ext.is_file() {
                    return Some(candidate_path_ext);
                }
            }
        }

        #[cfg(not(target_os = "windows"))]
        {
            use crate::is_executable::is_executable;
            if candidate_path.is_file() && is_executable(&candidate_path) {
                return Some(candidate_path);
            }
        }

        return None;
    }

    let Some(paths) = env::var_os("PATH") else {
        return None;
    };

    for path in env::split_paths(&paths) {
        if path.is_empty() {
            continue;
        }

        let mut candidate_path = path.to_owned();
        candidate_path.push(cmd);

        #[cfg(target_os = "windows")]
        {
            if let Some(ext) = candidate_path.extension() {
                if let Some(_) = path_exts.find(&ext.to_str().unwrap().to_uppercase()) {
                    if candidate_path.is_file() {
                        return Some(candidate_path);
                    }
                }
            }
            for ext in path_exts.split(';').into_iter() {
                let candidate_path_ext =
                    candidate_path.with_added_extension(ext[1..].to_lowercase());
                if candidate_path_ext.is_file() {
                    return Some(candidate_path_ext);
                }
            }
        }

        #[cfg(not(target_os = "windows"))]
        {
            use crate::is_executable::is_executable;
            if candidate_path.is_file() && is_executable(&candidate_path) {
                return Some(candidate_path);
            }
        }
    }
    None
}
