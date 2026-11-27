# =====================================================================================================
#  Alias8_Scribble – SETTINGS
#
#  Everything you might want to change is in this file. Change a value, save, and restart Live
#  (or choose "None" and then "Alias8_Scribble" again under Control Surface).
#  You never need to open the other files.
#
#  CONTENTS
#    0. Pages ..................... which page is on which bank (reorder them here)
#    1. Return tracks ............. which returns get a column, the ! and # marks
#    2. Perform page .............. filter/resonance macros, return columns, the send layer, double-tap
#    3. Track page ................ return columns for the selected track's sends
#    4. Returns page / Mix page ... which returns the Returns page shows; the width macro, MIDI racks
#    5. Buttons and timing ........ hold time, double-tap time
#    6. Lights and colours ........ page colours, blink speeds
#    7. Knobs, faders, status bar . pickup, value display
#    8. Tracks .................... skipped tracks, scroll memory
#    9. Encoder, tempo, scrolling . what the encoder does in CC mode
#   10. Hardware .................. only change together with the Livid editor
#   11. Troubleshooting ........... DEBUG
#   12. Scribble Monitor ............ mirror the status bar to a big-text window
#   13. Knob group names .......... what the viewer calls the 4 knob groups, per kind of rack
#   14. Synth pictures ............ which synth and role a track is (picture + graphic behind the viewer's knobs)
#
#  THE PAGES (in the order of PAGE_ORDER, section 0)
#    Perform  tracks: filter / resonance / volume; "!" returns: macro 1 / macro 2 / return volume.
#             Hold a "!" return's bottom button: the track faders set the sends to that return.
#    Track    16 knobs = the selected track's macros; return columns: fader = its send to that return
#    Returns  16 knobs = the selected return's macros; faders = its sends into the other returns;
#             hold/double-tap a return = faders are the 8 tracks' sends to it
#    Master   16 knobs = the Master rack's macros; 8 tracks, faders = volume
#    Mix      8 tracks: pan / width / volume
#
#  Macro numbers are 1-16: the macro knobs of the FIRST rack on the track (the outer rack), knob N = macro N.
#  YOUR RACK LAYOUT (every instrument rack, see the "Macro Layout Spec"):
#    top row     1-4  Tone / filter: Filter Freq, Filter Res, Filter Mod Amount, Filter Mod Rate (same on every rack)
#                5-8  Dynamics: Comp Dry/Wet, Threshold, Attack, Release (same on every rack)
#    bottom row  9-12 Character: instrument-specific (drive, chorus, transients ...)
#                13   Stereo Width (always) · 14-15 insert effect · 16 Cleanup EQ (always)
#  RETURN RACKS (the Returns page):
#    top row     1-4  Space: size or time, decay or feedback, pre-delay or blur, density or weight
#                5-8  Colour: tail brightness, movement, one signature control
#    bottom row  9-12 Sidechain: a sidechained compressor that pushes the tail down while the source plays
#                13-16 Output: width, tail drive, performance filter, cleanup
#  MASTER RACK (the Master page):
#    top row     1-4  Filter: Filter Freq, Filter Res, LFO Amount, LFO Rate
#                5-8  Glue: Glue Compressor Dry/Wet, Threshold, Attack, Release
#    bottom row  9-12 Drive: Drive, Drive Dry/Wet, Gain Low, Gain High
#                13-16 Output: Width, Limiter Gain, Limiter Ceiling, Bass Mono
#  Clockwise always means more; the script passes the full range and never inverts a knob.
# =====================================================================================================


# -----------------------------------------------------------------------------------------------------
# 0. PAGES
# -----------------------------------------------------------------------------------------------------
# Which page is on which bank of the Alias 8: the first name = bank 1, the second = bank 2 ...
# Reorder the names to reorder the pages; leave a name out to drop that page. Each page keeps its own
# colour (PAGE_COLORS, section 6) wherever it is, and the Scribble Monitor follows by itself.
# The names: "perform", "track", "returns", "master", "mix". A name can be used more than once (up to 15
# pages = the Alias 8's 15 banks), e.g. several "master" banks in a row: each works like that page.
# More pages than banks 1-5? Run the editor's setup wizard with "All 15 banks" so every bank sends right.
PAGE_ORDER = ("track", "returns", "mix", "master", "master", "master", "master", "master", "master",
              "master", "master", "master", "master", "master", "perform")      # banks 1-15


