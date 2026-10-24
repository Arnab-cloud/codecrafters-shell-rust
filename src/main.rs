#[allow(unused_imports)]
mod commands;
mod commands_list;
mod ctx;
mod parse;

use parse::parse_command;
use std::io;

use crate::{commands::Command, ctx::Ctx};

fn main() {
    let mut buf = String::new();
    let stdin = io::stdin();
    let mut ctx = Ctx::new(io::stdout());

    while !ctx.should_exit {
        ctx.write("$ ".to_owned());

        stdin
            .read_line(&mut buf)
            .expect("ERROR: failed to reade from stdin");
        parse_command(&mut buf).execute(&mut ctx);
        buf.clear();
    }
}
