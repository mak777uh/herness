//! GUI herness-клиента на eframe/egui (тёмный чат в духе DSH, сайдбар, вкладки-ячейки).

use std::path::PathBuf;
use std::sync::mpsc::{channel, Receiver, Sender};
use std::sync::Arc;
use std::thread;
use std::time::{Duration, Instant};

use eframe::egui::{
    self, Align, Color32, CornerRadius, FontData, FontDefinitions, FontFamily, Frame, Key, Label,
    Layout, Margin, RichText, ScrollArea, Stroke, TextEdit,
};
use egui_commonmark::{CommonMarkCache, CommonMarkViewer};

use herness_ui::bridge;
use herness_ui::cells::{self, Cell, CellStatus, ChatRow, Store};
use herness_ui::room::{self, RoomCheck};
use herness_ui::worker::{self, RunJob, WorkerEvent};
use herness_ui::{data_dir, ensure_runtime, runtime_dir};

const BG: Color32 = Color32::from_rgb(0x0f, 0x11, 0x15);
const PANEL: Color32 = Color32::from_rgb(0x17, 0x1a, 0x21);
const PANEL_HI: Color32 = Color32::from_rgb(0x1e, 0x23, 0x2d);
const LINE: Color32 = Color32::from_rgb(0x26, 0x2b, 0x36);
const TEXT: Color32 = Color32::from_rgb(0xe6, 0xe8, 0xee);
const DIM: Color32 = Color32::from_rgb(0x8b, 0x93, 0xa7);
const ACCENT: Color32 = Color32::from_rgb(0x4c, 0x8d, 0xff);
const OK: Color32 = Color32::from_rgb(0x3f, 0xb9, 0x50);
const BAD: Color32 = Color32::from_rgb(0xf8, 0x51, 0x49);
const WARN: Color32 = Color32::from_rgb(0xd2, 0x99, 0x22);

enum BgEvent {
    Bridge { ok: bool, detail: String },
    Room(RoomCheck),
}

pub struct HerenessApp {
    root: PathBuf,
    runtime: PathBuf,
    data_dir: PathBuf,
    store: Store,
    cells: Vec<Cell>,
    selected: usize,
    md_cache: CommonMarkCache,
    job_tx: Sender<RunJob>,
    ev_rx: Receiver<WorkerEvent>,
    bg_tx: Sender<BgEvent>,
    bg_rx: Receiver<BgEvent>,
    bridge_ok: bool,
    bridge_probed: bool,
    bridge_note: String,
    room: Option<RoomCheck>,
    room_checking: bool,
    running_cell: Option<String>,
    action_error: Option<String>,
    last_bridge_check: Instant,
    request_focus: bool,
}

impl HerenessApp {
    pub fn new(cc: &eframe::CreationContext<'_>, root: PathBuf) -> Self {
        let runtime = runtime_dir();
        let data_dir = data_dir();
        let _ = ensure_runtime(&runtime);
        let _ = std::fs::create_dir_all(&data_dir);
        setup_fonts(&cc.egui_ctx);
        setup_style(&cc.egui_ctx);

        let mut store = Store::load(&data_dir, &root);
        store.state.settings.root = root.to_string_lossy().to_string();
        let cells = cells::load_cells(&store, &root, &data_dir);
        let selected = cells
            .iter()
            .position(|c| c.id == store.state.active_cell)
            .unwrap_or(0);

        let (job_tx, job_rx) = channel::<RunJob>();
        let (ev_tx, ev_rx) = channel::<WorkerEvent>();
        let (bg_tx, bg_rx) = channel::<BgEvent>();
        let ctx_clone = cc.egui_ctx.clone();
        let wake: Arc<dyn Fn() + Send + Sync> = Arc::new(move || ctx_clone.request_repaint());
        worker::spawn_worker(
            root.clone(),
            runtime.clone(),
            job_rx,
            ev_tx,
            wake,
        );

        let bridge_ok = bridge::bridge_health();
        herness_ui::log_line(&format!(
            "gui: старт root={} cells={} selected={} bridge_ok={}",
            root.display(),
            cells.len(),
            selected,
            bridge_ok
        ));
        let app = HerenessApp {
            root,
            runtime,
            data_dir,
            store,
            cells,
            selected,
            md_cache: CommonMarkCache::default(),
            job_tx,
            ev_rx,
            bg_tx,
            bg_rx,
            bridge_ok,
            bridge_probed: bridge_ok,
            bridge_note: String::new(),
            room: None,
            room_checking: true,
            running_cell: None,
            action_error: None,
            last_bridge_check: Instant::now(),
            request_focus: true,
        };
        app.spawn_checks();
        app
    }

