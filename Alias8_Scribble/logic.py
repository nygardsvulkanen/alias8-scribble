# Alias8_Scribble – program code (helper functions). The settings are in settings.py; you don't need this file.
# (No Live imports here, so it can be tested outside Live.)

try:
    from .settings import *         # noqa: F401,F403  (inside Live)
except ImportError:                 # (tests)
    from settings import *          # noqa: F401,F403

# Pages, counting from 0 (bank 1 = page 0 here), from PAGE_ORDER in settings.py. A page that isn't in
# PAGE_ORDER gets -1, so nothing ever matches it.
PAGE_NAMES = {"perform": "Perform", "track": "Track", "returns": "Returns", "master": "Master", "mix": "Mix"}
_order = [str(n).strip().lower() for n in PAGE_ORDER]
_page = lambda name: _order.index(name) if name in _order else -1
PERFORM_PAGE = _page("perform")
TRACK_RACK_PAGE = _page("track")
RETURN_PAGE = _page("returns")
MASTER_PAGE = _page("master")
MIX_PAGE = _page("mix")
# The page the controller and viewer start on (START_PAGE in settings.py, default "track"; if it isn't in
# PAGE_ORDER, the first page).
_start = _page(str(globals().get("START_PAGE", "track")).strip().lower())
START_PAGE_INDEX = _start if _start >= 0 else 0
# A page name can be used more than once in PAGE_ORDER (e.g. several Master pages). Every page then works
# like the first page with that name: canon(page) gives that first page.
_CANON = tuple(_page(n) for n in _order)


def canon(page):
    """The first page with the same name as `page` (pages with the same name work the same way)."""
    return _CANON[page] if page is not None and 0 <= page < len(_CANON) else page


def pages_like(page):
    """All pages with the same name as `page`."""
    c = canon(page)
    return [p for p in range(len(_CANON)) if _CANON[p] == c and c is not None and c >= 0]


JUMP_PAGES = tuple(p for p in range(len(_order)) if _order[p] in [str(n).lower() for n in (globals().get("DOUBLE_TAP_JUMP_PAGES") or ())])
PAGE_CHANNELS = tuple(range(len(_order)))            # page i = bank i+1 = MIDI channel i+1
PAGE_LEDS = tuple(PAGE_COLORS.get(n, OFF) for n in _order) if isinstance(PAGE_COLORS, dict) else tuple(PAGE_COLORS)
# the controller's colours as the Scribble Monitor shows them
LED_HEX = {OFF: str(globals().get("UNLIT_VIEWER_COLOR", "#9aa0a8")), RED: "#c8261e", GREEN: "#1e7f43", YELLOW: "#f2c12e", BLUE: "#1f5bd1",
           MAGENTA: "#b0268f", CYAN: "#0e8fa3", WHITE: "#d9dce1"}


def page_info(page):
    """(title, colour as #rrggbb) of a page (0-based) for the Scribble Monitor."""
    if page is None or not (0 <= page < len(_order)):
        return ("", "#9aa0a8")
    return (PAGE_NAMES.get(_order[page], _order[page].title()), LED_HEX.get(PAGE_LEDS[page], "#9aa0a8"))

_HUES = ((0.0, RED), (60.0, YELLOW), (120.0, GREEN), (180.0, CYAN), (240.0, BLUE), (300.0, MAGENTA), (360.0, RED))


def nearest_led_color(rgb):
    """Map an Ableton track colour (0xRRGGBB) to the closest of the Alias 8's 7 colours."""
    r = ((rgb >> 16) & 255) / 255.0
    g = ((rgb >> 8) & 255) / 255.0
    b = (rgb & 255) / 255.0
    mx, mn = max(r, g, b), min(r, g, b)
    if mx < 0.08:
        return OFF
    sat = (mx - mn) / mx if mx else 0.0
    if sat < 0.25:
        return WHITE                      # greys and near-whites
    d = mx - mn
    if mx == r:
        hue = 60.0 * (((g - b) / d) % 6)
    elif mx == g:
        hue = 60.0 * ((b - r) / d + 2)
    else:
        hue = 60.0 * ((r - g) / d + 4)
    # oranges lean to yellow only when they're really yellowish
    if 20.0 <= hue < 40.0:
        return RED if hue < 33.0 else YELLOW
    best = min(_HUES, key=lambda h: abs(h[0] - hue))
    return best[1]


def decode_relative(value, last=None):
    """Steps from one encoder message.

    Accepts the common relative formats (two's complement 1/127, or offset 64+/-n). If the encoder
    is still set to absolute (values 16-48 / 80-112 also appear), the change from the last value is used.
    """
    if value in (0, 64):
        return 0
    if 1 <= value <= 15:
        return value
    if 113 <= value <= 127:
        return value - 128
    if 49 <= value <= 79:
        return value - 64
    if last is None:
        return 0
    return max(-8, min(8, value - last))


