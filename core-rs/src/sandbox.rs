//! Песочница процесса: то, чего Landlock ABI 7 не умеет.
//!
//! Наше ядро 6.18.60 объявляет только `LANDLOCK_ACCESS_NET_BIND_TCP` и `CONNECT_TCP` — прав на UDP
//! нет (UDP появляется в ABI 10, ядро 7.2). Значит «сеть в песочнице» без отдельного правила
//! означала бы неограниченный UDP: дыру, которую нечем закрыть на уровне Landlock.
//!
//! Правило (F-AUD-1/T-348): allowlist для `socket(2)`: `AF_UNIX` с любым типом,
//! `AF_INET`/`AF_INET6` только `SOCK_STREAM`; все остальные семейства/типы получают
//! `EACCES`. Тип считается с маской `SOCK_TYPE_MASK`: `SOCK_CLOEXEC` и `SOCK_NONBLOCK`
//! лежат в том же аргументе, и проверка на точное равенство пропустила бы
//! `SOCK_STREAM | SOCK_CLOEXEC`, а также DGRAM/RAW с флагами.
//!
//! Чего это правило НЕ делает: не мешает использовать уже открытые дескрипторы, переданные
//! процессу, и не запрещает `socketpair`. Это следующий слой (и он должен проверяться отдельно).
#![allow(unsafe_code, clippy::disallowed_methods, clippy::disallowed_types)]
// ADMIT-R1 (E-0129): allow-зона — диагностика сокетов netprobe (unsafe-пробы) (занумерована в lab/tools/admit-allowlist.json).

#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
mod platform {
    use std::ffi::c_void;

    const BPF_LD_W_ABS: u16 = 0x20;
    const BPF_ALU_AND_K: u16 = 0x54;
    const BPF_JEQ_K: u16 = 0x15;
    const BPF_RET_K: u16 = 0x06;

    const SECCOMP_RET_ALLOW: u32 = 0x7fff_0000;
    const SECCOMP_RET_ERRNO: u32 = 0x0005_0000;
    const AUDIT_ARCH_X86_64: u32 = 0xc000_003e;

    const PR_SET_NO_NEW_PRIVS: libc::c_int = 38;
    const PR_SET_SECCOMP: libc::c_int = 22;
    const SECCOMP_MODE_FILTER: libc::c_ulong = 2;

    const AF_UNIX: u32 = 1;
    const AF_INET: u32 = 2;
    const AF_INET6: u32 = 10;
    const SOCK_STREAM: u32 = 1;
    const SOCK_TYPE_MASK: u32 = 0xF;
    const EACCES: u32 = 13;

    /// Собрать allowlist-программу фильтра: разрешить только AF_UNIX (любой тип) и
    /// AF_INET/AF_INET6 SOCK_STREAM; остальные family/type — EACCES. Это закрывает
    /// AF_PACKET/AF_NETLINK/AF_ALG/AF_VSOCK/AF_KEY и любые будущие семейства.
    fn program() -> Vec<libc::sock_filter> {
        let ins = |code: u16, jt: u8, jf: u8, k: u32| libc::sock_filter { code, jt, jf, k };
        vec![
            // 0..2: чужой ABI — вежливый ENOSYS, а не тихая дыра
            ins(BPF_LD_W_ABS, 0, 0, 4),
            ins(BPF_JEQ_K, 1, 0, AUDIT_ARCH_X86_64),
            ins(BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | 38),
            // 3..4: интересует только socket(2)
            ins(BPF_LD_W_ABS, 0, 0, 0),
            ins(BPF_JEQ_K, 0, 8, libc::SYS_socket as u32),
            // 5..9: allowlist семейства; иначе EACCES (jump offsets below land on 13/10/9)
            ins(BPF_LD_W_ABS, 0, 0, 16),
            ins(BPF_JEQ_K, 6, 0, AF_UNIX),
            ins(BPF_JEQ_K, 2, 0, AF_INET),
            ins(BPF_JEQ_K, 1, 0, AF_INET6),
            ins(BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | EACCES),
            // 10..12: маска типа (SOCK_CLOEXEC живёт в том же аргументе)
            ins(BPF_LD_W_ABS, 0, 0, 24),
            ins(BPF_ALU_AND_K, 0, 0, SOCK_TYPE_MASK),
            ins(BPF_JEQ_K, 0, 1, SOCK_STREAM),
            // 13: разрешённые family/type; 14: всё остальное
            ins(BPF_RET_K, 0, 0, SECCOMP_RET_ALLOW),
            ins(BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | EACCES),
        ]
    }

