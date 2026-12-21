//! T-351 S4-UI: панель «Автопул» — редактор scope слотов, три-стейт «Авто»
//! по задачам и паспортов задач. Пишет через существующие atomic API
//! (`AutopoolStore::set_slot_scope/append_rule`,
//! `TaskPassportsStore::append_revision`); revisions append-only, старые
//! записи не переписываются. Fail-closed сохраняется: пустой паспорт просто
//! остаётся не-eligible, сохранение не делает задачу «готовой» само по себе.

use super::*;
use herness_ui::autopool::{AutoRule, AutoValue, RuleTarget, SlotScopeKind};
use herness_ui::taskpassports::PassportRecord;

/// Edit-state паспорта: живёт в App между кадрами, чтобы TextEdit не терял
/// фокус/текст. `lines`-поля — один элемент на строку (конвенция UI).
#[derive(Clone, Debug, Default)]
pub struct AutopoolPassportEdit {
    pub task_id: String,
    pub goal_id: String,
    pub board_task_id: String,
    pub role: String,
    pub title: String,
    pub summary: String,
    pub why: String,
    pub context: String,
    pub deliverable: String,
    pub done_when: String,
    pub constraints: String,
    pub evidence_required: String,
    pub inputs: String,
    pub out_of_scope: String,
    pub open_questions: String,
    pub decision_scope: String,
    pub links: String,
    pub why_changed: String,
}

fn lines_to_vec(text: &str) -> Vec<String> {
    text.lines()
        .map(str::trim)
        .filter(|l| !l.is_empty())
        .map(str::to_string)
        .collect()
}

fn vec_to_lines(items: &[String]) -> String {
    items.join("\n")
}

fn rule_id_for(task_id: &str, value: AutoValue) -> String {
    let stamp: String = goal_map::now_utc()
        .chars()
        .filter(|c| c.is_ascii_alphanumeric())
        .collect();
    let suffix: String = task_id.chars().rev().take(12).collect::<String>().chars().rev().collect();
    format!("ap-{stamp}-{suffix}-{}", value.key())
}

impl HerenessApp {
    /// Заполнить edit-state из текущего паспорта (или skeleton для новой задачи).
    fn autopool_edit_open(&mut self, task_id: &str, _view: &goal_map::GoalView) {
        let queue_task = self
            .task_queue
            .file
            .as_ref()
            .and_then(|f| f.tasks.iter().find(|t| t.id == task_id))
            .cloned();
        let Some(qt) = queue_task else { return };
        let current = self
            .task_passports
            .file
            .as_ref()
            .and_then(|f| f.current(task_id))
            .cloned();
        let mut edit = AutopoolPassportEdit {
            task_id: qt.id.clone(),
            goal_id: qt.goal_id.clone(),
            board_task_id: String::new(),
            role: String::new(),
            title: qt.title.clone(),
            summary: String::new(),
            why: String::new(),
            context: String::new(),
            deliverable: String::new(),
            done_when: String::new(),
            constraints: String::new(),
            evidence_required: String::new(),
            inputs: String::new(),
            out_of_scope: String::new(),
            open_questions: String::new(),
            decision_scope: String::new(),
            links: String::new(),
            why_changed: "правка из панели «Автопул»".to_string(),
            ..Default::default()
        };
        if let Some(rec) = current {
            edit.board_task_id = rec.board_task_id.clone();
            edit.role = rec.role.clone();
            edit.title = if rec.title.trim().is_empty() { edit.title } else { rec.title.clone() };
            edit.summary = rec.summary.clone();
            edit.why = rec.why.clone();
            edit.context = vec_to_lines(&rec.context);
            edit.deliverable = rec.deliverable.clone();
            edit.done_when = vec_to_lines(&rec.done_when);
            edit.constraints = vec_to_lines(&rec.constraints);
            edit.evidence_required = vec_to_lines(&rec.evidence_required);
            edit.inputs = vec_to_lines(&rec.inputs);
            edit.out_of_scope = vec_to_lines(&rec.out_of_scope);
            edit.open_questions = vec_to_lines(&rec.open_questions);
            edit.decision_scope = rec.decision_scope.clone();
            edit.links = vec_to_lines(&rec.links);
        }
        // goal_revision не редактируется в UI — берётся актуальной из
        // goalmap на момент сохранения (stale passport не пройдёт readiness).
        self.autopool_passport_edit = Some(edit);
    }