class Jump(object):
    """No pickup: always follow the control."""

    def feed(self, current, pmin, pmax, value):
        return pmin + (float(pmax - pmin) or 1.0) * value / 127.0


class Pickup(object):
    """Pickup ("soft takeover") that holds on once caught.

    Waits until the physical control reaches (or crosses) the parameter's current value, then follows
    every movement, also fast ones. It lets go again only if the parameter is changed somewhere else
    (mouse, another controller, automation).
    """

    def __init__(self):
        self.last = None
        self.caught = False
        self.sent = None

    def feed(self, current, pmin, pmax, value):
        span = float(pmax - pmin) or 1.0
        target = pmin + span * value / 127.0
        pos = (current - pmin) / span * 127.0
        if self.caught and self.sent is not None and abs(current - self.sent) > span * 0.03:
            self.caught = False                    # changed elsewhere: pick up again
        if not self.caught:
            if abs(value - pos) <= 2 or (self.last is not None and (self.last - pos) * (value - pos) <= 0):
                self.caught = True
        self.last = value
        if self.caught:
            self.sent = target
            return target
        return None


def clamp_offset(offset, num_tracks, width=8):
    """Keep the first track of the 8-track window inside the set."""
    return max(0, min(offset, max(0, num_tracks - width)))


def top_led(page, muted, has_track, soloed=False):
    """Top button colour: blue while soloed, red while muted, otherwise the page colour."""
    page_color = PAGE_LEDS[page] if 0 <= page < len(PAGE_LEDS) else OFF
    if has_track and soloed:
        return SOLO_COLOR
    if has_track and muted:
        return RED
    return page_color


def bottom_led(page, color, armed=False, blink_off=False, arm_off=False):
    """Bottom button colour (the same on every page).
    Armed track: red, alternating with the track colour (or dark, if the track itself is red) while arm_off
    is True. Otherwise: the track colour; during the selected track's flash SELECT_BLINK_COLOR (white), or dark
    if the track itself has that colour."""
    if armed:
        if not arm_off:
            return ARM_COLOR
        return OFF if color == ARM_COLOR else color
    if blink_off:
        flash = globals().get("SELECT_BLINK_COLOR", OFF)
        return OFF if color == flash else flash
    return color


def blink_phase_off(now, on=None, off=None):
    """True during the flash (the "off" part) of the selected-track blink."""
    on = SELECT_BLINK_ON if on is None else on
    off = SELECT_BLINK_OFF if off is None else off
    if off <= 0:
        return False
    if on <= 0:
        return True
    return (now % (on + off)) >= on


def is_midi_rack(d):
    """True for a MIDI Effect Rack (Live device type 4 = MIDI effect)."""
    try:
        if getattr(d, "class_name", "") == "MidiEffectGroupDevice":
            return True
        return int(getattr(d, "type", 0)) == 4
    except (TypeError, ValueError):
        return False


def skip_rack(rack):
    """A rack named with RACK_SKIP_PREFIX ("-Utility Rack") is left out: never shown or switched to."""
    prefix = globals().get("RACK_SKIP_PREFIX", "-")
    return bool(prefix) and (getattr(rack, "name", "") or "").lstrip().startswith(prefix)


def first_rack(devices, skip_midi=None):
    """The first rack (instrument, drum or audio effect rack) on a track, or None.
    MIDI Effect Racks are passed over when SKIP_MIDI_RACKS is on, so the next rack is used; so are racks named
    with RACK_SKIP_PREFIX."""
    if skip_midi is None:
        skip_midi = SKIP_MIDI_RACKS
    for d in devices:
        try:
            if d.can_have_chains and not (skip_midi and is_midi_rack(d)) and not skip_rack(d):
                return d
        except AttributeError:
            pass
    return None


def macro_mapped(rack, n):
    """True if macro n (1-16) of a rack has something mapped to it. Uses Live's macros_mapped (Live 11+);
    if Live doesn't tell, every macro counts as mapped."""
    if not EMPTY_MACROS_OFF:
        return True
    try:
        mapped = list(rack.macros_mapped)
    except Exception:
        return True
    return bool(mapped[n - 1]) if 0 < n <= len(mapped) else True


def return_name(name):
    """A return's own name: Live puts the return letter in front ("A-#Shimmer"), this takes it off."""
    name = name or ""
    i = name.find("-")
    if 0 < i <= 2 and name[:i].isalpha() and name[:i].isupper():
        return name[i + 1:]
    return name


