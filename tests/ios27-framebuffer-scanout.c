/* Host-only replay of the full-screen BGRA copy logged by the S10+. */
#include <stdint.h>
#include <stdio.h>
#include "B2LBlit.h"

enum { width = 1440, height = 3040, source_row_bytes = 5888, panel_row_bytes = 5760 };
static uint32_t source[height][source_row_bytes / sizeof(uint32_t)];
static uint32_t panel[height][width];
static const uint32_t padding = 0x13572468;

static uint32_t pixel(unsigned x, unsigned y, unsigned frame)
{
    /* Each position fits in RGB24. Invert all three channels for frame 1. */
    uint32_t position = y * width + x;
    uint32_t frame_mask = frame == 0 ? 0u : 0x00ffffffu;
    return 0xff000000u | (position ^ frame_mask);
}

static void fill_source(unsigned frame)
{
    for (unsigned y = 0; y < height; ++y) {
        for (unsigned x = 0; x < width; ++x)
            source[y][x] = pixel(x, y, frame);
        for (unsigned x = width; x < sizeof(source[y]) / sizeof(source[y][0]); ++x)
            source[y][x] = padding;
    }
}

static int copy_to_panel(unsigned source_stride)
{
    return b2l_blit(panel, sizeof(panel), width, height, panel_row_bytes,
                    source, sizeof(source), width, height, source_stride, 0,
                    0, 0, 0, 0, width, height);
}

int main(void)
{
    _Static_assert(sizeof(panel[0]) == panel_row_bytes, "panel row size");
    _Static_assert(sizeof(source[0]) == source_row_bytes, "surface row size");
    for (unsigned frame = 0; frame < 2; ++frame) {
        fill_source(frame);
        if (!copy_to_panel(source_row_bytes)) {
            fputs("Full-screen copy was refused\n", stderr);
            return 1;
        }
        for (unsigned y = 0; y < height; ++y) {
            for (unsigned x = 0; x < width; ++x) {
                if (panel[y][x] != pixel(x, y, frame)) {
                    fprintf(stderr, "Frame %u: mismatched pixel at %u,%u\n", frame, x, y);
                    return 1;
                }
            }
        }
    }
    /* Negative control: assuming a tight source row copies padding into row 1. */
    if (!copy_to_panel(panel_row_bytes) || panel[1][0] != padding) {
        fputs("Stride control did not expose the padding\n", stderr);
        return 1;
    }
    puts("2 BGRA frames matched: 1440 x 3040, source stride 5888, panel stride 5760");
    return 0;
}
