import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-549-evidence'; ui=r'C:\111\herness-ui-rs'
ucommit=subprocess.check_output(['git','-C',ui,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-548-MOJIBAKE-FIX — WSL/python child output decode (T-549)

**Вердикт: PARTIAL** (herness-ui-rs commit `{ucommit}`, `src/room.rs`). Сделано: helper `decode_output_bytes` (strict UTF-8 → CP866 OEM Russian fallback) применён к stdout/stderr `check_room` (`manifest_check_attempt`) и `accept-run`; python-ребёнку добавлены `PYTHONIOENCODING=utf-8` и `PYTHONUTF8=1`; unit-тесты 3/3 (CP866 «Ошибка: комната не готова» → читаемо без U+FFFD; UTF-8 сохраняется; env/декодер подключены). **НЕ получилось подтвердить фикс на реальном кадре:** свежий offscreen-кадр (gnu build rc0, CSS 1024×768, capture-хук `HERNESS_UI_READINESS_DETAILS=1`, temp-home, exit 0) всё ещё показывает кракозябры в тексте проблемы: `shot-1024x768-mojibake-fixed.png` побайтово идентичен старому (sha 8886eea8…, 675874 байт). Значит реальный поток stderr из WSL/powershell — не CP866-байты, а, вероятно, UTF-16LE (или другой кодпейдж/двойное декодирование в `check_room`) — требует отдельного анализа; фикс CP866 корректен для CP866-байт, но реальный источник кракозябр не покрыт.

## Что сделано
- `decode_output_bytes(bytes)`: `std::str::from_utf8` strict → иначе CP866 high-half маппинг (А..Я 0x80..0x9F, а..п 0xA0..0xAF, р..я 0xE0..0xEF, ё/Ё 0xF0/0xF1, box drawing 0xB0..0xDF и пр.) — без U+FFFD для русского OEM.
- `manifest_check_attempt`: `cmd.env("PYTHONIOENCODING","utf-8").env("PYTHONUTF8","1")`; stdout/stderr через `decode_output_bytes`.
- Accept-run блок (~779): stdout/stderr через `decode_output_bytes`.
- Unit tests `room::t549_decode_output_bytes_tests`: cp866 russian error readable (assert exact «Ошибка: комната не готова», no U+FFFD), valid UTF-8 unchanged, source wiring asserts (env pair + ≥2 decoder uses). **3/3 rc0** (`lib-t549.log`).
- Регрессия `t547` 1/1 rc0.

## Свежий кадр / honest finding
- `shot-1024x768-mojibake-fixed.png` (png 1280×960 = CSS 1024×768, 675874 байт) — окно «Подробности готовности комнаты», красная плашка, кнопки, bright placeholder; **текст проблемы по-прежнему нечитаемый** (латиница/символы), идентичен кадру T-548 — т.е. реальный поток WSL stderr не декодировался ни PYTHONIOENCODING/PYTHONUTF8 (WSL-часть), ни CP866 fallback (значит это не cp866). Вероятно, PowerShell/WSL отдаёт UTF-16LE или смесь; нужен отдельный фикс декодирования реального потока (например определить BOM/нулевые байты → UTF-16LE) и/или фильтрация проблем. В этом срезе не сделано.

## Ограничения
- Подтверждён unit-уровень CP866/UTF-8 и подключение env; фактический кадр показывает, что реальный источник кракозябр иной (UTF-16LE/другое) — фикс на живом кадре НЕ подтверждён (честный PARTIAL).
- Один offscreen-кадр, temp-home, не live CUA.
'''
rep=r'C:\111\herness\lab\reports\T-548-MOJIBAKE-FIX.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-549-evidence/lib-t549.log","rc":0,"sha256":sha(os.path.join(ev,'lib-t549.log'))},{"kind":"file","ref":"lab/tasks/T-549-evidence/shot-1024x768-mojibake-fixed.png","sha256":sha(os.path.join(ev,'shot-1024x768-mojibake-fixed.png'))},{"kind":"report","ref":"lab/reports/T-548-MOJIBAKE-FIX.md","sha256":sha(rep)},{"kind":"command","ref":"lab/tasks/T-549-evidence/build-gnu.log","rc":0,"sha256":sha(os.path.join(ev,'build-gnu.log'))},{"kind":"file","ref":r"C:\111\herness-ui-rs\src\room.rs","sha256":sha(r"C:\111\herness-ui-rs\src\room.rs")}]
res={"verdict":"PARTIAL","reason":"decode_output_bytes strict UTF-8 → CP866 OEM Russian fallback wired into check_room + accept-run stdout/stderr; PYTHONIOENCODING=utf-8/PYTHONUTF8=1 for python child; unit tests 3/3 rc0 (CP866 russian text readable, no U+FFFD, UTF-8 preserved, wiring). BUT fresh offscreen frame still shows mojibake (identical to pre-fix), so real WSL stderr bytes are not cp866 (likely UTF-16LE/other) — live-frame fix not confirmed.","evidence":evid,"limitations":"Real frame mojibake persists (not cp866; likely UTF-16LE from WSL/PowerShell); CP866 fallback verified only by unit test; no live CUA; one offscreen frame.","ui_evidence":"Visual: PARTIAL — fresh offscreen frame shot-1024x768-mojibake-fixed.png (1280x960 png, CSS 1024x768) still shows unreadable mojibake problem text (identical sha 8886eea8… to T-548), window/chrome/buttons/placeholder fine; capture hook HERNESS_UI_READINESS_DETAILS=1, gnu build rc0. Unit: lib-t549.log 3/3 rc0 (CP866 decoded readable, UTF-8 kept). Interaction: not run; Usability: not run; live CUA not run — limitation. Report lab/reports/T-548-MOJIBAKE-FIX.md; source herness-ui-rs/src/room.rs (decode_output_bytes).","agent_impact":"no","agent_note":"не влияет: только декодирование вывода дочерних процессов WSL/python в room.rs; внешние контракты не менялись"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-549-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',ucommit)
