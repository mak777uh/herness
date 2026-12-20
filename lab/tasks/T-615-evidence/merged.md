# Merged screen-shell state (pixels/OCR + optional UIA enrichment)

- source_layer: `pixel+uia` · uia_enabled: `True` · threshold: `0.5`
- stats: `{"added": 0, "candidates": 3, "conflicts": 3, "matched": 3, "skipped_unnamed": 0, "skipped_windows": 1}`

| eid | source | text | ocr_text (audit) | rect_px | uia role | uia name | automation_id | patterns | IoU |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| px-button | ocr | Save | Sove | [88, 161, 120, 34] | pane | Save | 413139116 |  | 1.0 |
| px-label | ocr | Export saved. Invoice 2026. | Export saved. Inv0ice 2O26. | [88, 115, 235, 31] | pane | Export saved. Invoice 2026. | 542379366 |  | 1.0 |
| px-title | ocr | AV UIA native probe |  | [60, 60, 520, 30] |  |  |  |  |  |
| px-unmatched | pixel | watermark |  | [400, 400, 60, 20] |  |  |  |  |  |
| px-value | ocr | typed-value | typed-vаlue | [88, 211, 240, 20] | pane | typed-value | 72362858 |  | 1.0 |

## Conflicts (UIA name preferred; original OCR text kept in ocr_text)

- px-label (IoU 1.0): OCR `Export saved. Inv0ice 2O26.` → UIA `Export saved. Invoice 2026.`
- px-button (IoU 1.0): OCR `Sove` → UIA `Save`
- px-value (IoU 1.0): OCR `typed-vаlue` → UIA `typed-value`

## Skipped UIA nodes

- uia-0: window
