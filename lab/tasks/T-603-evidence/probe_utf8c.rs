fn main() {
    let d = std::fs::read(r"C:\111\herness-ui-rs\tests\room-t552-child.stdout.bin").unwrap();
    match std::str::from_utf8(&d) {
        Ok(s) => println!("VALID len_chars {}", s.chars().count()),
        Err(e) => println!("INVALID valid_up_to {} error_len {:?}", e.valid_up_to(), e.error_len()),
    }
    for cut in [5usize, 40, 78, 80, 82, 166] {
        let r = std::str::from_utf8(&d[..cut]);
        println!("prefix {}: ok={} {:?}", cut, r.is_ok(), r.err().map(|e| e.valid_up_to()));
    }
    let s = String::from_utf8_lossy(&d);
    println!("lossy fffd count {}", s.chars().filter(|c| *c == '\u{FFFD}').count());
}
