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
  "description": "A8 GR Pre: put right before the compressor (pair with A8 GR Post).",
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
     "numoutlets": 1,
     "patching_rect": [
      240,
      250,
      460,
      240
     ],
     "outlettype": [
      ""
     ],
     "code": "// A8 GR Pre - sits right BEFORE the compressor. Measures the level here 50 times a second and keeps the\n// last half second, with the time of each reading, in a shared dictionary for A8 GR Post (filed under the\n// chain/track both devices sit in). Post looks up the level at the exact moment of its own reading.\ninlets = 1;\noutlets = 1;   // the input level in dB, for the device's display\n\nvar key = \"\", d = null, resolvedAt = 0, hist = [], shownAt = 0;\n\nfunction bang() { resolve(); }\n\nfunction resolve() {\n\tresolvedAt = Date.now();\n\ttry {\n\t\tvar dev = new LiveAPI(\"this_device\");\n\t\tvar v = dev.get(\"canonical_parent\");\n\t\tif (v && v.length >= 2) key = \"a8gr_\" + new LiveAPI(\"id \" + v[1]).id;\n\t} catch (e) {\n\t\tpost(\"A8 GR Pre: \" + e + \"\\n\");\n\t}\n}\n\nfunction msg_float(level) {\n\tvar now = Date.now();\n\tif (now - resolvedAt > 3000) resolve();\n\thist.push(now, level);\n\tif (hist.length > 50) hist.splice(0, hist.length - 50);     // 25 readings = half a second\n\tif (!d) d = new Dict(\"a8gr_levels\");\n\tif (key) d.set(key, hist);\n\tif (now - shownAt > 100) {\n\t\tshownAt = now;\n\t\toutlet(0, level > 0.000001 ? Math.round(200 * Math.log(level) / Math.LN10) / 10 : -120);\n\t}\n}\n",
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
     "text": "qmetro 20"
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
     "maxclass": "flonum",
     "numinlets": 1,
     "numoutlets": 2,
     "patching_rect": [
      240,
      500,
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
      0.6,
      0.9,
      0.6,
      1.0
     ]
    }
   },
   {
    "box": {
     "id": "obj-14",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      400,
      20,
      200,
      20
     ],
     "text": "A8 GR PRE",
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
     "id": "obj-15",
     "maxclass": "comment",
     "numinlets": 1,
     "numoutlets": 0,
     "patching_rect": [
      400,
      20,
      200,
      20
     ],
     "text": "dB in",
     "presentation": 1,
     "presentation_rect": [
      70,
      34,
      40,
      18
     ],
     "fontsize": 10.0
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
     "text": "before the compressor",
     "presentation": 1,
     "presentation_rect": [
      6,
      56,
      140,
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