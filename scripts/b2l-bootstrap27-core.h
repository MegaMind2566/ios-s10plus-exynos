/* Original bounded three-file read-only admission; not an Apple trust decision.
 * The unchanged pinned port supplies CacheCore's SHA256 implementation. */
#ifndef B2L_BOOTSTRAP27_CORE_H
#define B2L_BOOTSTRAP27_CORE_H
#include "CacheCore.h"

typedef struct {
    uint64_t bytes;
    uint32_t mode;
    uint8_t sha256[32];
} b2l_boot27_pin;
typedef struct {
    uint64_t bytes, file_id, mtime_sec, mtime_nsec, ctime_sec, ctime_nsec;
    uint32_t uid, gid, links, mode, regular;
} b2l_boot27_stamp;
/* begin owns one read handle only on success. end always releases that handle,
 * including after bad metadata/hash/read results, and reports a final stamp.
 * read must report success only for an exact, bounded read of actual file bytes.
 * Serial use only; no callback may write files or claim runtime/flash acceptance. */
typedef struct {
    void *context;
    int (*begin)(void *, unsigned, b2l_boot27_stamp *);
    int (*read)(void *, unsigned, uint64_t, void *, size_t);
    int (*end)(void *, unsigned, b2l_boot27_stamp *);
} b2l_boot27_io;
enum {
    B2L_BOOT27_OK, B2L_BOOT27_ARGUMENT, B2L_BOOT27_PIN, B2L_BOOT27_OPEN,
    B2L_BOOT27_METADATA, B2L_BOOT27_READ, B2L_BOOT27_END, B2L_BOOT27_CHANGED, B2L_BOOT27_DIGEST
};
static int b2l_boot27_metadata(const b2l_boot27_stamp *s, const b2l_boot27_pin *pin)
{
    return s->regular == 1 && s->uid == 0 && s->gid == 0 && s->links == 1 &&
        s->mode == pin->mode && s->bytes == pin->bytes && s->file_id != 0;
}
static int b2l_boot27_same(const b2l_boot27_stamp *a, const b2l_boot27_stamp *b)
{
    return a->bytes == b->bytes && a->file_id == b->file_id && a->uid == b->uid &&
        a->gid == b->gid && a->links == b->links && a->mode == b->mode && a->regular == b->regular &&
        a->mtime_sec == b->mtime_sec && a->mtime_nsec == b->mtime_nsec &&
        a->ctime_sec == b->ctime_sec && a->ctime_nsec == b->ctime_nsec;
}
/* Roles are fixed: original diagnostic, original job, locally derived cache.
 * Caller binds immutable pins to those exact paths and supplies a 4096-byte
 * scratch allocation. This function never sets the kernel's readiness state. */
static int b2l_boot27_verify(const b2l_boot27_io *io, const b2l_boot27_pin pins[3],
                             void *scratch, size_t capacity)
{
    if (!io || !pins || !io->context || !io->begin || !io->read || !io->end ||
        !scratch || capacity != 4096) return B2L_BOOT27_ARGUMENT;
    const uint64_t maximum[3] = {512u << 10, 16u << 10, 4u << 20};
    for (unsigned role = 0; role < 3; role++)
        if (!pins[role].bytes || pins[role].bytes > maximum[role] ||
            pins[role].mode != (role ? 0644u : 0755u)) return B2L_BOOT27_PIN;
    for (unsigned role = 0; role < 3; role++) {
        b2l_boot27_stamp before = {0}, after = {0};
        if (io->begin(io->context, role, &before)) return B2L_BOOT27_OPEN;
        int error = b2l_boot27_metadata(&before, &pins[role]) ? B2L_BOOT27_OK : B2L_BOOT27_METADATA;
        struct b2l_sha hash;
        b2l_sha_init(&hash);
        for (uint64_t at = 0; error == B2L_BOOT27_OK && at < pins[role].bytes;) {
            size_t take = pins[role].bytes-at > capacity ? capacity : (size_t)(pins[role].bytes-at);
            if (io->read(io->context, role, at, scratch, take)) error = B2L_BOOT27_READ;
            else b2l_sha_update(&hash, scratch, take);
            at += take;
        }
        if (error == B2L_BOOT27_OK) {
            uint8_t digest[32];
            b2l_sha_final(&hash, digest);
            if (memcmp(digest, pins[role].sha256, sizeof(digest))) error = B2L_BOOT27_DIGEST;
        }
        int ended = io->end(io->context, role, &after);
        if (error == B2L_BOOT27_OK && ended) error = B2L_BOOT27_END;
        if (error == B2L_BOOT27_OK &&
            (!b2l_boot27_metadata(&after, &pins[role]) || !b2l_boot27_same(&before, &after)))
            error = B2L_BOOT27_CHANGED;
        if (error != B2L_BOOT27_OK) return error;
    }
    return B2L_BOOT27_OK;
}
#endif
