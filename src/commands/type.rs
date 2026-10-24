use crate::{commands::Command, ctx::Ctx};

use crate::commands_list::COMMANDS;

pub struct Type {
    pub cmd: String,
}

impl Command for Type {
    fn execute(&mut self, ctx: &mut Ctx) {
        if COMMANDS.contains(&self.cmd[..]) {
            ctx.write(format!("{} is a shell builtin\n", self.cmd));
            return;
        }
        ctx.write(format!("{}: not found\n", self.cmd));
    }
}
