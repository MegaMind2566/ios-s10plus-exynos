#!/usr/bin/env python3
"""Source-only software-profile integration; preserves Samsung hardware and old migration gates."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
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


def transform_device_tree(source):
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
    source = source.replace("Select the D94 resources actually shipped in this source image.",
                            "Select the measured N104 software resources in the fixed 24B119 source.")
    source = source.replace("Product/idiom/subtype/scale follow the source d94ap",
                            "Product/idiom/subtype/scale follow the measured source n104ap")
    return source
