fn main() {
    let bytes = std::fs::read(r"C:\111\herness-ui-rs\tests\room-t552-child.stdout.bin").unwrap();
    println!("utf8_ok {}", std::str::from_utf8(&bytes).is_ok());
    let mut best: Option<usize> = None;
    for start in 4..=(bytes.len() - 4) {
        let tail = &bytes[start..];
        if tail.len() % 2 != 0 { continue; }
        if std::str::from_utf8(&bytes[..start]).is_err() { continue; }
        let raw_units: Vec<u16> = tail.chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).collect();
        let eol_pairs = raw_units.iter().filter(|u| **u == 0x000D || **u == 0x000A).count();
        let nul_high = tail.chunks_exact(2).filter(|c| c[1] == 0).count();
        if eol_pairs < 2 || nul_high < 8 { continue; }
        if String::from_utf16(&raw_units).is_err() { continue; }
        if best.map(|b| start > b).unwrap_or(true) { best = Some(start); }
    }
    println!("best {:?}", best);
    if let Some(start) = best {
        let units: Vec<u16> = bytes[start..].chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).collect();
        let s = String::from_utf16_lossy(&units);
        println!("prefix [{:?}]", std::str::from_utf8(&bytes[..start]).unwrap());
        println!("tail units {} first {:x?}", units.len(), &units[..12]);
        println!("has err line {}", s.contains("\nКод ошибки: Wsl/E_ACCESSDENIED\n"));
        println!("tail repr {:?}", &s[..s.len().min(200)]);
    }
}
