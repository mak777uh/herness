fn main() {
    println!("temp_dir={:?}", std::env::temp_dir());
    println!("TEMP={:?} TMP={:?}", std::env::var("TEMP"), std::env::var("TMP"));
    let d = std::env::temp_dir().join(format!("herness-probe-xyz-{}", std::process::id()));
    println!("create_dir_all: {:?}", std::fs::create_dir_all(&d));
    let _ = std::fs::remove_dir_all(&d);
}
