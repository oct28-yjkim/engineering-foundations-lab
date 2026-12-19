"""출력 문구와 별도로 목적지와 조회 수량을 확인한다."""
import unittest

from inventory import build_routes, lookup, read_config


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.items = read_config()["tool_mappings"]

    def test_both_warehouses_keep_the_original_name(self):
        routes = build_routes(self.items)
        self.assertEqual(routes, {
            "seoul_stock": ("/seoul", "lookup_inventory"),
            "busan_stock": ("/busan", "lookup_inventory"),
        })
        self.assertEqual(lookup(routes, "seoul_stock", "widget-a"), 7)
        self.assertEqual(lookup(routes, "busan_stock", "widget-a"), 2)

    def test_unique_name_needs_no_alias(self):
        item = self.items[0]
        del item["alias"]
        self.assertEqual(build_routes([item]), {"lookup_inventory": ("/seoul", "lookup_inventory")})

    def test_duplicate_does_not_overwrite_first_warehouse(self):
        for item in self.items:
            item.pop("alias")
        with self.assertRaisesRegex(ValueError, "duplicate name: lookup_inventory"):
            build_routes(self.items)

    def test_alias_cannot_shadow_an_original_name(self):
        self.items[0].pop("alias")
        self.items[1]["alias"] = "lookup_inventory"
        with self.assertRaisesRegex(ValueError, "duplicate name"):
            build_routes(self.items)

    def test_unknown_target(self):
        self.items[0]["backend_server_path"] = "/missing"
        with self.assertRaisesRegex(ValueError, "unknown target"):
            build_routes(self.items)

    def test_no_implicit_default_warehouse(self):
        with self.assertRaisesRegex(ValueError, "unknown name"):
            lookup(build_routes(self.items), "lookup_inventory", "widget-a")

    def test_missing_sku_is_not_zero_stock(self):
        with self.assertRaisesRegex(ValueError, "unknown sku"):
            lookup(build_routes(self.items), "busan_stock", "missing")


if __name__ == "__main__":
    unittest.main()
