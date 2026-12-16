import json
s=json.load(open(r"C:\Users\Admin\AppData\Local\herness-ui\data\state.json",encoding="utf-8"))
print("active_cell",s.get("active_cell")); print("cells",[(c.get("id"),c.get("kind"),c.get("name"),c.get("project_id")) for c in s.get("cells",[])][:6]); print("sessions",[(x.get("id"),x.get("cell_id"),x.get("title")) for x in s.get("sessions",[])][:8]); print("active_sessions",s.get("active_sessions"))
