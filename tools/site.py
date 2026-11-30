"""新版網站：共用樣式與頁首導覽，每頁只放重點。
用法：在 repo 根目錄 python3 tools/site.py tools/pages .
      python3 tools/site.py --selftest   （連到不存在的頁面必須被擋下）
頁面檔：第一行 JSON {"out","title","nav","kicker","h1","lead"}，之後是 HTML 內文。
"""
import json, pathlib, re, sys

SITE_NAV = [("index.html", "首頁"), ("life_0_18.html", "0～18 歲"), ("life_25_65.html", "25～65 歲"),
            ("life_65plus.html", "65 歲以上"), ("basics.html", "閒錢怎麼投"), ("qa_counterview.html", "要小心的說法"), ("etf_pick.html", "高股息 ETF 怎麼選")]

CSS = """
:root{--bg:#f6f5f1;--card:#ffffff;--fg:#1d2320;--muted:#5d6762;--line:#e4e2da;
--pri:#1f7a5c;--pri-d:#155c45;--pri-bg:#e7f3ee;--warn:#9a5b00;--warn-bg:#fff6e5;--warn-line:#f1d29a;
--bad:#b3261e;--bad-bg:#fdecea;--c1:#2f6fb3;--c1-bg:#e8f0fa;--c2:#1f7a5c;--c2-bg:#e7f3ee;--c3:#b4572b;--c3-bg:#fbeee6;
--sh:0 1px 2px rgba(20,30,25,.05),0 4px 14px rgba(20,30,25,.06);--r:16px}
@media (prefers-color-scheme:dark){:root{--bg:#141816;--card:#1d2220;--fg:#e9ece9;--muted:#a3ada7;--line:#2e3532;
--pri:#5cc59d;--pri-d:#7fd6b3;--pri-bg:#1d3029;--warn:#f0b75a;--warn-bg:#2d2618;--warn-line:#5a4a26;--bad:#ff8a80;--bad-bg:#3a2220;
--c1:#7fb0e6;--c1-bg:#1c2a3a;--c2:#5cc59d;--c2-bg:#1d3029;--c3:#eb9a72;--c3-bg:#3a261d;--sh:none}}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:70px}
body{margin:0;background:var(--bg);color:var(--fg);font:20px/1.8 "PingFang TC","Microsoft JhengHei","Noto Sans TC",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--pri)}
.wrap{max-width:880px;margin:0 auto;padding:0 18px}
header.top{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
header.top .wrap{display:flex;gap:4px;align-items:center;height:58px;overflow-x:auto;scrollbar-width:none}
header.top .brand{font-weight:700;color:var(--fg);text-decoration:none;margin-right:10px;white-space:nowrap}
header.top a.nav{color:var(--muted);text-decoration:none;padding:6px 12px;border-radius:999px;white-space:nowrap;font-size:16px}
header.top a.nav.on{background:var(--pri-bg);color:var(--pri-d);font-weight:600}
.hero{padding:30px 0 18px}
a.back{display:inline-block;margin-top:22px;padding:8px 16px;border-radius:999px;background:var(--card);border:1px solid var(--line);color:var(--pri-d);text-decoration:none;font-weight:700;font-size:18px}
a.back:hover,a.back:focus-visible{border-color:var(--pri);outline:none}
.kicker{display:inline-block;font-size:14px;font-weight:700;letter-spacing:.08em;color:var(--pri);background:var(--pri-bg);padding:4px 12px;border-radius:999px}
h1{font-size:38px;line-height:1.3;margin:14px 0 10px;letter-spacing:-.01em}
.lead{color:var(--muted);font-size:21px;margin:0}
.key{margin:22px 0 8px;background:var(--pri);color:#fff;border-radius:var(--r);padding:22px 24px;font-size:23px;line-height:1.65;box-shadow:var(--sh)}
.key b{color:#fff;text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px}
@media (prefers-color-scheme:dark){.key{background:var(--pri-bg);color:var(--fg)}.key b{color:var(--pri-d)}}
section{margin:42px 0}
h2{font-size:27px;margin:0 0 14px;display:flex;align-items:center;gap:12px;line-height:1.35}
h2 .n{flex:none;width:36px;height:36px;border-radius:50%;background:var(--pri);color:#fff;font-size:18px;display:flex;align-items:center;justify-content:center}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:20px 22px;box-shadow:var(--sh)}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
.grid .card h3{margin:0 0 8px;font-size:21px}
.grid .card p{margin:0;color:var(--muted);font-size:18.5px}
.tag{display:inline-block;font-size:13px;font-weight:700;padding:2px 10px;border-radius:999px;margin-bottom:8px}
.t-good{background:var(--pri-bg);color:var(--pri-d)}.t-warn{background:var(--warn-bg);color:var(--warn)}
.steps{list-style:none;padding:0;margin:0;counter-reset:s}
.steps li{counter-increment:s;position:relative;padding:14px 18px 14px 66px;background:var(--card);border:1px solid var(--line);border-radius:14px;margin:10px 0}
.steps li::before{content:counter(s);position:absolute;left:16px;top:14px;width:34px;height:34px;border-radius:50%;background:var(--pri-bg);color:var(--pri-d);font-weight:700;display:flex;align-items:center;justify-content:center}
.ticks{list-style:none;padding:0;margin:0}
.ticks li{position:relative;padding:8px 0 8px 34px}
.ticks li::before{content:"✓";position:absolute;left:4px;top:8px;color:var(--pri);font-weight:700}
.ticks.no li::before{content:"✕";color:var(--bad)}
.warn{background:var(--warn-bg);border:1px solid var(--warn-line);border-radius:var(--r);padding:18px 22px}
.warn h3{margin:0 0 6px;color:var(--warn);font-size:19px}
.months{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}
@media (max-width:560px){.months{grid-template-columns:repeat(3,1fr)}}
.m{border-radius:12px;padding:10px 6px;text-align:center;font-weight:700;line-height:1.35}
.m small{display:block;font-weight:600;font-size:15px;opacity:.85}
.e1{background:var(--c1-bg);color:var(--c1)}.e2{background:var(--c2-bg);color:var(--c2)}.e3{background:var(--c3-bg);color:var(--c3)}
.legend{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:12px;font-size:16px;color:var(--muted)}
.legend span::before{content:"";display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px;background:currentColor}
.legend .e1,.legend .e2,.legend .e3{background:none}
table{width:100%;border-collapse:collapse;font-size:19px}
th,td{padding:12px 14px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:16px;color:var(--muted);font-weight:600}
tr:last-child td{border-bottom:0}
.tbl{background:var(--card);border:1px solid var(--line);border-radius:var(--r);overflow:hidden;box-shadow:var(--sh)}
.tbl.num td{white-space:nowrap}@media (max-width:560px){th,td{padding:10px 8px}}
.big{font-size:28px;font-weight:800;color:var(--pri-d)}
.note{font-size:17px;color:var(--muted);margin:10px 0 0}
.pagecards{display:grid;gap:16px;grid-template-columns:repeat(2,1fr)}@media (max-width:640px){.pagecards{grid-template-columns:1fr}header.top .brand{display:none}}
a.pc{display:block;text-decoration:none;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:22px;box-shadow:var(--sh);transition:transform .15s,border-color .15s}
a.pc:hover,a.pc:focus-visible{transform:translateY(-2px);border-color:var(--pri);outline:none}
a.pc .ic{font-size:34px;line-height:1}
a.pc h3{margin:10px 0 6px;font-size:23px}
a.pc p{margin:0;color:var(--muted);font-size:18.5px}
a.pc .go{display:inline-block;margin-top:12px;color:var(--pri);font-weight:700;font-size:16px}
.entries{display:flex;flex-direction:column;gap:14px}
a.entry{display:flex;align-items:center;gap:18px;text-decoration:none;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:18px 20px;box-shadow:var(--sh);transition:transform .15s,border-color .15s}
a.entry:hover,a.entry:focus-visible{transform:translateY(-2px);border-color:var(--pri);outline:none}
a.entry .age{flex:none;width:104px;text-align:center;border-radius:14px;padding:12px 4px;font-weight:800;font-size:24px;line-height:1.2;white-space:nowrap}
a.entry .age small{display:block;font-size:13.5px;font-weight:600;opacity:.85;margin-top:2px}
a.entry .tx{flex:1;min-width:0}
a.entry h3{margin:0 0 4px;font-size:22px}
a.entry p{margin:0;color:var(--muted);font-size:17.5px;line-height:1.6}
a.entry .arr{flex:none;font-size:26px;color:var(--pri)}
.a1{background:var(--c1-bg);color:var(--c1)}.a2{background:var(--c2-bg);color:var(--c2)}.a3{background:var(--c3-bg);color:var(--c3)}.a0{background:var(--bg);color:var(--muted);border:1px solid var(--line)}
.sub{font-size:18px;color:var(--muted);font-weight:700;margin:30px 0 12px}
@media (max-width:560px){a.entry{gap:14px;padding:16px}a.entry .age{width:92px;font-size:21px}a.entry h3{font-size:20px}a.entry .arr{display:none}}
footer{margin-top:56px;border-top:1px solid var(--line);padding:24px 0 40px;color:var(--muted);font-size:17px}
footer p{margin:6px 0}
@media (max-width:560px){body{font-size:19px}h1{font-size:31px}h2{font-size:24px}.key{font-size:21px;padding:18px}}
"""


