"""강의의 Mermaid 원문을 유지하고, 읽기 화면에는 연결된 경로를 나누어 표시한다."""
from dataclasses import dataclass, field
from html import escape, unescape
from itertools import product
import re


@dataclass
class Node:
    label: str
    groups: tuple = ()
    external: bool = False


@dataclass
class Edge:
    start: str
    end: str
    label: str = ""
    arrow: str = "-->"


@dataclass
class Graph:
    nodes: dict = field(default_factory=dict)
    edges: list = field(default_factory=list)
    groups: dict = field(default_factory=dict)


class Unsupported(ValueError):
    """해석하지 못하는 문법은 요약하지 않고 원본으로 표시한다."""


# 따옴표 안의 괄호, 화살표, 파이프는 연결 기호가 아니라 라벨의 일부다.
NODE = re.compile(r'([\w]+)(?:\s*[\[({]+["]([^"]*)["][\])}]+)?')
LINK = re.compile(
    r'(?P<plain><-->|-->|---|-\.->|==>)(?:\s*\|(?:"(?P<quoted>[^"]*)"|(?P<label>[^|]*))\|)?'
    r'|(?P<prefix><?(?:--|-\.|==))\s*(?:"(?P<text>[^"]*)"|(?P<bare>[^"\[\]|]+?))'
    r'\s*(?P<suffix>-->|---|\.->|\.-|==>)')
GROUP = re.compile(r'subgraph\s+(\S+?)\s*\["([^"]+)"\]')
BREAK = re.compile(r'<br\s*/?>', re.I)


def flow(lines):
    graph = Graph()
    stack = []
    external = set()

    def endpoints(tail):
        ids = []
        while True:
            match = NODE.match(tail)
            if not match:
                raise Unsupported(tail)
            key, label = match.groups()
            if label is not None:
                graph.nodes[key] = Node(label, tuple(stack))
            elif key not in graph.nodes:
                graph.nodes[key] = Node(key, tuple(stack))
            ids.append(key)
            tail = tail[match.end():].strip()
            role = re.match(r":::(\w+)", tail)
            if role:
                if role[1] == "ext":
                    external.add(key)
                tail = tail[role.end():].strip()
            if not tail.startswith("&"):
                return ids, tail
            tail = tail[1:].lstrip()

    for line in (s.strip() for row in lines for s in re.split(r'(?<=\]);\s+(?=\w+\[)', row)):
        if line.startswith(("classDef ", "direction ")):
            continue
        if line.startswith("class "):
            fields = line[6:].rsplit(None, 1)
            if len(fields) != 2:
                raise Unsupported(line)
            names, role = fields
            if role == "ext":
                external.update(names.replace(" ", "").split(","))
            continue
        if line.startswith("subgraph "):
            match = GROUP.fullmatch(line)
            key, label = match.groups() if match else (line[9:].strip(),) * 2
            graph.groups[key] = Node(label, tuple(stack))
            stack.append(key)
            continue
        if line == "end" and stack:
            stack.pop()
            continue
        left, tail = endpoints(line)
        while tail:
            link = LINK.match(tail)
            if not link:
                raise Unsupported(tail)
            arrow = link["plain"] or (link["prefix"] + link["suffix"])
            label = link["quoted"] or link["label"] or link["text"] or link["bare"] or ""
            right, tail = endpoints(tail[link.end():].strip())
            graph.edges.extend(Edge(a, b, label.strip(), arrow) for a, b in product(left, right))
            left = right
    for key in graph.nodes:
        if key in graph.groups:
            graph.nodes[key] = graph.groups[key]
        graph.nodes[key].external = key in external
    if stack or not graph.nodes:
        raise Unsupported("group")
    return graph


def states(lines):
    graph = Graph()
    stack = []
    for line in lines:
        name = re.fullmatch(r'state "([^"]+)" as (\w+)', line)
        block = re.fullmatch(r'state (\w+) \{', line)
        change = re.fullmatch(r'(\w+|\[\*\])\s*-->\s*(\w+|\[\*\])(?:\s*:\s*(.*))?', line)
        if name:
            graph.nodes[name[2]] = Node(name[1], tuple(stack))
        elif block:
            graph.groups[block[1]] = Node(block[1], tuple(stack))
            stack.append(block[1])
        elif line == "}" and stack:
            stack.pop()
        elif change:
            a, b, label = change.groups()
            # 복합 상태의 시작과 종료는 바깥 상태의 시작과 종료와 다르다.
            ids = []
            for key, name in ((a, "시작"), (b, "종료")):
                if key == "[*]":
                    key = "/".join(["*", *stack, name])
                    graph.nodes.setdefault(key, Node(name, tuple(stack), True))
                else:
                    graph.nodes.setdefault(key, Node(key, tuple(stack)))
                ids.append(key)
            graph.edges.append(Edge(*ids, label or ""))
        elif line.partition(":")[0] in graph.nodes:
            key, _, label = line.partition(":")
            graph.nodes[key].label += "<br/>" + label.strip()
        else:
            raise Unsupported(line)
    if stack or not graph.edges:
        raise Unsupported("state")
    return graph


