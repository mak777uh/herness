//! Единый реестр действий/режимов (task-15, D-48): из него строится плюс-меню и слэш-команды.
//! Любой пункт меню и `/...` вызывают один и тот же id → один обработчик в app.rs.

pub struct ActionDef {
    pub id: &'static str,
    pub title: &'static str,
    /// Мелкая подсказка-шорткат справа в строке меню.
    pub hint: &'static str,
    /// Тип: file | mode | command | model.
    pub kind: &'static str,
}

pub const ACTIONS: &[ActionDef] = &[
    ActionDef { id: "attach-file", title: "Добавить файл(ы)", hint: "текст/файлы", kind: "file" },
    ActionDef { id: "attach-image", title: "Добавить картинку", hint: "vision-фоллбэк", kind: "file" },
    ActionDef { id: "goal", title: "Goal — цель сессии", hint: "/goal <цель>", kind: "mode" },
    ActionDef { id: "goal-pause", title: "Пауза цели", hint: "/goal pause", kind: "mode" },
    ActionDef { id: "goal-resume", title: "Продолжить цель", hint: "/goal resume", kind: "mode" },
    ActionDef { id: "goal-complete", title: "Завершить цель", hint: "/goal stop", kind: "mode" },
    ActionDef { id: "goal-block", title: "Заблокировать цель", hint: "/goal block <причина>", kind: "mode" },
    ActionDef { id: "goal-clear", title: "Убрать цель", hint: "/goal clear", kind: "mode" },
    ActionDef { id: "continuous-toggle", title: "Continuous — не спать", hint: "/continuous on|off|rounds N", kind: "mode" },
    ActionDef { id: "new-session", title: "Новая сессия", hint: "/new", kind: "command" },
    ActionDef { id: "timer", title: "Таймер…", hint: "/timer 5m <задача>", kind: "command" },
    ActionDef { id: "help", title: "Помощь", hint: "/help", kind: "command" },
    ActionDef { id: "model", title: "Модель…", hint: "/model <имя>", kind: "model" },
    ActionDef { id: "effort", title: "Усилие (reasoning effort)", hint: "/effort low|high|max", kind: "model" },
];

/// Разделы плюс-меню: (заголовок, id действий в порядке показа).
pub const SECTIONS: &[(&str, &[&str])] = &[
    ("Файлы", &["attach-file", "attach-image"]),
    (
        "Режимы",
        &[
            "goal",
            "goal-pause",
            "goal-resume",
            "goal-complete",
            "goal-block",
            "goal-clear",
            "continuous-toggle",
        ],
    ),
    ("Команды", &["new-session", "timer", "help"]),
    ("Модель и усилие", &["model", "effort"]),
];

pub fn find(id: &str) -> Option<&'static ActionDef> {
    ACTIONS.iter().find(|a| a.id == id)
}

#[derive(Clone, Debug, PartialEq)]
pub struct ActionCall {
    pub id: &'static str,
    pub arg: String,
}

/// Разобрать `/...` в вызов реестра. Возвращает None для неизвестной команды.
pub fn parse_slash(input: &str) -> Option<ActionCall> {
    let raw = input.trim();
    let raw = raw.strip_prefix('/')?;
    let (cmd, rest) = match raw.split_once(char::is_whitespace) {
        Some((a, b)) => (a.to_lowercase(), b.trim()),
        None => (raw.to_lowercase(), ""),
    };
    let rest_string = rest.to_string();
    let call = match cmd.as_str() {
        "new" => ActionCall { id: "new-session", arg: rest_string },
        "help" => ActionCall { id: "help", arg: rest_string },
        "timer" => ActionCall { id: "timer", arg: rest_string },
        "model" => ActionCall { id: "model", arg: rest_string },
        "effort" => ActionCall { id: "effort", arg: rest_string },
        "continuous" | "cont" => ActionCall { id: "continuous-toggle", arg: rest_string },
        "goal" => {
            let (sub, arg) = match rest.split_once(char::is_whitespace) {
                Some((a, b)) => (a.to_lowercase(), b.trim().to_string()),
                None => (rest.to_lowercase(), String::new()),
            };
            match sub.as_str() {
                "" => ActionCall { id: "goal", arg: String::new() },
                "pause" => ActionCall { id: "goal-pause", arg: String::new() },
                "resume" | "continue" => ActionCall { id: "goal-resume", arg: String::new() },
                "stop" | "complete" | "done" => ActionCall { id: "goal-complete", arg: String::new() },
                "block" => ActionCall { id: "goal-block", arg: if arg.is_empty() { "ждёт владельца".to_string() } else { arg } },
                "clear" => ActionCall { id: "goal-clear", arg: String::new() },
                _ => ActionCall { id: "goal", arg: rest.to_string() },
            }
        }
        _ => return None,
    };
    if find(call.id).is_none() {
        return None;
    }
    Some(call)
}

