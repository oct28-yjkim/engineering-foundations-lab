"""가상 MCP 서버 한 곳의 도구 이름을 원래 창고와 도구 이름으로 풀어 본다."""
import argparse
import json
from pathlib import Path

CONFIG = Path(__file__).with_name("warehouses.json")
# 창고별로 같은 도구를 제공한다. 실제 서버와 통신하지 않는다.
INVENTORY = {
    ("/seoul", "lookup_inventory"): {"widget-a": 7},
    ("/busan", "lookup_inventory"): {"widget-a": 2},
}


def read_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def build_routes(mappings):
    routes = {}
    for item in mappings:
        target = (item["backend_server_path"], item["tool_name"])
        if target not in INVENTORY:
            raise ValueError(f"unknown target: {target}")
        name = item.get("alias") or item["tool_name"]
        if name in routes:
            raise ValueError(f"duplicate name: {name}")
        routes[name] = target
    return routes


def lookup(routes, name, sku):
    if name not in routes:
        raise ValueError(f"unknown name: {name}")
    target = routes[name]
    if sku not in INVENTORY[target]:
        raise ValueError(f"unknown sku: {sku}")
    return INVENTORY[target][sku]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--without-aliases", action="store_true", help="두 별칭을 빼고 이름 검사")
    action.add_argument("--call", metavar="NAME", help="선택한 도구로 widget-a 재고 조회")
    args = parser.parse_args()
    config = read_config()
    mappings = config["tool_mappings"]
    if args.without_aliases:
        mappings = [dict(item, alias=None) for item in mappings]
    try:
        routes = build_routes(mappings)
        if args.call is None:
            print(f'endpoint={config["path"]}/mcp')
            print("tools/list:", ", ".join(routes))
            return
        quantity = lookup(routes, args.call, "widget-a")
        path, original = routes[args.call]
        print(f"tools/call: {args.call} -> {path} {original} sku=widget-a quantity={quantity}")
    except ValueError as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
