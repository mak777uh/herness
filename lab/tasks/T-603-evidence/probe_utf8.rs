fn main() {
    let d = std::fs::read(r"C:\111\herness-ui-rs\tests\room-t552-child.stdout.bin").unwrap();
    println!("len {}", d.len());
    println!("utf8_ok {}", std::str::from_utf8(&d).is_ok());
    if let Err(e) = std::str::from_utf8(&d) {
        println!("err at {} valid_up_to {:?}", e.valid_up_to(), e.error_len());
        let p = e.valid_up_to();
        println!("bytes around: {:x?}", &d[p.saturating_sub(4)..(p + 8).min(d.len())]);
    }
}