    fn spawn_checks(&self) {
        let tx = self.bg_tx.clone();
        let root = self.root.clone();
        let runtime = self.runtime.clone();
        thread::spawn(move || {
            let bridge_result = bridge::ensure_bridge(&root, &runtime);
            let (ok, detail) = match bridge_result {
                Ok(started) => (
                    true,
                    if started { "запущен".to_string() } else { "работает".to_string() },
                ),
                Err(err) => (false, err),
            };
            let _ = tx.send(BgEvent::Bridge { ok, detail });
            let check = room::check_room(&root, &runtime, true);
            let _ = tx.send(BgEvent::Room(check));
            // если мост поднялся, но проверка комнаты была до этого — порядок не важен
        });
    }

    fn start_recheck(&mut self) {
        self.room = None;
        self.room_checking = true;
        self.bridge_probed = false;
        self.bridge_note.clear();
        self.action_error = None;
        self.spawn_checks();
        herness_ui::log_line("gui: повторная проверка комнаты/моста");
    }

    fn select_cell(&mut self, index: usize) {
        if index >= self.cells.len() {
            return;
        }
        self.selected = index;
        self.request_focus = true;
        let id = self.cells[index].id.clone();
        self.store.state.active_cell = id.clone();
        let _ = self.store.save();
        herness_ui::log_line(&format!("gui: выбрана ячейка {id}"));
    }

    fn create_cell(&mut self) {
        match self.store.create_subagent() {
            Ok(meta) => {
                let path = self.store.session_path(&self.data_dir, &self.root, &meta.id);
                let cell = Cell::from_meta(&meta, path);
                self.cells.push(cell);
                let index = self.cells.len() - 1;
                self.selected = index;
                self.request_focus = true;
                self.action_error = None;
                herness_ui::log_line(&format!(
                    "gui: создана локальная ячейка {} (id={}) — механика сабагентов task-5 позже",
                    meta.name, meta.id
                ));
            }
            Err(err) => {
                self.action_error = Some(format!("не удалось создать ячейку: {err}"));
            }
        }
    }

    fn pump_events(&mut self, ctx: &egui::Context) {
        while let Ok(event) = self.ev_rx.try_recv() {
            match event {
                WorkerEvent::Started { cell_id, .. } => {
                    if let Some(cell) = self.cells.iter_mut().find(|c| c.id == cell_id) {
                        cell.running = true;
                    }
                }
                WorkerEvent::Finished {
                    cell_id,
                    task,
                    result,
                } => {
                    self.running_cell = None;
                    if let Some(cell) = self.cells.iter_mut().find(|c| c.id == cell_id) {
                        cell.running = false;
                        match result {
                            Ok(outcome) => {
                                cell.last_error = None;
                                cell.notice = outcome.diagnostic;
                                cell.rows.push(outcome.row);
                            }
                            Err(err) => {
                                cell.last_error = Some(err);
                                if cell.input.trim().is_empty() {
                                    cell.input = task;
                                }
                            }
                        }
                    }
                }
            }
        }
        while let Ok(event) = self.bg_rx.try_recv() {
            match event {
                BgEvent::Bridge { ok, detail } => {
                    self.bridge_ok = ok;
                    self.bridge_probed = true;
                    self.bridge_note = detail.clone();
                    if ok {
                        herness_ui::log_line(&format!("gui: мост ok ({detail})"));
                    } else {
                        herness_ui::log_line(&format!("gui: мост НЕ поднят: {detail}"));
                    }
                }
                BgEvent::Room(check) => {
                    self.room_checking = false;
                    herness_ui::log_line(&format!(
                        "gui: проверка комнаты ok={} problems={}",
                        check.ok,
                        check.problems.len()
                    ));
                    for p in &check.problems {
                        herness_ui::log_line(&format!("gui: комната: {p}"));
                    }
                    self.room = Some(check);
                }
            }
        }
        if self.last_bridge_check.elapsed() > Duration::from_millis(1200) {
            let ok = bridge::bridge_health();
            if ok != self.bridge_ok {
                herness_ui::log_line(&format!("gui: мост статус {}", if ok { "ok" } else { "off" }));
            }
            self.bridge_ok = ok;
            if ok {
                self.bridge_probed = true;
                if self.bridge_note.is_empty() || self.bridge_note != "ok" {
                    self.bridge_note = "ok".to_string();
                }
            }
            self.last_bridge_check = Instant::now();
        }
        let busy = self.room_checking
            || self.running_cell.is_some()
            || self.room.as_ref().map(|r| !r.ok).unwrap_or(true)
            || !self.bridge_ok;
        ctx.request_repaint_after(if busy {
            Duration::from_millis(250)
        } else {
            Duration::from_millis(1200)
        });
    }