def pick_returns(names, col_prefix=None, send_prefix=None):
    """Which return tracks the controller uses, by position in Live's return list.
    Returns (columns, marked, sends): columns = the "!" returns, marked = the "!" and "#" returns,
    sends = where Send A, B, C ... go (the marked returns, or all returns when none is marked)."""
    cp = COLUMN_PREFIX if col_prefix is None else col_prefix
    sp = SEND_PREFIX if send_prefix is None else send_prefix
    names = [return_name(n) for n in names]
    columns = [i for i, n in enumerate(names) if cp and (n or "").startswith(cp)]
    marked = [i for i, n in enumerate(names) if (cp and (n or "").startswith(cp)) or (sp and (n or "").startswith(sp))]
    return columns, marked, (marked if marked else list(range(len(names))))


def skip_track(name, prefix=None):
    """True for tracks the controller leaves out (name starts with TRACK_SKIP_PREFIX)."""
    prefix = TRACK_SKIP_PREFIX if prefix is None else prefix
    return bool(prefix) and (name or "").startswith(prefix)


def pickup_hint(current, pmin, pmax, value):
    """'up' or 'down': which way to move a control that is waiting for pickup."""
    span = float(pmax - pmin) or 1.0
    pos = (current - pmin) / span * 127.0
    return "up" if value < pos else "down"


# ---------------------------------------------------------------- return columns: "all" / "!" / "none"
RET_MODES = ("all", "!", "none")


def start_ret_modes(hide=None, start=None):
    """The return-column state each of the Perform and Track pages starts with."""
    hide = globals().get("HIDE_RETURN_COLUMNS", ()) if hide is None else hide
    start = globals().get("RETURN_COLUMNS_START", None) if start is None else start
    hide = ("perform", "track") if hide is True else (() if not hide else tuple(str(n).lower() for n in hide))
    modes = {"perform": "!", "track": "all"}
    if isinstance(start, dict):
        for k, v in start.items():
            if str(k).lower() in modes and str(v).lower() in RET_MODES:
                modes[str(k).lower()] = str(v).lower()
    for k in modes:
        if k in hide:
            modes[k] = "none"
    return modes


def ret_positions(mode, columns, marked):
    """Which returns (positions in Live's list) get columns: "all" = the marked ("!" and "#"), "!" = the "!" ones."""
    if mode == "none":
        return []
    return list(columns) if mode == "!" else list(marked)


def next_ret_mode(mode, columns, marked):
    """The next state after `mode` that shows something different (all -> ! -> none -> all)."""
    cur = ret_positions(mode, columns, marked)
    i = RET_MODES.index(mode) if mode in RET_MODES else 0
    for step in range(1, len(RET_MODES)):
        m = RET_MODES[(i + step) % len(RET_MODES)]
        if ret_positions(m, columns, marked) != cur:
            return m
    return mode


# ---------------------------------------------------------------- groups: pulse and focus
def is_focus_name(name, suffix=None):
    """A focus group's name ends with FOCUS_SUFFIX ("Drums*")."""
    suffix = globals().get("FOCUS_SUFFIX", "*") if suffix is None else suffix
    return bool(suffix) and (name or "").rstrip().endswith(suffix)


def display_name(name, suffix=None):
    """The name without the focus mark."""
    suffix = globals().get("FOCUS_SUFFIX", "*") if suffix is None else suffix
    n = (name or "").rstrip()
    return n[:-len(suffix)].rstrip() if suffix and n.endswith(suffix) else (name or "")


def pulse_step(now, count, rest=None, step=None):
    """Group pulse: -1 while the group shows its own colour, else which of its `count` tracks to show."""
    rest = globals().get("GROUP_PULSE_REST", 1.5) if rest is None else rest
    step = globals().get("GROUP_PULSE_STEP", 0.2) if step is None else step
    if count <= 0 or step <= 0:
        return -1
    t = now % (rest + step * count)
    return -1 if t < rest else min(count - 1, int((t - rest) / step + 1e-6))


def pulse_led(base, kid_leds, k):
    """The group button's light at pulse step k: the track's colour, or dark if it's the same as the one before."""
    if k < 0 or k >= len(kid_leds):
        return base
    prev = base if k == 0 else kid_leds[k - 1]
    return OFF if kid_leds[k] == prev else kid_leds[k]


# ---------------------------------------------------------------- Perform page: macros picked with * / **
def star_level(name):
    """1 for a macro name with "*" (Perform top knob), 2 with "**" (second knob), 0 without."""
    run = best = 0
    for ch in (name or ""):
        run = run + 1 if ch == "*" else 0
        best = max(best, run)
    return min(best, 2)


def strip_stars(name):
    """The macro name without its * / ** mark."""
    return " ".join((name or "").replace("*", " ").split())


