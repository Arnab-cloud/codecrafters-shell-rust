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
            ctx.write(format!("{} is a shell builtin\n", self.cmd).as_bytes());
            return;
        }
        if let Some(path) = ctx.find_executable(&self.cmd[..]) {
            ctx.write(format!("{} is {}\n", self.cmd, path.to_str().unwrap()).as_bytes());
            return;
        }
        ctx.write(format!("{}: not found\n", self.cmd).as_bytes());
    }
}
