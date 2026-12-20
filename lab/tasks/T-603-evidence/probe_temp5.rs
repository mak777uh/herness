fn main() {
    println!("path0={:?}", std::env::args().collect::<Vec<_>>());
    for p in [r"C:\111\zzprobe-rs2", r"C:\111\herness-ui-rs\zzprobe-rs", r"C:\Users\Admin\mingw64\zzprobe", r"C:\Windows\Temp\zzprobe-rs5"] {
        println!("{:?} -> {:?}", p, std::fs::create_dir_all(p));
        let _ = std::fs::remove_dir(p);
    }
}
