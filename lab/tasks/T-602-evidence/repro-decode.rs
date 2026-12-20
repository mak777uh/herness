pub fn decode_output_bytes(bytes: &[u8]) -> String {
    // T-552: real WSL/PowerShell stderr stream mixes Python UTF-8 header with UTF-16LE error bytes.
    // Such bytes can be *valid UTF-8* (NUL and control bytes are legal UTF-8), so test for a hybrid
    // UTF-16LE tail first: prefix valid UTF-8 (non-empty, ending with space/colon), tail decodes as
    // UTF-16LE with CR/LF and mostly printable text; choose the longest prefix (tail start latest).
    if let Some(first_nul) = bytes.iter().position(|&b| b == 0) {
        let mut best: Option<(usize, String)> = None;
        let lo = first_nul.saturating_sub(96);
        let hi = first_nul.min(bytes.len().saturating_sub(4));
        for start in lo..=hi {
            let tail = &bytes[start..];
            if tail.len() < 4 || tail.len() % 2 != 0 { continue; }
            let has_utf16_eol = tail.chunks_exact(2).any(|c| (c[0] == 0x0D || c[0] == 0x0A) && c[1] == 0);
            if !has_utf16_eol { continue; }
            let Ok(prefix) = std::str::from_utf8(&bytes[..start]) else { continue; };
            let trimmed = prefix.trim_end();
            if trimmed.is_empty() { continue; }
            if !trimmed.ends_with(|c: char| c == ':' || c.is_whitespace()) { continue; }
            let Ok(tail_s) = String::from_utf16(&tail.chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).collect::<Vec<_>>()) else { continue; };
            let bad = tail_s.chars().filter(|c| c.is_control() && *c != '\r' && *c != '\n' && *c != '\t').count();
            if bad > 2 { continue; }
            if best.as_ref().map(|(s0, _)| start > *s0).unwrap_or(true) {
                best = Some((start, tail_s));
            }
        }
        if let Some((start, tail_s)) = best {
            let prefix = std::str::from_utf8(&bytes[..start]).unwrap_or("");
            let clean: String = tail_s.chars().map(|c| if c == '\r' { '\n' } else if c.is_control() && c != '\n' && c != '\t' { ' ' } else { c }).collect();
            return format!("{}{}", prefix.trim_end(), clean.trim_end());
        }
    }
    if let Ok(s) = std::str::from_utf8(bytes) {
        return s.to_string();
    }
    // IBM CP866 high half (0x80..0xFF): A-Z 0x80..0x9F, a-z 0xA0..0xAF, box drawing etc 0xB0..0xDF, more 0xE0..0xEF, ё/Ё.
    fn cp866_hi(b: u8) -> char {
        match b {
            0x80..=0x9F => char::from_u32(0x0410 + (b as u32 - 0x80)).unwrap(), // А..Я (32 letters)
            0xA0..=0xAF => char::from_u32(0x0430 + (b as u32 - 0xA0)).unwrap(), // а..п (16)
            0xE0..=0xEF => char::from_u32(0x0440 + (b as u32 - 0xE0)).unwrap(), // р..я (16)
            0xF0 => 'Ё', 0xF1 => 'ё',
            0xB0 => '░', 0xB1 => '▒', 0xB2 => '▓', 0xB3 => '│', 0xB4 => '┤', 0xB5 => '╡', 0xB6 => '╢', 0xB7 => '╖',
            0xB8 => '╕', 0xB9 => '╣', 0xBA => '║', 0xBB => '╗', 0xBC => '╝', 0xBD => '╜', 0xBE => '╛', 0xBF => '┐',
            0xC0 => '└', 0xC1 => '┴', 0xC2 => '┬', 0xC3 => '├', 0xC4 => '─', 0xC5 => '┼', 0xC6 => '╞', 0xC7 => '╟',
            0xC8 => '╚', 0xC9 => '╔', 0xCA => '╩', 0xCB => '╦', 0xCC => '╠', 0xCD => '═', 0xCE => '╬', 0xCF => '╧',
            0xD0 => '╨', 0xD1 => '╤', 0xD2 => '╥', 0xD3 => '╙', 0xD4 => '╘', 0xD5 => '╒', 0xD6 => '╓', 0xD7 => '╫',
            0xD8 => '╪', 0xD9 => '┘', 0xDA => '┌', 0xDB => '█', 0xDC => '▄', 0xDD => '▌', 0xDE => '▐', 0xDF => '▀',
            0xF2 => 'Є', 0xF3 => 'є', 0xF4 => 'Ї', 0xF5 => 'ї', 0xF6 => 'Ў', 0xF7 => 'ў', 0xF8 => '°', 0xF9 => '∙', 0xFA => '·', 0xFB => '√', 0xFC => '№', 0xFD => '¤', 0xFE => '■', 0xFF => '\u{00A0}',
            _ => char::from_u32(b as u32).unwrap_or('?'),
        }
    }
    bytes.iter().map(|&b| if b < 0x80 { b as char } else { cp866_hi(b) }).collect()
}
fn main() {
    let nul = b"normal UTF-8 text \0 more text\n";
    println!("valid_utf8_nul_changed={}", decode_output_bytes(nul) != String::from_utf8_lossy(nul));
    // Also see the semantically existing newline and nul controls.
    println!("valid_utf8_nul={:?}", decode_output_bytes(nul));
    let real = include_bytes!(r"C:/111/herness-ui-rs/tests/room-t552-child.stdout.bin");
    let output = decode_output_bytes(real);
    println!("real_decode chars={} ascii_controls={} u0a0d={} fffd={} suffix_closes={}",
        output.chars().count(),
        output.chars().filter(|x| x.is_control() && !matches!(x,'\r'|'\n'|'\t')).count(),
        output.matches('\u{0a0d}').count(), output.matches('\u{fffd}').count(),
        output.contains("https://github.com/microsoft/WSL/issues."));
    println!("real_decoded_sample={:?}", output.chars().take(155).collect::<String>());
}