    fn send_selected(&mut self) {
        if self.running_cell.is_some() {
            return;
        }
        let room_ready = self
            .room
            .as_ref()
            .map(|r| r.ok)
            .unwrap_or(false)
            && !self.room_checking;
        if !room_ready {
            if let Some(cell) = self.cells.get_mut(self.selected) {
                cell.last_error = Some(
                    "комната не готова — задача не запущена; причина в сообщении выше (или нажмите «Проверить снова»)".to_string(),
                );
            }
            return;
        }
        let index = self.selected;
        let Some(cell) = self.cells.get_mut(index) else {
            return;
        };
        let task = cell.input.trim().to_string();
        if task.is_empty() {
            return;
        }
        cell.input.clear();
        cell.running = true;
        cell.last_error = None;
        cell.notice = None;
        let job = RunJob {
            cell_id: cell.id.clone(),
            task,
            chat_path: cell.chat_path.clone(),
        };
        self.running_cell = Some(self.cells[index].id.clone());
        if let Err(err) = self.job_tx.send(job) {
            self.running_cell = None;
            self.cells[index].running = false;
            self.cells[index].last_error = Some(format!("воркер недоступен: {err}"));
        }
    }
}

impl eframe::App for HerenessApp {
    fn ui(&mut self, ui: &mut egui::Ui, _frame: &mut eframe::Frame) {
        let ctx = ui.ctx().clone();
        self.pump_events(&ctx);

        // --- шапка ---
        egui::Panel::top("header")
            .frame(
                Frame::new()
                    .fill(PANEL)
                    .inner_margin(Margin::symmetric(14, 10))
                    .stroke(Stroke::new(1.0, LINE)),
            )
            .show(ui, |ui| {
                self.header_ui(ui);
            });

        // --- вкладки ячеек ---
        let cells_snapshot: Vec<(String, CellStatus)> = self
            .cells
            .iter()
            .map(|c| (c.name.clone(), c.status()))
            .collect();
        let mut switch_to: Option<usize> = None;
        let mut create_cell = false;
        egui::Panel::top("tabs")
            .frame(
                Frame::new()
                    .fill(PANEL)
                    .inner_margin(Margin::symmetric(12, 5))
                    .stroke(Stroke::new(1.0, LINE)),
            )
            .show(ui, |ui| {
                ui.horizontal(|ui| {
                    for (index, (name, status)) in cells_snapshot.iter().enumerate() {
                        let selected = index == self.selected;
                        let color = status_color(*status);
                        let label = RichText::new(format!("● {name}")).color(color).size(13.0);
                        let mut resp = ui.selectable_label(selected, label);
                        if !selected {
                            resp = resp.on_hover_text(format!("{name} — {}", status.label()));
                        } else {
                            resp = resp.on_hover_text(format!("{name} — {}", status.label()));
                        }
                        if resp.clicked() {
                            switch_to = Some(index);
                        }
                    }
                    ui.separator();
                    if ui
                        .button("+ новая ячейка (сабагент)")
                        .on_hover_text(
                            "Локальная вкладка-ячейка (сабагент) с тем же агентом комнаты. \
                             Связь «главный ↔ сабагент», отдельные комнаты и каталог ячеек — механика task-5 (herness-dev); \
                             модель данных и навигация уже мультиячейковые.",
                        )
                        .clicked()
                    {
                        create_cell = true;
                    }
                });
            });
        if let Some(index) = switch_to {
            self.select_cell(index);
        }
        if create_cell {
            self.create_cell();
        }

        // --- композер (низ) ---
        egui::Panel::bottom("composer")
            .frame(
                Frame::new()
                    .fill(PANEL)
                    .inner_margin(Margin::symmetric(14, 10))
                    .stroke(Stroke::new(1.0, LINE)),
            )
            .show(ui, |ui| {
                self.composer_ui(ui);
            });

        // --- сайдбар ---
        let mut sidebar_switch: Option<usize> = None;
        let mut sidebar_create = false;
        let mut sidebar_fill: Option<String> = None;
        egui::Panel::left("sidebar")
            .resizable(false)
            .exact_size(250.0)
            .frame(
                Frame::new()
                    .fill(PANEL)
                    .inner_margin(Margin::symmetric(12, 10))
                    .stroke(Stroke::new(1.0, LINE)),
            )
            .show(ui, |ui| {
                ui.label(RichText::new("ЯЧЕЙКИ").size(11.0).color(DIM).strong());
                ui.add_space(4.0);
                for (index, cell) in self.cells.iter().enumerate() {
                    let selected = index == self.selected;
                    let status = cell.status();
                    let count = cell.rows.len();
                    let label = RichText::new(format!(
                        "● {}  ·  {}  ·  {}",
                        cell.name,
                        status.label(),
                        count
                    ))
                    .color(if selected { TEXT } else { DIM })
                    .size(12.0);
                    if ui.selectable_label(selected, label).clicked() {
                        sidebar_switch = Some(index);
                    }
                }
                ui.add_space(2.0);
                if ui.button("+ новая ячейка (сабагент)").clicked() {
                    sidebar_create = true;
                }
                ui.add_space(8.0);
                ui.separator();
                ui.add_space(4.0);
                ui.label(RichText::new("ИСТОРИЯ").size(11.0).color(DIM).strong());
                ui.add_space(2.0);
                let selected_cell = &self.cells[self.selected];
                let rows: Vec<(String, String, f64)> = selected_cell
                    .rows
                    .iter()
                    .rev()
                    .map(|r| (r.task.clone(), r.verdict.clone(), r.seconds))
                    .collect();
                ScrollArea::vertical()
                    .id_salt("sidebar-history")
                    .auto_shrink([false, false])
                    .show(ui, |ui| {
                        if rows.is_empty() {
                            ui.label(
                                RichText::new("пока пусто — задайте первую задачу")
                                    .color(DIM)
                                    .size(11.0),
                            );
                        }
                        for (task, verdict, seconds) in rows.iter() {
                            let text = format!(
                                "{}  ·  {:.0} с\n{}",
                                if verdict.is_empty() { "UNKNOWN" } else { verdict },
                                seconds,
                                truncate_chars(task, 90)
                            );
                            let color = verdict_color(verdict);
                            if ui
                                .add(
                                    egui::Button::new(RichText::new(text).color(color).size(12.0))
                                        .frame(false),
                                )
                                .on_hover_text(task)
                                .clicked()
                            {
                                sidebar_fill = Some(task.clone());
                            }
                            ui.separator();
                        }
                    });
            });
        if let Some(index) = sidebar_switch {
            self.select_cell(index);
        }
        if sidebar_create {
            self.create_cell();
        }
        if let Some(task) = sidebar_fill {
            if let Some(cell) = self.cells.get_mut(self.selected) {
                cell.input = task;
            }
        }

        // --- центральная лента ---
        egui::CentralPanel::default()
            .frame(Frame::new().fill(BG).inner_margin(Margin::symmetric(16, 6)))
            .show(ui, |ui| {
                self.chat_ui(ui);
            });
    }
}

