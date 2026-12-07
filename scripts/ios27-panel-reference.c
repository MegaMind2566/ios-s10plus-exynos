/* Host entry point for the recovery-matched S6E3HA9 arithmetic in board.inc. */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
/* Let the CRT finish using its macros before dimming.h supplies its own. */
#undef EINVAL
#undef min
#undef max
#include "board.inc"

static void print_irc(const u8 *calculated, unsigned int mode)
{
    /* The mode mapping replaces the second byte; the following IRC_ON
       command replaces the first. Both are taken from the selected board. */
    printf("%02X%02X", BEYOND2_A3_S0_IRC_ON[1], beyond2_a3_s0_irc_mode_table[mode][0]);
    for (unsigned int i = 2; i < S6E3HA9_IRC_VALUE_LEN; ++i)
        printf("%02X", calculated[i]);
}

int main(void)
{
    struct panel_bl_device panel = {0};
    struct panel_bl_sub_dev *display = &panel.subdev[PANEL_BL_SUBDEV_TYPE_DISP];
    struct brightness_table *table = &display->brt_tbl;
    struct panel_irc_info *irc = &s6e3ha9_beyond_irc;
    int next_request = 0;

    *table = s6e3ha9_beyond2_a3_s0_panel_brightness_table;
    if (generate_brt_step_table(table) || !table->brt_to_step)
        return 1;
    const unsigned int last_row = table->sz_ui_lum - 1;
    if (table->sz_ui_lum != 74 || table->sz_brt_to_step != ARRAY_SIZE(beyond2_a3_s0_brt_to_step_tbl) ||
        memcmp(table->brt_to_step, beyond2_a3_s0_brt_to_step_tbl, sizeof(beyond2_a3_s0_brt_to_step_tbl)) ||
        irc->total_len != S6E3HA9_IRC_VALUE_LEN)
        return 2;
    memcpy(irc->ref_tbl, beyond2_a3_s0_dimming_irc_table[last_row], irc->total_len);

    for (int step = 0; step < PANEL_BACKLIGHT_PAC_STEPS; ++step) {
        int request = table->brt_to_step[step];
        int row = get_actual_brightness_index(&panel, request);
        int centinits = get_actual_brightness_interpolation(&panel, request);
        if (row < 0 || (unsigned int)row > last_row || request < next_request)
            return 3;
        /* Noncanonical requests also matter: the gamma row uses the raw
           request, while AOR and IRC use the rounded-up PAC step. */
        for (; next_request <= request; ++next_request) {
            if (get_brightness_pac_step(&panel, next_request) != step ||
                get_actual_brightness_index(&panel, next_request) != row ||
                get_actual_brightness_interpolation(&panel, next_request) != centinits)
                return 4;
        }
        display->brightness = request;
        int aor = panel_bl_aor_interpolation(&panel, panel.props.id, beyond2_a3_s0_dimming_aor_table);
        if (aor < 0 || aor > 65535 || panel_bl_irc_interpolation(&panel, panel.props.id, irc))
            return 5;
        if ((unsigned int)request == table->brt[row]) {
            const u8 *anchor = beyond2_a3_s0_dimming_aor_table[row];
            if ((unsigned int)centinits != table->lum[row] * 100 || aor != (anchor[0] << 8 | anchor[1]))
                return 6;
        }
        printf("%d %d %d %04X ", request, row, centinits, (unsigned int)aor);
        print_irc(irc->buffer, 0);
        putchar(' ');
        print_irc(irc->buffer, 1);
        putchar('\n');
    }
    if (next_request != 25501 || memcmp(irc->buffer, irc->ref_tbl, irc->total_len))
        return 7;
    free(table->brt_to_step);
    return 0;
}
