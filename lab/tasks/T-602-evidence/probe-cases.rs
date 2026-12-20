fn main() {
    let nul = b"normal UTF-8 text \0 more text\n";
    println!("valid_utf8_nul_changed={}", decode_output_bytes(nul) != String::from_utf8_lossy(nul));
    // Also see the semantically existing newline and nul controls.
    println!("valid_utf8_nul={:?}", decode_output_bytes(nul));
    let real = include_bytes!(r"T602_FIXTURE");
    let output = decode_output_bytes(real);
    println!("real_decode chars={} ascii_controls={} u0a0d={} fffd={} suffix_closes={}",
        output.chars().count(),
        output.chars().filter(|x| x.is_control() && !matches!(x,'\r'|'\n'|'\t')).count(),
        output.matches('\u{0a0d}').count(), output.matches('\u{fffd}').count(),
        output.contains("https://github.com/microsoft/WSL/issues."));
    println!("real_decoded_sample={:?}", output.chars().take(155).collect::<String>());
}
