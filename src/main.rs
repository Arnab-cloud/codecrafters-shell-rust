#[allow(unused_imports)]
use std::io::{self, Write};

fn main() {
    let mut buf = String::new();

    while true {
        print!("$ ");
        io::stdout().flush().unwrap();

        io::stdin()
            .read_line(&mut buf)
            .expect("ERROR: failed to reade from stdin");
        println!("{}: command not found", buf.trim());
        io::stdout().flush().unwrap();
        buf.clear();
    }
}