# -----------------------------------------------------------------------------------------------------
# 1. RETURN TRACKS
# -----------------------------------------------------------------------------------------------------
# The first character of a return's name decides where it shows up (Live's own "A-" in front is ignored):
#   "!Echo"  = a column on the Perform page (with the send layer) and a column on the Track page
#   "#Hall"  = a column on the Track page, no column on the Perform page
#   no mark  = not on the Perform and Track pages
# The Returns page shows every return except the ones named "-..." (section 4).
# Send A, B, C ... are the "!" and "#" returns together, in Live's order.
COLUMN_PREFIX = "!"
SEND_PREFIX = "#"
MAX_RETURN_COLUMNS = 4          # Perform page: at most this many "!" return columns (each one takes a track column)
# Pages that start with their return columns hidden (all 8 columns tracks), e.g. ("perform",) or
# ("perform", "track"). The ◀ / ▶ RET arrow in the Scribble Monitor's fader legend switches each page while you play.
HIDE_RETURN_COLUMNS = ()
# Which returns the Perform and Track pages start with (R in the Scribble Monitor, or its RET button, steps through them):
#   "all" = the "!" and "#" returns, "!" = only the "!" returns, "none" = no return columns (8 tracks).
# A page listed in HIDE_RETURN_COLUMNS above starts with "none".
RETURN_COLUMNS_START = {"perform": "!", "track": "all"}
# The same on the Alias 8: press the two rightmost buttons of a row together (the second within
# RETURNS_CHORD_SECONDS) on the Perform or Track page. "top" = the top row (nothing else happens: mute and solo
# are cancelled), "bottom" = the bottom row (the select from the first button is undone), None = off.
RETURNS_CHORD = "top"
RETURNS_CHORD_COLUMNS = (7, 8)
RETURNS_CHORD_SECONDS = 0.3
# Switch rack the same way (Track, Returns and Master pages, where the 16 knobs show a rack): press two
# neighbouring buttons of the RACK_CHORD row together. Buttons 1 + 2 = the rack to the left (previous),
# 2 + 3 = the rack to the right (next), round to the other end. Like the returns chord, the first button's own
# job (mute / solo, or select) doesn't happen. None = off; () for one of them = only the other.
RACK_CHORD = "top"
RACK_CHORD_PREV = (1, 2)
RACK_CHORD_NEXT = (2, 3)
RACK_CHORD_SECONDS = 0.3


# -----------------------------------------------------------------------------------------------------
# 2. PERFORM PAGE
# -----------------------------------------------------------------------------------------------------
# Track columns: which rack macros the top knob and the second knob control
PERFORM_MACROS = (1, 2)         # (top knob, second knob) – 1 = Filter Freq, 2 = Filter Res in your racks
# Per rack: put "*" in a macro's name (e.g. "Drive*") and the top knob controls that macro instead; "**" (e.g.
# "Shimmer**") = the second knob. Works on the "!" return columns too. The viewer and status bar hide the stars.
PERFORM_STAR_MACROS = True      # False = always PERFORM_MACROS / RETURN_COLUMN

# "!" return columns: top knob, second knob, fader.
# A number = that macro of the return's rack, "volume" = the return's volume.
RETURN_COLUMN = (1, 2, "volume")

# The send layer: hold a "!" return's bottom button and the track faders set the sends to that return;
# let go and they're volume again. While it's on, the tracks' top buttons blink yellow and the return's
# button is white.
HOLD_RETURN_SENDS = True        # False = no send layer
LAYER_BLINK_ON = 0.25           # seconds the track top buttons are yellow
LAYER_BLINK_OFF = 0.25          # seconds they show their normal colour

# Double-tap a bottom button: a track -> the Track page (its rack), a return -> the Returns page (that return).
# The script switches the Alias 8's bank itself. These are the pages where it works; () = nowhere.
DOUBLE_TAP_JUMP_PAGES = ("perform", "master", "mix")
# Track page: double-tap a return column's bottom button = the Returns page with that return.
TRACK_RETURN_DOUBLE_TAP = True
# Returns page: a bottom button in a column without a return = the Track page.
EMPTY_RETURN_BUTTON_TO_TRACK = True

# The page the Alias 8 and the Scribble Monitor start on when Live loads the script (a page name from PAGE_ORDER).
START_PAGE = "track"


