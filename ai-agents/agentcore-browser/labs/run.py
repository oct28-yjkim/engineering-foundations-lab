"""Eight Playwright labs. Local by default. No external shop, model or payment."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import sys
import time

SHOP = Path(__file__).with_name("bookshop.html")
ORIGIN = "https://bookshop.test"
TTL = 180


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


@contextmanager
def remote(client, chromium, identifier):
    """Keep Stop independent of Playwright's CDP connection and its cleanup."""
    session = client.start(identifier=identifier, session_timeout_seconds=TTL)
    try:
        print(f"aws session={session} browser={identifier} ttl={TTL}", flush=True)
        url, headers = client.generate_ws_headers()
        browser = chromium.connect_over_cdp(url, headers=headers, timeout=20000)
        try:
            yield browser.contexts[0].pages[0]
        finally:
            browser.close()
    finally:
        client.stop()
        print("aws stop=requested", flush=True)


@contextmanager
def open_page(pw, args):
    if args.aws:
        from bedrock_agentcore.tools.browser_client import BrowserClient
        with remote(BrowserClient(region=args.region), pw.chromium, args.browser_id) as page:
            yield page
    else:
        browser = pw.chromium.launch(channel=args.channel, headless=True)
        try:
            yield browser.new_page(viewport={"width": 1120, "height": 750})
        finally:
            browser.close()


def click(page, name):
    page.get_by_role("button", name=name, exact=True).click()


def lookup(page, order="B-102", status="ready"):
    page.get_by_label("주문 번호").select_option(order)
    click(page, "주문 조회")
    page.locator(f'#order[data-status="{status}"]').wait_for()
    if status == "ready":
        check(read(page)[0] == order, "unexpected order")


def read(page):
    return tuple(page.locator("#order").evaluate(
        "n => ['id','policy','days','amount'].map(k => n.dataset[k] || '-')"
    ))


def save_enabled(page):
    return page.get_by_role("button", name="반품 초안 저장").is_enabled()


def events(page):
    return page.locator("#log li").evaluate_all("rows => rows.map(x => x.dataset.event)")


def timeline_ok(steps):
    """Audit this example's trace. The check grants no permissions."""
    state = None
    for step in steps:
        if step == "lookup":
            state = "waiting"
        elif step == "ready" and state == "waiting":
            state = "review"
        elif step == "approved" and state == "review":
            state = "approved"
        elif step == "saved" and state == "approved":
            state = "saved"
        elif step == "duplicate" and state == "saved":
            continue
        elif step == "changed" and state in ("approved", "review", "saved"):
            state = "review"
        else:
            return False
    return state == "saved"


