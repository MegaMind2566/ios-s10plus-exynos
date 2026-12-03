"""Original root namespace fixtures, never an iOS image or host file tree."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_layout", ROOT / "scripts/ios27-root-layout.py")
layout = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(layout)


def directory(path, inode):
    return {"path": path, "inode": inode, "kind": 4, "regular_file_metadata_known": False}


def file(path, inode, size=7):
    return {"path": path, "inode": inode, "kind": 8, "size_bytes": size,
            "regular_file_metadata_known": True}


def link(path, inode, target):
    return {"path": path, "inode": inode, "kind": 10, "link_target": target,
            "regular_file_metadata_known": False}


def inputs():
    return {
        "OS": [directory("/", 2), directory("/private", 3), directory("/private/preboot", 4),
               directory("/usr", 5), directory("/usr/lib", 6), file("/usr/lib/kept", 7)],
        "SystemOS": [directory("/", 2), directory("/usr", 3), directory("/usr/lib", 4),
                     file("/usr/lib/kept", 5), file("/usr/lib/new", 6), file("/usr/lib/twin", 6)],
        "AppOS": [directory("/", 2), directory("/Applications", 3), file("/Applications/app", 5)],
    }


class RootLayoutTests(unittest.TestCase):
    def test_real_placement_os_precedence_and_component_scoped_hardlinks(self):
        nodes, summary = layout.compose(inputs())
        self.assertEqual(nodes["/usr/lib/kept"]["component"], "OS")
        for path in ("/usr/lib/new", "/usr/lib/twin",
                     "/private/preboot/Cryptexes/OS/usr/lib/new",
                     "/private/preboot/Cryptexes/OS/usr/lib/twin"):
            self.assertEqual(nodes[path]["component"], "SystemOS")
            self.assertEqual(nodes[path]["inode"], 6)
        self.assertIn("/private/preboot/Cryptexes/App/Applications/app", nodes)
        self.assertEqual(summary["unique_regular_logical_bytes"], 28)
        self.assertEqual(summary["required_directory_metadata"], ["/private/preboot/Cryptexes"])
        self.assertFalse(summary["copy_fidelity_verified"])
        self.assertFalse(summary["populated_root_exists"])

    def test_image_symlink_parent_resolves_inside_plan_and_broken_leaf_is_preserved(self):
        data = inputs()
        data["OS"] += [directory("/real", 8), directory("/real/lib", 9),
                       link("/alias", 10, "/real"), link("/usr/lib/new", 11, "/missing")]
        data["SystemOS"] += [directory("/alias", 20), directory("/alias/lib", 21),
                             file("/alias/lib/extra", 22)]
        nodes, _ = layout.compose(data)
        self.assertEqual(nodes["/real/lib/extra"]["component"], "SystemOS")
        self.assertNotIn("/alias/lib/extra", nodes)
        self.assertEqual(nodes["/usr/lib/new"]["link_target"], "/missing")

    def test_escaped_cyclic_or_file_parent_symlinks_refuse(self):
        for target in ("../../outside", "/alias", "/usr/lib/kept"):
            with self.subTest(target=target):
                data = inputs()
                data["OS"].append(link("/alias", 20, target))
                data["SystemOS"] += [directory("/alias", 20), file("/alias/extra", 21)]
                with self.assertRaises(layout.PlanError):
                    layout.compose(data)

    def test_invalid_physical_inventory_and_conflicting_inode_refuse(self):
        for invalid in (
            file("/../escape", 20), file("/usr//bad", 20), file("/not-present/child", 20),
            file("/usr/lib/kept", 20), file("/other", 7, 8), directory("/alias", 3),
            file("/bad-ID", True), link("/bad-link", 20, ""),
        ):
            with self.subTest(invalid=invalid):
                data = inputs()
                data["OS"].append(invalid)
                with self.assertRaises(layout.PlanError):
                    layout.compose(data)

    def test_existing_cryptex_destination_refuses_instead_of_overwrite(self):
        data = inputs()
        data["OS"] += [directory("/private/preboot/Cryptexes", 20),
                       file("/private/preboot/Cryptexes/OS", 21)]
        with self.assertRaises(layout.PlanError):
            layout.compose(data)

    def test_final_node_budget_accepts_exact_boundary_and_refuses_next_node(self):
        nodes, _ = layout.compose(inputs())
        exact, _ = layout.compose(inputs(), max_entries=len(nodes))
        self.assertEqual(nodes, exact)
        with self.assertRaisesRegex(layout.PlanError, "root_layout_entry_budget_refused"):
            layout.compose(inputs(), max_entries=len(nodes)-1)

    def test_missing_component_or_root_refuses(self):
        data = inputs()
        del data["AppOS"]
        with self.assertRaises(layout.PlanError):
            layout.compose(data)
        data = inputs()
        data["OS"] = data["OS"][1:]
        with self.assertRaises(layout.PlanError):
            layout.compose(data)

    def test_unique_payload_budget_counts_hardlinks_once_and_refuses_overflow(self):
        data = inputs()
        for component in data:
            for record in data[component]:
                if record["kind"] == 8:
                    record["size_bytes"] = 16 * 1024**3
        _, summary = layout.compose(data)
        self.assertEqual(summary["unique_regular_logical_bytes"], 64 * 1024**3)
        data["OS"].append(file("/one-more-byte", 30, 1))
        with self.assertRaisesRegex(layout.PlanError, "root_layout_payload_budget_refused"):
            layout.compose(data)


if __name__ == "__main__":
    unittest.main()
