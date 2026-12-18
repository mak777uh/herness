from pathlib import Path
p=Path(r"C:\111\herness-lab\tmp\t337-goalmaps\A-tree-inspector.html")
s=p.read_text(encoding="utf-8")
start=s.index('    <aside class="pane inspector">')
end=s.index('    </aside>', start)+len('    </aside>')
edit='''    <aside class="pane inspector edit-pane">
      <div class="ins-head">
        <div class="ins-top"><span class="edit-kicker">Цель 1.3 · редактирует</span><span class="avatar">В</span><span>вы — владелец</span><span class="spacer"></span><span>v3 → v4</span></div>
        <div class="edit-title">Редактировать цель</div>
        <div class="edit-sub">Сохраним как <b style="color:var(--txt2)">v4</b> с автором «владелец» и причиной. Агент увидит новую версию и уведомление.</div>
      </div>
      <div class="form">
        <div class="field">
          <div class="label">Формулировка <span class="req">*</span></div>
          <div class="input area focus">Цели видны как живая карта: дерево, критерий и доказательства — в одном месте.</div>
        </div>
        <div class="field">
          <div class="label">Критерий готовности · done_when</div>
          <div class="input area">Владелец находит подцель и её доказательство за два клика; агент читает ту же карту без пересказа.</div>
        </div>
        <div class="field">
          <div class="label">Следующий шаг</div>
          <div class="input">Выбрать направление и показать владельцу.</div>
        </div>
        <div class="field">
          <div class="label">Почему изменилось <span class="req">*</span></div>
          <div class="input">Сделать формулировку короче и убрать «список задач».</div>
        </div>
        <div class="diff-preview">
          <div class="label" style="margin-bottom:3px">Станет новой версией</div>
          <span class="old">Цели видны как дерево, а не как ещё один список задач.</span><span class="arrow">→</span><span class="new">Цели видны как живая карта: дерево, критерий и доказательства — в одном месте.</span>
        </div>
        <div class="edit-version"><span class="verchip owner">v4 · владелец</span><span class="ok">● новая версия</span><span class="sep-dot"></span><span>v3 → v4</span><span style="margin-left:auto">агент увидит автора</span></div>
      </div>
      <div class="edit-actions">
        <button class="btn save">Сохранить как v4</button>
        <button class="btn">Отменить</button>
        <span class="hint">Параллельная правка?<br>Если v3 уже изменилась — попросим перечитать.</span>
      </div>
    </aside>'''
s=s[:start]+edit+s[end:]
s=s.replace('A · «Дерево + инспектор» · рекомендуется · темп-макет T-337','A · «Дерево + инспектор» · редактирование владельцем · макет T-337')
Path(r"C:\111\herness-lab\tmp\t337-goalmaps\A-owner-edit.html").write_text(s,encoding="utf-8")
print("written", len(s))
