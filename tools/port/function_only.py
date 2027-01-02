#!/usr/bin/env python3
"""Keep Lossless Scaling's frame generation (LSFG4) and the FPS counter; leave out the rest of FGNG.

Run in the upstream source tree after its tests (they expect the logo and the menu tabs) and after mode_40_to_80.py.
Only the payload is built from the tree after this.

These settings read 0 whatever settings.txt holds (no old line can bring them back):
  web_qr     the "Settings on your phone" QR card in menus, the map and loading screens
  game_menu  the tabs FGNG Settings and FGNG Graphics; FGNG's logo on the pause menu comes with that piece
  pause_mark FGNG's mark painted over the pause menu's VI
  intro      the FGNG logo at the start, the version banner and the notifications that only inform
The banner stays away with the FPS counter on too. The counter works as before and is on by default (the row that
turned it on is gone); fps_counter=0..3 in settings.txt or on the settings page still decides. Notifications about
real errors are still sent, under the name FrameGen.

FIXED below holds the settings that are no part of LSFG4 at one value: its minimum, maximum and default, so neither
settings.txt, a preset nor the settings page changes it. Left as they were, because LSFG4 or the frame rate needs them:
the frame rates, the pacing, the queue, HDR, and the render size and graphics choices that give the pack its GPU time.
MOTION is still in the payload as the fallback
for a start where the pack (/data/ps5-fg-ng/lsfg4.ngp) is missing or cannot run: upstream's generator 0 runs the pack
wherever its file is there, so that is the value held here (an old line generator=2 reads as 0 as well).

xml_patches is held at 0 and the patches/ folder is not read: FGNG puts in no XML patch. VIREE VI writes its own about 45 s
after the game's start, each checked against the game's code. The PS Patch System's file is still read, for one thing:
NG keeps its own code clear of the places that file's entries write.

report_send is held at 0: from 1.0.1 on FGNG sends each report to its developers over the network by itself.
"""
import re
from pathlib import Path


def replace(path, old, new, count=1):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    found = s.count(old)
    if found != count:
        raise SystemExit(f"{path}: expected {count} target(s), found {found}: {old!r}")
    p.write_text(s.replace(old, new), encoding="utf-8")


# the FPS counter: on unless settings.txt says otherwise
replace("switches/switches.def", "NG_SWITCH(fps_counter, USER,  0, 0,   3, 1,", "NG_SWITCH(fps_counter, USER,  1, 0,   3, 1,")
# what is no part of LSFG4, at one value
FIXED = {
    "generator": 0,  # the pack in MOTION's place, MOTION without it
    "sharpen": 0, "color": 0, "anti_lag": 0, "report": 0,
    # FGNG's own game patches; shadows 2 = the game's own
    "no_blur": 0, "skip_intro": 0, "game_fps": 0, "weather": 0, "fov": 0, "shadows": 2,
    "vi_no_bloom": 0, "vi_no_lens_flare": 0, "vi_no_camera_shake": 0, "vi_no_vignette": 0, "vi_no_dark_edges": 0,
    "vi_no_dof": 0, "vi_no_motion_blur": 0, "vi_ultrawide": 0, "vi_720p": 0, "vi_uncensored": 0, "vi_gore": 0,
    "vi_dismember": 0, "vi_explosion_dismember": 0, "vi_no_criminal_profile": 0,
    # the live TAA sizes, and the values kept from the tab FGNG Graphics
    "live_taa": 0, "live_render": 0, "live_output": 0, "lod_bias": 0, "live_keep": 0, "haze_fix": 0,
    "graphics_keep": 0, "graphics_forget": 0,
    "xml_patches": 0, "xml_unblock": 0,
}
defs = Path("switches/switches.def")
text = defs.read_text(encoding="utf-8")
for name, value in FIXED.items():
    text, n = re.subn(rf"^(NG_SWITCH\({name},\s*\w+,\s*)-?\d+,\s*-?\d+,\s*-?\d+,", rf"\g<1>{value}, {value}, {value},",
                      text, flags=re.M)
    if n != 1:
        raise SystemExit(f"switches.def: expected exactly one setting {name}, found {n}")
text, n = re.subn(r"^NG_LOADER\(report_send, 1, 0, 1,", "NG_LOADER(report_send, 0, 0, 0,", text, flags=re.M)
if n != 1:
    raise SystemExit("switches.def: expected exactly one setting report_send")