    fn autopool_rule_apply(&mut self, task_id: &str, value: AutoValue, view: &goal_map::GoalView) {
        let known = self.known_task_ids();
        let rule = AutoRule {
            id: rule_id_for(task_id, value),
            target_kind: RuleTarget::Task,
            target_id: task_id.to_string(),
            value,
            author: Author::Owner,
            at: goal_map::now_utc(),
            why: "смена три-стейта «Авто» в панели «Автопул»".to_string(),
        };
        match self.autopool.append_rule(rule, &known, view) {
            Ok(_) => {
                self.autopool_notice = Some((
                    format!("Авто для {task_id}: {}", value.label()),
                    false,
                ));
            }
            Err(err) => {
                self.autopool_notice = Some((format!("Автопул: {err}"), true));
            }
        }
    }

    fn autopool_slot_apply(
        &mut self,
        slot_id: &str,
        scope: SlotScopeKind,
        goal_id: Option<String>,
        include_self: bool,
        view: &goal_map::GoalView,
    ) {
        let known = self.known_task_ids();
        match self.autopool.set_slot_scope(
            slot_id,
            scope,
            goal_id,
            include_self,
            Author::Owner,
            &goal_map::now_utc(),
            view,
            &known,
        ) {
            Ok(()) => {
                self.autopool_notice = Some((
                    format!("Слот {slot_id}: scope обновлён"),
                    false,
                ));
            }
            Err(err) => {
                self.autopool_notice = Some((format!("Автопул: {err}"), true));
            }
        }
    }

    fn autopool_passport_save(&mut self, view: &goal_map::GoalView) {
        let Some(edit) = self.autopool_passport_edit.clone() else { return };
        let known = self.known_task_ids();
        let goal_revision = view
            .node(&edit.goal_id)
            .map(|n| n.current.revision)
            .unwrap_or(0);
        let current_rev = self
            .task_passports
            .file
            .as_ref()
            .and_then(|f| f.current(&edit.task_id))
            .map(|r| r.revision)
            .unwrap_or(0);
        let rec = PassportRecord {
            revision: current_rev + 1,
            task_id: edit.task_id.clone(),
            goal_id: edit.goal_id.clone(),
            goal_revision,
            board_task_id: edit.board_task_id.trim().to_string(),
            role: edit.role.trim().to_string(),
            title: edit.title.trim().to_string(),
            summary: edit.summary.trim().to_string(),
            why: edit.why.trim().to_string(),
            context: lines_to_vec(&edit.context),
            deliverable: edit.deliverable.trim().to_string(),
            done_when: lines_to_vec(&edit.done_when),
            constraints: lines_to_vec(&edit.constraints),
            evidence_required: lines_to_vec(&edit.evidence_required),
            inputs: lines_to_vec(&edit.inputs),
            out_of_scope: lines_to_vec(&edit.out_of_scope),
            open_questions: lines_to_vec(&edit.open_questions),
            decision_scope: edit.decision_scope.trim().to_string(),
            links: lines_to_vec(&edit.links),
            updated_by: Author::Owner,
            updated_at: goal_map::now_utc(),
            why_changed: if edit.why_changed.trim().is_empty() {
                "правка из панели «Автопул»".to_string()
            } else {
                edit.why_changed.trim().to_string()
            },
        };
        match self.task_passports.append_revision(rec, &known) {
            Ok(_) => {
                self.autopool_passport_edit = None;
                self.autopool_notice = Some((
                    format!("Паспорт {}: ревизия сохранена", edit.task_id),
                    false,
                ));
            }
            Err(err) => {
                self.autopool_notice = Some((format!("Паспорт: {err}"), true));
            }
        }
    }