def cycle_index(now, durations):
    """Which item of a repeating sequence shows at time `now` (each item shown for its duration in seconds)."""
    total = float(sum(d for d in durations if d > 0))
    if total <= 0:
        return 0
    t = now % total
    for k, d in enumerate(durations):
        if d <= 0:
            continue
        if t < d - 1e-6:
            return k
        t -= d
    return len(durations) - 1


def group_sequence(base, kid_leds, include_group, rest, step):
    """A group button's light sequence: (lights, seconds each). The group's own colour first (for `rest` seconds,
    or one `step` if rest is 0) when include_group, then each track for `step` seconds. A light the same as the one
    before it (around the loop) shows dark, so every step is visible."""
    lights, durs = [], []
    if include_group:
        lights.append(base)
        durs.append(rest if rest > 0 else step)
    for c in kid_leds:
        lights.append(c)
        durs.append(step)
    if len(lights) > 1:
        lights = [OFF if lights[k] == lights[k - 1] else lights[k] for k in range(len(lights))]
    return lights, durs


def all_racks(devices, skip_midi=None, nested=None, depth=None):
    """Every rack on a track, in order (instrument, drum and audio effect racks; MIDI Effect Racks are passed
    over when SKIP_MIDI_RACKS is on). The knobs can be switched between them. See rack_list."""
    return [r for r, _path in rack_list(devices, skip_midi, nested, depth)]


def _mapped_any(rack):
    try:
        return any(bool(m) for m in rack.macros_mapped)
    except Exception:
        return True                                  # Live doesn't tell: count it


def is_detail_rack(rack):
    """A rack named with DETAIL_RACK_PREFIX ("+Bass Tone"): merged with the other detail racks beside it."""
    prefix = globals().get("DETAIL_RACK_PREFIX", "+")
    return bool(prefix) and (getattr(rack, "name", "") or "").lstrip().startswith(prefix)


class MergedRack(object):
    """Detail racks ("+Name") inside the same rack, shown as one rack page: macro n comes from the first member
    whose macro n is mapped and free (not locked by the outer rack's macro). Works like a rack for the knobs."""
    can_have_chains = True
    can_have_drum_pads = False
    class_name = "AudioEffectGroupDevice"
    is_merged = True

    def __init__(self, first, name):
        self.members = [first]
        self.name = name
        self._params = None                          # worked out once: the object lives as long as the rack list
        self._mapped = None                          # cache (about a second), and asking Live is slow

    @property
    def type(self):
        return getattr(self.members[0], "type", 2)

    @property
    def chains(self):
        return []

    def _build(self):
        mem = []
        for m in self.members:
            try:
                mem.append((list(m.parameters), list(m.macros_mapped)))
            except Exception:
                pass
        base = mem[0][0] if mem else []
        params, mapped = [base[0] if base else None], []
        for n in range(1, 17):
            pick = None
            for ps, mp in mem:
                if n < len(ps) and n - 1 < len(mp) and mp[n - 1] and getattr(ps[n], "is_enabled", True):
                    pick = ps[n]
                    break
            params.append(pick if pick is not None else (base[n] if n < len(base) else None))
            mapped.append(pick is not None)
        self._params, self._mapped = params, mapped

    @property
    def parameters(self):
        if self._params is None:
            self._build()
        return self._params

    @property
    def macros_mapped(self):
        if self._mapped is None:
            self._build()
        return self._mapped


