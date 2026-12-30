/* The tree after tools/port/function_only.py: nothing of FGNG's shows in the game but its FPS counter, whatever an
 * older settings.txt says. Built in the merged source tree (.github/workflows/build-elf.yml). */
#include <stdio.h>
#include <string.h>

#include "common/ng_switch.h"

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

int main(void)
{
    struct ng_cfg c = with("");
    hidden(&c);
    EXPECT(NG_SW(&c, fps_counter) == 1); /* on by default */
    EXPECT(NG_SW(&c, web) == 1 && NG_SW(&c, enabled) == 1); /* the function and its settings page stay */
    c = with("web_qr=1\ngame_menu=1\npause_mark=1\nintro=1\nfps_counter=3\ngenerator=2\n");
    hidden(&c);
    EXPECT(NG_SW(&c, fps_counter) == 3 && NG_SW(&c, generator) == 2);
    c = with("fps_counter=0\n");
    EXPECT(NG_SW(&c, fps_counter) == 0); /* off stays off */
    if (!fails)
        puts("function only: ok");
    return fails != 0;
}
