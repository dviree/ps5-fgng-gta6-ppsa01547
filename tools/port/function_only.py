#!/usr/bin/env python3
"""Keep FGNG's function and its FPS counter; leave out everything else it shows in the game.

Run in the merged source tree, after enable_lsfg4_generator.py and after the upstream tests (they expect the logo and
the menu tabs). Only the payload is built from the tree after this.

These settings read 0 whatever settings.txt holds (no old line can bring them back):
  web_qr     the "Settings on your phone" QR card in menus, the map and loading screens
  game_menu  the tabs FGNG Settings and FGNG Graphics; FGNG's logo on the pause menu comes with that piece
  pause_mark FGNG's mark painted over the pause menu's VI
  intro      the FGNG logo at the start, the version banner and the notifications that only inform
The banner stays away with the FPS counter on too. The counter works as before and is on by default (the row that
turned it on is gone); fps_counter=0..3 in settings.txt or on the settings page still decides. Notifications about
real errors are still sent, under the name FrameGen.
"""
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
replace(
    "tools/gen_webui.py",
    '    sections = [s for s in sections if s["rows"]]\n',
    """    for s in sections:
        s["rows"] = [r for r in s["rows"] if r not in HIDDEN]
    for name in HIDDEN:
        rows.pop(name, None)
    switches = [s for s in switches if s["name"] not in HIDDEN]
    sections = [s for s in sections if s["rows"]]
""",
)
replace("tools/gen_webui.py", "def table(path, debug):\n",
        'HIDDEN = ("web_qr", "game_menu", "pause_mark", "intro")  # common/ng_switch.h NG_HIDDEN\n\n\ndef table(path, debug):\n')
print("Function only: no QR card, menu tabs, logos or banners; the FPS counter stays, on by default")
