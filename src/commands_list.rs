use std::collections::HashSet;
use std::sync::LazyLock;

const COMMANDS_LIST: [&str; 4] = ["echo", "exit", "type", "pwd"];

pub const COMMANDS: LazyLock<HashSet<&str>> = LazyLock::new(|| {
    let mut set = HashSet::new();
    for cmd in COMMANDS_LIST {
        set.insert(cmd);
    }
    set
});
