fn main() {
    let n = std::process::id();
    let p = format!(r"C:\Users\Admin\AppData\Local\Temp\zzprobe{}", n);
    println!("creating {:?}", p);
    println!("res={:?}", std::fs::create_dir_all(&p));
    let _ = std::fs::remove_dir(&p);
    let p2 = format!(r"C:\Users\Admin\AppData\Local\Temp\herness-probe-xyz-{}", n);
    println!("res2={:?}", std::fs::create_dir_all(&p2));
    let _ = std::fs::remove_dir(&p2);
}
