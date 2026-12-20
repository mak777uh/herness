# T-633 — offline deterministic contract tests для `tools/av_shell_pilot.py` (PILOT-SENSOR) (executor-research)

Дата: 2026-12-20. Verdict: **PASS** — `tests/test_av_shell_pilot_contract.py`: **15/15 OK**, синтетические кадры in-memory only; реальный захват/Tk/OCR/сеть/диск-кадры не использовались. Регрессия T-627 `tests/test_av_shell_pilot.py` — проходит (лог reg-t627.log).

## Что покрыто (контракт чистых helper'ов)
- **Synthetic frames**: `pack_rgb24` из списка строк == packed bytes (hash совпадает; identity для bytes); identical frames → `tile_diff` пуст, `rois_from_tiles`/`tile_rects`/`merge_neighbor_rois` пусты.
- **Tile diff boundary**: изменение 1 пикселя в тайле (3,2) → `coordinate=True` ровно `{x:48,y:32,w:16,h:16}`, `(tx,ty)` список ровно `[(3,2)]`; `tile_rects`→`[[48,32,16,16]]`; `rois_from_tiles(margin=6)` → `[[42,26,22,22]]` (клип у правого края 64); `text_line_roi` тонкой строки → `[0,26,64,22]` (full-width band с клипом); crop изменённого ≠ crop неизменного.
- **Frame edge / incomplete tile**: 50×47 tile 16, изменение последнего пикселя → `[{x:48,y:32,w:2,h:15}]` — неполный тайл обрезан к кадру; `tile_rects` клипует; ROIs внутри кадра; `(99,99)` отбрасывается; `(-1,-1)` clamp к origin (задокументированная реализация); `expand_rect([48,32,2,15],6,50,47)` → `[42,26,8,21]`.
- **Empty ROI / invalid crops**: `crop_rgb24` ValueError для нулевого w/h, отрицательных, выхода за кадр, неполного/лишнего буфера; полный кадр crop == frame.
- **Incomplete/truncated frames**: `av_shell_capture.tile_diff` ValueError для short, oversize, empty, half-size buffers, `None` baseline (absent baseline не разрешён), tile 0/отрицательный.
- **Determinism/hashes**: 3 повтора diff → одинаковый repr; sha256 различных кадров различны, повторяемость; frame_hash совпадает с hashlib.
- **ROI invariants/merge**: все ROIs внутри кадра, w/h>0; merge уменьшает/сохраняет число и union содержит каждый исходный rect; симметрия merge по порядку входа и сортировка по (y,x); gap точность (gap=2 merge 10-wide + [12,..] → 17-wide; gap=1 — отдельно).
- **Event line / summary_metrics**: `event_line` shape (ts/frame/changed_tiles/rois rect/ocr_text/ms), JSON-стабильность; `summary_metrics` synthetic: frames 3, changed_frames [1], new_text_seen True, new_text_roi_hits 2, old hits 1; empty events → frames 0, mean None, new_text_seen False; детерминированный повтор.
- **merge_observation_state**: стабильный eid по overlap (roi-0 kept, text обновлён, prev не мутирован); пустой текст → "?" conf 0; control chars → пробелы; **честно отмеченная особенность реализации**: eid по умолчанию `roi-<index>` — при одном новом не-перекрывающемся ROI индекс 0 перезаписывает roi-0 (задокументировано в тесте как quirk, не исправлялось в T-627 коде).
- **render_state / render_state_delta / measure_text / ocr_matches_expected**: deterministic string projection (содержит Invoice 2026), delta str; CER/edit distance/hit rate, match case-insensitive/whitespace.

## Evidence
- `python tests/test_av_shell_pilot_contract.py` → `lab/tasks/T-633-evidence/unittest-t633.log`: **Ran 15 tests — OK** (3 итерации исправления тестовых ожиданий: неверная координата 5*16+7 при W=64; клип ROI и text-line по нижнему/правому краю; eid-quirk merge; clamp отрицательных x,y — ожидания приведены к фактической семантике, не ослаблены).
- `python tests/test_av_shell_pilot.py` → `lab/tasks/T-633-evidence/reg-t627.log`: регрессия чистой части T-627 — OK.
- Синтетические кадры — чистый Python (`solid`, `put` rect в packed RGB24), PIL/numpy не требуются; без capture/Tk/OCR/сети/диска.

## Честные границы
- Только pure helpers (`pack_rgb24`, `tile_diff` через `av_shell_capture`/validators, `tile_rects`, `expand_rect`, `rois_from_tiles`, `text_line_roi`, `merge_neighbor_rois`, `crop_rgb24`, `rgb24_to_rows`, `measure_text`, `ocr_matches_expected`, `event_line`, `merge_observation_state`, `render_state`, `measure_text`, `summary_metrics`); live DXGI/PrintWindow/Tesseract/Tk не запускались (недоступно/запрещено в этой задаче).
- Обнаруженные особенности исходной реализации (не баги T-633, отмечены): `tile_rects` для отрицательных x/y не сжимает w/h (clamp к 0); `merge_observation_state` при одном новом неперекрывающемся ROI с индексом 0 может перезаписать roi-0 (eid collision) — потенциальный follow-up для T-627.
- Код `tools/av_shell_pilot.py` в этой задаче не менялся.
