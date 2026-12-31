"""コミットなどの活動の数だけ旅人が道を進む絵(stats/steps.svg)を書き出す。GitHub Actions から毎日動かす。"""
import base64, datetime, json, os, pathlib, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
USER = os.environ.get("USER_LOGIN", "NaokiIshimura")
PLACES = [("town", "灯りの街"), ("leaf", "落ち葉の道"), ("forest", "夜の森"), ("garden", "空の遺跡"), ("water", "水鏡の浅瀬")]
STAGE = 200  # 1つの景色を抜けるのに必要な歩数
LAP = STAGE * len(PLACES)
W, H, TILE = 840, 270, 168


def ask(query):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-steps"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.load(r)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]["user"]


def count():
    """これまでの合計と、この7日間の歩数を返す。"""
    calendar = "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}"
    first = ask('{user(login:"%s"){contributionsCollection{contributionYears %s}}}' % (USER, calendar))["contributionsCollection"]
    years = " ".join(
        'y%d:contributionsCollection(from:"%d-01-01T00:00:00Z",to:"%d-12-31T23:59:59Z"){contributionCalendar{totalContributions}}' % (y, y, y)
        for y in first["contributionYears"]
    )
    total = sum(c["contributionCalendar"]["totalContributions"] for c in ask('{user(login:"%s"){%s}}' % (USER, years)).values())
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    week = (today - datetime.timedelta(days=6)).isoformat()
    days = {d["date"]: d["contributionCount"] for w in first["contributionCalendar"]["weeks"] for d in w["contributionDays"]}
    return total, sum(n for d, n in days.items() if d >= week)


def draw(total, week):
    lap, inside = divmod(total, LAP)
    at = inside // STAGE
    x = 24 + (W - 48) * inside / LAP
    font = "font-family=\"'Hiragino Mincho ProN','Yu Mincho','Noto Serif JP',serif\""
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="これまで{total}歩。いまは{PLACES[at][1]}">',
        "<style>@keyframes b{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}@keyframes g{0%,100%{opacity:.25}50%{opacity:.7}}"
        ".t{animation:b 1.6s ease-in-out infinite}.g{animation:g 2.4s ease-in-out infinite}@media (prefers-reduced-motion:reduce){.t,.g{animation:none}}</style>",
        f'<clipPath id="r"><rect width="{W}" height="{H}" rx="12"/></clipPath><linearGradient id="d" x2="0" y2="1"><stop offset=".35" stop-color="#0a0818" stop-opacity="0"/><stop offset="1" stop-color="#0a0818" stop-opacity=".92"/></linearGradient><g clip-path="url(#r)">',
    ]
    for i, (key, name) in enumerate(PLACES):
        data = base64.b64encode((ROOT / "assets/steps" / f"{key}.jpg").read_bytes()).decode()
        out.append(f'<svg x="{i * TILE}" width="{TILE}" height="{H}"><image href="data:image/jpeg;base64,{data}" x="-42" width="252" height="270"/>')
        if i > at:
            out.append(f'<rect width="{TILE}" height="{H}" fill="#0a0818" opacity=".62"/>')
        out.append("</svg>")
    out.append(f'<rect width="{W}" height="{H}" fill="url(#d)"/>')
    for i, (key, name) in enumerate(PLACES):
        out.append(f'<text x="{i * TILE + TILE / 2}" y="26" text-anchor="middle" font-size="14" fill="#fff" stroke="#0a0818" stroke-width="3" paint-order="stroke" opacity="{1 if i <= at else .6}" {font}>{name}</text>')
    out += [
        f'<path d="M24 196H{W - 24}" stroke="#fff" stroke-opacity=".3" stroke-width="3" stroke-linecap="round" stroke-dasharray="1 9"/>',
        f'<path d="M24 196H{x:.1f}" stroke="#ffd58a" stroke-width="3" stroke-linecap="round"/>',
        f'<circle class="g" cx="{x:.1f}" cy="184" r="22" fill="#ffd58a"/>',
        f'<g transform="translate({x:.1f} 196)"><g class="t"><path d="M-7 0C-9-14-6-20 0-22 6-20 9-14 7 0Z" fill="#3b2a5c" stroke="#ffe9c2" stroke-width="1.5"/><circle cy="-25" r="5.5" fill="#ffe9c2"/><path d="M9-16V0" stroke="#ffe9c2" stroke-width="1.5"/><circle cx="9" cy="-17" r="3" fill="#ffb84d"/></g></g>',
        f'<text x="24" y="242" font-size="24" fill="#fff" {font}>これまで {total:,} 歩</text>',
        f'<text x="{W - 24}" y="242" text-anchor="end" font-size="16" fill="#ffe9c2" {font}>この7日間 +{week:,} 歩 ・ {lap + 1}周目</text>',
        "</g></svg>",
    ]
    return "".join(out)


if __name__ == "__main__":
    numbers = tuple(map(int, sys.argv[1:3])) if len(sys.argv) == 3 else count()
    (ROOT / "stats/steps.svg").write_text(draw(*numbers), encoding="utf-8")
    print("steps:", *numbers)
