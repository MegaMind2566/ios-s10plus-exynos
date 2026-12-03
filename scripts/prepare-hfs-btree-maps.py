"""Original exact-source map-index repair; external HFS code stays private."""
import hashlib

SOURCE_SHA256 = "3771fa0701d66fa6cb5595c33b98f9b099a7938f3e0568a7cee0f937b819b387"

MAP_BYTE = b"""/* Original global-node to map-record-byte translation. */
static int b2lMapByte(BTree* tree, uint32_t node, off_t* position) {
  uint64_t byteNumber = node / 8;
  uint32_t mapNode = 0, recordBytes;
  if(tree->headerRec->nodeSize < 512 || node >= tree->headerRec->totalNodes)
    return FALSE;
  recordBytes = tree->headerRec->nodeSize - 256;
  while(byteNumber >= recordBytes) {
    BTNodeDescriptor* descriptor;
    uint32_t next;
    byteNumber -= recordBytes;
    descriptor = readBTNodeDescriptor(mapNode, tree);
    if(!descriptor) return FALSE;
    next = descriptor->fLink;
    free(descriptor);
    if(!next || next >= tree->headerRec->totalNodes) return FALSE;
    mapNode = next;
    recordBytes = tree->headerRec->nodeSize - 20;
  }
  *position = (mapNode ? (off_t)((uint64_t)mapNode * tree->headerRec->nodeSize) + 14
                       : getRecordOffset(2, 0, tree)) + (off_t)byteNumber;
  return TRUE;
}

"""

MARK_USED = b"""static int markUsed(uint32_t node, BTree* tree) {
  off_t position;
  unsigned char byte;
  if(!b2lMapByte(tree, node, &position)) return FALSE;
  ASSERT(READ(tree->io, position, 1, &byte), "READ");
  byte |= (1 << (7 - (node % 8)));
  ASSERT(WRITE(tree->io, position, 1, &byte), "WRITE");
  return TRUE;
}

"""


def once(data, before, after):
    if data.count(before) != 1:
        raise ValueError("hfs_btree_map_source_shape_refused")
    return data.replace(before, after, 1)


def transform_btree(data):
    if type(data) is not bytes or hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError("hfs_btree_map_source_digest_refused")
    starts = [b"static uint32_t findFree(", b"static int markUsed(", b"static int growBTree(",
              b"static uint32_t removeNode(", b"static uint32_t splitNode("]
    if any(data.count(start) != 1 for start in starts):
        raise ValueError("hfs_btree_map_source_shape_refused")
    a, b, c, d, e = (data.index(start) for start in starts)
    if not a < b < c < d < e:
        raise ValueError("hfs_btree_map_source_shape_refused")
    allocate = once(data[a:b], b"  uint32_t mapNode;\n", b"  uint32_t mapNode;\n  uint64_t baseNode = 0;\n")
    allocate = once(allocate, b"      READ(tree->io, mapRecordStart + byteNumber, 1, &byte);",
                    b"      if(!READ(tree->io, mapRecordStart + byteNumber, 1, &byte)) return 0;")
    allocate = once(allocate, b"          if((byte & (1 << (7 - i))) == 0) {\n",
                    b"          if((byte & (1 << (7 - i))) == 0) {\n"
                    b"            uint64_t selected = baseNode + (uint64_t)byteNumber * 8 + (unsigned)i;\n"
                    b"            if(selected >= tree->headerRec->totalNodes) return 0;\n")
    allocate = once(allocate, b"return ((byteNumber * 8) + i);", b"return (uint32_t)selected;")
    allocate = once(allocate, b"    descriptor = readBTNodeDescriptor(mapNode, tree);\n",
                    b"    baseNode += (uint64_t)mapRecordLength * 8;\n"
                    b"    if(baseNode >= tree->headerRec->totalNodes) return 0;\n"
                    b"    descriptor = readBTNodeDescriptor(mapNode, tree);\n"
                    b"    if(!descriptor) return 0;\n")
    remove = data[d:e]
    begin = remove.index(b"  off_t mapRecordStart;\n")
    stop_text = b"  READ(tree->io, mapRecordStart + (node / 8), 1, &byte);\n"
    if remove.count(stop_text) != 1:
        raise ValueError("hfs_btree_map_source_shape_refused")
    stop = remove.index(stop_text)+len(stop_text)
    replacement = (
        b"  off_t bitmapAt;\n  BTNodeDescriptor *descriptor;\n  BTNodeDescriptor *oDescriptor;\n"
        b"  if(!b2lMapByte(tree, node, &bitmapAt)) {\n"
        b'    hfs_panic("Cannot remove node because I can\\x27t map it!");\n'
        b"    return 0;\n  }\n"
        b'  ASSERT(READ(tree->io, bitmapAt, 1, &byte), "READ");\n'
    ).replace(b"\\x27", b"'")
    remove = remove[:begin]+replacement+remove[stop:]
    remove = once(remove, b"WRITE(tree->io, mapRecordStart + (node / 8), 1, &byte)",
                  b"WRITE(tree->io, bitmapAt, 1, &byte)")
    return data[:a]+MAP_BYTE+allocate+MARK_USED+data[c:d]+remove+data[e:]
