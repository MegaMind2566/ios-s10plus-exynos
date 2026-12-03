/* Original bounded native-program execution. External HFS algorithms stay private. */
#include "hfs-root-writer.h"

#define NO_ID UINT32_MAX
#define PROGRAM_MAX (UINT64_C(128) << 20)
typedef struct {
    unsigned char *memory, *nodes, *ranges, *strings;
    uint32_t nn, nr, ns;
} Program;
typedef struct { unsigned char *data; uint64_t length, used; } ProgramSink;

static uint32_t u32(const unsigned char *p)
{
    return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3];
}
static uint16_t u16(const unsigned char *p) { return (uint16_t)((unsigned)p[0] << 8 | p[1]); }
static uint64_t u64(const unsigned char *p) { return (uint64_t)u32(p) << 32 | u32(p+4); }
static unsigned char *node_at(const Program *p, uint32_t id) { return p->nodes+(size_t)id*80; }
static unsigned char *range_at(const Program *p, uint32_t id) { return p->ranges+(size_t)id*56; }
static int collect(void *context, uint64_t at, const unsigned char *data, size_t length)
{
    ProgramSink *sink = context;
    if (at != sink->used || at > sink->length || length > sink->length-at) return 1;
    memcpy(sink->data+(size_t)at, data, length);
    sink->used += length;
    return 0;
}
static b2l_hfs_metadata metadata(const unsigned char *node)
{
    b2l_hfs_metadata result = {u32(node+20), u32(node+24), u32(node+48), u16(node+18), {0}};
    for (unsigned i = 0; i < 4; i++) result.seconds[i] = u32(node+32+4*i);
    return result;
}
static b2l_data_range data_range(const unsigned char *record)
{
    b2l_data_range result = {u64(record+8), u64(record+16), {0}};
    memcpy(result.sha256, record+24, 32);
    return result;
}
static int role(const Program *p, uint8_t *roles, uint32_t id, uint8_t kind)
{
    if (id >= p->nr || (roles[id] && roles[id] != kind)) return 0;
    const unsigned char *range = range_at(p, id);
    uint32_t blob = u32(range);
    uint64_t length = u64(range+16);
    if ((kind == 1 && (blob != 0 || length > B2L_DATA_FILE_MAX)) ||
        (kind == 2 && ((blob != 1 && blob != 2) || length > B2L_RESOURCE_VALUE_MAX)) ||
        (kind == 3 && ((blob != 3 && blob != 4) || !length || length > 65535))) return 0;
    roles[id] = kind;
    return 1;
}
static int name_is(const Program *p, uint32_t id, const char *name)
{
    const unsigned char *node = node_at(p, id);
    size_t length = strlen(name);
    return u16(node+60) == length && !memcmp(p->strings+u32(node+52), name, length);
}
static int generated_parent(const Program *p, uint32_t id)
{
    const unsigned char *node = node_at(p, id);
    uint32_t parent = u32(node);
    if (parent >= id || !name_is(p, id, "Cryptexes") || !name_is(p, parent, "preboot")) return 0;
    const unsigned char *preboot = node_at(p, parent);
    uint32_t private_id = u32(preboot);
    if (private_id >= parent || !name_is(p, private_id, "private") ||
        u32(node_at(p, private_id)) != 0 || preboot[16] != 1 ||
        u32(preboot+76) || u32(preboot+28)) return 0;
    return !memcmp(node+18, preboot+18, 34);
}
static b2l_blob_error validate(Program *p, Volume *volume, const uint64_t sizes[5],
                               uint32_t *groups, uint8_t *roles)
{
    uint64_t string_at = 0, catalog_bytes = 0, attribute_bytes = 0;
    unsigned generated = 0;
    for (uint32_t i = 0; i < p->nr; i++) {
        const unsigned char *range = range_at(p, i);
        uint32_t blob = u32(range);
        uint64_t offset = u64(range+8), length = u64(range+16);
        if (blob >= 5 || u32(range+4) || offset > sizes[blob] || length > sizes[blob]-offset)
            return B2L_BLOB_RANGE;
    }
    for (uint32_t i = 0; i < p->nn; i++) {
        const unsigned char *node = node_at(p, i);
        uint32_t parent = u32(node), canonical = u32(node+4), raw = u32(node+28);
        uint32_t data = u32(node+64), fork = u32(node+68), attr = u32(node+72);
        unsigned kind = node[17], component = node[16];
        uint32_t made = u32(node+76);
        if ((kind != 4 && kind != 8 && kind != 10) || u16(node+18) >> 12 != kind ||
            (raw != 0 && raw != 32) || u32(node+48) != (raw & ~UINT32_C(32)) ||
            made > 1 || canonical >= p->nn) return B2L_BLOB_ARGUMENT;
        for (unsigned j = 0; j < 4; j++)
            if (u32(node+32+4*j) < UINT32_C(2082844800)) return B2L_BLOB_ARGUMENT;
        if (made) {
            if (component || u64(node+8) || kind != 4 || ++generated != 1) return B2L_BLOB_ARGUMENT;
        } else if (component < 1 || component > 3 || !u64(node+8) || u64(node+8) >= UINT64_C(1) << 60)
            return B2L_BLOB_ARGUMENT;
        if (!i) {
            if (parent != NO_ID || kind != 4 || component != 1 || canonical || made ||
                u32(node+52) != NO_ID || u16(node+60)) return B2L_BLOB_ARGUMENT;
        } else {
            uint16_t length = u16(node+60);
            if (parent >= i || node_at(p, parent)[17] != 4 || u32(node+52) != string_at ||
                !length || length > 255 || string_at > p->ns || (uint64_t)length+1 > p->ns-string_at)
                return B2L_BLOB_ARGUMENT;
            const unsigned char *name = p->strings+(size_t)string_at;
            if (name[length] || (length == 1 && name[0] == '.') ||
                (length == 2 && name[0] == '.' && name[1] == '.')) return B2L_BLOB_ARGUMENT;
            for (unsigned j = 0; j < length; j++)
                if (!name[j] || name[j] > 127 || name[j] == '/') return B2L_BLOB_ARGUMENT;
            string_at += (uint64_t)length+1;
            catalog_bytes += (kind == 4 ? 128u : 288u)+4u*length;
        }
        if (kind == 10) {
            uint16_t length = u16(node+62);
            if (u32(node+56) != string_at || !length || length > 4096 ||
                string_at > p->ns || length > p->ns-string_at ||
                memchr(p->strings+(size_t)string_at, 0, length)) return B2L_BLOB_ARGUMENT;
            string_at += length;
        } else if (u32(node+56) != NO_ID || u16(node+62)) return B2L_BLOB_ARGUMENT;
        if (made && !generated_parent(p, i)) return B2L_BLOB_ARGUMENT;
        if (kind == 8) {
            const unsigned char *first = node_at(p, canonical);
            if (first[17] != 8 || u32(first+4) != canonical ||
                memcmp(node+8, first+8, 44) || memcmp(node+64, first+64, 12) ||
                !role(p, roles, data, 1) || (fork != NO_ID && !role(p, roles, fork, 2)) ||
                (!!raw != (attr != NO_ID))) return B2L_BLOB_ARGUMENT;
            groups[canonical]++;
        } else if (canonical != i || data != NO_ID || fork != NO_ID || raw)
            return B2L_BLOB_ARGUMENT;
        if (attr != NO_ID) {
            if (kind == 4 || !role(p, roles, attr, 3) ||
                (kind == 10 && u32(range_at(p, attr)) != 3)) return B2L_BLOB_ARGUMENT;
            if (kind == 10 || canonical == i) attribute_bytes += 128+u64(range_at(p, attr)+16);
        }
    }
    if (string_at != p->ns) return B2L_BLOB_ARGUMENT;
    for (uint32_t i = 0; i < p->nr; i++) if (!roles[i]) return B2L_BLOB_ARGUMENT;
    for (uint32_t i = 0; i < p->nn; i++) if (groups[i] > 1) catalog_bytes += 512;
    /* Preallocate before population, rather than relying on unverified
     * metadata-tree expansion/overflow behavior during the half-million nodes. */
    if (volume->volumeHeader->catalogFile.logicalSize < 65536+3*catalog_bytes ||
        volume->volumeHeader->attributesFile.logicalSize < 65536+3*attribute_bytes)
        return B2L_BLOB_SINK;
    return B2L_BLOB_OK;
}
static b2l_blob_error write_regular(Volume *volume, uint32_t id, const Program *p,
                                    const unsigned char *node, b2l_data_blob *sources[5],
                                    uint64_t *resource_bytes)
{
    HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(id, volume);
    if (!file || file->recordType != kHFSPlusFileRecord || file->fileID != id) {
        free(file); return B2L_BLOB_SINK;
    }
    const unsigned char *record = range_at(p, u32(node+64));
    b2l_data_range range = data_range(record);
    io_func *fork = openRawFile(id, &file->dataFork, (HFSPlusCatalogRecord *)file, volume);
    b2l_blob_error error = fork ? b2l_hfs_data_copy(sources[u32(record)], &range, fork) : B2L_BLOB_SINK;
    if (fork) CLOSE(fork);
    if (error == B2L_BLOB_OK && u32(node+68) != NO_ID) {
        record = range_at(p, u32(node+68)); range = data_range(record);
        fork = openRawFile(id, &file->resourceFork, (HFSPlusCatalogRecord *)file, volume);
        error = fork ? b2l_hfs_resource_copy(sources[u32(record)], &range, fork, resource_bytes) : B2L_BLOB_SINK;
        if (fork) CLOSE(fork);
    }
    free(file);
    if (error == B2L_BLOB_OK && u32(node+72) != NO_ID) {
        record = range_at(p, u32(node+72)); range = data_range(record);
        error = b2l_hfs_source_attr_copy(volume, id, B2L_SOURCE_DECMPFS, sources[u32(record)], &range);
    }
    return error;
}
b2l_blob_error b2l_hfs_root_apply(Volume *volume, b2l_data_blob *source,
                                 const b2l_data_range *whole, b2l_data_blob *sources[5],
                                 const uint64_t sizes[5], b2l_hfs_root_result *result)
{
    if (!volume || !volume->volumeHeader || !volume->catalogTree || !volume->attrTree ||
        volume->volumeHeader->signature != 0x4858 ||
        volume->catalogTree->headerRec->keyCompareType != kHFSBinaryCompare ||
        !source || !whole || !sources || !sizes || !result || result->cnids || result->nodes)
        return B2L_BLOB_ARGUMENT;
    if (whole->offset || whole->length < 72 || whole->length > PROGRAM_MAX) return B2L_BLOB_RANGE;
    for (unsigned i = 0; i < 5; i++)
        if (!sources[i] || sizes[i] > B2L_DATA_BLOB_MAX) return B2L_BLOB_ARGUMENT;
    Program p = {0};
    p.memory = malloc((size_t)whole->length);
    if (!p.memory) return B2L_BLOB_MEMORY;
    uint32_t *groups = NULL, *targets = NULL, *ids = NULL;
    uint8_t *roles = NULL;
    ProgramSink sink = {p.memory, whole->length, 0};
    b2l_blob_error error = b2l_data_blob_scan(source, whole, collect, &sink);
    if (error != B2L_BLOB_OK) goto done;
    error = B2L_BLOB_ARGUMENT;
    p.nn = u32(p.memory+16); p.nr = u32(p.memory+20); p.ns = u32(p.memory+24);
    if (memcmp(p.memory, "B2LHFS01", 8) || u32(p.memory+8) != 80 || u32(p.memory+12) != 56 ||
        !p.nn || p.nn > 750000 || p.nr > 750000 || u32(p.memory+28) != 1 ||
        72+(uint64_t)p.nn*80+(uint64_t)p.nr*56+p.ns != whole->length) goto done;
    for (unsigned i = 0; i < 5; i++) if (u64(p.memory+32+8*i) != sizes[i]) goto done;
    if (sizes[1] > B2L_RESOURCE_TOTAL_MAX || sizes[2] > B2L_RESOURCE_TOTAL_MAX-sizes[1] ||
        sizes[3] > PROGRAM_MAX || sizes[4] > UINT64_C(16) << 20) goto done;
    p.nodes = p.memory+72; p.ranges = p.nodes+(size_t)p.nn*80;
    p.strings = p.ranges+(size_t)p.nr*56;
    groups = calloc(p.nn, sizeof(*groups)); targets = calloc(p.nn, sizeof(*targets));
    ids = calloc(p.nn, sizeof(*ids)); roles = calloc(p.nr ? p.nr : 1, 1);
    error = B2L_BLOB_MEMORY;
    if (!groups || !targets || !ids || !roles) goto done;
    error = validate(&p, volume, sizes, groups, roles);
    if (error != B2L_BLOB_OK) goto done;
    uint32_t private_id = 0;
    for (uint32_t i = 0; i < p.nn; i++) if (groups[i] > 1) {
        error = b2l_hfs_private_directory(volume, &private_id);
        if (error != B2L_BLOB_OK) goto done;
        break;
    }
    b2l_hfs_root_result built = {0};
    for (uint32_t i = 0; i < p.nn; i++) {
        const unsigned char *node = node_at(&p, i);
        b2l_hfs_metadata meta = metadata(node);
        uint32_t canonical = u32(node+4);
        const char *name = i ? (const char *)(p.strings+u32(node+52)) : NULL;
        if (!i) { ids[i] = 2; error = b2l_hfs_node_metadata(volume, 2, &meta); }
        else if (node[17] == 8 && groups[canonical] > 1) {
            if (!targets[canonical]) {
                error = b2l_hfs_inode_new(volume, &meta, &targets[canonical]);
                if (error != B2L_BLOB_OK) goto done;
                error = write_regular(volume, targets[canonical], &p, node, sources, &built.resource_bytes);
                if (error != B2L_BLOB_OK) goto done;
                built.regular_files++;
            }
            error = b2l_hfs_file_link(volume, ids[u32(node)], name, targets[canonical], &ids[i]);
            built.hardlink_aliases += i != canonical;
        } else {
            error = b2l_hfs_node_new(volume, ids[u32(node)], name, &meta, &ids[i]);
            if (error != B2L_BLOB_OK) goto done;
            if (node[17] == 8) {
                targets[canonical] = ids[i];
                error = write_regular(volume, ids[i], &p, node, sources, &built.resource_bytes);
                built.regular_files++;
            } else if (node[17] == 10) {
                error = b2l_hfs_symlink_write(volume, ids[i], p.strings+u32(node+56), u16(node+62));
                if (error == B2L_BLOB_OK && u32(node+72) != NO_ID) {
                    const unsigned char *record = range_at(&p, u32(node+72));
                    b2l_data_range range = data_range(record);
                    error = b2l_hfs_source_attr_copy(volume, ids[i], B2L_SOURCE_SYMLINK,
                                                    sources[u32(record)], &range);
                }
                built.symlink_paths++;
            }
        }
        if (error != B2L_BLOB_OK) goto done;
        built.directories += node[17] == 4;
        if (i && i % 10000 == 0) fprintf(stderr, "native_nodes_completed=%u\n", i);
    }
    for (uint32_t i = 0; i < p.nn; i++) if (groups[i] > 1) {
        HFSPlusCatalogFile *file = (HFSPlusCatalogFile *)getRecordByCNID(targets[i], volume);
        int okay = file && file->recordType == kHFSPlusFileRecord &&
            file->permissions.special.linkCount == groups[i] && file->reserved1;
        free(file);
        if (!okay) { error = B2L_BLOB_SINK; goto done; }
    }
    built.nodes = p.nn; built.cnids = ids;
    *result = built; ids = NULL; error = B2L_BLOB_OK;
done:
    free(roles); free(ids); free(targets); free(groups); free(p.memory);
    return error;
}
