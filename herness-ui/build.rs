fn main() {
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("windows") {
        let mut res = winresource::WindowsResource::new();
        res.set_icon("assets/herness.ico");
        if let Err(err) = res.compile() {
            println!("cargo:warning=иконка exe не встроена: {err}");
        }
    }
}