def sequence(lines):
    """메시지를 시간순으로 보존한다. 묶음을 넘겨도 분기 조건을 알 수 있게 한다."""
    actors, events, conditions = {}, [], []
    for line in lines:
        if line == "autonumber":
            continue
        actor = re.fullmatch(r'(?:participant|actor)\s+(\w+)(?:\s+as\s+(.+))?', line)
        message = re.fullmatch(r'(\w+)(-+(?:>>?|x|\)))(\w+)\s*:\s*(.*)', line)
        note = re.fullmatch(r'Note over ([^:]+):\s*(.*)', line)
        keyword, _, value = line.partition(" ")
        if actor:
            actors[actor[1]] = Node(actor[2] or actor[1])
        elif message:
            a, arrow, b, label = message.groups()
            for name in (a, b):
                actors.setdefault(name, Node(name))
            events.append((tuple(conditions), Edge(a, b, label, arrow)))
        elif note:
            names = [key.strip() for key in note[1].split(",")]
            owner = " · ".join(BREAK.split(actors.get(key, Node(key)).label)[0] for key in names)
            events.append((tuple(conditions), owner + " — " + note[2]))
        elif keyword in ("alt", "opt", "par", "loop"):
            conditions.append({"alt": "조건", "opt": "선택", "par": "병렬", "loop": "반복"}[keyword] + " · " + value)
        elif keyword in ("else", "and") and conditions:
            conditions[-1] = ("다른 경우" if keyword == "else" else "병렬") + (" · " + value if value else "")
        elif keyword == "end" and conditions:
            conditions.pop()
        else:
            raise Unsupported(line)
    if conditions or not events:
        raise Unsupported("sequence")
    return actors, events


def parse(source):
    lines = [s.strip() for s in source.splitlines() if s.strip() and not s.strip().startswith("%%")]
    if not lines:
        raise Unsupported("empty")
    kind = lines[0].split()[0]
    if kind == "flowchart":
        return flow(lines[1:])
    if kind == "stateDiagram-v2":
        return states(lines[1:])
    if kind == "sequenceDiagram":
        return sequence(lines[1:])
    raise Unsupported(kind)


# 라벨은 HTML로 실행하지 않는다. Mermaid의 명시적인 줄바꿈만 허용한다.
def lines_of(text):
    def entity(m):
        number = int(m[1])
        return chr(number) if 0 < number <= 0x10ffff and not 0xd800 <= number <= 0xdfff else m[0]

    text = re.sub(r'#(\d{1,7});', entity, text)
    return [escape(s.strip()) for s in BREAK.split(text) if s.strip()]


def label(text):
    return "<br>".join(lines_of(text))


def box(item, primary=False):
    parts = lines_of(item.label)
    if not parts:
        raise Unsupported("empty node")
    if len(parts) == 1 and parts[0].count(" · ") == 1:
        name, detail = parts[0].split(" · ")
        if re.match(r'[\d.:]+(?:MiB|KiB|GiB|MB|GB|ms|초|개|번)\b', detail) or " " in detail:
            parts = [name, detail]
    title, *rest = parts
    detail = f'<small>{"<br>".join(rest)}</small>' if rest else ""
    tone = " dv-external" if item.external else " dv-focus" if primary else ""
    return f'<div class="dv-box{tone}"><b>{title}</b>{detail}</div>'


def connector(edge, reverse=False):
    # 시퀀스의 -->>는 응답, 구조도의 -.->는 점선이다. ---에는 방향이 없다.
    arrow = edge.arrow
    start, end = arrow.startswith("<"), arrow.endswith((">", ")", "x"))
    if reverse:
        start, end = end, start
    meaning = {(False, False): "연결", (True, True): "양방향",
               (True, False): "앞쪽으로", (False, True): "다음으로"}[start, end]
    types = "dv-link"
    if start:
        types += " dv-left"
    if end:
        types += " dv-right"
    if "." in arrow or arrow in ("-->>", "--x", "--)"):
        types += " dv-dotted"
    if arrow.endswith("x"):
        types += " dv-stop"
        meaning = "전달 중단"
    if not edge.label:
        types += " dv-short"
    elif re.search(r"[\w.:-]{12,}", edge.label, re.ASCII):
        types += " dv-long"
    return (f'<div class="{types}"><span>{label(edge.label)}</span>'
            f'<i aria-label="{meaning}" role="img"></i></div>')


