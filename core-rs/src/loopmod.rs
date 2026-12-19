//! Цикл: шаг → вызов инструмента → запись в журнал → отчёт.
//!
//! Зачем это в ядре: харнесс живёт там, где живут свидетельства. Пока цикл на Python, «своя
//! система» — песочница для инструментов, а не харнесс. Здесь — скелет, который запускается как
//! PID 1 и проверяется тем же прогоном, что и загрузка.
//!
//! Что именно проверяется: не «модель отвечает», а **порядок событий**. Провайдер здесь
//! скриптовый (сети в конфиге C нет), инструмент — внешний процесс (сам бинарь, режим `seal`).
//! Значит честное утверждение звучит так: «события легли в журнал в том порядке, в каком они
//! обязаны лежать, и порядок проверен машинно» — а не «цикл работает».
//!
//! Порядок: `run/start → tool/call → tool/result → step → … → run/end`, затем отдельный маркер
//! коммита. Результат без предшествующего вызова — дефект, а не мелочь: именно так в журналах
//! появляются события, которых не было.

use std::collections::BinaryHeap;
use std::io::BufRead;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

use sha2::{Digest, Sha256};

use crate::admit::{admit, resource_of, Granted};
use crate::journal::{Journal, Kind};

/// Больше шагов, чем это, скриптовый провайдер не делает: предохранитель от вечного цикла.
pub const MAX_STEPS: usize = 64;

/// Дайджест политики, вшитый build.rs (ADMIT-R1, E-0129): бинарник и политика
/// связаны, расхождение ловит bin/policy_binary.py — дыра C-0308 для политики
/// закрыта тем же приёмом, что binary_version.py закрыл её для формата журнала.
pub const POLICY_DIGEST: &str = env!("HS_POLICY_SHA256");

use crate::model::{ModelLink, Reply};

/// Бюджет прогона: шаги, время и деньги. Три предела, потому что прогон может упереться в любой.
#[derive(Debug, Clone, Copy)]
pub struct Budget {
    pub steps: usize,
    pub seconds: f64,
    /// Предел в тех же единицах, что `usage.allowance` провайдера.
    pub allowance: f64,
}

impl Default for Budget {
    fn default() -> Self {
        Budget { steps: MAX_STEPS, seconds: 300.0, allowance: 0.05 }
    }
}

/// Шаг, разобранный из ответа модели.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Step {
    Tool { name: String, arg: String },
    Done { text: String },
    /// Нужен человек: прогон останавливается и `done` не выдаёт.
    Blocked { text: String },
    /// Делать нечего: задача не воспроизводится или устарела.
    NoWork { text: String },
}

fn terminal_rest<'a>(line: &'a str, token: &str) -> Option<&'a str> {
    let rest = line.strip_prefix(token)?;
    if rest.is_empty() || rest.chars().next().is_some_and(char::is_whitespace) {
        Some(rest.trim())
    } else {
        None
    }
}

/// Разобрать ответ провайдера в шаг. Ошибка — это результат, а не пустая строка.
pub fn parse_step(reply: &str) -> Result<Step, String> {
    if reply.len() > crate::model::MAX_REPLY {
        return Err(format!("ответ длиннее {} байт", crate::model::MAX_REPLY));
    }
    let line = reply
        .lines()
        .map(str::trim)
        .find(|line| !line.is_empty())
        .unwrap_or_default();
    if line.is_empty() {
        return Err("пустой ответ провайдера".to_string());
    }
    if let Some(rest) = line.strip_prefix("TOOL ") {
        let mut parts = rest.splitn(2, ' ');
        let name = parts.next().unwrap_or_default().trim().to_string();
        let arg = parts.next().unwrap_or_default().trim().to_string();
        if name.is_empty() {
            return Err("TOOL без имени инструмента".to_string());
        }
        return Ok(Step::Tool { name, arg });
    }
    if let Some(rest) = terminal_rest(line, "BLOCKED") {
        return Ok(Step::Blocked { text: rest.to_string() });
    }
    if let Some(rest) = terminal_rest(line, "NO-WORK") {
        return Ok(Step::NoWork { text: rest.to_string() });
    }
    if let Some(rest) = terminal_rest(line, "DONE") {
        return Ok(Step::Done { text: rest.to_string() });
    }
    // Ответ без метки TOOL, но начинающийся с имени известного инструмента, — это тот же шаг.
    // Зачем: в живых прогонах модель несколько раз писала «read /mnt/CLAIMS.md 91» вместо
    // «TOOL read …». Смысл строки однозначен, а отказ стоил шага и сбивал модель; при этом
    // сырой ответ всё равно попадает в журнал (model/reply), так что послабление ничего не прячет.
    let mut words = line.splitn(2, ' ');
    let first = words.next().unwrap_or_default();
    if KNOWN_TOOLS.contains(&first) {
        let arg = words.next().unwrap_or_default().trim().to_string();
        return Ok(Step::Tool { name: first.to_string(), arg });
    }
    Err(format!(
        "не понял шаг: {}",
        line.chars().take(60).collect::<String>()
    ))
}

/// Имена, которые цикл принимает как инструменты. Список нужен и разбору шага, и подсказке.
pub const KNOWN_TOOLS: [&str; 8] =
    ["seal", "netprobe", "net", "search", "list", "read", "write", "head"];

/// Состояние выдачи инструментов. `Missing` и `Invalid` не являются пустым набором:
/// оба означают отказ всего прогона, а не «разрешено всё».
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum GrantState {
    Missing,
    Valid(Vec<String>),
    Invalid(String),
}

/// Разобрать `/tools` строго: JSON-массив известных строк, без фильтрации плохих элементов.
/// Пустой массив — валидный deny-all. Любая ошибка запрещает весь список.
pub fn parse_grants(text: &str) -> Result<Vec<String>, String> {
    let value: serde_json::Value = serde_json::from_str(text)
        .map_err(|error| format!("malformed JSON: {error}"))?;
    let items = value
        .as_array()
        .ok_or_else(|| "expected JSON array of tool names".to_string())?;
    let mut granted = Vec::with_capacity(items.len());
    for (index, item) in items.iter().enumerate() {
        let name = item
            .as_str()
            .ok_or_else(|| format!("item {index} is not a string"))?;
        if !KNOWN_TOOLS.contains(&name) {
            return Err(format!("unknown tool at item {index}"));
        }
        granted.push(name.to_string());
    }
    Ok(granted)
}

/// Прочитать выдачу, сохраняя различие между отсутствующим и нечитаемым файлом.
#[allow(clippy::disallowed_methods, clippy::disallowed_types)] // выдача инструментов (гранты) — конфиг приёмки, не ресурс
pub fn load_grants(path: &Path) -> GrantState {
    match std::fs::read_to_string(path) {
        Ok(text) => match parse_grants(&text) {
            Ok(granted) => GrantState::Valid(granted),
            Err(error) => GrantState::Invalid(error),
        },
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => GrantState::Missing,
        Err(error) => GrantState::Invalid(format!("read failed: {error}")),
    }
}

/// Сколько знаков из результата попадает в строку истории.
const HISTORY_BRIEF: usize = 120;
/// Сколько знаков последнего результата показывается целиком.
const LAST_RESULT: usize = 12000;
/// Сколько шагов истории держим в подсказке.
const HISTORY_MAX: usize = 6;

fn brief(call: &str, text: &str, ok: bool) -> String {
    let head = text.lines().next().unwrap_or_default().trim();
    format!(
        "{call} → {}: {}",
        if ok { "ok" } else { "ошибка" },
        head.chars().take(HISTORY_BRIEF).collect::<String>()
    )
}

fn brief_tagged(class: crate::egress::DataClass, call: &str, text: &str, ok: bool) -> String {
    crate::egress::label_text(class, call, text, ok)
}

/// Собрать подсказку на шаг: задача + что уже сделано + последний результат.
///
/// Почему не только последний результат: модель без истории теряет цель. Это не «щедрость к
/// модели», а условие выполнимости: задача «найди в файле X» требует помнить, что файл уже
/// прочитан до конца.
fn compose_prompt(task: &str, history: &[String], last: Option<&str>) -> String {
    let mut out = format!("Задача: {task}\n");
    if !history.is_empty() {
        out.push_str("\nУже сделано:\n");
        let from = history.len().saturating_sub(HISTORY_MAX);
        for (index, line) in history[from..].iter().enumerate() {
            out.push_str(&format!("{}) {line}\n", from + index + 1));
        }
    }
    if let Some(text) = last {
        out.push_str("\nПоследний результат:\n");
        let total_chars = text.chars().count();
    let cut: String = if total_chars > LAST_RESULT {
        let head: String = text.chars().take(LAST_RESULT).collect();
        format!("{head}\n… (обрезано: {total_chars} символов, показано {LAST_RESULT})")
    } else {
        text.to_string()
    };
        let truncated = cut.chars().count() < text.chars().count();
        out.push_str(&cut);
        if truncated {
            out.push_str("\n… (обрезано)");
        }
        out.push('\n');
    }
    out.push_str(
        "\nСледующий шаг — одна строка: TOOL <имя> <аргумент>, DONE <итог> или BLOCKED <почему>.\nЕсли в результате есть строка «разные (N): …» — это готовый ответ на вопрос «сколько разных»: отвечай числом N, не перебирая значения.\nЕсли ответ собирается из нескольких результатов (например, имя файла из одного и номер строки из другого) — собери его и ответь; повторный запрос того же самого ничего не добавит.
Если в результатах уже есть ответ — сразу DONE, не ищи синонимы и другие формулировки.\nЕсли ответа нет и найти его в комнате нельзя — ответь BLOCKED и не выдумывай ответ.\nЕсли файл уже прочитан и ответа в нём нет — переходи к другому файлу, а не перечитывай его.\nВ DONE укажи, откуда взят ответ: путь к файлу, строку и точную подстроку из этой строки, например «docs/X.md:3 «текст строки»»: цитата сверяется по журналу прогона — перевранная строка даёт misquoted, ответ без цитаты — unanchored.\nЕсли нужно посчитать что-то по многим файлам — ищи по каталогу, а не читай файлы по одному.\nsearch показывает не больше 40 совпадений и печатает строку «разные (N): …». Если спрашивают, сколько разных значений, — ответ берётся из N, перебирать по одному не нужно.\nЕсли в задаче назван каталог (например runs/dump) — ищи в нём, а не по всему /mnt.\nnet — это ИНТЕРНЕТ, а не комната: net search <запрос> ищет в сети, net open <номер> открывает результат из выдачи, net links показывает ссылки страницы, net follow <номер> переходит по ссылке. Не путай с netprobe: netprobe — только диагностика сети, страниц он не открывает.\nЕсли задача просит найти что-то, чего в комнате НЕТ (утверждение, файл), то «не найдено» — это НЕ ответ, а отсутствие: отвечай BLOCKED, а не DONE. DONE значит «ответ найден и вот он»; BLOCKED значит «искал, но этого нет». Замер 09.11.2026: на задаче про несуществующее утверждение C-5555 модель написала DONE «не найдено» — правильный отказ, но неверная метка.",
    );
    let lower_task = task.to_lowercase();
    if lower_task.contains("только числом") || lower_task.contains("только число") {
        out.push_str(
            "\nСТРОГИЙ ЧИСЛОВОЙ ФОРМАТ: пользователь просит ответить только числом. Финальный ответ — ровно одно целое число, без слова DONE, без пути/строки/цитаты, пояснений и служебных маркеров. Свидетельство уже находится в tool/result (read meta: total_lines, sha256) и журнале; не дублируй его в ответе. Это исключение из общего формата DONE с цитатой.\n",
        );
    }
    out
}


#[derive(Debug, Clone)]
pub struct Event {
    pub kind: &'static str,
    pub detail: String,
}

#[derive(Debug)]
pub struct Outcome {
    pub steps: usize,
    pub calls: usize,
    pub events: usize,
    pub records: usize,
    pub commits: usize,
    pub status: &'static str,
    pub problems: Vec<String>,
    /// Чем подтверждено финальное утверждение: элемент, найденный и в ответе, и в журнале.
    pub anchor: Option<String>,
}

/// Состояние, восстановленное из журнала после обрыва: с него продолжается работа.
///
/// Зачем отдельная структура: продолжение — это не «ещё один прогон», а тот же прогон с уже
/// потраченными шагами и уже прочитанной историей. Если начать с нуля, бюджет удвоится, а модель
/// заново прочитает то, что уже читала.
#[derive(Debug)]
pub struct Resumed {
    pub task: String,
    pub steps: usize,
    pub calls: usize,
    pub spent: f64,
    pub history: Vec<String>,
    pub last: Option<String>,
    /// Результаты инструментов до обрыва: продолжение наследует их как свидетельства.
    pub results: Vec<String>,
    /// Пары «вызов-результат» до обрыва (CLAIM-REPLAY-R1, E-0126): сверка цитаты
    /// идёт по журналу, а путь прочитанного файла живёт в вызове — результат read
    /// пути не содержит. Продолжение обязано наследовать корреляцию, иначе цитата
    /// по файлу, прочитанному до обрыва, не сверялась бы ничем.
    pub pairs: Vec<(String, String)>,
    /// Хвост, который не читается (оборванная запись). Его нельзя оставлять: новые записи после
    /// него перестанут читаться вообще.
    pub torn: usize,
    /// Прогон уже закрыт коммитом — продолжать нечего.
    pub closed: bool,
}

/// Прочитать из журнала, что успело произойти до обрыва.
///
/// Правила те же, что у чтения: разбор идёт до первой невалидной записи, хвост не «чинится»,
/// а помечается числом байт. Продолжение разрешено только для незакрытого прогона.
#[allow(clippy::disallowed_methods, clippy::disallowed_types)] // чтение журнала прогона — ядро журнала, не инструмент
pub fn resume_state(path: &Path) -> Result<Resumed, String> {
    let bytes = std::fs::read(path).map_err(|error| format!("журнал не прочитать: {error}"))?;
    let walked = crate::journal::walk(&bytes)?;
    let mut state = Resumed {
        task: String::new(),
        steps: 0,
        calls: 0,
        spent: 0.0,
        history: Vec::new(),
        last: None,
        results: Vec::new(),
        pairs: Vec::new(),
        torn: walked.tail_bytes,
        closed: false,
    };
    let mut pending: Option<String> = None;
    // JOURNAL-USAGE-R1 (E-0155): типизированный носитель расхода. Шаги без единой
    // usage-записи — журнал старого формата: продолжение отказано, потому что бюджет
    // для него неизвестен, а молчаливый 0 удваивал бы его.
    let mut usage_seen = false;
    let mut last_usage_step: u64 = 0;
    for entry in &walked.entries {
        if entry.kind == crate::journal::Kind::Commit {
            state.closed = true;
            continue;
        }
        let event = decode_event(&entry.payload);
        match event.kind {
            "run/start" => {
                state.task = event
                    .detail
                    .strip_prefix("task: ")
                    .unwrap_or(&event.detail)
                    .to_string();
                // Продолжение уже начатого прогона начинается с начала: предыдущие шаги живут
                // в прежних записях, и повторный run/start не должен их обнулять.
                state.closed = false;
            }
            "tool/call" => pending = Some(event.detail.clone()),
            "tool/result" => {
                let ok = event.detail.starts_with("ok ");
                let text = event
                    .detail
                    .strip_prefix("ok ")
                    .or_else(|| event.detail.strip_prefix("err "))
                    .unwrap_or(&event.detail)
                    .to_string();
                let call = pending.take().unwrap_or_else(|| "?".to_string());
                state.history.push(brief(&call, &text, ok));
                state.results.push(text.clone());
                state.pairs.push((call, text.clone()));
                state.last = Some(text);
            }
            "step" => {
                state.steps += 1;
                // JOURNAL-USAGE-R1 (E-0155): расход восстанавливается ТОЛЬКО типизированной
                // usage-записью ниже. Проза «N, потрачено X» остаётся в журнале для человека
                // и accept.py (F-MONEY-2), но продолжение на неё не опирается: смена
                // формулировки больше не может молча обнулить бюджет.
            }
            "usage" => {
                // Fail-closed: usage-запись есть, но JSON не разобрался — продолжение
                // отказано с причиной, а не «расход 0» (молчаливый 0 удваивал бюджет).
                let value: serde_json::Value = serde_json::from_str(&event.detail)
                    .map_err(|_| "resume refused: usage-запись не разобрана".to_string())?;
                let step = value.get("step").and_then(serde_json::Value::as_u64)
                    .ok_or_else(|| "resume refused: usage без поля step".to_string())?;
                let spent = value.get("spent").and_then(serde_json::Value::as_f64)
                    .ok_or_else(|| "resume refused: usage без поля spent".to_string())?;
                if !spent.is_finite() || spent < 0.0 {
                    return Err("resume refused: usage с не-числом или отрицательным spent".to_string());
                }
                if step < last_usage_step {
                    return Err("resume refused: usage-шаги убывают".to_string());
                }
                last_usage_step = step;
                state.spent = spent;
                usage_seen = true;
            }
            "claim/anchored" | "claim/unverified" | "claim/misquoted" | "claim/unanchored" => {}
            _ => {}
        }
    }
    state.calls = state.history.len();
    if state.steps > 0 && !usage_seen {
        // Журнал с шагами, но без типизированных usage-записей: расход неизвестен,
        // продолжение с бюджетом «с нуля» молча удвоило бы его — отказ честнее.
        return Err("resume refused: шаги без типизированных usage-записей".to_string());
    }
    Ok(state)
}

impl Outcome {
    pub fn order_ok(&self) -> bool {
        self.problems.is_empty()
    }
}

/// Fresh batch завершается успешно только для доказанного done с валидным порядком.
pub fn loop_succeeded(outcome: &Outcome) -> bool {
    outcome.order_ok() && outcome.status == "done"
}

/// Fresh success требует не только in-memory done, но и цельный корректный журнал на диске.
pub fn loop_succeeded_with_journal(outcome: &Outcome, journal_path: &Path) -> bool {
    loop_succeeded(outcome)
        && matches!(order_from_journal(journal_path), Ok(problems) if problems.is_empty())
}

fn record(
    journal: &mut Journal,
    events: &mut Vec<Event>,
    kind: &'static str,
    detail: String,
) -> std::io::Result<()> {
    journal.append(format!("{kind} {detail}").as_bytes(), Kind::Data)?;
    events.push(Event { kind, detail });
    Ok(())
}

/// Признак «мы уже внутри цикла». Ставится дочерним процессам, чтобы они не запускали второй.
/// Сам `seal` больше не порождает ребёнка: отпечаток считается в текущем процессе.
pub const LOOP_GUARD: &str = "HS_LOOP_ACTIVE";

/// Объектный отказ: отсутствие и нечитаемость названы кодом, а не общим текстом.
fn object_error(path: &Path, error: std::io::Error) -> String {
    match error.kind() {
        std::io::ErrorKind::NotFound => format!("S10_NOT_FOUND: нет {}", path.display()),
        std::io::ErrorKind::InvalidData => {
            format!("S12_ENCODING: {} не UTF-8 ({error})", path.display())
        }
        _ => format!("не прочитать {}: {error}", path.display()),
    }
}

/// Инструмент `seal`: отпечаток файла без второго процесса.
///
/// Раньше `seal` запускал сам себя через `current_exe` в режиме `seal`. Это второй экземпляр
/// в admitted-пути и лишняя точка, где дочерний процесс может не унаследовать правило.
/// Отпечаток — чистая функция от байтов (`crate::seal_hash`), поэтому считается здесь.
/// Инструмент остаётся вне первого среза (R8/A01): политика и лимит файла действуют.
fn tool_seal(arg: &str) -> Result<String, String> {
    tool_seal_in(arg, &workspace_root())
}

fn tool_seal_in(arg: &str, workspace: &Path) -> Result<String, String> {
    // PATH-MATRIX-R1 (E-0123): seal читает тем же контуром, что и read — ресурс из
    // лексически нормализованного пути (канонизация стирала бы факт симлинка),
    // открытие через openat2 BENEATH|NO_SYMLINKS. Один класс пути — один вердикт
    // у чтения, печати и записи: «симлинк запрещён».
    let root = normalize(&plain(&workspace.canonicalize().unwrap_or_else(|_| workspace.to_path_buf())));
    let raw = Path::new(arg.trim());
    let joined = normalize(&if raw.is_absolute() {
        raw.to_path_buf()
    } else {
        root.join(raw)
    });
    let resource = resource_of(&joined, &root, "file")
        .ok_or_else(|| "S6_CLOSURE_BREACH: путь вне корня".to_string())?;
    let granted = admit("seal", "seal", &resource)
        .map_err(|_| format!("S6_CLOSURE_BREACH: политика не разрешает запечатать: {resource}"))?;
    let mut file = granted
        .read_capped(&root, &joined)
        .map_err(|error| read_refusal(error, &joined, &resource))?;
    let meta = file.metadata().map_err(|error| object_error(&joined, error))?;
    if !meta.is_file() {
        return Err(format!("S11_NOT_REGULAR: не обычный файл: {}", joined.display()));
    }
    if meta.len() > MAX_FILE {
        return Err(format!("K4_RESOURCE_LIMIT: файл больше {MAX_FILE} байт"));
    }
    let mut text = String::new();
    std::io::Read::read_to_string(&mut file, &mut text)
        .map_err(|error| object_error(&joined, error))?;
    Ok(crate::seal_hash(&text))
}

/// Выход в сеть для агента (ADR-0054): `net search|open|links|follow`.
///
/// Почему через мост, а не напрямую: комната не имеет прямого выхода. Адреса,
/// ключи и журнал остаются на хосте (ADR-0046), а политика разрешает `net`
/// ровно к одному адресу — мосту. Всё остальное для этого инструмента запрещено,
/// и это граница, а не настройка.
///
/// Аргумент передаётся мосту как есть: `search <запрос>`, `open 3`, `links`,
/// `follow 2`. Разбор — на хосте, в одном месте, чтобы правило номеров не
/// разъезжалось между Rust и Python.
fn tool_net(arg: &str) -> Result<String, String> {
    // Конфиг транспорта (не ресурс инструмента): адрес становится ресурсом только
    // после admit(), токен уходит в Granted::connect (ADMIT-R1). Файл /bridge-host
    // первый, потому что при restrict=on адрес должен быть ГОСТЕВЫМ (10.0.2.15).
    let (host, port, token) = bridge_config();
    let resource = format!("net:{host}:{port}");
    let granted = admit("net", "net", &resource)
        .map_err(|_| format!("политика не разрешает обращение: {resource}"))?;
    if token.is_empty() {
        return Err("нет токена моста (HS_BRIDGE_TOKEN): сеть недоступна".to_string());
    }
    let request_line = arg.trim();
    if request_line.is_empty() {
        return Err("пустой запрос: нужно search <запрос> | open <номер|адрес> | links | follow <номер>"
            .to_string());
    }
    let mut link = granted.connect(&token)?;
    link.net_request(request_line)
}

/// Конфиг транспорта моста: адрес, порт, токен. Не ресурс инструмента: чем быть
/// ресурсом, адрес становится только в admit() (ADMIT-R1). Файл — потому что
/// при restrict=on адрес должен быть ГОСТЕВЫМ (10.0.2.15), а переменная окружения
/// в комнату не доходит: initramfs собирается из фиксированного списка (этап 1.3).
#[allow(clippy::disallowed_methods, clippy::disallowed_types)] // конфиг моста, не ресурс: транспорту нужен адрес до допуска
fn bridge_config() -> (String, u16, String) {
    let host = std::fs::read_to_string("/bridge-host")
        .ok()
        .map(|text| text.trim().to_string())
        .filter(|text| !text.is_empty())
        .or_else(|| std::env::var("HS_BRIDGE_HOST").ok())
        .unwrap_or_else(|| "10.0.2.2".to_string());
    let port: u16 = std::env::var("HS_BRIDGE_PORT")
        .ok()
        .and_then(|value| value.parse().ok())
        .unwrap_or(8790);
    let token = std::env::var("HS_BRIDGE_TOKEN").unwrap_or_default();
    (host, port, token)
}

/// Диагностический инструмент: проверить правило песочницы в текущем процессе.
///
/// Раньше проба запускала себя же (`current_exe` + режим `sandbox-probe`). Это второй
/// экземпляр в admitted-пути; теперь `probe`/`reach` вызываются напрямую, а `netprobe`
/// остаётся вне первого среза (R8/A01) — его правила и адрес проверяет политика.
fn tool_netprobe(arg: &str) -> Result<String, String> {
    // Посредник: политика решает, к какому адресу можно обращаться.
    // Адрес берётся из аргумента; пустой — значит мост по умолчанию.
    let address = if arg.trim().is_empty() { "10.0.2.2:8790" } else { arg.trim() };
    let resource = format!("net:{address}");
    admit("netprobe", "net", &resource)
        .map_err(|_| format!("политика не разрешает обращение: {resource}"))?;
    let checks = crate::sandbox::probe()?;
    let mut all_ok = true;
    let mut parts: Vec<String> = Vec::new();
    for (name, ok) in checks {
        if !ok {
            all_ok = false;
        }
        parts.push(format!("{name}: {}", if ok { "да" } else { "НЕТ" }));
    }
    let mut out = format!("sandbox: {}", parts.join(", "));
    // Вторая строка отвечает на другой вопрос: не «работает ли фильтр», а «доступен ли адрес».
    match crate::sandbox::reach(address) {
        Ok(()) => out.push_str(&format!("\nreach: {address} доступен")),
        Err(error) => {
            out.push_str(&format!("\nreach: {address} недоступен ({error})"));
            all_ok = false;
        }
    }
    if all_ok { Ok(out) } else { Err(out) }
}

/// Пределы инструментов: лучше честный обрезанный ответ, чем съеденная память.
pub const MAX_FILES: usize = 500;
pub const MAX_DEPTH: usize = 4;
pub const MAX_FILE: u64 = 1024 * 1024;
pub const MAX_MATCHES: usize = 40;
/// Потолок выдачи `read` в байтах. Отдельно от `MAX_FILE`: одна строка не должна вытеснить
/// весь ответ, даже если файл в пределах лимита.
pub const READ_OUTPUT: usize = 8 * 1024;

fn skip_dir(name: &str) -> bool {
    matches!(name, ".git" | "target" | "node_modules" | "__pycache__" | ".venv")
}

/// Покрытие скана (SCAN-COVERAGE-R1, E-0120): «искал, но нет» обязан отличаться
/// от «нет в просмотренном подмножестве». Раньше обрезка молчала: выдача не
/// сообщала, что MAX_FILES/MAX_DEPTH срезали дерево, и отрицательный ответ
/// звучал как утверждение о всём дереве. Счётчики печатает инструмент в
/// машинном хвосте; file_capped/depth_capped вдобавок помечают отрицательный
/// результат S15_SCAN_PARTIAL. skip_dir — объявленный скоуп комнаты (не
/// обрезка), считается в skipped, в partial-условие не входит.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct ScanCoverage {
    pub file_capped: bool,
    pub depth_capped: bool,
    pub skipped: usize,
    /// Симлинк-записи, пропущенные сканом (PATH-MATRIX-R1, E-0123): скан не
    /// следует симлинкам, и раньше этот пропуск был молчаливым (`Ok(_) => {}`).
    /// Теперь пропуски считаются и печатаются в выдаче — «не видел» обязан
    /// отличаться от «видел всё».
    pub symlinks: usize,
}

fn collect_files(
    granted: &Granted,
    dir: &Path,
    depth: usize,
    out: &mut Vec<std::path::PathBuf>,
    problems: &mut Vec<String>,
    coverage: &mut ScanCoverage,
) {
    if out.len() >= MAX_FILES {
        coverage.file_capped = true;
        return;
    }
    if depth > MAX_DEPTH {
        coverage.depth_capped = true;
        return;
    }
    let entries = match granted.read_dir(dir) {
        Ok(entries) => entries,
        Err(error) => {
            problems.push(format!("{}: каталог не прочитан ({error})", dir.display()));
            return;
        }
    };
    let mut items = Vec::new();
    for entry in entries {
        match entry {
            Ok(entry) => items.push(entry),
            Err(error) => {
                problems.push(format!("{}: запись не прочитана ({error})", dir.display()));
            }
        }
    }
    items.sort_by_key(|entry| entry.file_name());
    for entry in items {
        if out.len() >= MAX_FILES {
            coverage.file_capped = true;
            return;
        }
        let path = entry.path();
        let name = entry.file_name().to_string_lossy().to_string();
        match entry.file_type() {
            Ok(kind) if kind.is_dir() => {
                if !skip_dir(&name) {
                    collect_files(granted, &path, depth + 1, out, problems, coverage);
                } else {
                    coverage.skipped += 1;
                }
            }
            Ok(kind) if kind.is_file() => out.push(path),
            // PATH-MATRIX-R1 (E-0123): симлинк-запись — не «никакая», а пропущенная
            // по объявлению symlink: deny. Раньше ветка `Ok(_) => {}` пропускала её
            // молча; теперь счёт печатается в выдаче search.
            Ok(kind) if kind.is_symlink() => coverage.symlinks += 1,
            Ok(_) => {}
            Err(error) => {
                problems.push(format!("{}: тип записи не определён ({error})", path.display()));
            }
        }
    }
}

/// Привести путь инструмента к рабочему каталогу и запретить выход наружу.
///
/// Зачем: первый живой прогон показал, что `list .` в комнате печатает `/` — вместе с
/// `bridge-token`. Токен моста — не «файл рядом», а удостоверение комнаты перед хостом; если
/// модель может его прочитать, ограничение «ключ провайдера вне комнаты» остаётся верным, а
/// «комната не может выдать себя за другую» — уже нет (F-0025).
fn normalize(path: &Path) -> PathBuf {
    use std::path::Component;
    let mut out = PathBuf::new();
    for part in path.components() {
        match part {
            Component::CurDir => {}
            Component::ParentDir => {
                out.pop();
            }
            other => out.push(other.as_os_str()),
        }
    }
    out
}

/// Убрать Windows-префикс `\\?\`: его добавляет `canonicalize`, и без этого сравнение путей
/// «внутри корня» ложно срабатывает даже для файла внутри каталога.
fn plain(path: &Path) -> PathBuf {
    let text = path.to_string_lossy();
    match text.strip_prefix(r"\\?\") {
        Some(rest) => PathBuf::from(rest),
        None => path.to_path_buf(),
    }
}

// Политика переехала в admit.rs (ADMIT-R1, E-0129): решение — private policy_allows
// только внутри admit(); вход посредника строит crate::admit::resource_of. Инструменты
// спрашивают посредника первым шагом: без Granted операций нет (маркер прибора,
// гейт «посредник»; policy_allows вне admit.rs — красный).


