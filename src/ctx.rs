use std::io::Stdin;

pub struct Ctx {
    pub stdin: Stdin,
    pub should_exit: bool,
}

impl Ctx {
    pub fn new(stdin: Stdin) -> Ctx {
        Ctx {
            stdin,
            should_exit: false,
        }
    }
}
