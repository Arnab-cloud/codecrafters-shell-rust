#[allow(unused_imports)]
mod commands;
mod commands_list;
mod ctx;
mod is_executable;
mod parse;
mod tilde;

use parse::parse_command;
use std::io;

use crate::{commands::Command, ctx::Ctx};

fn main() {
    let mut buf = String::new();
    let stdin = io::stdin();
    let mut ctx = Ctx::new(io::stdout());

    while !ctx.should_exit {
        ctx.write(b"$ ");

        match stdin.read_line(&mut buf) {
            Ok(n) => {
                if n == 0 {
                    println!();
                    break;
                }
            }
            Err(_) => {
                eprintln!("ERROR: failed to reade from stdin");
                break;
            }
        }
        parse_command(&mut buf, &ctx).execute(&mut ctx);
        buf.clear();
    }
}