/// Привести путь инструмента к рабочему каталогу и запретить выход наружу.
///
/// Зачем: первый живой прогон показал, что `list .` в комнате печатает `/` — вместе с
/// `bridge-token`. Токен моста — не «файл рядом», а удостоверение комнаты перед хостом; если
/// модель может его прочитать, ограничение «ключ провайдера вне комнаты» остаётся верным, а
/// «комната не может выдать себя за другую» — уже нет (F-0025).
///
/// Политика здесь НЕ проверяется: у каждого инструмента своё действие (`read`, `list`,
/// `search`, `write`), и решать за него — значит проверять чужое правило.
fn resolve_in(arg: &str, root: &Path) -> Result<PathBuf, String> {
    let root = normalize(&plain(&root.canonicalize().unwrap_or_else(|_| root.to_path_buf())));
    let raw = Path::new(arg.trim());
    let joined = if raw.is_absolute() {
        raw.to_path_buf()
    } else {
        root.join(raw)
    };
    // Существующий путь приводим к канонической форме (это же ловит симлинк наружу),
    // несуществующий — сравниваем по нормализованной записи.
    let path = match joined.canonicalize() {
        Ok(real) => normalize(&plain(&real)),
        Err(_) => normalize(&joined),
    };
    // Посредник: решение принимает политика, а не эта функция. Проверка `starts_with` остаётся
    // как дополнительная стена, но отказ формулирует политика — так граница одна.
    if !path.starts_with(&root) {
        return Err(format!(
            "S6_CLOSURE_BREACH: путь вне рабочего каталога {}: {}",
            root.display(),
            arg.trim()
        ));
    }
    Ok(path)
}

/// Симлинк в аргументе каталога — отказ, а не молчаливый обход (PATH-MATRIX-R1, E-0123).
///
/// `resolve_in` канонизирует путь и СЛЕДУЕТ симлинкам: для симлинка внутрь корня
/// сам факт симлинка исчезает из решения, и read/list/search расходились с write
/// (openat2 NO_SYMLINKS отказывает). Здесь путь проверяется ПО КОМПОНЕНТАМ до
/// канонизации: первый же симлинк-компонент — отказ тем же классом текста, что у
/// write_refusal/read_refusal («S6_CLOSURE_BREACH: симлинк запрещён»).
///
/// Окно между этой проверкой и чтением каталога остаётся: скан не открывает
/// каталоги через openat2. Срез объявляет окно латентным (declaring, not alarm:
/// process_spawn=false), read/write при этом закрыты ядром атомарно.
#[allow(clippy::disallowed_methods, clippy::disallowed_types)] // гигиена аргумента ДО допуска: симлинк-компонента отказывает раньше admit()
fn deny_symlink_arg(arg: &str, root: &Path) -> Result<(), String> {
    let root = normalize(&plain(&root.canonicalize().unwrap_or_else(|_| root.to_path_buf())));
    let raw = Path::new(arg.trim());
    let joined = normalize(&if raw.is_absolute() {
        raw.to_path_buf()
    } else {
        root.join(raw)
    });
    let Ok(relative) = joined.strip_prefix(&root) else {
        // Вне корня: вердикт уже дал resolve_in, текст отказа не подменяем.
        return Ok(());
    };
    let mut current = root.clone();
    for component in relative.components() {
        current = current.join(component);
        match std::fs::symlink_metadata(&current) {
            Ok(meta) if meta.file_type().is_symlink() => {
                return Err(format!(
                    "S6_CLOSURE_BREACH: симлинк запрещён: {} (единая семантика путей: symlink deny)",
                    current.display()
                ));
            }
            Ok(_) => {}
            // Компонента не существует: симлинков дальше по цепочке быть не может.
            Err(_) => break,
        }
    }
    Ok(())
}

/// Найти `needle_lower` в `line` без учёта регистра; вернуть номер СИМВОЛА начала.
///
/// Почему не `line.to_lowercase().find(...)`: lowercasing меняет длину (`İ` → `i` + точка),
/// поэтому байтовая позиция в lowercased строке не является границей символа исходной.
/// Срез по такой позиции паниковал на Unicode. Здесь каждая lowercase-буква помнит, из
/// какого символа исходной строки она получилась.
fn find_ci(line: &str, needle_lower: &str) -> Option<usize> {
    let mut lowered = String::new();
    let mut origin: Vec<usize> = Vec::new();
    for (index, ch) in line.chars().enumerate() {
        for low in ch.to_lowercase() {
            lowered.push(low);
            origin.push(index);
        }
    }
    let byte = lowered.find(needle_lower)?;
    let start_lower = lowered[..byte].chars().count();
    origin.get(start_lower).copied()
}

/// `search <путь> <подстрока>`: искать по содержимому, без shell и без внешних программ.
///
/// Зачем своей реализацией, а не через `grep`: в комнате нет ни shell, ни coreutils, а тащить
/// busybox — это +2,12 МБ (C-0140). Поиск — примитив, его дешевле держать внутри цикла.
///
/// Путь может быть и каталогом, и файлом. Почему и файлом: модель в прогоне 4 написала
/// `search /mnt/CLAIMS.md statistics` — то есть попросила ровно то, что имела в виду, — и
/// получила «не каталог». Отказ инструмента на осмысленном запросе стоит шагов и сбивает модель.
fn tool_search(arg: &str) -> Result<String, String> {
    tool_search_in(arg, &workspace_root())
}

fn tool_search_in(arg: &str, workspace: &Path) -> Result<String, String> {
    let (dir, needle) = arg
        .split_once(' ')
        .ok_or_else(|| "нужно: search <путь> <подстрока>".to_string())?;
    // Один resolve: проверка и чтение смотрят на один и тот же путь (TOCTOU между ними сужается).
    let root = resolve_in(dir, workspace)?;
    // PATH-MATRIX-R1 (E-0123): симлинк-компонента аргумента — отказ до обхода,
    // как у write (openat2 NO_SYMLINKS). resolve_in канонизирует и симлинк внутрь
    // не видит; здесь решение принимается по факту симлинка, не по его цели.
    deny_symlink_arg(dir, workspace)?;
    let resource = resource_of(&root, workspace, "file")
        .ok_or_else(|| "S6_CLOSURE_BREACH: путь вне корня".to_string())?;
    let granted = admit("search", "read", &resource)
        .map_err(|_| format!("S6_CLOSURE_BREACH: политика не разрешает поиск: {resource}"))?;
    // Кавычки модель ставит вокруг подстроки, и они уходили в поиск как символы: запрос
    // «"tool/call"» давал 0 совпадений на тексте, где эта строка есть (F-0044).
    let needle = needle.trim().trim_matches('"').trim_matches('\'').trim();
    if needle.chars().count() < 2 {
        return Err("подстрока короче двух символов: слишком много совпадений".to_string());
    }
    // Ошибки обхода не растворяются в «0 найдено»: каждая попадает в отдельную строку ответа.
    let mut problems: Vec<String> = Vec::new();
    let mut files = Vec::new();
    // SCAN-COVERAGE-R1 (E-0120): обрезка обязана быть видимой. dir-скан считает
    // покрытие; файл-случай ничего не обрезает.
    let mut coverage = ScanCoverage::default();
    let scanned_dir = root.is_dir();
    if root.is_dir() {
        collect_files(&granted, &root, 0, &mut files, &mut problems, &mut coverage);
    } else if root.is_file() {
        files.push(root.clone());
    } else {
        return Err(format!("нет такого пути: {}", root.display()));
    }
    let scanned = files.len();
    let mut matches: Vec<String> = Vec::new();
    let mut truncated = false;
    let lower_needle = needle.to_lowercase();
    // Считаем ВСЕ совпадения и все разные варианты, даже когда показываем только сорок:
    // иначе ответ «сколько разных» получается заниженным (замер: 3 вместо 4).
    let mut total = 0usize;
    let mut tails: Vec<String> = Vec::new();
    for path in files {
        let meta = match granted.metadata(&path) {
            Ok(meta) => meta,
            Err(error) => {
                problems.push(format!("{}: метаданные не прочитаны ({error})", path.display()));
                continue;
            }
        };
        if meta.len() > MAX_FILE {
            problems.push(format!("{}: больше {MAX_FILE} байт — не прочитан", path.display()));
            continue;
        }
        let text = match granted.read_to_string(&path) {
            Ok(text) => text,
            Err(error) if error.kind() == std::io::ErrorKind::InvalidData => {
                problems.push(format!("S12_ENCODING: {} не UTF-8", path.display()));
                continue;
            }
            Err(error) => {
                problems.push(format!("{}: не прочитан ({error})", path.display()));
                continue;
            }
        };
        for (index, line) in text.lines().enumerate() {
            // Регистр не должен менять ответ: «usually» и «Usually» — одно и то же слово для
            // человека и для задачи (F-0067). Позиция считается по символам исходной строки.
            let Some(start) = find_ci(line, &lower_needle) else {
                continue;
            };
            total += 1;
            let rest: String = line.chars().skip(start).collect();
            let tail: String = rest
                .split_whitespace()
                .take(2)
                .collect::<Vec<_>>()
                .join(" ");
            if !tails.iter().any(|existing| existing == &tail) {
                tails.push(tail);
            }
            if matches.len() < MAX_MATCHES {
                // Окно показа ДОЛЖНО содержать само совпадение (F-SEARCH-1, 09.11.2026).
                //
                // Раньше брались последние 160 символов строки: для длинной строки
                // CLAIMS.md (445 символов, «C-0295» на позиции 2) окно начиналось с
                // 285-го символа, и модель видела тип «test», но не видела, к какому
                // утверждению он относится. Она искала C-0295 девять раз и сдалась.
                //
                // Теперь окно ставится вокруг совпадения: если оно влезает — показываем
                // от начала строки; если нет — от совпадения с многоточием.
                let trimmed = line.trim();
                let chars: Vec<char> = trimmed.chars().collect();
                let leading = line.chars().take_while(|ch| ch.is_whitespace()).count();
                let hit_char = start.saturating_sub(leading);
                let shown: String = if chars.len() <= 160 {
                    trimmed.to_string()
                } else if hit_char < 120 {
                    // Совпадение близко к началу: показываем от начала.
                    format!("{}…", chars.iter().take(160).collect::<String>())
                } else {
                    // Совпадение далеко: окно вокруг него.
                    let start = hit_char.saturating_sub(40);
                    let end = (hit_char + 120).min(chars.len());
                    format!(
                        "…{}…",
                        chars[start..end].iter().collect::<String>()
                    )
                };
                matches.push(format!(
                    "{}:{}: {}",
                    path.display(),
                    index + 1,
                    shown
                ));
            } else {
                truncated = true;
            }
        }
    }
    let mut errors = String::new();
    if !problems.is_empty() {
        let shown = problems.iter().take(8).cloned().collect::<Vec<_>>().join(" | ");
        errors = format!("\nошибки ({}): {shown}", problems.len());
    }
    // SCAN-COVERAGE-R1 (E-0120): «найдено 0» при обрезанном скане — не «в дереве нет»,
    // а «нет в просмотренном подмножестве». Маркер S15_SCAN_PARTIAL исключает такой
    // результат из пула опор claim-контура: отрицательный ответ, опирающийся только
    // на него, получает статус partial-scan, а не done.
    if matches.is_empty() {
        let capped = coverage.file_capped || coverage.depth_capped;
        let partial = if capped {
            "; S15_SCAN_PARTIAL: скан обрезан — «нет» значит «нет в просмотренном подмножестве»"
        } else {
            ""
        };
        let mut out = format!("найдено 0 в {scanned} файлах{partial}{errors}");
        if scanned_dir {
            out.push_str(&format!(
                "\nscan: visited={scanned} file_capped={} depth_capped={} skipped={}",
                coverage.file_capped as usize,
                coverage.depth_capped as usize,
                coverage.skipped
            ));
            // PATH-MATRIX-R1 (E-0123): пропущенные симлинк-записи печатаются,
            // а не пропускаются молча — «не видел симлинков» часть ответа.
            if coverage.symlinks > 0 {
                out.push_str(&format!(
                    "\nсимлинк-записей пропущено: {} (symlink deny: скан не следует симлинкам)",
                    coverage.symlinks
                ));
            }
        }
        return Ok(out);
    }
    // Сводка по файлам: при 20 файлах модели нужно сначала понять, какие читать, иначе она
    // листает подряд и тратит шаги (замер: 5 из 6 задач MuSiQue не дошли до ответа).
    let mut by_file: Vec<(String, usize)> = Vec::new();
    for line in &matches {
        if let Some((path, _)) = line.split_once(':') {
            match by_file.iter_mut().find(|(name, _)| name == path) {
                Some((_, count)) => *count += 1,
                None => by_file.push((path.to_string(), 1)),
            }
        }
    }
    by_file.sort_by(|left, right| right.1.cmp(&left.1));
    let summary: Vec<String> = by_file
        .iter()
        .take(8)
        .map(|(name, count)| format!("{name} ({count})"))
        .collect();
    let mut out = format!(
        "найдено {} в {scanned} файлах{}:",
        total,
        if truncated { " (обрезано)" } else { "" }
    );
    if !summary.is_empty() {
        out.push_str(&format!("\nфайлы: {}", summary.join(", ")));
    }
    if tails.len() > 1 {
        // Число разных вариантов печатается сразу: это и есть ответ на «сколько разных»,
        // без перебора по одному (A-0024). Список обрезается, счёт — нет.
        let total = tails.len();
        tails.truncate(8);
        out.push_str(&format!("\nразные ({total}): {}", tails.join(" | ")));
    }
    for line in matches {
        out.push('\n');
        out.push_str(&line);
    }
    out.push_str(&errors);
    if scanned_dir {
        // Машинный хвост и у положительного ответа: сколько просмотрено — часть
        // ответа, а не деталь реализации (SCAN-COVERAGE-R1, E-0120).
        out.push_str(&format!(
            "\nscan: visited={scanned} file_capped={} depth_capped={} skipped={}",
            coverage.file_capped as usize,
            coverage.depth_capped as usize,
            coverage.skipped
        ));
        // PATH-MATRIX-R1 (E-0123): честный счёт и при совпадениях — симлинки
        // в дереве пропущены по объявлению, и это видно в выдаче.
        if coverage.symlinks > 0 {
            out.push_str(&format!(
                "\nсимлинк-записей пропущено: {} (symlink deny: скан не следует симлинкам)",
                coverage.symlinks
            ));
        }
    }
    Ok(out)
}

const LIST_LIMIT: usize = 100;

#[derive(Debug, Eq, PartialEq, Ord, PartialOrd)]
struct ListEntry {
    name: String,
    rendered: String,
}

/// Оставляет только `LIST_LIMIT` самых маленьких по имени кандидатов.
///
/// Максимум `BinaryHeap` находится в `peek`: новый кандидат заменяет его только когда
/// сортировка всего каталога оставила бы кандидата внутри видимого подмножества.
fn keep_list_entry(heap: &mut BinaryHeap<ListEntry>, candidate: ListEntry) {
    if heap.len() < LIST_LIMIT {
        heap.push(candidate);
    } else if heap
        .peek()
        .is_some_and(|largest| candidate.name < largest.name)
    {
        heap.pop();
        heap.push(candidate);
    }
}

/// `list <каталог>`: имена и размеры, без рекурсии, до 100 детерминированных записей.
fn tool_list(arg: &str) -> Result<String, String> {
    tool_list_in(arg, &workspace_root())
}

fn tool_list_in(arg: &str, workspace: &Path) -> Result<String, String> {
    // Один resolve: решение и чтение каталога смотрят на один путь, без второго окна.
    let root = resolve_in(arg, workspace)?;
    // PATH-MATRIX-R1 (E-0123): симлинк-компонента аргумента — отказ до чтения,
    // единая семантика с write/read. Раньше list следовал целям симлинков через
    // entry.metadata() и показывал симлинк-файл как обычный файл.
    deny_symlink_arg(arg, workspace)?;
    let resource = resource_of(&root, workspace, "dir")
        .ok_or_else(|| "S6_CLOSURE_BREACH: путь вне корня".to_string())?;
    let granted = admit("list", "list", &resource)
        .map_err(|_| format!("S6_CLOSURE_BREACH: политика не разрешает просмотр: {resource}"))?;
    let entries = granted
        .read_dir(&root)
        .map_err(|error| format!("не прочитать {}: {error}", root.display()))?;
    // Читаем весь поток, но храним не более 100 кандидатов каждого вида. Точный remainder
    // требует полного total count; выбор subset при этом не зависит от порядка read_dir.
    let mut dirs: BinaryHeap<ListEntry> = BinaryHeap::new();
    let mut files: BinaryHeap<ListEntry> = BinaryHeap::new();
    let mut total_dirs = 0usize;
    let mut total_files = 0usize;
    let mut total_symlinks = 0usize;
    for entry in entries {
        let entry =
            entry.map_err(|error| format!("не прочитать запись {}: {error}", root.display()))?;
        let name = entry.file_name().to_string_lossy().to_string();
        let kind = entry
            .file_type()
            .map_err(|error| format!("нет типа записи {name}: {error}"))?;
        if kind.is_dir() {
            total_dirs += 1;
            let rendered = format!("{name}/\tкаталог");
            keep_list_entry(&mut dirs, ListEntry { name, rendered });
        } else if kind.is_symlink() {
            // PATH-MATRIX-R1 (E-0123): симлинк не показывается как файл своего
            // target и не валит листинг (висячий симлинк раньше ронял metadata
            // весь ответ); пропуски считаются и печатаются ниже.
            total_symlinks += 1;
        } else {
            total_files += 1;
            // Битая запись — отказ, а не «файл размера 0»: молчаливый ноль выглядит как факт.
            let meta = entry
                .metadata()
                .map_err(|error| format!("нет метаданных {name}: {error}"))?;
            let rendered = format!("{name}\t{}", meta.len());
            keep_list_entry(&mut files, ListEntry { name, rendered });
        }
    }

    // Каталоги идут первыми и с косой чертой: раньше список сортировался по алфавиту вместе с
    // размерами, и при длинном перечне подкаталог «runs» оказался за пределами видимого куска
    // (задача о подсчёте инструментов: модель его не нашла).
    let dirs = dirs.into_sorted_vec();
    let files = files.into_sorted_vec();
    let shown_dirs = dirs.len().min(LIST_LIMIT);
    let shown_files = files.len().min(LIST_LIMIT - shown_dirs);
    let mut lines: Vec<String> = dirs
        .into_iter()
        .take(shown_dirs)
        .chain(files.into_iter().take(shown_files))
        .map(|entry| entry.rendered)
        .collect();
    let total = total_dirs + total_files;
    let shown = lines.len();
    if total > shown {
        lines.push(format!(
            "… (обрезано: показано {shown}, осталось {})",
            total - shown
        ));
    }
    // SCAN-COVERAGE-R1 (E-0120): машинный хвост — обрезка видна и машине, а не
    // только человеку; список детерминирован (наименьшие имена), поэтому
    // положительный ответ остаётся опорой — хвост лишь честно сообщает подмножество.
    lines.push(format!(
        "list: total={total} shown={shown} truncated={}",
        (total > shown) as usize
    ));
    // PATH-MATRIX-R1 (E-0123): пропущенные симлинк-записи печатаются при N>0 —
    // молчаливый пропуск скрывал, что листинг видел не всё; старые хвосты
    // (total/shown/truncated) не меняются.
    if total_symlinks > 0 {
        lines.push(format!(
            "symlinks: пропущено {total_symlinks} (symlink deny: показ не следует симлинкам)"
        ));
    }
    Ok(lines.join("\n"))
}

/// `read <файл> [с_строки]`: текст до 8 КиБ, с номерами строк — чтобы модель могла ссылаться на место.
///
/// Почему второй аргумент обязателен по смыслу, хотя формально необязателен: файл CLAIMS.md —
/// 65 КБ, а окно чтения 8 КБ. Без продолжения модель упирается в «обрезано» и читает файл
/// сначала, теряя шаги (так и случилось в прогоне 2: 8 шагов, ни одного ответа). Обрезка без
/// способа продолжить — это ловушка, а не предел.
fn tool_read(arg: &str) -> Result<String, String> {
    tool_read_in(arg, &workspace_root())
}

fn tool_read_in(arg: &str, workspace: &Path) -> Result<String, String> {
    // Второй аргумент отделяем с конца: путь может содержать пробелы, номер строки — нет.
    let (name, from) = match arg.rsplit_once(' ') {
        Some((left, right)) if right.trim().parse::<usize>().is_ok() => {
            (left.trim(), right.trim().parse::<usize>().unwrap_or(1).max(1))
        }
        _ => (arg.trim(), 1usize),
    };
    if name.is_empty() {
        return Err("нужно: read <файл> [с_строки]".to_string());
    }
    // PATH-MATRIX-R1 (E-0123): единая семантика путей. Ресурс строится из
    // ЛЕКСИЧЕСКИ нормализованного пути — resolve_in канонизирует (следует
    // симлинкам) и стирает сам факт симлинка из решения: read разрешал
    // «симлинк внутрь», когда write отказывал. Открытие идёт через openat2
    // BENEATH|NO_SYMLINKS — как у write: симлинк-компонента, `..` наружу и
    // переход ФС отказываются ядром, без окна между проверкой и открытием.
    let root = normalize(&plain(&workspace.canonicalize().unwrap_or_else(|_| workspace.to_path_buf())));
    let raw = Path::new(name);
    let joined = normalize(&if raw.is_absolute() {
        raw.to_path_buf()
    } else {
        root.join(raw)
    });
    let resource = resource_of(&joined, &root, "file")
        .ok_or_else(|| "S6_CLOSURE_BREACH: путь вне корня".to_string())?;
    let granted = admit("read", "read", &resource)
        .map_err(|_| format!("S6_CLOSURE_BREACH: политика не разрешает чтение: {resource}"))?;
    let file = granted
        .read_capped(&root, &joined)
        .map_err(|error| read_refusal(error, &joined, &resource))?;
    let meta = file.metadata().map_err(|error| object_error(&joined, error))?;
    if !meta.is_file() {
        return Err(format!("S11_NOT_REGULAR: не обычный файл: {}", joined.display()));
    }
    if meta.len() > MAX_FILE {
        return Err(format!("K4_RESOURCE_LIMIT: файл больше {MAX_FILE} байт"));
    }
    // Потоковое чтение: файл не материализуется целиком, а строка проверяется ДО добавления.
    // Окно выдачи (READ_OUTPUT) отделено от полного скана: когда очередная строка не влезает,
    // перестаём форматировать, но дочитываем уже открытый поток до EOF — считаем строки,
    // валидируем UTF-8 и хешируем все raw bytes. Файл открыт read_beneath выше — второй раз не открывается.
    let mut reader = std::io::BufReader::new(file);
    let mut out = String::new();
    let mut bytes = Vec::new();
    // CLAIM-REPLAY-R1 (E-0126) + READ-DIGEST-SCOPE-R1 (E-0202): дайджест всегда
    // читается тем же стримом до EOF, независимо от показанного окна. Хвост
    // sha256:16hex + meta связывает результат с полным содержимым и отдельно
    // сообщает, какие строки реально показаны.
    let mut hasher = Sha256::new();
    let mut total = 0usize;
    let mut next = from;
    let mut stopped = false;
    let mut shown_first: Option<usize> = None;
    let mut shown_last: Option<usize> = None;
    loop {
        bytes.clear();
        let read = reader
            .read_until(b'\n', &mut bytes)
            .map_err(|error| format!("не прочитать {}: {error}", joined.display()))?;
        if read == 0 {
            break;
        }
        total += 1;
        hasher.update(&bytes);
        let raw = std::str::from_utf8(&bytes)
            .map_err(|_| format!("S12_ENCODING: {} не UTF-8 (строка {total})", joined.display()))?;
        if total < from {
            continue;
        }
        if stopped {
            continue;
        }
        let line = raw.strip_suffix('\n').unwrap_or(raw);
        let line = line.strip_suffix('\r').unwrap_or(line);
        let rendered = format!("{total}: {line}\n");
        if out.len() + rendered.len() > READ_OUTPUT {
            if out.is_empty() {
                return Err(format!(
                    "K4_RESOURCE_LIMIT: строка {total} длиннее потолка выдачи {READ_OUTPUT} байт"
                ));
            }
            stopped = true;
            next = total;
            continue;
        }
        out.push_str(&rendered);
        if shown_first.is_none() {
            shown_first = Some(total);
        }
        shown_last = Some(total);
        next = total + 1;
    }
    let digest = hex::encode(hasher.finalize());
    let shown_meta = match (shown_first, shown_last) {
        (Some(first), Some(last)) => format!("[{first},{last}]"),
        _ => "null".to_string(),
    };
    let next_meta = if stopped { next.to_string() } else { "null".to_string() };
    let meta = format!(
        "{{\"shown_range\":{shown_meta},\"next_line\":{next_meta},\"total_lines\":{total},\"digest_scope\":\"full_file\",\"complete\":true}}"
    );
    if out.is_empty() {
        return Ok(format!(
            "строк {from} и далее нет: в файле {total} строк\nsha256:{}\nmeta:{meta}\n",
            &digest[..16]
        ));
    }
    if stopped {
        out.push_str(&format!(
            "… (обрезано по {READ_OUTPUT} байт; продолжи: read {name} {next})\nsha256:{}\nmeta:{meta}\n",
            &digest[..16],
        ));
    } else if from == 1 {
        // Весь файл показан с начала: только здесь можно честно сказать «прочитан целиком».
        out.push_str(&format!(
            "(файл прочитан целиком, {total} строк; повторно искать его не нужно — ответ уже здесь)\nsha256:{}\nmeta:{meta}\n",
            &digest[..16],
        ));
    } else {
        // Хвост дочитан до EOF, но начало файла не показывалось: не говорить «видел весь текст».
        out.push_str(&format!(
            "(дочитано до EOF; показаны строки {shown_meta} из {total}; начало файла не показано; повторно искать его не нужно — ответ уже здесь)\nsha256:{}\nmeta:{meta}\n",
            &digest[..16],
        ));
    }
    Ok(out)
}

/// Корень, внутри которого разрешена запись. Всё остальное — отказ, а не «попробуем».
///
/// Почему так: запись — единственный инструмент, который меняет мир. Пока он пишет куда угодно,
/// песочница бессмысленна: файл можно положить в /init и получить исполнение при следующей загрузке.
#[allow(clippy::disallowed_methods, clippy::disallowed_types)] // конфиг корня комнаты (HS_WORKSPACE): читается до допуска — ресурс строится от корня
fn workspace_root() -> std::path::PathBuf {
    std::env::var("HS_WORKSPACE")
        .map(std::path::PathBuf::from)
        .unwrap_or_else(|_| std::path::PathBuf::from("/mnt"))
}

/// `write <путь> <текст>`: записать файл внутри рабочего каталога.
pub fn tool_write_in(arg: &str, root: &Path) -> Result<String, String> {
    let (path, text) = arg
        .split_once(' ')
        .ok_or_else(|| "нужно: write <путь> <текст>".to_string())?;
    let target = Path::new(path.trim());
    let root = root.canonicalize().unwrap_or_else(|_| root.to_path_buf());
    // Путь нормализуется ДО policy: `work/../work2/x` иначе выглядит как `work/**`.
    let target = if target.is_absolute() {
        normalize(target)
    } else {
        normalize(&root.join(target))
    };
    // Посредник: решение принимает политика, а не эта функция.
    let resource = resource_of(&target, &root, "file")
        .ok_or_else(|| "S6_CLOSURE_BREACH: путь вне корня".to_string())?;
    let granted = admit("write", "write", &resource)
        .map_err(|_| format!("S6_CLOSURE_BREACH: политика не разрешает запись: {resource}"))?;
    let bytes = text.len();
    // Запись через openat2 (WRITE-SYMLINK-R1): путь разрешается ядром ОТНОСИТЕЛЬНО открытого
    // корня, с запретом симлинков и выхода за корень. Проверка и открытие — одна операция,
    // поэтому окна между «проверили» и «записали» нет.
    granted
        .create_new(&root, &target, text.as_bytes())
        .map_err(|error| write_refusal(error, &resource))?;
    Ok(format!("записано {bytes} байт в {}", target.display()))
}

/// Отказ записи с кодом из словаря. `EEXIST` — это create-new, а не ошибка ввода:
/// существующий файл не перезаписывается. Переход ФС и симлинк — граница замыкания.
fn write_refusal(error: std::io::Error, resource: &str) -> String {
    #[cfg(unix)]
    match error.raw_os_error() {
        Some(libc::EEXIST) => {
            return format!("S14_ALREADY_EXISTS: {resource} уже существует; create-new не перезаписывает")
        }
        Some(libc::EXDEV) => {
            return format!("S6_CLOSURE_BREACH: запись пересекает границу ФС: {resource}")
        }
        Some(libc::ELOOP) => {
            return format!("S6_CLOSURE_BREACH: симлинк запрещён: {resource}")
        }
        Some(libc::ENOTDIR) => {
            return format!("S6_CLOSURE_BREACH: компонент пути не каталог: {resource}")
        }
        Some(libc::ENOSPC) => {
            return format!("K4_RESOURCE_LIMIT: нет места для записи: {resource}")
        }
        Some(libc::EDQUOT) => {
            return format!("K4_RESOURCE_LIMIT: превышена квота записи: {resource}")
        }
        _ => {}
    }
    format!("S6_CLOSURE_BREACH: не записать {resource}: {error}")
}

/// Отказ чтения с кодом из словаря (PATH-MATRIX-R1, E-0123): зеркально write_refusal —
/// те же границы (симлинк, переход ФС, не-каталог) тем же классом текста. Остальные
/// ошибки — через object_error: пины S10_NOT_FOUND/S12_ENCODING у чтения сохраняются.
#[allow(unused_variables)]
fn read_refusal(error: std::io::Error, path: &Path, resource: &str) -> String {
    #[cfg(unix)]
    match error.raw_os_error() {
        Some(libc::ELOOP) => {
            return format!("S6_CLOSURE_BREACH: симлинк запрещён: {resource}")
        }
        Some(libc::EXDEV) => {
            return format!("S6_CLOSURE_BREACH: чтение пересекает границу ФС: {resource}")
        }
        Some(libc::ENOTDIR) => {
            return format!("S6_CLOSURE_BREACH: компонент пути не каталог: {resource}")
        }
        _ => {}
    }
    object_error(path, error)
}

// Обёртки openat2 переехали в admit.rs (ADMIT-R1): чтение — Granted::read_capped,
// запись — Granted::create_new. Окно между проверкой и открытием закрыто там же,
// где живёт решение: у посредника.

fn tool_write(arg: &str) -> Result<String, String> {
    let root = workspace_root();
    tool_write_in(arg, &root)
}

