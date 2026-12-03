/* Original real-file host controls; metadata fixtures are not XNU runtime. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "b2l-bootstrap27-core.h"

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "bootstrap core control failed line %d: %s\n", __LINE__, #test); exit(1); \
} } while (0)
typedef struct {
    int files[3], active, bad_metadata, changed, open_error, read_error, short_read, end_error;
    unsigned begins, ends, short_hook;
    uint64_t read_at;
    const b2l_boot27_pin *pins;
} Fixture;
static void stamp(Fixture *f, unsigned role, b2l_boot27_stamp *s)
{
    memset(s, 0, sizeof(*s));
    s->bytes = f->pins[role].bytes; s->file_id = role+100;
    s->mode = f->pins[role].mode; s->regular = 1; s->links = 1;
    s->mtime_sec = 10; s->ctime_sec = 20;
}
static int begin(void *context, unsigned role, b2l_boot27_stamp *s)
{
    Fixture *f = context;
    REQUIRE(role < 3 && f->active == -1);
    if (f->open_error) return -1;
    f->active = dup(f->files[role]);
    REQUIRE(f->active >= 0);
    f->begins++; f->read_at = 0;
    stamp(f, role, s);
    switch (f->bad_metadata) {
    case 1: s->uid = 1; break;
    case 2: s->gid = 1; break;
    case 3: s->links = 2; break;
    case 4: s->mode ^= 1; break;
    case 5: s->bytes++; break;
    case 6: s->regular = 0; break;
    case 7: s->file_id = 0; break;
    }
    return 0;
}
static int read_value(void *context, unsigned role, uint64_t at, void *data, size_t length)
{
    Fixture *f = context;
    REQUIRE(role < 3 && f->active >= 0 && at == f->read_at && 0 < length && length <= 4096);
    f->read_at += length;
    if (f->read_error) return -1;
    size_t take = length-(f->short_read ? 1u : 0u);
    ssize_t got = pread(f->active, data, take, (off_t)at);
    if (f->short_read) f->short_hook++;
    return got == (ssize_t)length ? 0 : -1;
}
static int end(void *context, unsigned role, b2l_boot27_stamp *s)
{
    Fixture *f = context;
    REQUIRE(f->active >= 0);
    stamp(f, role, s);
    if (f->changed) s->ctime_nsec = 1;
    int okay = close(f->active);
    f->active = -1; f->ends++;
    return okay || f->end_error ? -1 : 0;
}
int main(int argc, char **argv)
{
    REQUIRE(argc == 2);
    b2l_boot27_pin pins[3] = {{8193, 0755, {0}}, {3, 0644, {0}}, {12289, 0644, {0}}};
    Fixture f = {.active = -1, .pins = pins};
    unsigned char data[12289], scratch[4096];
    for (unsigned role = 0; role < 3; role++) {
        char path[4096];
        int length = snprintf(path, sizeof(path), "%s/control-%u.bin", argv[1], role);
        REQUIRE(length > 0 && (size_t)length < sizeof(path));
        int fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600);
        REQUIRE(fd >= 0);
        size_t bytes = (size_t)pins[role].bytes;
        if (role == 1) memcpy(data, "abc", 3); else memset(data, role ? 'b' : 'a', bytes);
        REQUIRE(write(fd, data, bytes) == (ssize_t)bytes && fsync(fd) == 0 && close(fd) == 0);
        b2l_sha256(data, bytes, pins[role].sha256);
        f.files[role] = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
        REQUIRE(f.files[role] >= 0);
    }
    static const unsigned char abc[32] = {0xba,0x78,0x16,0xbf,0x8f,0x01,0xcf,0xea,
        0x41,0x41,0x40,0xde,0x5d,0xae,0x22,0x23,0xb0,0x03,0x61,0xa3,0x96,0x17,0x7a,0x9c,
        0xb4,0x10,0xff,0x61,0xf2,0x00,0x15,0xad};
    REQUIRE(!memcmp(pins[1].sha256, abc, 32));
    b2l_boot27_io io = {&f, begin, read_value, end};
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_OK);
    REQUIRE(f.begins == 3 && f.ends == 3 && f.active == -1);
    for (int bad = 1; bad <= 7; bad++) {
        f.bad_metadata = bad;
        REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_METADATA);
        REQUIRE(f.active == -1);
    }
    f.bad_metadata = 0; f.changed = 1;
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_CHANGED);
    f.changed = 0; f.open_error = 1;
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_OPEN);
    f.open_error = 0; f.read_error = 1;
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_READ);
    f.read_error = 0; f.short_read = 1;
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_READ && f.short_hook);
    f.short_read = 0; f.end_error = 1;
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_END);
    f.end_error = 0; pins[2].sha256[0] ^= 1;
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_DIGEST);
    pins[2].sha256[0] ^= 1;
    REQUIRE(b2l_boot27_verify(NULL, pins, scratch, sizeof(scratch)) == B2L_BOOT27_ARGUMENT);
    REQUIRE(b2l_boot27_verify(&io, pins, NULL, sizeof(scratch)) == B2L_BOOT27_ARGUMENT);
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)-1) == B2L_BOOT27_ARGUMENT);
    pins[0].bytes = 0;
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_PIN);
    pins[0].bytes = (512u << 10)+1;
    REQUIRE(b2l_boot27_verify(&io, pins, scratch, sizeof(scratch)) == B2L_BOOT27_PIN);
    REQUIRE(f.active == -1);
    for (unsigned role = 0; role < 3; role++) REQUIRE(close(f.files[role]) == 0);
    puts("{\"status\":\"BOOTSTRAP27_CORE_REAL_FILE_AND_METADATA_ERROR_CONTROLS_PASSED\"}");
    return 0;
}