    /// Установить фильтр на текущий процесс и всех его потомков.
    pub fn deny_udp() -> Result<(), String> {
        let mut filters = program();
        let prog = libc::sock_fprog {
            len: filters.len() as u16,
            filter: filters.as_mut_ptr(),
        };
        // SAFETY: prctl получает валидные указатели; фильтр и его буфер живут до конца вызова.
        unsafe {
            if libc::prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0 {
                return Err(format!("no_new_privs: {}", std::io::Error::last_os_error()));
            }
            let rc = libc::prctl(
                PR_SET_SECCOMP,
                SECCOMP_MODE_FILTER,
                &prog as *const libc::sock_fprog as *const c_void,
                0,
                0,
            );
            if rc != 0 {
                return Err(format!("seccomp: {}", std::io::Error::last_os_error()));
            }
        }
        Ok(())
    }

/// Проба: установить правило и проверить, что UDP (IPv4/IPv6), UDP с флагом `SOCK_CLOEXEC` и
/// raw-сокеты закрыты, а TCP остаётся рабочим.
    pub fn probe() -> Result<[(&'static str, bool); 5], String> {
    deny_udp()?;
        let open = |domain: i32, kind: i32| -> bool {
        // SAFETY: вызов socket без указателей; дескриптор закрывается сразу.
        let fd = unsafe { libc::socket(domain, kind, 0) };
        if fd >= 0 {
            unsafe { libc::close(fd) };
            true
        } else {
            false
        }
    };
    Ok([
        ("udp4 закрыт", !open(libc::AF_INET, libc::SOCK_DGRAM)),
        ("udp6 закрыт", !open(libc::AF_INET6, libc::SOCK_DGRAM)),
        (
            "udp с CLOEXEC закрыт",
            !open(libc::AF_INET, libc::SOCK_DGRAM | libc::SOCK_CLOEXEC),
        ),
        ("raw закрыт", !open(libc::AF_INET, libc::SOCK_RAW)),
        ("tcp открыт", open(libc::AF_INET, libc::SOCK_STREAM)),
    ])
}

    /// Новая проба allowlist (T-348): не менять строки существующей пробы C-0141/C-0142.
    /// Проверяет, что запрещённые family/type получают именно EACCES, а не «просто ошибка».
    pub fn probe_allowlist() -> Result<Vec<(&'static str, bool)>, String> {
        deny_udp()?;
        let allowed = |domain: i32, kind: i32| -> bool {
            // SAFETY: socket без указателей; дескриптор сразу закрывается.
            let fd = unsafe { libc::socket(domain, kind, 0) };
            if fd >= 0 {
                unsafe { libc::close(fd) };
                true
            } else {
                // Для AF_INET6 в ядре без IPv6 / AF_UNIX seqpacket EAFNOSUPPORT/EINVAL
                // означает, что фильтр не запретил family/type; EACCES — запрет фильтра.
                std::io::Error::last_os_error().raw_os_error() != Some(libc::EACCES)
            }
        };
        let denied = |domain: i32, kind: i32| -> bool {
            // SAFETY: socket без указателей; дескриптор сразу закрывается.
            let fd = unsafe { libc::socket(domain, kind, 0) };
            if fd >= 0 {
                unsafe { libc::close(fd) };
                false
            } else {
                std::io::Error::last_os_error().raw_os_error() == Some(libc::EACCES)
            }
        };
        Ok(vec![
            ("unix stream не запрещён", allowed(libc::AF_UNIX, libc::SOCK_STREAM)),
            ("unix dgram не запрещён", allowed(libc::AF_UNIX, libc::SOCK_DGRAM)),
            ("unix seqpacket не запрещён", allowed(libc::AF_UNIX, libc::SOCK_SEQPACKET)),
            ("tcp4 не запрещён", allowed(libc::AF_INET, libc::SOCK_STREAM)),
            ("tcp4 CLOEXEC не запрещён", allowed(libc::AF_INET, libc::SOCK_STREAM | libc::SOCK_CLOEXEC)),
            ("tcp6 не запрещён", allowed(libc::AF_INET6, libc::SOCK_STREAM)),
            ("udp4 EACCES", denied(libc::AF_INET, libc::SOCK_DGRAM)),
            ("udp6 EACCES", denied(libc::AF_INET6, libc::SOCK_DGRAM)),
            ("raw4 EACCES", denied(libc::AF_INET, libc::SOCK_RAW)),
            ("seqpacket4 EACCES", denied(libc::AF_INET, libc::SOCK_SEQPACKET)),
            ("packet EACCES", denied(libc::AF_PACKET, libc::SOCK_RAW)),
            ("netlink EACCES", denied(libc::AF_NETLINK, libc::SOCK_RAW)),
            ("alg EACCES", denied(libc::AF_ALG, libc::SOCK_SEQPACKET)),
            ("vsock EACCES", denied(libc::AF_VSOCK, libc::SOCK_STREAM)),
            ("key EACCES", denied(libc::AF_KEY, libc::SOCK_RAW)),
            ("unknown family EACCES", denied(0x7fff, libc::SOCK_STREAM)),
        ])
    }

    #[cfg(test)]
    mod allowlist_tests {
        use super::*;

        fn word(offset: u32, nr: u32, arch: u32, domain: u32, kind: u32) -> u32 {
            match offset {
                0 => nr,
                4 => arch,
                16 => domain,
                24 => kind,
                _ => 0,
            }
        }

        // Мини-интерпретатор ровно тех BPF-опкодов, которые использует program().
        // Он проверяет семантику allowlist до установки фильтра и не требует root/гостя.
        fn eval(nr: u32, arch: u32, domain: u32, kind: u32) -> u32 {
            let prog = program();
            let mut pc = 0usize;
            let mut acc = 0u32;
            while pc < prog.len() {
                let i = prog[pc];
                match i.code {
                    BPF_LD_W_ABS => { acc = word(i.k, nr, arch, domain, kind); pc += 1; }
                    BPF_ALU_AND_K => { acc &= i.k; pc += 1; }
                    BPF_JEQ_K => {
                        pc += 1 + if acc == i.k { i.jt as usize } else { i.jf as usize };
                    }
                    BPF_RET_K => return i.k,
                    other => panic!("unexpected BPF opcode {other:#x}"),
                }
            }
            panic!("BPF program fell off the end");
        }

        fn v(domain: u32, kind: u32) -> u32 {
            eval(libc::SYS_socket as u32, AUDIT_ARCH_X86_64, domain, kind)
        }

        const ALLOW: u32 = SECCOMP_RET_ALLOW;
        const DENY: u32 = SECCOMP_RET_ERRNO | EACCES;

        #[test]
        fn allowlist_verdicts_unix_and_inet_stream_only() {
            for kind in [libc::SOCK_STREAM, libc::SOCK_DGRAM, libc::SOCK_SEQPACKET,
                         libc::SOCK_RAW, libc::SOCK_STREAM | libc::SOCK_CLOEXEC] {
                assert_eq!(v(libc::AF_UNIX as u32, kind as u32), ALLOW, "AF_UNIX kind={kind}");
            }
            for family in [libc::AF_INET, libc::AF_INET6] {
                for kind in [libc::SOCK_STREAM, libc::SOCK_STREAM | libc::SOCK_CLOEXEC,
                             libc::SOCK_STREAM | libc::SOCK_NONBLOCK] {
                    assert_eq!(v(family as u32, kind as u32), ALLOW, "family={family} kind={kind}");
                }
                for kind in [libc::SOCK_DGRAM, libc::SOCK_RAW, libc::SOCK_SEQPACKET,
                             libc::SOCK_DGRAM | libc::SOCK_CLOEXEC] {
                    assert_eq!(v(family as u32, kind as u32), DENY, "family={family} kind={kind}");
                }
            }
            for family in [libc::AF_PACKET, libc::AF_NETLINK, libc::AF_ALG,
                           libc::AF_VSOCK, libc::AF_KEY, 0x7fff] {
                assert_eq!(v(family as u32, libc::SOCK_STREAM as u32), DENY, "family={family}");
            }
        }

        #[test]
        fn allowlist_only_filters_socket_and_rejects_foreign_arch_as_enosys() {
            assert_eq!(eval(0u32, AUDIT_ARCH_X86_64, 2, 1), ALLOW); // nr=0 (read), non-socket
            assert_eq!(eval(libc::SYS_socket as u32, 0, 2, 1),
                       SECCOMP_RET_ERRNO | 38);
        }
    }
}

/// Ядро не умеет фильтровать системные вызовы — это не ошибка нашего кода.
pub fn unsupported(error: &str) -> bool {
    ["Function not implemented", "Invalid argument", "Operation not supported"]
        .iter()
        .any(|marker| error.contains(marker))
}

/// Применить правило к дочернему процессу ДО exec.
///
/// Внимание: в нашем ядре этот путь не работает (F-0024). `Command::pre_exec` уводит spawn на
/// путь fork+exec, и spawn возвращает `ENOSYS` ещё до того, как замыкание выполнится (метки,
/// поставленные изнутри замыкания, не появляются). Причина расхождения с рабочим `fork()` не
/// установлена, поэтому инструменты переводятся на `harden_self()`: ребёнок ставит фильтр сам
/// первой строкой. Функция оставлена для проверки на другой системе, но в цикле не используется.
pub fn harden_command(command: &mut std::process::Command) {
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        // SAFETY: в pre_exec разрешены только вызовы, безопасные после fork: prctl и запись errno.
        unsafe {
            command.pre_exec(|| {
                deny_udp().map_err(|error| std::io::Error::new(std::io::ErrorKind::Other, error))
            });
        }
    }
    #[cfg(not(unix))]
    {
        let _ = command;
    }
}

