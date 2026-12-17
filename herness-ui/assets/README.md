# assets herness-ui

## Иконка (task-20, D-44) — ВРЕМЕННАЯ

Источник: `viz_face.png` с рабочего стола (OneDrive) — лицо-пиксель на чёрном, решение владельца
D-44. Это **временная иконка**, не финальный бренд; стиль/дизайн-система (task-16) её не меняет.

- `herness.ico` — 16/24/32/48/64/128/256 (ярлыки Desktop/Пуск, окно-иконка в проводнике).
- `herness-icon-256.png` — PNG 256×256 (превью).
- `herness-icon-256.rgba` — RGBA 256×256 без альфы-умножения (встраивается в exe для
  `ViewportBuilder::with_icon` окна/таскбара).
- `viz_face.source` — пометка об источнике.

Сгенерировано из `C:\111\herness-lab\icon-tmp\` (herness-lab, lead). Скрипт генерации — там же.

## Шрифты (task-16, D-40)

- `fonts/Inter-Regular.ttf`, `Inter-Medium.ttf`, `Inter-SemiBold.ttf` — Inter 4.0 (rsms/inter),
  SIL Open Font License 1.1 → `herness-ui/LICENSES/Inter-OFL.txt`.
- `fonts/JetBrainsMono-Regular.ttf`, `JetBrainsMono-Bold.ttf` — JetBrains Mono 2.304
  (JetBrains/JetBrainsMono), SIL OFL 1.1 → `herness-ui/LICENSES/JetBrainsMono-OFL.txt`.
- В UI: Inter — Proportional (400/500 зарегистрированы), JetBrains Mono — Monospace.
- Кириллица поддерживается обоими; эмодзи/редкие символы — фоллбэк Segoe UI Symbol (Windows).