impl HerenessApp {
    fn header_ui(&mut self, ui: &mut egui::Ui) {
        ui.horizontal(|ui| {
            ui.label(RichText::new("herness — комната").size(17.0).strong().color(TEXT));
            ui.add_space(6.0);
            ui.label(RichText::new("·").color(DIM));
            ui.add_space(4.0);
            ui.label(
                RichText::new(bridge::BRIDGE_MODEL_LINE)
                    .size(13.0)
                    .color(DIM),
            );
            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                // комната
                let (room_color, room_text) = if self.room_checking && self.room.is_none() {
                    (WARN, "проверяю…".to_string())
                } else {
                    match &self.room {
                        Some(check) if check.ok => (OK, "ok".to_string()),
                        Some(check) => (
                            BAD,
                            format!("не готова ({})", check.problems.len()),
                        ),
                        None => (WARN, "проверяю…".to_string()),
                    }
                };
                ui.label(
                    RichText::new(format!("комната: {room_text}"))
                        .color(room_color)
                        .size(12.0),
                );
                ui.add_space(10.0);
                // мост
                let (bridge_color, bridge_text) = if self.bridge_ok {
                    (OK, "ok".to_string())
                } else if !self.bridge_probed {
                    (WARN, "запуск…".to_string())
                } else {
                    (BAD, "off".to_string())
                };
                let resp = ui.label(
                    RichText::new(format!("мост: {bridge_text}"))
                        .color(bridge_color)
                        .size(12.0),
                );
                if !self.bridge_ok && !self.bridge_note.is_empty() {
                    resp.on_hover_text(&self.bridge_note);
                }
            });
        });
    }

    fn chat_ui(&mut self, ui: &mut egui::Ui) {
        let mut recheck = false;

        if self.room.is_none() {
            ui.add_space(8.0);
            ui.horizontal(|ui| {
                ui.spinner();
                ui.label(RichText::new("Проверяю комнату и мост Alibaba…").color(DIM).size(12.0));
            });
            ui.add_space(6.0);
        }

        if let Some(check) = &self.room {
            if !check.ok {
                Frame::new()
                    .fill(Color32::from_rgba_unmultiplied(248, 81, 73, 26))
                    .stroke(Stroke::new(1.0, Color32::from_rgb(0x6b, 0x2a, 0x28)))
                    .corner_radius(CornerRadius::same(10))
                    .inner_margin(Margin::symmetric(12, 10))
                    .show(ui, |ui| {
                        ui.label(
                            RichText::new("Комната не готова — задачи не запустятся")
                                .color(BAD)
                                .strong(),
                        );
                        for problem in &check.problems {
                            ui.label(RichText::new(format!("• {problem}")).color(TEXT).size(12.5));
                        }
                        if !check.hints.is_empty() {
                            ui.add_space(4.0);
                            ui.label(RichText::new("Что сделать:").color(DIM).size(11.5).strong());
                            for hint in &check.hints {
                                ui.label(RichText::new(format!("→ {hint}")).color(DIM).size(11.5));
                            }
                        }
                        ui.add_space(4.0);
                        if check.manifest_detail.is_empty() {
                        } else if check.manifest_ok == Some(false) {
                            ui.label(
                                RichText::new(format!("детали проверки: {}", check.manifest_detail))
                                    .color(DIM)
                                    .size(11.0),
                            );
                        }
                        if ui.button("Проверить снова").clicked() {
                            recheck = true;
                        }
                    });
                ui.add_space(8.0);
            }
        }

        if !self.bridge_ok && self.bridge_probed && !self.bridge_note.is_empty() {
            Frame::new()
                .fill(Color32::from_rgba_unmultiplied(210, 153, 34, 26))
                .stroke(Stroke::new(1.0, Color32::from_rgb(0x5a, 0x45, 0x18)))
                .corner_radius(CornerRadius::same(10))
                .inner_margin(Margin::symmetric(12, 10))
                .show(ui, |ui| {
                    ui.label(RichText::new("Мост 8790 не поднят").color(WARN).strong());
                    ui.label(RichText::new(&self.bridge_note).color(TEXT).size(12.0));
                    ui.label(
                        RichText::new(
                            "Проверьте ключ C:\\111\\env\\secrets\\bailian_key.txt, токен C:\\111\\env\\bridge-token.txt и bin/bridge.py в root.",
                        )
                        .color(DIM)
                        .size(11.5),
                    );
                    if ui.button("Проверить снова").clicked() {
                        recheck = true;
                    }
                });
            ui.add_space(8.0);
        }

        if let Some(err) = self.action_error.clone() {
            Frame::new()
                .fill(Color32::from_rgba_unmultiplied(248, 81, 73, 26))
                .stroke(Stroke::new(1.0, Color32::from_rgb(0x6b, 0x2a, 0x28)))
                .corner_radius(CornerRadius::same(10))
                .inner_margin(Margin::symmetric(12, 10))
                .show(ui, |ui| {
                    ui.label(RichText::new(format!("Ошибка: {err}")).color(BAD).size(12.5));
                });
            ui.add_space(8.0);
        }

        let selected = self.selected;
        let cells_ref = &self.cells;
        let md_cache = &mut self.md_cache;
        let switch_request = ScrollArea::vertical()
            .id_salt(("chat-feed", cells_ref[selected].id.clone()))
            .stick_to_bottom(true)
            .auto_shrink([false, false])
            .show(ui, |ui| render_chat_feed(ui, cells_ref, selected, md_cache))
            .inner;
        if let Some(index) = switch_request {
            self.select_cell(index);
        }
        if recheck {
            self.start_recheck();
        }
    }

    fn composer_ui(&mut self, ui: &mut egui::Ui) {
        let selected = self.selected;
        let running_name: Option<String> = self.running_cell.as_ref().and_then(|id| {
            self.cells
                .iter()
                .find(|c| &c.id == id)
                .map(|c| c.name.clone())
        });
        let room_ready = self.room.as_ref().map(|r| r.ok).unwrap_or(false) && !self.room_checking;
        let blocked_reason: Option<String> = if let Some(name) = &running_name {
            Some(format!("комната занята: выполняется в «{name}»"))
        } else if !room_ready {
            Some("комната не готова — см. сообщение выше".to_string())
        } else {
            None
        };
        let input_enabled = blocked_reason.is_none();
        let mut send_clicked = false;
        let mut enter_send = false;

        let cell = &mut self.cells[selected];
        let input_id = egui::Id::new(("herness-input", cell.id.clone()));
        if self.request_focus {
            ui.memory_mut(|m| m.request_focus(input_id));
            self.request_focus = false;
        }
        let focused = ui.memory(|m| m.has_focus(input_id));
        if input_enabled && focused {
            let pressed = ui.input(|i| i.key_pressed(Key::Enter) && !i.modifiers.shift);
            if pressed {
                enter_send = true;
                ui.input_mut(|i| {
                    i.consume_key(egui::Modifiers::NONE, Key::Enter);
                });
            }
        }
        Frame::new()
            .fill(BG)
            .stroke(Stroke::new(1.0, if focused { ACCENT } else { LINE }))
            .corner_radius(CornerRadius::same(10))
            .inner_margin(Margin::symmetric(6, 6))
            .show(ui, |ui| {
                ui.add_enabled(
                    input_enabled,
                    TextEdit::multiline(&mut cell.input)
                        .id(input_id)
                        .frame(Frame::new())
                        .hint_text(
                            "Например: сколько строк в NOT-CLAIMED.md? Ответь только числом.",
                        )
                        .desired_rows(2)
                        .desired_width(f32::INFINITY),
                );
            });
        ui.add_space(4.0);
        let can_send = input_enabled && !cell.input.trim().is_empty();
        let empty = cell.input.trim().is_empty();
        ui.horizontal(|ui| {
            ui.label(
                RichText::new("Enter — отправить · Shift+Enter — новая строка")
                    .color(DIM)
                    .size(11.0),
            );
            if let Some(reason) = &blocked_reason {
                ui.add_space(8.0);
                ui.label(RichText::new(reason).color(WARN).size(11.5));
            }
            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                let btn = egui::Button::new(RichText::new("Отправить").strong());
                if ui.add_enabled(can_send, btn).clicked() {
                    send_clicked = true;
                }
                if let Some(name) = &running_name {
                    ui.add_space(6.0);
                    ui.spinner();
                    ui.label(
                        RichText::new(format!("выполняю в комнате… ({name})"))
                            .color(DIM)
                            .italics()
                            .size(11.5),
                    );
                }
            });
        });
        let _ = empty;
        if (send_clicked || enter_send) && can_send {
            self.send_selected();
        }
    }
}

