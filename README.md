# Alias8 Scribble – Ableton Live 12 script for the Livid Alias 8

The full setup: five pages, rack macro conventions, naming marks, and the big-text display [Scribble Monitor](https://github.com/nygardsvulkanen/scribble-monitor). The script folder is called `Alias8_Scribble` (was Alias8_Live until 2026-11-27) – that's the name you pick in Live. (This repo was called alias8-live until 2026-11-24; that name now belongs to a new, simpler plug-and-play script.)

Five pages, one job each. Turn the encoder to change page (bank 1–5); the top button row shows the page colour. The order below is the default: `PAGE_ORDER` in `settings.py` (section 0) puts them on other banks, and can repeat a page on up to 15 banks.

| | Page 1 · Perform | Page 2 · Track | Page 3 · Returns | Page 4 · Master | Page 5 · Mix |
|---|---|---|---|---|---|
| Columns | tracks + `!` returns on the right | tracks + one column per `!`/`#` return on the right | every return except `-…` ones, from the left | 8 tracks | 8 tracks |
| Top knobs | Rack macro 1 (Filter Freq) · `!`: return macro 1 | **Selected track's** macros 1–8 | **Selected return's** macros 1–8 | **Master** macros 1–8 | **Pan** |
| Second knobs | Rack macro 2 (Filter Res) · `!`: return macro 2 | Selected track's macros 9–16 | Selected return's macros 9–16 | Master macros 9–16 | **Width** (rack macro 13) |
| Faders | Volume · `!`: return volume · **while a return's bottom button is held: the sends to that return** | Volume · **return columns: the selected track's send** to that return | **The selected return's send into the return in that column** (own column: its volume) | Track volume | Volume |
| Master fader | Master volume | same | same | same | same |
| Top buttons | **Tap = mute** (red), **hold = solo** (blue) | same | same (the returns) | same | same |
| Bottom buttons | **Tap = select**, **hold = arm** (groups: fold), **double-tap = go to the Track page** (also on Master and Mix) · `!`: **hold = send layer, double-tap = go to the Returns page** | same · return columns: select the return | **Tap = select the return** | same as page 1 | same as page 1 |
| Top row colour | unlit | teal | yellow | blue | green |
| Encoder (CC mode) | Scroll tracks | Scroll | Scroll | **Tempo** | Scroll |

## Page 1 · Perform

The page you play on. Tracks: filter frequency and resonance (rack macros 1–2) on the knobs, volume on the faders.

Every `!` return gets a column on the right (up to 4, `MAX_RETURN_COLUMNS`): macro 1, macro 2 and the return's volume (`RETURN_COLUMN`).

**Send layer:** hold a return's bottom button and the track faders set how much each track sends to that return. The held button lights white, the tracks' top buttons blink yellow, and Live's status bar says "faders = sends to …". Let go and the faders are volume again. The faders pick up (they do nothing until they reach the current send or volume), so nothing jumps when you switch. The return buttons on page 1 don't change the track selected in Live, so page 2 keeps your track; they only choose which return page 3 shows. `HOLD_RETURN_SENDS = False` turns the layer off; `LAYER_BLINK_ON` / `LAYER_BLINK_OFF` set the timing.

**Send layer on the Returns page:** hold a return's bottom button and the top buttons become the 8 tracks (from where you're scrolled), in their colours; the faders set each track's send to that return. Tap a top button = mute (the button goes dark), hold = solo. The return's button blinks in its own colour; the other returns keep theirs. Let go and the faders are the sends between the returns again. **Double-tap** the return to lock the layer (both hands for the faders); tap it again to unlock, or tap another return to move the lock there. The faders pick up. `RETURNS_SEND_LAYER = False` turns it off. The viewer shows the tracks with their send as the bar, and the fader legend says SEND → … .

**Double-tap to jump (Perform, Master and Mix pages):** double-tap a track's bottom button and it's selected and the Alias 8 switches to the Track page (its rack on the knobs); double-tap a return's bottom button and it switches to the Returns page with that return. The script switches the controller's bank itself (sysex `ALIAS8_SET_BANK_SYSEX`). `DOUBLE_TAP_JUMP_PAGES` (section 2 of settings.py) lists the pages where it works, `()` = nowhere; `DOUBLE_TAP_SECONDS` sets how quick the two taps must be.

