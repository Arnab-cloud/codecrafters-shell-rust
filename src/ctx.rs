use std::io::{Stdout, Write};

pub struct Ctx {
    stdout: Stdout,
    pub should_exit: bool,
}

impl Ctx {
    pub fn new(stdout: Stdout) -> Ctx {
        Ctx {
            stdout,
            should_exit: false,
        }
    }

    pub fn write(&mut self, content: String) {
        self.stdout.write(content.as_bytes()).unwrap();
        self.stdout.flush().unwrap();
    }
}