# -----------------------------------------------------------------------------------------------------
# 3. TRACK PAGE
# -----------------------------------------------------------------------------------------------------
# All 16 knobs are the selected track's macros. The last columns belong to the "!" and "#" returns,
# Send A first (3 returns: columns 6, 7, 8 = A, B, C): fader = the selected track's send to that return,
# top button = mute/solo the return, bottom button = select the return (the knobs then show its macros).
MAX_TRACK_PAGE_RETURNS = 8      # at most this many return columns on the Track page

# Several racks on a track (e.g. an instrument rack and an effect rack): the 16 knobs show one at a time.
# Tap the selected track's bottom button again (Track page) = its next rack; S in the Scribble Monitor, or a click
# on the rack name there, does the same (also on the Returns and Master pages). The Perform page always uses the
# first rack, but finds * / ** macros in any rack. The viewer's settings window can switch the tap on and off.
RACK_TAP_TOGGLE = True          # False = only the viewer switches racks
# Racks inside a rack (in its chains) count too: e.g. an Instrument Rack with a "Wavetable" rack and a "Tone"
# rack inside, then an effect rack = 4 to switch between, outer before inner. Nested racks with no macro mapped
# and the pads of a Drum Rack are left out. The viewer shows the path: "Bass Inst > Wavetable".
NESTED_RACKS = True             # False = only the racks placed directly on the track
NESTED_RACK_DEPTH = 2           # how many levels deep to look
# A rack whose name starts with this ("-Utility Rack") is left out: not in the viewer, not switched to with S /
# the arrow keys / tap-again, never the rack the knobs or the Perform page start on. Works for instrument, drum,
# audio effect and MIDI racks. Racks inside it still count (give them their own "-" to hide them too).
RACK_SKIP_PREFIX = "-"          # "" = no rack is left out
# Detail racks: racks next to each other inside the same rack whose names start with this ("+Bass Tone",
# "+Bass Motion") are shown as ONE rack page. Each knob comes from the first of them whose macro is mapped and not
# locked (locked = linked to the outer rack's knob), so build them with their free knobs on different positions,
# e.g. Tone's details on 1-4 and 9-12, Motion's on 5-8 and 13-16: one page with all the details in their quadrants.
DETAIL_RACK_PREFIX = "+"        # "" = off: every detail rack is its own page
DETAIL_RACK_NAME = "Detail"     # the merged page's name in the viewer (after the outer rack's name in the path)
# Racks inside a Drum Rack's pads (e.g. an effect rack on the Kick pad), shown as "Kit > Kick > Kick FX":
#   "selected" = only the pad selected in Live's Drum Rack (the list follows when you click another pad),
#   "all" = every pad, "off" = none. As with other nested racks, only racks with a macro mapped are shown.
DRUM_PAD_RACKS = "selected"


# -----------------------------------------------------------------------------------------------------
# 4. RETURNS PAGE and MIX PAGE
# -----------------------------------------------------------------------------------------------------
# The Returns page shows every return track from the left (up to 8), except returns whose name starts with this
# (Live's own "A-" in front is ignored), e.g. "-Sidechain Bus". The ! and # marks don't matter here.
RETURN_SKIP_PREFIX = "-"

# Returns page send layer: hold a return's bottom button (or double-tap it to lock) and the top buttons
# become the 8 tracks (in their colours; tap = mute = dark, hold = solo), the faders their sends to that
# return, and the return's button blinks. Locked: tap it again to unlock, tap another return to move the lock.
RETURNS_SEND_LAYER = True       # False = the bottom buttons only select

MIX_WIDTH_MACRO = 14            # the second knob row controls this rack macro on every track (13 = Stereo Width)
# ... unless the track has a rack named MIX_RACK_NAME (also inside another rack, or hidden with "-"): then the
# second knob row controls that rack's macro MIX_RACK_MACRO.
MIX_RACK_NAME = "Mix"           # "" = always MIX_WIDTH_MACRO
MIX_RACK_MACRO = 8


# MIDI Effect Racks are left out: the script uses the first instrument, drum or audio effect rack
# on the track instead (e.g. an Arpeggiator rack before your instrument rack is passed over).
# False = a MIDI Effect Rack counts like any other rack.
SKIP_MIDI_RACKS = True
# MIDI Effect Racks in the list of racks you switch between (S in the viewer, or tap the selected track again),
# in their place on the track. The knobs still start on the instrument / effect rack (SKIP_MIDI_RACKS above).
# The viewer names their knob groups with "midi" in QUADRANT_NAMES (section 13).
SHOW_MIDI_RACKS = True          # False = MIDI Effect Racks are never shown

