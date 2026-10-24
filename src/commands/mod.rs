pub mod echo;
pub mod exit;
pub mod r#type;

use crate::ctx::Ctx;
use std::io::{self, Write};

pub trait Command {
    fn execute(&mut self, ctx: &mut Ctx);
}

pub struct CommandNotFound {
    pub arg: String,
}

impl Command for CommandNotFound {
    fn execute(&mut self, ctx: &mut Ctx) {
        ctx.write(format!("{}: command not found\n", self.arg));
    }
}

pub struct EmptyResult;
impl Command for EmptyResult {
    fn execute(&mut self, ctx: &mut Ctx) {
        ctx.write(String::new());
    }
}
