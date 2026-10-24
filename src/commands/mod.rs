pub mod echo;
pub mod exit;

use crate::ctx::Ctx;
use std::io::{self, Write};

pub trait Command {
    fn execute(&mut self, ctx: &mut Ctx);
}

pub struct CommandNotFound {
    pub arg: String,
}

impl Command for CommandNotFound {
    fn execute(&mut self, _ctx: &mut Ctx) {
        println!("{}: command not found", self.arg);
        io::stdout().flush().unwrap();
    }
}