# Macros with nothing mapped to them count as empty: their knob does nothing and the viewer shows
# them empty (Live 11 or newer tells the script which macros are mapped).
EMPTY_MACROS_OFF = True

# -----------------------------------------------------------------------------------------------------
# 5. BUTTONS AND TIMING
# -----------------------------------------------------------------------------------------------------
# Top buttons, every page: tap = mute, hold = solo (a tap on a soloed track only ends the solo).
# Bottom buttons, every page: tap = select, hold = arm / disarm (groups: fold / unfold).
HOLD_SECONDS = 0.4              # how long a press must be to count as a hold (solo, arm)
DOUBLE_TAP_SECONDS = 0.35       # two taps on a bottom button within this time: Perform = go to its page, Returns = lock the send layer


# -----------------------------------------------------------------------------------------------------
# 6. LIGHTS AND COLOURS
# -----------------------------------------------------------------------------------------------------
# The Alias 8 has 7 colours (with the editor's "Ableton" colour map). Use these names:
OFF, RED, GREEN, YELLOW, BLUE, MAGENTA, CYAN, WHITE = 0, 1, 4, 8, 16, 32, 64, 127
# (Track colours from Live are matched to the closest one: orange -> red, purple -> pink, grey -> white.)

# Top button row colour of each page when the track isn't muted or soloed (shows which page you're on).
# The Scribble Monitor uses the same colours. Each page keeps its colour wherever it is in PAGE_ORDER.
PAGE_COLORS = {"perform": CYAN,      # teal 
               "track": OFF,         # unlit (UNLIT_VIEWER_COLOR in the viewer)
               "returns": YELLOW,
               "master": BLUE,
               "mix": GREEN}
UNLIT_VIEWER_COLOR = "#4a4f57"   # how a page with OFF looks in the Scribble Monitor (any colour code; the controller stays unlit)
SOLO_COLOR = BLUE               # top button of a soloed track (muted = red)
ARM_COLOR = RED                 # bottom button of an armed track

# The selected track's bottom button gives a short white flash once a second on every page
# (a white track flashes dark instead)
SELECT_BLINK = False             # False = no flash
SELECT_BLINK_ON = 0.35          # seconds in the track's colour
SELECT_BLINK_OFF = 0.10         # seconds of the flash (Live updates the lights about every 0.1 s, so not much shorter)
SELECT_BLINK_COLOR = WHITE      # the flash colour (OFF = the old dark blink)

# Armed tracks blink fast on every page: red <-> track colour (red tracks: red <-> dark)
ARM_BLINK = True                # False = steady red
ARM_BLINK_ON = 0.2              # seconds red
ARM_BLINK_OFF = 0.2             # seconds track colour

# Group tracks: the bottom button steps through the colours of the tracks in the group (GROUP_PULSE_STEP seconds
# each). With GROUP_PULSE_GROUP_COLOR the group's own colour is part of it: for GROUP_PULSE_REST seconds between
# the runs (or, with a rest of 0, as one more step). A colour the same as the one before it shows dark instead,
# so every step is visible.
GROUP_PULSE = True              # False = groups show only their own colour
GROUP_PULSE_GROUP_COLOR = False # True = include the group's own colour
GROUP_PULSE_REST = 0.0          # seconds of the group's own colour between the runs (0 = one normal step)
GROUP_PULSE_STEP = 0.8          # seconds per track colour (Live updates the lights every ~0.1 s)

CATCH_FLASH_TICKS = 2           # a column's bottom button flashes white when a control picks up (1 tick ~ 0.1 s; 0 = off)
REFRESH_TICKS = 20              # re-send all lights every ~2 s, so they come back after re-plugging


# -----------------------------------------------------------------------------------------------------
# 7. KNOBS, FADERS AND THE STATUS BAR
# -----------------------------------------------------------------------------------------------------
# Pickup: a knob or fader does nothing until it reaches the parameter's current value, then it follows.
PICKUP = True                   # False = values jump straight to the control's position
PICKUP_HINTS = True             # while waiting for pickup, Live's status bar says which way to turn
SHOW_VALUES = True              # Live's status bar shows what you're turning and its value
SHOW_MACRO_TARGETS = False      # the Scribble Monitor shows, under a macro's value, which device parameters it moves
                                # (off: Live doesn't report the values of macro-mapped parameters, so it never finds any)