    /// Правая панель «Автопул»: scope слотов + три-стейт Авто + редактор паспорта.
    pub fn ui_autopool_panel(&mut self, ui: &mut egui::Ui) {
        ui.add_space(4.0);
        let header = ui.horizontal(|ui| {
            ui.label(
                RichText::new("Автопул")
                    .size(herness_ui::typography::px(16.0))
                    .strong(),
            );
            ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                if herness_ui::a11y::name_button(ui.button("×"), "Закрыть панель").clicked() {
                    self.right_panel = None;
                }
            });
        });
        let hr = header.response.rect;
        zone_hline(ui, hr, hr.bottom() + 5.0, theme::BORDER_STRONG);
        ui.add_space(8.0);
        ui.add(
            Label::new(
                RichText::new("Слоты решают, какие queued-задачи могут быть взяты; «Авто» — разрешение участвовать, не приказ.")
                    .color(DIM)
                    .size(herness_ui::typography::px(herness_ui::typography::META)),
            )
            .wrap(),
        );
        if let Some((msg, is_err)) = &self.autopool_notice {
            ui.add_space(4.0);
            ui.label(
                RichText::new(msg)
                    .color(if *is_err { BAD } else { OK })
                    .size(herness_ui::typography::px(herness_ui::typography::META)),
            );
        }

        let project_id = self.current_main_id();
        let view = match self.goal_map.view(&project_id) {
            Ok(v) => Some(v),
            Err(err) => {
                ui.label(
                    RichText::new(format!("Карта целей недоступна: {err}"))
                        .color(BAD)
                        .size(herness_ui::typography::px(herness_ui::typography::META)),
                );
                None
            }
        };
        let Some(view) = view else { return };

        // --- Слоты ---
        ui.add_space(8.0);
        ui.label(
            RichText::new("Слоты")
                .size(herness_ui::typography::px(herness_ui::typography::SECTION))
                .strong(),
        );
        let slots: Vec<autopool::Slot> = self
            .autopool
            .file
            .as_ref()
            .map(|f| f.slots.clone())
            .unwrap_or_default();
        for slot in &slots {
            ui.add_space(4.0);
            ui.horizontal(|ui| {
                ui.label(
                    RichText::new(&slot.id)
                        .size(herness_ui::typography::px(12.0))
                        .strong(),
                );
                let scope_label = match slot.scope {
                    SlotScopeKind::Global => "все цели",
                    SlotScopeKind::Subtree => "поддерево",
                    SlotScopeKind::Manual => "вручную",
                };
                ui.label(
                    RichText::new(scope_label)
                        .color(DIM)
                        .size(herness_ui::typography::px(herness_ui::typography::META)),
                );
            });
            let mut pending_scope: Option<(SlotScopeKind, Option<String>, bool)> = None;
            ui.horizontal_wrapped(|ui| {
                for (kind, label) in [
                    (SlotScopeKind::Global, "Все цели"),
                    (SlotScopeKind::Subtree, "Поддерево"),
                    (SlotScopeKind::Manual, "Вручную"),
                ] {
                    if nav_selectable(ui, slot.scope == kind, RichText::new(label).size(herness_ui::typography::px(11.0))).clicked() {
                        pending_scope = Some((kind, slot.goal_id.clone(), slot.include_self));
                    }
                }
            });
            if slot.scope == SlotScopeKind::Subtree || pending_scope.as_ref().map(|p| p.0) == Some(SlotScopeKind::Subtree) {
                let mut goal_pick = slot.goal_id.clone().unwrap_or_default();
                ui.horizontal(|ui| {
                    ui.label(
                        RichText::new("Цель:")
                            .color(DIM)
                            .size(herness_ui::typography::px(11.0)),
                    );
                    egui::ComboBox::from_id_salt(format!("autopool-goal-{}", slot.id))
                        .selected_text(
                            view.node(&goal_pick)
                                .map(|n| format!("{} — {}", n.current.goal_id, n.current.statement.chars().take(40).collect::<String>()))
                                .unwrap_or_else(|| "выбрать цель…".to_string()),
                        )
                        .width(220.0)
                        .show_ui(ui, |ui| {
                            for gid in &view.order {
                                if let Some(node) = view.node(gid) {
                                    let label = format!("{} — {}", node.current.goal_id, node.current.statement.chars().take(48).collect::<String>());
                                    if ui.selectable_label(goal_pick == *gid, label).clicked() {
                                        goal_pick = gid.clone();
                                    }
                                }
                            }
                        });
                });
                if goal_pick != slot.goal_id.clone().unwrap_or_default() {
                    pending_scope = Some((SlotScopeKind::Subtree, Some(goal_pick), slot.include_self));
                }
            }
            let mut include_self = slot.include_self;
            if ui.checkbox(&mut include_self, "Включая саму цель (иначе только подцели)").changed() {
                pending_scope = Some((slot.scope, slot.goal_id.clone(), include_self));
            }
            if let Some((scope, gid, inc)) = pending_scope {
                let gid = if scope == SlotScopeKind::Subtree { gid.filter(|g| !g.trim().is_empty()) } else { None };
                if scope == SlotScopeKind::Subtree && gid.is_none() {
                    self.autopool_notice = Some(("Поддерево требует цель".to_string(), true));
                } else {
                    self.autopool_slot_apply(&slot.id, scope, gid, inc, &view);
                }
            }
        }
        if slots.is_empty() {
            ui.label(
                RichText::new("autopool.json не содержит слотов.")
                    .color(DIM)
                    .size(herness_ui::typography::px(herness_ui::typography::META)),
            );
        }

        // --- Авто по задачам ---
        ui.add_space(10.0);
        ui.label(
            RichText::new("Авто по задачам")
                .size(herness_ui::typography::px(herness_ui::typography::SECTION))
                .strong(),
        );
        let queued: Vec<QueueTask> = self
            .task_queue
            .file
            .as_ref()
            .map(|f| {
                f.tasks
                    .iter()
                    .filter(|t| t.state == TaskState::Queued)
                    .cloned()
                    .collect()
            })
            .unwrap_or_default();
        if queued.is_empty() {
            ui.label(
                RichText::new("Нет задач в состоянии queued.")
                    .color(DIM)
                    .size(herness_ui::typography::px(herness_ui::typography::META)),
            );
        }
        let mut auto_request: Option<(String, AutoValue)> = None;
        let empty_ap = autopool::AutopoolFile::empty();
        let ap_ref = self.autopool.file.as_ref().unwrap_or(&empty_ap);
        for task in queued.iter().take(20) {
            let auto = autopool::effective_auto_for_task(
                ap_ref,
                &view,
                &task.id,
                &task.goal_id,
            );
            ui.horizontal_wrapped(|ui| {
                ui.label(
                    RichText::new(task.title.chars().take(34).collect::<String>())
                        .color(TEXT)
                        .size(herness_ui::typography::px(11.0)),
                );
                let cur = match auto.value {
                    AutoValue::On => "✓",
                    AutoValue::Off => "—",
                    AutoValue::Inherit => "◐",
                };
                for (v, mark) in [(AutoValue::On, "✓"), (AutoValue::Off, "—"), (AutoValue::Inherit, "◐")] {
                    let selected = auto.value == v;
                    if small_btn(ui, &format!("{mark}{}", if selected { "•" } else { "" }))
                        .on_hover_text(format!("Авто: {}", v.label()))
                        .clicked()
                    {
                        auto_request = Some((task.id.clone(), v));
                    }
                }
                let _ = cur;
            });
        }
        if let Some((tid, val)) = auto_request {
            self.autopool_rule_apply(&tid, val, &view);
        }

        // --- Паспорт задачи ---
        ui.add_space(10.0);
        ui.label(
            RichText::new("Паспорт задачи")
                .size(herness_ui::typography::px(herness_ui::typography::SECTION))
                .strong(),
        );
        ui.add(
            Label::new(
                RichText::new("Паспорт — полный бриф для слота; пустые обязательные поля оставляют задачу не-eligible (fail-closed).")
                    .color(DIM)
                    .size(herness_ui::typography::px(herness_ui::typography::META)),
            )
            .wrap(),
        );
        let mut open_edit: Option<String> = None;
        let mut close_edit = false;
        ui.horizontal(|ui| {
            let current_id = self
                .autopool_passport_edit
                .as_ref()
                .map(|e| e.task_id.clone());
            let pick_label = current_id
                .as_deref()
                .map(|id| {
                    queued
                        .iter()
                        .find(|t| t.id == id)
                        .map(|t| format!("{} — {}", id, t.title.chars().take(30).collect::<String>()))
                        .unwrap_or(id.to_string())
                })
                .unwrap_or_else(|| "задача…".to_string());
            egui::ComboBox::from_id_salt("autopool-passport-pick")
                .selected_text(pick_label)
                .width(240.0)
                .show_ui(ui, |ui| {
                    for task in &queued {
                        let label = format!("{} — {}", task.id, task.title.chars().take(40).collect::<String>());
                        if ui.selectable_label(current_id.as_deref() == Some(task.id.as_str()), label).clicked() {
                            open_edit = Some(task.id.clone());
                        }
                    }
                });
            if self.autopool_passport_edit.is_some() && small_btn(ui, "Закрыть").clicked() {
                close_edit = true;
            }
        });
        if close_edit {
            self.autopool_passport_edit = None;
        }
        if let Some(tid) = open_edit {
            self.autopool_edit_open(&tid, &view);
        }

        if let Some(edit) = self.autopool_passport_edit.clone() {
            ui.add_space(6.0);
            ui.label(
                RichText::new(format!("Паспорт: {}", edit.task_id))
                    .size(herness_ui::typography::px(12.0))
                    .strong(),
            );
            let readiness = self.task_passports.file.as_ref().map(|f| {
                taskpassports::passport_readiness(f.current(&edit.task_id), &edit.goal_id, &view)
            });
            match readiness {
                Some(Ok(_)) => {
                    ui.label(
                        RichText::new("готов к выдаче слоту")
                            .color(OK)
                            .size(herness_ui::typography::px(11.0)),
                    );
                }
                Some(Err(gap)) => {
                    ui.label(
                        RichText::new(format!("не готов: {gap}"))
                            .color(WARN)
                            .size(herness_ui::typography::px(11.0)),
                    );
                }
                None => {}
            }
            let field = |ui: &mut egui::Ui, label: &str, value: &mut String, multiline: bool| {
                ui.label(
                    RichText::new(label)
                        .color(DIM)
                        .size(herness_ui::typography::px(11.0)),
                );
                let h = if multiline { 54.0 } else { 22.0 };
                ui.add(
                    TextEdit::multiline(value)
                        .desired_rows(if multiline { 3 } else { 1 })
                        .desired_width(f32::INFINITY)
                        .min_size(egui::vec2(ui.available_width(), h)),
                );
            };
            let mut save = false;
            egui::ScrollArea::vertical()
                .id_salt("autopool-passport-form")
                .max_height(420.0)
                .show(ui, |ui| {
                    ui.set_width(ui.available_width());
                    field(ui, "Роль (role)", &mut self.autopool_passport_edit.as_mut().unwrap().role, false);
                    field(ui, "Заголовок", &mut self.autopool_passport_edit.as_mut().unwrap().title, false);
                    field(ui, "Суть (summary)", &mut self.autopool_passport_edit.as_mut().unwrap().summary, true);
                    field(ui, "Зачем (why)", &mut self.autopool_passport_edit.as_mut().unwrap().why, true);
                    field(ui, "Контекст — по одному факту на строку", &mut self.autopool_passport_edit.as_mut().unwrap().context, true);
                    field(ui, "Результат (deliverable)", &mut self.autopool_passport_edit.as_mut().unwrap().deliverable, true);
                    field(ui, "Готово когда — по одному пункту на строку", &mut self.autopool_passport_edit.as_mut().unwrap().done_when, true);
                    field(ui, "Ограничения — по одному на строку", &mut self.autopool_passport_edit.as_mut().unwrap().constraints, true);
                    field(ui, "Нужные доказательства — по одному на строку", &mut self.autopool_passport_edit.as_mut().unwrap().evidence_required, true);
                    field(ui, "Входы — по одному на строку", &mut self.autopool_passport_edit.as_mut().unwrap().inputs, true);
                    field(ui, "Вне области — по одному на строку", &mut self.autopool_passport_edit.as_mut().unwrap().out_of_scope, true);
                    field(ui, "Открытые вопросы — по одному на строку", &mut self.autopool_passport_edit.as_mut().unwrap().open_questions, true);
                    field(ui, "Решение рамки (decision_scope)", &mut self.autopool_passport_edit.as_mut().unwrap().decision_scope, false);
                    field(ui, "Связи — по одному на строку", &mut self.autopool_passport_edit.as_mut().unwrap().links, true);
                    field(ui, "Причина правки (why_changed)", &mut self.autopool_passport_edit.as_mut().unwrap().why_changed, false);
                    ui.add_space(6.0);
                    if ui.button(RichText::new("Сохранить ревизию паспорта").strong()).clicked() {
                        save = true;
                    }
                });
            if save {
                self.autopool_passport_save(&view);
            }
        }

        // --- Активные запуски (read-only, data/autopool-run.json) ---
        ui.add_space(10.0);
        ui.separator();
        ui.label(
            RichText::new("Активные запуски")
                .size(herness_ui::typography::px(herness_ui::typography::SECTION))
                .strong(),
        );
        let active: Vec<&herness_ui::autopool::AutopoolRun> =
            self.autopool.active_runs();
        if active.is_empty() {
            ui.label(
                RichText::new("Нет активных запусков.")
                    .color(DIM)
                    .size(herness_ui::typography::px(herness_ui::typography::META)),
            );
        } else {
            for run in active {
                let title = self
                    .task_queue
                    .file
                    .as_ref()
                    .and_then(|f| f.tasks.iter().find(|t| t.id == run.task_id))
                    .map(|t| {
                        t.title.chars().take(40).collect::<String>()
                    })
                    .unwrap_or_else(|| run.task_id.clone());
                let mut line = format!("{} · {}", run.slot_id, title);
                if let Some(since) = run.claimed_at.get(11..16) {
                    line.push_str(&format!(" · с {since}"));
                }
                if let Some(until) = run.lease_until.get(11..16) {
                    line.push_str(&format!(" · lease до {until}"));
                }
                ui.horizontal(|ui| {
                    ui.label(
                        RichText::new(&run.slot_id)
                            .size(herness_ui::typography::px(12.0))
                            .strong(),
                    );
                    ui.label(
                        RichText::new(line)
                            .color(TEXT)
                            .size(herness_ui::typography::px(herness_ui::typography::META)),
                    );
                });
            }
        }
    }
}