On the Perform page the Scribble Monitor shows the two knobs of every column (macro 1 and 2, or the return's own macros) straight above its button, in the track's colour. The Mix page shows the same way: pan (the arc grows from the centre) and width for every track. In portrait both pages show channel strips instead, two rows of four: each column's two knobs (with their macro names), a tall volume bar beside them (with the level meter, gain reduction, a blue S when soloed and a red dot when armed), the name below and the controller column number top left. A muted strip is grey, the selected one has a white outline; each row has its fader legend above.

## Page 2 · Track

All 16 knobs are the selected track's rack macros. The last columns belong to the `!` and `#` returns, left to right (Send A first; up to 8, `MAX_TRACK_PAGE_RETURNS`): the fader sets the selected track's send to that return, the top button mutes/solos the return, and the bottom button selects the return, so the knobs show its macros (the return faders then show the return volumes). Tap a track's button to go back.

The page follows the track you select (bottom buttons, or with the mouse); Live's status bar shows its name.

**The rack layout** (every instrument rack: Bass, Lead, Pad, Kick, Snare, Mid/Perc, Textural · Add, Textural · Process). Knob N is always macro N of the track's outer rack:

| Row | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Top (macros 1–8) | Filter Freq | Filter Res | Filter Mod Amount | Filter Mod Rate | Comp Dry/Wet | Comp Threshold | Comp Attack | Comp Release |
| Bottom (macros 9–16) | Character (hero) | Character (partner) | Character | Character | **Stereo Width** | Insert FX Amount | Insert FX Time/Size | Cleanup EQ |

- Four groups: **Tone / filter** 1–4 and **Dynamics** 5–8 are the same on every rack; **Character** 9–12 changes per instrument; **Space / cleanup** 13–16 has Width on 13 and Cleanup EQ on 16 everywhere, the insert effect on 14–15. The Scribble Monitor shows them by role: Tone blue, Dynamics green, Character orange, Space purple.
- **Return racks** have their own four roles: **Space** 1–4 (size or time, decay or feedback, pre-delay or blur, density or weight), **Colour** 5–8 (tail brightness, movement, one signature control), **Sidechain** 9–12 (a sidechained compressor that pushes the tail down while the source plays), **Output** 13–16 (width, tail drive, performance filter, cleanup). On the Returns page the viewer names the groups this way, in the same colours by position as the track racks: Space blue, Colour orange, Sidechain green, Output purple.
- **The Master rack** has **Filter** 1–4 (Filter Freq, Res, LFO Amount, LFO Rate), **Glue** 5–8 (Glue Compressor Dry/Wet, Threshold, Attack, Release), **Drive** 9–12 (Drive, Drive Dry/Wet, Gain Low, Gain High) and **Output** 13–16 (Width, Limiter Gain, Limiter Ceiling, Bass Mono). On the Master page the viewer uses these names, in the colours of the matching track roles (Filter blue, Glue green, Drive orange, Output purple).
- Clockwise always means more (brighter, more compression, wider, more effect); the script passes the full range and never inverts a knob.
- A macro with nothing mapped (e.g. 14–15 on the Kick rack) is empty: its knob does nothing and the viewer shows it empty (`EMPTY_MACROS_OFF`, Live 11 or newer).
- MIDI Effect Racks are passed over: the script uses the first instrument, drum or audio effect rack on the track (`SKIP_MIDI_RACKS`, section 4 of settings.py).

## Page 3 · Returns

**Every return** from the far left (up to 8), except returns named with a `-` in front (e.g. `-Sidechain Bus`, `RETURN_SKIP_PREFIX`); the `!` and `#` marks don't matter here. Tap a bottom button to choose the return the 16 knobs control (macros 1–16 of its first rack). The faders set how much the selected return sends into the return in each column; in its own column the fader is its volume. Live turns return-to-return sends off by default: right-click a send on the return and enable it first. Careful with two returns sending into each other: that can feed back.

## Page 4 · Master

All 16 knobs are the macros of the first rack on the Master track. 8 tracks, faders = volume. The encoder changes the tempo here.

## Page 5 · Mix

8 tracks: pan, width and volume. Width is macro 8 of the track's rack named **Mix** (`MIX_RACK_NAME`, `MIX_RACK_MACRO`; it may sit inside another rack or be hidden with "-"); a track without one uses macro `MIX_WIDTH_MACRO` of its first rack.

## Everywhere

On every page, the **selected track's bottom button gives a short white flash** once a second (a white track flashes dark). In `settings.py`, `SELECT_BLINK_ON` and `SELECT_BLINK_OFF` set how many seconds it shows its colour and how long the flash is (0.85 and 0.15 by default), `SELECT_BLINK_COLOR` the flash colour (`OFF` = the old dark blink); `SELECT_BLINK = False` turns it off.

Armed tracks blink fast on every page (`ARM_BLINK_ON` / `ARM_BLINK_OFF` in `settings.py`, 0.2 s each; `ARM_BLINK = False` = steady red). Arming **and** disarming need the 0.4 s hold, so a quick touch never disarms a track.

**Feedback in Live's status bar:** while you turn a knob or move a fader, the status bar shows what it controls and the value, e.g. "Bass - Cutoff 64 %" (`SHOW_VALUES`). If a control is waiting for pickup, it says which way to turn it ("turn up to 72 %", `PICKUP_HINTS`), and the column's bottom button flashes white once when it catches the value (`CATCH_FLASH_TICKS`). All knobs and faders are handled by the script with pickup, so nothing jumps when you change page or track.

**Skipped tracks:** tracks whose name starts with **-** (e.g. `-Resample`, `-Reference`) are left out of the columns and the scrolling (`TRACK_SKIP_PREFIX`). Tracks inside a folded group are left out too, so a folded group takes one column; hold its bottom button to fold or unfold it.

**Auto-off:** a device inside a rack whose Dry/Wet is on a macro (e.g. Echo's Delay Level, Chorus, Hybrid's Reverb, ChowTape's Tape knob, the Duck depth) is switched off when the macro turns it fully dry, and on again when you turn it up – from the Alias 8, the mouse or automation. Devices you switch off yourself stay off until their Dry/Wet moves; one whose Device On is mapped is left alone. `AUTO_OFF` (True/False), `AUTO_OFF_BELOW` (1 = below 1 of 127) and `AUTO_OFF_NAMES` (which parameter names count) in section 7.

**Scroll position** is saved in the Live set, so the same tracks are on the controller when you open it again (`REMEMBER_SCROLL`).

Top buttons, every page: a short press toggles mute (on a soloed track it just ends the solo, and mute stays as it was), holding the button for 0.4 s toggles solo (it switches as soon as the time has passed, so you feel it while holding). Blue = soloed, red = muted. `HOLD_SECONDS` in `settings.py` sets the hold time.

Solo and arm follow Live's **Exclusive** Solo/Arm settings (Settings → Record, Warp & Launch).

## Return tracks

The first character of a return's name decides where it shows up:

| Name | On the controller |
|---|---|
| `!Echo` | A column on the right of page 1 (with the send layer), a send column on page 2, and on page 3 |
| `#Hall` | A send column on page 2, and on page 3 (no column on page 1) |
| no mark | Not on pages 1 and 2, but on page 3 |
| `-Name` | Not on the controller at all |

Send A, B, C … are the `!` and `#` returns together, in Live's order. The letter Live puts in front of a return ("A-#Shimmer") is ignored, so the mark is the first character of the name you type. Rename a return, add or delete one, and the layout changes straight away. Settings: `COLUMN_PREFIX`, `SEND_PREFIX`, `MAX_RETURN_COLUMNS`, `RETURN_COLUMN` in `settings.py`.

**Return tracks need a rack:** on each return, select the effect(s) and press **Cmd+G** to put them in an Audio Effect Rack, then map the parameters to macros (right-click a parameter → Map to Macro). Macros 1–2 are on the `!` columns of page 1, and all 16 on page 3.

"Rack macros" are the macro knobs of the **first rack** on the track (the outer rack, normally the first device). If a track has no rack, its knobs do nothing. Page 4 needs a rack as the first rack on the **Master** track. Macros 9–16: in the rack, click the macro-count button (left side of the rack) and choose 16 to show them.

Ableton has about 70 track colours, but the Alias 8 only has 7, so each track gets the closest one (orange → red, purple → pink, grey → white).

## 1. Prepare the controller (once)

1. Open the Livid editor and connect the Alias 8.
2. Click **setup wizard** → choose **For the Alias8_Scribble script** → **Next** → **Apply**. This writes the layout to **banks 1–5** (each bank of the Alias 8 has its own mapping, and the script uses five pages).
3. Press **save to device**.

This sets knobs to CC 1–16, faders to CC 17–24, the master fader to CC 25, buttons to notes 0–15 (momentary), bank 1–15 to channels 1–15, the colour map the script uses, button lights controlled by Ableton, and the encoder's CC mode to CC 42, relative.

## 2. Install the script (once)

1. Quit Ableton Live.
2. In Finder, go to your **Music** folder → **Ableton** → **User Library**. If there's no **Remote Scripts** folder inside it, create one (exactly that name).
3. Copy the **Alias8_Scribble** folder into **Remote Scripts**. It should end up at:
   `~/Music/Ableton/User Library/Remote Scripts/Alias8_Scribble/`
4. Start Live. Open **Settings → Link, Tempo & MIDI**:
   - **Control Surface:** `Alias8_Scribble`, **Input:** Alias 8, **Output:** Alias 8.
   - In the MIDI ports list, for the Alias 8 **input**: switch **Remote** off. That avoids clashes with old manual MIDI mappings. Keep **Track** on only if you play notes from it.
   - **Takeover Mode** doesn't matter: the script does its own pickup for every knob and fader.
5. If you had MIDI‑mapped these knobs or faders yourself before, delete those mappings (MIDI Map mode → right‑click → Delete), otherwise both will move the same thing.

The button lights should now show your track colours. Live's status bar briefly says "Alias 8 connected".

## Using it

- **Switch pages** with the encoder as usual (bank 1–5 = page 1–5).
- **Return columns from the Alias 8:** on the Perform and Track pages, press the **two rightmost top buttons together** (the second within 0.3 s): the next return-column state, like R in the Scribble Monitor (all → ! → off). Their mute/solo doesn't happen. Pressing them one after the other still mutes as usual. `RETURNS_CHORD` (section 1) can move it to the bottom row (the first button's select is then undone) or turn it off.
- **Knob group names in the viewer** follow the rack the knobs show: the script tells an Instrument Rack, a Drum Rack, an Audio Effect Rack on a track, one on a group track (bus), a return's and the Master's rack apart. The four names per kind are in `QUADRANT_NAMES` (settings.py section 13), and `GR_QUADRANT` says which group has the compressor (where the gain reduction meter goes). Defaults: Tone / Dynamics / Character / Space (bus: Glue in 5–8), returns Space / Colour / Sidechain / Output, Master Filter / Glue / Drive / Output. The colours stay by position. Racks can also get their own layout by name in `RACK_LAYOUTS` (section 13): a rack called **Dynamics** has Comp (orange) in 1–4 and 9–12 and Duck (green) in 5–8 and 13–16, the gain reduction meter in group 1, and a green dot in the rack strip. A rack can name its own groups: add an **empty, muted chain** to the rack and name it with the four names between braces, `{Filter/Envelope/Source/Modulation}`. Those win over `QUADRANT_NAMES`; an empty slot keeps the usual name (`{/Drive//}` renames only group 2), and a `*` after a name puts the gain reduction meter there (`{Filter/Comp*/Colour/Space}`). Live's status bar warns once if that chain isn't muted or has devices in it (an unmuted empty chain in an Audio Effect Rack passes the dry signal a second time). The same braces at the end of the rack's own name work too, but a chain wins. The rack name above the knobs starts with a small icon for the kind: piano keys (instrument), snare with sticks (drum), FX (effect), merging lines (bus), out-and-back arrow (return), speaker (master), MIDI socket (MIDI effect rack).
- **Several racks on a track** (e.g. an instrument rack and an effect rack): the 16 knobs show one rack at a time, the first one to start with. On the Track page, **tap the selected track's bottom button again** for its next rack (round to the first again), right away; quick taps step one rack each. **Rack chords:** top buttons **1 + 2** together = the rack to the left, **2 + 3** = the rack to the right (Track, Returns and Master pages; `RACK_CHORD` in settings.py). (On a return column it waits 0.35 s, since a double-tap there goes to the Returns page.) In the Scribble Monitor, **S** or a click on the rack name does the same (also on the Returns and Master pages); the rack name shows e.g. "Bass FX · 2/2". Racks **inside** a rack count too (`NESTED_RACKS`, `NESTED_RACK_DEPTH`): e.g. an Instrument Rack with a "Wavetable" and a "Tone" rack inside, then an effect rack = 4 to switch between, outer before inner, and the viewer shows the path ("Bass Inst › Wavetable · 2/4"). Nested racks with no macro mapped are left out. Racks inside a **Drum Rack's pads** are shown as "Kit › Kick › Kick FX": by default only those in the pad selected in Live's Drum Rack (the list follows within a second when you click another pad); `DRUM_PAD_RACKS` (section 3) = "selected", "all" or "off". To leave a rack out yourself, start its name with **"-"** (e.g. `-Utility Rack`, any kind of rack): it isn't shown in the viewer, S / the arrow keys / tap-again skip it, and the knobs and the Perform page never start on it. Racks inside it still count and show as if it weren't there (give them their own "-" to hide them too). `RACK_SKIP_PREFIX` in section 3. **Detail racks:** racks side by side inside the same rack whose names start with **"+"** (`+Bass Tone`, `+Bass Motion`) are shown as **one** rack page called "Detail": each knob comes from the first of them whose macro is mapped and not locked (locked = linked to the outer rack's knob). Put each detail rack's free knobs on different positions and the page holds every detail in its own quadrant. `DETAIL_RACK_PREFIX` / `DETAIL_RACK_NAME` in section 3. **Page looks:** the viewer marks Perform, Detail and Dynamics pages with softened or one-colour knob groups, a frame with a tag, and a Perform · Detail · Dynamics strip – each switchable in its settings (Racks); colours in section 13, where `QUADRANT_COLOURS` also sets the standard group colours. A macro that an outer rack's macro controls is locked in Live: the viewer greys it out, and turning its knob makes the status bar say so. MIDI Effect Racks are in the list too, in their place on the track (`SHOW_MIDI_RACKS`, section 4), but the knobs still start on the instrument or effect rack; the viewer shows them with a MIDI-socket icon and the "midi" knob group names. The choice is remembered per track while Live runs. Above the knobs the viewer shows (each switchable in its settings, section **Rack**): **the kind of rack in colour** – a word chip (INSTRUMENT, EFFECT, MIDI …) and the rack name's left edge, and (a separate switch) an outline round the knobs (instrument teal, drum red-orange, effect violet, bus grey, return yellow, master white, MIDI pink); **a strip with every rack on the track**, nested ones smaller with ↳, the current one highlighted, click a chip to go there; and **for a rack inside a rack** a dashed frame (two levels: double) with "NESTED IN …". Keys: **→** or **S** = next rack, **←** = previous rack. The Perform page keeps the first rack, but finds `*` / `**` macros in any rack on the track. `RACK_TAP_TOGGLE` (section 3) and a switch in the viewer's settings turn the tap on or off.
- **Choose the Perform knobs per rack:** put `*` in a rack macro's name (e.g. `Drive*`) and on the Perform page that track's **top knob** controls it instead of macro 1; `**` (e.g. `Shimmer**`) = the **second knob** instead of macro 2. Racks without stars use `PERFORM_MACROS` as before. Works on the `!` return columns too. Only mapped macros count; the first marked one wins. The viewer and the status bar don't show the stars. `PERFORM_STAR_MACROS` in section 2.
- **Track ↔ Returns:** on the Track page, **double-tap a return column's bottom button** to go to the Returns page with that return. On the Returns page, **press a bottom button in a column without a return** to go to the Track page. `TRACK_RETURN_DOUBLE_TAP`, `EMPTY_RETURN_BUTTON_TO_TRACK` in section 2.
- **Groups:** a group track's bottom button shows the group's colour, and every 1.5 s it runs quickly through the colours of the tracks inside (a track with the same light colour as the one before it shows dark, so the pulse is always visible). `GROUP_PULSE`, `GROUP_PULSE_GROUP_COLOR` (include the group's own colour, or only its tracks'), `GROUP_PULSE_REST` (0 = the group colour is one normal step), `GROUP_PULSE_STEP` in section 6.
- **Focus groups:** end a group's name with `*` (e.g. `Drums*`). Tap its bottom button and every page shows only that group and its tracks: buttons, knobs and faders (the return columns stay). Tap the group's button again (column 1) for all tracks. A folded group is unfolded while in focus and folded again afterwards. On pages with double-tap jump, a double-tap still jumps to the Track page instead (the focus waits that long before it switches). Another `*` group inside it can be tapped to focus on that one. `FOCUS_SUFFIX` in section 8.
- **Scrolling / tempo:** press the encoder until the display shows **CC**. Turning it moves the track columns through your tracks (the return columns stay where they are); Ableton shows a coloured box around them, and the status bar says e.g. "tracks 7–12 of 20". On page 4 it changes the tempo instead. Press the encoder again to go back to changing pages. In `settings.py`, `ENCODER_MODE = "scroll"` or `"tempo"` makes it always do one of them, and `SCROLL_CLICKS = 2` makes scrolling slower.
- The lights refresh every couple of seconds, so after switching banks or re‑plugging, the right colours come back by themselves.

