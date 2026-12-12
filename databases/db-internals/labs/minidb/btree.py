"""06·07강: B+트리 삽입·분할·범위 검색, 래치 크래빙 추적."""
import bisect


class Node:
    _id = 0

    def __init__(self, leaf):
        Node._id += 1
        self.id, self.leaf, self.keys, self.kids, self.next = Node._id, leaf, [], [], None


class BPlusTree:
    def __init__(self, order=4):
        Node._id = 0
        self.max_keys = order - 1
        self.root = Node(True)
        self.log = []

    def _find_leaf(self, key, path=None):
        n = self.root
        while not n.leaf:
            if path is not None:
                path.append(n)
            n = n.kids[bisect.bisect_right(n.keys, key)]
        return n

    def search(self, key):
        path = []
        leaf = self._find_leaf(key, path)
        return key in leaf.keys, [f"N{p.id}{p.keys}" for p in path] + [f"leaf N{leaf.id}{leaf.keys}"]

    def insert(self, key):
        path = []
        leaf = self._find_leaf(key, path)
        bisect.insort(leaf.keys, key)
        node = leaf
        while len(node.keys) > self.max_keys:
            mid = len(node.keys) // 2
            right = Node(node.leaf)
            if node.leaf:
                right.keys, node.keys = node.keys[mid:], node.keys[:mid]
                right.next, node.next = node.next, right
                up = right.keys[0]                     # 리프 분할: 오른쪽 첫 키를 복사해 올림
                self.log.append(f"  {key} 삽입: 리프 N{node.id} 분할 -> {node.keys} | {right.keys}, {up} 복사해 위로")
            else:
                up = node.keys[mid]                    # 내부 분할: 가운데 키를 밀어 올림
                right.keys, node.keys = node.keys[mid + 1:], node.keys[:mid]
                right.kids, node.kids = node.kids[mid + 1:], node.kids[:mid + 1]
                self.log.append(f"  {key} 삽입: 내부 N{node.id} 분할 -> {node.keys} | {right.keys}, {up} 밀어 올림")
            if path:
                parent = path.pop()
            else:
                parent = Node(False)
                parent.kids = [node]
                self.root = parent
                self.log.append(f"  루트 분할 -> 새 루트 N{parent.id}, 트리 높이 +1")
            i = bisect.bisect_right(parent.keys, up)
            parent.keys.insert(i, up)
            parent.kids.insert(i + 1, right)
            node = parent

    def range(self, lo, hi):
        leaf, out, visited = self._find_leaf(lo), [], 0
        while leaf:
            visited += 1
            for k in leaf.keys:
                if lo <= k <= hi:
                    out.append(k)
                elif k > hi:
                    return out, visited
            leaf = leaf.next
        return out, visited

    def show(self):
        level = [self.root]
        depth = 0
        while level:
            print(f"  깊이 {depth}: " + "  ".join(f"N{n.id}{n.keys}" for n in level))
            level = [k for n in level for k in n.kids]
            depth += 1

    def height(self):
        h, n = 1, self.root
        while not n.leaf:
            n, h = n.kids[0], h + 1
        return h


def cmd_btree(args):
    t = BPlusTree(args.order)
    keys = [int(x) for x in args.keys.split()]
    print(f"차수 {args.order}(노드당 키 최대 {args.order - 1}개), 삽입 순서 {keys}")
    for k in keys:
        t.insert(k)
    print("\n".join(t.log))
    print("\n[트리]")
    t.show()
    found, path = t.search(args.find)
    print(f"\n[검색 {args.find}] {'있음' if found else '없음'}: {' -> '.join(path)}")
    lo, hi = args.range
    out, visited = t.range(lo, hi)
    print(f"[범위 {lo}..{hi}] {out}  (리프 {visited}개를 형제 포인터로 이동)")


def cmd_fanout(args):
    """실제 크기 감각: 페이지 8KB, 키+포인터 16B면 팬아웃 약 500."""
    f = args.page // args.entry
    print(f"페이지 {args.page}B / 항목 {args.entry}B = 팬아웃 약 {f}")
    for h in range(1, 5):
        print(f"  높이 {h}: 최대 {f ** h:,}개 키 -> 검색에 페이지 {h}번(루트·내부는 보통 버퍼 풀에 상주)")


def cmd_crab(args):
    """래치 크래빙: 자식이 '안전'하면 부모 래치를 놓는다. 안전 = 삽입해도 분할 안 됨(가득 차지 않음)."""
    t = BPlusTree(args.order)
    for k in [int(x) for x in args.keys.split()]:
        t.insert(k)
    t.show()
    for op, key in [("find", args.find), ("insert", args.insert)]:
        print(f"\n[{op} {key}]")
        n, held = t.root, []
        while True:
            mode = "R" if op == "find" else "W"
            held.append(n)
            print(f"  N{n.id}{n.keys}에 {mode} 래치 획득 (보유: {[f'N{x.id}' for x in held]})")
            safe = op == "find" or len(n.keys) < t.max_keys
            if safe and len(held) > 1:
                rel = held[:-1]
                held = held[-1:]
                print(f"    N{n.id}는 안전({'읽기' if op == 'find' else '키 ' + str(len(n.keys)) + '개 < 최대 ' + str(t.max_keys)})"
                      f" -> 조상 {[f'N{x.id}' for x in rel]} 래치 해제")
            elif not safe:
                print(f"    N{n.id}는 가득 참 -> 분할이 위로 번질 수 있어 조상 래치 유지")
            if n.leaf:
                break
            n = n.kids[bisect.bisect_right(n.keys, key)]
        print(f"  리프 도달, 끝까지 쥔 래치 {[f'N{x.id}' for x in held]}")
    print("\n낙관적 변형(Bayer-Schkolnick): 쓰기도 처음엔 R 래치로 내려가고 리프만 W. 리프가 안전하지 않으면 처음부터 W로 다시")