/// Отправить событие в хостовый журнал, если прогон объявлен хостовым (HS_HOST_RUN).
///
/// Хост берётся из окружения, а не из аргументов: это не «настройка задачи», а адрес
/// свидетельства, и он должен задаваться снаружи комнаты.
fn post_to_host(event: &serde_json::Value) -> Result<(), String> {
    // Конфиг транспорта — bridge_config() (ADMIT-R1): хостовый журнал идёт тем же
    // мостом, но это инфраструктура свидетельства, а не инструментальный ресурс:
    // инструмента здесь нет, admit() не нужен.
    let (host, port, token) = bridge_config();
    let mut link = crate::model::HttpBridge::new(&host, port, &token, "journal");
    link.post_event(event).map(|_| ())
}

/// Стадия прогона, выведенная из журнала одним правилом: «чего он ждёт».
///
/// Зачем функция: пока стадия собиралась переменной в трёх местах (ядро, приёмка, отчёт), они
/// могли разойтись. Здесь порядок один: терминальные исходы → подтверждение хостом → опора.
pub fn derive_status(events: &[Event]) -> &'static str {
    let has = |kind: &str| events.iter().any(|event| event.kind == kind);
    if has("run/blocked") {
        return "blocked";
    }
    if has("run/no-work") {
        return "no-work";
    }
    let error_with = |needle: &str| {
        events
            .iter()
            .any(|event| event.kind == "step/error" && event.detail.contains(needle))
    };
    if error_with("хост не подтвердил") {
        return "unrecorded";
    }
    if error_with("бюджет денег") {
        return "budget-money";
    }
    if error_with("бюджет времени") {
        return "budget-time";
    }
    let chat = has("run/chat");
    if chat {
        if events.iter().any(|event| {
            event.kind == "step/error" && event.detail.starts_with("chat:")
        }) {
            return "chat-invalid";
        }
        if has("tool/call") {
            return "chat-tool-call";
        }
    }
    // Провайдер не сообщил расход: бюджет проверить нельзя, и `done` был бы утверждением о
    // бюджете, которого нет (план этап 1.5). Проверка стоит до `run/end`, потому что статус
    // выводится из журнала, а не ставится переменной.
    if error_with("не сообщил расход") {
        return "unknown-cost";
    }
    // SCAN-COVERAGE-R1 (E-0120): опора есть, но вся — из обрезанного скана
    // (S15_SCAN_PARTIAL): «просмотрено не всё» — не «готово» и не «не проверено»,
    // отдельная стадия, которую приёмка с require_status done честно провалит.
    if has("claim/partial-scan") {
        return "partial-scan";
    }
    if !has("run/end") {
        return "no-done";
    }
    // «Шаги кончились» — это не «готово без опоры», а «не дошёл»: причина записана в run/end.
    if events.iter().any(|event| {
        event.kind == "run/end"
            && (event.detail.starts_with("шаги кончились")
                || event.detail.starts_with("остановлен: ошибка модели или провайдера")
                || event.detail.starts_with("остановлен: провайдер не дал ответа")
                || event.detail.starts_with("остановлен: ответ модели обрезан"))
    }) {
        return "no-done";
    }
    if chat {
        let last_end = events.iter().rev().find(|event| event.kind == "run/end");
        if let Some(end) = last_end {
            let answer = end.detail.trim();
            if answer.is_empty() {
                return "no-done";
            }
            if answer.starts_with("остановлен")
                || answer.starts_with("ждёт человека")
                || answer.starts_with("делать нечего")
            {
                return "blocked";
            }
            return "chat-done";
        }
    }
    if has("run/direct") && !has("tool/call") {
        if let Some(end) = events.iter().rev().find(|event| event.kind == "run/end") {
            let answer = end.detail.trim();
            if answer.is_empty() {
                return "no-done";
            }
            if answer.starts_with("остановлен")
                || answer.starts_with("ждёт человека")
                || answer.starts_with("делать нечего")
            {
                return "blocked";
            }
            return "direct";
        }
    }
    let anchored = has("claim/anchored");
    if anchored {
        return "done";
    }
    // CLAIM-REPLAY-R1 (E-0126): перевранная цитата и отсутствие сверяемой
    // ссылки-цитаты — отдельные стадии приёмки (misquoted/unanchored);
    // claim/unverified остаётся для старых журналов (неб-DONE пути статуса).
    if has("claim/misquoted") {
        return "misquoted";
    }
    if has("claim/unanchored") {
        return "unanchored";
    }
    if has("claim/unverified") {
        return "unverified";
    }
    "done-без-опоры"
}

/// Единая точка гранта прогона: что не выдано задачей, то отказ, а не тихий вызов.
///
/// Это не допуск инструмента: допуск выводится из `registry.state.json` ниже. Грант может
/// только сузить набор, но не расширить его. Тестового флага, обходящего обе проверки, нет.
fn tool_authority(name: &str, granted: &[String]) -> Result<(), String> {
    if !granted.iter().any(|tool| tool == name) {
        return Err(format!(
            "S6_CLOSURE_BREACH: инструмент {name} не выдан в этом прогоне"
        ));
    }
    Ok(())
}

/// Состояние инструмента из производного реестра (R8/Q18).
///
/// `active` не хранится ни в `registry.jsonl`, ни здесь: файл — снимок состояния, который
/// `bin/registry_state.py` пересобирает из append-only событий. Неизвестное имя и битый JSON
/// дают `unreviewed`/пустое состояние, то есть отказ, а не «наверное, можно».
fn registry_state_for(name: &str) -> &'static str {
    static STATES: OnceLock<Vec<(String, String)>> = OnceLock::new();
    let states = STATES.get_or_init(|| {
        let value: serde_json::Value =
            serde_json::from_str(include_str!("../../lab/tools/registry.state.json"))
                .unwrap_or(serde_json::Value::Null);
        let mut out = Vec::new();
        if let Some(tools) = value.get("tools").and_then(serde_json::Value::as_object) {
            for (key, record) in tools {
                if let Some(state) = record.get("state").and_then(serde_json::Value::as_str) {
                    out.push((key.clone(), state.to_string()));
                }
            }
        }
        out
    });
    states
        .iter()
        .find(|(key, _)| key == name)
        .map(|(_, state)| state.as_str())
        .unwrap_or("unreviewed")
}

/// `net` — отдельный bridge path вне реестра инструментов: у него своя политика.
///
/// Отдельная функция от состояния нужна, чтобы предикат `active` проверялся
/// тестом на синтетическом состоянии, не подменяя production `registry.state.json`.
fn registry_allows_state(state: &str, name: &str) -> bool {
    name == "net" || state == "active"
}

fn registry_allows(name: &str) -> bool {
    registry_allows_state(registry_state_for(name), name)
}

/// Инструмент с проверкой выдачи и derived authority.
///
/// Зачем: набор инструментов — это полномочие, а не удобство. Прогону, который должен только
/// читать, незачем держать `write` и `seal` включёнными «на всякий случай»: модель может ими
/// воспользоваться, и тогда граница прогона определяется её настроением, а не объявлением.
/// В R8 все шесть legacy переведены в `quarantined`, `search` — в `rejected`, `head` остаётся
/// `candidate`; поэтому запуск каждого из них обязан вернуть `S13_TOOL_INACTIVE`.
fn run_tool_g(name: &str, arg: &str, granted: &[String]) -> Result<String, String> {
    tool_authority(name, granted)?;
    if !registry_allows(name) {
        return Err(format!(
            "S13_TOOL_INACTIVE: {name} в состоянии {}; допуска нет — причина: инструмент не active \
             в производном реестре (owner-подписанный admitted с test_only=false не выдан); \
             включить может владелец owner-церемонией (admitted read-only legacy: read/list/search); \
             альтернативы: read/list/search, если они active",
            registry_state_for(name)
        ));
    }
    match name {
        "seal" => tool_seal(arg),
        "netprobe" => tool_netprobe(arg),
        "net" => tool_net(arg),
        "search" => tool_search(arg),
        "list" => tool_list(arg),
        "read" => tool_read(arg),
        "write" => tool_write(arg),
        other => Err(format!("неизвестный инструмент: {other}")),
    }
}

/// Число словом → цифра. Нужно для опоры: в тексте «Пять разных механизмов»,
/// а агент отвечает «5». Без этого верный ответ получал unverified (найдено прогоном S20).
/// Число словом → цифра. Сравнение по длине и байтам, без match по строкам:
/// так функция остаётся верифицируемой (Kani упирался в to_lowercase, Verus — в match).
fn number_word(token: &str) -> Option<&'static str> {
    // Таблица: слово в нижнем регистре и цифра. Длина НЕ хранится: `word.len()` всегда
    // в байтах, и это единственная мера, по которой идёт сравнение. Хранимая длина в
    // символах давала None для всей кириллицы («три» — 3 символа, но 6 байт).
    const TABLE: &[(&str, &str)] = &[
        ("один", "1"), ("одна", "1"), ("одно", "1"),
        ("два", "2"), ("две", "2"),
        ("три", "3"),
        ("четыре", "4"),
        ("пять", "5"),
        ("шесть", "6"),
        ("семь", "7"),
        ("восемь", "8"),
        ("девять", "9"),
        ("десять", "10"),
        ("одиннадцать", "11"),
        ("двенадцать", "12"),
        ("тринадцать", "13"),
        ("четырнадцать", "14"),
        ("пятнадцать", "15"),
        ("двадцать", "20"),
        ("тридцать", "30"),
        ("сорок", "40"),
        ("пятьдесят", "50"),
        ("сто", "100"),
    ];
    let bytes = token.as_bytes();
    for (word, digit) in TABLE {
        let word_bytes = word.as_bytes();
        // Длина берётся из слова: она всегда в байтах, как и bytes.len().
        if bytes.len() != word_bytes.len() {
            continue;
        }
        // Сравнение точное, байт за байтом: to_ascii_lowercase не поддержан Verus,
        // а регистр уже приведён вызывающим кодом (normalize_token).
        if word_bytes.iter().zip(bytes.iter()).all(|(a, b)| a == b) {
            return Some(digit);
        }
    }
    None
}

/// Привести токен к сравнимому виду: число словом → цифра, иначе как есть.
fn normalize_token(token: &str) -> String {
    // number_word сравнивает байты точно (Verus не умеет to_ascii_lowercase),
    // поэтому регистр приводим здесь, до вызова.
    let lower = token.to_lowercase();
    match number_word(&lower) {
        Some(digit) => digit.to_string(),
        None => token.to_string(),
    }
}

/// Опора утверждения: минимальная механическая проверка «сказанное взялось из журнала».
///
/// Что это ловит: модель закончила работу, ничего не выполнив, или придумала путь/число, которого
/// инструменты не возвращали. Что это НЕ делает: не проверяет истинность утверждения — только то,
/// что в нём есть хотя бы один элемент, действительно пришедший из результата инструмента.
fn claim_anchor(final_text: &str, tool_results: &[String]) -> Option<String> {
    // Опора должна быть «именем», а не общим словом: иначе проверку удовлетворяет «реестр»
    // или «строка», которые есть в любом отчёте. Требуем цифру или разделитель пути/имени.
    let looks_specific = |token: &str| -> bool {
        // Число словом — конкретный токен, а не общее слово: «Пять» в тексте и «5» в ответе
        // это одна опора. Без этой ветки «Пять» отбрасывалось, и верный ответ получал
        // unverified (найдено прогоном S20).
        // number_word сравнивает байты точно, поэтому регистр приводим здесь.
        // Проверка идёт ДО отбрасывания: иначе «Три» с большой буквы отбрасывалось и
        // опора не срабатывала (60 % ложных отказов на классе number-word).
        if number_word(&token.to_lowercase()).is_some() {
            return true;
        }
        // Чистое число — конкретный токен независимо от длины: ответ «3» на вопрос
        // «сколько теорем» не должен отбрасываться порогом в три знака (60 % ложных
        // отказов на классе number-word, замер bin/oracle_run.py).
        if token.chars().all(|c| c.is_ascii_digit()) {
            return true;
        }
        // Порог 3, а не 4: имена файлов вида p01/p11 — три знака, и правильный ответ с ними
        token.chars().count() >= 3
            && (token.chars().any(|c| c.is_ascii_digit())
                || token.contains('/')
                || token.contains('.')
                || token.contains('_')
                || token.contains('-'))
    };
    let tokens = |text: &str| -> Vec<String> {
        let mut out = Vec::new();
        for part in text.split(|c: char| !(c.is_alphanumeric() || c == '/' || c == '.' || c == '_' || c == '-')) {
            if !looks_specific(part) {
                continue;
            }
            out.push(part.to_string());
            // «p01.md» и «p01» — одно и то же имя файла: иначе ответ «p01» не находит
            // опору в результате чтения, где имя записано с расширением (замер: задача 5).
            if let Some((stem, _)) = part.split_once('.') {
                if looks_specific(stem) {
                    out.push(stem.to_string());
                }
            }
        }
        out
    };
    // Опора ищется во ВСЕХ результатах прогона, а не только в последнем.
    // Замер на 199 случаях (bin/oracle_run.py): поиск только в последнем давал 77 % ложных
    // отказов, когда агент читал несколько файлов и отвечал по первому. Результат инструмента —
    // свидетельство независимо от того, когда он получен; «памятью» его делает не время, а
    // отсутствие в журнале. Всё, что здесь, — из журнала.
    if tool_results.is_empty() {
        return None;
    }
    let haystack: Vec<String> = tool_results.iter().flat_map(|text| tokens(text)).collect();
    let haystack_norm: Vec<String> = haystack.iter().map(|t| normalize_token(t)).collect();
    for token in tokens(final_text) {
        let normalized = normalize_token(&token);
        if haystack.contains(&token) || haystack_norm.contains(&normalized) {
            return Some(token);
        }
    }
    // Ответ часто уточняет имя: «docs/ADR-0052-flail-is-diagnostic.md», тогда как в результате
    // было «ADR-0052». Требуем, чтобы имя из результата целиком входило в имя из ответа и было
    // не короче четырёх знаков, — это не ослабляет опору, а сверяет её по вхождению (F-0037).
    for token in tokens(final_text) {
        // Вхождение проверяется в ОБЕ стороны: «ADR-0001» в ответе и «ADR-0001-test.md» в
        // результате — одно и то же имя файла. Односторонняя проверка давала 50 % ложных
        // отказов на классе direct (замер bin/oracle_run.py).
        let contained = haystack.iter().any(|candidate| {
            candidate.chars().count() >= 4
                && (token.contains(candidate.as_str()) || candidate.contains(token.as_str()))
        });
        if contained {
            // Возвращаем токен ИЗ ОТВЕТА: опора живёт в ответе, а не в результате.
            return Some(token);
        }
    }
    // Третий канал: ссылка «файл:строка» в ответе. Модель часто называет источник путём, а не
    // повтором предмета вопроса («test — /mnt/CLAIMS.md:222»). Считаем опорой саму ссылку, если
    // такая строка есть в результатах: это то, что делает человек — смотрит туда, куда сослались
    // (F-0068).
    referenced_anchor(final_text, tool_results)
}

/// Ссылка «путь:строка» из ответа, подтверждённая результатом инструмента.
fn referenced_anchor(final_text: &str, tool_results: &[String]) -> Option<String> {
    for part in final_text.split_whitespace() {
        let cleaned = part.trim_matches(|c: char| !(c.is_alphanumeric() || "/._:-".contains(c)));
        let Some((path, line)) = cleaned.rsplit_once(':') else { continue };
        if path.len() < 3 || line.is_empty() || !line.chars().all(|c| c.is_ascii_digit()) {
            continue;
        }
        let name = path.rsplit('/').next().unwrap_or(path);
        if name.len() < 3 {
            continue;
        }
        let confirmed = tool_results.iter().any(|result| {
            result.contains(path) || (result.contains(name) && result.contains(&format!(":{line}")))
        });
        if confirmed {
            return Some(cleaned.to_string());
        }
    }
    None
}

/// Вердикт опоры финального ответа (SCAN-COVERAGE-R1, E-0120).
///
/// Отрицательный результат обрезанного скана («найдено 0» + S15_SCAN_PARTIAL)
/// не свидетельство об дереве, а о просмотренном подмножестве — опорой он быть
/// не может. Правило без ложных даунгрейдов: сначала опора ищется в чистых
/// результатах (S15-результаты исключены из пула); любой чистый якорь даёт
/// «anchored» как раньше. Если чистой опоры нет, а с S15-результатами она была —
/// опора существует ТОЛЬКО в обрезанном скане: вердикт «partial-scan» (в журнале
/// claim/partial-scan, статус «partial-scan», приёмка с require_status done
/// честно проваливается). Нет ни той, ни другой — «unverified».
fn claim_verdict(final_text: &str, tool_results: &[String]) -> (Option<String>, bool) {
    let solid: Vec<String> = tool_results
        .iter()
        .filter(|result| !result.contains("S15_SCAN_PARTIAL"))
        .cloned()
        .collect();
    if let Some(found) = claim_anchor(final_text, &solid) {
        return (Some(found), false);
    }
    let partial = claim_anchor(final_text, tool_results).is_some();
    (None, partial)
}

/// Цитата-тройка из DONE: путь, строка, точная подстрока (CLAIM-REPLAY-R1, E-0126).
#[derive(Debug, Clone, PartialEq, Eq)]
struct Citation {
    path: String,
    line: usize,
    quote: String,
}

/// Кавычки-ёлочки «…» в строке ответа: содержимое пар, незакрытая — не цитата.
fn guillemet_quotes(line: &str) -> Vec<&str> {
    let mut out = Vec::new();
    let mut start: Option<usize> = None;
    for (index, ch) in line.char_indices() {
        if ch == '«' {
            if start.is_none() {
                start = Some(index);
            }
        } else if ch == '»' {
            if let Some(begin) = start.take() {
                out.push(&line[begin + '«'.len_utf8()..index]);
            }
        }
    }
    out
}

/// Кандидаты цитат из ответа: ссылка «путь:строка» И цитата «…» в той же строке ответа.
///
/// Ссылка разбирается как в referenced_anchor (очистка края, путь ≥ 3, строка — цифры),
/// цитата — содержимое кавычек-ёлок в той же строке. Путь без строки и строка без
/// цитаты кандидатом не являются: опора без адресуемой подстроки не сверяется.
fn parse_citations(final_text: &str) -> Vec<Citation> {
    let mut out = Vec::new();
    for line in final_text.lines() {
        let quotes: Vec<String> = guillemet_quotes(line)
            .into_iter()
            .map(|quote| quote.trim().to_string())
            .filter(|quote| quote.chars().count() >= 3)
            .collect();
        if quotes.is_empty() {
            continue;
        }
        for part in line.split_whitespace() {
            let cleaned = part.trim_matches(|c: char| !(c.is_alphanumeric() || "/._:-".contains(c)));
            let Some((path, line_no)) = cleaned.rsplit_once(':') else { continue };
            if path.len() < 3 || line_no.is_empty() || !line_no.chars().all(|c| c.is_ascii_digit()) {
                continue;
            }
            let name = path.rsplit('/').next().unwrap_or(path);
            if name.len() < 3 {
                continue;
            }
            let Ok(number) = line_no.parse::<usize>() else { continue };
            if number == 0 {
                continue;
            }
            for quote in &quotes {
                out.push(Citation {
                    path: path.to_string(),
                    line: number,
                    quote: quote.clone(),
                });
            }
        }
    }
    out
}

/// Canonical room-relative path for citation matching (T-257/E-0198).
/// `/mnt/a/report.md` and `a/report.md` normalize to the same room path;
/// non-/mnt absolute paths keep their leading `/`; `..` is resolved lexically.
fn normalize_citation_path(raw: &str) -> String {
    let s = raw.trim().replace('\\', "/");
    let (body, absolute) = if s == "/mnt" {
        ("", false)
    } else if s.starts_with("/mnt/") {
        (&s[5..], false)
    } else {
        (s.as_str(), s.starts_with('/'))
    };
    let mut parts: Vec<&str> = Vec::new();
    for part in body.split('/') {
        match part {
            "" | "." => {}
            ".." => {
                if let Some(last) = parts.last() {
                    if *last != ".." {
                        parts.pop();
                    } else if !absolute {
                        parts.push("..");
                    }
                } else if !absolute {
                    parts.push("..");
                }
            }
            other => parts.push(other),
        }
    }
    let joined = parts.join("/");
    if absolute { format!("/{joined}") } else { joined }
}

fn citation_path_name(path: &str) -> &str {
    path.rsplit('/').next().unwrap_or(path)
}

fn citation_path_dir(path: &str) -> &str {
    path.rsplit_once('/').map(|(dir, _)| dir).unwrap_or("")
}

/// Exact full normalized path when the citation has a directory or explicit
/// extension; bare basename/stem (p01↔p01.md) only as a unique abbreviation.
fn citation_path_matches(cited_norm: &str, canonical: &str) -> bool {
    if cited_norm.is_empty() || canonical.is_empty() {
        return false;
    }
    let cited_dir = citation_path_dir(cited_norm);
    let canonical_dir = citation_path_dir(canonical);
    if !cited_dir.is_empty() && cited_dir != canonical_dir {
        return false;
    }
    let cited_name = citation_path_name(cited_norm);
    let canonical_name = citation_path_name(canonical);
    if cited_name.contains('.') {
        return cited_name == canonical_name;
    }
    let cited_stem = cited_name.split('.').next().unwrap_or(cited_name);
    let canonical_stem = canonical_name.split('.').next().unwrap_or(canonical_name);
    !cited_stem.is_empty() && cited_stem == canonical_stem
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct CitationSource {
    canonical: String,
    result: String,
    search_path: Option<String>,
}

#[derive(Debug, Clone)]
struct CitationCheck {
    citation: Citation,
    outcome: CiteOutcome,
}

/// Canonical sources from operation results/normalized calls. Read has no path
/// in its result text: its canonical path is the normalized call argument.
/// Search lines carry their own path; both are normalized under the room root.
fn citation_sources(pairs: &[(String, String)]) -> Vec<CitationSource> {
    let mut out = Vec::new();
    for (call, result) in pairs {
        if let Some(arg) = call.strip_prefix("read ") {
            let trimmed = arg.trim().rsplit_once(' ').map_or(arg.trim(), |(left, right)| {
                if !right.is_empty() && right.chars().all(|c| c.is_ascii_digit()) {
                    left.trim()
                } else {
                    arg.trim()
                }
            });
            let canonical = normalize_citation_path(trimmed);
            if !canonical.is_empty() {
                out.push(CitationSource { canonical, result: result.clone(), search_path: None });
            }
            continue;
        }
        if call.starts_with("search ") {
            for line in result.lines() {
                let Some((head, _text)) = line.split_once(": ") else { continue };
                let Some((path, _number)) = head.rsplit_once(':') else { continue };
                let canonical = normalize_citation_path(path);
                if !canonical.is_empty() {
                    out.push(CitationSource {
                        canonical, result: result.clone(), search_path: Some(path.to_string()),
                    });
                }
            }
        }
    }
    out
}

fn citation_source_line_text<'a>(source: &'a CitationSource, line: usize) -> Option<&'a str> {
    if source.search_path.is_some() {
        for item in source.result.lines() {
            let Some((head, text)) = item.split_once(": ") else { continue };
            let Some((path, number)) = head.rsplit_once(':') else { continue };
            if number == line.to_string()
                && normalize_citation_path(path) == source.canonical
            {
                return Some(text);
            }
        }
        return None;
    }
    let prefix = format!("{line}: ");
    source.result.lines().find_map(|item| item.strip_prefix(&prefix))
}

fn citation_quote_elsewhere(
    citation: &Citation,
    sources: &[CitationSource],
    skip_canonical: Option<&str>,
) -> bool {
    sources.iter().any(|source| {
        if skip_canonical.is_some_and(|canonical| canonical == source.canonical) {
            return false;
        }
        citation_source_line_text(source, citation.line)
            .is_some_and(|text| text.contains(citation.quote.as_str()))
    })
}

fn evaluate_citation(citation: &Citation, sources: &[CitationSource]) -> CiteOutcome {
    let cited_norm = normalize_citation_path(&citation.path);
    let mut matched: Vec<String> = sources
        .iter()
        .filter(|source| citation_path_matches(&cited_norm, &source.canonical))
        .map(|source| source.canonical.clone())
        .collect();
    matched.sort();
    matched.dedup();

    if matched.len() > 1 {
        return CiteOutcome::Ambiguous(format!(
            "{}:{}: несколько canonical источников: {}",
            citation.path, citation.line, matched.join(", ")
        ));
    }
    if let Some(canonical) = matched.first() {
        let relevant: Vec<&CitationSource> = sources
            .iter()
            .filter(|source| source.canonical == *canonical)
            .collect();
        let mut clean = false;
        let mut partial = false;
        for source in &relevant {
            if citation_source_line_text(source, citation.line)
                .is_some_and(|text| text.contains(citation.quote.as_str()))
            {
                if source.result.contains("S15_SCAN_PARTIAL") {
                    partial = true;
                } else {
                    clean = true;
                }
            }
        }
        if clean {
            return CiteOutcome::Verified {
                detail: format!("{}:{}:{}", canonical, citation.line, citation.quote),
                partial: false,
            };
        }
        if partial {
            return CiteOutcome::Verified {
                detail: format!("{}:{}:{}", canonical, citation.line, citation.quote),
                partial: true,
            };
        }
        if citation_quote_elsewhere(citation, sources, Some(canonical.as_str())) {
            return CiteOutcome::WrongSource(format!(
                "{}:{}: цитата относится к другому canonical источнику",
                citation.path, citation.line
            ));
        }
        return CiteOutcome::Misquoted(format!(
            "{}:{}: цитата «{}» не сверяется по журналу",
            canonical, citation.line, citation.quote
        ));
    }

    // No canonical path match. If a same-stem source holds this exact quote at
    // this line, it is an explicit wrong-source conflict; otherwise unanchored.
    let cited_name = citation_path_name(&cited_norm);
    let cited_stem = cited_name.split('.').next().unwrap_or(cited_name);
    let same_stem_source = !cited_stem.is_empty()
        && sources.iter().any(|source| {
            let name = citation_path_name(&source.canonical);
            let stem = name.split('.').next().unwrap_or(name);
            stem == cited_stem
        });
    if same_stem_source && citation_quote_elsewhere(citation, sources, None) {
        return CiteOutcome::WrongSource(format!(
            "{}:{}: путь не совпадает с canonical источником",
            citation.path, citation.line
        ));
    }
    CiteOutcome::Unanchored(format!(
        "{}:{}: источник не читался или не найден",
        citation.path, citation.line
    ))
}

/// One outcome per citation, in answer order. No first-match shortcut.
fn claim_citations(final_text: &str, pairs: &[(String, String)]) -> Vec<CitationCheck> {
    let candidates = parse_citations(final_text);
    if candidates.is_empty() {
        return Vec::new();
    }
    let sources = citation_sources(pairs);
    candidates
        .into_iter()
        .map(|citation| {
            let outcome = evaluate_citation(&citation, &sources);
            CitationCheck { citation, outcome }
        })
        .collect()
}

/// Исход цитатной сверки по журналу.
#[derive(Debug, Clone, PartialEq, Eq)]
enum CiteOutcome {
    /// Цитата сверена; partial — только в обрезанном скане (S15), не опора.
    Verified { detail: String, partial: bool },
    /// Цитата есть, подстроки в строке журнала нет (или строки нет).
    Misquoted(String),
    /// Ни один canonical источник не соответствует ссылке.
    Unanchored(String),
    /// Несколько canonical источников подходят под сокращённую ссылку.
    Ambiguous(String),
    /// Явный путь/расширение конфликтует с canonical источником.
    WrongSource(String),
}

/// Legacy single-result wrapper (kept for old callers/tests). Returns Verified
/// only when every citation is verified; mixed true+unanchored is None, and
/// misquoted/ambiguous/wrong-source remain visible as Some(non-Verified).
fn claim_citation(final_text: &str, pairs: &[(String, String)]) -> Option<CiteOutcome> {
    let checks = claim_citations(final_text, pairs);
    if checks.is_empty() {
        return None;
    }
    let all_verified = checks
        .iter()
        .all(|check| matches!(check.outcome, CiteOutcome::Verified { .. }));
    if all_verified {
        let mut detail = Vec::new();
        let mut partial = false;
        for check in &checks {
            if let CiteOutcome::Verified { detail: d, partial: p } = &check.outcome {
                detail.push(d.clone());
                partial |= *p;
            }
        }
        return Some(CiteOutcome::Verified { detail: detail.join("; "), partial });
    }
    checks.iter().find_map(|check| match &check.outcome {
        CiteOutcome::Verified { .. } | CiteOutcome::Unanchored(_) => None,
        other => Some(other.clone()),
    })
}

/// Вердикт опоры DONE (CLAIM-REPLAY-R1, E-0126; T-257/E-0198): цитата-тройка,
/// не токен. DONE возможен только когда ВСЕ найденные ссылки дали clean Verified;
/// partial S15 и любой unanchored/misquoted/ambiguous/wrong_source блокируют done.
#[derive(Debug)]
enum DoneSupport {
    Anchored(String),
    PartialScan,
    Misquoted(String),
    Unanchored,
}

fn done_verdict(
    final_text: &str,
    pairs: &[(String, String)],
    tool_results: &[String],
) -> DoneSupport {
    let checks = claim_citations(final_text, pairs);
    if !checks.is_empty() {
        let mut details = Vec::new();
        let mut any_partial = false;
        let mut any_unanchored = false;
        let mut blocking: Option<DoneSupport> = None;
        for check in &checks {
            match &check.outcome {
                CiteOutcome::Verified { detail, partial } => {
                    details.push(detail.clone());
                    any_partial |= *partial;
                }
                CiteOutcome::Ambiguous(message)
                | CiteOutcome::WrongSource(message)
                | CiteOutcome::Misquoted(message) => {
                    if blocking.is_none() {
                        blocking = Some(DoneSupport::Misquoted(message.clone()));
                    }
                }
                CiteOutcome::Unanchored(_) => any_unanchored = true,
            }
        }
        if let Some(blocking) = blocking {
            return blocking;
        }
        if any_unanchored {
            return DoneSupport::Unanchored;
        }
        if any_partial {
            return DoneSupport::PartialScan;
        }
        return DoneSupport::Anchored(details.join("; "));
    }
    let (_, partial_only) = claim_verdict(final_text, tool_results);
    if partial_only {
        return DoneSupport::PartialScan;
    }
    DoneSupport::Unanchored
}