pub fn help_text() -> &'static str {
    "Команды: /new — новая сессия; /goal <цель> — цель сессии (раунды до маркера «ЦЕЛЬ ДОСТИГНУТА» или лимита); /goal pause|resume|stop|block <причина>|clear — фазы цели; /continuous on|off|rounds N (алиасы limit, max; N 1..=1000) — непрерывный режим (доска → цель → таймеры, с жёсткими лимитами; время/ошибки — в «Настройках»); /timer 5m <задача> | /timer every 15m <задача> | /timer daily 09:30 <задача> — расписание; /model <имя> — модель (vision-фоллбэк); /effort low|high|max — усилие; /help — эта справка. Всё это — и кликом из «+» в композере. Вложения: «+» → Файлы или перетащите файлы в окно."
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn registry_covers_all_sections_and_ids_unique() {
        let mut ids: Vec<&str> = ACTIONS.iter().map(|a| a.id).collect();
        let total = ids.len();
        ids.sort_unstable();
        ids.dedup();
        assert_eq!(ids.len(), total, "id в реестре должны быть уникальны");
        for (_, section_ids) in SECTIONS {
            for id in *section_ids {
                assert!(find(id).is_some(), "нет действия {id} для раздела меню");
            }
        }
        assert!(find("plan").is_none(), "Plan не делаем (D-38)");
    }

    #[test]
    fn slash_maps_to_registry_ids() {
        let cases = [
            ("/new", "new-session", ""),
            ("/help", "help", ""),
            ("/goal собрать отчёт", "goal", "собрать отчёт"),
            ("/goal", "goal", ""),
            ("/goal pause", "goal-pause", ""),
            ("/goal resume", "goal-resume", ""),
            ("/goal stop", "goal-complete", ""),
            ("/goal block ждём ответа", "goal-block", "ждём ответа"),
            ("/goal block", "goal-block", "ждёт владельца"),
            ("/goal clear", "goal-clear", ""),
            ("/continuous on", "continuous-toggle", "on"),
            ("/continuous off", "continuous-toggle", "off"),
            ("/continuous rounds 20", "continuous-toggle", "rounds 20"),
            ("/continuous limit 5", "continuous-toggle", "limit 5"),
            ("/continuous max 7", "continuous-toggle", "max 7"),
            ("/continuous", "continuous-toggle", ""),
            ("/timer 5m проверить", "timer", "5m проверить"),
            ("/model qwen3.8-max", "model", "qwen3.8-max"),
            ("/effort high", "effort", "high"),
        ];
        for (input, id, arg) in cases {
            let call = parse_slash(input).unwrap_or_else(|| panic!("не разобрано: {input}"));
            assert_eq!(call.id, id, "{input}");
            assert_eq!(call.arg, arg, "{input}");
        }
        assert!(parse_slash("/plan").is_none());
        assert!(parse_slash("просто текст").is_none());
    }

    #[test]
    fn menu_and_slash_share_one_id() {
        // каждый пункт меню, который имеет слэш-подсказку, достижим через parse_slash
        let by_slash = [
            "/goal", "/goal pause", "/goal resume", "/goal stop", "/goal block x", "/goal clear",
            "/continuous", "/continuous rounds 20", "/new", "/timer 5m t", "/help", "/model qwen3.8-max", "/effort low",
        ];
        for slash in by_slash {
            let call = parse_slash(slash).expect(slash);
            assert!(find(call.id).is_some(), "id {} из {slash} не в реестре", call.id);
        }
    }
}