# Auto-off: a device inside a rack whose Dry/Wet is on a macro switches off when the macro turns it fully dry,
# and back on when you turn it up again (saves CPU; works from the Alias 8, the mouse and automation).
AUTO_OFF = True                 # False = never switch devices on or off
AUTO_OFF_BELOW = 1              # "fully dry" = Dry/Wet below this, counted 0-127 like a macro
AUTO_OFF_NAMES = ("Dry/Wet", "Mix", "Wet")   # parameter names that count as Dry/Wet (case and "/" don't matter)


# -----------------------------------------------------------------------------------------------------
# 8. TRACKS
# -----------------------------------------------------------------------------------------------------
# Tracks whose name starts with this are left out (bus, resampling, reference tracks ...).
# Tracks inside a folded group are left out too, so a folded group takes one column.
TRACK_SKIP_PREFIX = "-"
REMEMBER_SCROLL = True          # remember the scroll position in each Live set
SHOW_BOX = True                 # show Live's coloured box around the tracks the Alias 8 controls
# Focus groups: a group whose name ends with this (e.g. "Drums*"). Tap its bottom button and every page shows
# only that group and its tracks (buttons, knobs, faders); tap it again to go back. A folded group is unfolded
# while in focus and folded again afterwards. The viewer doesn't show the mark.
FOCUS_SUFFIX = "*"


# -----------------------------------------------------------------------------------------------------
# 9. ENCODER, TEMPO AND SCROLLING (encoder in CC mode)
# -----------------------------------------------------------------------------------------------------
ENCODER_MODE = "page"           # "page"   = tempo on the Master page, scroll tracks on all other pages
                                # "scroll" = always scroll, "tempo" = always tempo,
                                # "auto"   = scroll when there are more tracks than columns, else tempo
SCROLL_CLICKS = 1               # encoder clicks per track step (2 = slower scrolling)
TEMPO_STEP = 1.0                # BPM per encoder click (-1.0 = turn the other way)
TEMPO_MIN = 20.0
TEMPO_MAX = 999.0


# -----------------------------------------------------------------------------------------------------
# 10. HARDWARE – only change these together with the Livid editor
# -----------------------------------------------------------------------------------------------------
# What the Alias 8 sends after the editor's setup wizard -> "Ableton script".
NUM_TRACKS = 8                  # columns on the Alias 8
# Bank N = MIDI channel N (the pages in PAGE_ORDER use banks 1, 2, 3 ...).
KNOB_TOP_CC = 1                 # top knob row: CC 1-8
KNOB_BOTTOM_CC = 9              # second knob row: CC 9-16
FADER_CC = 17                   # faders 1-8: CC 17-24
MASTER_CC = 25                  # master fader
BUTTON_TOP_NOTE = 0             # top buttons: notes 0-7
BUTTON_BOTTOM_NOTE = 8          # bottom buttons: notes 8-15
ENCODER_CC = 42                 # the encoder in CC mode (relative)
ENCODER_CHANNELS = tuple(range(15))  # the encoder sends on the active bank's channel, so listen on all
ALIAS8_BANK_SYSEX = (240, 0, 1, 97, 11, 113)  # the Alias 8 sends this + the bank number when you change bank
ALIAS8_SET_BANK_SYSEX = (240, 0, 1, 97, 11, 26)  # the script sends this + a bank number to switch the Alias 8's bank
ALIAS8_COLOR_MAP = (0, 1, 2, 3, 4, 5, 6, 7)  # the Alias 8 colour map the script sets at start (the "Ableton" map the
                                # colours in section 6 need; not saved in the controller). None = leave the controller's own


# -----------------------------------------------------------------------------------------------------
# 11. TROUBLESHOOTING
# -----------------------------------------------------------------------------------------------------
DEBUG = False                   # True = write what the script sees to Live's Log.txt (search for "Alias8")