defs.write_text(text, encoding="utf-8")
# the presets write past the limits: the same values there
for name, old in (("generator", "{  0,  0,  0,  1 }, { 0, 0, 0, 1 }"), ("sharpen", "{  0, 68,  0,  0 }, { 0, 0, 0, 0 }"),
                  ("color", "{  0,  3,  0,  0 }, { 0, 0, 0, 0 }"), ("no_blur", "{  1,  1,  1,  1 }, { 1, 1, 1, 1 }")):
    pad = " " * (len("generator") - len(name))
    v = FIXED[name]
    replace("loader/preset.c", f"    ROW({name}, {pad}{old}),", f"    ROW({name}, {pad}{{ {v}, {v}, {v}, {v} }}, {{ {v}, {v}, {v}, {v} }}),")
# no XML patches: the folder is not looked into, and status.txt has no lines about them
replace("loader/patch.c", "    ng_patch_reset();\n    P.prepared = 1;\n", "    ng_patch_reset();\n    P.prepared = 1;\n    xml_dir = NULL;\n")
replace("loader/patch.c", "    if (P.ents)\n        ADD(\"patch_xml=", "    if (0)\n        ADD(\"patch_xml=")
replace("loader/patch.c", "    for (int k = 0; k < P.ents; k++) {\n        const struct entry *u = &P.ent[k];\n        const int why =",
        "    for (int k = 0; 0 && k < P.ents; k++) {\n        const struct entry *u = &P.ent[k];\n        const int why =")
# which build runs: on the settings page and in status.txt
replace("loader/main.c", '#define NG_VERSION  "1.0.2-lsfg4-test1"', '#define NG_VERSION  "1.0.2-lsfg4-only-test2"')
# every reader of a setting, in the loader and in the core
replace(
    "common/ng_switch.h",
    "    static inline int32_t ng_sw_##name(const struct ng_cfg *cfg_) { return NG_CLS_##cls(name); }\n",
    "    static inline int32_t ng_sw_##name(const struct ng_cfg *cfg_) { return NG_HIDDEN(name) ? 0 : NG_CLS_##cls(name); }\n",
)
replace(
    "common/ng_switch.h",
    "/* one inline reader per switch: ng_sw_<name>(cfg) */\n",
    """/* this build shows nothing of NG's in the game but the FPS counter: these read 0 whatever is set */
#define NG_IS(a, b) (__builtin_offsetof(struct ng_cfg, a) == __builtin_offsetof(struct ng_cfg, b))
#define NG_HIDDEN(name) (NG_IS(name, web_qr) || NG_IS(name, game_menu) || NG_IS(name, pause_mark) || NG_IS(name, intro))

/* one inline reader per switch: ng_sw_<name>(cfg) */
""",
)
# the banner must not come back with the FPS counter
replace(
    "core/text.c",
    "    const int any = NG_SW(&cfg, fps_counter) != 0 || NG_SW(&cfg, intro) != 0;\n",
    "    const int any = NG_SW(&cfg, intro) != 0; /* not with the FPS counter: it shows alone */\n",
)
replace(
    "loader/life.c",
    '    const int k = snprintf(text, sizeof text, "PS5 FGNG: ");\n',
    '    const int k = snprintf(text, sizeof text, "FrameGen: ");\n',
)
# the settings page: no rows for what this build never shows (the page's table is made by this tool)
replace("tools/gen_webui.py", "            row = dict(label=label, text=text, start=1 if when == \"START\" else 0)\n",
        "            if hidden(s):\n                continue\n"
        "            row = dict(label=label, text=text, start=1 if when == \"START\" else 0)\n")
replace("tools/gen_webui.py", "            if debug or cls != \"DEBUG\":\n", "            if (debug or cls != \"DEBUG\") and not hidden(s):\n")
replace("tools/gen_webui.py", "def table(path, debug):\n", '''# not shown: common/ng_switch.h NG_HIDDEN, the settings held at one value, and those of MOTION and FSR3 alone
HIDDEN = ("web_qr", "game_menu", "pause_mark", "intro", "intro_style", "hud", "ui_masks", "scenes", "pan_fix", "same_place",
          "hold_fix", "hud_fix", "fsr3_cost")


def hidden(s):
    return s["name"] in HIDDEN or s["min"] == s["max"]


def table(path, debug):
''')
print("Function only: LSFG4 and the FPS counter; no game patches, QR card, menu tabs, logos or banners")