fn render_chat_feed(
    ui: &mut egui::Ui,
    cells: &[Cell],
    selected: usize,
    md_cache: &mut CommonMarkCache,
) -> Option<usize> {
    let cell = &cells[selected];
    let mut switch_request: Option<usize> = None;
    let max_w = (ui.available_width() * 0.86).clamp(360.0, 820.0);

    ui.add_space(10.0);
    if cell.rows.is_empty() && !cell.running && cell.last_error.is_none() {
        ui.vertical_centered(|ui| {
            ui.add_space(34.0);
            ui.label(
                RichText::new("Задайте задачу — она выполнится в изолированной комнате herness.")
                    .color(TEXT)
                    .size(15.0),
            );
            ui.add_space(6.0);
            ui.label(
                RichText::new(
                    "Комната одна, прогоны идут по очереди. Ответ придёт с вердиктом приёмки; модель — Alibaba через мост.",
                )
                .color(DIM)
                .size(12.0),
            );
        });
        ui.add_space(20.0);
    }

    for row in &cell.rows {
        user_bubble(ui, &row.task, max_w);
        assistant_bubble(ui, row, md_cache, max_w, &cell.id);
        ui.add_space(10.0);
    }
    if cell.running {
        Frame::new()
            .fill(PANEL)
            .stroke(Stroke::new(1.0, LINE))
            .corner_radius(CornerRadius::same(12))
            .inner_margin(Margin::symmetric(14, 10))
            .show(ui, |ui| {
                ui.horizontal(|ui| {
                    ui.spinner();
                    ui.label(
                        RichText::new("выполняю в комнате…")
                            .color(DIM)
                            .italics()
                            .size(13.0),
                    );
                });
            });
        ui.add_space(8.0);
    }
    if let Some(err) = &cell.last_error {
        Frame::new()
            .fill(Color32::from_rgba_unmultiplied(248, 81, 73, 26))
            .stroke(Stroke::new(1.0, Color32::from_rgb(0x6b, 0x2a, 0x28)))
            .corner_radius(CornerRadius::same(12))
            .inner_margin(Margin::symmetric(14, 10))
            .show(ui, |ui| {
                ui.set_max_width(max_w);
                ui.label(RichText::new(format!("Ошибка: {err}")).color(TEXT).size(13.0));
            });
        ui.add_space(8.0);
    }
    if let Some(notice) = &cell.notice {
        Frame::new()
            .fill(Color32::from_rgba_unmultiplied(210, 153, 34, 24))
            .stroke(Stroke::new(1.0, Color32::from_rgb(0x5a, 0x45, 0x18)))
            .corner_radius(CornerRadius::same(12))
            .inner_margin(Margin::symmetric(14, 10))
            .show(ui, |ui| {
                ui.set_max_width(max_w);
                ui.label(RichText::new(format!("Замечание: {notice}")).color(TEXT).size(12.5));
            });
        ui.add_space(8.0);
    }

    if cell.is_main() {
        let children: Vec<(usize, &Cell)> = cells
            .iter()
            .enumerate()
            .filter(|(_, c)| c.role == "subagent")
            .collect();
        ui.add_space(4.0);
        ui.label(RichText::new("ДОЧЕРНИЕ ЯЧЕЙКИ").size(11.0).color(DIM).strong());
        ui.add_space(4.0);
        if children.is_empty() {
            ui.label(
                RichText::new(
                    "Сабагентов пока нет — кнопка «+ новая ячейка (сабагент)» вверху создаёт вкладку-ячейку.",
                )
                .color(DIM)
                .size(11.5),
            );
        } else {
            for (index, child) in children {
                let card_w = (max_w * 0.78).clamp(320.0, 560.0);
                Frame::new()
                    .fill(PANEL)
                    .stroke(Stroke::new(1.0, LINE))
                    .corner_radius(CornerRadius::same(10))
                    .inner_margin(Margin::symmetric(12, 9))
                    .show(ui, |ui| {
                        ui.set_width(card_w);
                        ui.horizontal(|ui| {
                            ui.label(
                                RichText::new(format!("● {}", child.name))
                                    .color(status_color(child.status()))
                                    .strong()
                                    .size(13.0),
                            );
                            ui.label(
                                RichText::new(format!(
                                    "{} · {} сообщений",
                                    child.status().label(),
                                    child.rows.len()
                                ))
                                .color(DIM)
                                .size(11.0),
                            );
                            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                                if ui.button("Открыть чат →").clicked() {
                                    switch_request = Some(index);
                                }
                            });
                        });
                        if let Some(last) = child.last_row() {
                            ui.label(
                                RichText::new(format!(
                                    "последняя задача: {}",
                                    truncate_chars(&last.task, 80)
                                ))
                                .color(DIM)
                                .size(11.0),
                            );
                        }
                    });
                ui.add_space(5.0);
            }
        }
    }
    ui.add_space(14.0);
    switch_request
}

