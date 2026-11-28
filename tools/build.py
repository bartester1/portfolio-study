"""把 body 片段套上 dip_research_report.html 的樣式、導覽與腳本，輸出到 portfolio-study/。
用法：在 repo 根目錄 python3 tools/build.py tools/frag .
      python3 tools/build.py --selftest .   （壞片段必須被擋下）
片段檔第一行是 JSON 標頭：{"out","title","eyebrow","h1","lead","nav":[[id,文字],...],"foot"}
頁內引用一律寫 {{ref:區段id}}，產出時換成「第 N 節」並連到該節；節號依 h3 出現順序自動編。
直接寫「第 N 節」（前面不是「報告」）會被擋下，避免插入章節後引用指錯。
"""
import json, re, sys, pathlib, tempfile


class BuildError(Exception):
    pass


def render(frag_text, name, style, script):
    head, body = frag_text.split("\n", 1)
    h = json.loads(head)
    # 1. h3 依出現順序重新編號
    n = [0]
    def renum(m):
        n[0] += 1
        return f'{m.group(1)}<span class="num">{n[0]}</span>'
    body = re.sub(r'(<h3 id="[^"]+">)<span class="num">\d+</span>', renum, body)
    secs = {m.group(1): m.group(2) for m in re.finditer(r'<h3 id="([^"]+)"><span class="num">(\d+)</span>', body)}
    # 2. 擋下手寫的頁內節次
    for field, txt in (("lead", h["lead"]), ("body", body)):
        raw = [m.group(0) for m in re.finditer(r'(?<!報告)第 \d+ 節', txt)]
        if raw:
            raise BuildError(f"{name}: {field} 有手寫節次 {raw}，請改用 {{{{ref:id}}}}")
    # 3. 換掉 {{ref:id}}
    def ref(m):
        i = m.group(1)
        if i not in secs:
            raise BuildError(f"{name}: 引用的區段不存在 {i}")
        return f'<a href="#{i}">第 {secs[i]} 節</a>'
    body = re.sub(r"\{\{ref:([\w-]+)\}\}", ref, body)
    lead = re.sub(r"\{\{ref:([\w-]+)\}\}", ref, h["lead"])
    if "{{" in body or "{{" in lead:
        raise BuildError(f"{name}: 有沒換掉的 {{{{ }}}}")
    # 4. 導覽錨點要存在
    ids = set(re.findall(r'id="([^"]+)"', body))
    miss = [i for i, _ in h["nav"] if i != "|" and i not in ids]
    if miss:
        raise BuildError(f"{name}: 導覽錨點不存在 {miss}")
    nav = "\n".join(
        '    <span class="sep"></span>' if i == "|" else f'    <a href="#{i}" data-s="{i}">{t}</a>'
        for i, t in h["nav"])
    page = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h['title']}</title>
{style}
<style>@media (max-width:820px){{td.k{{white-space:normal;min-width:6.5em}}table{{min-width:560px}}}}</style>
<style>details.more{{border:1px solid var(--line);border-radius:var(--r);padding:2px 20px;margin:14px 0 8px;background:var(--alt)}}details.more>summary{{cursor:pointer;font-weight:600;color:var(--pri-d);padding:12px 0}}details.more[open]>summary{{border-bottom:1px solid var(--line);margin-bottom:6px}}details.more .tw{{background:#fff}}.tw.plain table{{min-width:0}}</style>
</head>
<body>

<div class="hero">
  <div class="wrap">
    <span class="eyebrow">{h['eyebrow']}</span>
    <h1>{h['h1']}</h1>
    <p class="lead">{lead}</p>
  </div>
</div>

<nav>
  <div class="wrap">
{nav}
  </div>
</nav>

<div class="wrap">
<section>
{body}
</section>
</div>

<footer><div class="wrap">
  <span>{h['h1']}</span>
  <span>{h['foot']}</span>
</div></footer>

<div id="top" title="回到最上面">↑</div>
{script}
</body>
</html>
"""
    return h["out"], page


def load_ref(out):
    ref = (out / "dip_research_report.html").read_text(encoding="utf-8")
    style = ref[ref.find("<style"):ref.find("</style>") + 8]
    script = ref[ref.rfind("<script"):ref.rfind("</script>") + 9]
    if not style.startswith("<style") or not script.startswith("<script"):
        sys.exit("樣式或腳本抽取失敗，不產出")
    return style, script


def selftest(out):
    style, script = load_ref(out)
    head = '{"out":"x.html","title":"t","eyebrow":"e","h1":"h","lead":"l","nav":[["s-a","a"]],"foot":"f"}\n'
    good = head + '<h3 id="s-a"><span class="num">9</span>A</h3><p>見{{ref:s-a}}</p>'
    bad = {
        "引用不存在": head + '<h3 id="s-a"><span class="num">1</span>A</h3><p>見{{ref:s-zz}}</p>',
        "手寫節次": head + '<h3 id="s-a"><span class="num">1</span>A</h3><p>見第 1 節</p>',
        "導覽錨點不存在": head.replace('"s-a"', '"s-b"') + '<h3 id="s-a"><span class="num">1</span>A</h3>',
    }
    fails = 0
    _, page = render(good, "good", style, script)
    ok = '<a href="#s-a">第 1 節</a>' in page and '<span class="num">1</span>' in page
    print("good: 重新編號＋引用", "PASS" if ok else "FAIL"); fails += not ok
    for k, txt in bad.items():
        try:
            render(txt, k, style, script)
            print(f"bad {k}: FAIL（沒被擋下）"); fails += 1
        except BuildError as e:
            print(f"bad {k}: PASS（擋下：{e}）")
    print("FAILS", fails)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    if sys.argv[1] == "--selftest":
        selftest(pathlib.Path(sys.argv[2]))
    src = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
    style, script = load_ref(out)
    pages = []
    try:
        for f in sorted(src.glob("*.frag.html")):
            pages.append(render(f.read_text(encoding="utf-8"), f.name, style, script))
    except BuildError as e:
        sys.exit(f"不產出：{e}")
    for name, page in pages:          # 全部通過才寫檔
        (out / name).write_text(page, encoding="utf-8")
        print("wrote", name, len(page))