def rack_list(devices, skip_midi=None, nested=None, depth=None, show_midi=None):
    """[(rack, (names of the racks around it))] in order, outer before inner. With NESTED_RACKS, racks inside a
    rack's chains are included too (up to NESTED_RACK_DEPTH levels), except racks with no macro mapped. Inside a
    Drum Rack: the racks in its selected pad, all pads or none (DRUM_PAD_RACKS); the pad's name is in the path."""
    if skip_midi is None:
        skip_midi = SKIP_MIDI_RACKS
    if show_midi is None:
        show_midi = globals().get("SHOW_MIDI_RACKS", True)
    if show_midi:
        skip_midi = False                            # MIDI Effect Racks are in the list too (the knobs don't start on one)
    if nested is None:
        nested = globals().get("NESTED_RACKS", True)
    if depth is None:
        depth = int(globals().get("NESTED_RACK_DEPTH", 2) or 0)
    out = []

    def walk(devs, path, level):
        for d in devs:
            try:
                if not d.can_have_chains or (skip_midi and is_midi_rack(d)):
                    continue
            except AttributeError:
                continue
            if (level == 0 or _mapped_any(d)) and not skip_rack(d):   # ("-Name": hidden, but its inner racks count)
                if level > 0 and is_detail_rack(d):  # "+Name": one page with the other detail racks beside it
                    for r, p in out:
                        if getattr(r, "is_merged", False) and p == path:
                            r.members.append(d)
                            break
                    else:
                        out.append((MergedRack(d, globals().get("DETAIL_RACK_NAME", "Detail") or "Detail"), path))
                else:
                    out.append((d, path))
            if not nested or level >= depth or len(out) >= 16:
                continue
            drum = getattr(d, "can_have_drum_pads", False) or getattr(d, "class_name", "") == "DrumGroupDevice"
            if drum:                                 # a Drum Rack: the racks in its pads (DRUM_PAD_RACKS)
                mode = str(globals().get("DRUM_PAD_RACKS", "selected")).lower()
                chains = []
                if mode == "all":
                    try:
                        chains = list(d.chains)
                    except Exception:
                        chains = []
                elif mode == "selected":            # only the pad selected in Live's Drum Rack
                    try:
                        pad = d.view.selected_drum_pad
                        chains = list(pad.chains) if pad is not None else []
                    except Exception:
                        chains = []
            else:
                try:
                    chains = list(d.chains)
                except Exception:
                    chains = []
            for ch in chains:
                try:
                    pad = (getattr(ch, "name", "") or "Pad") if drum else None
                    if skip_rack(d):                 # (a hidden rack isn't in the path)
                        inner = path + ((pad,) if pad else ())
                    else:                            # a pad counts as one level with its Drum Rack: "Kit › Kick"
                        here = getattr(d, "name", "")
                        inner = path + ((here + " \u203a " + pad,) if pad else (here,))
                    walk(list(ch.devices), inner, level + 1)
                except Exception:
                    pass

    walk(list(devices), (), 0)
    return out


def page_type(rack, path):
    """What kind of rack page the knobs show, for the viewer's look: "detail" (merged "+" racks, or any rack inside
    a rack), "dynamics" (PAGE_DYNAMICS_WORD in its name), "mix" (PAGE_MIX_WORD as a word in its name) or "perform" (the outer rack)."""
    name = clean_rack_name(getattr(rack, "name", ""))
    mix = str(globals().get("PAGE_MIX_WORD", "mix") or "").strip().lower()
    if mix and mix in name.split():
        return "mix"
    word = str(globals().get("PAGE_DYNAMICS_WORD", "dynamics") or "").strip().lower()
    if word and word in name:
        return "dynamics"
    if getattr(rack, "is_merged", False) or path:
        return "detail"
    return "perform"


def page_style():
    """The viewer's page looks and standard group colours from settings.py (section 13)."""
    g = globals()
    return {"detail_soften": float(g.get("PAGE_DETAIL_SOFTEN", 0.55)), "detail_frame": g.get("PAGE_DETAIL_FRAME", "#cfd3da"),
            "dyn_colour": g.get("PAGE_DYNAMICS_COLOUR", "#4E8A3A"), "dyn_frame": g.get("PAGE_DYNAMICS_FRAME", "#f2c12e"),
            "mix_frame": g.get("PAGE_MIX_FRAME", "#e8eaee"),
            "qcolours": dict(g.get("QUADRANT_COLOURS") or {}),
            "ceq": {"words": [str(w) for w in (g.get("COLOUR_EQ_WORDS") or ())],
                    "map": dict((str(k), str(v)) for k, v in (g.get("COLOUR_EQ") or {}).items()),
                    "range": float(g.get("COLOUR_EQ_RANGE", 15))}}


# ---------------------------------------------------------------- knob group names for the viewer
_QN_DEFAULT = {"instrument": ("Tone", "Dynamics", "Character", "Space"),
               "drum": ("Tone", "Dynamics", "Character", "Space"),
               "effect": ("Tone", "Dynamics", "Character", "Space"),
               "bus": ("Tone", "Glue", "Character", "Space"),
               "return": ("Space", "Colour", "Sidechain", "Output"),
               "master": ("Filter", "Glue", "Drive", "Output"),
               "midi": ("Notes", "Rhythm", "Pitch", "Expression")}
_GR_DEFAULT = {"instrument": 2, "drum": 2, "effect": 2, "bus": 2, "return": 3, "master": 2, "midi": 0}


def quadrant_names(kind):
    """The 4 knob group names for a kind of rack (QUADRANT_NAMES in settings.py, else the defaults)."""
    names = (globals().get("QUADRANT_NAMES") or {}).get(kind)
    default = _QN_DEFAULT.get(kind, _QN_DEFAULT["instrument"])
    try:
        names = [str(n) for n in names][:4]
    except TypeError:
        names = []
    return names + list(default[len(names):])


