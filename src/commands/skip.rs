use crate::commands::Command;

pub struct Skip;
impl Command for Skip {
    fn execute(&mut self, _ctx: &mut crate::ctx::Ctx) {}
}
