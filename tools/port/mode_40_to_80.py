#!/usr/bin/env python3
"""Add the frame rate 40 to 80 (mode 5) to FGNG: upstream's request #296.

Run in the upstream source tree after its tests. The launch is 60 to 120's (the game's frame limit lifted, 120 Hz output
asked for) and so is the one added frame; the time grid holds the game at three display frames of 120 Hz, 40 FPS. 80 frames
a second do not divide 120 Hz: on a screen with VRR the pacer spaces them evenly (12.5 ms), on a fixed 120 Hz output they
are shown 8.3 and 16.7 ms in turn. Taken at a game start only. Cases for it go into the upstream grid test.
"""
from pathlib import Path


def replace(path, old, new, count=1):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    found = s.count(old)
    if found != count:
        raise SystemExit(f"{path}: expected {count} target(s), found {found}: {old!r}")
    p.write_text(s.replace(old, new), encoding="utf-8")


replace("switches/switches.def", "NG_SWITCH(mode,        USER,  0, 0,   4, 0, \"Frame rates: 0 = 30 to 60, 1 = 40 to 120,",
        "NG_SWITCH(mode,        USER,  0, 0,   5, 0, \"Frame rates: 5 = 40 to 80 (one added frame, the game held at 40 FPS; "
        "asks for 120 Hz output, even on a screen with VRR), 0 = 30 to 60, 1 = 40 to 120,")
replace("switches/switches.def", "NG_MENU(mode, \"Frame Rates\", \"To 120: needs a 120 Hz TV, else FGNG sets it back. 30 to 120 also needs LSFG 4.\", "
        "\"30 to 60|40 to 120|60 to 120|Unlocked|30 to 120\", START)",
        "NG_MENU(mode, \"Frame Rates\", \"To 120 and 40 to 80 need a 120 Hz TV, 40 to 80 is even only with VRR. 30 to 120 needs the LSFG 4 file.\", "
        "\"30 to 60|40 to 120|60 to 120|Unlocked|30 to 120|40 to 80\", START)")
H = "common/ng_launch.h"
replace(H, "#define NG_MODE_30_TO_120 4\n", "#define NG_MODE_30_TO_120 4\n/* the game at 40 FPS, one added frame each (core/show.c grid_base) */\n#define NG_MODE_40_TO_80 5\n")
replace(H, "    return mode >= 1 && mode <= 3;\n", "    return (mode >= 1 && mode <= 3) || mode == NG_MODE_40_TO_80;\n")
replace(H, "    return mode == 1 || mode == 2 || mode == NG_MODE_30_TO_120;\n",
        "    return mode == 1 || mode == 2 || mode == NG_MODE_30_TO_120 || mode == NG_MODE_40_TO_80;\n")
replace(H, "30u : mode == 1 ? 40u :", "30u : mode == 1 || mode == NG_MODE_40_TO_80 ? 40u :")
# three display frames at 120 Hz for each frame of the game; not while the display frame is not known to be 120 Hz
replace("core/show.c", "    if (need > vblanks)\n        vblanks = need;\n",
        "    if (need > vblanks)\n        vblanks = need;\n"
        "    if (show_mode == NG_MODE_40_TO_80 && vblanks < 3 && ng_display_120hz(grid_vblank, g->tsc_hz) == 1)\n"
        "        vblanks = 3;\n")
replace("core/show.c", "m < 0 || m > 2 || g->run_mode == 4 ?", "m < 0 || m > 2 || g->run_mode >= 4 ?")
replace("loader/screen.c", "           : mode == NG_MODE_30_TO_120 ? \"30 to 120\" :",
        "           : mode == NG_MODE_30_TO_120 ? \"30 to 120\" : mode == NG_MODE_40_TO_80 ? \"40 to 80\" :")
replace("loader/screen.c", "want > NG_MODE_30_TO_120)", "want > NG_MODE_40_TO_80)")
replace("loader/screen.c", "want == NG_MODE_30_TO_120 || running == 3 || running == NG_MODE_30_TO_120)",
        "want >= NG_MODE_30_TO_120 || running == 3 || running >= NG_MODE_30_TO_120)")
replace("loader/life.c", '"60 to 120", "?", "30 to 120" };', '"60 to 120", "?", "30 to 120", "40 to 80" };')
replace("loader/main.c", '"60 to 120", "?", "30 to 120" };', '"60 to 120", "?", "30 to 120", "40 to 80" };')
replace("loader/main.c", "p->mode_live < 6 ? modes", "p->mode_live < 7 ? modes")
replace("core/textinfo.c", "mode == 4 ? \"30 TO 120 FPS\" :", "mode == 4 ? \"30 TO 120 FPS\" : mode == 5 ? \"40 TO 80 FPS\" :")
# the upstream test of the real core against a display in time
replace("tests/host/inject_grid.h", "    /* 2. 40 to 120 on the grid: a frame late", '''    /* 1b. 40 to 80: a game that could run at 66 FPS is held at 40, one frame added; fixed 120 Hz, then a screen with VRR */
    for (int vrr = 0; vrr < 2; vrr++) {
        const struct ng_launch keep = *l;
        l->hz_want = 1, l->hz_asked = 2, l->hz_supported = 1, l->hz_rc = 0;
        if (vrr)
            grid_force = 1, grid_vrr_ns = 8341675, grid_waits[0] = 8319000, grid_waits[1] = 20884000;
        grid_start(t, stub, core, l, &r, NG_MODE_40_TO_80, vrr ? 8341675 : 1000000000ull / 120, 1, 8000000, 0);
        grid_force = 0, grid_vrr_ns = 0, grid_waits[0] = grid_waits[1] = 0;
        for (int i = 0; i < 300; i++)
            grid_step(&r, 15000000);
        const uint32_t waits0 = t->s->grid_waits;
        const uint64_t starved0 = sim_starved, clock0 = drawn_tsc;
        for (int i = 0; i < 200; i++)
            grid_step(&r, 15000000);
        const double game = (double)(drawn_tsc - clock0) / 200e6; /* sim_real_at is kept on a screen with VRR alone */
        printf("  grid 40 to 80, %s: the game's frames %.3f ms apart, period %.3f ms, %u added, waits %u of 200, starved %llu\\n",
               vrr ? "VRR" : "fixed 120 Hz", game, (double)t->s->grid_period / 1e6, t->s->added_per_frame,
               t->s->grid_waits - waits0, (unsigned long long)(sim_starved - starved0));
        EXPECT(t->s->mode_live == NG_MODE_40_TO_80 + 1 && t->s->added_per_frame == 1 && flip_rate == 0);
        EXPECT(t->s->grid_vrr == (uint32_t)vrr && t->s->grid_waits - waits0 == 200);
        EXPECT(t->s->grid_period > 24990000 && t->s->grid_period < 25040000 && game > 24.9 && game < 25.1);
        grid_stop(t, core);
        *l = keep;
    }

    /* 2. 40 to 120 on the grid: a frame late''')
print("Frame rate 40 to 80 added (mode 5)")
