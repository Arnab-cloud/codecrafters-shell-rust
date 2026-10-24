use crate::commands::{
    Command, CommandNotFound, EmptyResult, echo::Echo, exit::Exit, r#type::Type,
};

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
        "type" => {
            if args.len() < 2 {
                Box::new(EmptyResult)
            } else {
                Box::new(Type {
                    cmd: args[1].to_string(),
                })
            }
        }
        "exit" => Box::new(Exit),
        _ => Box::new(CommandNotFound {
            arg: args[0].to_owned(),
        }),
    }
}
