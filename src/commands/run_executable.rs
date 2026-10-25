use crate::{commands::Command, ctx::Ctx};

use std::process::{self, Stdio};

pub struct RunExecutable {
    pub bin_path: String,
    pub args: Vec<String>,
}

impl Command for RunExecutable {
    fn execute(&mut self, ctx: &mut Ctx) {
        match process::Command::new(&self.bin_path)
            .args(&self.args)
            .stdout(Stdio::inherit())
            .output()
        {
            Ok(res) => ctx.write(&res.stdout),
            Err(err) => ctx.write(format!("ERROR: {}\n", err.to_string()).as_bytes()),
        }
    }
}
