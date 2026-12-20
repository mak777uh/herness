fn main() {
    for p in [r"C:\111\zzprobe-rs", r"C:\Users\Admin\zzprobe-rs", r"C:\Users\Admin\Documents\zzprobe-rs"] {
        println!("{:?} -> {:?}", p, std::fs::create_dir_all(p));
        let _ = std::fs::remove_dir(p);
    }
    let e = std::fs::write(r"C:\Users\Admin\AppData\Local\Temp\zzprobe-w.txt", b"x");
    println!("write temp file: {:?}", e);
}