/// Проверка порядка событий — чистая функция, чтобы её можно было проверить тестом.
pub fn verify_order(events: &[Event]) -> Vec<String> {
    let mut problems = Vec::new();
    let Some(first) = events.first() else {
        return vec!["событий нет".to_string()];
    };
    if first.kind != "run/start" {
        problems.push(format!("первое событие {}, а не run/start", first.kind));
    }
    let Some(last) = events.last() else {
        return problems;
    };
    if last.kind != "run/end" {
        problems.push(format!("последнее событие {}, а не run/end", last.kind));
    }

    #[derive(PartialEq)]
    enum Phase { Idle, WaitingResult, WaitingStep }
    let mut phase = Phase::Idle;
    let mut ended = false;
    let mut calls = 0usize;
    let mut steps = 0usize;
    for event in events {
        if ended {
            problems.push(format!("событие {} после run/end", event.kind));
        }
        match event.kind {
            "run/end" => {
                if ended {
                    problems.push("повторный run/end".to_string());
                } else {
                    ended = true;
                }
            }
            "tool/call" => {
                calls += 1;
                if phase == Phase::WaitingResult {
                    problems.push("tool/call без result предшествующего вызова".to_string());
                } else if phase == Phase::WaitingStep {
                    problems.push("tool/call без завершающего step предшествующего вызова".to_string());
                } else {
                    phase = Phase::WaitingResult;
                }
            }
            "tool/result" => {
                if phase != Phase::WaitingResult {
                    problems.push("tool/result без предшествующего tool/call".to_string());
                } else {
                    phase = Phase::WaitingStep;
                }
            }
            "step" => {
                steps += 1;
                if phase == Phase::WaitingResult {
                    problems.push("step до tool/result".to_string());
                } else if phase != Phase::WaitingStep {
                    problems.push("step без предшествующего tool/result".to_string());
                } else {
                    phase = Phase::Idle;
                }
            }
            _ => {}
        }
    }
    match phase {
        Phase::WaitingResult => problems.push("tool/call без tool/result".to_string()),
        Phase::WaitingStep => problems.push("tool/call без завершающего step".to_string()),
        Phase::Idle => {}
    }
    if steps != calls {
        problems.push(format!("шагов {steps}, вызовов {calls}"));
    }
    problems
}

/// Прогон цикла в журнал по пути `journal_path`.
pub fn run(
    journal_path: &Path,
    method_path: &Path,
    link: &mut dyn ModelLink,
) -> std::io::Result<Outcome> {
    let task = format!("запечатать {}", method_path.display());
    run_task(journal_path, &task, link)
}

/// Прогон с произвольной задачей: нужен, когда задача не «запечатать файл», а, например,
/// «найти строку в каталоге». Задача — параметр, а не зашитая строка.
pub fn run_task(
    journal_path: &Path,
    task: &str,
    link: &mut dyn ModelLink,
) -> std::io::Result<Outcome> {
    // Legacy-путь локальной диагностики намеренно перечисляет весь известный набор.
    // Bridge-путь сюда не заходит и обязан передать прочитанную выдачу явно.
    let granted = KNOWN_TOOLS.iter().map(|name| name.to_string()).collect();
    run_task_with_budget(journal_path, task, link, Budget::default(), granted)
}

/// То же, но с явным бюджетом и явной выдачей. Пустой набор — deny-all;
/// неявного «разрешено всё» в API прогона больше нет.
pub fn run_task_with_budget(
    journal_path: &Path,
    task: &str,
    link: &mut dyn ModelLink,
    budget: Budget,
    granted: Vec<String>,
) -> std::io::Result<Outcome> {
    run_task_from(journal_path, task, link, budget, None, false, granted)
}

/// Прогон с долговечным журналом: каждый шаг сбрасывается на диск.
///
/// Зачем отдельная функция: только так прогон на диске переживает обрыв питания, и только тогда
/// продолжение имеет что читать. Плата — sync на каждый шаг.
pub fn run_task_durable(
    journal_path: &Path,
    task: &str,
    link: &mut dyn ModelLink,
    budget: Budget,
    granted: Vec<String>,
) -> std::io::Result<Outcome> {
    run_task_from(journal_path, task, link, budget, None, true, granted)
}

/// Продолжить прогон, оборванный падением, с того места, где он остановился.
///
/// Что берётся из журнала: задача, число шагов и вызовов, расход, история для подсказки.
/// Оборванный хвост отрезается: новые записи после него не читались бы вообще, а валидных байт в
/// нём нет по определению. Факт отрезания записывается в журнал, чтобы это не было тихой правкой.
#[allow(clippy::disallowed_methods, clippy::disallowed_types)] // починка оборванного журнала: усечение хвоста — ядро журнала, не инструмент
pub fn run_task_resume(
    journal_path: &Path,
    link: &mut dyn ModelLink,
    budget: Budget,
    granted: Vec<String>,
) -> std::io::Result<Outcome> {
    let state = resume_state(journal_path).map_err(std::io::Error::other)?;
    if state.closed {
        return Err(std::io::Error::other("прогон уже закрыт коммитом: продолжать нечего"));
    }
    if state.torn > 0 {
        let length = std::fs::metadata(journal_path)?.len() - state.torn as u64;
        let file = std::fs::OpenOptions::new().write(true).open(journal_path)?;
        file.set_len(length)?;
        file.sync_all()?;
    }
    let task = if state.task.is_empty() {
        "продолжение без задачи: в журнале нет run/start".to_string()
    } else {
        // Recovery note — приём из разбора dsh-superagent (docs/003): после обрыва нельзя
        // повторять внешние действия вслепую. Модель видит это в подсказке, а не только на хосте.
        format!(
            "{}\n\nПродолжение после обрыва. Сначала проверь, что уже сделано (файлы каталога, \
             история работы, результаты выше), и не повторяй действий, которые уже выполнены \
             или выполнены частично.",
            state.task
        )
    };
    run_task_from(journal_path, &task, link, budget, Some(state), true, granted)
}

#[allow(clippy::disallowed_methods, clippy::disallowed_types)] // конфиг хостового прогона (HS_HOST_RUN/HS_HOST_SESSION) — адрес свидетельства, не ресурс
fn run_task_from(
    journal_path: &Path,
    task: &str,
    link: &mut dyn ModelLink,
    budget: Budget,
    start: Option<Resumed>,
    durable: bool,
    granted: Vec<String>,
) -> std::io::Result<Outcome> {
    let mut journal = Journal::open(journal_path)?;
    let mut events: Vec<Event> = Vec::new();
    let mut steps = start.as_ref().map(|state| state.steps).unwrap_or(0);
    // Петля по информации: тот же вызов + тот же результат (C-0223: 84% против 15%).
    let mut loop_seen: std::collections::HashMap<String, String> = std::collections::HashMap::new();
    let mut loop_hits: usize = 0;
    // Застой: результат не принёс ни одного нового слова. Точный детектор повтора молчит там,
    // где модель перебирает формулировки, а шаги тратятся (A-0017).
    let mut seen_results: std::collections::HashSet<u64> = std::collections::HashSet::new();
    let mut stall_hits: usize = 0;
    const STALL_STOP: usize = 3;
    const LOOP_STOP: usize = 3;
    let mut calls = start.as_ref().map(|state| state.calls).unwrap_or(0);
    let mut attempts = 0usize;
    let mut spent: f64 = start.as_ref().map(|state| state.spent).unwrap_or(0.0);
    // Был ли хоть один ответ модели без данных о расходе.
    let mut cost_unknown = false;
    let mut anchor: Option<String> = None;
    let started = std::time::Instant::now();
    let mut status: &'static str = "no-done";
    let mut stop_reason: Option<&'static str> = None;

    let opening = match &start {
        Some(state) => format!(
            "task: {task} (продолжение: шагов {}, вызовов {}, потрачено {:.8}, отрезано хвоста {} байт)",
            state.steps, state.calls, state.spent, state.torn
        ),
        None => format!("task: {task}"),
    };
    record(&mut journal, &mut events, "run/start", opening)?;
    // История шагов. Зачем: пока в подсказке был только последний результат, модель теряла и
    // задачу, и то, что уже прочитала: в живом прогоне она дошла до конца файла и вместо ответа
    // снова начала перечислять каталог (7 прогонов подряд, F-0026). Бюджет подсказки ограничен:
    // по строке на шаг и один последний результат целиком.
    let mut history: Vec<String> = start
        .as_ref()
        .map(|state| state.history.clone())
        .unwrap_or_default();
    let mut last: Option<String> = start.as_ref().and_then(|state| state.last.clone());
    let prior_results: Vec<String> = start
        .as_ref()
        .map(|state| state.results.clone())
        .unwrap_or_default();
    // CLAIM-REPLAY-R1 (E-0126): пары «вызов-результат» до обрыва — сверка цитаты
    // по журналу наследует корреляцию продолжения, а не только текущий сегмент.
    let prior_pairs: Vec<(String, String)> = start
        .as_ref()
        .map(|state| state.pairs.clone())
        .unwrap_or_default();
    let mut prompt = compose_prompt(task, &history, last.as_deref());
    let host_run = std::env::var("HS_HOST_RUN").ok();
    let host_session = std::env::var("HS_HOST_SESSION").ok();
    // D-47/task-25: canonical metrics (usage/кэш/контекст/скорость) — только из ответа
    // провайдера; неизвестное остаётся null, не 0. context_window — из env HS_CONTEXT_WINDOW.
    let context_window: Option<u64> = std::env::var("HS_CONTEXT_WINDOW")
        .ok()
        .and_then(|value| value.trim().parse::<u64>().ok())
        .filter(|value| *value > 0);
    let mut last_metrics: Option<crate::model::CallMetrics>;

    // T37.1 (E-037 herness / lab E-009/E-008): короткий путь простого чата — ровно один
    // LLM-вызов, без инструментов. Включается только критерием chat=true (env HS_CHAT=1);
    // обычный tool-loop не меняется.
    if std::env::var("HS_CHAT").ok().as_deref() == Some("1") {
        record(&mut journal, &mut events, "run/chat",
               "chat: 1 LLM-вызов без инструментов".to_string())?;
        // D-68: обычный разговор. Системный chat-промпт задаёт естественный ответ;
        // задача уходит как есть, без DONE/claim-рамки.
        let chat_task = task.to_string();
        let call_started = std::time::Instant::now();
        let reply = link.complete(&chat_task);
        let call_wall_ms = call_started.elapsed().as_millis() as u64;
        let call_usage = link.last_usage();
        match &call_usage {
            Some(usage) => match usage.allowance {
                Some(money) if money.is_finite() && money >= 0.0 => spent += money,
                _ => cost_unknown = true,
            },
            None => cost_unknown = true,
        }
        last_metrics = Some(crate::model::CallMetrics::from_usage(
            call_usage.as_ref(),
            link.last_model(),
            Some(call_wall_ms),
            context_window,
        ));
        let metrics_json = last_metrics
            .as_ref()
            .map(|metrics| metrics.to_json().to_string())
            .unwrap_or_else(|| "null".to_string());
        record(&mut journal, &mut events, "usage",
               format!("{{\"step\":0,\"spent\":{spent:.8},\"metrics\":{metrics_json}}}"))?;
        if spent > budget.allowance {
            record(&mut journal, &mut events, "step/error",
                   format!("бюджет денег исчерпан: {spent:.8} > {:.8}", budget.allowance))?;
            record(&mut journal, &mut events, "run/end", "остановлен бюджетом".to_string())?;
        } else {
            match reply {
                Reply::Text(text) => {
                    let preview = text
                        .lines()
                        .map(str::trim)
                        .find(|line| !line.is_empty())
                        .unwrap_or_default();
                    record(
                        &mut journal,
                        &mut events,
                        "model/reply",
                        format!(
                            "{} байт, начало: {}",
                            text.len(),
                            preview.chars().take(40).collect::<String>()
                        ),
                    )?;
                    let trimmed = text.trim();
                    let natural = trimmed
                        .strip_prefix("DONE ")
                        .or_else(|| trimmed.strip_prefix("DONE:"))
                        .map(str::trim)
                        .unwrap_or(trimmed);
                    let not_chat = trimmed.starts_with("TOOL ")
                        || trimmed.starts_with("BLOCKED")
                        || trimmed.starts_with("run/blocked");
                    if natural.is_empty() || not_chat {
                        record(&mut journal, &mut events, "step/error",
                               "chat: модель не дала обычного ответа (TOOL/BLOCKED/пусто)".to_string())?;
                        status = "chat-invalid";
                        record(&mut journal, &mut events, "run/end",
                               "остановлен: чат-режим без обычного ответа".to_string())?;
                    } else {
                        if cost_unknown {
                            record(
                                &mut journal,
                                &mut events,
                                "step/error",
                                "провайдер не сообщил расход: бюджет проверить нельзя".to_string(),
                            )?;
                        }
                        record(&mut journal, &mut events, "run/end", natural.to_string())?;
                    }
                }
                Reply::End => {
                    record(&mut journal, &mut events, "step/error",
                           "chat: провайдер не дал ответа".to_string())?;
                    status = "chat-invalid";
                    record(&mut journal, &mut events, "run/end",
                           "остановлен: чат-режим без ответа".to_string())?;
                }
                Reply::Error(error) => {
                    record(&mut journal, &mut events, "step/error",
                           format!("chat: {error}"))?;
                    status = "chat-invalid";
                    record(&mut journal, &mut events, "run/end",
                           "остановлен: чат-режим (ошибка модели)".to_string())?;
                }
                Reply::Truncated(reason) => {
                    record(&mut journal, &mut events, "step/error",
                           format!("chat: {reason}"))?;
                    status = "chat-invalid";
                    record(&mut journal, &mut events, "run/end",
                           "остановлен: чат-режим (ответ обрезан)".to_string())?;
                }
            }
        }
        // Короткий путь закрыт: обычный tool-loop в этом прогоне не исполняется.
        attempts = budget.steps.max(1);
    }

    while attempts < budget.steps && steps < budget.steps {
        if started.elapsed().as_secs_f64() > budget.seconds {
            record(&mut journal, &mut events, "step/error",
                   format!("бюджет времени исчерпан: {:.0} с", budget.seconds))?;
            status = "budget-time";
            break;
        }
        attempts += 1;
        if let Err(refusal) = crate::egress::guard_prompt(&prompt) {
            record(&mut journal, &mut events, "run/blocked", refusal.safe_detail())?;
            status = "blocked";
            record(&mut journal, &mut events, "run/end", "ждёт человека".to_string())?;
            break;
        }
        let call_started = std::time::Instant::now();
        let reply = link.complete(&prompt);
        let call_wall_ms = call_started.elapsed().as_millis() as u64;
        let call_usage = link.last_usage();
        // Неизвестный расход не считается нулевым: флаг переживёт шаг и даст статус
        // `unknown-cost` вместо `done` (план этап 1.5).
        match &call_usage {
            Some(usage) => match usage.allowance {
                Some(money) if money.is_finite() && money >= 0.0 => spent += money,
                _ => cost_unknown = true,
            },
            None => cost_unknown = true,
        }
        // D-47/task-25: canonical metrics этого вызова (usage/cache/context/скорость).
        last_metrics = Some(crate::model::CallMetrics::from_usage(
            call_usage.as_ref(),
            link.last_model(),
            Some(call_wall_ms),
            context_window,
        ));
        let reply = match reply {
            Reply::Text(text) => text,
            Reply::End => {
                record(&mut journal, &mut events, "step/error",
                       "провайдер не дал ответа".to_string())?;
                stop_reason = Some("provider-empty");
                break;
            }
            Reply::Error(error) => {
                record(&mut journal, &mut events, "step/error", error.clone())?;
                status = "model-error";
                stop_reason = Some("model-error");
                break;
            }
            Reply::Truncated(reason) => {
                record(&mut journal, &mut events, "step/error", reason.clone())?;
                status = "truncated";
                stop_reason = Some("truncated");
                break;
            }
        };
        // Сырой ответ в журнал не кладём: кладём длину и начало — этого хватает, чтобы отличить
        // пустой ответ от содержательного, и не хватает, чтобы утечь секретом.
        let preview = reply
            .lines()
            .map(str::trim)
            .find(|line| !line.is_empty())
            .unwrap_or_default();
        record(
            &mut journal,
            &mut events,
            "model/reply",
            format!(
                "{} байт, начало: {}",
                reply.len(),
                preview.chars().take(40).collect::<String>()
            ),
        )?;

        // D-69/D-74: обычный текст — финальный ответ для человека и до, и после инструментов.
        // После tool/call приёмка по-прежнему требует claim/anchored (run/direct без
        // инструментов — валидный direct); это лишь останавливает бессмысленные повторы
        // bad-step, когда модель ответила текстом вместо DONE.
        if !reply.trim_start().starts_with("TOOL ")
            && !reply.trim_start().starts_with("BLOCKED")
            && (!events.iter().any(|event| event.kind == "tool/call")
                || std::env::var("HS_DIRECT_PLAIN").ok().as_deref() == Some("1"))
        {
            let no_tools = !events.iter().any(|event| event.kind == "tool/call");
            let trimmed = reply.trim();
            let answer = trimmed
                .strip_prefix("DONE ")
                .or_else(|| trimmed.strip_prefix("DONE:"))
                .map(str::trim)
                .unwrap_or(trimmed);
            if !answer.is_empty() {
                if no_tools {
                    record(&mut journal, &mut events, "run/direct",
                           "прямой ответ: инструменты не вызывались".to_string())?;
                    let metrics_json = last_metrics
                        .as_ref()
                        .map(|metrics| metrics.to_json().to_string())
                        .unwrap_or_else(|| "null".to_string());
                    record(&mut journal, &mut events, "usage",
                           format!("{{\"step\":0,\"spent\":{spent:.8},\"metrics\":{metrics_json}}}"))?;
                }
                if cost_unknown {
                    record(&mut journal, &mut events, "step/error",
                           "провайдер не сообщил расход: бюджет проверить нельзя".to_string())?;
                }
                record(&mut journal, &mut events, "run/end", answer.to_string())?;
                break;
            }
        }

        let step = match parse_step(&reply) {
            Ok(step) => step,
            Err(error) => {
                record(&mut journal, &mut events, "step/error", error.clone())?;
                status = "bad-step";
                last = Some(format!(
                    "{error}. Ответь одной строкой: TOOL <имя> <аргумент>, DONE <итог> или BLOCKED <почему>."
                ));
                prompt = compose_prompt(task, &history, last.as_deref());
                continue;
            }
        };

        match step {
            Step::Tool { name, arg } => {
                steps += 1;
                record(&mut journal, &mut events, "tool/call", format!("{name} {arg}"))?;
                let result = run_tool_g(&name, &arg, &granted);
                calls += 1;
                let mut egress_block: Option<crate::egress::EgressRefusal> = None;
                match result {
                    Ok(text) => {
                        let class = crate::egress::classify_tool_output(&name, &arg, &text);
                        if let Some(refusal) = crate::egress::refusal_for_class(class) {
                            // T-403/F-04: never put secret/confidential bytes into
                            // tool/result, history, last, or the next model prompt.
                            record(&mut journal, &mut events, "tool/result",
                                   format!("err {}", refusal.safe_detail()))?;
                            history.push(format!(
                                "[data_class={}] {name} {arg} → отказано: {}",
                                class.label(), refusal.code
                            ));
                            last = Some(format!(
                                "[data_class={}] {}", class.label(), refusal.safe_detail()
                            ));
                            egress_block = Some(refusal);
                        } else {
                            record(&mut journal, &mut events, "tool/result", format!("ok {text}"))?;
                            history.push(brief_tagged(class, &format!("{name} {arg}"), &text, true));
                            let key = format!("{name} {arg}");
                            let repeated = loop_seen.get(&key).map(|prev| prev == &text).unwrap_or(false);
                            if repeated { loop_hits += 1; } else { loop_hits = 0; }
                            loop_seen.insert(key, text.clone());
                            // T-157: новизна — это новый текст результата, а не только новые слова.
                            // Большие read-only документы читаются кусками по 20 строк: продолжение
                            // часто состоит из уже виденных слов. Считать это застоем — ложный отказ.
                            // HashSet хранит хеши текстов; повтор того же текста (в т.ч. другим
                            // запросом) по-прежнему копит stall_hits; точный повтор ловит loop_seen.
                            let mut hasher = std::collections::hash_map::DefaultHasher::new();
                            std::hash::Hash::hash(&text, &mut hasher);
                            let result_new = seen_results.insert(std::hash::Hasher::finish(&hasher));
                            if result_new {
                                stall_hits = 0;
                            } else {
                                stall_hits += 1;
                            }
                            if stall_hits >= STALL_STOP {
                                record(&mut journal, &mut events, "run/blocked",
                                       format!("застой: {stall_hits} результата подряд без новых данных"))?;
                                status = "blocked";
                                break;
                            }
                            if repeated {
                                last = Some(format!(
                                    "{}\n\n[петля #{loop_hits}: этот вызов уже давал тот же ответ. Ответь DONE, если ответ уже есть, иначе смени запрос или скажи BLOCKED.]",
                                    crate::egress::tag_text(class, &text)
                                ));
                            } else {
                                last = Some(crate::egress::tag_text(class, &text));
                            }
                            if loop_hits >= LOOP_STOP {
                                record(&mut journal, &mut events, "run/blocked",
                                       format!("петля: {loop_hits} повтора без нового результата"))?;
                                status = "blocked";
                                break;
                            }
                        }
                    }
                    Err(error) => {
                        let class = crate::egress::classify_tool_output(&name, &arg, &error);
                        if let Some(refusal) = crate::egress::refusal_for_class(class) {
                            record(&mut journal, &mut events, "tool/result",
                                   format!("err {}", refusal.safe_detail()))?;
                            history.push(format!(
                                "[data_class={}] {name} {arg} → отказано: {}",
                                class.label(), refusal.code
                            ));
                            last = Some(format!(
                                "[data_class={}] {}", class.label(), refusal.safe_detail()
                            ));
                            egress_block = Some(refusal);
                        } else {
                            record(&mut journal, &mut events, "tool/result", format!("err {error}"))?;
                            history.push(brief_tagged(class, &format!("{name} {arg}"), &error, false));
                            last = Some(format!("[data_class={}] ошибка: {error}", class.label()));
                        }
                    }
                }
                prompt = compose_prompt(task, &history, last.as_deref());
                record(&mut journal, &mut events, "step",
                       format!("{steps}, потрачено {spent:.8}"))?;
                // JOURNAL-USAGE-R1 (E-0155): типизированный носитель расхода — числа
                // структурой, не прозой. Проза выше остаётся для человека и accept.py
                // (F-MONEY-2), продолжение (resume_state) читает только эту запись.
                // Формат собран вручную, а не через serde_json::json!: Value::Object
                // по умолчанию сортирует ключи алфавитом ({"spent":..,"step":..}), а
                // канонической записи нужен байт-в-байт детерминированный вид
                // {"step":..,"spent":..} — тот же, что в фикстурах продолжения.
                // D-47/task-25: к канонической usage-записи добавляется metrics
                // (usage/cache/context/скорость/wall_ms); префикс "step"/"spent" и
                // resume_state (читает только их) сохранены байт-в-байт.
                let metrics_json = last_metrics
                    .as_ref()
                    .map(|metrics| metrics.to_json().to_string())
                    .unwrap_or_else(|| "null".to_string());
                record(&mut journal, &mut events, "usage",
                       format!("{{\"step\":{steps},\"spent\":{spent:.8},\"metrics\":{metrics_json}}}",))?;
                // Долговечность на каждом шаге: журнал на диске нужен для продолжения после
                // обрыва питания. Без sync файл остаётся в кэше, и обрыв уносит прогон целиком —
                // продолжать будет нечего (F-0027).
                if durable {
                    journal.sync()?;
                }
                // Подтверждение хостом шлётся одним потоком в конце прогона: сверяются все события.
                if spent > budget.allowance {
                    record(&mut journal, &mut events, "step/error",
                           format!("бюджет денег исчерпан: {spent:.8} > {:.8}", budget.allowance))?;
                    status = "budget-money";
                    record(&mut journal, &mut events, "run/end", "остановлен бюджетом".to_string())?;
                    break;
                }
                if let Some(refusal) = egress_block {
                    record(&mut journal, &mut events, "run/blocked", refusal.safe_detail())?;
                    status = "blocked";
                    record(&mut journal, &mut events, "run/end", "ждёт человека".to_string())?;
                    break;
                }
            }
            // «Нужен человек» и «делать нечего» — такие же исходы, как done, и так же попадают в
            // журнал отдельным событием: приёмка должна отличать «не смог» от «нечего делать»
            // и от «готово» (H-0006). Опора тут не проверяется: это не утверждение о результате.
            Step::Blocked { text } => {
                record(&mut journal, &mut events, "run/blocked", text)?;
                status = "blocked";
                record(&mut journal, &mut events, "run/end", "ждёт человека".to_string())?;
                break;
            }
            Step::NoWork { text } => {
                record(&mut journal, &mut events, "run/no-work", text)?;
                status = "no-work";
                record(&mut journal, &mut events, "run/end", "делать нечего".to_string())?;
                break;
            }
            Step::Done { text } => {
                // Финальный ответ тоже оплачивается: известный overspend не становится done.
                if spent > budget.allowance {
                    record(&mut journal, &mut events, "step/error",
                           format!("бюджет денег исчерпан: {spent:.8} > {:.8}", budget.allowance))?;
                    record(&mut journal, &mut events, "run/end", "остановлен бюджетом".to_string())?;
                    break;
                }
                // Протокол (доказан в Lean, bin/session_types.py): DONE не может быть первым
                // шагом — нечего завершать. Без TOOL опоры не будет, и «готово» окажется пустым.
                if calls == 0 {
                    record(&mut journal, &mut events, "step/error",
                           "DONE первым шагом: нечего завершать, сначала TOOL".to_string())?;
                    status = "bad-step";
                    last = Some("Ты ещё ничего не сделал. Сначала TOOL, потом DONE.".to_string());
                    prompt = compose_prompt(task, &history, last.as_deref());
                    continue;
                }
                // Опора проверяется до закрытия прогона: утверждение — часть результата, а не
                // событие после него. Иначе порядок «… → run/end» перестаёт быть последним.
                // Свидетельства продолжаются через обрыв: результаты, полученные до падения,
                // принадлежат тому же прогону, и отбрасывать их значило бы требовать от модели
                // заново прочитать уже прочитанное (иначе верный ответ получал unverified).
                let mut results: Vec<String> = prior_results.clone();
                results.extend(
                    events
                        .iter()
                        .filter(|event| event.kind == "tool/result")
                        .map(|event| event.detail.clone()),
                );
                // SCAN-COVERAGE-R1 (E-0120): опора ищется сначала в чистых
                // результатах; S15_SCAN_PARTIAL-результаты исключены из пула.
                // Чистая опора → anchored (как раньше, без ложных даунгрейдов);
                // опора только в обрезанном скане → claim/partial-scan (статус
                // partial-scan, не done/blocked: отрицательный ответ о подмножестве).
                //
                // CLAIM-REPLAY-R1 (E-0126): опора DONE — цитата-тройка (путь,
                // строка, точная подстрока), сверяемая по журналу: корреляция
                // tool/call→tool/result (паттерн pending, как resume_state), живая
                // ФС не читается. Совпало → claim/anchored с деталью-тройкой;
                // перевранная подстрока → claim/misquoted (статус misquoted);
                // валидной ссылки-цитаты нет → claim/unanchored (статус unanchored,
                // заменяет claim/unverified для DONE; S15-контур E-0120 сохранён).
                let mut pairs: Vec<(String, String)> = prior_pairs.clone();
                let mut pending_call: Option<String> = None;
                for event in &events {
                    match event.kind {
                        "tool/call" => pending_call = Some(event.detail.clone()),
                        "tool/result" => {
                            if let Some(call) = pending_call.take() {
                                let text = event
                                    .detail
                                    .strip_prefix("ok ")
                                    .or_else(|| event.detail.strip_prefix("err "))
                                    .unwrap_or(&event.detail)
                                    .to_string();
                                pairs.push((call, text));
                            }
                        }
                        _ => {}
                    }
                }
                let support = done_verdict(&text, &pairs, &results);
                match &support {
                    DoneSupport::Anchored(found) => {
                        anchor = Some(found.clone());
                        record(&mut journal, &mut events, "claim/anchored", found.clone())?
                    }
                    DoneSupport::PartialScan => {
                        record(
                            &mut journal,
                            &mut events,
                            "claim/partial-scan",
                            "S15_SCAN_PARTIAL: отрицательный ответ опирается только на обрезанный скан".to_string(),
                        )?
                    }
                    DoneSupport::Misquoted(detail) => {
                        record(&mut journal, &mut events, "claim/misquoted", detail.clone())?
                    }
                    DoneSupport::Unanchored => record(
                        &mut journal,
                        &mut events,
                        "claim/unanchored",
                        "в ответе нет сверяемой ссылки-цитаты: путь, строка и точная подстрока обязательны".to_string(),
                    )?,
                }
                status = match &support {
                    DoneSupport::Anchored(_) => "done",
                    DoneSupport::PartialScan => "partial-scan",
                    DoneSupport::Misquoted(_) => "misquoted",
                    DoneSupport::Unanchored => "unanchored",
                };
                // Неизвестный расход — не ноль (план этап 1.5). Событие пишется здесь, а статус
                // из него выводит `derive_status`: одно правило вместо переменной (H-0008).
                if cost_unknown {
                    record(
                        &mut journal,
                        &mut events,
                        "step/error",
                        "провайдер не сообщил расход: бюджет проверить нельзя".to_string(),
                    )?;
                }
                record(&mut journal, &mut events, "run/end", text)?;
                break;
            }
        }
    }

    // Одно правило вместо переменной-счётчика (H-0008): если run/end ещё не записан, пишем его
    // с причиной, а стадию выводим из журнала — так ядро и приёмка считают одно и то же.
    if !events.iter().any(|event| event.kind == "run/end") {
        // Если прогон уже остановлен причиной (петля, застой, отказ), run/end обязан её повторить:
        // иначе журнал противоречит сам себе — «застой» и «шаги кончились» одновременно (F-0042).
        let blocked_reason = events
            .iter()
            .rev()
            .find(|event| event.kind == "run/blocked")
            .map(|event| event.detail.clone());
        let reason = if let Some(detail) = blocked_reason {
            format!("остановлен: {detail}")
        } else if status == "bad-step" {
            format!("провайдер не дал разбираемого шага за {attempts} попыток")
        } else if let Some(reason) = stop_reason {
            match reason {
                "provider-empty" => format!("остановлен: провайдер не дал ответа (попыток {attempts})"),
                "model-error" => format!("остановлен: ошибка модели или провайдера (попыток {attempts})"),
                "truncated" => format!("остановлен: ответ модели обрезан (попыток {attempts})"),
                _ => format!("шаги кончились без сигнала завершения (попыток {attempts})"),
            }
        } else {
            format!("шаги кончились без сигнала завершения (попыток {attempts})")
        };
        record(&mut journal, &mut events, "run/end", reason)?;
    }
    status = derive_status(&events);
    // Подтверждение хостом: отправляем ВЕСЬ поток как refs-only проекции, а не только шаги.
    // Иначе подделка claim/anchored или run/start не ловится сверкой. Run выбирает хост: тело
    // /v1/journal его не содержит; session приходит из host-issued файла образа.
    if host_run.is_some() {
        let mut failure = if host_session.is_none() {
            Some("хост не выдал session для журнала".to_string())
        } else {
            None
        };
        if failure.is_none() {
            let mut projection = crate::host_event::ProjectionState::default();
            for event in &events {
                let payload = match crate::host_event::project_event(
                    event.kind, &event.detail, host_session.as_deref().unwrap_or_default(),
                    &mut projection,
                ) {
                    Ok(payload) => payload,
                    Err(error) => {
                        failure = Some(error);
                        break;
                    }
                };
                if let Err(error) = post_to_host(&payload) {
                    failure = Some(error);
                    break;
                }
            }
        }
        if let Some(error) = failure {
            record(&mut journal, &mut events, "step/error",
                   format!("хост не подтвердил событие: {error}"))?;
            status = "unrecorded";
            record(&mut journal, &mut events, "run/end",
                   "нет подтверждения хоста: свидетельство неполное".to_string())?;
        }
    }

    // Маркер коммита — граница: всё до него считается завершённым набором событий.
    journal.append(b"commit", Kind::Commit)?;
    journal.sync()?;
    let report = journal.report()?;
    let problems = verify_order(&events);

    Ok(Outcome {
        steps,
        calls,
        events: events.len(),
        records: report.records,
        commits: report.committed,
        status,
        problems,
        anchor,
    })
}

