use crate::commands::Command;
use crate::ctx::Ctx;
use std::env;

pub struct Pwd;

impl Command for Pwd {
    fn execute(&mut self, ctx: &mut Ctx) {
        let cwd = env::current_dir().unwrap();
        let mut cwd = cwd.to_string_lossy();
        cwd.to_mut().push('\n');
        ctx.write(cwd.as_bytes());
    }
}
