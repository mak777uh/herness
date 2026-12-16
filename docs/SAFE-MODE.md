# SAFE-MODE (UI, D-83/task-59 slice)

Флаг `data/safe-mode` в домашнем каталоге UI (`--ui-home` у rescue) включает
безопасный режим **при следующем старте UI**:

- UI-модули не загружаются и не включаются;
- AUTO_ASK отменяется; continuous, авто-разбор доски и авто-раунд цели не
  запускаются;
- показывается баннер; владелец может вручную писать в чат.

Включить/снять (root/intake/история не меняются):

```powershell
python bin/rescue.py safe-mode --on --ui-home C:\Users\Admin\AppData\Local\herness-ui --reason "инцидент"
python bin/rescue.py safe-mode --off --ui-home C:\Users\Admin\AppData\Local\herness-ui
```

После `--on`/`--off` перезапустите UI. Это флаг, **не** owner-auth и не откат;
rollback/restore/watchdog остаются task-59.
