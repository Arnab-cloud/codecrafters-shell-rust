use std::path::Path;

#[cfg(not(windows))]
pub fn is_executable(path: &Path) -> bool {
    use std::os::unix::fs::PermissionsExt;
    std::fs::metadata(path)
        .map(|meta| meta.permissions().mode() & 0o111 != 0)
        .unwrap_or(false)
}

#[cfg(windows)]
pub fn is_executable(path: &Path) -> bool {
    use std::os::windows::ffi::OsStrExt;

    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetBinaryTypeW(lpApplicationName: *const u16, lpBinaryType: *mut u32) -> i32;
    }

    let mut encoded: Vec<u16> = path.as_os_str().encode_wide().collect();
    encoded.push(0);
    let mut binary_type: u32 = 0;
    unsafe { GetBinaryTypeW(encoded.as_ptr(), &mut binary_type) != 0 }
}
