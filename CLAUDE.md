# Alias8 Scribble – notes for Claude

Repo `alias8-scribble` (renamed from alias8-live on 2026-11-24). The script folder is `Alias8_Scribble` (renamed from `Alias8_Live` on 2026-11-27; it is what Live shows as the Control Surface). `alias8-live` is now a separate, simpler plug-and-play script – don't mix the two.

Ableton Live 12 remote script for the Livid Alias 8 and two Max for Live devices. Its big-text display, **Scribble Monitor**, is a separate repo (`scribble-monitor`, normally cloned next to this one).
Owner: Daniel (writes in Swedish; answer in Swedish, keep code/comments/docs in English).

## Layout
- `Alias8_Scribble/` – the remote script: `Alias8Scribble.py` (Live glue, callbacks, state), `logic.py` (pure logic: rack lists, page styles, voice/role matching), `settings.py` (Daniel's settings), `__init__.py`.
- `Max for Live/` – A8 GR Pre/Post (.amxd + .maxpat; pre.js/post.js are embedded).
- `README.md` + `Read me (Ableton script).html`, `Docs/CHANGES.md` + `Docs/Changes.html`.
- `check-link.sh` – shows where `~/Music/Ableton/User Library/Remote Scripts/Alias8_Scribble` points and creates the symlink to `Alias8_Scribble/` if it's missing (a real folder there is moved to the Desktop as a backup).

## Working rules
- **Live loads this repo directly.** `Remote Scripts/Alias8_Scribble` is a symlink to `Alias8_Scribble/` here (check with `./check-link.sh`). There is one copy: no copying, no deploy step, no md5 comparisons.
- Daniel edits `settings.py` himself, either via the Live folder or in ~/Developer – it's the same file. Check `git diff` before changing it and build on his version. Never overwrite his settings silently.
- After a change: reload the script in Live (see below).
- Every change: test, add a line to `Docs/CHANGES.md`, regenerate `Docs/Changes.html` and `Read me (Ableton script).html` from the markdown (python `markdown`, extensions `tables` + `fenced_code`; keep the existing `<head>`), commit.
- **Speed:** Live calls the callbacks on every knob step (dozens per second). Nothing heavy per step: no walking racks/devices, no building the full viewer state. State is built in `update_display` (every 0.2 s, 0.1 s when `_state_dirty` is set by `_mirror`). Cache anything that walks devices (`_rack_list` 1 s, `_eq_pick` 1.5 s, macro targets in `_tcache`).
- Testing outside Live: a mock-Live harness (fake `Live` / `_Framework` modules); get the module via `sys.modules['Alias8_Scribble.Alias8Scribble']`, class `.Alias8Scribble`; clear `s._rl_cache` after changing devices. Unbound methods can be tested with a `SimpleNamespace` self.
- Scribble Monitor testing (in ../scribble-monitor): run `scribble_monitor.py`, open http://127.0.0.1:8643 (Playwright), call `showState(st)` (cols need `rgb`, `kind`, `selected`, `vol`), then `show(msg)` with `{type:"message", text:"Alias 8: <track> - <macro> <value>", control, target, pickup:false, macro:[n, owner], targets}`. Screenshot at several sizes incl. portrait 1080×1920 (his main view). `node --check` the extracted `<script>`.
- Reload in Live: **restart Live**. Switching Control Surface to None and back does NOT reload the Python modules on Daniel's Mac (Live keeps them cached), so script changes only take effect after a restart. Restart Scribble Monitor when `scribble_monitor.py` changes; pictures are cached ~60 s (Cmd+Shift+R).
- Colour map: the LED colour values (settings.py section 6) need the Alias 8 colour map 0 1 2 3 4 5 6 7 (sysex cmd 34, "Ableton" map). The script asks for it at start, logs "Alias 8 colour map …" and sends `ALIAS8_COLOR_MAP` if it differs. Every bank showing the same colours (teal, flashing blue) = the controller lost the wizard setup (e.g. factory reset) and accepts lights on any channel: run the editor wizard "For the Alias8_Scribble script", all 15 banks, Save to device.
- Live API limits: no access to a device's info text or an External Instrument's MIDI port/channel (MIDI From channel is used). `DeviceParameter.is_enabled == False` for macro-controlled params ("locked"), but their `value` does NOT change while the macro turns (tested 2026-11-26, Live 12.4, also 0.1 s+ later): a script can't see what a macro moves, so `SHOW_MACRO_TARGETS` / `_macro_targets` never find anything (and cost a rack walk per step).

## Concepts (short)
- Pages in `PAGE_ORDER` (track, returns, mix, master ×11, perform = 15 banks); same-named pages behave alike (`canon()`). `START_PAGE = "track"` (set-bank sysex F0 00 01 61 0B 1A <bank> F7).
- Rack list (`rack_list`): outer before inner, `NESTED_RACKS`, depth 2, max 16. Knob group names per rack kind (`rack_kind()`, `QUADRANT_NAMES`, `RACK_LAYOUTS`, chain-name override "{…/…/…/…}").
- Naming marks: track "-" hidden, "…*" focus group; rack "-" hidden, "+" detail rack, "Mix" width rack; macro "*"/"**" Perform knobs; "bus" in a name = bus picture; External Instrument renamed to the synth = synth picture.
- Colour EQ curve in Scribble Monitor's viewer.html (`#eqviz`): EQ Eight mode via `_eq_state`/`_eq_read` (macros "eq"), else name-guess mode (`eqTypeOf`, `EQ_TYPES`).
- Synth pictures: `voice_state(track)` → macros "voice" {synth, image, role, accent, rgb, ch}.
- Scribble Monitor commands: POST /control → UDP 9878: `returns`, `nextrack`, `setrack`, `racktap`, `knob` (mouse drag, merged per tick in `_poll_control` → `_viewer_knob`), `selecttrack` (`_viewer_select`). Dispatch: `_viewer_command`.

## Open (as of 2026-11-13)
- Speed fix not yet confirmed in Live (suspects if still slow: `SHOW_MACRO_TARGETS`, `COLOUR_EQ_FROM_DEVICE`, `_overview`/`_col_state`).
- Colour EQ curve EQ Eight mode not confirmed in Live (param names "N Gain A" etc. assumed).
- A8 GR Post: "Pre works, Post not"; shared-Dict version (v86) unconfirmed.
- 15-bank layout needs the editor wizard "All 15 banks" + "Save to device" (separate repo: livid-editor).

## Pending from the rename (2026-11-22)
- The A8 GR Post.amxd description still says "status viewer" (the .maxpat is updated); re-save the device from the patch in Max when convenient.
