# Cached semantics — inspected installed dxcam 0.3.0 source

- `grab` defaults `new_frame_only=True`. `_grab` first calls `_acquire_new_frame`. If that returns false, true returns None; false returns cached last region array via `_get_cached_grab_frame`.
- `DXCamera._uses_early_release()` uses `DXGIDuplicator.early_release_frame` true; true path calls `release_frame`.
- `DXGIDuplicator.update_frame` has `wait_for_frame` ignored for this DXGI path. It calls `AcquireNextFrame(0,...)`. `DXGI_ERROR_WAIT_TIMEOUT_U32` sets `updated=False`, returns True to caller. An acquired ID3D11Texture2D with successful interface conversion sets `updated=True`.
- `latest_frame_ticks` only advances on nonzero Present or Mouse time. Final paired test recorded -1 ticks even for 18 fresh returns; no redraw count is established from timestamp.
- Final false-flag rescue controls returned full RGB different from last sampled pixels; origin is not identified as truly cached vs fresh identical vs stale. Public API has no is_from_cache flag. Source code provides cache semantics, observed pixel records determine actual visual delta.
- No third-party source files copied into repo; tiny observations are from the installed temp package. Raw package output at probe is not complete desktop-image data.