def gr_quadrant(kind):
    """Which knob group (1-4, 0 = none) has the compressor for a kind of rack (GR_QUADRANT in settings.py)."""
    try:
        q = int((globals().get("GR_QUADRANT") or {}).get(kind, _GR_DEFAULT.get(kind, 2)))
    except (TypeError, ValueError):
        q = _GR_DEFAULT.get(kind, 2)
    return q if 0 <= q <= 4 else 0


def rack_kind(rack, owner_is_group=False, is_return=False, is_master=False):
    """What kind of rack the knobs show: master, return, drum, instrument, bus (effect rack on a group) or effect."""
    if is_master:
        return "master"
    if is_return:
        return "return"
    if is_midi_rack(rack):
        return "midi"
    cls = getattr(rack, "class_name", "") or ""
    if cls == "DrumGroupDevice":
        return "drum"
    try:
        typ = int(getattr(rack, "type", 0))
    except (TypeError, ValueError):
        typ = 0
    if cls == "InstrumentGroupDevice" or typ == 1:
        return "instrument"
    return "bus" if owner_is_group else "effect"


# ---------------------------------------------------------------- knob group names in the rack's own name
def rack_name_tag(name):
    """Split a rack name like "Bass FX {Filter/Envelope/Source/Modulation}" into the name without the tag and the
    4 group names in it (None for an empty slot or no tag). A name ending in "*" (e.g. "Dyn*") marks the group with
    the compressor (the gain reduction meter). Returns (clean name, [4 names or None] or None, gr group 1-4 or None)."""
    name = name or ""
    a, b = name.find("{"), name.find("}")
    if a < 0 or b < a:
        return name, None, None
    clean = " ".join((name[:a] + " " + name[b + 1:]).split())
    parts = [p.strip() for p in name[a + 1:b].replace("|", "/").split("/")][:4]
    parts += [""] * (4 - len(parts))
    gr = None
    names = []
    for k, p in enumerate(parts):
        if p.endswith("*"):
            p = p.rstrip("*").strip()
            if gr is None:
                gr = k + 1
        names.append(p or None)
    return clean, names, gr


def chain_tag(rack):
    """The knob group names from a chain of the rack named like "{Filter/Envelope/Source/Modulation}" (an empty,
    muted chain). Returns (names, gr, chain) or (None, None, None)."""
    try:
        chains = list(rack.chains)
    except Exception:
        return None, None, None
    for ch in chains:
        name = getattr(ch, "name", "") or ""
        if "{" in name and "}" in name:
            _clean, names, gr = rack_name_tag(name)
            if names:
                return names, gr, ch
    return None, None, None


def chain_is_safe(chain):
    """True if the tag chain can't change the sound: muted (or empty in an instrument / MIDI rack) and no devices."""
    try:
        devs = list(chain.devices)
    except Exception:
        devs = []
    try:
        muted = bool(chain.mute)
    except Exception:
        muted = True                                 # Live doesn't tell: don't nag
    return muted and not devs


# ---------------------------------------------------------------- racks found by name
def clean_rack_name(name):
    """A rack name for matching: without its {...} tag, a leading RACK_SKIP_PREFIX and "Alias8"; lower case."""
    n = rack_name_tag(name or "")[0]
    for prefix in (globals().get("RACK_SKIP_PREFIX", "-"), globals().get("DETAIL_RACK_PREFIX", "+")):
        if prefix and n.lstrip().startswith(prefix):
            n = n.lstrip()[len(prefix):]
    words = [w for w in n.replace("Alias 8", "Alias8").split() if w.lower() != "alias8"]
    return " ".join(words).strip().lower()


def rack_layout(name):
    """The RACK_LAYOUTS entry for a rack with this name (e.g. "Dynamics"), or None."""
    layouts = globals().get("RACK_LAYOUTS") or {}
    n = clean_rack_name(name)
    for key, val in layouts.items():
        if isinstance(val, dict) and n == str(key).strip().lower():
            return val
    return None


def find_named_rack(devices, name, depth=3):
    """The first rack (also inside racks, hidden "-" ones too) whose name is `name` (see clean_rack_name)."""
    want = str(name or "").strip().lower()
    if not want:
        return None

    def walk(devs, level):
        for d in devs:
            try:
                if not d.can_have_chains:
                    continue
            except AttributeError:
                continue
            if clean_rack_name(getattr(d, "name", "")) == want:
                return d
            if level >= depth or getattr(d, "can_have_drum_pads", False):
                continue
            try:
                chains = list(d.chains)
            except Exception:
                chains = []
            for ch in chains:
                try:
                    hit = walk(list(ch.devices), level + 1)
                except Exception:
                    hit = None
                if hit is not None:
                    return hit
        return None

    return walk(list(devices), 0)


