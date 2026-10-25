use super::Command;
use crate::ctx::Ctx;
use std::io::{self, Write};

pub struct Echo {
    pub content: String,
}

impl Command for Echo {
    fn execute(&mut self, ctx: &mut Ctx) {
        ctx.write(format!("{}\n", self.content).as_bytes());
    }
}
