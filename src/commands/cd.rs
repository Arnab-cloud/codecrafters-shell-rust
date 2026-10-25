use std::env;
use std::io::ErrorKind;
use std::path::{Path, PathBuf};

use crate::commands::Command;
use crate::ctx::Ctx;
use crate::tilde::tilde_with_context;

pub struct Cd {
    pub target: Option<String>,
}

impl Command for Cd {
    fn execute(&mut self, ctx: &mut Ctx) {
        let old_cwd = env::current_dir().ok();

        let mut target = match &self.target {
            Some(tar) => tar.clone(),
            None => String::from("~"),
        };

        target = tilde_with_context(&target, || env::home_dir());

        let target = if target.eq("-") {
            PathBuf::from(&env::var("OLDPWD").unwrap())
        } else {
            PathBuf::from(&target)
        };

        match env::set_current_dir(&target) {
            Ok(()) => {
                if let Some(old_cwd) = old_cwd {
                    unsafe {
                        env::set_var("OLDPWD", old_cwd);
                    }
                }

                if let Some(cur_cwd) = env::current_dir().ok() {
                    unsafe {
                        env::set_var("PWD", cur_cwd);
                    }
                }
            }
            Err(e) => match e.kind() {
                ErrorKind::PermissionDenied => ctx.write(
                    format!("cd: {}: Permission denied\n", target.to_string_lossy()).as_bytes(),
                ),

                _ => ctx.write(
                    format!(
                        "cd: {}: No such file or directory\n",
                        target.to_string_lossy()
                    )
                    .as_bytes(),
                ),
            },
        }
    }
}