fn status_color(status: CellStatus) -> Color32 {
    match status {
        CellStatus::Idle => DIM,
        CellStatus::Running => WARN,
        CellStatus::Ready => OK,
        CellStatus::Error => BAD,
    }
}

fn verdict_color(verdict: &str) -> Color32 {
    match verdict.trim() {
        "PASS" => OK,
        "FAIL" => BAD,
        _ => WARN,
    }
}

fn truncate_chars(text: &str, max_chars: usize) -> String {
    let cleaned: String = text.chars().map(|c| if c == '\n' || c == '\r' { ' ' } else { c }).collect();
    if cleaned.chars().count() <= max_chars {
        cleaned
    } else {
        let mut out: String = cleaned.chars().take(max_chars.saturating_sub(1)).collect();
        out.push('…');
        out
    }
}

fn user_bubble(ui: &mut egui::Ui, text: &str, max_w: f32) {
    ui.with_layout(Layout::right_to_left(Align::TOP), |ui| {
        Frame::new()
            .fill(ACCENT)
            .corner_radius(CornerRadius::same(12))
            .inner_margin(Margin::symmetric(12, 9))
            .show(ui, |ui| {
                ui.set_max_width(max_w);
                ui.add(
                    Label::new(RichText::new(text).color(Color32::WHITE).size(14.0)).wrap(),
                );
            });
    });
    ui.add_space(6.0);
}

