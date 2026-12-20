import inspect, sys
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_capture as c, av_screen_terminal as t
print("=== tile_diff ===\n" + inspect.getsource(c.tile_diff))
print("=== coalesce_tiles ===\n" + inspect.getsource(c.coalesce_tiles))
print("=== packed_rgb ===\n" + inspect.getsource(c.packed_rgb))
print("=== TerminalInput ===\n" + inspect.getsource(t.TerminalInput))
print("=== render_screen ===\n" + inspect.getsource(t.render_screen))
print("=== render_delta ===\n" + inspect.getsource(t.render_delta))
print("=== state_from_stream doc ===\n" + (t.state_from_stream.__doc__ or "")[:600])