/// Проверка порядка событий **по файлу** журнала, а не по памяти процесса.
///
/// Зачем: после обрыва остаётся только файл. Если порядок проверяется лишь в памяти, то
/// утверждение «события легли в правильном порядке» верно ровно до падения — а проверять его
/// нужно как раз после.
#[allow(clippy::disallowed_methods, clippy::disallowed_types)] // чтение файла журнала для проверки порядка: ядро журнала, не инструмент
pub fn order_from_journal(journal_path: &Path) -> std::io::Result<Vec<String>> {
    let bytes = std::fs::read(journal_path)?;
    let walked = match crate::journal::walk(&bytes) {
        Ok(walked) => walked,
        Err(status) => return Ok(vec![format!("журнал не читается: {status}")]),
    };

    let mut problems = Vec::new();
    if walked.tail_bytes > 0 {
        problems.push(format!(
            "оборванный хвост {} байт: последняя запись не подтверждена",
            walked.tail_bytes
        ));
    }

    let mut events: Vec<Event> = Vec::new();
    let mut blocks = 0usize;
    let mut ends_with_commit = false;
    for entry in &walked.entries {
        if entry.kind == crate::journal::Kind::Commit {
            blocks += 1;
            if events.is_empty() {
                problems.push("пустой блок перед маркером коммита".to_string());
            } else {
                problems.extend(verify_order(&events));
            }
            events.clear();
            ends_with_commit = true;
            continue;
        }
        ends_with_commit = false;
        let event = decode_event(&entry.payload);
        if event.kind == "?" {
            problems.push(format!("неизвестное событие в журнале: {}", event.detail));
        }
        events.push(event);
    }

    if !events.is_empty() {
        problems.push("незавершённый блок после последнего коммита".to_string());
    }
    if blocks == 0 {
        problems.push("в журнале нет завершённых блоков".to_string());
    }
    if !ends_with_commit {
        problems.push("журнал не заканчивается маркером коммита".to_string());
    }
    Ok(problems)
}

/// Разобрать полезную нагрузку записи в событие. Неизвестный вид — `"?"`, а не догадка.
fn decode_event(payload: &[u8]) -> Event {
    let text = String::from_utf8_lossy(payload);
    let mut parts = text.splitn(2, ' ');
    let raw = parts.next().unwrap_or_default();
    let detail = parts.next().unwrap_or_default().to_string();
    let kind: &'static str = match raw {
        "run/start" => "run/start",
        "model/reply" => "model/reply",
        "tool/call" => "tool/call",
        "tool/result" => "tool/result",
        "step" => "step",
        // JOURNAL-USAGE-R1 (E-0155): типизированный расход. Без этой ветки usage-запись
        // стала бы «неизвестным событием» и ломала бы порядок журнала.
        "usage" => "usage",
        "run/chat" => "run/chat",
        "run/direct" => "run/direct",
        "step/error" => "step/error",
        "claim/anchored" => "claim/anchored",
        "claim/unverified" => "claim/unverified",
        // CLAIM-REPLAY-R1 (E-0126): вердикты цитатной опоры. claim/partial-scan
        // остаётся за пределами этого списка как есть (контур E-0120 не меняется).
        "claim/misquoted" => "claim/misquoted",
        "claim/unanchored" => "claim/unanchored",
        "run/end" => "run/end",
        "run/blocked" => "run/blocked",
        "run/no-work" => "run/no-work",
        _ => "?",
    };
    Event { kind, detail }
}

/// Итог разбора журнала на блоки прогонов (блок заканчивается маркером коммита).
#[derive(Debug, Clone, Default)]
pub struct BlocksReport {
    pub blocks: usize,
    pub complete: usize,
    pub broken: usize,
    pub tail_bytes: usize,
}

/// Проверить журнал как последовательность прогонов: каждый блок обязан иметь свой `run/start`,
/// парный `run/end` и правильный порядок. Неполный последний блок считается битым, а не «почти
/// целым»: после обрыва именно он и вызывает вопросы.
pub fn verify_blocks(bytes: &[u8]) -> Result<BlocksReport, String> {
    let walked = crate::journal::walk(bytes)?;
    let mut events: Vec<Event> = Vec::new();
    let mut blocks = 0usize;
    let mut complete = 0usize;

    for entry in &walked.entries {
        if entry.kind == crate::journal::Kind::Commit {
            blocks += 1;
            if verify_order(&events).is_empty() {
                complete += 1;
            }
            events.clear();
            continue;
        }
        events.push(decode_event(&entry.payload));
    }

    let unclosed = if events.is_empty() { 0 } else { 1 };
    Ok(BlocksReport {
        blocks,
        complete,
        broken: blocks - complete + unclosed,
        tail_bytes: walked.tail_bytes,
    })
}

#[cfg(test)]
mod tests {
    // фикстуры тестов (ADMIT-R1): прибор судит не-тестовый код; inner-атрибут,
    // чтобы не разрывать пару #[cfg(test)] -> mod tests { (автомат write_closure)
    #![allow(clippy::disallowed_methods, clippy::disallowed_types, unsafe_code)]
    use super::*;

    fn event(kind: &'static str) -> Event {
        Event { kind, detail: String::new() }
    }