# ---------- synth pictures (section 14): which synth and which role the selected track is ----------
import re as _re

_SYNTHS = globals().get("SYNTHS") or {}
_ROLES = globals().get("ROLES") or {}
SYNTH_ART = globals().get("SYNTH_ART", True)
SYNTH_SOURCES = tuple(globals().get("SYNTH_SOURCES") or ("device", "routing", "track"))
ROLE_SOURCES = tuple(globals().get("ROLE_SOURCES") or ("track", "rack", "device"))


def _norm_word(w):
    return _re.sub(r"[^0-9a-z]", "", str(w or "").lower())


def name_words(name):
    """The words of a name for matching -> {word: position}: every word, and every run of 2-3 neighbouring words
    joined together, so "SH-4d" gives "sh", "4d" and "sh4d", and "Model:Cycles" gives "modelcycles". A plural "s"
    is dropped as well ("pads" = "pad")."""
    toks = [t for t in _re.split(r"[^0-9a-z]+", str(name or "").lower()) if t]
    out = {}
    for i in range(len(toks)):
        for j in range(i + 1, min(len(toks), i + 3) + 1):
            w = "".join(toks[i:j])
            for v in ((w, w[:-1]) if len(w) > 3 and w.endswith("s") else (w,)):
                if v not in out:
                    out[v] = i
    return out


def match_name(name, table):
    """The key of `table` ({key: words} or {key: {"match": words}}) whose word comes first in `name`, or None."""
    words = name_words(name)
    if not words:
        return None
    best, best_pos = None, None
    for key, kw in table.items():
        if isinstance(kw, dict):
            kw = kw.get("match") or ()
        if isinstance(kw, str):
            kw = (kw,)
        for w in kw:
            n = _norm_word(w)
            for v in ((n, n[:-1]) if len(n) > 3 and n.endswith("s") else (n,)):
                if v and v in words and (best_pos is None or words[v] < best_pos):
                    best, best_pos = key, words[v]
    return best


def _is_external(d):
    cn = str(getattr(d, "class_name", "") or "")
    return cn in ("ProxyInstrumentDevice",) or "External" in cn


def walk_devices(devices, depth=2):
    """Every device, also inside racks (chains, down to `depth` racks deep), outer before inner."""
    out = []
    for d in list(devices or ()):
        out.append(d)
        if depth > 0 and getattr(d, "can_have_chains", False):
            for ch in list(getattr(d, "chains", ()) or ()):
                out.extend(walk_devices(getattr(ch, "devices", ()), depth - 1))
    return out


def _routing_names(track):
    names = []
    for prop in ("output_routing_type", "output_routing_channel", "input_routing_type", "input_routing_channel"):
        try:
            r = getattr(track, prop, None)
            n = getattr(r, "display_name", None) if r is not None else None
        except Exception:
            n = None
        if n:
            names.append(str(n))
    return names


def synth_of(track, sources=None, synths=None):
    """(key, synth entry) of the synth the track plays (SYNTHS), or (None, None)."""
    synths = _SYNTHS if synths is None else synths
    if track is None or not synths:
        return None, None
    for src in (sources or SYNTH_SOURCES):
        if src == "device":
            devs = walk_devices(getattr(track, "devices", ()))
            names = [d.name for d in devs if _is_external(d)] + [d.name for d in devs if not _is_external(d)]
        elif src == "routing":
            names = _routing_names(track)
        elif src == "track":
            names = [display_name(getattr(track, "name", ""))]
        else:
            names = []
        for n in names:
            k = match_name(n, synths)
            if k:
                return k, synths[k]
    return None, None


def role_of(track, sources=None, roles=None):
    """The track's role (a key of ROLES: lead, bass, arp ...) or None."""
    roles = _ROLES if roles is None else roles
    if track is None or not roles:
        return None
    devs = None
    for src in (sources or ROLE_SOURCES):
        if src == "track":
            names = [display_name(getattr(track, "name", ""))]
        elif src in ("rack", "device"):
            devs = devs if devs is not None else walk_devices(getattr(track, "devices", ()))
            racks = [d for d in devs if getattr(d, "can_have_chains", False)]
            names = [clean_rack_name(d.name) for d in racks] if src == "rack" else \
                    [d.name for d in devs if not getattr(d, "can_have_chains", False)]
        else:
            names = []
        for n in names:
            k = match_name(n, roles)
            if k:
                return k
    return None


def is_bus(track):
    """True if a word of BUS_PICTURE["match"] is in the track's name or one of its racks' names."""
    bp = globals().get("BUS_PICTURE")
    if not isinstance(bp, dict) or not bp.get("match"):
        return False
    table = {"bus": bp.get("match")}
    names = [display_name(getattr(track, "name", ""))] + [clean_rack_name(d.name) for d in walk_devices(getattr(track, "devices", ()))
                                                            if getattr(d, "can_have_chains", False)]
    return any(match_name(n, table) for n in names)