## Changing things

All the settings are in **`Alias8_Scribble/settings.py`**: open it in any text editor (TextEdit: Format → Make Plain Text). It starts with a contents list, and every setting has a comment. Change a value, save, and restart Live (setting Control Surface to None and back doesn't always load the change). The other two files are program code; you don't need to open them.

| I want to … | Section in settings.py | Setting |
|---|---|---|
| Reorder the pages, drop one, or repeat one (up to 15 banks, e.g. several Master banks) | 0 Pages | `PAGE_ORDER` (each page keeps its colour, `PAGE_COLORS` in section 6; the viewer follows; a repeated page works like the first one). More than 5 banks: run the editor's setup wizard with **All 15 banks** |
| Colour of an unlit page (`OFF`) in the Scribble Monitor | 6 Lights and colours | `UNLIT_VIEWER_COLOR` (a colour code like `"#4a4f57"`; the controller stays unlit) |
| Use other `!` / `#` marks for returns | 1 Return tracks | `COLUMN_PREFIX`, `SEND_PREFIX` |
| Fewer return columns on page 1 (0 = all tracks) | 1 Return tracks | `MAX_RETURN_COLUMNS` |
| Other macros on page 1's track knobs | 2 Page 1 | `PERFORM_MACROS` |
| Other macros / volume on page 1's return columns | 2 Page 1 | `RETURN_COLUMN` |
| Turn the send layer off, or change its blink | 2 Page 1 | `HOLD_RETURN_SENDS`, `LAYER_BLINK_ON/_OFF` |
| Fewer return columns on page 2 | 3 Page 2 | `MAX_TRACK_PAGE_RETURNS` |
| Another macro than Width (13) on page 5 | 4 Page 3 / Page 5 | `MIX_WIDTH_MACRO` |
| Longer or shorter hold (solo, arm) | 5 Buttons and timing | `HOLD_SECONDS` |
| Slower or faster double-tap | 5 Buttons and timing | `DOUBLE_TAP_SECONDS` |
| Other page colours | 6 Lights and colours | `PAGE_COLORS` |
| Selected-track flash, armed blink | 6 Lights and colours | `SELECT_BLINK_ON/_OFF/_COLOR`, `ARM_BLINK_ON/_OFF` |
| No pickup (values jump) | 7 Knobs, faders, status bar | `PICKUP = False` |
| Fewer messages in the status bar | 7 Knobs, faders, status bar | `SHOW_VALUES`, `PICKUP_HINTS` |
| Another mark for skipped tracks | 8 Tracks | `TRACK_SKIP_PREFIX` |
| Encoder: always scroll / always tempo | 9 Encoder | `ENCODER_MODE` |
| Slower scrolling, other tempo steps | 9 Encoder | `SCROLL_CLICKS`, `TEMPO_STEP` |

Section 10 (Hardware) must match what the Livid editor wrote to the controller, so only change it together with the editor.

## Scribble Monitor (big-text window)

Everything the script writes to Live's status bar, plus the controller state, is sent over UDP to **Scribble Monitor**, a big-text window in your browser (separate repo: `scribble-monitor`). Start it with *Start Scribble Monitor.command* and open http://localhost:8643. Settings: section 12 of settings.py (`STATUS_MIRROR*`, `STATUS_CONTROL_PORT`). With the mouse you can turn the 16 macro knobs there (drag up/down, Shift = fine, or the scroll wheel) and click a track to select it; the Alias 8's knobs pick up again afterwards.

## If it doesn't work

- Live writes errors to its log: `~/Library/Preferences/Ableton/Live 12.x.x/Log.txt`. Search for `Alias8`. `DEBUG = True` in `settings.py` writes the columns it sees there too.
- Check that the Control Surface row shows **Alias8_Scribble** with the Alias 8 as both input and output.
- Wrong or no colours, or a page doesn't work: run the wizard's **Ableton script** option again (it sets up banks 1–5) and **save to device**.
- The tempo changes the wrong way: change `TEMPO_STEP = 1.0` to `-1.0` in `settings.py`.

This script was written and tested against a simulated Live, not a real one. If something misbehaves, the log line plus a short description is enough to fix it.

## License

MIT – see `LICENSE`.
