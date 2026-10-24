pub struct Exit;
use crate::Command;
use crate::ctx::Ctx;

impl Command for Exit {
    fn execute(&mut self, ctx: &mut Ctx) {
        ctx.should_exit = true;
    }
}
