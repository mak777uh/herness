fn main() {
    let t = std::env::temp_dir();
    println!("temp_dir={:?}", t);
    let d1 = t.join(format!("herness-probe-1-{}", std::process::id()));
    println!("d1={:?} create={:?}", d1, std::fs::create_dir_all(&d1));
    let p = t.join("herness-probe-2");
    println!("p={:?} create={:?}", p, std::fs::create_dir_all(&p));
    let _ = std::fs::remove_dir_all(&d1); let _ = std::fs::remove_dir_all(&p);
    println!("current_dir={:?}", std::env::current_dir());
}