fn verdict_badge(ui: &mut egui::Ui, verdict: &str) {
    let trimmed = verdict.trim();
    let (bg, fg) = match trimmed {
        "PASS" => (Color32::from_rgba_unmultiplied(63, 185, 80, 40), OK),
        "FAIL" => (Color32::from_rgba_unmultiplied(248, 81, 73, 40), BAD),
        _ => (Color32::from_rgba_unmultiplied(210, 153, 34, 40), WARN),
    };
    let label = if trimmed.is_empty() { "UNKNOWN" } else { trimmed };
    Frame::new()
        .fill(bg)
        .corner_radius(CornerRadius::same(10))
        .inner_margin(Margin::symmetric(8, 2))
        .show(ui, |ui| {
            ui.label(RichText::new(label).color(fg).size(11.0).strong());
        });
}

fn assistant_bubble(
    ui: &mut egui::Ui,
    row: &ChatRow,
    md_cache: &mut CommonMarkCache,
    max_w: f32,
    cell_id: &str,
) {
    let _ = cell_id;
    Frame::new()
        .fill(PANEL)
        .stroke(Stroke::new(1.0, LINE))
        .corner_radius(CornerRadius::same(12))
        .inner_margin(Margin::symmetric(14, 10))
        .show(ui, |ui| {
            ui.set_max_width(max_w);
            ui.horizontal(|ui| {
                ui.label(
                    RichText::new(format!("комната · {:.1} с", row.seconds))
                        .color(DIM)
                        .size(11.0),
                );
                verdict_badge(ui, &row.verdict);
            });
            ui.add_space(4.0);
            let answer = row.answer.trim();
            if answer.is_empty() {
                ui.label(RichText::new("(пустой ответ)").color(DIM).italics().size(13.0));
            } else {
                CommonMarkViewer::new().show(ui, md_cache, answer);
            }
        });
}