def common_scope(graph, keys):
    result = []
    for names in zip(*(graph.nodes[k].groups for k in keys)):
        if len(set(names)) != 1:
            break
        result.append(names[0])
    return result


def surround(graph, keys, content, depth=0):
    for name in reversed(common_scope(graph, keys)[depth:]):
        heading = label(graph.groups[name].label)
        content = (f'<div class="dv-group"><div class="dv-boundary">{heading}</div>'
                   f'{content}</div>')
    return content


def chain(graph, keys, edges, depth=0):
    """경계를 공유하는 연속 노드는 한 점선 안에 넣고, 바깥을 잇는 선은 그 밖에 둔다."""
    common = len(common_scope(graph, keys))
    children = []
    index = 0
    while index < len(keys):
        if index and edges:
            children.append(connector(edges[index - 1]))
        end = index + 1
        node = graph.nodes[keys[index]]
        if len(node.groups) > common:
            prefix = node.groups[:common + 1]
            while end < len(keys) and graph.nodes[keys[end]].groups[:common + 1] == prefix:
                end += 1
        if end > index + 1:
            inner = chain(graph, keys[index:end], edges[index:end - 1], common)
            children.append(f'<div class="dv-span" style="--span:{2*(end-index)-1}">{inner}</div>')
        else:
            focus = bool(edges) and 0 < index < len(keys) - 1
            children.append(surround(graph, [keys[index]], box(node, focus), common))
        index = end
    content = '<div class="dv-chain">' + "".join(children) + '</div>'
    return surround(graph, keys, content, depth)


def fork(graph, edges, outward):
    root = edges[0].start if outward else edges[0].end
    leaves = [e.end if outward else e.start for e in edges]
    keys = [root] + leaves
    depth = len(common_scope(graph, keys))
    shared = len(common_scope(graph, leaves))
    head = surround(graph, [root], box(graph.nodes[root], True), depth)
    rows = []
    for key, edge in zip(leaves, edges):
        branch = surround(graph, [key], box(graph.nodes[key]), shared)
        rows.append(f'<div class="dv-branch">{connector(edge)}{branch}</div>')
    direction = "" if outward else " dv-in"
    branches = surround(graph, leaves, f'<div class="dv-branches">{"".join(rows)}</div>', depth)
    content = f'<div class="dv-fork{direction}">{head}<div class="dv-leaves">{branches}</div></div>'
    return surround(graph, keys, content)


def routes(graph):
    """원본의 모든 선을 정확히 한 번 쓴다. 끊긴 노드를 임의의 경로로 잇지 않는다."""
    remaining = list(graph.edges)
    while remaining:
        first = remaining[0]
        if first.start == first.end:
            remaining.pop(0)
            node = graph.nodes[first.start]
            inner = box(node, True) + f'<div class="dv-note">↻ {label(first.label)}</div>'
            yield surround(graph, [first.start], inner)
            continue
        # 같은 출발지에서 갈라지거나 같은 목적지에서 만나는 경우
        for outward in (True, False):
            branches = [e for e in remaining if e.start != e.end and
                        (e.start == first.start if outward else e.end == first.end)]
            if len(branches) > 1:
                chosen = branches[:3]
                for e in chosen:
                    remaining.remove(e)
                yield fork(graph, chosen, outward)
                break
        else:
            keys, path = [first.start], []
            current = first
            while current is not None:
                remaining.remove(current)
                keys.append(current.end)
                path.append(current)
                following = [e for e in remaining if e.start == keys[-1] and e.end not in keys]
                if len(following) != 1 or len(keys) >= 4 or not current.arrow.endswith(">"):
                    break
                current = following[0]
                if len(keys) == 3 and (sum(len(graph.nodes[k].label) for k in keys) > 45 or
                                       sum(len(e.label) for e in path + [current]) > 34):
                    break
            yield chain(graph, keys, path)
    connected = {k for e in graph.edges for k in (e.start, e.end)}
    unlinked = [k for k in graph.nodes if k not in connected]
    for i in range(0, len(unlinked), 3):
        yield chain(graph, unlinked[i:i + 3], [])