# -----------------------------------------------------------------------------------------------------
# 13. KNOB GROUP NAMES (Scribble Monitor)
# -----------------------------------------------------------------------------------------------------
# What the Scribble Monitor calls the four knob groups (macros 1-4, 5-8, 9-12, 13-16). The script looks at the rack
# the knobs show and picks the names for its kind:
#   "instrument" = an Instrument Rack, "drum" = a Drum Rack, "effect" = an Audio Effect Rack on a track,
#   "bus" = an Audio Effect Rack on a group track, "return" = a return track's rack, "master" = the Master's rack,
#   "midi" = a MIDI Effect Rack (shown with SHOW_MIDI_RACKS, section 4).
# Leave a kind out and it uses the defaults below. Each group keeps its colour (blue, green, orange, purple).
# A rack can also name its own groups: add an EMPTY, MUTED chain to the rack and name it with the four names
# between braces: "{Filter/Envelope/Source/Modulation}". Those win over the names below. An empty slot keeps the
# name below ("{/Drive//}" only renames group 2), and a "*" after a name puts the gain reduction meter there
# ("{Filter/Comp*/Colour/Space}"). Live's status bar warns once if that chain isn't muted or has devices in it.
# (The same braces at the end of the rack's own name work too; a chain wins.)
QUADRANT_NAMES = {
    "instrument": ("Filter",   "Envelope", "Source",  "Modulation"),
    "drum":       ("Heat",    "Shape", "Colour",  "Space"),
    "effect":     ("Heat",  "Motion",   "Colour",   "Space"),
    "bus":        ("Filter",   "Glue",     "Colour",  "Utility"),
    "return":     ("Effect",   "Duck",     "Colour",  "Output"),
    "master":     ("Filter",   "Glue",     "Colour",  "Output"),
    "midi":       ("Notes",    "Rhythm",   "Pitch",   "Expression"),   # a MIDI Effect Rack (SHOW_MIDI_RACKS)
}
# Racks with their own layout, by name (upper / lower case, "Alias8", a leading "-" and a {...} tag don't count):
# the names and colours of the four groups (macros 1-4, 5-8, 9-12, 13-16), the group with the gain reduction meter,
# and the colour of the rack's dot in the viewer's rack strip. Colours: "blue", "orange", "green", "purple".
# A {...} chain in the rack still wins for the names.
RACK_LAYOUTS = {
    "Dynamics": {#"names":   ("Comp",   "Duck",  "Comp",   "Duck"),
                # "colours": ("orange", "green", "orange", "green"),
                 "gr": 1, "dot": "green"},
}

# Which group has the compressor, so the viewer's gain reduction meter (A8 GR devices) sits there:
# 1 = macros 1-4, 2 = 5-8, 3 = 9-12, 4 = 13-16, 0 = none.
GR_QUADRANT = {"instrument": 2, "drum": 2, "effect": 2, "bus": 2, "return": 3, "master": 2, "midi": 0}

# The standard colours of the knob groups in the Scribble Monitor (hex). Track racks use orange, green, blue, purple
# for macros 1-4, 5-8, 9-12, 13-16; returns and the master use blue, orange, green, purple; RACK_LAYOUTS picks
# them by name. Change a value here and every group in that colour changes.
QUADRANT_COLOURS = {"blue": "#2F6EA5", "orange": "#C0612B", "green": "#4E8A3A", "purple": "#7A4A9A"}

# The look of the three kinds of rack page in the viewer (each look can be switched off in the viewer's settings,
# Racks): Perform = the outer rack; Mix = a rack with PAGE_MIX_WORD in its name; Detail = merged "+" detail racks (and other racks inside a rack); Dynamics =
# a rack with PAGE_DYNAMICS_WORD in its name.
PAGE_DYNAMICS_WORD = "dynamics"
PAGE_DETAIL_SOFTEN = 0.55       # Detail page: group colours softened towards grey (0 = full colour, 1 = all grey)
PAGE_DETAIL_FRAME = "#cfd3da"   # Detail page: the dashed frame and DETAIL tag
PAGE_DYNAMICS_COLOUR = "#4E8A3A"   # Dynamics page: all four groups in shades of this colour
PAGE_DYNAMICS_FRAME = "#f2c12e"    # Dynamics page: the solid frame and DYNAMICS tag
PAGE_MIX_WORD = "mix"           # Mix page: a rack with this word in its name (e.g. "Mix Alias8"), the last page
PAGE_MIX_FRAME = "#e8eaee"      # Mix page: the thin frame and MIX tag (the group colours stay as they are)