fn setup_fonts(ctx: &egui::Context) {
    let mut fonts = FontDefinitions::default();
    if let Ok(bytes) = std::fs::read(r"C:\Windows\Fonts\segoeui.ttf") {
        fonts
            .font_data
            .insert("segoe_ui".to_string(), Arc::new(FontData::from_owned(bytes)));
        fonts
            .families
            .entry(FontFamily::Proportional)
            .or_default()
            .insert(0, "segoe_ui".to_string());
    }
    if let Ok(bytes) = std::fs::read(r"C:\Windows\Fonts\consola.ttf") {
        fonts
            .font_data
            .insert("consolas".to_string(), Arc::new(FontData::from_owned(bytes)));
        fonts
            .families
            .entry(FontFamily::Monospace)
            .or_default()
            .insert(0, "consolas".to_string());
    }
    ctx.set_fonts(fonts);
}

fn setup_style(ctx: &egui::Context) {
    ctx.set_theme(egui::ThemePreference::Dark);
    let mut style = (*ctx.style_of(egui::Theme::Dark)).clone();
    let mut visuals = egui::Visuals::dark();
    visuals.panel_fill = BG;
    visuals.window_fill = PANEL;
    visuals.extreme_bg_color = Color32::from_rgb(0x0b, 0x0d, 0x11);
    visuals.faint_bg_color = PANEL;
    visuals.override_text_color = Some(TEXT);
    visuals.hyperlink_color = ACCENT;
    visuals.selection.bg_fill = Color32::from_rgba_unmultiplied(76, 141, 255, 90);
    visuals.selection.stroke = Stroke::new(1.0, ACCENT);
    visuals.window_corner_radius = CornerRadius::same(12);
    visuals.widgets.noninteractive.bg_fill = PANEL;
    visuals.widgets.noninteractive.weak_bg_fill = PANEL;
    visuals.widgets.noninteractive.bg_stroke = Stroke::new(1.0, LINE);
    visuals.widgets.noninteractive.fg_stroke = Stroke::new(1.0, TEXT);
    visuals.widgets.noninteractive.corner_radius = CornerRadius::same(8);
    visuals.widgets.inactive.bg_fill = PANEL_HI;
    visuals.widgets.inactive.weak_bg_fill = PANEL_HI;
    visuals.widgets.inactive.bg_stroke = Stroke::new(1.0, LINE);
    visuals.widgets.inactive.fg_stroke = Stroke::new(1.0, TEXT);
    visuals.widgets.inactive.corner_radius = CornerRadius::same(8);
    visuals.widgets.hovered.bg_fill = Color32::from_rgb(0x26, 0x2e, 0x3d);
    visuals.widgets.hovered.weak_bg_fill = Color32::from_rgb(0x26, 0x2e, 0x3d);
    visuals.widgets.hovered.bg_stroke = Stroke::new(1.0, ACCENT);
    visuals.widgets.hovered.fg_stroke = Stroke::new(1.0, TEXT);
    visuals.widgets.hovered.corner_radius = CornerRadius::same(8);
    visuals.widgets.active.bg_fill = Color32::from_rgb(0x2b, 0x3a, 0x57);
    visuals.widgets.active.weak_bg_fill = Color32::from_rgb(0x2b, 0x3a, 0x57);
    visuals.widgets.active.bg_stroke = Stroke::new(1.0, ACCENT);
    visuals.widgets.active.fg_stroke = Stroke::new(1.0, TEXT);
    visuals.widgets.active.corner_radius = CornerRadius::same(8);
    style.visuals = visuals;
    style.spacing.item_spacing = egui::vec2(8.0, 6.0);
    style.spacing.button_padding = egui::vec2(10.0, 5.0);
    ctx.set_style_of(egui::Theme::Dark, style);
}