def exchanges(actors, events):
    """요청과 응답을 같은 두 상자 사이에서 읽는다. 분기, 반복, 메모를 넘겨 합치지 않는다."""
    cursor = 0
    while cursor < len(events):
        condition, first = events[cursor]
        cursor += 1
        if isinstance(first, str):
            yield (condition, f'<div class="dv-note">{label(first)}</div>')
            continue
        a, b = first.start, first.end
        if a == b:
            mark = "×" if first.arrow.endswith("x") else "↻"
            content = (f'<div class="dv-self">{box(actors[a])}'
                       f'<span>{mark} {label(first.label)}</span></div>')
        else:
            links = [connector(first)]
            while cursor < len(events) and len(links) < 3:
                next_condition, message = events[cursor]
                if (condition != next_condition or isinstance(message, str) or
                        {message.start, message.end} != {a, b}):
                    break
                links.append(connector(message, message.start != a))
                cursor += 1
            content = (f'<div class="dv-exchange">{box(actors[a])}'
                       f'<div class="dv-messages">{"".join(links)}</div>{box(actors[b], True)}</div>')
        yield condition, content


def panels(parsed):
    if isinstance(parsed, Graph):
        # 같은 공간의 독립적인 두세 쌍은 비교 대상을 한 화면에 둔다.
        pairs = [(e.start, e.end) for e in parsed.edges]
        if (2 <= len(pairs) <= 3 and len(parsed.nodes) == 2 * len(pairs)
                and all(e.arrow == "---" and not e.label for e in parsed.edges)
                and {name for pair in pairs for name in pair} == set(parsed.nodes)
                and len({node.groups for node in parsed.nodes.values()}) == 1):
            rows = "".join(f'<div class="dv-pair">{box(parsed.nodes[a], True)}'
                           f'{connector(e)}{box(parsed.nodes[b])}</div>'
                           for (a, b), e in zip(pairs, parsed.edges))
            return [surround(parsed, list(parsed.nodes), f'<div class="dv-pairs">{rows}</div>')]
        paths = list(routes(parsed))
        if not paths:
            raise Unsupported("empty graph")
        # 여러 갈래가 이미 모인 그림은 한 번에 한 묶음만 보인다.
        groups = []
        for path in paths:
            if groups and "dv-fork" not in path + groups[-1] and (groups[-1] + path).count('class="dv-box') <= 5:
                groups[-1] += path
            else:
                groups.append(path)
        return groups
    groups, previous = [], None
    count = 0
    for condition, item in exchanges(*parsed):
        note = item.startswith('<div class="dv-note">')
        if condition != previous or (not note and count >= 3):
            heading = " · ".join(label(s) for s in condition)
            groups.append(f'<div class="dv-condition">{heading}</div>' if heading else "")
            previous, count = condition, 0
        groups[-1] += item
        count += int(not note)
    return groups


# reading.py가 적용한 크기 설정과 원본 번호를 상세 보기에 그대로 남긴다.
CAPTION = (r'<p><strong>그림 (?P<ref>[\w-]+)\. (?P<kind>물리 구조|논리 구조|동작 흐름|상태 변화): '
           r'(?P<title>[^\n]+?)</strong></p>')
FIGURE = re.compile(CAPTION + r'\s*(?P<original>(?P<frame><div class="reading-figure">)?'
                    r'<pre class="mermaid"><code>(?P<source>.*?)</code></pre>(?(frame)</div>))', re.S)
ILLUSTRATION = re.compile(r'(?P<images><p><img [^>]*class="reading-wide"[^>]*>\s*'
                          r'<img [^>]*class="reading-narrow"[^>]*></p>)\s*' + CAPTION)


def heading(m):
    return (f'<div class="dv-title">{m["title"]}</div>'
            f'<div class="dv-kind">{m["kind"]}</div>')


def diagram(match):
    try:
        parsed = parse(unescape(match["source"]))
        parts = panels(parsed)
    except Unsupported:
        return match[0]

    slides = "".join(f'<div class="dv-part">{content}</div>' for content in parts)
    controls = ""
    if len(parts) > 1:
        controls = ('<div class="dv-controls" role="group" aria-label="그림 탐색" hidden>'
                    '<button type="button" aria-label="이전 그림">‹</button>'
                    f'<span aria-live="polite" aria-atomic="true">1 / {len(parts)}</span>'
                    '<button type="button" aria-label="다음 그림">›</button></div>')
    return ('<div class="diagram-view">'
            f'<div class="dv-frame">{controls}{heading(match)}{slides}</div>'
            '<details class="dv-original"><summary>Mermaid 원본 '
            '<span class="dv-open">보기</span><span class="dv-close">접기</span></summary>'
            f'<div class="dv-reference">그림 {match["ref"]} · {match["kind"]}</div>'
            f'{match["original"]}</details></div>')


def on_page_content(html, **kwargs):
    """원본을 표시할 수 없는 환경에서도 요약 도식은 HTML과 CSS만으로 읽을 수 있다."""
    html = ILLUSTRATION.sub(lambda m: '<div class="diagram-view"><div class="dv-frame dv-art">'
                            + heading(m) + m["images"] + '</div></div>', html)
    return FIGURE.sub(diagram, html)
