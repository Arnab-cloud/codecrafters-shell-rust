use crate::commands::{Command, CommandNotFound, echo::Echo, exit::Exit};

pub fn parse_command(cmd: &mut str) -> Box<dyn Command> {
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
