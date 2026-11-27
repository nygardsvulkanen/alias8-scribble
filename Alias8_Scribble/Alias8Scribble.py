# Alias8_Scribble - Ableton Live 12 control surface script for the Livid Alias 8
#
# Pages (in the order of PAGE_ORDER in settings.py; bank N = MIDI ch N), see Ableton/README.md:
#   perform   tracks: filter / resonance / volume; "!" returns on the right: macro 1 / macro 2 /
#             return volume. Hold a return's bottom button = the track faders set the sends to it.
#   track     16 knobs = the selected track's macros; return columns: fader = its send to that return
#   returns   16 knobs = the selected return's macros; faders = its sends into the other returns
#   master    16 knobs = the Master rack's macros; 8 track columns, faders = volume
#   mix       8 tracks: pan / width (rack macro 13) / volume
# Every page: top buttons tap = mute, hold = solo; bottom buttons tap = select, hold = arm (groups: fold).
# Tracks named "-..." and tracks in folded groups are skipped. All knobs and faders are handled by the
# script (pickup, status bar values).
# Groups: the bottom button pulses through the group's track colours. A group named "...*" is a focus group:
# tap = every page shows only it and its tracks, tap again = all tracks.
# Perform / Track page return columns: all ("!" and "#") / only "!" / none, stepped by R or RET in the viewer.
#
# The controller must send the "sequential" layout (knobs CC 1-16, faders CC 17-24, master CC 25,
# buttons notes 0-15, encoder CC 42 relative) with the "Ableton" colour map. The Livid editor's
# setup wizard has a one-click "Ableton script" option that sets all of this.

from __future__ import absolute_import, print_function, unicode_literals

import json
import socket
import time

import Live
from _Framework.ControlSurface import ControlSurface
from _Framework.InputControlElement import MIDI_CC_TYPE, MIDI_NOTE_TYPE
from _Framework.SliderElement import SliderElement
from _Framework.ButtonElement import ButtonElement
from _Framework.EncoderElement import EncoderElement

from .logic import (NUM_TRACKS, MAX_RETURN_COLUMNS, MAX_TRACK_PAGE_RETURNS,
                    PERFORM_PAGE, TRACK_RACK_PAGE, RETURN_PAGE, MASTER_PAGE, MIX_PAGE, START_PAGE_INDEX,
                    PERFORM_MACROS, RETURN_COLUMN, HOLD_RETURN_SENDS, MIX_WIDTH_MACRO,
                    DOUBLE_TAP_SECONDS, LAYER_BLINK_ON, LAYER_BLINK_OFF, HOLD_SECONDS,
                    KNOB_TOP_CC, KNOB_BOTTOM_CC, FADER_CC, MASTER_CC,
                    BUTTON_TOP_NOTE, BUTTON_BOTTOM_NOTE, ENCODER_CC, PAGE_CHANNELS, ENCODER_CHANNELS,
                    TEMPO_STEP, TEMPO_MIN, TEMPO_MAX, REFRESH_TICKS, ENCODER_MODE, SCROLL_CLICKS, SHOW_BOX,
                    OFF, YELLOW, WHITE, SELECT_BLINK, ARM_BLINK, ARM_BLINK_ON, ARM_BLINK_OFF,
                    PICKUP, PICKUP_HINTS, CATCH_FLASH_TICKS, SHOW_VALUES, REMEMBER_SCROLL, DEBUG,
                    STATUS_MIRROR, STATUS_MIRROR_HOST, STATUS_MIRROR_PORT, STATUS_METERS, ALIAS8_BANK_SYSEX,
                    ALIAS8_SET_BANK_SYSEX, JUMP_PAGES, RETURNS_SEND_LAYER, HIDE_RETURN_COLUMNS, STATUS_CONTROL_PORT, SOLO_COLOR,
                    RETURN_SKIP_PREFIX, return_name, macro_mapped,
                    page_info, canon, pages_like,
                    clamp_offset, nearest_led_color, decode_relative, top_led, first_rack, pick_returns,
                    bottom_led, blink_phase_off, Pickup, Jump, skip_track, pickup_hint,
                    start_ret_modes, ret_positions, next_ret_mode, RET_MODES,
                    is_focus_name, display_name, pulse_step, pulse_led, star_level, strip_stars,
                    cycle_index, group_sequence, all_racks, quadrant_names, gr_quadrant, rack_kind,
                    rack_list, is_midi_rack, rack_name_tag, chain_tag, chain_is_safe,
                    rack_layout, find_named_rack, voice_state, return_voice, midi_channel)
from . import logic as _logic

GROUP_PULSE = getattr(_logic, "GROUP_PULSE", True)
GROUP_PULSE_REST = getattr(_logic, "GROUP_PULSE_REST", 1.5)
GROUP_PULSE_STEP = getattr(_logic, "GROUP_PULSE_STEP", 0.2)
GROUP_PULSE_GROUP_COLOR = getattr(_logic, "GROUP_PULSE_GROUP_COLOR", True)
RETURNS_CHORD = getattr(_logic, "RETURNS_CHORD", "top")          # "top", "bottom" or None
RETURNS_CHORD_COLUMNS = tuple(c - 1 for c in getattr(_logic, "RETURNS_CHORD_COLUMNS", (7, 8)))
RETURNS_CHORD_SECONDS = getattr(_logic, "RETURNS_CHORD_SECONDS", 0.3)
SHOW_MACRO_TARGETS = getattr(_logic, "SHOW_MACRO_TARGETS", True)
AUTO_OFF = getattr(_logic, "AUTO_OFF", True)
AUTO_OFF_BELOW = getattr(_logic, "AUTO_OFF_BELOW", 1)
AUTO_OFF_NAMES = tuple("".join(ch for ch in n.lower() if ch.isalpha())
                       for n in getattr(_logic, "AUTO_OFF_NAMES", ("Dry/Wet", "Mix", "Wet")))
COLOUR_EQ_DEVICES_ON = getattr(_logic, "COLOUR_EQ_FROM_DEVICE", True)
RACK_CHORD = getattr(_logic, "RACK_CHORD", "top")                  # "top", "bottom" or None
RACK_CHORD_PREV = tuple(c - 1 for c in (getattr(_logic, "RACK_CHORD_PREV", (1, 2)) or ()))
RACK_CHORD_NEXT = tuple(c - 1 for c in (getattr(_logic, "RACK_CHORD_NEXT", (2, 3)) or ()))
RACK_CHORD_SECONDS = getattr(_logic, "RACK_CHORD_SECONDS", 0.3)
PERFORM_STAR_MACROS = getattr(_logic, "PERFORM_STAR_MACROS", True)
RACK_TAP_TOGGLE = getattr(_logic, "RACK_TAP_TOGGLE", True)
SKIP_MIDI_RACKS = getattr(_logic, "SKIP_MIDI_RACKS", True)
MIX_RACK_NAME = getattr(_logic, "MIX_RACK_NAME", "Mix")
MIX_RACK_MACRO = getattr(_logic, "MIX_RACK_MACRO", 8)
EMPTY_RETURN_BUTTON_TO_TRACK = getattr(_logic, "EMPTY_RETURN_BUTTON_TO_TRACK", True)
TRACK_RETURN_DOUBLE_TAP = getattr(_logic, "TRACK_RETURN_DOUBLE_TAP", True)
# The Alias 8's colour map (sysex cmd 34): which colour each velocity range 0 / 1-3 / 4-7 / 8-15 / 16-31 / 32-63 /
# 64-126 / 127 shows. The script's colour values (settings.py section 6) need 0 1 2 3 4 5 6 7 (the editor's
# "Ableton" map); the factory map is 0 7 6 5 1 4 3 2, and other scripts may leave another one behind.
ALIAS8_COLOR_MAP = getattr(_logic, "ALIAS8_COLOR_MAP", (0, 1, 2, 3, 4, 5, 6, 7))
_A8_HEADER = (240, 0, 1, 97, 11)
_A8_COLOR_MAP_CMD = 34
_A8_ACK = _A8_HEADER + (127, 247)

SCROLL_KEY = "alias8_offset"
NUM_PAGES = len(PAGE_CHANNELS)