def render(path: pathlib.Path) -> tuple[str, str]:
    head, body = path.read_text(encoding="utf-8").split("\n", 1)
    h = json.loads(head)
    back = "" if h["out"] == "index.html" else '<a class="back" href="index.html">‹ 回首頁</a>'
    for href in re.findall(r'href="([\w.-]+\.html)"', body):
        if href not in {x for x, _ in SITE_NAV}:
            raise SystemExit(f"{path.name}: 連到不存在的頁面 {href}")
    page = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h['title']}</title>
<style>{CSS}</style>
</head>
<body>
<main class="wrap">
{back}
<div class="hero"><span class="kicker">{h['kicker']}</span><h1>{h['h1']}</h1><p class="lead">{h['lead']}</p></div>
{body}
</main>
<footer><div class="wrap">
<p>這裡是整理給家人看的一般觀念，不是投資建議；買什麼、買多少，請自己決定。</p>
<p>數字以 2026-11 為準；ETF 配息月份與金額以各投信公告為準。</p>
</div></footer>
</body>
</html>
"""
    return h["out"], page


def selftest() -> None:
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    head = '{"out":"index.html","title":"t","kicker":"k","h1":"h","lead":"l"}\n'
    (d / "good.page.html").write_text(head + '<a href="life_65plus.html">x</a>', encoding="utf-8")
    (d / "bad.page.html").write_text(head + '<a href="dip_research_report.html">x</a>', encoding="utf-8")
    ok = "life_65plus.html" in render(d / "good.page.html")[1]
    print("good: PASS" if ok else "good: FAIL")
    try:
        render(d / "bad.page.html"); print("bad 連到已刪除的頁面: FAIL（沒被擋下）"); ok = False
    except SystemExit as e:
        print(f"bad 連到已刪除的頁面: PASS（擋下：{e}）")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        selftest()
    src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    pages = [render(f) for f in sorted(src.glob("*.page.html"))]   # 全部通過才寫檔
    names = [n for n, _ in pages]
    missing = [href for href, _ in SITE_NAV if href not in names]
    if missing:
        raise SystemExit(f"導覽列有頁面沒有來源檔：{missing}")
    for name, page in pages:
        (out / name).write_text(page, encoding="utf-8")
        print("wrote", name, len(page))