/// Поставить правило на самого себя: то, что делает процесс инструмента первой строкой.
///
/// Так фильтр гарантированно действует до того, как инструмент прочитает первый файл, и не
/// зависит от `pre_exec`. Цена: между `exec` и установкой фильтра есть несколько инструкций
/// кода, который мы сами же и написали (не чужого).
pub fn harden_self() -> Result<(), String> {
    deny_udp()
}

#[cfg(not(all(target_os = "linux", target_arch = "x86_64")))]
mod platform {
    pub fn deny_udp() -> Result<(), String> {
        Err("seccomp-правило есть только для linux/x86_64".to_string())
    }

    pub fn probe() -> Result<[(&'static str, bool); 5], String> {
        Err("проба песочницы есть только для linux/x86_64".to_string())
    }

    pub fn probe_allowlist() -> Result<Vec<(&'static str, bool)>, String> {
        Err("allowlist-проба песочницы есть только для linux/x86_64".to_string())
    }
}

/// Проверить, доступен ли адрес `host:port` по TCP.
///
/// Отдельно от `probe()`: та отвечает «работает ли фильтр сокетов», эта — «доступен ли адрес».
/// Таймаут обязателен: без него недоступный адрес висит столько, сколько скажет ядро, а у
/// инструмента цикла есть бюджет шага.
pub fn reach(address: &str) -> Result<(), String> {
    use std::net::{TcpStream, ToSocketAddrs};
    use std::time::Duration;

    let timeout = Duration::from_secs(3);
    let mut addrs = address
        .to_socket_addrs()
        .map_err(|error| format!("адрес не разбирается: {error}"))?;
    let mut last = String::from("ни одного адреса");
    for addr in addrs.by_ref() {
        match TcpStream::connect_timeout(&addr, timeout) {
            Ok(_) => return Ok(()),
            Err(error) => last = format!("{addr}: {error}"),
        }
    }
    Err(last)
}

pub use platform::{deny_udp, probe, probe_allowlist};

#[cfg(test)]
mod reach_tests {
    use super::reach;

    /// Положительный контроль обязателен: функция, всегда говорящая «недоступен», прошла бы
    /// тест на мёртвый адрес и ничего бы не проверяла.
    #[test]
    fn живой_адрес_доступен() {
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap().to_string();
        // Слушатель не принимает соединения: для connect этого достаточно, соединение
        // установится в очередь, и проверка скажет «доступен».
        assert!(reach(&address).is_ok(), "живой адрес {address} назван недоступным");
    }

    #[test]
    fn мёртвый_адрес_недоступен() {
        // Порт 9 (discard) на loopback: почти всегда закрыт, и соединение отвергается сразу.
        let error = reach("127.0.0.1:9").unwrap_err();
        assert!(error.contains("refused") || error.contains("timed out"), "{error}");
    }

    #[test]
    fn неразбираемый_адрес_даёт_ошибку_а_не_панику() {
        let error = reach("не адрес вовсе").unwrap_err();
        assert!(error.contains("не разбирается"), "{error}");
    }
}