# The Colour EQ curve: turning a knob in a group with one of these words in its name shows one EQ curve in the viewer
# that all four macros of the group feed into (switch it off in the viewer's settings, Knobs).
# Without an EQ Eight (COLOUR_EQ_FROM_DEVICE below) each macro becomes a band by its name: Low Cut / HP / Cleanup, High Cut / LP / Damp / Dark, Tilt / Tone, Air,
# High Mid, Presence / Bite / Crisp, High / Treble / Bright, Low Mid / Mud / Box, Mid, Sub, Warmth, Low / Bass / Body,
# Drive / Saturation / Tape ... (harmonics: a broad lift), Phaser / Flanger (notches); any other name is a soft bell
# by its place in the group (150 Hz, 700 Hz, 2.5 kHz, 8 kHz). A value in dB is used as the gain, one in Hz as the
# frequency, otherwise the knob position (clockwise = more boost, or more cut on the cuts).
COLOUR_EQ_WORDS = ("colour", "color")
# When the track's racks hold an EQ Eight, the viewer draws THAT EQ's real curve (bands 1-8, type, frequency, gain, Q,
# Scale; channel A) and the macros' names below aren't needed. Which EQ Eight: the one named COLOUR_EQ_DEVICE; else
# one a Colour macro was seen moving; else one with "colour", "color", "tone" or "tilt" in its name; else the one with
# the most macro-controlled settings. False = always guess from the macro names.
COLOUR_EQ_FROM_DEVICE = True
COLOUR_EQ_DEVICE = ""           # e.g. "Colour EQ" (the EQ Eight's name in the rack); "" = find it
# Your own macro names, if the name doesn't say it: macro name -> one of the band names above (lower case, spaces
# allowed), optionally with a frequency: "presence", "mid 800", "bell 4k", "low cut", "harmonics", "off" (not in the curve).
COLOUR_EQ = {
    # "Grit": "harmonics",
    # "Honk": "mid 800",
}
COLOUR_EQ_RANGE = 15            # the curve shows ± this many dB


# -----------------------------------------------------------------------------------------------------
# 12. SCRIBBLE MONITOR – mirror Live's status bar messages to a big-text window
# -----------------------------------------------------------------------------------------------------
# Every status bar message is also sent as a small JSON packet over UDP to this computer.
# Start "Start Scribble Monitor.command" (in the scribble-monitor repo) to see them in a browser window.
STATUS_MIRROR = True            # False = status bar only
STATUS_MIRROR_HOST = "127.0.0.1"   # this computer (another computer's IP address works too)
STATUS_MIRROR_PORT = 9877       # must match PORT_UDP in status_viewer.py
# Level meters on the viewer's 8 buttons (a thin strip on the right side). The script reads the levels Live
# already shows in its mixer, about 10 times a second, and sends them only while something plays.
STATUS_METERS = True            # False = no meters (a little less work for Live)
# The viewer can send commands back (the hide-returns arrow): the script listens on this port.
STATUS_CONTROL_PORT = 9878      # must match PORT_CONTROL in status_viewer.py


