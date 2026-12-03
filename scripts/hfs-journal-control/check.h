/* Original adapter for only the logging/debug globals used by fsck_journal.c.
 * This is not the complete fsck API. No replay or validation routine is replaced. */
#ifndef B2L_JOURNAL_LOG_ADAPTER_H
#define B2L_JOURNAL_LOG_ADAPTER_H
#include <stdint.h>
#include <stdarg.h>
struct journal_debug_state { int debug; };
extern struct journal_debug_state state;
extern int ctx;
enum { LOG_TYPE_STDERR, LOG_TYPE_WARN, LOG_TYPE_INFO, LOG_TYPE_ERROR };
void fsck_print(int context, int type, const char *format, ...);
#endif