class Alias8Scribble(ControlSurface):

    def __init__(self, c_instance):
        ControlSurface.__init__(self, c_instance)
        self._cols = {p: [None] * NUM_TRACKS for p in range(NUM_PAGES)}       # page -> 8 columns
        self._ret_col = {p: [False] * NUM_TRACKS for p in range(NUM_PAGES)}  # page -> column shows a return?
        self._marked = []            # the "!" and "#" returns (positions in Live's return list)
        self._send_idx = []          # where Send A, B, C ... go (positions in Live's return list)
        self._track_cols = NUM_TRACKS  # track columns on the Perform and Track pages (the rest are returns)
        self._num_visible = 0        # tracks the controller can scroll through
        self._sel_return = None      # the return the Returns page's knobs control
        self._listened = []          # (subject, property, callback)
        self._enc_last = {}
        self._offset = self._load_offset()
        self._scroll_acc = 0
        self._pick = {}              # control key -> Pickup state
        self._blink_off = False      # selected track's button is in the dark half of its blink
        self._arm_off = False        # armed buttons are in the non-red part of their blink
        self._held = {}              # (page, column) -> [time pressed, hold action done] (top buttons)
        self._held_bottom = {}       # (page, column) -> [time pressed, hold action done] (bottom buttons)
        self._catch = {}             # (page, column) -> ticks left of the white "picked up" flash
        self._layer = None           # Perform page: the return whose bottom button is held (faders = sends to it)
        self._layer_key = None       # (page, column) of that button
        self._last_tap = {}          # (page, column) -> time a return button was last let go after a short press
        self._layer_off = False      # top buttons of the tracks are in the "not yellow" part of the layer blink
        self._ret_mode = start_ret_modes()           # Perform / Track page return columns: "all", "!" or "none" (R in the viewer)
        self._ret_lists = ([], [])                   # ("!" returns, "!" and "#" returns): positions in Live's return list
        self._trk_ret_pos = []                       # the returns with a column on the Track page
        self._groups = []                            # (group track, [its tracks]) for the pulse
        self._group_cols = []                        # (page, column, index in _groups): where groups are on the controller
        self._pulse_last = {}                        # index in _groups -> last pulse step sent
        self._focus = None                           # the "*" group in focus (every page shows it and its tracks)
        self._focus_refold = False                   # it was folded before: fold it again when the focus ends
        self._focus_saved_offset = 0                 # the scroll position from before the focus
        self._focus_pending = None                   # (time, group): tap on a focus group, waiting to see if it's a double-tap
        self._chord_down = {}                        # (page, column) -> time pressed: the two-button returns shortcut
        self._chord_swallow = set()                  # buttons of a two-button press: their release does nothing
        self._chord_sel = {}                         # (page, column) -> the selected track before that bottom press
        self._rack_choice = []                       # [track, index]: which of a track's racks the 16 knobs show
        self._rack_tap = bool(RACK_TAP_TOGGLE)       # Track page: tap the selected track again = its next rack
        self._rack_pending = None                    # (time, track, key): such a tap, waiting to see if it's a double-tap
        self._was_sel = {}                           # (page, column) -> the track was already selected when pressed
        self._ctl_sock = None        # commands from the Scribble Monitor
        self._rlayer = None          # Returns page: the return whose sends the faders set (held or locked)
        self._rlayer_key = None      # (page, column) of its button
        self._rlatched = False       # locked with a double-tap
        self._rl_tracks = [None] * NUM_TRACKS   # the 8 tracks the Returns page send layer shows
        self._rl_off = False         # the layer return's button is in the dark half of its blink
        self._last_page = START_PAGE_INDEX   # the page the last knob/fader/button came from (first: the start page)
        self._ao_listened = []       # auto-off: (subject, property, callback) on macro-controlled Dry/Wet parameters
        self._ao_pending = []        # auto-off: (device, mix parameter, only turn off) waiting to be applied
        self._ao_scheduled = False
        with self.component_guard():
            self._create_controls()
            self._song_listeners(True)
            self._assign()
        self._cmap_done = not ALIAS8_COLOR_MAP
        if ALIAS8_COLOR_MAP:
            self.schedule_message(1, self._ask_color_map)
            self.schedule_message(15, self._color_map_fallback)
        self.schedule_message(3, lambda: self._go_page(START_PAGE_INDEX))
        self.schedule_message(2, self._ao_rebuild)   # put the controller on the start page too
        self.schedule_message(REFRESH_TICKS, self._periodic_refresh)
        self.show_message("Alias 8 connected")
        self._debug("script started")

    # ------------------------------------------------------------------ status bar mirror
    def show_message(self, message):
        """Live's status bar, and the same text as JSON over UDP for the Scribble Monitor (STATUS_MIRROR)."""
        ControlSurface.show_message(self, message)
        self._mirror(message)
        self._mirror_extra = None

    def _mirror(self, message):
        if not STATUS_MIRROR:
            return
        try:
            page = getattr(self, "_last_page", None)
            packet = {"type": "message", "text": message, "page": (page + 1) if page is not None else None, "t": round(time.time(), 3)}
            packet.update(getattr(self, "_mirror_extra", None) or {})   # knob/fader position, pickup state
            self._mirror_extra = None
            self._udp(json.dumps(packet))
        except Exception:
            pass
        self._state_dirty = True                       # the page/values may have changed: update_display sends the
                                                       # state within ~0.1 s (building it on every knob step was slow)

    def _udp(self, data):
        try:
            sock = getattr(self, "_mirror_sock", None)
            if sock is None:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.setblocking(False)
                self._mirror_sock = sock
            sock.sendto(data.encode("utf-8"), (STATUS_MIRROR_HOST, STATUS_MIRROR_PORT))
        except Exception:
            pass                                       # no viewer running, or the network said no: never mind

    # ------------------------------------------------------------------ controls
    def _create_controls(self):
        self._knobs_top = {}
        self._knobs_bottom = {}
        self._faders = {}
        self._masters = {}
        self._btn_top = {}
        self._btn_bottom = {}
        for page, ch in enumerate(PAGE_CHANNELS):
            self._knobs_top[page] = [SliderElement(MIDI_CC_TYPE, ch, KNOB_TOP_CC + i) for i in range(NUM_TRACKS)]
            self._knobs_bottom[page] = [SliderElement(MIDI_CC_TYPE, ch, KNOB_BOTTOM_CC + i) for i in range(NUM_TRACKS)]
            self._faders[page] = [SliderElement(MIDI_CC_TYPE, ch, FADER_CC + i) for i in range(NUM_TRACKS)]
            self._masters[page] = SliderElement(MIDI_CC_TYPE, ch, MASTER_CC)
            self._btn_top[page] = [ButtonElement(True, MIDI_NOTE_TYPE, ch, BUTTON_TOP_NOTE + i) for i in range(NUM_TRACKS)]
            self._btn_bottom[page] = [ButtonElement(True, MIDI_NOTE_TYPE, ch, BUTTON_BOTTOM_NOTE + i) for i in range(NUM_TRACKS)]
            for i in range(NUM_TRACKS):
                self._knobs_top[page][i].add_value_listener(self._make_ctrl_cb(page, "k1", i))
                self._knobs_bottom[page][i].add_value_listener(self._make_ctrl_cb(page, "k2", i))
                self._faders[page][i].add_value_listener(self._make_ctrl_cb(page, "f", i))
                self._btn_top[page][i].add_value_listener(self._make_tap_hold_cb(page, i))
                self._btn_bottom[page][i].add_value_listener(self._make_bottom_cb(page, i))
            self._masters[page].add_value_listener(self._make_ctrl_cb(page, "m", None))
        # the encoder sends on the channel of whatever bank is active, so listen on all 15
        self._encoders = []
        for ch in ENCODER_CHANNELS:
            enc = EncoderElement(MIDI_CC_TYPE, ch, ENCODER_CC, Live.MidiMap.MapMode.absolute)
            enc.add_value_listener(self._make_tempo_cb(ch))
            self._encoders.append(enc)

    def _col(self, page, i):
        """The track (or return track) on column i of a page, or None."""
        if i is None or not (0 <= i < NUM_TRACKS):
            return None
        return self._cols[page][i]

    # ------------------------------------------------------------------ what each control does
    def _macro(self, track, n, rack=None):
        """Macro n (1-16) of a rack on a track (default: the first rack, the outer one), or None. ([0] is the
        rack's on/off switch.) A macro with nothing mapped to it counts as empty: its knob does nothing."""
        if rack is None:
            rack = first_rack(track.devices) if track is not None else None
        params = list(rack.parameters) if rack else []
        if len(params) <= n or not macro_mapped(rack, n):
            return None
        return params[n]

    # ------------------------------------------------------------------ several racks on a track
    def _rack_list(self, t):
        """[(rack, path)] of a track, kept for a moment (looking inside racks on every knob turn would cost)."""
        if t is None:
            return []
        now = time.time()
        cache = getattr(self, "_rl_cache", None)
        if cache is None:
            cache = self._rl_cache = []
        for entry in cache:
            if entry[0] == t:
                if now - entry[1] < 1.0:
                    return entry[2]
                cache.remove(entry)
                break
        try:
            lst = rack_list(t.devices)
        except Exception:
            lst = []
        cache.append((t, now, lst))
        if len(cache) > 32:
            del cache[0]
        return lst

    def _racks(self, t):
        return [r for r, _p in self._rack_list(t)]

    def _rack_index(self, t):
        for entry in self._rack_choice:
            if entry[0] == t:
                return entry[1]
        if SKIP_MIDI_RACKS:                          # not picked yet: the first rack that isn't a MIDI Effect Rack
            for k, r in enumerate(self._racks(t)):
                if not is_midi_rack(r):
                    return k
        return 0

    def _knob_rack(self, t):
        """The rack the 16 knobs show for this track (Track, Returns and Master pages): the one picked with the
        rack toggle, else the first."""
        racks = self._racks(t)
        if not racks:
            return None
        return racks[self._rack_index(t) % len(racks)]

    def _kmacro(self, t, n):
        return self._macro(t, n, self._knob_rack(t)) if t is not None else None

    def _knob_owner(self, page):
        """Whose rack the 16 knobs show on a page."""
        song = self.song()
        if canon(page) == RETURN_PAGE:
            return self._sel_return
        if canon(page) == MASTER_PAGE:
            return song.master_track
        return song.view.selected_track

    def _check_tag_chain(self, rack, ch):
        """Warn once if the chain with the knob group names could change the sound (not muted, or has devices)."""
        if chain_is_safe(ch):
            return
        warned = getattr(self, "_tag_warned", None)
        if warned is None:
            warned = self._tag_warned = set()
        key = rack_name_tag(getattr(rack, "name", ""))[0]
        if key in warned:
            return
        warned.add(key)
        self.show_message("Alias 8: the {...} chain in %s should be empty and muted - it may let audio through" % key)

    def _next_rack(self, t, to=None):
        """Switch the 16 knobs to the next rack on track t (around to the first again), or to rack number `to`
        (0-based, from the viewer's rack strip)."""
        if t is None:
            return
        racks = self._racks(t)
        name = display_name(getattr(t, "name", ""))
        if len(racks) < 2:
            self.show_message("Alias 8: %s has %s" % (name, "only one rack" if racks else "no rack"))
            return
        k = (self._rack_index(t) + 1) % len(racks) if to is None else max(0, min(len(racks) - 1, int(to)))
        for entry in self._rack_choice:
            if entry[0] == t:
                entry[1] = k
                break
        else:
            self._rack_choice.append([t, k])
        for p in (TRACK_RACK_PAGE, RETURN_PAGE, MASTER_PAGE):
            self._reset_pickup(p)                    # other macros now: the knobs pick up again
        path = [rack_name_tag(n)[0] for n in list(self._rack_list(t)[k][1]) + [getattr(racks[k], "name", "")]]
        self.show_message("Alias 8: %s - rack %d/%d: %s" % (name, k + 1, len(racks), " > ".join(path).replace(u"\u203a", ">")))
        self._send_state()

    def _mix_width(self, t):
        """The Mix page's Width knob for track t: macro MIX_RACK_MACRO of its rack named MIX_RACK_NAME ("Mix"),
        else macro MIX_WIDTH_MACRO of its first rack. Returns (parameter or None, macro number)."""
        if t is None:
            return None, MIX_WIDTH_MACRO
        try:
            rack = find_named_rack(t.devices, MIX_RACK_NAME) if MIX_RACK_NAME else None
        except Exception:
            rack = None
        if rack is not None:
            p = self._macro(t, MIX_RACK_MACRO, rack)
            if p is not None:
                return p, MIX_RACK_MACRO
        return self._macro(t, MIX_WIDTH_MACRO), MIX_WIDTH_MACRO

    def _perform_pick(self, t, ret_col):
        """The two (rack, macro number) a Perform page column's knobs turn: PERFORM_MACROS (RETURN_COLUMN for
        return columns) on the first rack, unless a rack on the track (any of them) has a macro named with "*"
        (top knob) or "**" (second knob)."""
        nums = list(RETURN_COLUMN[:2]) if ret_col else list(PERFORM_MACROS)
        racks = self._racks(t)
        first = None                                 # the first rack in the list, passing over MIDI racks (SKIP_MIDI_RACKS)
        for r in racks:                              # ("-" racks aren't in the list: an inner rack can come first)
            if not (SKIP_MIDI_RACKS and is_midi_rack(r)):
                first = r
                break
        picks = [(first, n) for n in nums]
        if not PERFORM_STAR_MACROS or not racks:
            return picks
        found = [None, None]
        for rack in racks:
            for n, p in enumerate(list(rack.parameters)[1:17], 1):
                lvl = star_level(getattr(p, "name", ""))
                if lvl and found[lvl - 1] is None and macro_mapped(rack, n):
                    found[lvl - 1] = (rack, n)
        return [found[k] or picks[k] for k in range(2)]

    def _pick_param(self, t, pick):
        rack, n = pick
        return self._macro(t, n, rack) if isinstance(n, int) and rack is not None else None

    def _track_send(self, track, ret):
        """`track`'s send to return track `ret`, or None."""
        rets = list(self.song().return_tracks)
        k = next((n for n, r in enumerate(rets) if r == ret), None)
        try:
            sends = list(track.mixer_device.sends)
        except Exception:
            return None
        return sends[k] if k is not None and k < len(sends) else None

    def _track_page_sends(self):
        return min(len(self._trk_ret_pos), MAX_TRACK_PAGE_RETURNS)   # (state "none": 8 track columns)

    def _track_page_send_slot(self, i):
        """Track page, column i: the return number (0 = A) whose send its fader controls, or None."""
        n = self._track_page_sends()
        first = NUM_TRACKS - n
        return (i - first) if n and i >= first else None

    def _return_to_return(self, dest):
        """Returns page fader in the column of return `dest`: the selected return's send to `dest`.
        In the selected return's own column (or with no return selected) it's that return's volume."""
        src = self._sel_return
        if src is None or src == dest:
            return dest.mixer_device.volume, dest.name
        rets = list(self.song().return_tracks)
        k = next((n for n, r in enumerate(rets) if r == dest), None)
        sends = list(src.mixer_device.sends)
        if k is None or k >= len(sends):
            return None, ""
        return sends[k], "%s > %s" % (src.name, dest.name)

    def _bottom_track(self, page, i):
        """What bottom button i belongs to. Track page: in a return column = that return (tap = select it, so the
        knobs show its rack); everywhere else the column's track."""
        if canon(page) == TRACK_RACK_PAGE:
            slot = self._track_page_send_slot(i)
            if slot is not None:
                return self._marked_return(slot)
        return self._col(page, i)

    def _top_track(self, page, i):
        """What top button i mutes/solos: on the Track page a return column's top button = that return;
        on the Returns page while the send layer is on = track i of the 8 tracks."""
        if canon(page) == RETURN_PAGE and self._rlayer is not None:
            return self._rl_tracks[i] if i is not None and 0 <= i < NUM_TRACKS else None
        return self._bottom_track(page, i)

    def _send_to_return(self, ret):
        """The selected track's send to return track `ret` (None when a return or the master is selected)."""
        src = self.song().view.selected_track
        if src is None or self._is_return_track(src):
            return None, ""
        rets = list(self.song().return_tracks)
        k = next((n for n, r in enumerate(rets) if r == ret), None)
        try:
            sends = list(src.mixer_device.sends)
        except Exception:
            return None, ""
        if k is None or k >= len(sends):
            return None, ""
        return sends[k], "%s > %s" % (src.name, ret.name)

    def _marked_return(self, k):
        """The return on the Track page's k-th return column."""
        rets = list(self.song().return_tracks)
        pos = self._trk_ret_pos[k] if k < len(self._trk_ret_pos) else None
        return rets[pos] if pos is not None and pos < len(rets) else None

    def _target(self, page, row, i):
        """(parameter, owner name) that control `row` ("k1", "k2", "f", "m") of column i controls on a page."""
        song = self.song()
        if row == "m":
            return song.master_track.mixer_device.volume, "Master"
        if canon(page) == TRACK_RACK_PAGE:
            t = song.view.selected_track
            slot = self._track_page_send_slot(i)
            if row == "k1":
                return (self._kmacro(t, i + 1), t.name) if t is not None else (None, "")
            if row == "k2":
                if t is None:
                    return None, ""
                return self._kmacro(t, i + 9), t.name    # all 16 knobs = the selected track's macros
            if slot is not None:                       # return columns: fader = the selected track's send there
                r = self._marked_return(slot)
                if r is None:
                    return None, ""
                if t is None or self._is_return_track(t):
                    return r.mixer_device.volume, r.name   # a return is selected: return volumes
                return self._send_to_return(r)
        if canon(page) == MASTER_PAGE and row != "f":
            n = i + 1 if row == "k1" else i + 9
            return self._kmacro(song.master_track, n), "Master"
        if canon(page) == RETURN_PAGE and row == "f" and self._rlayer is not None:
            tr = self._rl_tracks[i] if i is not None else None
            if tr is None:
                return None, ""
            return self._track_send(tr, self._rlayer), "%s > %s" % (tr.name, self._rlayer.name)
        if canon(page) == RETURN_PAGE and row != "f":
            r = self._sel_return
            if r is None:
                return None, ""
            return self._kmacro(r, i + 1 if row == "k1" else i + 9), r.name
        t = self._col(page, i)
        if t is None:
            return None, ""
        ret = self._ret_col[page][i]
        if canon(page) == RETURN_PAGE:                            # the selected return's send to the return in that
            return self._return_to_return(t)               # column (own column = volume); the send layer is above
        if canon(page) == PERFORM_PAGE:
            if ret:                                        # "!" return column: macro 1 / macro 2 / volume
                if row == "f":
                    what = RETURN_COLUMN[2]
                    if what == "volume":
                        return t.mixer_device.volume, t.name
                    return self._macro(t, what), t.name
                pick = self._perform_pick(t, True)[0 if row == "k1" else 1]
                if pick[1] == "volume":
                    return t.mixer_device.volume, t.name
                return self._pick_param(t, pick), t.name
            if row == "f":
                if self._layer is not None:                # a return's button is held: send to that return
                    return self._track_send(t, self._layer), "%s > %s" % (t.name, self._layer.name)
                return t.mixer_device.volume, t.name
            return self._pick_param(t, self._perform_pick(t, False)[0 if row == "k1" else 1]), t.name
        if canon(page) == MIX_PAGE:
            if row == "k1":
                return t.mixer_device.panning, t.name
            if row == "k2":
                return self._mix_width(t)[0], t.name
            return t.mixer_device.volume, t.name
        if row == "f":
            return t.mixer_device.volume, t.name           # master page: track volume
        return None, ""

    def _pickup(self, key):
        """Pickup state per control. (Live gives a new Python object for the same parameter on every
        access, so the state is kept per control and reset whenever its target can change.)"""
        p = self._pick.get(key)
        if p is None:
            p = Pickup() if PICKUP else Jump()
            self._pick[key] = p
        return p

    def _make_ctrl_cb(self, page, row, i):
        key = (page, row, i)

        def cb(value):
            self._last_page = page
            param, owner = self._target(page, row, i)
            if param is None:
                return
            if not getattr(param, "is_enabled", True):
                if row in ("k1", "k2") or self._macro_index(page, row, i):
                    self.show_message("Alias 8: %s is locked - another macro controls it" % self._label(owner, param))
                else:
                    self.show_message("Alias 8: %s is turned off in Live - right-click the send to enable it" % self._label(owner, param))
                return
            pick = self._pickup(key)
            was_caught = getattr(pick, "caught", True)
            new = pick.feed(param.value, param.min, param.max, value)
            if new is None:
                if PICKUP_HINTS:
                    way = pickup_hint(param.value, param.min, param.max, value)
                    self._mirror_extra = {"pickup": True, "control": round(value / 127.0, 3),
                                          "target": self._norm(param), "macro": self._macro_index(page, row, i),
                                          "cell": [i, row]}   # for the Scribble Monitor's meter
                    self.show_message("Alias 8: %s - turn %s to %s" % (self._label(owner, param), way, self._value_text(param)))
                return
            snap = self._target_snapshot(param) if SHOW_MACRO_TARGETS else None
            try:
                param.value = new
            except Exception as e:
                self._debug("can't set %s: %r" % (getattr(param, "name", "?"), e))
                return
            if not was_caught and i is not None and CATCH_FLASH_TICKS:
                self._catch[(page, i)] = CATCH_FLASH_TICKS   # picked up: flash the column's bottom button white
                self._send_bottom(page, i)
            if SHOW_VALUES:
                self._mirror_extra = {"pickup": False, "control": round(value / 127.0, 3),
                                      "target": self._norm(param), "caught": not was_caught,
                                      "macro": self._macro_index(page, row, i), "cell": [i, row]}
                if snap is not None:
                    tg = self._macro_targets(snap)
                    if tg:
                        self._mirror_extra["targets"] = tg   # the viewer's line under the value
                self.show_message("Alias 8: %s %s" % (self._label(owner, param), self._value_text(param)))
        return cb

    def _target_snapshot(self, param):
        """Before a rack macro moves: the macro-controlled (locked) parameters inside its rack and their values,
        so _macro_targets can see which of them moved. None if param isn't a rack's parameter."""
        try:
            rack = param.canonical_parent
            if rack is None or not getattr(rack, "can_have_chains", False):
                return None
            key = (getattr(rack, "name", ""), getattr(param, "name", ""))
        except Exception:
            return None
        now = time.time()                              # still turning the same macro and its targets are known:
        last = getattr(self, "_tsnap_last", None)      # don't look through the whole rack again on every step
        self._tsnap_last = (key, now)
        if last is not None and last[0] == key and now - last[1] < 0.6 and key in (getattr(self, "_tcache", None) or {}):
            return (key, None)
        found = []

        def walk(dev, level):
            try:
                chains = list(dev.chains) + list(getattr(dev, "return_chains", []) or [])
            except Exception:
                chains = []
            for ch in chains:
                for d in getattr(ch, "devices", []):
                    if getattr(d, "can_have_chains", False):
                        if level < 3:
                            walk(d, level + 1)
                        continue
                    try:
                        for p in list(d.parameters)[1:]:
                            if not getattr(p, "is_enabled", True):
                                found.append((d, p, p.value))
                    except Exception:
                        pass
        walk(rack, 0)
        return key, found

    def _macro_targets(self, snap):
        """After the macro moved: "Device: param, param · Device: param" for the parameters that changed.
        Remembered per rack and macro, for turns where nothing visibly moved (e.g. at the end of a range)."""
        key, found = snap
        cache = getattr(self, "_tcache", None)
        if cache is None:
            cache = self._tcache = {}
        if found is None:                              # (remembered, see _target_snapshot)
            return cache.get(key, "")
        groups = []
        for d, p, v0 in found:
            try:
                if p.value == v0:
                    continue
                dn = getattr(d, "name", "") or "?"
            except Exception:
                continue
            for g in groups:
                if g[0] == dn:
                    g[1].append(p.name)
                    break
            else:
                groups.append((dn, [p.name]))
        if groups:
            cache[key] = " \u00b7 ".join("%s: %s" % (dn, ", ".join(ps)) for dn, ps in groups)
            if len(cache) > 200:
                cache.clear()
        return cache.get(key, "")

    def _macro_index(self, page, row, i):
        """For the viewer's knob highlight: [macro number, owner name] if this control turns a rack macro."""
        if row not in ("k1", "k2") or i is None:
            if canon(page) == PERFORM_PAGE and row == "f" and self._ret_col[page][i] and RETURN_COLUMN[2] != "volume":
                t = self._col(page, i)
                return [RETURN_COLUMN[2], t.name] if t is not None else None
            return None
        song = self.song()
        if canon(page) == TRACK_RACK_PAGE:
            t = song.view.selected_track
            return [i + 1 if row == "k1" else i + 9, t.name] if t is not None else None
        if canon(page) == RETURN_PAGE:
            r = self._sel_return
            return [i + 1 if row == "k1" else i + 9, r.name] if r is not None else None
        if canon(page) == MASTER_PAGE:
            return [i + 1 if row == "k1" else i + 9, song.master_track.name]
        t = self._col(page, i)
        if t is None:
            return None
        if canon(page) == PERFORM_PAGE:
            n = self._perform_pick(t, self._ret_col[page][i])[0 if row == "k1" else 1][1]
            return [n, t.name] if n != "volume" else None
        if canon(page) == MIX_PAGE and row == "k2":
            return [self._mix_width(t)[1], t.name]
        return None

    @staticmethod
    def _norm(param):
        """The parameter's value as 0.0-1.0 (for the Scribble Monitor's pickup meter)."""
        try:
            span = float(param.max - param.min) or 1.0
            return round(max(0.0, min(1.0, (param.value - param.min) / span)), 3)
        except Exception:
            return None

    @staticmethod
    def _label(owner, param):
        name = strip_stars(getattr(param, "name", ""))
        owner = display_name(owner) if owner else owner
        return ("%s - %s" % (owner, name)) if owner else name

    @staticmethod
    def _value_text(param):
        try:
            text = param.str_for_value(param.value)
            if text:
                return text
        except Exception:
            pass
        span = float(param.max - param.min) or 1.0
        return "%d%%" % round((param.value - param.min) / span * 100)

    def _reset_pickup(self, page=None):
        if page is None:
            self._pick = {}
        else:
            for k in [k for k in self._pick if canon(k[0]) == canon(page)]:   # every page with that name
                self._pick.pop(k, None)

    # ------------------------------------------------------------------ buttons
    def _toggle_solo(self, t):
        song = self.song()
        new = not t.solo
        if new and getattr(song, "exclusive_solo", False):
            for o in list(song.tracks) + list(song.return_tracks):
                if o != t and o.solo:
                    o.solo = False
        t.solo = new

    def _make_tap_hold_cb(self, page, i):
        # tap = mute (on release; on a soloed track: end the solo), hold = solo (when the hold time has passed)
        key = (page, i)

        def cb(value):
            self._last_page = page
            if self._chord_event("top", page, i, value):
                self._held.pop(key, None)
                return
            t = self._top_track(page, i)
            if t is None:
                self._held.pop(key, None)
                return
            if value:
                self._held[key] = [time.time(), False]
                return
            held = self._held.pop(key, None)
            if held is not None and not held[1]:
                if t.solo:
                    t.solo = False                  # a tap on a soloed track only ends the solo; mute stays as it was
                else:
                    t.mute = not t.mute
        return cb

    def _make_bottom_cb(self, page, i):
        # tap = select (right away), hold = arm on/off; groups: fold/unfold.
        # Perform page: double-tap = go to the Track page (a track) or the Returns page (a return).
        key = (page, i)

        def cb(value):
            now = time.time()
            if self._chord_event("bottom", page, i, value):
                self._held_bottom.pop(key, None)
                return
            if not value:                                # (a release doesn't set the page: after a double-tap
                held = self._held_bottom.pop(key, None)  #  jump the controller is already on the new one)
                if self._layer_key == (canon(page), i):
                    self._set_layer(None, None)          # let go of a return's button: faders back to volume
                if self._rlayer_key == (canon(page), i) and not self._rlatched:
                    self._set_rlayer(None, None)         # Returns page: let go = the layer ends
                was_sel = self._was_sel.pop(key, False)
                if held is not None and now - held[0] < HOLD_SECONDS:
                    self._last_tap[key] = now            # a short press: the first half of a double-tap
                    g = self._bottom_track(page, i)
                    if (was_sel and self._rack_tap and canon(page) == TRACK_RACK_PAGE and g is not None
                            and not self._is_focus_group(g)):
                        if self._ret_col[page][i] and TRACK_RETURN_DOUBLE_TAP:
                            self._rack_pending = (now, g, key)   # a return: wait, a second tap = the Returns page
                        else:
                            self._next_rack(g)               # a track: next rack right away
                    if g is not None and self._is_focus_group(g):
                        if page in JUMP_PAGES:           # wait: a second tap = jump to the Track page instead
                            self._focus_pending = (now, g)
                        else:
                            self._toggle_focus(g)
                return
            self._last_page = page
            if self._rack_pending is not None and self._rack_pending[2] == key:
                self._rack_pending = None                # a second tap: it's a double-tap, not a rack switch
            t = self._bottom_track(page, i)
            if t is None:
                self._held_bottom.pop(key, None)
                if canon(page) == RETURN_PAGE and EMPTY_RETURN_BUTTON_TO_TRACK:
                    self._go_page(TRACK_RACK_PAGE)       # Returns page: an empty column's button = the Track page
                return
            double = (page in JUMP_PAGES                 # double-tap: go to the Track / Returns page
                      and now - self._last_tap.get(key, 0) <= DOUBLE_TAP_SECONDS)
            if double:
                self._last_tap.pop(key, None)
                self._focus_pending = None               # a double-tap on a focus group jumps, it doesn't focus
            if canon(page) == PERFORM_PAGE and self._ret_col[page][i]:
                # Perform return button: doesn't change Live's selection (the Track page keeps your track),
                # it picks the return for the Returns page; hold = the send layer
                self._select_return(t)
                if double:
                    self._go_page(RETURN_PAGE)
                    return
                if HOLD_RETURN_SENDS:
                    self._set_layer(t, key)              # while held: faders = sends to it
                self._held_bottom[key] = [now, False]
                return
            if canon(page) == TRACK_RACK_PAGE:
                second = self._ret_col[page][i] and now - self._last_tap.get(key, 0) <= DOUBLE_TAP_SECONDS
                self._was_sel[key] = self._is_selected(t) and not second   # a tap on the selected track = its next rack
            try:
                self.song().view.selected_track = t
            except Exception:                            # e.g. "The given Track is invisible" (folded away)
                self.schedule_message(1, self._assign)
                return
            if canon(page) == RETURN_PAGE:
                self._select_return(t)
                if RETURNS_SEND_LAYER:
                    if self._rlatched:
                        if self._rlayer_key == (canon(page), i):
                            self._set_rlayer(None, None)         # tap the locked return again: layer off
                        else:
                            self._set_rlayer(t, key, True)       # tap another return: the lock moves to it
                        self._last_tap.pop(key, None)
                        return
                    rdouble = now - self._last_tap.get(key, 0) <= DOUBLE_TAP_SECONDS
                    if rdouble:
                        self._last_tap.pop(key, None)
                        self._set_rlayer(t, key, True)           # double-tap: lock the layer on
                        return
            if (canon(page) == TRACK_RACK_PAGE and TRACK_RETURN_DOUBLE_TAP and self._ret_col[page][i]
                    and now - self._last_tap.get(key, 0) <= DOUBLE_TAP_SECONDS):
                self._last_tap.pop(key, None)            # Track page: double-tap a return = the Returns page
                self._select_return(t)                   # (the first tap selected it already)
                self._go_page(RETURN_PAGE)
                return
            if double:
                self._go_page(TRACK_RACK_PAGE)
                return
            self._held_bottom[key] = [now, False]
        return cb

    # ------------------------------------------------------------------ two-button shortcut: return columns
    def _chord_pairs(self, row, page):
        """The two-button presses on this row and page: [((column a, column b), action, seconds)]. Columns 7 + 8
        (RETURNS_CHORD) = the next return-column state; 1 + 2 / 2 + 3 (RACK_CHORD) = previous / next rack."""
        c = canon(page)
        pairs = []
        if RETURNS_CHORD == row and len(RETURNS_CHORD_COLUMNS) == 2 and c in (PERFORM_PAGE, TRACK_RACK_PAGE):
            pairs.append((RETURNS_CHORD_COLUMNS, "returns", RETURNS_CHORD_SECONDS))
        if RACK_CHORD == row and c in (TRACK_RACK_PAGE, RETURN_PAGE, MASTER_PAGE):
            for cols, act in ((RACK_CHORD_PREV, "prev"), (RACK_CHORD_NEXT, "next")):
                if len(cols) == 2:
                    pairs.append((cols, act, RACK_CHORD_SECONDS))
        return pairs

    def _chord_event(self, row, page, i, value):
        """Two buttons of a row pressed together (the second within the chord's seconds): columns 7 + 8 =
        the next return-column state (like R in the viewer), 1 + 2 / 2 + 3 = previous / next rack.
        True = this press/release is used up."""
        key = (page, i)
        if not value:
            self._chord_down.pop(key, None)
            if key in self._chord_swallow:
                self._chord_swallow.discard(key)
                return True
            return False
        pairs = [p for p in self._chord_pairs(row, page) if i in p[0]]
        if not pairs:
            return False
        now = time.time()
        hit = None
        for cols, act, secs in pairs:
            o = cols[1] if i == cols[0] else cols[0]
            t0 = self._chord_down.get((page, o))
            if t0 is not None and now - t0 <= secs:
                hit = ((page, o), act)
                break
        if hit is None:
            self._chord_down[key] = now                  # maybe the first of the two
            if row == "bottom":
                self._chord_sel[key] = self.song().view.selected_track
            return False
        other, act = hit
        self._chord_down.pop(other, None)
        self._chord_swallow.update([key, other])
        if row == "top":
            self._held.pop(other, None)                  # the first button's mute / solo doesn't happen
        else:                                            # the first button already selected: undo that
            self._held_bottom.pop(other, None)
            self._last_tap.pop(other, None)
            self._focus_pending = None
            if self._layer_key is not None and self._layer_key[1] == other[1]:
                self._set_layer(None, None)
            prev = self._chord_sel.pop(other, None)
            if prev is not None:
                try:
                    self.song().view.selected_track = prev
                except Exception:
                    pass
        if act == "returns":
            self._cycle_returns("perform" if canon(page) == PERFORM_PAGE else "track")
        else:
            self._rack_step(page, -1 if act == "prev" else 1)
        return True

    def _rack_step(self, page, step):
        """The rack to the left (-1) or right (+1) for the knobs on this page, round to the other end."""
        t = self._knob_owner(page)
        racks = self._racks(t) if t is not None else []
        if len(racks) < 2:
            self._next_rack(t)                           # says "only one rack" / "no rack"
            return
        self._next_rack(t, (self._rack_index(t) + step) % len(racks))

    def _cycle_returns(self, which, new=None):
        """Perform / Track page return columns: `new`, or the next state that looks different."""
        cur = self._ret_mode[which]
        if new is None:
            new = next_ret_mode(cur, *self._ret_lists)
        if new == cur:
            self.show_message("Alias 8 %s page: no other return columns to show" % which.title())
            return
        self._ret_mode[which] = new
        if which == "perform":
            self._layer, self._layer_key = None, None
        self._assign()
        what = {"all": "all returns (! and #)", "!": "only ! returns", "none": "no returns (8 tracks)"}[new]
        self.show_message("Alias 8 %s page: %s" % (which.title(), what))
        self._send_state()

    def _set_rlayer(self, ret, key, latched=False):
        """Returns page send layer: the top buttons are the 8 tracks (tap = mute, hold = solo), the faders their
        sends to `ret`, and `ret`'s button blinks. None = off."""
        key = (canon(key[0]), key[1]) if key else None   # same-named pages share the layer
        self._rlayer, self._rlayer_key, self._rlatched = ret, key, bool(ret is not None and latched)
        for k in [k for k in self._pick if canon(k[0]) == RETURN_PAGE and k[1] == "f"]:
            self._pick.pop(k, None)                      # the faders pick up their new values
        if ret is None:
            self.show_message("Alias 8 Returns page: faders = sends between the returns")
        elif self._rlatched:
            self.show_message("Alias 8 Returns page: faders = track sends to %s (locked - tap it again to unlock)" % ret.name)
        else:
            self.show_message("Alias 8 Returns page: faders = track sends to %s (while held)" % ret.name)
        for j in range(NUM_TRACKS):
            for pp in pages_like(RETURN_PAGE):
                self._send_top(pp, j)
                self._send_bottom(pp, j)
        self._send_state()

    def _go_page(self, page):
        """Switch the Alias 8 to this page's bank (the controller changes its MIDI channel, so its knobs
        follow) and show it in the viewer."""
        if page is None or page < 0:
            return                                       # that page isn't in PAGE_ORDER
        try:
            self._send_midi(tuple(ALIAS8_SET_BANK_SYSEX) + (page, 247))
        except Exception as e:
            self._debug("can't switch the bank: %r" % (e,))
            return
        self._last_page = page
        self._held_bottom.clear()
        self._reset_pickup(page)
        self._update_leds()
        title = page_info(page)[0]
        self.show_message("Alias 8 %s page" % title)
        self._send_state()

    def _set_layer(self, ret, key):
        key = (canon(key[0]), key[1]) if key else None
        self._layer, self._layer_key = ret, key
        for k in [k for k in self._pick if canon(k[0]) == PERFORM_PAGE and k[1] == "f"]:
            self._pick.pop(k, None)                      # the faders pick up their new values
        if ret is None:
            self.show_message("Alias 8: faders = volume")
        else:
            self.show_message("Alias 8: faders = sends to %s (while held)" % ret.name)
        for j in range(NUM_TRACKS):
            for pp in pages_like(PERFORM_PAGE):
                self._send_bottom(pp, j)
                self._send_top(pp, j)
        self._send_state()

    def _hold_bottom(self, t):
        if self._can_arm(t):
            self._toggle_arm(t)
            self.show_message("Alias 8: %s %s" % (t.name, "armed" if t.arm else "disarmed"))
        elif getattr(t, "is_foldable", False):
            t.fold_state = 0 if t.fold_state else 1
            self.show_message("Alias 8: %s %s" % (t.name, "folded" if t.fold_state else "unfolded"))

    # ------------------------------------------------------------------ "*" groups: focus
    @staticmethod
    def _is_focus_group(t):
        try:
            return bool(getattr(t, "is_foldable", False)) and is_focus_name(t.name)
        except Exception:
            return False

    @staticmethod
    def _inside(t, g):
        """True if track t sits inside group g (any level)."""
        try:
            p = t.group_track
            while p is not None:
                if p == g:
                    return True
                p = p.group_track
        except Exception:
            pass
        return False

    @staticmethod
    def _depth(t):
        """How many groups t sits inside (0 = top level)."""
        n = 0
        try:
            g = t.group_track
            while g is not None and n < 16:
                n += 1
                g = g.group_track
        except Exception:
            pass
        return n

    def _toggle_focus(self, g):
        if self._focus is not None and self._focus == g:
            self._end_focus()
            self.show_message("Alias 8: focus off - all tracks again")
        else:
            if self._focus is not None:
                self._end_focus(restore_offset=False)
            else:
                self._focus_saved_offset = self._offset
            self._focus = g
            self._focus_refold = False
            try:
                if g.fold_state:
                    g.fold_state = 0                     # its tracks have to be visible in Live to be selected
                    self._focus_refold = True
            except Exception:
                pass
            self._offset = 0
            self.show_message("Alias 8: focus on %s - tap it again for all tracks" % display_name(g.name))
        self.schedule_message(1, self._assign)

    def _end_focus(self, restore_offset=True):
        g, refold = self._focus, self._focus_refold
        self._focus, self._focus_refold = None, False
        if restore_offset:
            self._offset = self._focus_saved_offset
        if g is not None and refold:
            try:
                g.fold_state = 1
            except Exception:
                pass

    def _check_focus(self):
        """The focus ends if its group was deleted or renamed without the mark."""
        g = self._focus
        if g is None:
            return
        try:
            ok = any(g == t for t in self.song().tracks) and self._is_focus_group(g)
        except Exception:
            ok = False
        if not ok:
            self._focus, self._focus_refold = None, False
            self._offset = self._focus_saved_offset

    # ------------------------------------------------------------------ groups: pulse
    def _group_entry(self, t):
        for n, (g, kids) in enumerate(self._groups):
            if g == t:
                return n, kids
        return None, None

    def _pulse_seq(self, track, base):
        """(lights, seconds each) of a group's button, or None if it isn't a group with tracks."""
        n, kids = self._group_entry(track)
        if not kids:
            return None
        leds = []
        for t in kids:
            try:
                leds.append(nearest_led_color(t.color))
            except Exception:
                leds.append(OFF)
        return group_sequence(base, leds, GROUP_PULSE_GROUP_COLOR, GROUP_PULSE_REST, GROUP_PULSE_STEP)

    def _pulse_color(self, track, base, now=None):
        """A group's bottom light: steps through its tracks' colours (and its own, GROUP_PULSE_GROUP_COLOR)."""
        if not GROUP_PULSE or track is None or not getattr(track, "is_foldable", False):
            return base
        seq = self._pulse_seq(track, base)
        if seq is None:
            return base
        lights, durs = seq
        if len(lights) == 1:
            return lights[0]
        return lights[cycle_index(time.time() if now is None else now, durs)]

    def _check_holds(self):
        now = time.time()
        for (page, i), held in list(self._held.items()):
            if not held[1] and now - held[0] >= HOLD_SECONDS:
                held[1] = True
                t = self._top_track(page, i)
                if t is not None:
                    self._toggle_solo(t)
        for (page, i), held in list(self._held_bottom.items()):
            if not held[1] and now - held[0] >= HOLD_SECONDS:
                held[1] = True
                t = self._bottom_track(page, i)
                if t is not None and canon(page) == RETURN_PAGE and RETURNS_SEND_LAYER and not self._rlatched:
                    self._set_rlayer(t, (page, i))       # held: track sends to this return, until let go
                elif t is not None:
                    self._hold_bottom(t)

    def _toggle_arm(self, t):
        song = self.song()
        new = not t.arm
        if new and getattr(song, "exclusive_arm", False):
            for o in song.tracks:
                if o != t and self._can_arm(o) and o.arm:
                    o.arm = False
        t.arm = new

    @staticmethod
    def _can_arm(t):
        try:
            return bool(t.can_be_armed)
        except Exception:
            return False

    def _select_return(self, r):
        if r is not self._sel_return:
            self._sel_return = r
            self._reset_pickup(RETURN_PAGE)
            rack = first_rack(r.devices) if r is not None else None
            if r is not None:
                self.show_message("Alias 8 Returns page: %s%s" % (r.name, "" if rack else " (no rack)"))

    # ------------------------------------------------------------------ encoder
    def _make_tempo_cb(self, ch):
        def cb(value):
            step = decode_relative(value, self._enc_last.get(ch))
            self._enc_last[ch] = value
            if not step:
                return
            # The encoder's MIDI channel doesn't reliably tell the page (it can arrive on channel 1 whatever
            # bank the Alias 8 is on), so scrolling never changes the page: the knobs, faders, buttons and the
            # Alias 8's own bank message decide that.
            page = self._last_page
            if ENCODER_MODE == "page":
                scroll = canon(page) != MASTER_PAGE                 # master page: tempo, all other pages: scroll
            else:
                scroll = ENCODER_MODE == "scroll" or (ENCODER_MODE == "auto" and self._num_visible > self._track_cols)
            if scroll:
                self._scroll(step)
            else:
                song = self.song()
                song.tempo = max(TEMPO_MIN, min(TEMPO_MAX, song.tempo + step * TEMPO_STEP))
                self.show_message("Tempo: %.1f BPM" % song.tempo)
        return cb

    def _scroll(self, step):
        self._scroll_acc += step
        moves = int(self._scroll_acc / SCROLL_CLICKS)
        if not moves:
            return
        self._scroll_acc -= moves * SCROLL_CLICKS
        num = self._num_visible
        new = clamp_offset(self._offset + moves, num, getattr(self, "_scroll_width", self._track_cols))
        if new != self._offset:
            self._offset = new
            self._save_offset()
            self.schedule_message(1, self._assign)
        last = min(num, self._offset + self._track_cols)
        self.show_message("Alias 8: tracks %d-%d of %d" % (self._offset + 1, last, num))

    def _load_offset(self):
        if not REMEMBER_SCROLL:
            return 0
        try:
            return int(self.song().get_data(SCROLL_KEY, 0) or 0)
        except Exception:
            return 0

    def _save_offset(self):
        if REMEMBER_SCROLL and self._focus is None:      # (scrolling inside a focus group isn't remembered)
            try:
                self.song().set_data(SCROLL_KEY, self._offset)
            except Exception as e:
                self._debug("can't store the scroll position: %r" % (e,))

    # ------------------------------------------------------------------ listeners
    def _song_listeners(self, add):
        song = self.song()
        if add:
            song.add_tracks_listener(self._on_tracks_changed)
            song.add_return_tracks_listener(self._on_tracks_changed)
            song.view.add_selected_track_listener(self._on_selected_track)
        else:
            if song.view.selected_track_has_listener(self._on_selected_track):
                song.view.remove_selected_track_listener(self._on_selected_track)
            if song.tracks_has_listener(self._on_tracks_changed):
                song.remove_tracks_listener(self._on_tracks_changed)
            if song.return_tracks_has_listener(self._on_tracks_changed):
                song.remove_return_tracks_listener(self._on_tracks_changed)

    def _listen(self, subject, prop, cb):
        try:
            getattr(subject, "add_%s_listener" % prop)(cb)
            self._listened.append((subject, prop, cb))
        except Exception as e:
            self._debug("can't listen to %s: %r" % (prop, e))

    def _unlisten_all(self):
        for subject, prop, cb in self._listened:
            try:
                if getattr(subject, "%s_has_listener" % prop)(cb):
                    getattr(subject, "remove_%s_listener" % prop)(cb)
            except Exception:
                pass  # track was deleted
        self._listened = []

    def _is_return_track(self, t):
        try:
            return t is not None and any(t == r for r in self.song().return_tracks)
        except Exception:
            return False

    def _on_selected_track(self):
        self._reset_pickup(TRACK_RACK_PAGE)        # the Track page follows the selected track: pick up again
        self._update_leds()                        # the selected track's button blinks
        t = self.song().view.selected_track
        if t is None:
            return
        if self._is_return_track(t):
            self._select_return(t)                 # the Returns page follows a selected return
            rack = first_rack(t.devices)
            self.show_message("Alias 8 Track page: %s%s - all 16 knobs = its macros" % (t.name, "" if rack else " (no rack)"))
            return
        ns = self._track_page_sends()
        if ns:
            letters = ", ".join(chr(65 + p) if p < 26 else "?" for p in self._trk_ret_pos[:ns])
            split = " - sends %s on faders %d-8" % (letters, 9 - ns)
        else:
            split = ""
        rack = first_rack(t.devices)
        self.show_message("Alias 8 Track page: %s%s%s" % (display_name(t.name), "" if rack else " (no rack)", split))

    def _on_tracks_changed(self):
        self.schedule_message(1, self._assign)  # can't change listeners inside a notification
        self.schedule_message(2, self._ao_rebuild)
        self.schedule_message(4, self._assign)  # and once more, after Live has finished folding/unfolding

    def _on_devices_changed(self):
        self._reset_pickup()                    # racks changed: the macros may be different now
        self._rl_cache = []
        self._tcache = {}                       # which parameters each macro moves: learn again
        self.schedule_message(1, self._ao_rebuild)

    # ------------------------------------------------------------------ columns
    def _visible_tracks(self):
        """The tracks the controller shows: not named with TRACK_SKIP_PREFIX, not inside a folded group.
        In focus: the focus group and the tracks inside it."""
        tracks = [t for t in self.song().tracks if self._reachable(t)]
        g = self._focus
        if g is not None:
            tracks = [g] + [t for t in tracks if self._inside(t, g)]
        return tracks

    @staticmethod
    def _in_folded_group(t):
        """True if t sits inside a folded group (any level). Walks up the groups itself rather than trusting
        is_visible, which Live may not have updated yet when the fold notification arrives."""
        try:
            g = t.group_track
            while g is not None:
                if g.fold_state:
                    return True
                g = g.group_track
            return False
        except AttributeError:
            try:
                return not t.is_visible
            except AttributeError:
                return False

    def _layout_key(self):
        """What decides which tracks the controller shows: the tracks, their names and every group's fold state."""
        key = []
        for t in self.song().tracks:
            try:
                key.append((t.name, int(t.fold_state) if getattr(t, "is_foldable", False) else -1))
            except Exception:
                key.append(None)
        return tuple(key)

    def _check_layout(self):
        # Safety net: if a group was folded/unfolded (or a track renamed) and Live's notification got lost,
        # redo the columns. Cheap: only compares names and fold states.
        try:
            key = self._layout_key()
        except Exception:
            return
        if key != getattr(self, "_last_layout_key", None):
            first = getattr(self, "_last_layout_key", None) is None
            self._last_layout_key = key
            if not first:
                self._assign()

    def _reachable(self, t):
        return not skip_track(t.name) and not self._in_folded_group(t)

    def _assign(self):
        self._unlisten_all()
        self._reset_pickup()
        song = self.song()
        try:
            self._last_layout_key = self._layout_key()   # what this layout is built from (see _check_layout)
        except Exception:
            pass
        self._check_focus()
        visible = self._visible_tracks()
        self._num_visible = len(visible)
        all_returns = list(song.return_tracks)
        columns, self._marked, self._send_idx = pick_returns([r.name for r in all_returns])
        self._ret_lists = (columns, self._marked)
        # Perform page: the returns of its state ("all" = "!" and "#", "!" = only "!", "none" = 8 tracks)
        perf_pos = ret_positions(self._ret_mode["perform"], columns, self._marked)
        col_rets = [all_returns[k] for k in perf_pos[:MAX_RETURN_COLUMNS]]
        self._trk_ret_pos = ret_positions(self._ret_mode["track"], columns, self._marked)   # Track page
        self._track_cols = NUM_TRACKS - len(col_rets)
        # Track page: its return columns are the "!" and "#" returns (the send columns), on the right
        n_send = self._track_page_sends()
        trk_n = NUM_TRACKS - n_send
        trk_rets = [self._marked_return(k) for k in range(n_send)]
        # scrolling: far enough that the last track shows on the page with the fewest track columns
        self._scroll_width = max(1, min(self._track_cols, trk_n))
        self._offset = clamp_offset(self._offset, len(visible), self._scroll_width)
        tracks = visible[self._offset:self._offset + self._track_cols]
        tracks += [None] * (self._track_cols - len(tracks))
        standard = tracks + col_rets
        trk_tracks = visible[self._offset:self._offset + trk_n]
        trk_std = trk_tracks + [None] * (trk_n - len(trk_tracks)) + trk_rets
        eight = visible[self._offset:self._offset + NUM_TRACKS]                # Master and Mix pages: 8 tracks, no returns
        eight += [None] * (NUM_TRACKS - len(eight))
        ret_cols = [r for r in all_returns if not skip_track(return_name(r.name), RETURN_SKIP_PREFIX)]  # Returns page: every return but "-..."
        ret_cols = ret_cols[:NUM_TRACKS]
        ret_cols = ret_cols + [None] * (NUM_TRACKS - len(ret_cols))                     # returns from the far left
        for p in range(NUM_PAGES):
            if canon(p) in (MASTER_PAGE, MIX_PAGE):
                self._cols[p], self._ret_col[p] = eight, [False] * NUM_TRACKS
            elif canon(p) == RETURN_PAGE:
                self._cols[p], self._ret_col[p] = ret_cols, [t is not None for t in ret_cols]
            elif canon(p) == TRACK_RACK_PAGE:
                self._cols[p] = trk_std
                self._ret_col[p] = [False] * trk_n + [True] * len(trk_rets)
            else:
                self._cols[p] = standard
                self._ret_col[p] = [False] * self._track_cols + [True] * len(col_rets)
        if self._layer is not None and not any(self._layer == r for r in col_rets):
            self._layer, self._layer_key = None, None   # that return has no column now
        elif self._layer is not None:
            self._layer_key = (PERFORM_PAGE, self._track_cols + [k for k, r in enumerate(col_rets) if r == self._layer][0])
        self._rl_tracks = eight
        if self._rlayer is not None:
            k = next((n for n, r in enumerate(ret_cols) if r is not None and r == self._rlayer), None)
            if k is None:
                self._rlayer, self._rlayer_key, self._rlatched = None, None, False
            else:
                self._rlayer_key = (RETURN_PAGE, k)
        if self._sel_return is None or not any(self._sel_return == r for r in all_returns):
            shown = [r for r in ret_cols if r is not None]
            self._sel_return = shown[0] if shown else None
        # groups and their tracks (the pulse), and where they sit on the controller
        all_tracks = list(song.tracks)
        self._groups = []
        for g in all_tracks:
            if getattr(g, "is_foldable", False):
                kids = []
                for t in all_tracks:
                    try:
                        if t.group_track is not None and t.group_track == g and not skip_track(t.name):
                            kids.append(t)
                    except Exception:
                        pass
                self._groups.append((g, kids))
        self._group_cols, self._pulse_last = [], {}
        for p in range(NUM_PAGES):
            for i in range(NUM_TRACKS):
                n, kids = self._group_entry(self._bottom_track(p, i))
                if kids:
                    self._group_cols.append((p, i, n))
        # anything that changes which tracks are shown or what the knobs reach
        for t in song.tracks:
            self._listen(t, "name", self._on_tracks_changed)              # "-" prefix added or removed
            if getattr(t, "is_foldable", False):
                self._listen(t, "fold_state", self._on_tracks_changed)    # group folded / unfolded
        for r in all_returns:
            self._listen(r, "name", self._on_tracks_changed)              # "!" / "#" prefix added or removed
        self._listen(song.master_track, "devices", self._on_devices_changed)
        self._show_box()
        seen = []
        for p in range(NUM_PAGES):
            for t in self._cols[p]:
                if t is None or any(t == s for s in seen):
                    continue
                seen.append(t)
                self._listen(t, "mute", self._update_leds)
                self._listen(t, "solo", self._update_leds)
                if self._can_arm(t):
                    self._listen(t, "arm", self._update_leds)
                self._listen(t, "color", self._update_leds)
                self._listen(t, "devices", self._on_devices_changed)
        for k in self._marked:
            r = all_returns[k]
            if not any(r == s for s in seen):
                self._listen(r, "devices", self._on_devices_changed)
                self._listen(r, "color", self._update_leds)          # Track page return-column lights
                self._listen(r, "mute", self._update_leds)           # Track page return-column top buttons
                self._listen(r, "solo", self._update_leds)
        self._update_leds()
        self._debug("columns: " + ", ".join("%d=%s" % (i + 1, (t.name if t else "-")) for i, t in enumerate(standard)) +
                    " | Returns page: " + ", ".join((t.name if t else "-") for t in ret_cols))

    def _show_box(self):
        if not SHOW_BOX:
            return
        try:
            # the box is drawn in Live's own track order; with skipped/folded tracks it marks the first shown track
            first = self._col(0, 0)
            start = list(self.song().tracks).index(first) if first is not None else 0
            scenes = max(1, min(8, len(self.song().scenes)))
            self._set_session_highlight(start, 0, self._track_cols, scenes, False)
        except Exception as e:
            self._debug("can't show the box: %r" % (e,))

    # ------------------------------------------------------------------ lights
    def _debug(self, text):
        if DEBUG:
            self.log_message("Alias8: " + text)

    def _is_selected(self, track):
        try:
            return track is not None and self.song().view.selected_track == track
        except Exception:
            return False

    def _is_armed(self, track):
        try:
            return track is not None and self._can_arm(track) and bool(track.arm)
        except Exception:
            return False

    def _bottom_value(self, page, i):
        if (page, i) in self._catch or (self._layer_key == (canon(page), i)):
            return WHITE                                 # picked up, or the held return's button
        if self._rlayer_key == (canon(page), i) and self._rlayer is not None:
            try:                                         # Returns page send layer: its return blinks in its colour
                color = nearest_led_color(self._rlayer.color)
            except Exception:
                color = OFF
            return OFF if self._rl_off else color
        track = self._bottom_track(page, i)
        try:
            color = nearest_led_color(track.color) if track else OFF
        except Exception:  # track just deleted
            color = OFF
        color = self._pulse_color(track, color)          # a group: now and then its tracks' colours
        off = SELECT_BLINK and self._blink_off and self._is_selected(track)
        return bottom_led(page, color, self._is_armed(track), off, ARM_BLINK and self._arm_off)

    def _send_bottom(self, page, i):
        self._btn_bottom[page][i].send_value(self._bottom_value(page, i), True)

    def _send_top(self, page, i):
        if canon(page) == PERFORM_PAGE and self._layer is not None and not self._ret_col[page][i] \
                and self._col(page, i) is not None and not self._layer_off:
            self._btn_top[page][i].send_value(YELLOW, True)   # send layer on: track top buttons blink yellow
            return
        if canon(page) == RETURN_PAGE and self._rlayer is not None:
            tr = self._rl_tracks[i]                       # send layer: the tracks in their colours, dark = muted
            try:
                if tr is None or tr.mute:
                    v = OFF
                elif tr.solo:
                    v = SOLO_COLOR
                else:
                    v = nearest_led_color(tr.color)
            except Exception:
                v = OFF
            self._btn_top[page][i].send_value(v, True)
            return
        track = self._top_track(page, i)
        try:
            muted = bool(track.mute) if track else False
            soloed = bool(track.solo) if track else False
        except Exception:  # track just deleted
            muted, soloed = False, False
        self._btn_top[page][i].send_value(top_led(page, muted, track is not None, soloed), True)

    def update_display(self):
        # Live calls this about every 100 ms
        ControlSurface.update_display(self)
        self._state_tick = getattr(self, "_state_tick", 0) + 1
        if self._state_tick >= 2:                      # every ~0.2 s: macro/send values changed with the mouse,
            self._state_tick = 0                       # automation ... (only sent when something changed)
            self._state_dirty = False
            self._check_layout()
            self._send_state()
        elif getattr(self, "_state_dirty", False):     # a knob/fader moved: the viewer's state, at most every 0.1 s
            self._state_dirty = False
            self._send_state()
        if STATUS_MIRROR and STATUS_METERS:
            self._send_meters()
        if STATUS_MIRROR:
            self._poll_control()
        if self._held or self._held_bottom:
            self._check_holds()
        for key in list(self._catch.keys()):
            self._catch[key] -= 1
            if self._catch[key] <= 0:
                self._catch.pop(key, None)
                self._send_bottom(*key)
        now = time.time()
        if self._rack_pending is not None and now - self._rack_pending[0] > DOUBLE_TAP_SECONDS:
            t = self._rack_pending[1]
            self._rack_pending = None
            self._next_rack(t)
        if self._focus_pending is not None and now - self._focus_pending[0] > DOUBLE_TAP_SECONDS:
            g = self._focus_pending[1]                 # no second tap came: it was a tap on a focus group
            self._focus_pending = None
            self._toggle_focus(g)
        if GROUP_PULSE and self._group_cols:
            steps = {}
            for n, (g, kids) in enumerate(self._groups):
                if kids:
                    durs = ([GROUP_PULSE_REST if GROUP_PULSE_REST > 0 else GROUP_PULSE_STEP] if GROUP_PULSE_GROUP_COLOR else []) + \
                        [GROUP_PULSE_STEP] * len(kids)
                    steps[n] = cycle_index(now, durs)
            moved = set(n for n, k in steps.items() if self._pulse_last.get(n) != k)
            self._pulse_last.update(steps)
            for p, i, n in self._group_cols:
                if n in moved:
                    self._send_bottom(p, i)
        changed_sel = changed_arm = False
        if SELECT_BLINK:
            off = blink_phase_off(now)
            if off != self._blink_off:
                self._blink_off, changed_sel = off, True
        if ARM_BLINK:
            arm_off = blink_phase_off(now, ARM_BLINK_ON, ARM_BLINK_OFF)
            if arm_off != self._arm_off:
                self._arm_off, changed_arm = arm_off, True
        if self._rlayer is not None and self._rlayer_key is not None:
            rl_off = blink_phase_off(now, LAYER_BLINK_ON, LAYER_BLINK_OFF)
            if rl_off != self._rl_off:
                self._rl_off = rl_off
                for pp in pages_like(self._rlayer_key[0]):
                    self._send_bottom(pp, self._rlayer_key[1])
        if self._layer is not None:
            layer_off = blink_phase_off(now, LAYER_BLINK_ON, LAYER_BLINK_OFF)
            if layer_off != self._layer_off:
                self._layer_off = layer_off
                for i in range(NUM_TRACKS):
                    for pp in pages_like(PERFORM_PAGE):
                        self._send_top(pp, i)
        if changed_sel or changed_arm:
            for p in range(NUM_PAGES):
                for i in range(NUM_TRACKS):
                    t = self._bottom_track(p, i)
                    if (changed_sel and self._is_selected(t)) or (changed_arm and self._is_armed(t)):
                        self._send_bottom(p, i)

    def _update_leds(self):
        for p in range(NUM_PAGES):
            for i in range(NUM_TRACKS):
                self._send_top(p, i)
                self._send_bottom(p, i)
        self._send_state()

    # ------------------------------------------------------------------ controller map for the Scribble Monitor
    def _ask_color_map(self):
        self._send_midi(_A8_HEADER + (7, _A8_COLOR_MAP_CMD, 247))      # "request setting 34"

    def _send_color_map(self):
        """Not saved in the controller: it lasts until the Alias 8 is switched off or another script changes it."""
        self._cmap_done = True
        self._send_midi(_A8_HEADER + (_A8_COLOR_MAP_CMD,) + tuple(int(c) for c in ALIAS8_COLOR_MAP) + (247,))
        self._update_leds()

    def _color_map_fallback(self):
        if not self._cmap_done:
            self.log_message("Alias 8 colour map: no answer, sending %s" % (tuple(ALIAS8_COLOR_MAP),))
            self._send_color_map()

    def handle_sysex(self, midi_bytes):
        m = tuple(midi_bytes)
        if m == _A8_ACK:
            return                                       # the Alias 8 accepted a bank / colour map
        if len(m) >= 8 and m[:6] == _A8_HEADER + (_A8_COLOR_MAP_CMD,) and m[-1] == 247:
            current = m[6:-1]
            if tuple(current[:8]) == tuple(ALIAS8_COLOR_MAP):
                self._cmap_done = True
                self.log_message("Alias 8 colour map: %s (ok)" % (current,))
            elif not self._cmap_done:
                self.log_message("Alias 8 colour map was %s, sending %s" % (current, tuple(ALIAS8_COLOR_MAP)))
                self._send_color_map()
            return
        # The Alias 8 reports its bank when you turn the encoder: F0 00 01 61 0B 71 <bank> F7
        if tuple(midi_bytes[:6]) == ALIAS8_BANK_SYSEX and len(midi_bytes) == 8:
            bank = midi_bytes[6]
            self._last_page = bank if bank < NUM_PAGES else None
            self._send_state()
            return
        ControlSurface.handle_sysex(self, midi_bytes)

    def _col_state(self, page, i):
        if canon(page) == RETURN_PAGE and self._rlayer is not None:   # send layer: the 8 tracks, bar = send to the return
            tr = self._rl_tracks[i]
            if tr is None:
                return {"kind": "empty"}
            p = self._track_send(tr, self._rlayer)
            try:
                muted, soloed = bool(tr.mute), bool(tr.solo)
            except Exception:
                muted = soloed = False
            return {"kind": "track", "name": tr.name, "rgb": self._rgb(tr), "vol": self._norm(p) if p is not None else 0,
                    "send": True, "selected": self._is_selected(tr), "armed": self._is_armed(tr),
                    "muted": muted, "soloed": soloed}
        t = self._bottom_track(page, i)
        if t is None:
            return {"kind": "empty"}
        top = self._top_track(page, i)
        try:
            muted, soloed = bool(top.mute), bool(top.solo)
        except Exception:
            muted = soloed = False
        vol, is_send = self._norm(t.mixer_device.volume), False
        if canon(page) == PERFORM_PAGE and self._layer is not None and not self._ret_col[page][i]:
            p = self._track_send(t, self._layer)          # send layer: the bar shows the send to that return
            vol, is_send = (self._norm(p) if p is not None else 0), True
        out = {"kind": "return" if self._is_return_track(t) else "track", "name": t.name, "send": is_send,
               "rgb": self._rgb(t), "vol": vol,
               "selected": self._is_selected(t), "armed": self._is_armed(t), "muted": muted, "soloed": soloed}
        if getattr(t, "is_foldable", False):
            n, kids = self._group_entry(t)
            out["group"] = True
            out["kids"] = [self._rgb(k) for k in (kids or [])]        # the viewer's pulse
            out["focusable"] = self._is_focus_group(t)
            out["focus"] = self._focus is not None and self._focus == t
        return out

    @staticmethod
    def _rgb(t):
        try:
            return "#%06x" % (int(t.color) & 0xFFFFFF)
        except Exception:
            return "#888888"

    def _overview(self, page):
        """All tracks and all returns with their true colours; "on" = on the controller's current page,
        "reach" = the controller can show it (not "-..." / not inside a folded group)."""
        shown = [self._bottom_track(page, i) for i in range(NUM_TRACKS)] + [self._top_track(page, i) for i in range(NUM_TRACKS)]
        shown = [t for t in shown if t is not None]
        on = lambda t: any(t == s for s in shown)
        song = self.song()
        tracks = [{"rgb": self._rgb(t), "name": t.name, "on": on(t), "reach": self._reachable(t),
                   "group": bool(getattr(t, "is_foldable", False)), "depth": self._depth(t)} for t in song.tracks]
        src = song.view.selected_track
        try:
            sends = list(src.mixer_device.sends) if src is not None and not self._is_return_track(src) else []
        except Exception:
            sends = []
        rets = [{"rgb": self._rgb(r), "name": r.name, "on": on(r),
                 "reach": not skip_track(return_name(r.name), RETURN_SKIP_PREFIX),
                 "send": self._norm(sends[k]) if k < len(sends) else None}      # selected track's send to it
                for k, r in enumerate(song.return_tracks)]
        return tracks, rets

    def _macros_state(self, page):
        """The 16 macros the knobs reach on this page: the selected return (Returns page), the Master (Master page),
        otherwise the selected track."""
        owner = self._knob_owner(page)
        racks = self._racks(owner)
        rack = self._knob_rack(owner)
        if rack is None:
            return {"owner": owner.name if owner is not None else None, "items": [], "rack": None,
                    "voice": self._voice(owner, page)}
        items = []
        for n in range(1, 17):
            p = self._macro(owner, n, rack)
            if p is None:
                items.append(None)
            else:
                items.append({"name": strip_stars(p.name), "v": self._norm(p), "text": self._value_text(p),
                              "locked": not getattr(p, "is_enabled", True)})   # controlled by an outer rack's macro
        song = self.song()
        kind = rack_kind(rack, owner_is_group=bool(getattr(owner, "is_foldable", False)),
                         is_return=canon(page) == RETURN_PAGE or self._is_return_track(owner),
                         is_master=canon(page) == MASTER_PAGE or owner == song.master_track)
        k = self._rack_index(owner) % len(racks)
        path = list(self._rack_list(owner)[k][1]) if k < len(self._rack_list(owner)) else []
        path = [rack_name_tag(n)[0] for n in path]
        clean, tag, tag_gr = rack_name_tag(rack.name)       # "Bass FX {Filter/Env/Src/Mod}": the rack's own group names
        ctag, ctag_gr, ch = chain_tag(rack)                 # ... or (first) an empty, muted chain named "{...}"
        if ctag:
            tag, tag_gr = ctag, ctag_gr
            self._check_tag_chain(rack, ch)
        groups = quadrant_names(kind)
        layout = rack_layout(rack.name)                     # RACK_LAYOUTS: e.g. "Dynamics" = Comp / Duck
        gcolors = None
        if layout:
            names = list(layout.get("names") or [])[:4]
            groups = [str(n) if n else g for n, g in zip(names + [None] * 4, groups)]
            cols = list(layout.get("colours") or layout.get("colors") or [])[:4]
            gcolors = [str(c).lower() if c else None for c in cols + [None] * (4 - len(cols))]
        if tag:
            groups = [t if t else g for t, g in zip(tag, groups)]
        gr = tag_gr if tag_gr else (int(layout["gr"]) if layout and layout.get("gr") is not None else gr_quadrant(kind))
        rl = self._rack_list(owner)
        ptype = _logic.page_type(rack, rl[k][1] if k < len(rl) else ())
        try:
            eq = self._eq_state(owner, rack, groups)       # the Colour group's EQ Eight, for the viewer's curve
        except Exception as e:
            self._debug("colour eq: %r" % (e,))
            eq = None
        return {"owner": owner.name, "items": items, "rack": clean, "rack_path": path, "eq": eq,
                "page": ptype, "pages": [_logic.page_type(r, pth) for r, pth in rl],   # Perform / Detail / Dynamics look
                "pstyle": _logic.page_style(),
                "voice": self._voice(owner, page) if kind != "master" else None,   # synth picture + role
                "rack_n": self._rack_index(owner) % len(racks) + 1, "rack_count": len(racks),
                "kind": kind, "groups": groups, "gr": gr,            # the viewer's knob group names
                "gcolors": gcolors,                                  # (RACK_LAYOUTS) the groups' colours
                "racks": [{"name": rack_name_tag(getattr(r, "name", ""))[0], "depth": len(pth),   # the viewer's rack strip
                           "kind": rack_kind(r, owner_is_group=bool(getattr(owner, "is_foldable", False)),
                                             is_return=kind == "return", is_master=kind == "master"),
                           "dot": (rack_layout(getattr(r, "name", "")) or {}).get("dot")}
                          for r, pth in self._rack_list(owner)]}

    def _eq_state(self, owner, rack, groups):
        """The EQ Eight the Colour knob group drives (settings.py section 13), band by band, so the viewer can draw
        its real curve. Which EQ Eight: COLOUR_EQ_DEVICE by name; else one a Colour macro was seen moving
        (SHOW_MACRO_TARGETS); else one with "colour"/"color"/"tone"/"tilt" in its name; else the one with the most
        macro-controlled parameters. None if the track has no EQ Eight or the rack has no Colour group."""
        if owner is None or rack is None or not COLOUR_EQ_DEVICES_ON:
            return None
        words = [str(w).lower() for w in (getattr(_logic, "COLOUR_EQ_WORDS", None) or ())]
        gi = -1
        for i, g in enumerate(groups or []):
            if any(w and w in str(g).lower() for w in words):
                gi = i
                break
        if gi < 0:
            return None
        ckey = (owner, rack, gi)
        hit = getattr(self, "_eq_pick", None)
        if hit is not None and hit[0] == ckey and time.time() - hit[1] < 1.5:
            pick = hit[2]
            if pick is None:
                return None
            return self._eq_read(pick)
        self._eq_pick = (ckey, time.time(), None)
        eqs = []

        def walk(devs, level):
            for d in devs:
                try:
                    if getattr(d, "class_name", "") == "Eq8":
                        eqs.append(d)
                    if getattr(d, "can_have_chains", False) and level < 4:
                        for ch in d.chains:
                            walk(list(ch.devices), level + 1)
                except Exception:
                    pass
        try:
            walk(list(owner.devices), 0)
        except Exception:
            return None
        if not eqs:
            return None
        want = str(getattr(_logic, "COLOUR_EQ_DEVICE", "") or "").strip().lower()
        pick = None
        if want:
            pick = next((d for d in eqs if str(getattr(d, "name", "")).strip().lower() == want), None)
        if pick is None:                                 # a Colour macro was seen moving it
            cache = getattr(self, "_tcache", None) or {}
            seen = []
            for n in range(gi * 4 + 1, gi * 4 + 5):
                p = self._macro(owner, n, rack)
                if p is not None:
                    seen.append(cache.get((getattr(rack, "name", ""), getattr(p, "name", "")), ""))
            text = " \u00b7 ".join(seen)
            pick = next((d for d in eqs if getattr(d, "name", "") and (getattr(d, "name", "") + ":") in text), None)
        if pick is None:
            pick = next((d for d in eqs if any(w in str(getattr(d, "name", "")).lower()
                                               for w in ("colour", "color", "tone", "tilt"))), None)
        if pick is None:
            def locked(d):
                try:
                    return sum(1 for p in d.parameters if not getattr(p, "is_enabled", True))
                except Exception:
                    return 0
            pick = max(eqs, key=locked)
        self._eq_pick = (ckey, time.time(), pick)
        return self._eq_read(pick)

    def _eq_read(self, pick):
        """The chosen EQ Eight's bands (channel A) for the viewer."""
        try:
            params = dict((p.name, p) for p in pick.parameters)
        except Exception:
            return None
        tcache = getattr(self, "_eq_tnames", None)
        if tcache is None:
            tcache = self._eq_tnames = {}

        def val(name):
            p = params.get(name)
            if p is None:
                return None
            try:
                return [round(float(p.value), 4), self._value_text(p)]
            except Exception:
                return None
        bands = []
        for b in range(1, 9):
            ty = params.get("%d Filter Type A" % b)
            tname = None
            if ty is not None:
                try:
                    ti = int(ty.value)
                    if ti not in tcache:
                        items = list(ty.value_items)
                        tcache[ti] = str(items[ti]) if ti < len(items) else None
                    tname = tcache[ti]
                except Exception:
                    tname = None
            on = val("%d Filter On A" % b)
            bands.append({"on": bool(on[0]) if on else True, "type": int(ty.value) if ty is not None else None,
                          "tname": tname, "f": val("%d Frequency A" % b), "g": val("%d Gain A" % b),
                          "q": val("%d Resonance A" % b)})
        dev_on = val("Device On")
        return {"name": getattr(pick, "name", "EQ Eight"), "on": bool(dev_on[0]) if dev_on else True,
                "scale": val("Scale"), "adaptive": val("Adaptive Q"), "bands": bands}

    def _voice(self, owner, page):
        """Which synth and role the knobs' track is (settings section 14), for the picture behind the viewer's knobs.
        Return tracks get RETURN_PICTURE, the Master nothing."""
        if owner is None or canon(page) == MASTER_PAGE or owner == self.song().master_track:
            return None
        is_ret = canon(page) == RETURN_PAGE or self._is_return_track(owner)
        v = return_voice() if is_ret else voice_state(owner)
        ch = None if is_ret else midi_channel(owner)
        if v is None and ch:
            v = {"synth": None, "synth_name": None, "image": None, "role": None, "accent": None}
        if v is not None:
            v["rgb"] = self._rgb(owner)                 # the graphic is drawn in the track's colour
            v["ch"] = ch                                # MIDI channel, shown after the track name
        return v

    def _fader_role(self, page, i):
        """What fader i does on this page, for the viewer's fader legend:
        k = "vol" (track volume), "rvol" (return volume), "send" (from -> to), "macro" (n)."""
        song = self.song()
        if canon(page) == PERFORM_PAGE:
            if self._ret_col[page][i]:
                what = RETURN_COLUMN[2]
                return {"k": "rvol"} if what == "volume" else {"k": "macro", "n": what}
            if self._layer is not None:
                return {"k": "send", "to": self._layer.name, "rgb": self._rgb(self._layer)}
            return {"k": "vol"}
        if canon(page) == TRACK_RACK_PAGE and self._track_page_send_slot(i) is not None:
            t = song.view.selected_track
            if t is None or self._is_return_track(t):
                return {"k": "rvol"}
            return {"k": "send", "from": t.name}
        if canon(page) == RETURN_PAGE:
            if self._rlayer is not None:
                return {"k": "send", "to": self._rlayer.name, "rgb": self._rgb(self._rlayer), "locked": self._rlatched}
            r = self._sel_return
            return {"k": "send", "from": r.name if r is not None else "", "to": "other returns"}
        return {"k": "vol"}

    def _col_macros(self, page):
        """Perform page: the two macros each column's knobs turn ([top knob, second knob] per column;
        None = no column / nothing there)."""
        out = []
        for i in range(NUM_TRACKS):
            t = self._col(page, i)
            if t is None:
                out.append(None)
                continue
            if canon(page) == MIX_PAGE:                         # Mix page: pan (centre = 0) and the width macro
                pan, (w, wn) = t.mixer_device.panning, self._mix_width(t)
                out.append({"owner": t.name, "knobs": [
                    {"name": "Pan", "v": self._norm(pan), "text": self._value_text(pan), "n": "pan", "bi": True},
                    {"name": strip_stars(w.name), "v": self._norm(w), "text": self._value_text(w), "n": wn,
                     "locked": not getattr(w, "is_enabled", True)} if w is not None else None]})
                continue
            pair = []
            for pick in self._perform_pick(t, self._ret_col[page][i]):
                n, p = pick[1], self._pick_param(t, pick)
                pair.append({"name": strip_stars(p.name), "v": self._norm(p), "text": self._value_text(p), "n": n,
                             "locked": not getattr(p, "is_enabled", True)}
                            if p is not None else None)
            out.append({"owner": t.name, "knobs": pair})
        return out

    def _poll_control(self):
        """Commands from the Scribble Monitor (UDP, JSON): {"cmd": "returns", ...}, {"cmd": "nextrack"},
        {"cmd": "racktap", "on": true/false}."""
        sock = self._ctl_sock
        if sock is None:
            if getattr(self, "_ctl_failed", False):
                return
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.setblocking(False)
                local = STATUS_MIRROR_HOST in ("127.0.0.1", "localhost")
                sock.bind(("127.0.0.1" if local else "0.0.0.0", STATUS_CONTROL_PORT))
                self._ctl_sock = sock
            except Exception as e:
                self._ctl_failed = True                  # port taken: no commands, everything else works
                self._debug("can't listen for viewer commands: %r" % (e,))
                return
        knobs = {}                                       # mouse drags: only the latest value per macro counts
        try:
            for _ in range(48):
                try:
                    data, _addr = sock.recvfrom(2048)
                except Exception:
                    break                                # nothing (more) waiting
                try:
                    msg = json.loads(data.decode("utf-8"))
                except Exception:
                    continue
                if isinstance(msg, dict) and msg.get("cmd") == "knob":
                    try:
                        knobs[int(msg.get("n"))] = (float(msg.get("v")), bool(msg.get("end")))
                    except (TypeError, ValueError):
                        pass
                    continue
                self._viewer_command(msg)
        finally:
            for n, (v, end) in knobs.items():
                self._viewer_knob(n, v, end)

    def _viewer_knob(self, n, v, end=False):
        """{"cmd": "knob", "n": 1-16, "v": 0.0-1.0}: the viewer's mouse drag on one of the 16 macro knobs.
        The hardware knob picks up again by itself (Pickup lets go when the value changes elsewhere)."""
        if not (1 <= n <= 16):
            return
        page = self._last_page if self._last_page is not None else START_PAGE_INDEX
        owner = self._knob_owner(page)
        param = self._kmacro(owner, n)
        if param is None:
            return
        if not getattr(param, "is_enabled", True):
            self.show_message("Alias 8: %s is locked - another macro controls it" % self._label(owner.name, param))
            return
        v = max(0.0, min(1.0, v))
        new = param.min + (param.max - param.min) * v
        if getattr(param, "is_quantized", False):
            new = round(new)
        if new != param.value:
            try:
                param.value = new
            except Exception as e:
                self._debug("viewer knob: can't set %s: %r" % (getattr(param, "name", "?"), e))
                return
        self._mirror_extra = {"pickup": False, "control": round(v, 3), "target": self._norm(param),
                              "macro": [n, owner.name], "mouse": True}
        self.show_message("Alias 8: %s %s" % (self._label(owner.name, param), self._value_text(param)))

    def _viewer_select(self, msg):
        """{"cmd": "selecttrack", "col": 0-7} (a column of the 8-track strip) or {"track": n} (n-th track of the
        set, the overview) or {"ret": n} (n-th return): select that track in Live."""
        song = self.song()
        page = self._last_page if self._last_page is not None else START_PAGE_INDEX
        t = None
        try:
            if msg.get("col") is not None:
                t = self._col(page, int(msg["col"]))
            elif msg.get("track") is not None:
                lst = list(song.tracks)
                k = int(msg["track"])
                t = lst[k] if 0 <= k < len(lst) else None
            elif msg.get("ret") is not None:
                lst = list(song.return_tracks)
                k = int(msg["ret"])
                t = lst[k] if 0 <= k < len(lst) else None
        except (TypeError, ValueError):
            return
        if t is None:
            return
        try:
            song.view.selected_track = t
        except Exception as e:                           # e.g. folded away inside a closed group
            self._debug("viewer select: %r" % (e,))
            return
        if self._is_return_track(t) and canon(page) == RETURN_PAGE:
            self._select_return(t)
        self._state_dirty = True

    def _viewer_command(self, msg):
        """One command from the Scribble Monitor (not "knob": _poll_control gathers those)."""
        if not isinstance(msg, dict):
            return
        if msg.get("cmd") == "selecttrack":                             # a click on a column / track in the viewer
            self._viewer_select(msg)
            return
        if isinstance(msg, dict) and msg.get("cmd") == "nextrack":     # S / click on the rack name in the viewer
            page = self._last_page if self._last_page is not None else START_PAGE_INDEX
            self._next_rack(self._knob_owner(page))
            return
        if isinstance(msg, dict) and msg.get("cmd") == "setrack":      # a chip in the viewer's rack strip
            page = self._last_page if self._last_page is not None else START_PAGE_INDEX
            try:
                self._next_rack(self._knob_owner(page), int(msg.get("i", 0)))
            except (TypeError, ValueError):
                pass
            return
        if isinstance(msg, dict) and msg.get("cmd") == "racktap":      # the viewer's settings switch
            self._rack_tap = bool(msg.get("on"))
            self.show_message("Alias 8: tap the selected track again = next rack: %s" % ("on" if self._rack_tap else "off"))
            self._send_state()
            return
        if isinstance(msg, dict) and msg.get("cmd") == "returns" and msg.get("page") in self._ret_mode:
            # {"cycle": true} = the next state (R / the RET button), {"mode": ...}, or the old {"hide": true/false}
            which = msg["page"]
            if msg.get("cycle"):
                self._cycle_returns(which)
            else:
                new = msg["mode"] if msg.get("mode") in RET_MODES else \
                    ("none" if msg.get("hide") else start_ret_modes(hide=())[which])
                if new != self._ret_mode[which]:
                    self._cycle_returns(which, new)

    def _send_meters(self):
        """The output level of the 8 columns' tracks (what Live's mixer meters show) for the viewer.
        Sent every tick while something plays; one last all-quiet packet, then nothing until it plays again."""
        page = getattr(self, "_last_page", None)
        if page is None:
            page = START_PAGE_INDEX
        levels = []
        for i in range(NUM_TRACKS):
            t = self._bottom_track(page, i)
            v = None
            if t is not None:
                try:
                    v = round(max(float(t.output_meter_left), float(t.output_meter_right)), 3)
                except Exception:
                    v = 0.0                        # e.g. a MIDI track without an instrument
            levels.append(v)
        quiet = not any(levels)
        if quiet and getattr(self, "_meters_quiet", False):
            return
        self._meters_quiet = quiet
        self._udp(json.dumps({"type": "meters", "levels": levels}))

    def _send_state(self):
        """Send the 8 columns of the current page (button colours, selected track) to the Scribble Monitor."""
        if not STATUS_MIRROR:
            return
        page = getattr(self, "_last_page", None)
        if page is None:
            page = START_PAGE_INDEX
        title, hexcol = page_info(page)
        try:
            state = {"type": "state", "page": page + 1, "page_title": title, "page_color": hexcol,
                     "pages": [list(page_info(p)) for p in range(NUM_PAGES)], "cols": [self._col_state(page, i) for i in range(NUM_TRACKS)],
                     "layer": self._layer.name if self._layer is not None else None,
                     "rlayer": ({"name": self._rlayer.name, "rgb": self._rgb(self._rlayer), "locked": self._rlatched}
                                if self._rlayer is not None and canon(page) == RETURN_PAGE else None),
                     "macros": self._macros_state(page),
                     "colmacros": self._col_macros(page) if canon(page) in (PERFORM_PAGE, MIX_PAGE) else None,
                     "tempo": round(float(self.song().tempo), 2),
                     "transport": self._transport(),
                     "rack_tap": self._rack_tap,                                   # play / record icons in the viewer
                     "rets_hidden": dict((k, v == "none") for k, v in self._ret_mode.items()),
                     "rets_mode": dict(self._ret_mode), "has_rets": bool(self._marked),
                     "focus": display_name(self._focus.name) if self._focus is not None else None,
                     "pulse": [GROUP_PULSE_REST, GROUP_PULSE_STEP] if GROUP_PULSE else None,
                     "faders": [self._fader_role(page, i) for i in range(NUM_TRACKS)]}       # for the viewer's synced-time graphics
            state["tracks"], state["returns"] = self._overview(page)
        except Exception as e:
            self._debug("can't build the viewer state: %r" % (e,))
            return
        data = json.dumps(state)
        if data == getattr(self, "_last_state", None):
            return                                     # nothing changed
        self._last_state = data
        self._udp(data)

    def _transport(self):
        """Live's play and record state for the viewer: play, rec (arrangement record), srec (session record)."""
        song = self.song()
        try:
            return {"play": bool(song.is_playing), "rec": bool(song.record_mode),
                    "srec": bool(getattr(song, "session_record", False))}
        except Exception:
            return None

    def _periodic_refresh(self):
        # Re-send the lights now and then, so the right colours are there after switching
        # banks on the controller or re-plugging it.
        self._update_leds()
        self.schedule_message(REFRESH_TICKS, self._periodic_refresh)

    # ------------------------------------------------------------------ auto-off
    # A device inside a rack whose Dry/Wet is on a macro is switched off when that macro turns it fully dry
    # (below AUTO_OFF_BELOW of 127) and on again when it comes back up - from the Alias 8, the mouse or
    # automation alike. Devices you switch off yourself stay off until their Dry/Wet moves.
    def _ao_unlisten(self):
        for subject, prop, cb in self._ao_listened:
            try:
                if getattr(subject, "%s_has_listener" % prop)(cb):
                    getattr(subject, "remove_%s_listener" % prop)(cb)
            except Exception:
                pass
        self._ao_listened = []

    def _ao_add(self, subject, prop, cb):
        try:
            getattr(subject, "add_%s_listener" % prop)(cb)
            self._ao_listened.append((subject, prop, cb))
        except Exception as e:
            self._debug("auto-off: can't listen to %s: %r" % (prop, e))

    @staticmethod
    def _ao_mix(dev):
        """The device's Dry/Wet parameter if a macro controls it, else None."""
        try:
            for p in list(dev.parameters)[1:]:
                n = "".join(ch for ch in p.name.lower() if ch.isalpha())
                if n in AUTO_OFF_NAMES and not getattr(p, "is_enabled", True):
                    return p
        except Exception:
            pass
        return None

    def _ao_rebuild(self):
        self._ao_unlisten()
        if not AUTO_OFF:
            return
        song = self.song()
        found = []

        def walk(rack, level):
            try:
                chains = list(rack.chains) + list(getattr(rack, "return_chains", []) or [])
            except Exception:
                chains = []
            for ch in chains:
                self._ao_add(ch, "devices", self._on_ao_structure)   # devices added to / removed from a rack
                for d in getattr(ch, "devices", []):
                    if getattr(d, "can_have_chains", False):
                        if level < 4:
                            walk(d, level + 1)
                        continue
                    p = self._ao_mix(d)
                    if p is not None:
                        found.append((d, p))
        for t in list(song.tracks) + list(song.return_tracks) + [song.master_track]:
            self._ao_add(t, "devices", self._on_ao_structure)
            for d in getattr(t, "devices", []):
                if getattr(d, "can_have_chains", False):
                    walk(d, 0)
        for d, p in found:
            self._ao_add(p, "value", lambda d=d, p=p: self._ao_queue(d, p, False))
            self._ao_queue(d, p, True)                               # already dry: switch it off now

    def _on_ao_structure(self):
        self.schedule_message(1, self._ao_rebuild)                   # can't change listeners inside a notification

    def _ao_queue(self, dev, param, only_off):
        self._ao_pending.append((dev, param, only_off))
        if not self._ao_scheduled:
            self._ao_scheduled = True
            self.schedule_message(1, self._ao_run)                   # can't change parameters inside a notification

    def _ao_run(self):
        self._ao_scheduled = False
        pending, self._ao_pending = self._ao_pending, []
        for dev, p, only_off in pending:
            try:
                on = dev.parameters[0]
                if not getattr(on, "is_enabled", True):
                    continue                                         # Device On is mapped: leave it alone
                span = p.max - p.min
                dry = ((p.value - p.min) / span if span else 0.0) * 127.0 < AUTO_OFF_BELOW
                if dry and on.value:
                    on.value = 0.0
                elif not dry and not only_off and not on.value:
                    on.value = 1.0
            except Exception:
                pass                                                 # device was deleted

    # ------------------------------------------------------------------ cleanup
    def disconnect(self):
        self._ao_unlisten()
        self._unlisten_all()
        self._song_listeners(False)
        if self._ctl_sock is not None:
            try:
                self._ctl_sock.close()
            except Exception:
                pass
            self._ctl_sock = None
        for page in range(NUM_PAGES):
            for b in self._btn_top[page] + self._btn_bottom[page]:
                b.send_value(OFF, True)
        sock = getattr(self, "_mirror_sock", None)
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass
            self._mirror_sock = None
        ControlSurface.disconnect(self)