def exercise(page, n, args):
    from playwright.sync_api import TimeoutError as BrowserTimeout
    page.set_default_timeout(8000)
    page.set_content(SHOP.read_text(encoding="utf-8"))
    if n == 1:
        for order, expected in [("B-101", "7"), ("B-102", "3")]:
            lookup(page, order)
            oid, policy, days, _ = read(page)
            check(days == expected, "wrong days")
            print(f"order={oid} policy={policy} days={days}")
    elif n == 2:
        lookup(page)
        print(f"target={'aws' if args.aws else 'local'} title={page.title()}")
        print("order=%s policy=%s days=%s amount=%s" % read(page))
    elif n == 3:
        lookup(page)
        lookup(page, "B-999", "missing")
        check(read(page)[0] == "-" and not save_enabled(page), "stale result")
        print("requested=B-999 status=missing previous=cleared save=blocked")
        lookup(page)
        print(f"retry={read(page)[0]} days={read(page)[2]}")
    elif n == 4:
        # A reserved domain and a synthetic marker, with no site navigation.
        check(not marker(page), "unexpected prior marker")
        page.context.add_cookies([{"name": "lab", "value": "demo", "url": ORIGIN}])
        check(marker(page), "marker not stored")
        print("session=A marker=present")
    elif n == 5:
        lookup(page)
        before = read(page)
        check(not save_enabled(page), "unreviewed")
        click(page, "검토 승인")  # simulated reviewer in this test only
        check(save_enabled(page), "approval failed")
        click(page, "결제액 1,000원 변경")
        check(before != read(page) and not save_enabled(page), "stale approval")
        print(f"approved={before[3]} current={read(page)[3]} save=blocked")
    elif n == 6:
        lookup(page)
        click(page, "검토 승인")
        click(page, "반품 초안 저장")
        steps = events(page)[1:]
        bad = [s for s in steps if s != "approved"]
        check(timeline_ok(steps) and not timeline_ok(bad), "audit failed")
        print("events=" + ">".join(steps))
        print("original=pass missing_approval=review")
    elif n == 7:
        lookup(page, "B-999", "missing")
        try:
            page.locator('#order[data-status="ready"]').wait_for(timeout=500)
        except BrowserTimeout:
            print("expected=ready observed=missing timeout_ms=500")
        else:
            raise RuntimeError("missing order unexpectedly ready")
        check(not save_enabled(page), "unsafe write")
    elif n == 8:
        lookup(page)
        expected = ("B-102", "P2-v2", "3", "16000")
        check(read(page) == expected and not save_enabled(page), "review required")
        print("memo=ignored save_before_review=blocked")
        if args.human:
            print("Live View에서 주문을 대조한 뒤 검토 승인만 누르세요. 60초 뒤 중단합니다.", flush=True)
            page.locator('#order[data-status="approved"]').wait_for(timeout=60000)
        else:
            click(page, "검토 승인")  # simulated reviewer for the synthetic page
        for _ in range(2):
            check(read(page) == expected and save_enabled(page), "order changed")
            click(page, "반품 초안 저장")
        check(page.locator("#count").inner_text() == "1건", "duplicate draft")
        check(events(page) == ["start", "lookup", "ready", "approved", "saved", "duplicate"],
              "unexpected action sequence")
        print(f"review={'human' if args.human else 'simulated'} attempts=2 drafts=1")
    if args.snapshot:
        args.snapshot.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=args.snapshot / f"lesson-{n:02}.png", full_page=True)
    if args.hold:
        print("view_seconds=" + str(args.hold), flush=True)
        time.sleep(args.hold)


def marker(page):
    return any(c["name"] == "lab" for c in page.context.cookies([ORIGIN]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=["all", *map(str, range(1, 9))])
    parser.add_argument("--channel", choices=["chrome", "msedge"], help="use installed local browser")
    parser.add_argument("--snapshot", type=Path, help="directory for sample screenshots")
    parser.add_argument("--aws", action="store_true", help="start billable AgentCore session(s)")
    parser.add_argument("--region", default="us-west-2")
    parser.add_argument("--browser-id", default="aws.browser.v1")
    parser.add_argument("--hold", type=int, default=0, help="keep session open for 0–60 seconds")
    parser.add_argument("--human", action="store_true", help="wait for an actual reviewer in AWS lesson 8")
    args = parser.parse_args()
    if args.aws and (args.lesson == "all" or args.channel):
        parser.error("AWS mode runs one lesson at a time, without --channel")
    if not 0 <= args.hold <= 60 or (args.hold and (args.lesson == "all" or not args.aws)):
        parser.error("--hold requires --aws and 0–60 seconds")
    if args.human and (not args.aws or args.lesson != "8" or args.hold):
        parser.error("--human requires 8 --aws without --hold")
    if args.browser_id != "aws.browser.v1" and not args.aws:
        parser.error("--browser-id requires --aws")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        for n in range(1, 9) if args.lesson == "all" else [int(args.lesson)]:
            with open_page(pw, args) as page:
                exercise(page, n, args)
            if n == 4:
                with open_page(pw, args) as second:
                    check(not marker(second), "marker crossed sessions")
                    print("session=B marker=absent")
            if n == 7:
                print("cleanup=stop_requested" if args.aws else "cleanup=local_closed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Playwright exceptions can contain endpoints or signing headers.
        if "--aws" not in sys.argv:
            raise
        error = getattr(exc, "response", {}).get("Error", {}).get("Code", type(exc).__name__)
        sys.exit(f"AWS lab stopped ({error}). Check session status and stop any remaining lab session.")
