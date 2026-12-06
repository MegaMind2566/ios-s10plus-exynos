#!/usr/bin/env python3
"""Source-only software-profile integration; preserves Samsung hardware and old migration gates."""
import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Exact offline decode of the manifest-matched 24B119 DeviceTree.n104ap.im4p.
PRODUCT_TREE_PIN = (173248, "3fe6a7ba5c4c34d610c99c2a9c95b39551cc2fd638f6a56d9a504f5a8253a136")
DT_EDGES = (
    ('text_prop(&w, &root, "model", "iPhone17,2");',
     'text_prop(&w, &root, "model", B2L_IOS27_MODEL);'),
    ('text_prop(&w, &root, "target-type", "D94");',
     'text_prop(&w, &root, "target-type", B2L_IOS27_TARGET);'),
    ('b2l_u32 display_scale = 3;', 'b2l_u32 display_scale = B2L_IOS27_SCALE;'),
    ('text_prop(&w, &product, "product-name", "iPhone 16 Pro Max");',
     'text_prop(&w, &product, "product-name", B2L_IOS27_PRODUCT);'),
    ('text_prop(&w, &product, "model", "iPhone17,2");',
     'text_prop(&w, &product, "model", B2L_IOS27_MODEL);'),
    ('b2l_u32 artwork_subtype = 2868, artwork_scale = 3;',
     'b2l_u32 artwork_subtype = B2L_IOS27_ARTWORK_SUBTYPE, artwork_scale = B2L_IOS27_SCALE;'),
    ('text_prop(&w, &product, "product-description", "iPhone 16 Pro Max");',
     'text_prop(&w, &product, "product-description", B2L_IOS27_PRODUCT);'),
    ('text_prop(&w, &product, "artwork-display-gamut", "sRGB");',
     'text_prop(&w, &product, "artwork-display-gamut", B2L_IOS27_TRANSPORT_GAMUT);'),
)


class ProfileError(ValueError):
    pass


def profile_header():
    return (ROOT / "scripts/b2l-ios27-profile.h").read_text(encoding="utf-8")


def read_product_id(path):
    size, digest = PRODUCT_TREE_PIN
    if path.is_symlink() or not path.is_file():
        raise ProfileError("product_tree_file_required")
    with path.open("rb") as stream:
        data = stream.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ProfileError("product_tree_identity_refused")
    root = json.loads(data)["device-tree"]  # The complete JSON was pinned above.
    if root.get("model") != "iPhone12,1" or root.get("target-type") != "N104":
        raise ProfileError("product_tree_model_refused")
    try:
        product, = (child["product"] for child in root["children"] if "product" in child)
        value = base64.b64decode(product["product-id"], validate=True)
    except (ValueError, KeyError, TypeError) as error:
        raise ProfileError("product_tree_property_refused") from error
    if len(value) != 20:
        raise ProfileError("product_id_length_refused")
    return value


def transform_device_tree(source, *, product_id=None):
    if "b2l-ios27-profile.h" in source:
        raise ProfileError("source_already_profiled")
    edge = '#include "b2l_cpu_topology.h"'
    if source.count(edge) != 1:
        raise ProfileError("profile_include_anchor_refused")
    source = source.replace(edge, edge + '\n#include "b2l-ios27-profile.h"')
    for old, new in DT_EDGES:
        if source.count(old) != 1:
            raise ProfileError("profile_trait_anchor_refused")
        source = source.replace(old, new)
    if product_id is not None:
        anchor = 'text_prop(&w, &product, "product-name", B2L_IOS27_PRODUCT);'
        if (type(product_id) is not bytes or len(product_id) != 20
                or source.count(anchor) != 1 or '"product-id"' in source):
            raise ProfileError("product_id_integration_refused")
        values = ", ".join(f"0x{byte:02x}" for byte in product_id)
        source = source.replace(anchor, f"{anchor}\n    static const b2l_u8 product_id[] = {{{values}}};\n"
                                '    prop(&w, &product, "product-id", product_id, sizeof(product_id));')
    source = source.replace("Select the D94 resources actually shipped in this source image.",
                            "Select the measured N104 software resources in the fixed 24B119 source.")
    source = source.replace("Product/idiom/subtype/scale follow the source d94ap",
                            "Product/idiom/subtype/scale follow the measured source n104ap")
    return source
