use super::Command;
use crate::ctx::Ctx;
use std::io::{self, Write};

pub struct Echo {
    pub content: String,
}

impl Command for Echo {
    fn execute(&mut self, _ctx: &mut Ctx) {
        println!("{}", self.content);
        io::stdout().flush().unwrap();
    }
}
