fn main() {
    let d = std::fs::read(r"C:\111\herness-ui-rs\tests\room-t552-child.stdout.bin").unwrap();
    match std::str::from_utf8(&d) {
        Ok(s) => println!("VALID len_chars {} sample {:?}", s.chars().count(), &s[60..100.min(s.len())]),
        Err(e) => println!("INVALID valid_up_to {} error_len {:?}", e.valid_up_to(), e.error_len()),
    }
    let s = String::from_utf8_lossy(&d);
    println!("lossy fffd count {}", s.chars().filter(|c| *c == '\u{FFFD}').count());
    println!("lossy around 70-130: {:?}", &s.chars().skip(50).take(90).collect::<String>());
}