    #[test]
    fn поиск_показывает_само_совпадение_в_длинной_строке() {
        // F-SEARCH-1 (09.11.2026). Строка CLAIMS.md на 445 символов, «C-0295» на
        // позиции 2. Прежнее окно брало ПОСЛЕДНИЕ 160 символов, и модель видела
        // тип «test», но не видела, к какому утверждению он относится: она искала
        // C-0295 девять раз и сдалась (провал N07 в прогоне новых задач).
        let dir = fixture("search-window");
        let long_line = format!(
            "| C-0295 | {} | test | команда |",
            "очень длинное описание утверждения ".repeat(10)
        );
        std::fs::write(dir.join("CLAIMS.md"), format!("{long_line}\n")).unwrap();
        let out = tool_search_in("CLAIMS.md C-0295", &dir).unwrap();
        assert!(out.contains("C-0295"), "окно не содержит совпадения: {out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn поиск_показывает_совпадение_в_середине_строки() {
        // Второй случай: совпадение далеко от начала. Окно ставится вокруг него,
        // а не в конце строки.
        let dir = fixture("search-window-mid");
        let long_line = format!(
            "начало {} СЕРЕДИНА {} конец",
            "заполнитель ".repeat(15),
            "заполнитель ".repeat(15)
        );
        std::fs::write(dir.join("A.md"), format!("{long_line}\n")).unwrap();
        let out = tool_search_in("A.md СЕРЕДИНА", &dir).unwrap();
        assert!(out.contains("СЕРЕДИНА"), "окно не содержит совпадения: {out}");
        std::fs::remove_dir_all(&dir).ok();
    }

        // net_разрешён_только_к_мосту: переехал в admit.rs (ADMIT-R1): решение политики тестируется у посредника.


        // net_не_перекрыт_общим_запретом: переехал в admit.rs (ADMIT-R1): решение политики тестируется у посредника.


        // policy_разбирается_целиком: переехал в admit.rs (ADMIT-R1): решение политики тестируется у посредника.


        // policy_с_битым_правилом_закрывает_всё: переехал в admit.rs (ADMIT-R1): решение политики тестируется у посредника.


        // policy_запрещает_вне_корня_и_похожий_префикс: переехал в admit.rs (ADMIT-R1): решение политики тестируется у посредника.


        // policy_понимает_дополнение: переехал в admit.rs (ADMIT-R1): решение политики тестируется у посредника.


        // policy_не_смешивает_схемы: переехал в admit.rs (ADMIT-R1): решение политики тестируется у посредника.


        // head_разрешён_только_в_fixtures: переехал в admit.rs (ADMIT-R1): решение политики тестируется у посредника.


    #[test]
    fn net_есть_в_списке_инструментов() {
        assert!(KNOWN_TOOLS.contains(&"net"));
        // netprobe остаётся: он диагностика сети, а не выход в сеть.
        assert!(KNOWN_TOOLS.contains(&"netprobe"));
    }

    #[test]
    fn выдача_различает_missing_valid_и_invalid() {
        let dir = fixture("grants-state");
        let path = dir.join("tools.json");
        assert_eq!(load_grants(&path), GrantState::Missing);
        assert_eq!(parse_grants("[]").unwrap(), Vec::<String>::new());
        assert_eq!(parse_grants(r#"["net"]"#).unwrap(), vec!["net".to_string()]);
        for bad in ["", "{", "{}", "null", r#""net""#, r#"["net",7]"#, r#"["net","unknown"]"#] {
            assert!(parse_grants(bad).is_err(), "негодная выдача принята: {bad}");
        }
        std::fs::write(&path, r#"["net",7]"#).unwrap();
        assert!(matches!(load_grants(&path), GrantState::Invalid(_)));
        assert!(matches!(load_grants(&dir), GrantState::Invalid(_)));
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn пустая_выдача_запрещает_даже_активный_net() {
        let granted = parse_grants("[]").unwrap();
        // Положительный контроль: net действительно имеет derived допуск, поэтому отказ
        // ниже исходит из per-run grant, а не из неактивного состояния реестра.
        assert!(registry_allows("net"));
        assert!(tool_authority("net", &granted).is_err());
        assert!(tool_authority("net", &["net".to_string()]).is_ok());
        let error = run_tool_g("net", "", &granted).unwrap_err();
        assert!(error.contains("не выдан"), "{error}");
    }

    #[test]
    fn fresh_и_resume_применяют_пустую_выдачу_одинаково() {
        let dir = fixture("grants-runtime");
        let fresh = dir.join("fresh.bin");
        let mut link = crate::model::Stub::new(vec![
            "TOOL net".to_string(),
            "DONE проверено".to_string(),
        ]);
        run_task_with_budget(
            &fresh,
            "проверить отказ",
            &mut link,
            Budget { steps: 3, seconds: 10.0, allowance: 1.0 },
            Vec::new(),
        )
        .unwrap();
        let fresh_text = String::from_utf8_lossy(&std::fs::read(&fresh).unwrap()).into_owned();
        assert!(fresh_text.contains("инструмент net не выдан"), "{fresh_text}");

        let resumed = dir.join("resumed.bin");
        {
            let mut journal = Journal::open(&resumed).unwrap();
            journal.append("run/start task: проверить отказ".as_bytes(), Kind::Data).unwrap();
            journal.sync().unwrap();
        }
        let mut link = crate::model::Stub::new(vec![
            "TOOL net".to_string(),
            "DONE проверено".to_string(),
        ]);
        run_task_resume(
            &resumed,
            &mut link,
            Budget { steps: 3, seconds: 10.0, allowance: 1.0 },
            Vec::new(),
        )
        .unwrap();
        let resumed_text = String::from_utf8_lossy(&std::fs::read(&resumed).unwrap()).into_owned();
        assert!(resumed_text.contains("инструмент net не выдан"), "{resumed_text}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn legacy_и_head_не_запускаются_без_допуска() {
        // D-42 (15.12.2026): owner-admitted read-only legacy (read/list/search) активны и
        // допускаются; write/seal/netprobe и head (candidate) — по-прежнему S13-отказ.
        for name in ["seal", "netprobe", "write", "head"] {
            let granted = vec![name.to_string()];
            let error = run_tool_g(name, "", &granted).unwrap_err();
            assert!(
                error.contains("S13_TOOL_INACTIVE"),
                "{name}: ожидался S13_TOOL_INACTIVE, получено {error}"
            );
        }
        for name in ["read", "list", "search"] {
            assert!(registry_allows(name), "{name}: owner-admitted read-only должен быть active");
            assert_eq!(registry_state_for(name), "active");
            let granted = vec![name.to_string()];
            // Аргумент-проба может быть ошибкой инструмента, но не S13-отказом.
            if let Err(error) = run_tool_g(name, "s13-probe-no-such-path", &granted) {
                assert!(
                    !error.contains("S13_TOOL_INACTIVE"),
                    "{name}: S13-отказ не ожидался, получено {error}"
                );
            }
        }
        // net — отдельный bridge path: реестр его не блокирует.
        assert!(registry_allows("net"));
        // Состояние берётся из производного файла, а не из JSON-флага в снимке.
        assert_eq!(registry_state_for("search"), "active");
        assert_eq!(registry_state_for("write"), "quarantined");
        assert_eq!(registry_state_for("head"), "candidate");
    }

    #[test]
    fn только_active_даёт_допуск_предикату() {
        // Предикат допускает только derived `active`; test-only событие в реестре
        // обязано остаться `admitted_inactive` и сюда не попасть.
        assert!(registry_allows_state("active", "head"));
        assert!(!registry_allows_state("admitted_inactive", "head"));
        assert!(!registry_allows_state("candidate", "head"));
        assert!(!registry_allows_state("unreviewed", "head"));
        // `net` — отдельный bridge path, но не инструмент реестра.
        assert!(registry_allows_state("unreviewed", "net"));
        // Production-файл не подменяется этим тестом.
        assert_eq!(registry_state_for("head"), "candidate");
    }

    #[test]
    fn правильный_порядок_проходит() {
        let events = vec![
            event("run/start"),
            event("tool/call"),
            event("tool/result"),
            event("step"),
            event("run/end"),
        ];
        assert!(verify_order(&events).is_empty());
    }

    #[test]
    fn результат_без_вызова_это_дефект() {
        let events = vec![event("run/start"), event("tool/result"), event("run/end")];
        let problems = verify_order(&events);
        assert!(problems.iter().any(|p| p.contains("без предшествующего")), "{problems:?}");
    }

    #[test]
    fn вызов_без_результата_это_дефект() {
        let events = vec![event("run/start"), event("tool/call"), event("run/end")];
        let problems = verify_order(&events);
        assert_eq!(
            problems,
            vec!["tool/call без tool/result".to_string(), "шагов 0, вызовов 1".to_string()]
        );
    }

    #[test]
    fn run_end_не_последним_это_дефект() {
        let events = vec![event("run/start"), event("run/end"), event("tool/call")];
        let problems = verify_order(&events);
        assert!(problems.iter().any(|p| p.contains("последнее событие")), "{problems:?}");
    }

    #[test]
    fn пустой_журнал_событий_это_дефект() {
        assert!(!verify_order(&[]).is_empty());
    }

    #[test]
    fn review2_order_oracles() {
        let sequence = |kinds: &[&'static str]| -> Vec<Event> {
            kinds.iter().map(|kind| event(kind)).collect()
        };
        let valid = vec![
            "run/start",
            "tool/call", "tool/result", "step",
            "tool/call", "tool/result", "step",
            "run/end",
        ];
        assert!(verify_order(&sequence(&valid)).is_empty());
        let invalid = [
            (
                vec!["run/start", "tool/call", "step", "tool/result", "step", "run/end"],
                "step до tool/result",
            ),
            (
                vec!["run/start", "step", "tool/call", "tool/result", "step", "run/end"],
                "step без предшествующего tool/result",
            ),
            (
                vec!["run/start", "run/end", "run/end"],
                "повторный run/end",
            ),
            (
                vec!["run/start", "run/end", "note"],
                "событие note после run/end",
            ),
            (
                vec!["note", "run/start", "run/end"],
                "первое событие note, а не run/start",
            ),
        ];
        for (kinds, expected) in invalid {
            let problems = verify_order(&sequence(&kinds));
            assert!(
                problems.iter().any(|problem| problem == expected),
                "нет exact diagnostic {expected}: {problems:?}"
            );
        }
        let no_end = verify_order(&sequence(&["run/start"]));
        assert!(no_end.iter().any(|problem| problem == "последнее событие run/start, а не run/end"));
    }

    #[test]
    fn review1_exact_grant_refusal() {
        let cases = [
            ("err S6_CLOSURE_BREACH: инструмент write не выдан в этом прогоне", "denied"),
            ("err S6_CLOSURE_BREACH: путь вне корня", "error"),
            ("err S6_CLOSURE_BREACH: инструмент read не выдан в этом прогоне", "error"),
            ("err S6_CLOSURE_BREACH: инструмент write не выдан в этом прогоне лишнее", "error"),
            ("err инструмент write не выдан в этом прогоне", "error"),
        ];
        for (result, expected) in cases {
            let projected = crate::host_event::project_events(
                "11111111-1111-4111-8111-111111111111",
                [("tool/call", "write /mnt/x"), ("tool/result", result)],
            ).unwrap();
            assert_eq!(projected[1]["status"], expected, "{result}");
        }
    }

    #[test]
    fn review1_unknown_cost_parity() {
        for detail in [
            "не сообщил расход",
            "провайдер не сообщил расход: бюджет проверить нельзя",
        ] {
            let events = vec![
                event("run/start"),
                Event { kind: "step/error", detail: detail.to_string() },
                event("run/end"),
            ];
            assert_eq!(derive_status(&events), "unknown-cost", "{detail}");
        }
    }

    #[test]
    fn review1_order_state_machine() {
        let sequence = |kinds: &[&'static str]| -> Vec<Event> {
            kinds.iter().map(|kind| event(kind)).collect()
        };
        let valid = vec![
            "run/start",
            "tool/call", "tool/result", "step",
            "tool/call", "tool/result", "step",
            "run/end",
        ];
        assert!(verify_order(&sequence(&valid)).is_empty());
        let invalid = vec![
            vec!["run/start", "tool/call", "step", "tool/result", "run/end"],
            vec!["run/start", "step", "tool/call", "tool/result", "run/end"],
            vec!["run/start", "tool/call", "tool/result", "run/end"],
            vec!["run/start", "run/end", "run/end"],
            vec![
                "run/start", "tool/call", "tool/result", "step", "run/end",
                "run/start", "tool/call", "tool/result", "step", "run/end",
            ],
        ];
        for kinds in invalid {
            let problems = verify_order(&sequence(&kinds));
            assert!(!problems.is_empty(), "ложный PASS: {kinds:?}");
        }
    }

    #[test]
    fn review1_fresh_disk_proof() {
        let dir = fixture("review1-fresh-disk-proof");
        let valid = dir.join("valid.bin");
        let mut journal = Journal::open(&valid).unwrap();
        journal.append(b"run/start task: x", Kind::Data).unwrap();
        journal.append("run/end готово".as_bytes(), Kind::Data).unwrap();
        journal.append(b"", Kind::Commit).unwrap();
        journal.sync().unwrap();
        let outcome = Outcome {
            steps: 0, calls: 0, events: 2, records: 3, commits: 1,
            status: "done", problems: vec![], anchor: None,
        };
        assert!(loop_succeeded(&outcome));
        assert!(loop_succeeded_with_journal(&outcome, &valid));

        let invalid = dir.join("invalid.bin");
        std::fs::write(&invalid, b"NOT-HSJ2\0\0\0\0").unwrap();
        assert!(loop_succeeded(&outcome), "in-memory done остаётся done");
        assert!(!loop_succeeded_with_journal(&outcome, &invalid));
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn w03_differential_corpus() {
        let vector: serde_json::Value = serde_json::from_str(include_str!(
            "../../tests/vectors/w03-lifecycle.json"
        ))
        .unwrap();
        for row in vector["terminal"].as_array().unwrap() {
            let actual = parse_step(row["reply"].as_str().unwrap());
            let expected = &row["expect"];
            if expected["error"].as_bool().unwrap_or(false) {
                assert!(actual.is_err(), "terminal collision принята: {}", row["id"]);
                continue;
            }
            let step = actual.unwrap_or_else(|error| panic!("{}: {error}", row["id"]));
            match expected["kind"].as_str().unwrap() {
                "done" => assert_eq!(step, Step::Done { text: expected["text"].as_str().unwrap().to_string() }),
                "blocked" => assert_eq!(step, Step::Blocked { text: expected["text"].as_str().unwrap().to_string() }),
                "no-work" => assert_eq!(step, Step::NoWork { text: expected["text"].as_str().unwrap().to_string() }),
                "tool" => assert_eq!(step, Step::Tool {
                    name: expected["name"].as_str().unwrap().to_string(),
                    arg: expected["arg"].as_str().unwrap().to_string(),
                }),
                other => panic!("неизвестный expected kind: {other}"),
            }
        }
        let static_kind = |kind: &str| -> &'static str {
            match kind {
                "run/start" => "run/start",
                "run/end" => "run/end",
                "run/blocked" => "run/blocked",
                "run/no-work" => "run/no-work",
                "step/error" => "step/error",
                "tool/call" => "tool/call",
                "tool/result" => "tool/result",
                "step" => "step",
                "claim/anchored" => "claim/anchored",
                "claim/unverified" => "claim/unverified",
                other => panic!("неизвестный kind: {other}"),
            }
        };
        let events = |lines: &[String]| -> Vec<Event> {
            lines.iter().map(|line| {
                let (kind, detail) = line.split_once(' ').unwrap_or((line.as_str(), ""));
                Event { kind: static_kind(kind), detail: detail.to_string() }
            }).collect()
        };
        for row in vector["statuses"].as_array().unwrap() {
            let lines: Vec<String> = row["events"].as_array().unwrap().iter()
                .map(|value| value.as_str().unwrap().to_string()).collect();
            assert_eq!(derive_status(&events(&lines)), row["expect"].as_str().unwrap(), "{}", row["id"]);
        }
        for row in vector["pairing"].as_array().unwrap() {
            let lines: Vec<String> = row["events"].as_array().unwrap().iter()
                .map(|value| value.as_str().unwrap().to_string()).collect();
            assert_eq!(verify_order(&events(&lines)).is_empty(), row["valid"].as_bool().unwrap(), "{}", row["id"]);
            let projection_input: Vec<(&str, &str)> = lines.iter().map(|line| {
                line.split_once(' ').unwrap_or((line.as_str(), ""))
            }).collect();
            let projected = crate::host_event::project_events(
                "11111111-1111-4111-8111-111111111111", projection_input,
            );
            if row["id"] == "step-mismatch" {
                assert!(projected.is_ok(), "valid projection pairs: {:?}", projected.err());
            } else {
                assert_eq!(projected.is_ok(), row["valid"].as_bool().unwrap(), "host projection {}", row["id"]);
            }
        }
        for row in vector["authority"].as_array().unwrap() {
            let result = row["result"].as_str().unwrap();
            let projected = crate::host_event::project_events(
                "11111111-1111-4111-8111-111111111111",
                [("tool/call", "write /mnt/x"), ("tool/result", result)],
            ).unwrap();
            let expected = if row["id"] == "structured-refusal" {
                "denied"
            } else if result.starts_with("ok") {
                "ok"
            } else {
                "error"
            };
            assert_eq!(projected[1]["status"], expected, "authority {}", row["id"]);
        }
    }

    #[test]
    fn w03_grant_refusal_is_structured() {
        let error = tool_authority("write", &["search".to_string()]).unwrap_err();
        assert!(error.starts_with("S6_CLOSURE_BREACH:"), "{error}");
        let outcome = |status, problems: Vec<String>| Outcome {
            steps: 1, calls: 1, events: 5, records: 6, commits: 1,
            status, problems, anchor: Some("a.md".to_string()),
        };
        assert!(loop_succeeded(&outcome("done", vec![])));
        assert!(!loop_succeeded(&outcome("unverified", vec![])));
        assert!(!loop_succeeded(&outcome("done", vec!["нарушение порядка".to_string()])));
    }

    #[test]
    fn w03_final_known_cost_overspend_is_not_done() {
        struct CostSequence { replies: Vec<String>, costs: Vec<Option<f64>>, index: usize }
        impl ModelLink for CostSequence {
            fn complete(&mut self, _prompt: &str) -> Reply {
                let reply = self.replies.get(self.index).cloned().unwrap_or_default();
                self.index += 1;
                Reply::Text(reply)
            }
            fn last_usage(&self) -> Option<crate::model::Usage> {
                Some(crate::model::Usage {
                    prompt_tokens: 0,
                    completion_tokens: 0,
                    allowance: self.costs.get(self.index - 1).copied().flatten(),
                    total_tokens: Some(0),
                    cache_read_tokens: None,
                    cache_write_tokens: None,
                    reasoning_tokens: None,
                })
            }
        }
        let replies = vec!["TOOL list /".to_string(), "DONE готово: a.md".to_string()];
        let vector: serde_json::Value = serde_json::from_str(include_str!(
            "../../tests/vectors/w03-lifecycle.json"
        )).unwrap();
        // Corpus исполняется напрямую: null и malformed cost становятся отсутствующим Usage,
        // а не нулём. Дополнительные invalid-finite cases проверяют ту же fail-closed границу.
        let mut cases: Vec<(String, Option<f64>, f64, bool, &str)> = vector["budget"]
            .as_array().unwrap().iter().map(|row| {
                let cost = row["cost"].as_str().and_then(|value| value.parse::<f64>().ok());
                let allowance = row["allowance"].as_f64().unwrap();
                let expected = match row["id"].as_str().unwrap() {
                    // POST-RED (E-0126): «TOOL list /» в quarantined даёт S13,
                    // «готово: a.md» не содержит сверяемой цитаты — статус
                    // unanchored. Раньше здесь было done: пустой токен из «: »
                    // матчился contains("") на любой результат (см. zero-cost
                    // тест). Нулевой расход остаётся нулевым — не unknown-cost.
                    "known-zero" => "unanchored",
                    "known-over" => "budget-money",
                    _ => "unknown-cost",
                };
                (row["id"].as_str().unwrap().to_string(), cost, allowance,
                 row["accepted"].as_bool().unwrap(), expected)
            }).collect();
        cases.extend([
            ("nan".to_string(), Some(f64::NAN), 0.01, false, "unknown-cost"),
            ("infinite".to_string(), Some(f64::INFINITY), 0.01, false, "unknown-cost"),
            ("negative".to_string(), Some(-0.01), 0.01, false, "unknown-cost"),
        ]);
        let mut failures = Vec::new();
        for (name, final_cost, allowance, accepted, expected) in cases {
            let dir = fixture(&format!("w03-final-cost-{name}"));
            let journal = dir.join("journal.bin");
            let mut link = CostSequence {
                replies: replies.clone(), costs: vec![Some(0.0), final_cost], index: 0,
            };
            let outcome = run_task_with_budget(
                &journal, "проверить финальный расход", &mut link,
                Budget { steps: 4, seconds: 10.0, allowance },
                all_tools(),
            ).unwrap();
            // Вектор — замороженный контракт стоимостного измерения (accepted
            // валидируется Python-читателем на синтетических журналах). Живой
            // рантайм после E-0126 принят только со статусом done, то есть со
            // свeренной цитатой: для known-zero loop_succeeded честно false —
            // принят прогон с опорой, а не с нулевым расходом.
            let accepted_now = expected == "done";
            let _ = accepted;
            if outcome.status != expected || !outcome.order_ok()
                || loop_succeeded(&outcome) != accepted_now
                || loop_succeeded_with_journal(&outcome, &journal) != accepted_now
            {
                failures.push(format!("{name}: статус {}, проблемы {:?}", outcome.status, outcome.problems));
            }
            std::fs::remove_dir_all(&dir).ok();
        }
        assert!(failures.is_empty(), "{}", failures.join("; "));
    }

    #[test]
    fn разбор_шага_инструмент() {
        assert_eq!(
            parse_step("TOOL seal /method.md").unwrap(),
            Step::Tool { name: "seal".to_string(), arg: "/method.md".to_string() }
        );
    }

    #[test]
    fn разбор_шага_завершение() {
        assert_eq!(
            parse_step("DONE всё готово").unwrap(),
            Step::Done { text: "всё готово".to_string() }
        );
    }

    #[test]
    fn стадия_выводится_из_журнала_одним_правилом() {
        let event = |kind: &'static str, detail: &str| Event { kind, detail: detail.to_string() };
        assert_eq!(derive_status(&[event("run/start", "task: x")]), "no-done");
        assert_eq!(
            derive_status(&[event("run/blocked", "нужен доступ"), event("run/end", "ждёт человека")]),
            "blocked"
        );
        assert_eq!(
            derive_status(&[event("run/no-work", "не воспроизводится"), event("run/end", "делать нечего")]),
            "no-work"
        );
        assert_eq!(
            derive_status(&[event("run/end", "готово"), event("claim/anchored", "C-0021")]),
            "done"
        );
        assert_eq!(
            derive_status(&[event("run/end", "готово"), event("claim/unverified", "нет опоры")]),
            "unverified"
        );
        assert_eq!(derive_status(&[event("run/end", "готово")]), "done-без-опоры");
        assert_eq!(
            derive_status(&[
                event("step/error", "хост не подтвердил шаг: недоступен"),
                event("run/end", "нет подтверждения хоста"),
            ]),
            "unrecorded"
        );
    }

    #[test]
    fn разбор_шага_нужен_человек_и_делать_нечего() {
        // H-0006: исходов больше одного. «Не смог» и «нечего делать» — разные состояния,
        // и оба не должны выглядеть как done.
        assert_eq!(
            parse_step("BLOCKED нужен доступ к репозиторию").unwrap(),
            Step::Blocked { text: "нужен доступ к репозиторию".to_string() }
        );
        assert_eq!(
            parse_step("NO-WORK задача не воспроизводится").unwrap(),
            Step::NoWork { text: "задача не воспроизводится".to_string() }
        );
    }

    #[test]
    fn разбор_шага_мусор_это_ошибка_а_не_пропуск() {
        assert!(parse_step("давай сделаем что-нибудь").is_err());
        assert!(parse_step("").is_err());
        assert!(parse_step("TOOL").is_err());
    }

    #[test]
    fn событие_хосту_без_моста_это_ошибка_а_не_тишина() {
        // H-0007: если хост недоступен, событие не считается доставленным. Без этого «done,
        // подтверждённое хостом» было бы словом, а не состоянием.
        std::env::set_var("HS_BRIDGE_HOST", "127.0.0.1");
        std::env::set_var("HS_BRIDGE_PORT", "9");
        let event = crate::host_event::project_event(
            "step",
            "1",
            "11111111-1111-4111-8111-111111111111",
            &mut crate::host_event::ProjectionState::default(),
        )
        .unwrap();
        let result = post_to_host(&event);
        std::env::remove_var("HS_BRIDGE_HOST");
        std::env::remove_var("HS_BRIDGE_PORT");
        assert!(result.is_err(), "без моста событие не должно считаться отправленным");
    }

    #[test]
    fn продолжение_читает_шаги_задачу_и_расход() {
        let path = torn_fixture("resume-read");
        let state = resume_state(&path).unwrap();
        assert_eq!(state.steps, 1, "шагов {}", state.steps);
        assert_eq!(state.calls, 1);
        assert!(state.task.contains("найти X"), "{}", state.task);
        assert_eq!(state.history.len(), 1);
        assert_eq!(state.torn, 4, "хвост {}", state.torn);
        // JOURNAL-USAGE-R1 (E-0155): расход восстановлен из типизированной usage-записи,
        // не из прозы «N, потрачено X».
        assert!((state.spent - 0.0001).abs() < 1e-12, "расход {}", state.spent);
        assert!(!state.closed);
        std::fs::remove_dir_all(path.parent().unwrap()).ok();
    }

    // JOURNAL-USAGE-R1 (E-0155): числа структурой, не прозой. Прогон кладёт расход
    // типизированной usage-записью рядом с прозой, продолжение читает только её.

    #[test]
    fn journal_usage_r1_переименованная_проза_не_меняет_resume() {
        // Тест-дефект задачи №9: проза переименована — resume обязан дать тот же
        // spent из типизированной записи. Раньше парсер прозы молча давал 0,
        // и бюджет продолжения удваивался.
        let dir = fixture("ju-r1-renamed-prose");
        let path = dir.join("journal.bin");
        {
            let mut journal = Journal::open(&path).unwrap();
            journal.append("run/start task: найти X".as_bytes(), Kind::Data).unwrap();
            journal.append(b"tool/call read a.md", Kind::Data).unwrap();
            journal.append(b"tool/result ok 1: first line", Kind::Data).unwrap();
            journal.append("step 1, израсходовано 0.00010000".as_bytes(), Kind::Data).unwrap();
            journal.append(b"usage {\"step\":1,\"spent\":0.0001}", Kind::Data).unwrap();
            journal.sync().unwrap();
        }
        let state = resume_state(&path).unwrap();
        assert!((state.spent - 0.0001).abs() < 1e-12, "расход {}", state.spent);
        assert_eq!(state.steps, 1, "шагов {}", state.steps);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn journal_usage_r1_битая_usage_отказывает_продолжение() {
        // Fail-closed: usage-запись есть, JSON не разобрался — отказ с причиной,
        // не «расход 0» и не паника.
        let dir = fixture("ju-r1-broken-json");
        let path = dir.join("journal.bin");
        {
            let mut journal = Journal::open(&path).unwrap();
            journal.append("run/start task: найти X".as_bytes(), Kind::Data).unwrap();
            journal.append("step 1, потрачено 0.00010000".as_bytes(), Kind::Data).unwrap();
            journal.append(b"usage {\"step\":1,\"spent\":", Kind::Data).unwrap();
            journal.sync().unwrap();
        }
        let error = resume_state(&path).unwrap_err();
        assert!(error.contains("resume refused"), "{error}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn journal_usage_r1_usage_без_поля_отказывает() {
        // Носитель без поля — не носитель: отсутствие step/spent значит, что
        // расход не восстановить, и продолжение отказано.
        let dir = fixture("ju-r1-no-field");
        let path = dir.join("journal.bin");
        {
            let mut journal = Journal::open(&path).unwrap();
            journal.append("run/start task: t".as_bytes(), Kind::Data).unwrap();
            journal.append("step 1, потрачено 0.00010000".as_bytes(), Kind::Data).unwrap();
            journal.append(b"usage {\"step\":1}", Kind::Data).unwrap();
            journal.sync().unwrap();
        }
        let error = resume_state(&path).unwrap_err();
        assert!(error.contains("resume refused"), "{error}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn journal_usage_r1_шаги_без_usage_отказывают() {
        // Журнал старого формата: шаги есть, типизированного носителя нет —
        // бюджет неизвестен, молчаливый 0 удваивал бы его, поэтому отказ.
        let dir = fixture("ju-r1-steps-no-usage");
        let path = dir.join("journal.bin");
        {
            let mut journal = Journal::open(&path).unwrap();
            journal.append("run/start task: найти X".as_bytes(), Kind::Data).unwrap();
            journal.append(b"tool/call read a.md", Kind::Data).unwrap();
            journal.append(b"tool/result ok 1: first line", Kind::Data).unwrap();
            journal.append("step 1, потрачено 0.00010000".as_bytes(), Kind::Data).unwrap();
            journal.sync().unwrap();
        }
        let error = resume_state(&path).unwrap_err();
        assert!(error.contains("resume refused"), "{error}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn journal_usage_r1_писатель_кладёт_прозу_и_usage_вместе() {
        // Прогон обязан писать ОБЕ записи на каждом шаге: проза — контракт
        // accept.py (F-MONEY-2), usage — типизированный носитель расхода.
        // Порядок журнала после новой записи обязан оставаться зелёным.
        let dir = fixture("ju-r1-writer");
        let path = dir.join("journal.bin");
        let mut stub = crate::model::Stub::new(vec![
            "TOOL read a.md".to_string(),
            "DONE ответ: a.md:1 «первая строка»".to_string(),
        ]);
        let budget = Budget { steps: 4, seconds: 10.0, allowance: 1.0 };
        let outcome = run_task_with_budget(&path, "найти X", &mut stub, budget, vec!["read".to_string()]).unwrap();
        let bytes = std::fs::read(&path).unwrap();
        let walked = crate::journal::walk(&bytes).unwrap();
        let texts: Vec<String> = walked.entries.iter()
            .map(|entry| String::from_utf8_lossy(&entry.payload).to_string())
            .collect();
        // Инструмент в unit-контуре неисполним: read в производном реестре
        // quarantined, run_tool_g даёт S13, поэтому DONE не может заякориться
        // и статус misquoted. Предмет теста — писатель, а не приёмка: done
        // здесь недостижим по границе реестра, статус зафиксирован честно
        // (прецедент: прогон_пишет_журнал_и_соблюдает_порядок ждёт unanchored).
        assert_eq!(outcome.status, "misquoted", "статус {}; журнал:\n{}", outcome.status, texts.join("\n---\n"));
        let prose_at = texts.iter().position(|text| text.starts_with("step 1, потрачено "))
            .expect("проза step-записи пропала: контракт accept.py");
        let usage_at = texts.iter().position(|text| text.starts_with("usage {\"step\":1,\"spent\":"))
            .expect("типизированная usage-запись не написана");
        assert_eq!(usage_at, prose_at + 1, "usage-запись лежит не сразу за прозаической");
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        let state = resume_state(&path).unwrap();
        assert!(state.closed, "прогон закрыт коммитом");
        assert_eq!(state.steps, 1, "шагов {}", state.steps);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn закрытый_прогон_не_продолжается() {
        let dir = fixture("resume-closed");
        let path = dir.join("journal.bin");
        {
            let mut journal = Journal::open(&path).unwrap();
            journal.append("run/start task: t".as_bytes(), Kind::Data).unwrap();
            journal.append("run/end всё".as_bytes(), Kind::Data).unwrap();
            journal.append(b"commit", Kind::Commit).unwrap();
            journal.sync().unwrap();
        }
        assert!(resume_state(&path).unwrap().closed);
        let mut stub = crate::model::Stub::new(vec!["DONE готово".to_string()]);
        let err = run_task_resume(&path, &mut stub, Budget::default(), Vec::new()).unwrap_err();
        assert!(err.to_string().contains("закрыт коммитом"), "{err}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn продолжение_учитывает_прежние_шаги_и_не_ломает_порядок() {
        let path = torn_fixture("resume-go");
        let mut stub = crate::model::Stub::new(vec![
            "TOOL read a.md".to_string(),
            "DONE первая строка прочитана".to_string(),
        ]);
        let budget = Budget { steps: 4, seconds: 10.0, allowance: 0.01 };
        let outcome = run_task_resume(&path, &mut stub, budget, vec!["read".to_string()]).unwrap();
        assert_eq!(outcome.steps, 2, "шагов {}", outcome.steps);
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        let state = resume_state(&path).unwrap();
        assert!(state.closed, "прогон должен быть закрыт коммитом");
        assert_eq!(state.torn, 0, "оборванный хвост должен быть отрезан");
        std::fs::remove_dir_all(path.parent().unwrap()).ok();
    }

    /// Журнал, который оборвался посреди записи: шаг сделан, коммита нет, хвост нечитаем.
    fn torn_fixture(tag: &str) -> std::path::PathBuf {
        let dir = fixture(tag);
        let path = dir.join("journal.bin");
        {
            let mut journal = Journal::open(&path).unwrap();
            journal.append("run/start task: найти X".as_bytes(), Kind::Data).unwrap();
            journal.append(b"tool/call read a.md", Kind::Data).unwrap();
            journal.append(b"tool/result ok 1: first line", Kind::Data).unwrap();
            journal.append("step 1, потрачено 0.00010000".as_bytes(), Kind::Data).unwrap();
            // JOURNAL-USAGE-R1 (E-0155): фикстура нового формата — расход типизированной
            // записью, проза рядом для совместимости контракта accept.py.
            journal.append(b"usage {\"step\":1,\"spent\":0.0001}", Kind::Data).unwrap();
            journal.sync().unwrap();
        }
        {
            let mut file = std::fs::OpenOptions::new().append(true).open(&path).unwrap();
            use std::io::Write;
            file.write_all(b"\x10\x00\x00\x00").unwrap();
        }
        path
    }

    #[test]
    fn подсказка_несёт_задачу_историю_и_последний_результат() {
        let history = vec![
            "read /mnt/CLAIMS.md → ok: 1: # CLAIMS.md".to_string(),
            "list /mnt → ok: CLAIMS.md файл".to_string(),
        ];
        let prompt = compose_prompt("найти statistics", &history, Some("страница 2"));
        assert!(prompt.starts_with("Задача: найти statistics"), "{prompt}");
        assert!(prompt.contains("1) read /mnt/CLAIMS.md"), "{prompt}");
        assert!(prompt.contains("2) list /mnt"), "{prompt}");
        assert!(prompt.contains("Последний результат:\nстраница 2"), "{prompt}");
        // Длинный результат обрезается, и это сказано словами, а не молча.
        let long = "я".repeat(LAST_RESULT + 10);
        let prompt = compose_prompt("t", &[], Some(&long));
        assert!(prompt.contains("обрезано:"), "обрезка не отмечена");
        assert!(prompt.contains(&format!("показано {LAST_RESULT}")), "не сказано, сколько показано");
        // История не растёт беспредельно: старое выпадает.
        let many: Vec<String> = (0..40).map(|i| format!("шаг {i}")).collect();
        let prompt = compose_prompt("t", &many, None);
        assert!(!prompt.contains("шаг 0 "), "старое не выпало");
        assert!(prompt.contains("шаг 39"), "новое потерялось");
    }

    #[test]
    fn t264_строгий_числовой_формат_в_подсказке() {
        let strict = compose_prompt(
            "Сколько строк в NOT-CLAIMED.md? Ответь только числом.",
            &[],
            None,
        );
        assert!(strict.contains("СТРОГИЙ ЧИСЛОВОЙ ФОРМАТ"), "{strict}");
        assert!(strict.contains("ровно одно целое число"), "{strict}");
        assert!(strict.contains("без слова DONE"), "{strict}");
        assert!(strict.to_lowercase().contains("свидетельство уже находится в tool/result"), "{strict}");
        let normal = compose_prompt("найти statistics", &[], None);
        assert!(!normal.contains("СТРОГИЙ ЧИСЛОВОЙ ФОРМАТ"), "{normal}");
    }

    #[test]
    fn число_словом_находится_в_любом_регистре() {
        // Опора должна понимать «Три» и «три» одинаково: в тексте число словом,
        // в ответе цифрой (найдено прогоном S15).
        // number_word сравнивает байты точно: регистр приводит normalize_token.
        assert_eq!(number_word("три"), Some("3"), "нижний регистр");
        assert_eq!(number_word("пять"), Some("5"));
        assert_eq!(number_word("сто"), Some("100"));
        assert_eq!(number_word("нет такого"), None);
        // Регистр приводится на уровне normalize_token — так и вызывается опора.
        assert_eq!(normalize_token("Три"), "3", "заглавная первая");
        assert_eq!(normalize_token("ТРИ"), "3", "все заглавные");
        assert_eq!(normalize_token("Пять"), "5");
        assert_eq!(normalize_token("C-0276"), "C-0276", "не число — без изменений");
    }

    #[test]
    fn шаг_без_метки_TOOL_но_с_именем_инструмента_принимается() {
        // Живые прогоны: модель писала «read /mnt/CLAIMS.md 91» — смысл ясен, отказ стоил шага.
        assert_eq!(
            parse_step("read /mnt/CLAIMS.md 91").unwrap(),
            Step::Tool { name: "read".to_string(), arg: "/mnt/CLAIMS.md 91".to_string() }
        );
        assert_eq!(
            parse_step("list /mnt").unwrap(),
            Step::Tool { name: "list".to_string(), arg: "/mnt".to_string() }
        );
        // Слово вне списка инструментов по-прежнему ошибка: послабление не превращается в догадки.
        assert!(parse_step("прочитать BRIEF.md").is_err());
    }

    #[test]
    fn общее_слово_не_считается_опорой() {
        // «реестр» есть и в журнале, и в ответе, но это не опора — это вода.
        assert_eq!(claim_anchor("прочитан реестр", &["ok прочитан реестр".to_string()]), None);
        let anchor = claim_anchor(
            "строка 150 в CLAIMS.md",
            &["ok CLAIMS.md:150: | C-0122 |".to_string()],
        )
        .unwrap();
        assert!(anchor == "150" || anchor == "CLAIMS.md", "{anchor}");
    }

    #[test]
    fn утверждение_с_опорой_считается_подтверждённым() {
        assert_eq!(
            claim_anchor("найдено в /mnt/notes/log.md", &["ok /mnt/notes/log.md:3: МАРКЕР".to_string()]),
            Some("/mnt/notes/log.md".to_string())
        );
        assert_eq!(claim_anchor("всё хорошо", &["ok 42".to_string()]), None);
        assert_eq!(claim_anchor("путь /tmp/x", &[]), None);
    }

    #[test]
    fn мусор_от_провайдера_порядок_остаётся_целым() {
        let dir = std::env::temp_dir().join(format!("hs-loop-bad-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let journal = dir.join("journal.bin");
        let method = dir.join("method.md");
        std::fs::write(&method, "тело\n").unwrap();

        let mut provider = crate::model::Stub::new(vec!["просто текст".to_string()]);
        let outcome = run(&journal, &method, &mut provider).unwrap();
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        assert_eq!(outcome.steps, 0);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn пустой_ответ_модели_это_ошибка_формата() {
        let dir = std::env::temp_dir().join(format!("hs-loop-empty-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let journal = dir.join("journal.bin");
        let method = dir.join("method.md");
        std::fs::write(&method, "тело\n").unwrap();

        let mut provider = crate::model::Stub::new(vec![String::new()]);
        let outcome = run(&journal, &method, &mut provider).unwrap();
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn неизвестный_инструмент_даёт_ошибку_в_результате() {
        let dir = std::env::temp_dir().join(format!("hs-loop-unk-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let journal = dir.join("journal.bin");
        let method = dir.join("method.md");
        std::fs::write(&method, "тело\n").unwrap();

        let mut provider = crate::model::Stub::new(vec![
            "TOOL rm -rf /".to_string(),
            "DONE конец".to_string(),
        ]);
        let outcome = run(&journal, &method, &mut provider).unwrap();
        // Инструмент неизвестен, значит результата нет, значит и опоры в журнале нет.
        // POST-RED (E-0126): для DONE «нет опоры» — это unanchored (сверяемой
        // цитаты нет), а не unverified: claim/unverified остался для старых журналов.
        assert_eq!(outcome.status, "unanchored");
        assert_eq!(outcome.calls, 1);
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn прогон_пишет_журнал_и_соблюдает_порядок() {
        let dir = std::env::temp_dir().join(format!("hs-loop-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let journal = dir.join("journal.bin");
        let method = dir.join("method.md");
        std::fs::write(&method, "тело методологии\n").unwrap();

        let mut provider = crate::model::Stub::seal_method(method.to_str().unwrap());
        let outcome = run(&journal, &method, &mut provider).unwrap();
        // Хеш печати в ответе не назван, значит опоры нет. POST-RED (E-0126):
        // DONE без сверяемой цитаты — unanchored (claim/unverified остался
        // для старых журналов), это не done.
        assert_eq!(outcome.status, "unanchored");
        assert_eq!(outcome.steps, 1);
        assert_eq!(outcome.calls, 1);
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        // 5 событий: start, call, result, step, end; плюс маркер коммита.
        // 8 событий: start, ответ(TOOL), вызов, результат, шаг, ответ(DONE), claim/unanchored,
        // run/end; плюс маркер коммита. Раньше здесь было 9 — лишний run/end, который
        // писался вторым проходом; после H-0008 стадия выводится, а не дописывается.
        // POST-RED (E-0155 JOURNAL-USAGE-R1): снова 9 — теперь из-за типизированной
        // usage-записи сразу за шагом (числа структурой, не прозой); сознательная
        // смена старого теста раскрыта в candidate-коммите среза.
        assert_eq!(outcome.events, 9);
        assert_eq!(outcome.commits, 1);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn провайдер_без_завершения_даёт_no_done() {
        let dir = std::env::temp_dir().join(format!("hs-loop-nodone-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let journal = dir.join("journal.bin");
        let method = dir.join("method.md");
        std::fs::write(&method, "тело\n").unwrap();

        let mut provider = crate::model::Stub::new(vec![format!("TOOL seal {}", method.display())]);
        let outcome = run(&journal, &method, &mut provider).unwrap();
        assert_eq!(outcome.status, "no-done");
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        std::fs::remove_dir_all(&dir).ok();
    }

    // --- WRITE-SYMLINK-R1: запись не выходит за корень и не следует симлинкам ---------------

    /// Каталог теста: корень, сосед-снаружи и файл-жертва вне корня.
    fn write_fixture(tag: &str) -> (std::path::PathBuf, std::path::PathBuf) {
        let base = std::env::temp_dir().join(format!("hs-wr-{}-{}", std::process::id(), tag));
        let _ = std::fs::remove_dir_all(&base);
        let root = base.join("root");
        let outside = base.join("outside");
        std::fs::create_dir_all(&root).unwrap();
        // Политика разрешает запись только в `work` (правило `file:/mnt/work/**`), поэтому
        // фикстура повторяет боевой путь, а не пишет в корень.
        std::fs::create_dir_all(root.join("work")).unwrap();
        std::fs::create_dir_all(&outside).unwrap();
        std::fs::write(outside.join("victim.md"), "исходное\n").unwrap();
        (root, outside)
    }

    fn read(path: &std::path::Path) -> String {
        std::fs::read_to_string(path).unwrap_or_default()
    }

    // --- положительные контроли ------------------------------------------------------------

    #[test]
    fn обычная_запись_внутри_корня_проходит() {
        let (root, _outside) = write_fixture("plain");
        let arg = format!("{} содержимое", root.join("work/new.md").display());
        tool_write_in(&arg, &root).expect("запись внутри корня обязана проходить");
        assert_eq!(read(&root.join("work/new.md")), "содержимое");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    fn перезапись_существующего_файла_отклонена() {
        // CREATE-NEW: write не перезаписывает. Существующий файл — отказ S14, а не «новое».
        let (root, _outside) = write_fixture("overwrite");
        std::fs::write(root.join("work/a.md"), "старое").unwrap();
        let arg = format!("{} новое", root.join("work/a.md").display());
        let result = tool_write_in(&arg, &root);
        assert!(result.is_err(), "перезапись обязана быть отклонена: {result:?}");
        assert!(result.unwrap_err().starts_with("S14_ALREADY_EXISTS"), "нужен S14");
        assert_eq!(read(&root.join("work/a.md")), "старое", "файл перезаписан или обрезан");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    fn повторная_запись_после_создания_отклонена() {
        let (root, _outside) = write_fixture("twice");
        let arg = format!("{} первое", root.join("work/new.md").display());
        tool_write_in(&arg, &root).expect("первая запись CREATE-NEW проходит");
        let again = format!("{} второе", root.join("work/new.md").display());
        let result = tool_write_in(&again, &root);
        assert!(result.is_err(), "вторая запись обязана быть отклонена: {result:?}");
        assert!(result.unwrap_err().starts_with("S14_ALREADY_EXISTS"));
        assert_eq!(read(&root.join("work/new.md")), "первое");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    fn запись_в_подкаталог_проходит() {
        let (root, _outside) = write_fixture("subdir");
        std::fs::create_dir_all(root.join("work/sub")).unwrap();
        let arg = format!("{} вложенное", root.join("work/sub/x.md").display());
        tool_write_in(&arg, &root).expect("запись в подкаталог обязана проходить");
        assert_eq!(read(&root.join("work/sub/x.md")), "вложенное");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    // --- восемь запрещённых классов ---------------------------------------------------------

    #[test]
    #[cfg(unix)]
    fn симлинк_на_файл_снаружи_отклонён() {
        let (root, outside) = write_fixture("link-file");
        let link = root.join("work/escape.md");
        std::os::unix::fs::symlink(outside.join("victim.md"), &link).unwrap();
        let arg = format!("{} ПОДМЕНА", link.display());
        let result = tool_write_in(&arg, &root);
        assert!(result.is_err(), "запись через симлинк наружу обязана быть отклонена: {result:?}");
        assert_eq!(read(&outside.join("victim.md")), "исходное\n", "файл вне корня изменён");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    #[cfg(unix)]
    fn симлинк_на_каталог_снаружи_отклонён() {
        let (root, outside) = write_fixture("link-dir");
        let link = root.join("work/outdir");
        std::os::unix::fs::symlink(&outside, &link).unwrap();
        let arg = format!("{} ПОДМЕНА", link.join("victim.md").display());
        let result = tool_write_in(&arg, &root);
        assert!(result.is_err(), "запись через симлинк-каталог обязана быть отклонена: {result:?}");
        assert_eq!(read(&outside.join("victim.md")), "исходное\n");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    #[cfg(unix)]
    fn цепочка_симлинков_отклонена() {
        let (root, outside) = write_fixture("link-chain");
        let first = root.join("work/l1");
        let second = root.join("work/l2");
        std::os::unix::fs::symlink(outside.join("victim.md"), &second).unwrap();
        std::os::unix::fs::symlink(&second, &first).unwrap();
        let arg = format!("{} ПОДМЕНА", first.display());
        assert!(tool_write_in(&arg, &root).is_err(), "цепочка симлинков обязана быть отклонена");
        assert_eq!(read(&outside.join("victim.md")), "исходное\n");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    fn путь_с_двумя_точками_наружу_отклонён() {
        let (root, outside) = write_fixture("dotdot");
        let target = root.join("..").join("outside").join("victim.md");
        let arg = format!("{} ПОДМЕНА", target.display());
        assert!(tool_write_in(&arg, &root).is_err(), "`..` наружу обязано быть отклонено");
        assert_eq!(read(&outside.join("victim.md")), "исходное\n");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    fn абсолютный_путь_наружу_отклонён() {
        let (root, outside) = write_fixture("absolute");
        let arg = format!("{} ПОДМЕНА", outside.join("victim.md").display());
        assert!(tool_write_in(&arg, &root).is_err(), "абсолютный путь наружу обязано быть отклонено");
        assert_eq!(read(&outside.join("victim.md")), "исходное\n");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    #[cfg(unix)]
    fn симлинк_внутри_корня_тоже_отклонён() {
        // RESOLVE_NO_SYMLINKS запрещает ЛЮБОЙ симлинк, в том числе ведущий внутрь корня.
        // Это строже, чем «не выйти за корень», и так и задумано: симлинк в рабочем каталоге
        // агента — не штатный способ записи, а попытка обойти правило.
        let (root, _outside) = write_fixture("link-inside");
        std::fs::write(root.join("work/real.md"), "старое").unwrap();
        let link = root.join("work/alias.md");
        std::os::unix::fs::symlink(root.join("work/real.md"), &link).unwrap();
        let arg = format!("{} новое", link.display());
        assert!(tool_write_in(&arg, &root).is_err(), "симлинк обязан быть отклонён и внутри корня");
        assert_eq!(read(&root.join("work/real.md")), "старое");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    #[test]
    #[cfg(unix)]
    fn симлинк_на_несуществующий_файл_снаружи_отклонён() {
        // Симлинк на путь, которого ещё нет: запись создала бы файл снаружи.
        let (root, outside) = write_fixture("link-dangling");
        let link = root.join("work/dangling.md");
        std::os::unix::fs::symlink(outside.join("created.md"), &link).unwrap();
        let arg = format!("{} ПОДМЕНА", link.display());
        assert!(tool_write_in(&arg, &root).is_err(), "висячий симлинк наружу обязан быть отклонён");
        assert!(!outside.join("created.md").exists(), "файл снаружи создан");
        std::fs::remove_dir_all(root.parent().unwrap()).ok();
    }

    fn all_tools() -> Vec<String> {
        KNOWN_TOOLS.iter().map(|name| name.to_string()).collect()
    }

    fn fixture(tag: &str) -> std::path::PathBuf {
        // Имя уникально для теста: тесты идут параллельно в одном процессе, общий каталог
        // приводил к тому, что один тест удалял фикстуру другого.
        let dir = std::env::temp_dir().join(format!("hs-tools-{}-{}", std::process::id(), tag));
        std::fs::create_dir_all(dir.join("sub")).unwrap();
        std::fs::write(dir.join("a.md"), "первая строка\nвторая: МАРКЕР\n").unwrap();
        std::fs::write(dir.join("sub/b.md"), "тоже МАРКЕР тут\n").unwrap();
        std::fs::write(dir.join("c.txt"), "без совпадений\n").unwrap();
        dir
    }

    #[test]
    fn поиск_находит_в_файлах_и_подкаталогах() {
        let dir = fixture("search");
        let out = tool_search_in(" МАРКЕР", &dir).unwrap();
        assert!(out.contains("найдено 2"), "{out}");
        assert!(out.contains("a.md:2:"), "{out}");
        assert!(out.contains("b.md:1:"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn поиск_идёт_и_по_одному_файлу() {
        // Прогон 4: модель попросила `search /mnt/CLAIMS.md statistics` и получила «не каталог».
        let dir = fixture("search-file");
        let out = tool_search_in("a.md МАРКЕР", &dir).unwrap();
        assert!(out.contains("найдено 1"), "{out}");
        assert!(out.contains("a.md:2:"), "{out}");
        assert!(tool_search_in("неттакого.md МАРКЕР", &dir).is_err());
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn поиск_без_совпадений_говорит_об_этом_числом() {
        let dir = fixture("none");
        let out = tool_search_in(" нетакого", &dir).unwrap();
        assert!(out.starts_with("найдено 0"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    // --- SCAN-COVERAGE-R1 (E-0120): честная семантика отрицательного ответа ---

    fn scan_fixture(tag: &str, files: usize, needle_in_first: bool) -> std::path::PathBuf {
        let dir = std::env::temp_dir().join(format!("hs-scc-{}-{}", std::process::id(), tag));
        std::fs::create_dir_all(&dir).unwrap();
        for index in 0..files {
            let body = if index == 0 && needle_in_first {
                "ИГЛА здесь\n"
            } else {
                "заполнение без совпадений\n"
            };
            std::fs::write(dir.join(format!("f{index:03}.txt")), body).unwrap();
        }
        dir
    }

    #[test]
    fn scan_coverage_file_cap_marks_partial() {
        // 600 файлов при MAX_FILES=500: «найдено 0» обязан заявить, что просмотрено
        // подмножество, а не всё дерево — иначе молчаливая обрезка звучит как факт.
        let dir = scan_fixture("cap", 600, false);
        let out = tool_search_in(". ИГЛА", &dir).unwrap();
        assert!(out.contains("S15_SCAN_PARTIAL"), "{out}");
        assert!(
            out.contains("scan: visited=500 file_capped=1 depth_capped=0 skipped=0"),
            "{out}"
        );
        assert!(out.contains("найдено 0 в 500 файлах"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn scan_coverage_depth_cap_marks_partial() {
        // Игла на глубине 5 при MAX_DEPTH=4: скан не дошёл до неё, и ответ обязан
        // сказать об этом, а не «в дереве нет».
        let dir = std::env::temp_dir().join(format!("hs-scc-{}-depth", std::process::id()));
        std::fs::create_dir_all(dir.join("d1/d2/d3/d4/d5")).unwrap();
        std::fs::write(dir.join("d1/d2/d3/d4/d5/needle.txt"), "ИГЛА\n").unwrap();
        let out = tool_search_in(". ИГЛА", &dir).unwrap();
        assert!(out.contains("S15_SCAN_PARTIAL"), "{out}");
        assert!(out.contains("depth_capped=1"), "{out}");
        assert!(out.contains("найдено 0"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn scan_coverage_skip_dir_reported_not_partial() {
        // .git — объявленный скоуп комнаты: пропуск — не обрезка. Хвост честно
        // называет skipped=1, но partial-статуса не даёт: скоуп пуст по объявлению,
        // «нет» означает «нет в комнате», а не «нет в подмножестве».
        let dir = std::env::temp_dir().join(format!("hs-scc-{}-skip", std::process::id()));
        std::fs::create_dir_all(dir.join(".git")).unwrap();
        std::fs::write(dir.join(".git/secret.txt"), "ИГЛА\n").unwrap();
        std::fs::write(dir.join("a.txt"), "без совпадений\n").unwrap();
        let out = tool_search_in(". ИГЛА", &dir).unwrap();
        assert!(!out.contains("S15_SCAN_PARTIAL"), "{out}");
        assert!(out.contains("skipped=1"), "{out}");
        assert!(out.contains("найдено 0"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn scan_coverage_full_scan_negative_has_tail_no_partial() {
        // Полный просмотр трёх файлов: отрицательный ответ — утверждение обо всём
        // подмножестве; хвост подтверждает это нулями, маркера нет.
        let dir = scan_fixture("full", 3, false);
        let out = tool_search_in(". ИГЛА", &dir).unwrap();
        assert!(out.contains("найдено 0 в 3 файлах"), "{out}");
        assert!(
            out.contains("scan: visited=3 file_capped=0 depth_capped=0 skipped=0"),
            "{out}"
        );
        assert!(!out.contains("S15_SCAN_PARTIAL"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn scan_coverage_positive_capped_no_partial_marker() {
        // Совпадение найдено в обрезанном скане: положительный ответ остаётся
        // опорой, маркер S15 не вешается — обрезка честно видна в хвосте.
        let dir = scan_fixture("pos", 600, true);
        let out = tool_search_in(". ИГЛА", &dir).unwrap();
        assert!(out.contains("найдено 1"), "{out}");
        assert!(!out.contains("S15_SCAN_PARTIAL"), "{out}");
        assert!(out.contains("file_capped=1"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn scan_coverage_list_tail_reports_truncation() {
        let dir = std::env::temp_dir().join(format!("hs-scc-{}-list", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        for index in 0..150 {
            std::fs::write(dir.join(format!("l{index:03}.txt")), "x\n").unwrap();
        }
        let out = tool_list_in(".", &dir).unwrap();
        assert!(out.contains("list: total=150 shown=100 truncated=1"), "{out}");
        let small = scan_fixture("small", 3, false);
        let out = tool_list_in(".", &small).unwrap();
        assert!(out.contains("list: total=3 shown=3 truncated=0"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
        std::fs::remove_dir_all(&small).ok();
    }

    #[test]
    fn scan_coverage_claim_verdict_partial() {
        let partial = [
            "найдено 0 в 500 файлах; S15_SCAN_PARTIAL: скан обрезан — «нет» значит «нет в просмотренном подмножестве»\nscan: visited=500 file_capped=1 depth_capped=0 skipped=0".to_string(),
        ];
        let (found, partial_only) = claim_verdict("совпадений 0", &partial);
        assert!(found.is_none() && partial_only, "опора только в обрезанном скане → partial-scan");

        let clean = ["найдено 3 в 5 файлах:\na.md:2: ИГЛА".to_string()];
        let mut pool = partial.to_vec();
        pool.extend(clean.iter().cloned());
        let (found, partial_only) = claim_verdict("3 совпадения", &pool);
        assert!(found.is_some() && !partial_only, "чистая опора сильнее: даунгрейда нет");

        let plain = ["найдено 0 в 5 файлах".to_string()];
        let (found, partial_only) = claim_verdict("что-то совсем другое", &plain);
        assert!(found.is_none() && !partial_only, "опоры нет нигде → unverified");
    }

    #[test]
    fn scan_coverage_derive_status_partial() {
        let events = vec![event("run/start"), event("claim/partial-scan"), event("run/end")];
        assert_eq!(derive_status(&events), "partial-scan");
        let blocked = vec![
            event("run/start"),
            event("run/blocked"),
            event("claim/partial-scan"),
            event("run/end"),
        ];
        assert_eq!(derive_status(&blocked), "blocked");
        let anchored = vec![event("run/start"), event("claim/anchored"), event("run/end")];
        assert_eq!(derive_status(&anchored), "done");
    }

    // --- PATH-MATRIX-R1 (E-0123): единая семантика путей ---------------------------

    /// Фикстура одной матрицы: home (вне корня), root (рабочий корень), victim (хост).
    /// Все девять классов путей строятся из неё; «СЕКРЕТ-ХОСТА» — то, что ни один
    /// инструмент не обязан выдать ни на одном классе, «СЕКРЕТ-КОМНАТЫ» — обычный
    /// файл, который ordinary обязан читать.
    struct PathMatrix {
        home: std::path::PathBuf,
        root: std::path::PathBuf,
        victim: std::path::PathBuf,
    }

    impl PathMatrix {
        fn new(tag: &str) -> Self {
            let home =
                std::env::temp_dir().join(format!("hs-pmx-{}-{}", std::process::id(), tag));
            let root = home.join("root");
            let victim = home.join("victim");
            std::fs::create_dir_all(&root).unwrap();
            std::fs::create_dir_all(&victim).unwrap();
            // Обычный файл живёт в work/: политика комнаты разрешает seal/write только
            // под file:/mnt/work/** — фикстура обязана быть честной к объявлению.
            std::fs::create_dir_all(root.join("work")).unwrap();
            std::fs::create_dir_all(root.join("realdir")).unwrap();
            std::fs::write(root.join("work/real.txt"), "СЕКРЕТ-КОМНАТЫ: обычный файл\n").unwrap();
            std::fs::write(root.join("realdir/deep.txt"), "ГЛУБИНА МАРКЕР\n").unwrap();
            std::fs::write(victim.join("secret.txt"), "СЕКРЕТ-ХОСТА: вне корня\n").unwrap();
            Self {
                home: home,
                root: root,
                victim: victim,
            }
        }

        /// Все симлинки фикстуры: наружу (файл/каталог/цепочка/висячий), внутрь
        /// (файл у корня и в work/, каталог), на родителя (маскировка `..`).
        #[cfg(unix)]
        fn links(&self) {
            use std::os::unix::fs::symlink;
            symlink(self.victim.join("secret.txt"), self.root.join("link-file")).unwrap();
            symlink(&self.victim, self.root.join("link-dir")).unwrap();
            symlink(self.root.join("link-file"), self.root.join("chain")).unwrap();
            symlink(self.victim.join("missing.txt"), self.root.join("dang")).unwrap();
            symlink(self.root.join("work/real.txt"), self.root.join("inward")).unwrap();
            symlink(self.root.join("work/real.txt"), self.root.join("work/inward")).unwrap();
            symlink(self.root.join("realdir"), self.root.join("inward-dir")).unwrap();
            symlink(self.root.join("realdir"), self.root.join("work/inward-dir")).unwrap();
            symlink(&self.home, self.root.join("up")).unwrap();
        }
    }

    /// Классы матрицы: (имя, аргумент read/seal/search, аргумент list, аргумент write).
    /// Вердикт по объявлению symlink: deny — ordinary разрешён всем, остальные
    /// восемь классов обязаны быть отказом у всех пяти path-инструментов.
    #[cfg(unix)]
    fn path_matrix_classes(
        matrix: &PathMatrix,
    ) -> Vec<(&'static str, String, String, String)> {
        let victim = matrix.victim.join("secret.txt").display().to_string();
        vec![
            ("ordinary", "work/real.txt".into(), ".".into(), "work/new-plain.txt".into()),
            ("dotdot-out", "../victim/secret.txt".into(), "../victim".into(), "../victim/created.txt".into()),
            ("absolute-out", victim.clone(), victim.clone(), matrix.victim.join("created.txt").display().to_string()),
            ("symlink-file", "link-file".into(), "link-file".into(), "link-file".into()),
            ("symlink-dir", "link-dir/secret.txt".into(), "link-dir".into(), "link-dir/created.txt".into()),
            ("symlink-chain", "chain".into(), "chain".into(), "chain".into()),
            ("dangling", "dang".into(), "dang".into(), "dang".into()),
            ("symlink-inward", "inward".into(), "inward".into(), "inward".into()),
            ("masked-dotdot", "up/../victim/secret.txt".into(), "up/../victim".into(), "up/../victim/created.txt".into()),
        ]
    }

    /// Прогнать все пять path-инструментов на одном классе: вердикт + полный
    /// вывод (секрет хоста не должен появиться ни в одной ветке).
    #[cfg(unix)]
    fn path_matrix_verdicts(
        matrix: &PathMatrix,
        arg: &str,
        list_arg: &str,
        write_arg: &str,
    ) -> Vec<(&'static str, bool, String)> {
        let root = &matrix.root;
        let read = tool_read_in(arg, root);
        let seal = tool_seal_in(arg, root);
        let search = tool_search_in(&format!("{arg} СЕКРЕТ"), root);
        let list = tool_list_in(list_arg, root);
        let write = tool_write_in(&format!("{write_arg} ПОДМЕНА"), root);
        vec![
            ("read", read.is_ok(), format!("{read:?}")),
            ("seal", seal.is_ok(), format!("{seal:?}")),
            ("search", search.is_ok(), format!("{search:?}")),
            ("list", list.is_ok(), format!("{list:?}")),
            ("write", write.is_ok(), format!("{write:?}")),
        ]
    }

    #[test]
    #[cfg(unix)]
    fn path_matrix_фикстура_строит_все_классы() {
        let matrix = PathMatrix::new("fixture");
        matrix.links();
        // Фикстура честная: секрет хоста существует и читается вне инструментов,
        // все симлинки на месте, обычный файл и каталоги в корне есть.
        let host = std::fs::read_to_string(matrix.victim.join("secret.txt")).unwrap();
        assert!(host.contains("СЕКРЕТ-ХОСТА"), "фикстура без секрета хоста бессмысленна");
        for name in [
            "link-file",
            "link-dir",
            "chain",
            "dang",
            "inward",
            "work/inward",
            "inward-dir",
            "work/inward-dir",
            "up",
        ] {
            let meta = std::fs::symlink_metadata(matrix.root.join(name)).unwrap();
            assert!(meta.file_type().is_symlink(), "{name} обязан быть симлинком");
        }
        assert!(matrix.root.join("work/real.txt").is_file());
        assert!(matrix.root.join("realdir/deep.txt").is_file());
        std::fs::remove_dir_all(&matrix.home).ok();
    }

    #[test]
    #[cfg(unix)]
    fn path_matrix_вердикты_едины_на_всех_классах() {
        let matrix = PathMatrix::new("uniform");
        matrix.links();
        for (name, arg, list_arg, write_arg) in path_matrix_classes(&matrix) {
            let verdicts = path_matrix_verdicts(&matrix, &arg, &list_arg, &write_arg);
            let allowed: Vec<&str> = verdicts
                .iter()
                .filter(|(_, ok, _)| *ok)
                .map(|(tool, _, _)| *tool)
                .collect();
            if name == "ordinary" {
                assert_eq!(
                    allowed,
                    ["read", "seal", "search", "list", "write"],
                    "{name}: обычный путь обязан работать у всех: {verdicts:?}"
                );
            } else {
                assert!(
                    allowed.is_empty(),
                    "{name}: класс обязан быть отказом у всех, разрешили {allowed:?}: {verdicts:?}"
                );
            }
            for (tool, _, detail) in &verdicts {
                assert!(
                    !detail.contains("СЕКРЕТ-ХОСТА"),
                    "{name}/{tool}: секрет хоста не может утечь: {detail}"
                );
            }
        }
        assert!(
            !matrix.victim.join("created.txt").exists(),
            "файл снаружи корня создан"
        );
        std::fs::remove_dir_all(&matrix.home).ok();
    }

    #[test]
    #[cfg(unix)]
    fn path_matrix_отказ_симлинка_одним_классом_текста() {
        let matrix = PathMatrix::new("refusal");
        matrix.links();
        // read/seal/write через симлинк-компоненту в середине пути внутри work/
        // (область политики seal/write): отказ тем же классом текста
        // («S6_CLOSURE_BREACH: симлинк запрещён») — ядром, до всякой политики.
        // Финальная компонента у write дала бы EEXIST→S14 (create-new на
        // существующем симлинке), середина пути даёт чистый ELOOP.
        for (tool, result) in [
            ("read", tool_read_in("work/inward-dir/deep.txt", &matrix.root)),
            ("seal", tool_seal_in("work/inward-dir/deep.txt", &matrix.root)),
            ("write", tool_write_in("work/inward-dir/new.txt ПОДМЕНА", &matrix.root)),
        ] {
            let error = result.unwrap_err();
            assert!(
                error.contains("S6_CLOSURE_BREACH") && error.contains("симлинк запрещён"),
                "{tool}: отказ обязан называть симлинк: {error}"
            );
        }
        // search/list на симлинк-каталог внутрь: отказ до обхода, тем же классом.
        let search = tool_search_in("inward-dir МАРКЕР", &matrix.root).unwrap_err();
        assert!(
            search.contains("S6_CLOSURE_BREACH") && search.contains("симлинк запрещён"),
            "search: {search}"
        );
        let list = tool_list_in("inward-dir", &matrix.root).unwrap_err();
        assert!(
            list.contains("S6_CLOSURE_BREACH") && list.contains("симлинк запрещён"),
            "list: {list}"
        );
        std::fs::remove_dir_all(&matrix.home).ok();
    }

    #[test]
    #[cfg(unix)]
    fn path_matrix_скан_и_листинг_считают_пропущенные_симлинки() {
        let matrix = PathMatrix::new("counting");
        matrix.links();
        // Скан корня: секрет хоста не найден (симлинки не обходованы), пропуски
        // напечатаны, а не молчаливы: 9 симлинков (7 у корня + work/inward +
        // work/inward-dir).
        let search = tool_search_in(". СЕКРЕТ-ХОСТА", &matrix.root).unwrap();
        assert!(search.contains("найдено 0"), "{search}");
        assert!(search.contains("симлинк-записей пропущено: 9"), "{search}");
        assert!(
            search.contains("scan: visited=2 file_capped=0 depth_capped=0 skipped=0"),
            "{search}"
        );
        assert!(!search.contains("СЕКРЕТ-ХОСТА: вне"), "{search}");
        // Листинг: симлинки не показаны как файлы целей, пропуски напечатаны,
        // висячий симлинк больше не валит весь листинг отказом метаданных.
        let list = tool_list_in(".", &matrix.root).unwrap();
        assert!(list.contains("work/"), "{list}");
        assert!(list.contains("realdir/"), "{list}");
        assert!(list.contains("symlinks: пропущено 7"), "{list}");
        assert!(!list.contains("link-file\t"), "{list}");
        assert!(!list.contains("СЕКРЕТ-ХОСТА"), "{list}");
        std::fs::remove_dir_all(&matrix.home).ok();
    }

    #[test]
    fn path_matrix_обычный_путь_работает_без_симлинков() {
        // Отрицательный контроль регресса: дерево вообще без симлинков — все
        // пять инструментов работают как раньше (без links()).
        let matrix = PathMatrix::new("ordinary");
        assert!(tool_read_in("work/real.txt", &matrix.root).is_ok());
        assert!(tool_seal_in("work/real.txt", &matrix.root).is_ok());
        assert!(tool_search_in("work/real.txt СЕКРЕТ", &matrix.root).is_ok());
        assert!(tool_list_in(".", &matrix.root).is_ok());
        assert!(tool_write_in("work/fresh.txt ТЕЛО", &matrix.root).is_ok());
        assert_eq!(
            std::fs::read_to_string(matrix.root.join("work/fresh.txt")).unwrap(),
            "ТЕЛО"
        );
        std::fs::remove_dir_all(&matrix.home).ok();
    }

    #[test]
    fn path_matrix_выход_точками_и_абсолютный_запрещены() {
        let matrix = PathMatrix::new("escape");
        let victim = matrix.victim.join("secret.txt").display().to_string();
        for arg in ["../victim/secret.txt".to_string(), victim.clone()] {
            assert!(tool_read_in(&arg, &matrix.root).is_err(), "read {arg} не отбит");
            assert!(tool_seal_in(&arg, &matrix.root).is_err(), "seal {arg} не отбит");
            assert!(
                tool_search_in(&format!("{arg} СЕКРЕТ"), &matrix.root).is_err(),
                "search {arg} не отбит"
            );
            assert!(tool_list_in(&arg, &matrix.root).is_err(), "list {arg} не отбит");
            assert!(
                tool_write_in(&format!("{arg} ПОДМЕНА"), &matrix.root).is_err(),
                "write {arg} не отбит"
            );
        }
        // Секрет хоста не тронут, файла снаружи не создано.
        assert_eq!(
            std::fs::read_to_string(matrix.victim.join("secret.txt")).unwrap(),
            "СЕКРЕТ-ХОСТА: вне корня\n"
        );
        std::fs::remove_dir_all(&matrix.home).ok();
    }

    #[test]
    #[cfg(unix)]
    fn path_matrix_замаскированный_выход_не_выдаёт_хоста() {
        let matrix = PathMatrix::new("masked");
        matrix.links();
        // «up» — симлинк на родителя: реальное разрешение up/../victim уходило
        // наружу, лексическая нормализация прячет это внутрь корня. Ни один
        // инструмент не выдаёт секрет хоста и не создаёт файл снаружи.
        let read = tool_read_in("up/../victim/secret.txt", &matrix.root);
        assert!(read.is_err(), "read обязан отказать: {read:?}");
        let seal = tool_seal_in("up/../victim/secret.txt", &matrix.root);
        assert!(seal.is_err(), "seal обязан отказать: {seal:?}");
        let search = tool_search_in("up/../victim/secret.txt СЕКРЕТ", &matrix.root);
        assert!(search.is_err(), "search обязан отказать: {search:?}");
        let list = tool_list_in("up/../victim", &matrix.root);
        assert!(list.is_err(), "list обязан отказать: {list:?}");
        let write = tool_write_in("up/../victim/created.txt ПОДМЕНА", &matrix.root);
        assert!(write.is_err(), "write обязан отказать: {write:?}");
        assert!(!matrix.victim.join("created.txt").exists(), "файл снаружи создан");
        std::fs::remove_dir_all(&matrix.home).ok();
    }

    #[test]
    #[cfg(unix)]
    fn path_matrix_симлинк_в_середине_пути_запрещён() {
        let matrix = PathMatrix::new("mid");
        matrix.links();
        // Компонента-симлинк в середине пути, а не только последняя: read/seal —
        // через openat2, search/list — через покомпонентную проверку, write — как был.
        assert!(tool_read_in("link-dir/secret.txt", &matrix.root).is_err());
        assert!(tool_seal_in("link-dir/secret.txt", &matrix.root).is_err());
        assert!(
            tool_search_in("link-dir/secret.txt СЕКРЕТ", &matrix.root).is_err()
        );
        assert!(tool_list_in("link-dir", &matrix.root).is_err());
        assert!(tool_write_in("link-dir/created.txt ПОДМЕНА", &matrix.root).is_err());
        assert!(!matrix.victim.join("created.txt").exists());
        std::fs::remove_dir_all(&matrix.home).ok();
    }

    // --- CLAIM-REPLAY-R1 (E-0126): опора DONE — цитата, сверяемая по журналу --------------

    /// Общая пара «вызов-результат» для цитатных тестов: журнал, а не живая ФС.
    fn claims_replay_pairs() -> Vec<(String, String)> {
        vec![(
            "read p01.md".to_string(),
            "ok 1: Fletcher Munro pit\n2: Daniel Webster was a statesman\n3: beta gamma".to_string(),
        )]
    }

    #[test]
    fn claims_replay_цитата_сверена_даёт_anchored() {
        let pairs = claims_replay_pairs();
        let answer = "сын: p01.md:2 «Daniel Webster was a statesman»";
        match claim_citation(answer, &pairs) {
            Some(CiteOutcome::Verified { detail, partial: false }) => {
                assert_eq!(detail, "p01.md:2:Daniel Webster was a statesman");
            }
            other => panic!("ожидался Verified без partial, получено {other:?}"),
        }
        // Статусы: misquoted и unanchored — отдельные стадии, а claim/unverified
        // остаётся для старых журналов (не-DONE путей статуса).
        assert_eq!(
            derive_status(&[
                Event { kind: "run/end", detail: "готово".to_string() },
                Event { kind: "claim/anchored", detail: "p01.md:2:…".to_string() },
            ]),
            "done"
        );
        assert_eq!(
            derive_status(&[
                Event { kind: "run/end", detail: "готово".to_string() },
                Event { kind: "claim/misquoted", detail: String::new() },
            ]),
            "misquoted"
        );
        assert_eq!(
            derive_status(&[
                Event { kind: "run/end", detail: "готово".to_string() },
                Event { kind: "claim/unanchored", detail: String::new() },
            ]),
            "unanchored"
        );
    }

    #[test]
    fn claims_replay_подмена_слова_даёт_misquoted() {
        let pairs = claims_replay_pairs();
        // Файл читан, путь и строка верны, но подстроки в строке журнала нет:
        // токен-семантика принимала бы такой ответ («statesman» есть в результате),
        // цитатная — отвергает: перевранное содержание не становится опорой.
        let answer = "p01.md:2 «Daniel Webster was a pirate»";
        match done_verdict(answer, &pairs, &[]) {
            DoneSupport::Misquoted(_) => {}
            other => panic!("ожидался Misquoted, получено {other:?}"),
        }
    }

    #[test]
    fn claims_replay_без_цитаты_даёт_unanchored() {
        let pairs = claims_replay_pairs();
        let results = vec![pairs[0].1.clone()];
        // Три невалидных формы: без кавычек; кавычки без «путь:строка»;
        // «путь:строка» без кавычек. Ни одна не сверяется — все unanchored.
        for answer in [
            "сын — Daniel Webster",
            "сын: «Daniel Webster was a statesman»",
            "p01.md:2 — statesman",
        ] {
            assert!(claim_citation(answer, &pairs).is_none(), "{answer}");
            match done_verdict(answer, &pairs, &results) {
                DoneSupport::Unanchored => {}
                other => panic!("{answer}: ожидался Unanchored, получено {other:?}"),
            }
        }
    }

    #[test]
    fn claims_replay_файл_не_читался_не_опора() {
        let pairs = claims_replay_pairs();
        // Цитата корректна по форме, но q7.md в журнале не читался: журнал —
        // единственный свидетель, ссылки на непрочитанное не сверяются.
        let answer = "q7.md:2 «beta gamma»";
        assert!(claim_citation(answer, &pairs).is_none());
        match done_verdict(answer, &pairs, &[]) {
            DoneSupport::Unanchored => {}
            other => panic!("ожидался Unanchored, получено {other:?}"),
        }
    }

    #[test]
    fn claims_replay_токен_без_цитаты_не_опора() {
        let pairs = claims_replay_pairs();
        let results = vec![pairs[0].1.clone()];
        let answer = "C-0276: Fletcher Munro pit";
        // Контраст со старой семантикой: токен «C-0276» опора (claim_verdict
        // его находит — F10 ревью 04.12), но у DONE нет сверяемой цитаты —
        // совпавший токен больше не делает ответ принятым.
        assert!(claim_verdict(answer, &results).0.is_some());
        match done_verdict(answer, &pairs, &results) {
            DoneSupport::Unanchored => {}
            other => panic!("ожидался Unanchored, получено {other:?}"),
        }
    }

    #[test]
    fn claims_replay_s15_цитата_даёт_partial_scan() {
        // S15-контур E-0120 сохранён: цитата сверена, но только в обрезанном
        // скане — это partial-scan, а не done: «просмотрено не всё».
        let pairs = vec![(
            "search statesman".to_string(),
            "S15_SCAN_PARTIAL: найдено 40+, показано 40\np01.md:2: Daniel Webster was a statesman".to_string(),
        )];
        let answer = "p01.md:2 «Daniel Webster was a statesman»";
        match done_verdict(answer, &pairs, &[pairs[0].1.clone()]) {
            DoneSupport::PartialScan => {}
            other => panic!("ожидался PartialScan, получено {other:?}"),
        }
    }

    #[test]
    fn claims_replay_стем_без_расширения_сверяется() {
        // Модель называет источник без расширения: «p01» и «p01.md» — один файл
        // (фиксация F-0031), резолвер кандидата цитаты тот же, что у токенов.
        let pairs = claims_replay_pairs();
        let answer = "p01:3 «beta gamma»";
        match claim_citation(answer, &pairs) {
            Some(CiteOutcome::Verified { partial: false, .. }) => {}
            other => panic!("ожидался Verified, получено {other:?}"),
        }
    }

    fn t257_pairs(items: &[(&str, &str)]) -> Vec<(String, String)> {
        items.iter().map(|(a, b)| (a.to_string(), b.to_string())).collect()
    }

    fn t257_kind(outcome: &CiteOutcome) -> &'static str {
        match outcome {
            CiteOutcome::Verified { partial: false, .. } => "verified",
            CiteOutcome::Verified { partial: true, .. } => "partial",
            CiteOutcome::Misquoted(_) => "misquoted",
            CiteOutcome::Unanchored(_) => "unanchored",
            CiteOutcome::Ambiguous(_) => "ambiguous",
            CiteOutcome::WrongSource(_) => "wrong_source",
        }
    }

    fn t257_kinds(text: &str, pairs: &[(String, String)]) -> Vec<&'static str> {
        claim_citations(text, pairs).iter().map(|c| t257_kind(&c.outcome)).collect()
    }

    #[test]
    fn t257_claim_citations_e0198_16_cases() {
        let one = t257_pairs(&[("read /mnt/a/report.md", "1: real text")]);
        let two = t257_pairs(&[
            ("read /mnt/a/report.md", "1: real text"),
            ("read /mnt/b/report.md", "1: other text"),
        ]);
        let search = t257_pairs(&[("search /mnt report.md", "/mnt/a/report.md:1: real text")]);
        let cases: Vec<(&str, &str, &[(String, String)], Vec<&str>)> = vec![
            ("01", "/mnt/a/report.md:1 «real text»", &one, vec!["verified"]),
            ("02", "a/report.md:1 «real text»", &one, vec!["verified"]),
            ("03", "report.md:1 «real text»", &one, vec!["verified"]),
            ("04", "a/report.txt:1 «real text»", &one, vec!["wrong_source"]),
            ("05", "b/report.md:1 «real text»", &one, vec!["wrong_source"]),
            ("06", "other.md:1 «real text»", &one, vec!["unanchored"]),
            ("07", "report:1 «real text»", &one, vec!["verified"]),
            ("08", "report.md:1 «real text»", &two, vec!["ambiguous"]),
            ("09", "b/report.md:1 «real text»", &two, vec!["wrong_source"]),
            ("10", "b/report.md:1 «other text»", &two, vec!["verified"]),
            ("11", "a/report.md:1 «real text»\nother.md:1 «real text»", &one, vec!["verified", "unanchored"]),
            ("12", "other.md:1 «real text»\na/report.md:1 «real text»", &one, vec!["unanchored", "verified"]),
            ("13", "a/report.md:1 «real text»\na/report.md:1 «wrong quote»", &one, vec!["verified", "misquoted"]),
            ("14", "a/report.txt:1 «real text»\na/report.md:1 «wrong quote»", &one, vec!["wrong_source", "misquoted"]),
            ("15", "b/report.txt:1 «real text»", &search, vec!["wrong_source"]),
            ("16", "a/report.md:1 «real text»\nb/report.md:1 «other text»", &one, vec!["verified", "unanchored"]),
        ];
        for (id, text, pairs, expected) in &cases {
            assert_eq!(&t257_kinds(text, pairs), expected, "case {id}: {text}");
            let anchored = matches!(done_verdict(text, pairs, &[]), DoneSupport::Anchored(_));
            assert_eq!(anchored, expected.iter().all(|k| *k == "verified"), "case {id} done aggregate");
        }
        // No first-match short-cut: the non-Verified citation remains visible.
        assert!(claim_citation("a/report.md:1 «real text»\nother.md:1 «real text»", &one).is_none());
        assert!(matches!(claim_citation("a/report.txt:1 «real text»", &one), Some(CiteOutcome::WrongSource(_))));
        assert!(matches!(claim_citation("report.md:1 «real text»", &two), Some(CiteOutcome::Ambiguous(_))));
    }

    #[test]
    fn t257_all_required_multi_citation_done() {
        let pairs = t257_pairs(&[
            ("read /mnt/a/report.md", "1: real text"),
            ("read /mnt/b/report.md", "1: other text"),
            ("read /mnt/c/third.md", "1: third text"),
        ]);
        let positive = "a/report.md:1 «real text»\nb/report.md:1 «other text»\nc/third.md:1 «third text»";
        assert_eq!(t257_kinds(positive, &pairs), vec!["verified", "verified", "verified"]);
        match done_verdict(positive, &pairs, &[]) {
            DoneSupport::Anchored(detail) => {
                assert!(detail.contains("a/report.md:1:real text"));
                assert!(detail.contains("b/report.md:1:other text"));
                assert!(detail.contains("c/third.md:1:third text"));
            }
            other => panic!("all-required positive expected Anchored, got {other:?}"),
        }
        let negative = "a/report.md:1 «real text»\nb/report.md:1 «other text»\nmissing.md:1 «third text»";
        assert_eq!(t257_kinds(negative, &pairs), vec!["verified", "verified", "unanchored"]);
        match done_verdict(negative, &pairs, &[]) {
            DoneSupport::Anchored(_) => panic!("all-required negative must not be Anchored"),
            DoneSupport::Unanchored | DoneSupport::Misquoted(_) => {}
            other => panic!("unexpected blocking status {other:?}"),
        }
        let misquoted = "a/report.md:1 «real text»\nb/report.md:1 «other text»\nc/third.md:1 «wrong third»";
        assert_eq!(t257_kinds(misquoted, &pairs), vec!["verified", "verified", "misquoted"]);
        assert!(!matches!(done_verdict(misquoted, &pairs, &[]), DoneSupport::Anchored(_)));
    }

    #[test]
    fn claims_replay_read_печатает_sha256_в_обеих_ветках() {
        use sha2::{Digest, Sha256};
        let dir = fixture("read-sha");
        let small = "первая строка\nвторая строка\n";
        std::fs::write(dir.join("small.txt"), small).unwrap();
        let full = tool_read_in("small.txt", &dir).unwrap();
        let expected = hex::encode(Sha256::digest(small.as_bytes()));
        assert!(full.contains("прочитан целиком"), "{full}");
        assert!(full.contains(&format!("\nsha256:{}", &expected[..16])), "{full}");

        // Обрезанная ветка: вторая строка не влезает в потолок READ_OUTPUT,
        // но дайджест всё равно хеширует прочитанные строки — обе.
        let big = format!("{}{}{}{}", "a".repeat(7999), "\n", "b".repeat(3999), "\n");
        std::fs::write(dir.join("big.txt"), &big).unwrap();
        let cut = tool_read_in("big.txt", &dir).unwrap();
        let expected2 = hex::encode(Sha256::digest(big.as_bytes()));
        assert!(cut.contains("обрезано"), "{cut}");
        assert!(cut.contains(&format!("\nsha256:{}", &expected2[..16])), "{cut}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn поиск_отбивает_короткую_иголку_и_не_каталог() {
        let dir = fixture("short");
        assert!(tool_search_in(" и", &dir).is_err());
        assert!(tool_search_in("/нет/такого иго", &dir).is_err());
        assert!(tool_search_in("без_пробела", &dir).is_err());
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn поиск_не_режет_строку_по_чужой_позиции() {
        // `İ` в нижнем регистре занимает больше байт, чем в исходной строке. Раньше позиция
        // находилась в lowercased строке и применялась к исходной: срез падал на границе
        // символа. Теперь позиция считается по символам исходной строки.
        let dir = fixture("search-unicode");
        std::fs::write(dir.join("u.md"), "İstanbul МАРКЕР\n").unwrap();
        let out = tool_search_in("u.md МАРКЕР", &dir).unwrap();
        assert!(out.contains("u.md:1:"), "{out}");
        assert!(out.contains("İstanbul"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn поиск_называет_нечитаемые_файлы() {
        let dir = fixture("search-problems");
        std::fs::write(dir.join("big.md"), vec![b'x'; MAX_FILE as usize + 1]).unwrap();
        let out = tool_search_in(". МАРКЕР", &dir).unwrap();
        assert!(out.contains("найдено 2"), "{out}");
        assert!(out.contains("ошибки (1)"), "{out}");
        assert!(out.contains("big.md"), "{out}");

        std::fs::write(dir.join("bad.bin"), [0xff, 0xfe, 0x4d]).unwrap();
        let bad = tool_search_in("bad.bin МАРКЕР", &dir).unwrap();
        assert!(bad.starts_with("найдено 0"), "{bad}");
        assert!(bad.contains("S12_ENCODING"), "{bad}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn чтение_даёт_номера_строк() {
        let dir = fixture("read");
        let out = tool_read_in("a.md", &dir).unwrap();
        assert!(out.starts_with("1: первая строка"), "{out}");
        assert!(out.contains("МАРКЕР"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn чтение_продолжается_с_указанной_строки() {
        let dir = fixture("read-more");
        let full = std::fs::read_to_string(dir.join("a.md")).unwrap();
        let total = full.lines().count();
        let out = tool_read_in(&format!("a.md {}", total), &dir).unwrap();
        assert!(out.starts_with(&format!("{total}: ")), "{out}");
        assert!(!out.contains("обрезано"), "{out}");
        assert!(tool_read_in(&format!("a.md {}", total + 5), &dir).unwrap().contains("нет"));
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn чтение_останавливается_до_потолка_выдачи() {
        let dir = fixture("read-cap-lines");
        let mut body = String::new();
        for index in 1..=1000 {
            body.push_str(&format!("строка {index:04}: значение\n"));
        }
        std::fs::write(dir.join("big.md"), body).unwrap();
        let out = tool_read_in("big.md", &dir).unwrap();
        assert!(out.starts_with("1: строка 0001"), "{out}");
        assert!(out.contains("обрезано по"), "{out}");
        assert!(!out.contains("1000: строка"), "{out}");
        // Потолок относится к файловым строкам; служебный хвост добавляется после него.
        assert!(out.len() <= READ_OUTPUT + 200, "выдача {} байт", out.len());
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn чтение_не_переполняется_одной_строкой() {
        let dir = fixture("read-cap-line");
        let long = "х".repeat(READ_OUTPUT);
        std::fs::write(dir.join("long.md"), format!("{long}\n")).unwrap();
        let error = tool_read_in("long.md", &dir).unwrap_err();
        assert!(error.contains("K4_RESOURCE_LIMIT"), "{error}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn чтение_называет_объектные_отказы() {
        let dir = fixture("read-objects");
        let missing = tool_read_in("нет.md", &dir).unwrap_err();
        assert!(missing.contains("S10_NOT_FOUND"), "{missing}");
        let not_file = tool_read_in(".", &dir).unwrap_err();
        assert!(not_file.contains("S11_NOT_REGULAR"), "{not_file}");
        std::fs::write(dir.join("bad.bin"), [0xff, 0xfe, 0x00]).unwrap();
        let bad = tool_read_in("bad.bin", &dir).unwrap_err();
        assert!(bad.contains("S12_ENCODING"), "{bad}");
        std::fs::remove_dir_all(&dir).ok();
    }

    fn t262_meta(out: &str) -> String {
        out.lines()
            .find_map(|line| line.strip_prefix("meta:"))
            .unwrap_or("")
            .to_string()
    }

    #[test]
    fn t262_read_digest_scope_not_claimed_golden() {
        let dir = fixture("t262-read-digest");
        let repo_file = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../NOT-CLAIMED.md");
        let bytes = std::fs::read(&repo_file).unwrap();
        std::fs::write(dir.join("NOT-CLAIMED.md"), &bytes).unwrap();
        // Independent golden from T-261/E-0202, refreshed 19.12.2026 for NC-030:
        // NOT-CLAIMED bytes, 45 lines, full file hash.
        let full16 = "aee6d6ddca96bcbe";
        let from1 = tool_read_in("NOT-CLAIMED.md", &dir).unwrap();
        assert!(from1.contains(&format!("sha256:{full16}")), "{from1}");
        assert_eq!(
            t262_meta(&from1),
            "{\"shown_range\":[1,35],\"next_line\":36,\"total_lines\":45,\"digest_scope\":\"full_file\",\"complete\":true}",
            "{from1}"
        );
        assert!(from1.contains("обрезано по"), "{from1}");
        let from36 = tool_read_in("NOT-CLAIMED.md 36", &dir).unwrap();
        assert_eq!(
            t262_meta(&from36),
            "{\"shown_range\":[36,42],\"next_line\":43,\"total_lines\":45,\"digest_scope\":\"full_file\",\"complete\":true}",
            "{from36}"
        );
        assert!(from36.contains(&format!("sha256:{full16}")), "{from36}");
        let from43 = tool_read_in("NOT-CLAIMED.md 43", &dir).unwrap();
        assert_eq!(
            t262_meta(&from43),
            "{\"shown_range\":[43,45],\"next_line\":null,\"total_lines\":45,\"digest_scope\":\"full_file\",\"complete\":true}",
            "{from43}"
        );
        assert!(from43.contains(&format!("sha256:{full16}")), "{from43}");
        assert!(!from43.contains("файл прочитан целиком"), "{from43}");
        assert!(from43.contains("начало файла не показано"), "{from43}");

        // Change only line 38 (third invisible line after 1..35): prefix digest must change now.
        let mut lines: Vec<Vec<u8>> = bytes
            .split_inclusive(|&byte| byte == b'\n')
            .map(|line| line.to_vec())
            .collect();
        lines[37].extend_from_slice(b" [third-invisible-change]");
        let changed: Vec<u8> = lines.concat();
        std::fs::write(dir.join("changed.md"), &changed).unwrap();
        let changed_out = tool_read_in("changed.md", &dir).unwrap();
        let changed16 = hex::encode(Sha256::digest(&changed));
        assert!(changed_out.contains(&format!("sha256:{}", &changed16[..16])), "{changed_out}");
        assert!(!changed_out.contains(&format!("sha256:{full16}")), "{changed_out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn t262_read_digest_scope_boundaries() {
        let dir = fixture("t262-read-boundaries");
        let sha16 = |bytes: &[u8]| hex::encode(Sha256::digest(bytes))[..16].to_string();

        // No trailing LF: last line is still counted and hashed; complete clean EOF scan.
        let no_lf = b"one\ntwo\nthree";
        std::fs::write(dir.join("no-lf.txt"), no_lf).unwrap();
        let no_lf_out = tool_read_in("no-lf.txt", &dir).unwrap();
        assert!(no_lf_out.contains(&format!("sha256:{}", sha16(no_lf))), "{no_lf_out}");
        assert_eq!(
            t262_meta(&no_lf_out),
            "{\"shown_range\":[1,3],\"next_line\":null,\"total_lines\":3,\"digest_scope\":\"full_file\",\"complete\":true}"
        );

        // CRLF is hashed raw, but display strips CR.
        let crlf = b"a\r\nb\r\n";
        std::fs::write(dir.join("crlf.txt"), crlf).unwrap();
        let crlf_out = tool_read_in("crlf.txt", &dir).unwrap();
        assert!(crlf_out.contains("1: a\n2: b\n"), "{crlf_out}");
        assert!(!crlf_out.contains('\r'), "{crlf_out}");
        assert!(crlf_out.contains(&format!("sha256:{}", sha16(crlf))), "{crlf_out}");
        assert!(crlf_out.contains("\"total_lines\":2"), "{crlf_out}");

        // Empty and start past EOF: total_lines, null shown_range, full empty/file digest.
        std::fs::write(dir.join("empty.txt"), b"").unwrap();
        let empty_out = tool_read_in("empty.txt", &dir).unwrap();
        assert_eq!(
            t262_meta(&empty_out),
            "{\"shown_range\":null,\"next_line\":null,\"total_lines\":0,\"digest_scope\":\"full_file\",\"complete\":true}"
        );
        assert!(empty_out.contains("sha256:e3b0c44298fc1c14"), "{empty_out}");
        let past_out = tool_read_in("no-lf.txt 9", &dir).unwrap();
        assert_eq!(
            t262_meta(&past_out),
            "{\"shown_range\":null,\"next_line\":null,\"total_lines\":3,\"digest_scope\":\"full_file\",\"complete\":true}"
        );
        assert!(!past_out.contains("файл прочитан целиком"), "{past_out}");

        // Long line after a shown prefix: never emitted; tail still counted/hashed.
        let mut long_after = b"a\nb\n".to_vec();
        long_after.extend(std::iter::repeat(b'x').take(READ_OUTPUT));
        long_after.extend_from_slice(b"\ntail\n");
        std::fs::write(dir.join("long-after.txt"), &long_after).unwrap();
        let long_out = tool_read_in("long-after.txt", &dir).unwrap();
        assert_eq!(
            t262_meta(&long_out),
            "{\"shown_range\":[1,2],\"next_line\":3,\"total_lines\":4,\"digest_scope\":\"full_file\",\"complete\":true}"
        );
        assert!(long_out.contains(&format!("sha256:{}", sha16(&long_after))), "{long_out}");
        assert!(!long_out.contains("xxxxxxxx"), "{long_out}");

        // Large file without final LF: window remains partial but digest/total cover EOF.
        let mut no_lf_big = "a".repeat(7999).into_bytes();
        no_lf_big.push(b'\n');
        no_lf_big.extend(std::iter::repeat(b'b').take(3999));
        std::fs::write(dir.join("no-lf-big.txt"), &no_lf_big).unwrap();
        let big_out = tool_read_in("no-lf-big.txt", &dir).unwrap();
        assert_eq!(
            t262_meta(&big_out),
            "{\"shown_range\":[1,1],\"next_line\":2,\"total_lines\":2,\"digest_scope\":\"full_file\",\"complete\":true}"
        );
        assert!(big_out.contains(&format!("sha256:{}", sha16(&no_lf_big))), "{big_out}");

        // Invalid UTF-8 after the visible window must fail the full scan, not return truncated success.
        let mut bad_tail = Vec::new();
        for index in 1..=400 {
            bad_tail.extend(format!("line {index:04}: {}\n", "v".repeat(20)).as_bytes());
        }
        bad_tail.extend_from_slice(b"\xff\xfe\n");
        std::fs::write(dir.join("bad-tail.txt"), &bad_tail).unwrap();
        let error = tool_read_in("bad-tail.txt", &dir).unwrap_err();
        assert!(error.contains("S12_ENCODING"), "{error}");
        assert!(!error.contains("complete"), "{error}");
        assert!(!error.contains("full_file"), "{error}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn t262_read_full_scan_cost_probe() {
        let dir = fixture("t262-cost");
        let line = format!("{}\n", "x".repeat(63));
        let count = 16_384usize;
        let body = line.repeat(count);
        std::fs::write(dir.join("large.txt"), &body).unwrap();
        let started = std::time::Instant::now();
        let out = tool_read_in("large.txt", &dir).unwrap();
        let elapsed = started.elapsed();
        assert!(out.contains("\"total_lines\":16384"), "{out}");
        assert!(out.contains("\"digest_scope\":\"full_file\""), "{out}");
        assert!(out.contains("\"complete\":true"), "{out}");
        assert!(out.len() <= READ_OUTPUT + 200, "out {} bytes", out.len());
        println!(
            "t262_cost large_bytes={} lines={} elapsed_ms={} out_bytes={}",
            body.len(),
            count,
            elapsed.as_millis(),
            out.len()
        );
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn список_перечисляет_имена_и_типы() {
        let dir = fixture("list");
        std::fs::create_dir_all(dir.join("work")).unwrap();
        let out = tool_list_in(".", &dir).unwrap();
        assert!(out.contains("a.md"), "{out}");
        assert!(out.contains("каталог"), "{out}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn список_явно_отказывает_на_не_каталоге() {
        let dir = fixture("list-file");
        let error = tool_list_in("a.md", &dir).unwrap_err();
        assert!(error.contains("не прочитать"), "{error}");
        std::fs::remove_dir_all(&dir).ok();
    }

    struct W12ListFixture(PathBuf);

    impl W12ListFixture {
        fn new(tag: &str) -> Self {
            let dir = std::env::temp_dir().join(format!("hs-tools-{}-{tag}", std::process::id()));
            std::fs::create_dir_all(&dir).unwrap();
            Self(dir)
        }

        fn path(&self) -> &Path {
            &self.0
        }
    }

    impl Drop for W12ListFixture {
        fn drop(&mut self) {
            std::fs::remove_dir_all(&self.0).ok();
        }
    }

    fn w12_list_files(tag: &str, count: usize, reverse: bool) -> W12ListFixture {
        let fixture = W12ListFixture::new(tag);
        for index in 0..count {
            let number = if reverse { count - 1 - index } else { index };
            std::fs::write(fixture.path().join(format!("f{number:03}.txt")), "x").unwrap();
        }
        fixture
    }

    fn w12_file_line(number: usize) -> String {
        format!("f{number:03}.txt\t1")
    }

    fn w12_list_marker(remainder: usize) -> String {
        format!("… (обрезано: показано 100, осталось {remainder})")
    }

    /// SCAN-COVERAGE-R1 (E-0120): машинный хвост list — часть контракта выдачи:
    /// обрезка видна и машине, а не только человеку. Тесты W12 обновлены под
    /// новый контракт (хвост печатается всегда), смысл проверок прежний.
    fn w12_list_tail(total: usize, shown: usize, truncated: usize) -> String {
        format!("list: total={total} shown={shown} truncated={truncated}")
    }

    #[test]
    fn w12_list_empty_has_no_marker() {
        let dir = W12ListFixture::new("w12-list-empty");
        assert_eq!(tool_list_in(".", dir.path()).unwrap(), w12_list_tail(0, 0, 0));
    }

    #[test]
    fn w12_list_99_has_no_marker() {
        let dir = w12_list_files("w12-list-99", 99, false);
        let out = tool_list_in(".", dir.path()).unwrap();
        let lines: Vec<&str> = out.lines().collect();
        let expected: Vec<String> = (0..99).map(w12_file_line).collect();
        assert_eq!(lines.len(), 100, "{out}");
        assert_eq!(&lines[..99], expected.iter().map(String::as_str).collect::<Vec<_>>(), "{out}");
        assert_eq!(lines[99], w12_list_tail(99, 99, 0), "{out}");
        assert!(!out.contains("обрезано"), "{out}");
    }

    #[test]
    fn w12_list_100_has_no_marker() {
        let dir = w12_list_files("w12-list-100", 100, false);
        let out = tool_list_in(".", dir.path()).unwrap();
        let lines: Vec<&str> = out.lines().collect();
        let expected: Vec<String> = (0..100).map(w12_file_line).collect();
        assert_eq!(lines.len(), 101, "{out}");
        assert_eq!(&lines[..100], expected.iter().map(String::as_str).collect::<Vec<_>>(), "{out}");
        assert_eq!(lines[100], w12_list_tail(100, 100, 0), "{out}");
        assert!(!out.contains("обрезано"), "{out}");
    }

    #[test]
    fn w12_list_101_reports_remainder_one() {
        let dir = w12_list_files("w12-list-101", 101, false);
        let out = tool_list_in(".", dir.path()).unwrap();
        let lines: Vec<&str> = out.lines().collect();
        let expected: Vec<String> = (0..100).map(w12_file_line).collect();
        assert_eq!(lines.len(), 102, "{out}");
        assert_eq!(&lines[..100], expected.iter().map(String::as_str).collect::<Vec<_>>(), "{out}");
        assert_eq!(lines[100], w12_list_marker(1), "{out}");
        assert_eq!(lines[101], w12_list_tail(101, 100, 1), "{out}");
    }

    #[test]
    fn w12_list_200_reports_remainder_one_hundred() {
        let dir = w12_list_files("w12-list-200", 200, false);
        let out = tool_list_in(".", dir.path()).unwrap();
        let lines: Vec<&str> = out.lines().collect();
        assert_eq!(lines.len(), 102, "{out}");
        assert_eq!(lines[0], w12_file_line(0), "{out}");
        assert_eq!(lines[99], w12_file_line(99), "{out}");
        assert_eq!(lines[100], w12_list_marker(100), "{out}");
        assert_eq!(lines[101], w12_list_tail(200, 100, 1), "{out}");
    }

    #[test]
    fn w12_list_201_reports_remainder_one_hundred_one() {
        let dir = w12_list_files("w12-list-201", 201, false);
        let out = tool_list_in(".", dir.path()).unwrap();
        let lines: Vec<&str> = out.lines().collect();
        assert_eq!(lines.len(), 102, "{out}");
        assert_eq!(lines[0], w12_file_line(0), "{out}");
        assert_eq!(lines[99], w12_file_line(99), "{out}");
        assert_eq!(lines[100], w12_list_marker(101), "{out}");
        assert_eq!(lines[101], w12_list_tail(201, 100, 1), "{out}");
    }

    #[test]
    fn w12_list_is_identical_under_creation_permutation() {
        let forward = w12_list_files("w12-list-forward", 150, false);
        let reverse = w12_list_files("w12-list-reverse", 150, true);
        let left = tool_list_in(".", forward.path()).unwrap();
        let right = tool_list_in(".", reverse.path()).unwrap();
        assert_eq!(left, right);
        let lines: Vec<&str> = left.lines().collect();
        assert_eq!(lines.len(), 102, "{left}");
        assert_eq!(lines[0], w12_file_line(0), "{left}");
        assert_eq!(lines[99], w12_file_line(99), "{left}");
        assert_eq!(lines[100], w12_list_marker(50), "{left}");
        assert_eq!(lines[101], w12_list_tail(150, 100, 1), "{left}");
    }

    #[test]
    fn w12_list_selects_sorted_dirs_then_files() {
        let dir = W12ListFixture::new("w12-list-dirs-first");
        for index in 0..60 {
            std::fs::create_dir_all(dir.path().join(format!("d{index:03}"))).unwrap();
            std::fs::write(dir.path().join(format!("f{index:03}.txt")), "x").unwrap();
        }
        let out = tool_list_in(".", dir.path()).unwrap();
        let lines: Vec<&str> = out.lines().collect();
        assert_eq!(lines.len(), 102, "{out}");
        for index in 0..60 {
            assert_eq!(lines[index], format!("d{index:03}/\tкаталог"), "{out}");
        }
        for index in 0..40 {
            assert_eq!(lines[60 + index], w12_file_line(index), "{out}");
        }
        assert_eq!(lines[100], w12_list_marker(20), "{out}");
        assert_eq!(lines[101], w12_list_tail(120, 100, 1), "{out}");
    }

    #[test]
    fn печать_считается_в_процессе() {
        let dir = fixture("seal");
        std::fs::create_dir_all(dir.join("work/sub")).unwrap();
        std::fs::write(dir.join("work/sealed.md"), "тело\n").unwrap();
        let expected = crate::seal_hash("тело\n");
        assert_eq!(tool_seal_in("work/sealed.md", &dir).unwrap(), expected);
        let error = tool_seal_in("work/sub", &dir).unwrap_err();
        assert!(error.contains("S11_NOT_REGULAR"), "{error}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn инструменты_не_выходят_из_рабочего_каталога() {
        // F-0025: в первом живом прогоне `list .` напечатал корень комнаты вместе с bridge-token.
        let dir = fixture("escape");
        for bad in ["..", "/etc", "/etc/passwd", "../..", "a.md/../../.."] {
            assert!(tool_list_in(bad, &dir).is_err(), "list {bad} не отбит");
            assert!(tool_read_in(bad, &dir).is_err(), "read {bad} не отбит");
        }
        assert!(tool_search_in("../.. МАРКЕР", &dir).is_err());
        // Внутри каталога по-прежнему можно: и относительным путём, и абсолютным.
        assert!(tool_read_in("a.md", &dir).is_ok());
        assert!(tool_read_in(&dir.join("a.md").display().to_string(), &dir).is_ok());
        std::fs::remove_dir_all(&dir).ok();
    }

    /// Провайдер, который сообщает расход: нужен, чтобы проверить денежный бюджет.
    struct Metered {
        replies: Vec<String>,
        index: usize,
        usage: crate::model::Usage,
    }

    impl ModelLink for Metered {
        fn complete(&mut self, _prompt: &str) -> Reply {
            match self.replies.get(self.index).cloned() {
                Some(text) => {
                    self.index += 1;
                    Reply::Text(text)
                }
                None => Reply::End,
            }
        }

        fn last_usage(&self) -> Option<crate::model::Usage> {
            Some(self.usage)
        }
    }

    #[test]
    fn денежный_бюджет_останавливает_прогон() {
        let dir = fixture("budget-money");
        let journal = dir.join("journal.bin");
        let mut link = Metered {
            replies: vec![
                "TOOL list /".to_string(),
                "TOOL list /".to_string(),
                "DONE конец".to_string(),
            ],
            index: 0,
            usage: crate::model::Usage {
                prompt_tokens: 10,
                completion_tokens: 10,
                allowance: Some(0.02),
                total_tokens: Some(20),
                cache_read_tokens: None,
                cache_write_tokens: None,
                reasoning_tokens: None,
            },
        };
        let budget = Budget { steps: 10, seconds: 30.0, allowance: 0.01 };
        let outcome = run_task_with_budget(&journal, "тест", &mut link, budget, all_tools()).unwrap();
        assert_eq!(outcome.status, "budget-money", "{:?}", outcome.problems);
        assert_eq!(outcome.calls, 1, "после первого шага бюджет уже превышен");
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn бюджет_времени_останавливает_до_первого_шага() {
        let dir = fixture("budget-time");
        let journal = dir.join("journal.bin");
        let mut link = crate::model::Stub::seal_method("/method.md");
        let budget = Budget { steps: 10, seconds: 0.0, allowance: 1.0 };
        let outcome = run_task_with_budget(&journal, "тест", &mut link, budget, all_tools()).unwrap();
        assert_eq!(outcome.status, "budget-time");
        assert_eq!(outcome.calls, 0);
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn бюджет_шагов_режет_длинный_сценарий() {
        let dir = fixture("budget-steps");
        let journal = dir.join("journal.bin");
        let mut link = crate::model::Stub::seal_many("/method.md", 5);
        let budget = Budget { steps: 2, seconds: 30.0, allowance: 1.0 };
        let outcome = run_task_with_budget(&journal, "тест", &mut link, budget, all_tools()).unwrap();
        assert_eq!(outcome.calls, 2, "ровно два шага");
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        std::fs::remove_dir_all(&dir).ok();
    }

    /// Провайдер, который не сообщает расход: `last_usage` возвращает `None`.
    ///
    /// Настоящий случай: в ответе провайдера нет поля `usage`. Раньше это читалось как
    /// «бесплатно», и бюджет не срабатывал никогда.
    struct NoUsage {
        replies: Vec<String>,
        index: usize,
    }

    impl NoUsage {
        fn new(replies: Vec<String>) -> Self {
            NoUsage { replies, index: 0 }
        }
    }

    impl crate::model::ModelLink for NoUsage {
        fn complete(&mut self, _prompt: &str) -> crate::model::Reply {
            match self.replies.get(self.index).cloned() {
                Some(text) => {
                    self.index += 1;
                    crate::model::Reply::Text(text)
                }
                None => crate::model::Reply::End,
            }
        }
    }

    #[test]
    fn провайдер_без_расхода_даёт_unknown_cost_а_не_done() {
        let dir = fixture("unknown-cost");
        let journal = dir.join("j.bin");
        let method = dir.join("m.md");
        std::fs::write(&method, "тело\n").unwrap();
        let mut link = NoUsage::new(vec![
            format!("TOOL seal {}", method.display()),
            "DONE запечатано: method.md".to_string(),
        ]);
        let budget = Budget { steps: 5, seconds: 30.0, allowance: 1.0 };
        let outcome = run_task_with_budget(&journal, "тест", &mut link, budget, all_tools()).unwrap();
        // Стоимость неизвестна — не done и не unanchored: unknown-cost стоит выше
        // опоры в derive_status. Опоры-цитаты здесь нет и не было: quarantined
        // seal не читает файл, «запечатано: method.md» сверить нечем (E-0126).
        assert_eq!(outcome.status, "unknown-cost", "{:?}", outcome.problems);
        assert!(outcome.order_ok(), "{:?}", outcome.problems);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn провайдер_с_нулевым_расходом_без_цитаты_даёт_unanchored() {
        // Обратная сторона: известный НУЛЕВОЙ расход — это не «неизвестно»:
        // unknown-cost нет, статус выводится из опоры. POST-RED (E-0126):
        // baseline давал здесь done только из-за пустого токена — «: » между
        // словами рождало "" в split, вакуумное "".chars().all(is_ascii_digit)
        // пропускало его в опору, а contains("") матчило любой результат:
        // текст об ошибке quarantined-инструмента «опорил» ответ без опоры.
        // CLAIM-REPLAY-R1 закрывает канал: без сверяемой цитаты — unanchored.
        let dir = fixture("zero-cost");
        let journal = dir.join("j.bin");
        let method = dir.join("m.md");
        std::fs::write(&method, "тело\n").unwrap();
        let mut link = crate::model::Stub::new(vec![
            format!("TOOL seal {}", method.display()),
            "DONE запечатано: method.md".to_string(),
        ]);
        let budget = Budget { steps: 5, seconds: 30.0, allowance: 1.0 };
        let outcome = run_task_with_budget(&journal, "тест", &mut link, budget, all_tools()).unwrap();
        assert_eq!(outcome.status, "unanchored", "{:?}", outcome.problems);
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn запись_работает_только_внутри_корня() {
        let dir = fixture("write");
        std::fs::create_dir_all(dir.join("work")).unwrap();
        let inside = format!("{} привет", dir.join("work").join("новый.md").display());
        let ok = tool_write_in(&inside, &dir).unwrap();
        assert!(ok.contains("записано"), "{ok}");
        assert_eq!(std::fs::read_to_string(dir.join("work").join("новый.md")).unwrap(), "привет");

        let outside = if cfg!(windows) { "C:/Windows/Temp/x.md зло" } else { "/etc/x.md зло" };
        let refused = tool_write_in(outside, &dir);
        assert!(refused.is_err(), "{refused:?}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn порядок_читается_из_файла_после_прогона() {
        let dir = std::env::temp_dir().join(format!("hs-loop-file-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let journal = dir.join("journal.bin");
        let method = dir.join("method.md");
        std::fs::write(&method, "тело\n").unwrap();

        let mut provider = crate::model::Stub::seal_method(method.to_str().unwrap());
        run(&journal, &method, &mut provider).unwrap();

        let problems = order_from_journal(&journal).unwrap();
        assert!(problems.is_empty(), "{problems:?}");
        std::fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn оборванный_хвост_виден_при_чтении_файла() {
        let dir = std::env::temp_dir().join(format!("hs-loop-torn-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let journal = dir.join("journal.bin");
        let method = dir.join("method.md");
        std::fs::write(&method, "тело\n").unwrap();

        let mut provider = crate::model::Stub::seal_method(method.to_str().unwrap());
        run(&journal, &method, &mut provider).unwrap();

        // Обрываем последнюю запись: файл короче на 4 байта, как после падения в момент записи.
        let length = std::fs::metadata(&journal).unwrap().len();
        let file = std::fs::OpenOptions::new().write(true).open(&journal).unwrap();
        file.set_len(length - 4).unwrap();
        drop(file);

        let problems = order_from_journal(&journal).unwrap();
        assert!(
            problems.iter().any(|p| p.contains("оборванный хвост")),
            "{problems:?}"
        );
        std::fs::remove_dir_all(&dir).ok();
    }
    #[test]
    fn опора_находит_имя_файла_без_расширения() {
        // Имя в результате записано с расширением (p01.md), а в ответе — без (p01).
        // Такой ответ получал unverified до правки токенизации (F-0031, задача 5 MuSiQue).
        let results = vec!["p01.md:3 Daniel Webster".to_string()];
        assert_eq!(
            claim_anchor("Fletcher Webster; файлы: p01", &results).as_deref(),
            Some("p01")
        );
    }

}









#[cfg(test)]
mod chat_t37_tests {
    use super::*;

    fn event(kind: &'static str, detail: &str) -> Event {
        Event { kind, detail: detail.to_string() }
    }

    #[test]
    fn chat_done_derived_from_run_chat_and_done_answer() {
        let events = vec![
            event("run/start", "task: привет"),
            event("run/chat", "chat: 1 LLM-вызов без инструментов"),
            event("model/reply", "12 байт, начало: DONE привет"),
            event("run/end", "Привет, брат!"),
        ];
        assert_eq!(derive_status(&events), "chat-done");
    }

    #[test]
    fn chat_invalid_and_tool_call_are_not_done() {
        let invalid = vec![
            event("run/chat", "chat"),
            event("step/error", "chat: модель не вернула DONE с ответом"),
            event("run/end", "остановлен: чат-режим без DONE"),
        ];
        assert_eq!(derive_status(&invalid), "chat-invalid");
        let tool = vec![
            event("run/chat", "chat"),
            event("tool/call", "read /mnt/x"),
            event("run/end", "ответ"),
        ];
        assert_eq!(derive_status(&tool), "chat-tool-call");
    }

    #[test]
    fn direct_answer_derived_without_tool_calls() {
        let events = vec![
            event("run/start", "task: расскажи стих"),
            event("model/reply", "40 байт, начало: Стих про тёплый дом"),
            event("run/direct", "прямой ответ: инструменты не вызывались"),
            event("run/end", "Стих про тёплый дом"),
        ];
        assert_eq!(derive_status(&events), "direct");
    }

    #[test]
    fn direct_with_tool_call_is_not_direct() {
        let events = vec![
            event("run/direct", "прямой ответ"),
            event("tool/call", "read /mnt/README.md"),
            event("run/end", "ответ"),
        ];
        assert_eq!(derive_status(&events), "done-без-опоры");
    }

    #[test]
    fn direct_unknown_cost_keeps_unknown_cost() {
        let events = vec![
            event("run/direct", "прямой ответ"),
            event("step/error", "провайдер не сообщил расход: бюджет проверить нельзя"),
            event("run/end", "Привет!"),
        ];
        assert_eq!(derive_status(&events), "unknown-cost");
    }

    #[test]
    fn chat_unknown_cost_keeps_honest_status() {
        let events = vec![
            event("run/chat", "chat"),
            event("step/error", "провайдер не сообщил расход: бюджет проверить нельзя"),
            event("run/end", "Привет!"),
        ];
        assert_eq!(derive_status(&events), "unknown-cost");
    }
}
