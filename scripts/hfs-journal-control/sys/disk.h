/* Actual Linux ioctl on regular files returns ENOTTY; the reference then uses
 * its unchanged min_fs_blksize fallback. No ioctl implementation is stubbed. */
#include <linux/fs.h>
#define DKIOCGETBLOCKSIZE BLKSSZGET