_NATIVE_INSTRUMENTS = ("InstrumentVector", "Operator", "OriginalSimpler", "MultiSampler", "UltraAnalog", "Collision",
                       "LoungeLizard", "StringStudio", "InstrumentImpulse", "Drift", "InstrumentMeld", "DrumCell",
                       "MxDeviceInstrument", "Sampler", "Simpler", "Wavetable", "Analog", "Meld", "Roar")
_NOT_NATIVE = ("ProxyInstrumentDevice", "PluginDevice", "AuPluginDevice", "InstrumentGroupDevice", "DrumGroupDevice")


def is_audio_track(track):
    """True for an audio track (no MIDI input, not a group track)."""
    try:
        return (not getattr(track, "has_midi_input", True)) and not getattr(track, "is_foldable", False)
    except Exception:
        return False


def has_external_instrument(track):
    """True if the track has an External Instrument (also inside racks)."""
    return any(_is_external(d) for d in walk_devices(getattr(track, "devices", ()), 3))


def has_ableton_instrument(track):
    """True if the track plays one of Live's own instruments (also inside racks); plug-ins and External
    Instruments don't count."""
    for d in walk_devices(getattr(track, "devices", ()), 3):
        cn = str(getattr(d, "class_name", "") or "")
        if cn in _NOT_NATIVE or "Plugin" in cn:
            continue
        if cn in _NATIVE_INSTRUMENTS:
            return True
        try:
            if int(getattr(d, "type", 0)) == 1:          # Live.Device.DeviceType.instrument
                return True
        except Exception:
            pass
    return False


_CH = _re.compile(r"^\s*ch(?:annel)?\.?\s*(\d{1,2})\s*$", _re.I)


def _channel_number(routing_channel):
    try:
        m = _CH.match(str(getattr(routing_channel, "display_name", "") or ""))
    except Exception:
        return None
    return int(m.group(1)) if m else None


def midi_channel(track):
    """The track's MIDI channel (1-16), in the order of MIDI_CHANNEL_FROM: "external" = its External Instrument's
    MIDI output (if Live shows it to scripts), "out" = the track's MIDI To channel, "in" = its MIDI From channel
    ("Ch. 4"); None if none of them is a single channel."""
    if track is None or not globals().get("SHOW_MIDI_CHANNEL", True):
        return None
    for src in tuple(globals().get("MIDI_CHANNEL_FROM") or ("external", "out", "in")):
        n = None
        try:
            if src == "external":
                for d in walk_devices(getattr(track, "devices", ())):
                    if _is_external(d):
                        for io in list(getattr(d, "midi_outputs", ()) or ()):
                            n = n or _channel_number(getattr(io, "routing_channel", None))
            elif src == "out":
                n = _channel_number(getattr(track, "output_routing_channel", None))
            elif src == "in":
                n = _channel_number(getattr(track, "input_routing_channel", None))
        except Exception:
            n = None
        if n:
            return n
    return None


def voice_state(track):
    """For the viewer: {"synth": key, "synth_name", "image", "role"} of a track, or None if nothing is found."""
    if not SYNTH_ART or track is None:
        return None
    try:
        key, entry = synth_of(track)
        role = role_of(track)
        if is_bus(track):
            key, entry = "bus", globals().get("BUS_PICTURE")
        elif isinstance(globals().get("AUDIO_PICTURE"), dict) and is_audio_track(track):
            key, entry = "audio", globals().get("AUDIO_PICTURE")
        elif not key and isinstance(globals().get("EXTERNAL_PICTURE"), dict) and has_external_instrument(track):
            key, entry = "external", globals().get("EXTERNAL_PICTURE")
        elif not key and isinstance(globals().get("ABLETON_PICTURE"), dict) and has_ableton_instrument(track):
            key, entry = "ableton", globals().get("ABLETON_PICTURE")
    except Exception:
        return None
    if not key and not role:
        return None
    entry = entry or {}
    return {"synth": key, "synth_name": entry.get("name") or key, "image": entry.get("image"), "role": role,
            "accent": entry.get("accent")}


def return_voice():
    """For the viewer: the picture for return tracks (RETURN_PICTURE), or None."""
    rp = globals().get("RETURN_PICTURE")
    if not SYNTH_ART or not isinstance(rp, dict) or not rp.get("image"):
        return None
    return {"synth": "return", "synth_name": rp.get("name") or "Return track", "image": rp.get("image"),
            "role": None, "accent": rp.get("accent")}
