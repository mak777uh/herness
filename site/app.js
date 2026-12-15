/* HERNESS pixel site — no dependencies, no network, no tracking. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  /* ---------- pixel sprites ---------- */
  const PAL = {
    k: "#120b20", p: "#3a1f57", a: "#ffce73", c: "#fff3d9", m: "#ff5c9e", r: "#ff8ab5",
    t: "#56e0cf", o: "#ff9b5c", b: "#6b3fa0", g: "#7be36b", d: "#9a7bff", w: "#ffffff", e: "#ffce73"
  };
  const SPRITES = {
    mark: [
      "...aaa...",
      "..a...a..",
      ".a..k..a.",
      "a..k.k..a",
      "a..k.k..a",
      ".a..k..a.",
      "..a...a..",
      "...aaa..."
    ],
    horse: [
      "..................................",
      ".............aaa..................",
      "............aaaaa.................",
      ".............ccc..................",
      "............mcccm.................",
      "...........ddddd....c..c..........",
      "..........ddddd....cccccc.........",
      ".........ddddd....ccccccc.........",
      "........rrdddd...ccccccccc........",
      ".......rrrrddd...ccccckccc........",
      "......rrrrrrrr...ccccccccc........",
      "..ttttrrrrrrr...ccccccccc.........",
      ".tcccccccccccccccccccccccccccc....",
      "cccccccccccccccccccccccccccccc....",
      ".cccccccccccccccccccccccccccc.....",
      "..cccccccccccccccccccccccccc......",
      "...ccc..ccc...ccc..ccc............",
      "..cc....cc....cc....cc............",
      ".kk.....kk....kk....kk............",
      ".................................."
    ],
    wagon: [
      "...........tttttttttttt.........",
      "..........tcccttttcccttt........",
      ".........tccccttttcccctttt......",
      "........tcccccttttccccttttt.....",
      ".......tcccccttttccccttttttt....",
      "......tcccccttttccccttttttttt...",
      ".....tcccccttttccccttttttttttt..",
      "....aaaaaaaaaaaaaaaaaaaaaaaaaa..",
      "....bbbbbbbbbbbbbbbbbbbbbbbbbb..",
      "....bboooooobbbbbbbboooooobbb...",
      "....bboaaaaoobbbbbboaaaaoobbb...",
      "....bboaaaaoobbbbbboaaaaoobbb...",
      "....bboooooobbbbbbbboooooobbb...",
      "....bbbbbbbbbbbbbbbbbbbbbbbbbb...",
      "....bbbbbbbbbbbbbbbbbbbbbbbbbb...",
      "....aaaaaaaaaaaaaaaaaaaaaaaaaa...",
      ".....aaaaaaaaaaaaaaaaaaaaaaaa....",
      "......kkkkkkkkkk..kkkkkkkkkk......",
      ".....kkcccccccckk.kkcccccccckk.....",
      ".....kkckkkkkkck..kkckkkkkkck......",
      ".....kkckkkkkkck..kkckkkkkkck......",
      "......kkccccccck...kkccccccck......",
      ".......kkkkkkkk.....kkkkkkkk.......",
      ".................................."
    ],
    fire: [
      "............",
      ".....a......",
      "....aa.a....",
      "...aaoaa....",
      "..aaooaaa...",
      "...aooaa....",
      "....oo......",
      "...k..k.....",
      "..k....k....",
      "............"
    ],
    cat: [
      "..k......k....",
      "..kk....kk....",
      "..kckkkkck....",
      "..kcccccck....",
      "...kcccck.....",
      "....kcck......",
      "...k....k.....",
      "..k......k....",
      ".............."
    ],
    room: [
      "....kkkkkkkkkk....",
      "...kcccccccccck...",
      "...kcccccccccck...",
      "...kcbbbbbbbbck...",
      "...kcbaaaaaaack...",
      "...kcbaaaaaaack...",
      "...kcbaaaaaaack...",
      "...kcbkkkkkkkck...",
      "...kcck....kcck...",
      "...kcck....kcck...",
      "...kcck....kcck...",
      "...kkkk....kkkk...",
      ".................."
    ],
    core: [
      "..k..k..k..k..k...",
      "...kkkkkkkkkkkk...",
      "...kcccccccccck...",
      "...kcbbbbbbbbck...",
      "...kcbkkkkkkbck...",
      "...kcbkaaaakbck...",
      "...kcbkaaaakbck...",
      "...kcbkkkkkkbck...",
      "...kcbbbbbbbbck...",
      "...kcccccccccck...",
      "...kkkkkkkkkkkk...",
      "..k..k..k..k..k...",
      ".................."
    ],
    bridge: [
      "kkkk........kkkk",
      "kcck........kcck",
      "kcck........kcck",
      "kccck......kccck",
      "kcccck....kcccck",
      "kccccck..kccccck",
      "kcccccckkcccccck",
      "kcccccccccccccck",
      "kcccccccccccccck",
      "kkkkkkkkkkkkkkkk"
    ]
  };
  function renderSprites(root = document) {
    $$("[data-sprite]", root).forEach((el) => {
      const name = el.dataset.sprite;
      const map = SPRITES[name];
      if (!map) return;
      const h = map.length;
      const w = Math.max(...map.map((r) => r.length));
      const parts = [`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${name}" preserveAspectRatio="xMidYMid meet">`];
      map.forEach((row, y) => [...row].forEach((ch, x) => {
        if (ch === "." || ch === " ") return;
        const col = PAL[ch] || PAL.c;
        parts.push(`<rect x="${x}" y="${y}" width="1" height="1" fill="${col}"/>`);
      }));
      parts.push("</svg>");
      el.innerHTML = parts.join("");
    });
  }
  renderSprites();

  /* ---------- star field ---------- */
  const canvas = $("#stars");
  const ctx = canvas.getContext("2d");
  let stars = [];
  let starW = 0, starH = 0;
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function starColors() {
    const dawn = document.body.dataset.theme === "dawn";
    return dawn ? ["#8c5c6e", "#b4764a", "#3a9b93", "#7a4b62"] : ["#fff3d9", "#ffce73", "#ff8ab5", "#56e0cf", "#9a7bff"];
  }
  function resizeStars() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    starW = window.innerWidth; starH = window.innerHeight;
    canvas.width = Math.max(1, Math.floor(starW * dpr));
    canvas.height = Math.max(1, Math.floor(starH * dpr));
    canvas.style.width = starW + "px"; canvas.style.height = starH + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const count = Math.max(40, Math.min(170, Math.floor((starW * starH) / 12000)));
    const colors = starColors();
    stars = Array.from({ length: count }, (_, i) => {
      const size = Math.random() < 0.86 ? 2 : 4;
      return {
        x: Math.random() * starW, y: Math.random() * starH * 0.82,
        size, color: colors[i % colors.length],
        phase: Math.random() * Math.PI * 2, speed: 0.4 + Math.random() * 1.4,
        base: 0.18 + Math.random() * 0.55
      };
    });
    drawStars(performance.now());
  }
  function drawStars(t) {
    ctx.clearRect(0, 0, starW, starH);
    for (const s of stars) {
      const a = reducedMotion ? s.base : s.base + Math.sin(t * 0.001 * s.speed + s.phase) * 0.24;
      ctx.globalAlpha = Math.max(0, Math.min(1, a));
      ctx.fillStyle = s.color;
      ctx.fillRect(Math.round(s.x), Math.round(s.y), s.size, s.size);
      if (s.size === 4) {
        ctx.globalAlpha *= 0.7;
        ctx.fillRect(Math.round(s.x) - 2, Math.round(s.y) + 1, 8, 2);
        ctx.fillRect(Math.round(s.x) + 1, Math.round(s.y) - 2, 2, 8);
      }
    }
    ctx.globalAlpha = 1;
  }
  let raf = 0;
  function starLoop(t) {
    drawStars(t);
    if (!reducedMotion) raf = requestAnimationFrame(starLoop);
  }
  resizeStars();
  if (!reducedMotion) raf = requestAnimationFrame(starLoop);
  window.addEventListener("resize", () => { cancelAnimationFrame(raf); resizeStars(); if (!reducedMotion) raf = requestAnimationFrame(starLoop); });

  /* ---------- modals ---------- */
  let lastFocus = null;
  const modals = $$(".modal");
  function closeModals() {
    modals.forEach((m) => { m.classList.remove("open"); m.setAttribute("aria-hidden", "true"); });
    document.body.classList.remove("modal-open");
    if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
  }
  function openModal(id) {
    closeModals();
    const actual = id === "map" ? "mapModal" : id === "terminal" ? "terminalModal" : id;
    const m = document.getElementById(actual);
    if (!m) return;
    lastFocus = document.activeElement;
    m.classList.add("open"); m.setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");
    const close = m.querySelector("[data-close]");
    if (close) close.focus();
  }
  $$("[data-open]").forEach((b) => b.addEventListener("click", () => openModal(b.dataset.open)));
  $$("[data-close]").forEach((b) => b.addEventListener("click", closeModals));
  modals.forEach((m) => m.addEventListener("click", (e) => { if (e.target === m) closeModals(); }));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModals(); });

  /* ---------- map ---------- */
  const MAP = {
    owner:   { t: "ВЛАДЕЛЕЦ", s: "границы и задачи", d: "Ставит задачи, задаёт права и допуски. Изменения прав и защищённых частей — через владельца." },
    host:    { t: "ХОСТ", s: "room_ui · intake · история", d: "Принимает сообщения, поднимает комнату, ведёт сессии, расписание, историю и локальные вкладки-ячейки." },
    room:    { t: "КОМНАТА", s: "Linux · QEMU", d: "Изолированная Linux-комната: /mnt, инструменты чтения и hs-core. Запись и shell отключены." },
    core:    { t: "HS-CORE", s: "цикл · журнал · приёмка", d: "Rust-цикл агента: выдаёт инструменты, фиксирует журнал и проверяет результат по критерию." },
    tools:   { t: "read · list · search", s: "read-only", d: "Доступные инструменты: чтение, список, поиск. Запись и shell отключены; доступ выдаёт владелец." },
    bridge:  { t: "МОСТ", s: "провайдер · ключ на хосте", d: "Единственный выход наружу. Ключ и адрес остаются на хосте; агенту передаётся только локальный токен." },
    provider:{ t: "ПРОВАЙДЕР", s: "внешняя LLM", d: "Модель вне комнаты. Ходит через мост; её ответ — материал для проверки, а не доказательство." },
    cells:   { t: "ЯЧЕЙКИ", s: "main + локальные вкладки", d: "Локальные вкладки используют общую комнату. Удаление локальной ячейки сохраняет историю в архиве; независимые ячейки — в плане." },
    future:  { t: "ЭТАПЫ", s: "self-mod · мосты V2", d: "Самодификация UI/ядра, проверяемые мосты, исследование seL4/LionsOS. Это план; выбор ядра не сделан." }
  };
  const MAP_ROWS = [
    ["owner", "host", "room"],
    ["room", "core", "tools"],
    ["host", "bridge", "provider"],
    ["core", "cells", "future"]
  ];
  const mapGrid = $("#mapGrid");
  if (mapGrid) {
    mapGrid.innerHTML = MAP_ROWS.map((row) => `<div class="map-row">${row.map((id, i) => {
      const n = MAP[id];
      return `${i ? '<span class="map-arrow">→</span>' : ''}<button class="map-node${id === "future" ? " future" : ""}" type="button" data-node="${id}"><span class="n-title">${n.t}</span><span class="n-sub">${n.s}</span></button>`;
    }).join("")}</div>`).join("");
    mapGrid.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-node]");
      if (!btn) return;
      $$(".map-node", mapGrid).forEach((b) => b.classList.toggle("active", b === btn));
      const n = MAP[btn.dataset.node];
      $("#mapInfo").innerHTML = `<b>${n.t}</b>${n.d}`;
    });
  }

  /* ---------- terminal (demo) ---------- */
  const termOut = $("#termOut");
  const termInput = $("#termInput");
  const termModal = $("#terminalModal");
  function termLine(text, cls = "") {
    if (!termOut) return;
    const div = document.createElement("div");
    if (cls) div.className = cls;
    div.textContent = text;
    termOut.appendChild(div);
    termOut.scrollTop = termOut.scrollHeight;
  }
  function termBoot() {
    if (!termOut) return;
    termOut.innerHTML = "";
    termLine("HERNESS — демонстрационная консоль", "cyan");
    termLine("Это не live-сеанс и не пульт управления.", "muted");
    termLine("Команды: help, whoami, status, map, demo, clear, exit.", "muted");
    termLine("");
  }
  function termCommand(raw) {
    const cmd = raw.trim();
    if (!cmd) return;
    termLine("herness:~$ " + cmd, "cmd");
    switch (cmd.toLowerCase()) {
      case "help":
        termLine("help       — этот список");
        termLine("whoami     — текущий контур");
        termLine("status     — состояние среза");
        termLine("map        — схема архитектуры");
        termLine("demo       — перейти к демонстрации");
        termLine("clear      — очистить экран");
        termLine("exit       — закрыть консоль");
        break;
      case "whoami":
        termLine("вы в демонстрационной комнате herness; инструменты: read, list, search.");
        termLine("доступ только на чтение; сети и записи нет. Это демонстрационный ответ, не live-сессия.");
        break;
      case "status":
        termLine("режим: только чтение · комната: QEMU/Linux · ячейки: main + локальные вкладки");
        termLine("мост: на хосте · потоковый вывод: в плане · это демо, не live-пульт.");
        break;
      case "map":
        closeModals(); openModal("map");
        break;
      case "demo":
        closeModals();
        const demoSection = document.querySelector("#demo");
        if (demoSection) demoSection.scrollIntoView({ behavior: "smooth" });
        break;
      case "clear":
        termOut.innerHTML = "";
        break;
      case "exit":
        closeModals();
        break;
      default:
        termLine(`неизвестная команда «${cmd}». Доступные команды: help.`, "err");
    }
  }
  function openTerminal() {
    if (!termOut) return;
    termBoot();
    openModal("terminal");
    setTimeout(() => termInput && termInput.focus(), 30);
  }
  $$("[data-open='terminal']").forEach((b) => b.addEventListener("click", openTerminal));
  if (termInput) {
    termInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { termCommand(termInput.value); termInput.value = ""; }
    });
  }
  if ($("#termRun")) $("#termRun").addEventListener("click", () => { if (termInput) { termCommand(termInput.value); termInput.value = ""; } });
  $$(".term-chips [data-cmd]").forEach((b) => b.addEventListener("click", () => termCommand(b.dataset.cmd)));

  /* ---------- rider scene ---------- */
  const rider = $("#riderBtn");
  if (rider) {
    const label = $(".rider-label", rider);
    rider.addEventListener("click", () => {
      const run = rider.classList.toggle("is-gallop");
      rider.setAttribute("aria-pressed", run ? "true" : "false");
      if (label) label.innerHTML = run ? "всадник <b>[ пауза ]</b>" : "всадник <b>[ движение ]</b>";
    });
  }

  /* ---------- button-driven harness demo ---------- */
  const demoOut = $("#demoOut");
  const demoProgress = $("#demoProgress");
  const demoStepButtons = $$(".demo-step");
  const DEMO = {
    0: [
      "HERNESS · демонстрационный сценарий",
      "Сценарий не подключён к живому агенту.",
      "",
      "Задача: прочитать NOT-CLAIMED.md и перечислить ограничения.",
      "Выберите шаг справа или нажмите «Следующий шаг».",
      "",
      "Маршрут: задача → комната → инструменты → ответ → журнал."
    ],
    1: [
      "[1] ЗАДАЧА ПОСТАВЛЕНА",
      "Владелец: ставит задачу в очередь main.",
      "Режим: только чтение.",
      "Критерий: перечислены ограничения из NOT-CLAIMED.md.",
      "",
      "Источник задачи: интерфейс владельца."
    ],
    2: [
      "[2] КОМНАТА",
      "QEMU / Linux.",
      "Доступ: /mnt, только чтение.",
      "Запись, shell и чужие файлы недоступны.",
      "Ключ провайдера остаётся на хосте.",
      "",
      "Сеть: к провайдеру — только через мост."
    ],
    3: [
      "[3] ИНСТРУМЕНТЫ",
      "read('NOT-CLAIMED.md') → содержимое файла.",
      "list(...) и search(...) → структура и фрагменты.",
      "Вызовы и результаты фиксируются в журнале.",
      "",
      "Доступные инструменты: read, list, search."
    ],
    4: [
      "[4] ОТВЕТ",
      "Агент формирует ответ по прочитанному источнику.",
      "Проверка: соответствие критерию и отсутствие утверждений вне источника.",
      "",
      "Ссылка на файл и строку — часть ответа."
    ],
    5: [
      "[5] ЖУРНАЛ",
      "События: task_created → tool_call → tool_result → answer.",
      "Журнал и история сохраняются.",
      "Проверка результата — по критерию, а не по слову «готово».",
      "",
      "Это демонстрация логики; live-прогоны — через herness-cli."
    ]
  };
  let demoIndex = 0;
  function renderDemo() {
    if (demoOut) demoOut.textContent = (DEMO[demoIndex] || DEMO[0]).join("\n");
    if (demoProgress) demoProgress.textContent = `шаг ${demoIndex} из 5`;
    demoStepButtons.forEach((b) => {
      const n = Number(b.dataset.demoStep);
      b.classList.toggle("active", n === demoIndex);
      b.setAttribute("aria-pressed", n === demoIndex ? "true" : "false");
    });
    const next = $("#demoNext");
    if (next) next.disabled = demoIndex >= 5;
  }
  demoStepButtons.forEach((b) => b.addEventListener("click", () => {
    const n = Number(b.dataset.demoStep);
    if (Number.isFinite(n)) { demoIndex = Math.max(0, Math.min(5, n)); renderDemo(); }
  }));
  if ($("#demoNext")) $("#demoNext").addEventListener("click", () => {
    demoIndex = Math.min(5, demoIndex + 1); renderDemo();
  });
  if ($("#demoReset")) $("#demoReset").addEventListener("click", () => {
    demoIndex = 0; renderDemo();
  });
  renderDemo();

  /* ---------- theme / CRT ---------- */
  const themes = ["night", "sunset", "dawn"];
  const themeBtn = $("#themeBtn");
  function setTheme(name, save = true) {
    if (!themes.includes(name)) name = "night";
    document.body.dataset.theme = name;
    if (save) { try { localStorage.setItem("herness-site-theme", name); } catch {} }
    if (themeBtn) themeBtn.setAttribute("aria-label", "Палитра: " + name);
    if (typeof resizeStars === "function") { resizeStars(); }
    if (!reducedMotion) { cancelAnimationFrame(raf); raf = requestAnimationFrame(starLoop); }
  }
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const i = themes.indexOf(document.body.dataset.theme || "night");
      setTheme(themes[(i + 1) % themes.length]);
    });
  }
  try { const savedTheme = localStorage.getItem("herness-site-theme"); if (savedTheme) setTheme(savedTheme, false); } catch {}
  const crtBtn = $("#crtBtn");
  function setCrt(on, save = true) {
    document.body.classList.toggle("crt-off", !on);
    if (crtBtn) crtBtn.setAttribute("aria-pressed", on ? "true" : "false");
    if (save) { try { localStorage.setItem("herness-site-crt", on ? "1" : "0"); } catch {} }
  }
  if (crtBtn) crtBtn.addEventListener("click", () => setCrt(document.body.classList.contains("crt-off"), true));
  try { const savedCrt = localStorage.getItem("herness-site-crt"); if (savedCrt === "0") setCrt(false, false); } catch {}

  /* closed modals start hidden */
  modals.forEach((m) => m.setAttribute("aria-hidden", "true"));
})();
