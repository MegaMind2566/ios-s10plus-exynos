"""Original exact-source repair; third-party catalog implementation stays private."""
import hashlib

SOURCE_SHA256 = "160f5e01a3d4a0a3de509e96b3e57c9716e44627278c179ce465a43886fc5c11"
ANCHOR = (b"void flipCatalogFile(HFSPlusCatalogFile* record) {\n"
          b"  FLIPENDIAN(record->recordType);\n  FLIPENDIAN(record->flags);\n")
ADDITION = b"  FLIPENDIAN(record->reserved1); /* native hardlink first-link CNID */\n"


def transform_catalog(data):
    if not isinstance(data, bytes) or hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError("hfs_catalog_source_digest_refused")
    if data.count(ANCHOR) != 1 or ADDITION in data:
        raise ValueError("hfs_catalog_source_shape_refused")
    return data.replace(ANCHOR, ANCHOR+ADDITION, 1)
