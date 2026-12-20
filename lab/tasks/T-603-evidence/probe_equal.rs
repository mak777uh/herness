// Diagnostic: compare room.rs decoder behaviour with a standalone replica by calling the lib?
// Simpler: check what room.rs's function produces via the test binary with --nocapture is hard;
// instead let's verify that the `if std::str::from_utf8(bytes).is_ok()` early return is REALLY taken by
// printing the decoded output of the PUBLISHED function from an external crate... can't easily.
// Instead: check build cache hash of room.rs vs binary strings.
fn main() {
    let d = std::fs::read(r"C:\111\herness-ui-rs\tests\room-t552-child.stdout.bin").unwrap();
    // Is fixture actually valid UTF-8 per Rust? Print first bad position if any.
    match std::str::from_utf8(&d) {
        Ok(_) => println!("RUST SAYS VALID"),
        Err(e) => println!("RUST SAYS INVALID at {} len {:?}", e.valid_up_to(), e.error_len()),
    }
}
