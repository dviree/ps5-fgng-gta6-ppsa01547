/* The tree after tools/port/function_only.py: LSFG4 and the FPS counter alone, whatever an older settings.txt or a
 * preset says. Built in the merged source tree (.github/workflows/build-elf.yml). */
#include <stdio.h>
#include <string.h>

#include "common/ng_launch.h"
#include "common/ng_switch.h"
#include "loader/patch.h"
#include "loader/preset.h"

static int fails;
#define EXPECT(x) do { if (!(x)) { printf("FAIL line %d: %s\n", __LINE__, #x); fails++; } } while (0)

static struct ng_cfg with(const char *text)
{
    struct ng_cfg c;
    ng_cfg_defaults(&c);
    ng_cfg_parse(&c, text, (unsigned)strlen(text));
    return c;
}

static void hidden(const struct ng_cfg *c)
{
    EXPECT(NG_SW(c, web_qr) == 0 && NG_SW(c, game_menu) == 0 && NG_SW(c, pause_mark) == 0 && NG_SW(c, intro) == 0);
}

static void only_lsfg4(const struct ng_cfg *c)
{
    EXPECT(NG_SW(c, generator) == 0 && NG_SW(c, sharpen) == 0 && NG_SW(c, color) == 0 && NG_SW(c, anti_lag) == 0);
    EXPECT(NG_SW(c, no_blur) == 0 && NG_SW(c, skip_intro) == 0 && NG_SW(c, fov) == 0 && NG_SW(c, weather) == 0);
    EXPECT(NG_SW(c, shadows) == 2 && NG_SW(c, report) == 0 && NG_SW(c, live_taa) == 0 && NG_SW(c, graphics_keep) == 0);
    EXPECT(NG_SW(c, vi_no_dof) == 0 && NG_SW(c, vi_gore) == 0 && NG_SW(c, vi_no_lens_flare) == 0 &&
           NG_SW(c, vi_no_vignette) == 0 && NG_SW(c, vi_no_dark_edges) == 0 && NG_SW(c, vi_no_motion_blur) == 0);
}

/* a patch file in the folder is not read */
static void xml_folder(const struct ng_cfg *c)
{
    static const char file[] = "build-function/xml/viree_vi.xml", log[] = "build-function/xml/log.txt";
    static char text[16384];
    FILE *f = fopen(file, "w");
    EXPECT(f != NULL);
    if (!f)
        return;
    fputs("<Patch><Metadata Name=\"handed over\" AppVer=\"01.003.001\" AppElf=\"eboot.bin\"><PatchList>"
          "<Line Type=\"bytes\" Address=\"0x00500000\" Value=\"11\"/></PatchList></Metadata></Patch>\n", f);
    fclose(f);
    ng_patch_prepare(c, "build-function/xml", NULL, log, NULL);
    f = fopen(log, "r");
    EXPECT(f != NULL);
    if (f) {
        text[fread(text, 1, sizeof text - 1, f)] = 0;
        fclose(f);
        EXPECT(strstr(text, "xml_patches 0") && !strstr(text, "handed over") && !strstr(text, "viree_vi"));
    }
}

int main(void)
{
    struct ng_cfg c = with("");
    hidden(&c);
    only_lsfg4(&c);
    EXPECT(NG_SW(&c, fps_counter) == 1); /* on by default */
    EXPECT(NG_SW(&c, web) == 1 && NG_SW(&c, enabled) == 1); /* the function and its settings page stay */
    c = with("web_qr=1\ngame_menu=1\npause_mark=1\nintro=1\nfps_counter=3\n");
    hidden(&c);
    EXPECT(NG_SW(&c, fps_counter) == 3);
    only_lsfg4(&c);
    c = with("generator=2\nno_blur=1\nskip_intro=1\nvi_no_dof=1\nvi_gore=1\nsharpen=40\nshadows=1\nfov=120\nreport=1\n"
             "mode=1\nqueue=3\nupscaler=2\nxml_patches=1\n");
    only_lsfg4(&c);
    /* what LSFG4 needs is still the player's; XML patches stay off, whatever VIREE VI writes there */
    EXPECT(NG_SW(&c, mode) == 1 && NG_SW(&c, queue) == 3 && NG_SW(&c, upscaler) == 2 && NG_SW(&c, xml_patches) == 0);
    xml_folder(&c);
    for (int model = 0; model < 2; model++)
        for (int preset = 1; preset < NG_PRESET_COUNT; preset++) {
            char text[32];
            const int n = snprintf(text, sizeof text, "preset=%d\n", preset);
            c = with(text);
            ng_preset_apply(&c, text, (unsigned)n, model);
            only_lsfg4(&c);
        }
    /* no report leaves the console, whatever is set */
    int32_t own[NG_OWN_COUNT];
    ng_own_read("report_send=1\n", 14, own);
    EXPECT(own[NG_OWN_report_send] == 0);
    ng_own_read("", 0, own);
    EXPECT(own[NG_OWN_report_send] == 0);
    /* 40 to 80 */
    c = with("mode=5\n");
    EXPECT(NG_SW(&c, mode) == NG_MODE_40_TO_80 && ng_mode_lifts(5) && ng_mode_asks_120hz(5) && ng_mode_game_fps(5) == 40);
    EXPECT(ng_mode_launch(5, 0) == 0 && ng_mode_launch(5, 1) == 5 && ng_launch_display_for(5) == 4);
    EXPECT(ng_mode_game_fps(4) == 30 && ng_mode_game_fps(2) == 60 && !ng_mode_lifts(4));
    c = with("fps_counter=0\n");
    EXPECT(NG_SW(&c, fps_counter) == 0); /* off stays off */
    if (!fails)
        puts("function only: ok");
    return fails != 0;
}
