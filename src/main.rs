#[allow(unused_imports)]
mod commands;
mod ctx;

use std::io::{self, Write};

use crate::{
    commands::{Command, CommandNotFound, echo::Echo, exit::Exit},
    ctx::Ctx,
};

fn parse_command(cmd: &mut str) -> Box<dyn Command> {
    let args: Vec<&str> = cmd.trim().split(' ').collect();
    match args[0] {
        "echo" => {
            let content = {
                if args.len() < 2 {
                    String::new()
                } else {
                    args[1..].join(&" ".to_string())
                }
            };
            Box::new(Echo { content })
        }
        "exit" => Box::new(Exit),
        _ => Box::new(CommandNotFound {
            arg: args[0].to_owned(),
        }),
    }
}

fn main() {
    let mut buf = String::new();
    let mut ctx = Ctx::new(io::stdin());

    while !ctx.should_exit {
        print!("$ ");
        io::stdout().flush().unwrap();

        io::stdin()
            .read_line(&mut buf)
            .expect("ERROR: failed to reade from stdin");
        parse_command(&mut buf).execute(&mut ctx);
        buf.clear();
    }
}
