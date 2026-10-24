use crate::commands_list::COMMANDS;
use crate::{commands::Command, ctx::Ctx};

use std::fs::DirEntry;
use std::path::{Path, PathBuf};
use std::{env, fs};

pub struct Type {
    pub cmd: String,
}

impl Command for Type {
    fn execute(&mut self, ctx: &mut Ctx) {
        if COMMANDS.contains(&self.cmd[..]) {
            ctx.write(format!("{} is a shell builtin\n", self.cmd));
            return;
        }
        if let Some(path) = find_executable_in_path(&self.cmd[..]) {
            ctx.write(format!("{} is {}\n", self.cmd, path.to_str().unwrap()));
            return;
        }
        ctx.write(format!("{}: not found\n", self.cmd));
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

#[cfg(not(windows))]
fn is_executable(path: &Path) -> bool {
    use std::os::unix::fs::PermissionsExt;
    std::fs::metadata(path)
        .map(|meta| meta.permissions().mode() & 0o111 != 0)
        .unwrap_or(false)
}

#[cfg(windows)]
fn is_executable(path: &Path) -> bool {
    use std::os::windows::ffi::OsStrExt;

    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetBinaryTypeW(lpApplicationName: *const u16, lpBinaryType: *mut u32) -> i32;
    }

    let mut encoded: Vec<u16> = path.as_os_str().encode_wide().collect();
    encoded.push(0);
    let mut binary_type: u32 = 0;
    unsafe { GetBinaryTypeW(encoded.as_ptr(), &mut binary_type) != 0 }
}
