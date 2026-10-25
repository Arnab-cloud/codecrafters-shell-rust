use crate::{
    commands::{
        Command, CommandNotFound, EmptyResult, cd::Cd, echo::Echo, exit::Exit, pwd::Pwd,
        run_executable::RunExecutable, r#type::Type,
    },
    ctx::Ctx,
};

pub fn parse_command(cmd: &mut str, ctx: &Ctx) -> Box<dyn Command> {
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
        "pwd" => Box::new(Pwd),
        "exit" => Box::new(Exit),
        "cd" => Box::new(Cd {
            target: args.get(1).map(|val| String::from(*val)),
        }),
        _ => {
            let Some(path) = ctx.find_executable(args[0]) else {
                return Box::new(CommandNotFound {
                    arg: args[0].to_owned(),
                });
            };

            Box::new(RunExecutable {
                bin_path: path.file_name().unwrap().to_str().unwrap_or("").to_string(),
                args: args[1..].iter().map(|val| val.to_string()).collect(),
            })
        }
    }
}
