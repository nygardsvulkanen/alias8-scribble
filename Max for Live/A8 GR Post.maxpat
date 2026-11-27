{
 "patcher": {
  "fileversion": 1,
  "appversion": {
   "major": 9,
   "minor": 0,
   "revision": 0,
   "architecture": "x64",
   "modernui": 1
  },
  "classnamespace": "box",
  "rect": [
   80,
   80,
   760,
   480
  ],
  "openinpresentation": 1,
  "default_fontsize": 10.0,
  "default_fontface": 0,
  "default_fontname": "Arial Bold",
  "gridonopen": 1,
  "gridsize": [
   8.0,
   8.0
  ],
  "gridsnaponopen": 1,
  "objectsnaponopen": 1,
  "statusbarvisible": 2,
  "toolbarvisible": 1,
  "boxanimatetime": 500,
  "enablehscroll": 1,
  "enablevscroll": 1,
  "devicewidth": 150.0,
  "description": "A8 GR Post: put right after the compressor (pair with A8 GR Pre). Sends the gain reduction to the Scribble Monitor.",
  "digest": "",
  "tags": "",
  "style": "",
  "subpatcher_template": "",
  "assistshowspatchername": 0,
  "boxes": [
   {
    "box": {
     "id": "obj-1",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 3,
     "patching_rect": [
      20,
      20,
      90,
      22
     ],
     "outlettype": [
      "bang",
      "int",
      "int"
     ],
     "text": "live.thisdevice"
    }
   },
   {
    "box": {
     "id": "obj-2",
     "maxclass": "v8.codebox",
     "numinlets": 1,
     "numoutlets": 3,
     "patching_rect": [
      240,
      250,
      460,
      260
     ],
     "outlettype": [
      "",
      "",
      ""
     ],
     "code": "// A8 GR Post - sits right AFTER the compressor. Measures the level here and compares it with the level\n// A8 GR Pre (right BEFORE the compressor) had at the same moment (Pre keeps its recent readings with their\n// times in the shared dictionary \"a8gr_levels\"). Reports the gain reduction in dB to the Alias 8 status\n// viewer (OSC \"/a8/gr <track name> <dB>\" to 127.0.0.1:9877).\n// Make-up / output gain is found automatically: a high (95th percentile) after/before difference of the\n// last 30 seconds counts as \"no compression\" (between hits the compressor lets go).\ninlets = 1;\noutlets = 3;   // 0: OSC message to udpsend, 1: dB for the device's display, 2: \"Pre found\" light (1/0)\n\nvar track = \"\", key = \"\", resolvedAt = 0, watcher = null, d = null;\nvar diffs = [], last = 99, lastSent = 0, foundShown = -1;\n\nfunction bang() { resolve(); }\n\nfunction idOf(api, prop) {\n\tvar v = api.get(prop);\n\treturn (v && v.length >= 2) ? \"id \" + v[1] : null;\n}\n\nfunction resolve() {\n\tresolvedAt = Date.now();\n\ttry {\n\t\tvar dev = new LiveAPI(\"this_device\");\n\t\tvar parentPath = idOf(dev, \"canonical_parent\");\n\t\tif (!parentPath) return;\n\t\tvar parent = new LiveAPI(parentPath);\n\t\tkey = \"a8gr_\" + parent.id;                         // the chain or track both probes sit in\n\t\tvar o = parent;\n\t\tfor (var i = 0; i < 8 && o && o.type !== \"Track\"; i++) {\n\t\t\tvar p = idOf(o, \"canonical_parent\");\n\t\t\to = p ? new LiveAPI(p) : null;\n\t\t}\n\t\tif (o && o.type === \"Track\") {\n\t\t\ttrack = String(o.get(\"name\").join(\" \"));\n\t\t\tif (!watcher || watcher.id !== o.id) {\n\t\t\t\twatcher = new LiveAPI(function (args) {\n\t\t\t\t\tif (args && args[0] === \"name\") track = args.slice(1).join(\" \");\n\t\t\t\t}, \"id \" + o.id);\n\t\t\t\twatcher.property = \"name\";\n\t\t\t}\n\t\t}\n\t} catch (e) {\n\t\tpost(\"A8 GR Post: \" + e + \"\\n\");\n\t}\n}\n\n// Pre's level at time t, from its recent readings [t0, level0, t1, level1, ...] (straight line in between)\nfunction preAt(h, t) {\n\tif (!h || h.length < 4) return 0;\n\tvar n = h.length;\n\tif (t - h[n - 2] > 300) return 0;                         // Pre stopped sending (removed, turned off)\n\tif (t >= h[n - 2]) return h[n - 1];\n\tfor (var i = n - 4; i >= 0; i -= 2) {\n\t\tif (h[i] <= t) {\n\t\t\tvar f = (t - h[i]) / Math.max(1, h[i + 2] - h[i]);\n\t\t\treturn h[i + 1] + (h[i + 3] - h[i + 1]) * f;\n\t\t}\n\t}\n\treturn h[1];\n}\n\n// the level here (RMS, linear), about 15 times a second\nfunction msg_float(post2) {\n\tvar now = Date.now();\n\tif (now - resolvedAt > 3000) resolve();                   // moved, renamed track ... check now and then\n\tif (!d) d = new Dict(\"a8gr_levels\");\n\tvar pre = key ? preAt(d.get(key), now) : 0;\n\tvar found = pre > 0.0003 ? 1 : 0;\n\tif (found !== foundShown) { foundShown = found; outlet(2, found); }\n\tvar gr = 0;\n\tif (found && post2 > 0) {                                 // above about -70 dB\n\t\tvar diff = 20 * Math.log(post2 / pre) / Math.LN10;\n\t\tdiffs.push(diff);\n\t\tif (diffs.length > 450) diffs.shift();                 // 30 seconds of readings\n\t\tvar sorted = diffs.slice().sort(function (a, b) { return a - b; });\n\t\tvar ref = sorted[Math.floor((sorted.length - 1) * 0.95)];\n\t\tgr = Math.min(0, diff - ref);\n\t\tif (gr > -0.3) gr = 0;                                // ignore the last bit of measuring noise\n\t}\n\tgr = Math.round(gr * 10) / 10;\n\toutlet(1, gr);\n\tif (!track) return;\n\tif (Math.abs(gr - last) >= 0.1 || now - lastSent > 1000) {\n\t\tlast = gr; lastSent = now;\n\t\toutlet(0, \"/a8/gr\", track, gr);\n\t}\n}\n",
     "filename": "none",
     "fontface": 0,
     "fontname": "<Monospaced>",
     "fontsize": 11.0
    }
   },
   {
    "box": {
     "id": "obj-3",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 2,
     "patching_rect": [
      20,
      60,
      60,
      22
     ],
     "outlettype": [
      "signal",
      "signal"
     ],
     "text": "plugin~"
    }
   },
   {
    "box": {
     "id": "obj-4",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 0,
     "patching_rect": [
      20,
      420,
      60,
      22
     ],
     "text": "plugout~"
    }
   },
   {
    "box": {
     "id": "obj-5",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "patching_rect": [
      100,
      100,
      40,
      22
     ],
     "outlettype": [
      "signal"
     ],
     "text": "abs~"
    }
   },
   {
    "box": {
     "id": "obj-6",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "patching_rect": [
      150,
      100,
      40,
      22
     ],
     "outlettype": [
      "signal"
     ],
     "text": "abs~"
    }
   },
   {
    "box": {
     "id": "obj-7",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 1,
     "patching_rect": [
      100,
      130,
      40,
      22
     ],
     "outlettype": [
      "signal"
     ],
     "text": "+~"
    }
   },
   {
    "box": {
     "id": "obj-8",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 1,
     "patching_rect": [
      100,
      160,
      50,
      22
     ],
     "outlettype": [
      "signal"
     ],
     "text": "*~ 0.5"
    }
   },
   {
    "box": {
     "id": "obj-9",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "patching_rect": [
      100,
      190,
      110,
      22
     ],
     "outlettype": [
      "signal"
     ],
     "text": "average~ 4410 rms"
    }
   },
   {
    "box": {
     "id": "obj-10",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 1,
     "patching_rect": [
      20,
      130,
      70,
      22
     ],
     "outlettype": [
      ""
     ],
     "text": "loadmess 1"
    }
   },
   {
    "box": {
     "id": "obj-11",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 1,
     "patching_rect": [
      20,
      160,
      70,
      22
     ],
     "outlettype": [
      "bang"
     ],
     "text": "qmetro 66"
    }
   },
   {
    "box": {
     "id": "obj-12",
     "maxclass": "newobj",
     "numinlets": 2,
     "numoutlets": 1,
     "patching_rect": [
      100,
      220,
      70,
      22
     ],
     "outlettype": [
      "float"
     ],
     "text": "snapshot~"
    }
   },
   {
    "box": {
     "id": "obj-13",
     "maxclass": "newobj",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      240,
      540,
      150,
      22
     ],
     "text": "udpsend 127.0.0.1 9877"
    }
   },
   {
    "box": {
     "id": "obj-14",
     "maxclass": "flonum",
     "numinlets": 1,
     "numoutlets": 2,
     "patching_rect": [
      420,
      540,
      60,
      22
     ],
     "outlettype": [
      "",
      "bang"
     ],
     "presentation": 1,
     "presentation_rect": [
      8,
      30,
      60,
      22
     ],
     "format": 6,
     "fontsize": 14.0,
     "triangle": 0,
     "ignoreclick": 1,
     "bgcolor": [
      0.08,
      0.08,
      0.08,
      1.0
     ],
     "textcolor": [
      1.0,
      0.55,
      0.12,
      1.0
     ]
    }
   },
   {
    "box": {
     "id": "obj-15",
     "maxclass": "toggle",
     "numinlets": 1,
     "numoutlets": 1,
     "patching_rect": [
      520,
      540,
      24,
      24
     ],
     "outlettype": [
      "int"
     ],
     "presentation": 1,
     "presentation_rect": [
      8,
      76,
      16,
      16
     ],
     "ignoreclick": 1,
     "checkedcolor": [
      0.3,
      0.85,
      0.4,
      1.0
     ]
    }
   },
   {
    "box": {
     "id": "obj-16",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      400,
      20,
      200,
      20
     ],
     "text": "A8 GR POST",
     "presentation": 1,
     "presentation_rect": [
      6,
      6,
      120,
      18
     ],
     "fontsize": 11.0
    }
   },
   {
    "box": {
     "id": "obj-17",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      400,
      20,
      200,
      20
     ],
     "text": "dB",
     "presentation": 1,
     "presentation_rect": [
      70,
      34,
      30,
      18
     ],
     "fontsize": 10.0
    }
   },
   {
    "box": {
     "id": "obj-18",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      400,
      20,
      200,
      20
     ],
     "text": "after the compressor",
     "presentation": 1,
     "presentation_rect": [
      6,
      56,
      140,
      16
     ],
     "fontsize": 10.0
    }
   },
   {
    "box": {
     "id": "obj-19",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      400,
      20,
      200,
      20
     ],
     "text": "Pre found",
     "presentation": 1,
     "presentation_rect": [
      28,
      76,
      80,
      16
     ],
     "fontsize": 10.0
    }
   }
  ],
  "lines": [
   {
    "patchline": {
     "source": [
      "obj-1",
      0
     ],
     "destination": [
      "obj-2",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-3",
      0
     ],
     "destination": [
      "obj-4",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-3",
      1
     ],
     "destination": [
      "obj-4",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-3",
      0
     ],
     "destination": [
      "obj-5",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-3",
      1
     ],
     "destination": [
      "obj-6",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-5",
      0
     ],
     "destination": [
      "obj-7",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-6",
      0
     ],
     "destination": [
      "obj-7",
      1
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-7",
      0
     ],
     "destination": [
      "obj-8",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-8",
      0
     ],
     "destination": [
      "obj-9",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-9",
      0
     ],
     "destination": [
      "obj-12",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-10",
      0
     ],
     "destination": [
      "obj-11",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-11",
      0
     ],
     "destination": [
      "obj-12",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-12",
      0
     ],
     "destination": [
      "obj-2",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-2",
      0
     ],
     "destination": [
      "obj-13",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-2",
      1
     ],
     "destination": [
      "obj-14",
      0
     ]
    }
   },
   {
    "patchline": {
     "source": [
      "obj-2",
      2
     ],
     "destination": [
      "obj-15",
      0
     ]
    }
   }
  ],
  "dependency_cache": [],
  "latency": 0,
  "is_mpe": 0,
  "external_mpe_tuning_enabled": 0,
  "minimum_live_version": "",
  "minimum_max_version": "",
  "platform_compatibility": 0,
  "autosave": 0
 }
}