# -----------------------------------------------------------------------------------------------------
# 14. SYNTH PICTURES (Scribble Monitor)
# -----------------------------------------------------------------------------------------------------
# Behind the 16 knobs the viewer shows a faded picture of the synth the selected track plays, and on top of it
# a graphic for the track's role (lead = lightning bolt, arp = piano-roll steps, texture = neurons ...).
# Live doesn't let a script read an External Instrument's "MIDI To" port, so the script finds the synth by NAME,
# in the order of SYNTH_SOURCES:
#   "device"  = the names of the track's devices, External Instrument first. Easiest: rename the External
#               Instrument to the synth ("Protein", "SH-4d" ...) – right-click its title bar → Rename.
#   "routing" = the track's MIDI To / Audio From routing as Live shows it (e.g. a port named "Protein")
#   "track"   = the track's name ("SH-4d Bass")
# A word counts when it is a whole word of the name, upper / lower case, spaces and dashes don't count
# ("SH-4d", "SH 4D" and "sh4d" all match "sh4d"). Pictures: "scribble-monitor/synths/<image>" (jpg or png).
# The knob groups get a dark faceplate with a line under each group in the synth's "accent" colour.
SYNTH_SOURCES = ("device", "routing", "track")
SYNTHS = {
    "protein":     {"name": "Waldorf Protein",       "image": "protein.jpg",     "match": ("protein", "waldorf"),         "accent": "#1ea7ff"},
    "sh4d":        {"name": "Roland SH-4d",          "image": "sh4d.jpg",        "match": ("sh4d", "sh4", "roland"),      "accent": "#5b74ff"},
    "s4":          {"name": "Torso S-4",             "image": "s4.jpg",          "match": ("s4", "torso"),                "accent": "#f0a12a"},
    "modelcycles": {"name": "Elektron Model:Cycles", "image": "modelcycles.jpg", "match": ("modelcycles", "cycles", "elektron"), "accent": "#ff4b2b"},
    "gr1":         {"name": "Tasty Chips GR-1",      "image": "gr1.jpg",         "match": ("gr1", "tastychips"),          "accent": "#3d8bff"},
}
# Return tracks (the Returns page, or a return selected on the Track page) get this picture. None = no picture.
RETURN_PICTURE = {"name": "Return track", "image": "returns.jpg", "accent": "#f2c12e"}
# Audio tracks (not groups) get this picture, whatever their name says – except buses (BUS_PICTURE wins). None = off.
AUDIO_PICTURE = {"name": "Audio track", "image": "audio.jpg", "accent": "#7fb2c9"}
# Tracks with an External Instrument where no synth above is found by name get this picture. None = off.
EXTERNAL_PICTURE = {"name": "External instrument", "image": "externalinstrument.jpg", "accent": "#c9a27f"}
# Tracks that play one of Live's own instruments (Wavetable, Operator, Drift, Simpler, Sampler, Drum Rack, Max for
# Live instruments ...; not plug-ins or External Instruments) get this picture when no synth above is found. None = off.
ABLETON_PICTURE = {"name": "Ableton instrument", "image": "abletoninstrument.jpg", "accent": "#ff764d"}
# Bus tracks: a word of "match" in the track's name or one of its racks' names = this picture (wins over SYNTHS).
BUS_PICTURE = {"name": "Bus", "image": "bus.jpg", "match": ("bus", "buss"), "accent": "#94a3b8"}
# The viewer shows the track's MIDI channel ("Ch. 4") after the track name. Where it comes from, first found wins:
#   "external" = the External Instrument's MIDI output (only if Live shows it to scripts), "out" = the track's
#   MIDI To channel, "in" = the track's MIDI From channel (e.g. "Ch. 2" from the KeyStep). "All Channels" = nothing.
SHOW_MIDI_CHANNEL = True
MIDI_CHANNEL_FROM = ("external", "out", "in")
# The role: the first word found in the track's name, then in its racks' names (outer rack first), then in its
# devices' names. Order of ROLE_SOURCES: "track", "rack", "device". A plural "s" doesn't count ("pads" = "pad").
# When a name has words for two roles, the word that comes first in the name wins ("Drum Pad" = drums).
# The roles the viewer has graphics for (drawn in the track's colour): lead, arp, pad, bass, texture, pluck, keys,
# drums (a whole kit), kick, snare, hihat (hats / tops / cymbals), percussion, noise.
ROLE_SOURCES = ("track", "rack", "device")
ROLES = {
    "lead":       ("lead", "ld", "solo", "melody", "hook"),
    "arp":        ("arp", "arpeggio", "seq", "sequence", "sequencer"),
    "pad":        ("pad", "chord", "ackord", "string", "choir", "swell"),
    "bass":       ("bass", "sub", "bs", "808"),
    "texture":    ("texture", "textural", "tex", "granular", "grain", "atmo", "atmos", "ambient", "drone"),
    "pluck":      ("pluck", "stab", "pizz", "bell"),
    "keys":       ("key", "piano", "ep", "rhodes", "organ", "wurli"),
    "kick":       ("kick", "bd", "bassdrum"),
    "snare":      ("snare", "sd", "rim", "clap"),
    "hihat":      ("hat", "hihat", "hh", "oh", "ch", "top", "cymbal", "ride", "crash", "shaker"),
    "percussion": ("perc", "percussion", "tom", "conga", "bongo", "tamb", "tambourine", "cowbell", "triangle", "clave"),
    "drums":      ("drum", "kit", "beat", "break", "groove"),
    "noise":      ("noise", "fx", "sfx", "riser", "sweep", "impact", "whoosh"),
}
SYNTH_ART = True                # False = the script doesn't send synth / role (the viewer shows nothing behind the knobs)
