"""강의 단계별 보기 — 1부 · 2부 단계마다 '무엇이 받아지거나 만들어졌고, 어디에 있고, 어떻게 생겼나'를 HTML 한 장으로

    python -X utf8 lecture/make_viewer.py
    → lecture/단계별보기.html  (브라우저로 연다)

* 1부 = work/part1/kospi-charter (11/16 기준, 14사를 지우고 다시 돌린 결과)
* 2부 = work/part2/kospi-charter (12/12 기준으로 다시 돌린 결과 · 작년 판 data/prev_year/2026-11-16)
* '열기' 링크는 이 html 자리(lecture/)에서 본 상대 경로라, 강의 자료를 받은 PC 에 사본이 있으면 그 PC 에서 열린다.
* 파일 내용은 만들 때 읽어 페이지에 넣는다 — 강의 날 reset_set.py 로 14사를 지운 뒤에도 그대로 보인다(링크만 잠시 빈다).
  사본을 다시 돌리면 이 스크립트를 다시 돌린다. 읽기만 하고 사본은 고치지 않는다.
"""
from __future__ import annotations

import csv
import difflib
import html
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import step as ST  # 단계 정의 · 한 것 기록 · 먼저 돌린 결과와 견주기 (같은 폴더)
import viewer_diagrams as VD  # 개괄 · 특이 케이스 도식 (같은 폴더)
from paths import P1, P2, REPO

HERE = Path(__file__).resolve().parent
MINE = "--mine" in sys.argv          # 내 PC 판: 내가 한 단계만, 내 실행 기록으로
OUT = HERE / ("단계별보기_내PC.html" if MINE else "단계별보기.html")
VER_JS = HERE / "단계별보기_내PC.js"  # 내 PC 판의 판 번호 — 열어 둔 페이지가 3초마다 읽어 바뀌면 새로고침한다
LOGDIR = ST.LOGS if MINE else ST.REF  # 단계마다 명령 기록 (run_logs/steps · lecture/ref_logs)
STATE = ST.load_state() if MINE else (json.loads((ST.REF / "state.json").read_text(encoding="utf-8")) if (ST.REF / "state.json").exists() else {})
PAGES = "https://beaten-by-the-market.github.io/case-projects/kospi-charter-lecture/lecture/단계별보기.html"
ZIP_URL = ST.ZIP_URL  # 인수인계 zip (Google Drive)
E = html.escape


# ── 읽기 도우미 ──────────────────────────────────────────────────────────────
def rj(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def rcsv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def rjsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def url(p: Path) -> str:
    # html(lecture/) 에서 본 상대 경로 — 어느 PC 에서든 강의 폴더 안의 사본을 가리킨다
    return quote(os.path.relpath(p, HERE).replace("\\", "/"))


def rel(p: Path, root: Path) -> str:
    try:
        return p.relative_to(root).as_posix()
    except ValueError:
        return Path(os.path.relpath(p, REPO)).as_posix()  # 강의 폴더 기준 (이 PC 경로를 페이지에 남기지 않는다)


def size(n: int) -> str:
    return f"{n:,} B" if n < 1024 else f"{n / 1024:,.0f} KB" if n < 1024 ** 2 else f"{n / 1024 ** 2:,.1f} MB"


def cut(s: str, n: int = 160) -> str:
    return s if len(s) <= n else s[:n] + " …"


def trim(o, depth=0, items=2, slen=160):
    """JSON 을 보여 주기 좋게 줄인다 — 목록은 앞 items 개, 긴 글은 slen 자."""
    if isinstance(o, dict):
        return {k: trim(v, depth + 1, items, slen) for k, v in o.items()}
    if isinstance(o, list):
        out = [trim(v, depth + 1, items, slen) for v in o[:items]]
        if len(o) > items:
            out.append(f"… 외 {len(o) - items:,}개")
        return out
    if isinstance(o, str):
        return cut(o, slen)
    return o


def excerpt(p: Path, keys: list[str], before: int = 3, after: int = 18, maxchars: int = 2600) -> str:
    """keys 중 처음 걸리는 낱말이 있는 줄 앞뒤. 못 찾으면 앞부분."""
    if not p.exists():
        return f"(파일 없음: {p.name})"
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    hit = None
    for k in keys:
        hit = next((i for i, ln in enumerate(lines) if k in ln), None)
        if hit is not None:
            break
    s, e = (max(0, hit - before), hit + after) if hit is not None else (0, before + after)
    body = "\n".join(lines[s:e])
    head = f"… ({s + 1}행부터)\n" if s else ""
    return head + cut(body, maxchars) + ("\n…" if e < len(lines) else "")


def head(p: Path, n: int = 14) -> str:
    return excerpt(p, [], before=0, after=n)


# ── 그리기 도우미 ─────────────────────────────────────────────────────────────
def pre(text: str, cls: str = "") -> str:
    return f'<pre class="{cls}">{E(text)}</pre>'


def jpre(o) -> str:
    return pre(json.dumps(o, ensure_ascii=False, indent=1), "json")


def cell(c: str, v) -> str:
    s = str(v if v is not None else "")
    if c in ("rcept_no", "접수번호") and re.fullmatch(r"\d{14}", s):
        return f'<td><a href="{DART}{s}" target="_blank" rel="noopener">{s}</a></td>'
    return f"<td>{E(cut(s, 120))}</td>"


def table(rows: list[dict], cols: list[str], heads: list[str] | None = None, mark=None) -> str:
    if not rows:
        return '<p class="muted">(행 없음)</p>'
    h = "".join(f"<th>{E(x)}</th>" for x in (heads or cols))
    body = ""
    for r in rows:
        tr = ' class="mark"' if mark and mark(r) else ""
        body += f"<tr{tr}>" + "".join(cell(c, r.get(c, "")) for c in cols) + "</tr>"
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table></div>'


def lk(p: Path, text: str) -> str:
    """내 PC 파일 · 폴더 링크 — 웹 판(GitHub Pages)에는 work/ 가 없어 열리지 않으니 글자만 둔다."""
    return f'<a href="{url(p)}">{text}</a>' if MINE else f'<span class="nolink">{text}</span>'


def listing(d: Path, limit: int = 14) -> str:
    if not d.exists():
        return f'<p class="muted">(폴더 없음: {E(d.name)})</p>'
    items = sorted(d.iterdir(), key=lambda x: (x.is_file(), x.name))
    rows = []
    for x in items[:limit]:
        if x.is_dir():
            n = sum(1 for _ in x.iterdir())
            rows.append(f'<li><span class="ico">📁</span>{lk(x, E(x.name) + "/")} <span class="muted">{n}개</span></li>')
        else:
            rows.append(f'<li><span class="ico">📄</span>{lk(x, E(x.name))} <span class="muted">{size(x.stat().st_size)}</span></li>')
    more = f'<li class="muted">… 외 {len(items) - limit}개</li>' if len(items) > limit else ""
    return f'<ul class="ls">{"".join(rows)}{more}</ul>'


def thumb(p: Path, h: int = 640) -> str:
    """그림을 줄여 페이지 안에 넣는다(data URI) — 미리보기 창 · 다른 컴퓨터 · 세트를 지운 뒤에도 보이게."""
    import base64
    import io
    from PIL import Image
    with Image.open(p) as im:
        im = im.convert("RGB")
        if im.height > h:
            im = im.resize((round(im.width * h / im.height), h))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=72)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def imgs(d: Path, names: list[str], cap: str = "") -> str:
    out = ""
    for n in names:
        p = d / n
        if p.exists():
            out += f'<figure>{lk(p, f"<img src={chr(34)}{thumb(p)}{chr(34)} alt={chr(34)}{E(n)}{chr(34)}>")}<figcaption>{E(n)}</figcaption></figure>'
    return f'<div class="imgs">{out}</div>' + (f'<p class="muted">{E(cap)}</p>' if cap else "")


DART = "https://dart.fss.or.kr/dsaf001/main.do?rcpNo="


def dart_src(path: Path | None) -> list[tuple[str, str]]:
    """카드 파일 · 폴더가 든 공시 폴더에서 DART 원문 주소를 찾는다 (meta.json 또는 폴더 이름의 접수번호)."""
    if path is None:
        return []
    p = path if path.is_dir() else path.parent
    for q in [p, *p.parents][:4]:
        m = q / "meta.json"
        if m.exists():
            try:
                d = json.loads(m.read_text(encoding="utf-8"))
            except Exception:
                d = {}
            if d.get("att_url"):
                return [("정관 원문", d["att_url"]), ("사업보고서", DART + d["rcpNo"])] if d.get("rcpNo") else [("정관 원문", d["att_url"])]
            if d.get("dart_url"):
                return [("소집공고 원문", d["dart_url"])]
        mm = re.fullmatch(r"\d{8}_(\d{14})", q.name)
        if mm and q.parent.parent.name.startswith("agm"):
            return [("소집공고 원문", DART + mm.group(1))]
    return []


def card(title: str, path: Path | None, root: Path | None, body: str, how: str = "", note: str = "", wide: bool = False,
         src: list[tuple[str, str]] | None = None) -> str:
    links, seen, named = [], set(), {u: lab for lab, u in (src or []) if u}  # 같은 주소면 따로 준 이름을 쓴다
    for lab, u in dart_src(path) + (src or []):
        if u and u not in seen:
            seen.add(u)
            links.append(f'<a class="open" href="{E(u)}" target="_blank" rel="noopener">{E(named.get(u, lab))}</a>')
    sl = f'<div class="src"><span>공시 원문</span>{"".join(links)}</div>' if links else ""
    loc = ""
    if path is not None:
        r = rel(path, root) if root else str(path)
        kind = "폴더" if path.is_dir() else "파일"
        opener = (f'<a class="open" href="{url(path)}">{kind} 열기</a>' if MINE
                  else f'<span class="here">{kind}{"는" if kind == "폴더" else "은"} 내 PC 판에서 열린다</span>')
        loc = f'<div class="loc"><code>{E(r)}</code> {opener}</div>'
    hw = f'<div class="how">여는 법 · {how}</div>' if how else ""
    nt = f'<p class="note">{note}</p>' if note else ""
    return f'<div class="card{" wide" if wide else ""}"><h4>{title}</h4>{loc}{sl}{hw}<div class="body">{body}</div>{nt}</div>'


def code(s: str) -> str:
    return f"<code>{E(s)}</code>"


def done(sid: str) -> bool:
    return STATE.get(sid, {}).get("status") == "done"


def logs_of(sid: str) -> list[tuple[str, Path]]:
    """단계의 명령마다 (보이는 명령, 기록 파일)."""
    s = ST.BY[sid]
    cmds = s["cmds"] + s.get("finish", [])
    return [(ST.cmd_text(c), ST.log_path(LOGDIR, s, k, c[0])) for k, c in enumerate(cmds, 1)]


def log_text(sid: str, label: str) -> str:
    """단계 안 명령 기록 하나 (label = STEPS 의 기록 이름)."""
    s = ST.BY[sid]
    for k, c in enumerate(s["cmds"] + s.get("finish", []), 1):
        if c[0] == label:
            p = ST.log_path(LOGDIR, s, k, label)
            return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
    return ""


def result_block(sid: str) -> str:
    s, r = ST.BY[sid], STATE.get(sid, {})
    who = "내 PC" if MINE else "먼저 돌려 본 PC"
    if not r:
        return (f'<div class="res wait"><b>아직 안 한 단계</b> 위 말을 Claude 앱에 입력하면 여기에 내 결과가 나온다. '
                f'<a href="{PAGES}#s{sid}" target="_blank" rel="noopener">먼저 돌린 결과 보기</a></div>') if MINE else ""
    st = {"done": "끝", "failed": "실패", "agents": "서브에이전트 차례"}.get(r.get("status"), r.get("status", ""))
    rows, nsame, ndiff = [], 0, 0
    allc = s["cmds"] + s.get("finish", [])
    for k, (txt, p) in enumerate(logs_of(sid), 1):
        if not p.exists():
            continue
        tail = [x for x in p.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()][-3:]
        badge = ""
        if MINE:
            same, diff = ST.compare(s, k, allc[k - 1][0], p)
            nsame += same == "같음"
            ndiff += same == "다름"
            badge = f' <span class="b {"ok" if same == "같음" else "no" if same == "다름" else ""}">먼저 돌린 결과와 {same}</span>'
            if diff:
                tail += ["", "─ 먼저 돌린 결과와 다른 줄 ─"] + [("먼저 돌린 결과 " if x[0] == "-" else "내 PC ") + x[1:] for x in diff]
        sec = next((c["sec"] for c in r.get("cmds", []) if c["cmd"] == txt), None)
        rows.append(f'<div class="cmd"><code>{E(txt)}</code>{badge} <span class="muted">{"" if sec is None else f"{sec:.0f}초"}</span>'
                    f'{pre(chr(10).join(tail), "tail")}</div>')
    head = f'<b>{who} · {st}</b> {E(r.get("at", ""))} · {r.get("sec", 0):.0f}초'
    if MINE and (nsame or ndiff):
        head += f' · 먼저 돌린 결과와 <span class="b {"ok" if not ndiff else "no"}">같음 {nsame} · 다름 {ndiff}</span>'
    if r.get("agents"):
        head += " · 서브에이전트: " + E(" / ".join(r["agents"]))
    return f'<details class="res"{" open" if MINE else ""}><summary>{head}</summary>{"".join(rows)}</details>'


def step(sid: str, cards_fn=None, tip: str = "") -> str:
    s = ST.BY[sid]
    runs = " → ".join(code(ST.cmd_text(c)) for c in s["cmds"])
    if s["kind"] == "agent":
        runs += " → <b>서브에이전트</b> → " + " → ".join(code(ST.cmd_text(c)) for c in s["finish"])
    say = s["say"]
    sb = (f'<div class="say"><span class="lab">Claude 앱에 입력</span><span class="q">{E(say)}</span>'
          f'<button type="button" class="cp" data-t="{E(say)}">복사</button></div>')
    tp = f'<p class="tip">{tip}</p>' if tip else ""
    body = ""
    if cards_fn and (done(sid) or not MINE):
        try:
            body = "".join(cards_fn())
        except Exception as e:  # 파일이 아직 없거나 꼴이 다름
            body = f'<p class="muted">(이 단계의 결과 파일을 읽지 못했다: {E(type(e).__name__)} {E(str(e)[:160])})</p>'
    elif cards_fn and MINE:
        body = '<p class="muted">이 단계를 하면 받은 파일 · 표가 여기에 나온다.</p>'
    return (f'<section id="s{sid}"><h3><span class="num">{sid}</span>{E(s["title"])}</h3>{sb}'
            f'<div class="does"><b>하는 일</b><span>{s["does"]}</span></div>'
            f'<div class="runs"><b>돌리는 것</b><span>{runs}</span></div>{tp}{result_block(sid)}'
            f'<div class="cards">{body}</div></section>')


def static(sid: str, num: str, title: str, does: str, cards_fn, gate: str | None = None) -> str:
    """입력 없이 보는 마당 (0 한눈에 · 1부 특이 케이스 · 2-0 기간)."""
    if gate and MINE and not done(gate):
        body = f'<p class="muted">{gate} 단계를 하면 내 결과로 나온다. <a href="{PAGES}#{sid}" target="_blank" rel="noopener">먼저 돌린 결과 보기</a></p>'
    else:
        try:
            body = "".join(cards_fn())
        except Exception as e:
            body = f'<p class="muted">(읽지 못했다: {E(type(e).__name__)} {E(str(e)[:160])})</p>'
    return (f'<section id="{sid}"><h3><span class="num">{num}</span>{title}</h3>'
            f'<div class="does"><b>하는 일</b><span>{does}</span></div><div class="cards">{body}</div></section>')


# ── 0 · 한눈에 ──────────────────────────────────────────────────────────────────
def c_overview() -> list[str]:
    return [
        card("받는 원천 넷", None, None, VD.sources_table(), "",
             "DART 는 둘로 나눠 본다: 인증키로 부르는 <b>OpenDART API</b>(목록 · 소집공고 원문)와 사람이 보는 <b>DART 공시 화면</b>(사업보고서 첨부 정관). Claude 는 API 가 아니라 이 대화에서 서브에이전트로 읽는다."),
        card("데이터가 단계를 거쳐 결과가 되기까지", None, None, VD.legend() + VD.overview(), "",
             "왼쪽이 그 단계에 들어오는 데이터(색 = 원천), 가운데가 단계와 스크립트, 오른쪽이 만드는 파일과 다음에 쓰이는 곳이다. 1 → 7 을 위에서 아래로 내려간다. "
             "<b>첨부 정관 태그</b>(4)는 사업보고서에 붙은 정관 그대로의 판정, <b>지금 태그</b>(7)는 그 뒤 주총에서 바뀐 것까지 반영한 판정이다."),
    ]


# ── 1부 ──────────────────────────────────────────────────────────────────────
R1 = P1
SSET = rcsv(HERE / "lecture_set.csv")
BYN = {r["회사"]: r for r in SSET}
CODES = {r["종목코드"] for r in SSET}


def c1_1():
    return [card("시연 세트 14사", HERE / "lecture_set.csv", HERE.parent,
                 table(SSET, ["순서", "구분", "회사", "종목코드", "정관 형태", "첨부 정관 태그", "지금 태그", "보여 줄 것"]), "엑셀", wide=True),
            card("대시보드로 보기: 세트를 뺀 상태와 다 받은 뒤 (먼저 돌린 결과)", None, None,
                 '<p class="dash"><a class="open" href="site_reset/index.html" target="_blank" rel="noopener">세트를 뺀 대시보드</a><a class="open" href="site_part1/index.html" target="_blank" rel="noopener">1부 결과 대시보드 (다 받은 뒤)</a></p>'
                 "<p>두 화면에서 같은 회사를 검색해 본다. 예: <b>현대모비스</b>는 세트를 뺀 대시보드에서는 '조회 결과가 없습니다', 1부 결과 대시보드에서는 정관no 와 근거 조문이 나온다.</p>",
                 "", "둘 다 먼저 돌려 본 1부 사본의 대시보드(<code>site/</code>)를 <code>lecture/make_site_copy.py</code> 로 복사한 것이다. "
                 "세트를 뺀 쪽은 표에서 14사 행만 뺐고 맨 위 요약 숫자는 다시 세지 않았다.")]


def c1_2():
    R, kakao = R1, BYN["카카오"]
    raw = None
    for f in sorted((R / "data/raw/opendart_list").glob("A001_Y_*.json")):
        j = rj(f)
        it = next((x for x in j.get("list", []) if x["rcept_no"] == kakao["접수번호"]), None)
        if it:
            raw = (f, {k: j[k] for k in ("status", "message", "page_no", "total_count", "total_page") if k in j} | {"list": ["…", it, "…"]})
            break
    ar, kc = rcsv(R / "data/final/annual_reports.csv"), rcsv(R / "data/final/kospi_charter.csv")
    cards = []
    if raw:
        cards.append(card("받은 그대로: OpenDART 응답 한 쪽(카카오가 든 쪽)", raw[0], R, jpre(raw[1]), "메모장 · 크롬",
                          "<code>status 000</code> = 정상. <code>list</code> 안에 공시 한 건씩: 회사명 · 종목코드 · 보고서명 · <b>접수번호(rcept_no)</b> · 접수일."))
    cards.append(card(f"정리한 목록: 모든 시장 {len(ar):,}사 (세트 회사만 보임)", R / "data/final/annual_reports.csv", R,
                      table([r for r in ar if r["stock_code"] in CODES][:14], ["corp_name", "stock_code", "report_nm", "rcept_no", "rcept_dt", "market"],
                            ["회사", "종목코드", "보고서", "접수번호", "접수일", "소속시장"]), "엑셀", wide=True))
    cards.append(card(f"코스피만: {len(kc):,}사", R / "data/final/kospi_charter.xlsx", R,
                      f"<p>같은 목록에서 <code>market</code> 이 코스피인 행 + 정관 칸들. 엑셀로 열면 {len(kc):,}행.</p>", "엑셀",
                      f'카카오 행의 <code>dart_url</code>: <a href="{kakao["DART"]}">{E(kakao["DART"])}</a>. "이 번호 하나로 다음 단계가 전부 이어진다"'))
    return cards


def c1_3():
    R, kakao, mic = R1, BYN["카카오"], BYN["미창석유공업"]
    k3 = rj(R / "data/interim/s03_main.json").get(kakao["접수번호"], {})
    md, kd = R / mic["정관 폴더"], R / kakao["정관 폴더"]
    imglist = sorted(p.name for p in (kd / "img").glob("*.jpg"))[:3] if (kd / "img").exists() else []
    return [
        card("① 사업보고서 화면의 첨부 목록 (카카오)", R / "data/interim/s03_main.json", R,
             jpre({kakao["접수번호"]: {"att": k3.get("att", [])[:6], "rcept_no_new": k3.get("rcept_no_new")}}), "크롬",
             "DART 화면 왼쪽 위 '첨부' 선택 상자의 목록. 제목이 <b>정관</b>인 것을 고른다.", src=[("사업보고서 (카카오)", kakao["DART"])]),
        card("② 텍스트 정관 폴더 (미창석유공업)", md, R, listing(md), "탐색기",
             "<code>viewer_01.html</code> 을 크롬으로 열면 DART 정관 화면 그대로 · <code>charter.txt</code> = 글만 뽑은 것"),
        card("　└ charter.txt: '이익배당' 조", md / "charter.txt", R, pre(excerpt(md / "charter.txt", ["제44조", "이익배당"], 1, 14)), "메모장"),
        card("③ 그림 정관 (카카오): 쪽 그림 12장", kd / "img", R, imgs(kd / "img", imglist, "그림을 누르면 크게"), "사진 보기",
             "<code>charter.txt</code> 에는 글이 거의 없다(그림이라서). 1-5 에서 글자로 옮긴다."),
        card("받은 내력: meta.json (미창석유공업)", md / "meta.json", R, jpre(trim(rj(md / "meta.json"), items=2)) if (md / "meta.json").exists() else "", "메모장"),
    ]


def page3(p: Path) -> str:
    if not p.exists():
        return ""
    t = p.read_text(encoding="utf-8")
    m = re.search(r"(\[이미지 003[^\n]*\n)(.*?)(?=\n\[이미지 004|\Z)", t, re.S)
    return (m.group(1) + m.group(2)) if m else t[:1500]


def c1_4():
    R, mh, kd = R1, BYN["MH머트리얼즈"], R1 / BYN["카카오"]["정관 폴더"]
    hd = R / mh["정관 폴더"]
    return [card("④ PDF 정관 (MH머트리얼즈)", hd, R, listing(hd) + pre(excerpt(hd / "charter_pdf.txt", ["제38조", "이익배당"], 1, 10)), "탐색기 · PDF 뷰어",
                 "<code>pdf/</code> 에 원본 PDF, <code>charter_pdf.txt</code> 에 PDF 글자층에서 뽑은 글"),
            card("Windows 글자 인식(OCR): 카카오 3쪽", kd / "charter_ocr.txt", R, pre(cut(page3(kd / "charter_ocr.txt"), 2400)), "메모장",
                 "참고용. 작은 글씨 · 원문자를 틀린다 → 결과로는 1-5 의 Claude 전사를 쓴다")]


def c1_5():
    R, kd = R1, R1 / BYN["카카오"]["정관 폴더"]
    ag = R / "data/interim/s04d_agent"
    outn = len(list((ag / "out").glob("*.txt"))) if (ag / "out").exists() else 0
    return [
        card("서브에이전트 지시문: 지시.md", ag / "지시.md", R, pre(head(ag / "지시.md", 16)), "메모장", "'보이는 글자를 그대로, 고치지 말 것'. pack 이 매번 새로 쓴다."),
        card("묶음: packets.json", ag / "packets.json", R, jpre(trim(rj(ag / "packets.json"), items=2)) if (ag / "packets.json").exists() else "", "메모장",
             "어느 쪽을 어느 서브에이전트가 맡는지"),
        card(f"서브에이전트가 쓴 것: out/ ({outn}개)", ag / "out", R, listing(ag / "out", 8), "탐색기", "쪽마다 한 파일."),
        card("대조 ① 그림 3쪽 (카카오)", kd / "img" / "003.jpg", R, imgs(kd / "img", ["003.jpg"]), "사진 보기"),
        card("대조 ② Claude 전사: charter_llm.txt 3쪽", kd / "charter_llm.txt", R, pre(cut(page3(kd / "charter_llm.txt"), 2400)), "메모장", "결과로 쓰는 글"),
        card("대조 ③ Windows OCR: charter_ocr.txt 3쪽", kd / "charter_ocr.txt", R, pre(cut(page3(kd / "charter_ocr.txt"), 2400)), "메모장", "참고용"),
    ]


def c1_6():
    R = R1
    an = rcsv(R / "data/final/agm_notices.csv")
    e6 = sorted((R / "data/raw/opendart_list").glob("E006_Y_2026*_p001.json"))
    cards = []
    if e6:
        j = rj(e6[-1])
        cards.append(card("받은 그대로: 소집공고 목록 한 쪽", e6[-1], R,
                          jpre({k: j[k] for k in ("status", "total_count", "total_page") if k in j} | {"list": trim(j.get("list", []), items=2)}), "메모장 · 크롬",
                          "사업보고서 목록과 같은 꼴. <code>report_nm</code> 이 '주주총회소집공고'"))
    cards.append(card(f"정리한 목록: 공고 {len(an):,}건 (세트 회사만)", R / "data/final/agm_notices.csv", R,
                      table([r for r in an if r["stock_code"] in CODES], ["corp_name", "rcept_dt", "rcept_no", "report_nm", "agm_kind", "has_charter_amend"],
                            ["회사", "접수일", "접수번호", "보고서명", "주총", "정관의 변경"], mark=lambda r: r["stock_code"] == BYN["동양"]["종목코드"]),
                      "엑셀", "공고 1건 = 1행. 칠한 행 = 동양(제출 뒤 공고 1건, 정관의 변경 있음)", wide=True))
    sp = next((R / "data/agm").glob(f"{BYN['신풍']['종목코드']}_*/20260706_20260706000216"), None)
    if sp:
        xml = next(sp.glob("*.xml"), None)
        cards += [card("공고 폴더 (신풍 임시주총)", sp, R, listing(sp), "탐색기",
                       f'사람이 읽을 화면은 DART: <a href="{BYN["신풍"]["근거 소집공고"]}">공고 열기</a> (HTML 은 따로 저장하지 않는다)'),
                  card("원문 XML 앞부분", xml, R, pre(head(xml, 10)) if xml else "", "크롬 (태그째 보인다)"),
                  card("정관의변경.txt: 변경 전 / 변경 후 대비표", sp / "정관의변경.txt", R, pre(excerpt(sp / "정관의변경.txt", ["기준일", "배당"], 4, 16)), "메모장")]
    cards.append(card("주주총회 결과 (KIND): 가결 여부 (받아 둔 것)", R / "data/interim/s09e_agm_results.json", R,
                      jpre(trim({k: v for k, v in rj(R / "data/interim/s09e_agm_results.json").items() if v.get("stock_code") == BYN["신풍"]["종목코드"]}, items=3)),
                      "메모장", "'주주총회소집결의'는 받지 않는다. 가결 여부는 KIND 주주총회결과로 본다(s09e, 2부 2-12 에서 다시 돈다). (신풍)",
                      src=[("KIND 주총 결과 (신풍)", BYN["신풍"]["KIND 주주총회결과"]), ("소집공고 (신풍)", BYN["신풍"]["근거 소집공고"])]))
    return cards


def c1_7():
    R = R1
    po = next((R / "data/agm_pre").glob(f"{BYN['팬오션']['종목코드']}_*/20260303_20260303002348"), None)
    cards = []
    if po:
        cards.append(card("앞선 공고 (팬오션 3월 정기주총, data/agm_pre)", po / "정관의변경.txt", R, pre(excerpt(po / "정관의변경.txt", ["기준일"], 4, 14)), "메모장",
                          "사업보고서보다 먼저 낸 공고라 1-6 목록에는 없다. 이 안건으로 기준일 조항이 바뀌어 지금 태그가 정관no"))
    pv = next((R / "data/prev_charter").glob("272550_*"), None) if (R / "data/prev_charter").exists() else None
    if pv:
        cards.append(card("전년도 정관 (삼양패키징)", pv, R, listing(pv), "탐색기", "올해 첨부 정관 PDF 가 잠겨 있어 전년도 사업보고서의 정관을 받았다(1-12 에서 판별)"))
    return cards


def c1_8():
    r = BYN["한화머시너리앤서비스홀딩스"]
    f = R1 / r["정관 전문(열어 볼 파일)"]
    body = pre(excerpt(f, ["제60조", "이익배당"], 2, 12))
    if r["그림 폴더"]:
        gd = R1 / r["그림 폴더"]
        body += imgs(gd, sorted(p.name for p in gd.glob("*.jpg"))[:2]) if gd.exists() else ""
    return [card("분할계획서 속 정관: 전사한 글 · 쪽 그림 (한화머시너리앤서비스홀딩스)", f, R1, body, "메모장 · 사진 보기",
                 f"태그 {r['첨부 정관 태그']} → {r['지금 태그']} · 근거 {r['근거 조문']}", src=[(r["근거 공시"].split(" ")[0], r["DART"])])]


def c1_9():
    kc = rcsv(R1 / "data/final/kospi_charter.csv")
    return [card(f"합친 표: kospi_charter ({len(kc):,}행, 세트 회사만)", R1 / "data/final/kospi_charter.xlsx", R1,
                 table([r for r in kc if r["stock_code"] in CODES], ["corp_name", "report_nm", "charter_content_type", "charter_n_images", "agm_count", "agm_charter_amend_count"],
                       ["회사", "보고서", "정관 꼴", "그림 장수", "제출 뒤 소집공고", "그중 정관의 변경"]), "엑셀", wide=True)]


def c1_10():
    ex = {r["stock_code"]: r for r in rjsonl(R1 / "data/interim/s09a_excerpts.jsonl")}
    mx = ex.get(BYN["미창석유공업"]["종목코드"], {})
    return [card("배당 조항 발췌: s09a_excerpts.jsonl (미창석유공업)", R1 / "data/interim/s09a_excerpts.jsonl", R1,
                 pre(cut(mx.get("excerpt", ""), 1600)), "크롬", "정관 전체에서 배당기준일 관련 대목만. Claude 는 이것을 읽고 판별한다")]


def subagent_table(R: Path, sub: str, codes: set[str] | None = None) -> str:
    d = R / "data/interim" / sub / "out"
    rows = []
    kc = R / "data/final/kospi_charter.csv"
    names = {r["stock_code"]: r["corp_name"] for r in rcsv(kc)} if kc.exists() else {}
    names |= {r["종목코드"]: r["회사"] for r in SSET}
    for f in sorted(d.glob("*.json")) if d.exists() else []:
        if codes and f.stem not in codes:
            continue
        o = rj(f)
        o = o.get("output", o)
        rows.append({"회사": names.get(f.stem, f.stem), "태그": o.get("tag") or o.get("tag_after"), "근거": o.get("basis_article", ""),
                     "확신도": o.get("confidence", ""), "설명": o.get("note", "")})
    return table(rows, ["회사", "태그", "근거", "확신도", "설명"])


def c1_11():
    R = R1
    return [card("서브에이전트 판별: s09b_agent/out (코스피)", R / "data/interim/s09b_agent/out", R, subagent_table(R, "s09b_agent"), "탐색기 · 메모장",
                 "회사마다 한 파일(JSON). 태그 · 근거 조문 · 인용 · 설명. 설명 글은 돌릴 때마다 조금씩 다르다", wide=True),
            card("사업보고서 없는 회사: s09b_agent_absent/out", R / "data/interim/s09b_agent_absent/out", R, subagent_table(R, "s09b_agent_absent"), "탐색기 · 메모장", wide=True)]


def c1_12():
    R, sy0 = R1, BYN["삼양패키징"]
    sy = rj(R / "data/interim/s09f_prev.json").get(sy0["종목코드"], {})
    return [card("삼양패키징: 전년도 사업보고서 정관으로 다시 판별 (s09f_prev.json)", R / "data/interim/s09f_prev.json", R,
                 jpre({k: sy.get(k) for k in ("prev_report_nm", "prev_rcept_no", "charter_fulltext_txt")} |
                      {"output.tag": (sy.get("output") or {}).get("tag"),
                       "notices": [{"rcept_no": n["rcept_no"], "tag_after": (n.get("output") or {}).get("tag_after")} for n in sy.get("notices") or []]}),
                 "메모장", "올해 첨부 정관 PDF 가 잠겨 → 전년도 정관(정관yes) + 2026.02 주총 안건(정관no)",
                 src=[("전년도 사업보고서", DART + sy["prev_rcept_no"]) if sy.get("prev_rcept_no") else ("", ""), ("올해 사업보고서", sy0["DART"])]
                     + [("소집공고 " + n["rcept_no"][:8], DART + n["rcept_no"]) for n in sy.get("notices") or []])]


def c1_13():
    R = R1
    cd = rcsv(R / "data/final/charter_dividend_record_date.csv")
    return [card("판별 결과 · 지금 태그: charter_dividend_record_date.csv (세트 회사)", R / "data/final/charter_dividend_record_date.csv", R,
                 table([r for r in cd if r["stock_code"] in CODES], ["corp_name", "tag", "tag_current", "basis_kind", "basis_article", "confidence"],
                       ["회사", "첨부 정관", "지금", "근거 종류", "근거 조문", "확신도"], mark=lambda r: r["tag"] != r["tag_current"]),
                 "엑셀", "칠한 행 = 첨부 정관 태그와 지금 태그가 다른 회사(주총 안건 · 전년도 정관으로 바뀜)", wide=True),
            card("웹페이지 (대시보드)", R / "site" / "index.html", R,
                 '<p class="dash"><a class="open" href="site_part1/index.html" target="_blank" rel="noopener">1부 결과 대시보드 열기 (먼저 돌린 결과)</a></p>'
                 "<p>'배당기준일' 탭 → 회사 검색 → 근거 문구 · 근거 그림 · DART/KIND 링크. 14사가 다시 들어와 있다.</p>",
                 "크롬", "내 PC 의 대시보드는 Claude 에게 \"내 1부 대시보드 열어 줘\"라고 하면 연다.")]


def c1_special():
    R = R1
    e9 = rj(R / "data/interim/s09e_agm_results.json")
    cards = []
    special = [("팬오션", "agm_pre", "20260303002348", ["기준일"]), ("신풍", "agm", "20260706000216", ["기준일"]),
               ("한세엠케이", "agm_early", "20250311000547", ["기준일", "배당"]), ("조비", "agm_pre", "", ["기준일", "정관"]),
               ("삼양패키징", "agm_pre", "20260220001743", ["기준일", "배당"]), ("영풍", "agm_pre", "20260310003081", ["기준일", "배당"])]
    for name, base, rc, keys in special:
        r = BYN[name]
        d = next((R / "data" / base).glob(f"{r['종목코드']}_*/*{rc}"), None) if rc else next((R / "data" / base).glob(f"{r['종목코드']}_*/*"), None)
        res = e9.get(rc) if rc else None
        extra = jpre({k: res.get(k) for k in ("result_title", "agm_date", "passed", "record_date_vote", "note") if k in res}) if res else ""
        body = (pre(excerpt(d / "정관의변경.txt", keys, 3, 12)) if d else '<p class="muted">(폴더 없음)</p>') + extra
        body = VD.special_intro(name) + '<div class="fh">결과물</div>' + body
        cards.append((int(r["순서"]), card(f"{r['순서']}. {name}: {r['보여 줄 것']}", d / "정관의변경.txt" if d else None, R, body, "메모장",
                                           f"태그 {r['첨부 정관 태그']} → {r['지금 태그']}" + (" · 아래는 KIND 주주총회결과" if res else ""),
                                           src=[("KIND 주총 결과", (res or {}).get("result_url") or r["KIND 주주총회결과"]), ("사업보고서", r["DART"])])))
    for name, keys in [("현대모비스", ["⑥"]), ("한미반도체", ["3월 7일", "3월7일"]), ("한화머시너리앤서비스홀딩스", ["제60조", "이익배당"])]:
        r = BYN[name]
        f = R / r["정관 전문(열어 볼 파일)"]
        body = pre(excerpt(f, keys, 2, 12))
        if r["그림 폴더"]:
            gd = R / r["그림 폴더"]
            body += imgs(gd, sorted(p.name for p in gd.glob("*.jpg"))[:2]) if gd.exists() else ""
        body = VD.special_intro(name) + '<div class="fh">결과물</div>' + body
        cards.append((int(r["순서"]), card(f"{r['순서']}. {name}: {r['보여 줄 것']}", f, R, body, "메모장", f"태그 {r['첨부 정관 태그']} → {r['지금 태그']} · 근거 {r['근거 조문']}",
                                           src=[(r["근거 공시"].split(" ")[0] if name.startswith("한화") else "사업보고서", r["DART"])])))
    out = [c for _, c in sorted(cards, key=lambda x: x[0])]
    out.insert(0, card("견줄 기준: 보통 회사의 경로", None, None, VD.legend() + VD.flow(VD.BASE, "보통 회사는 이 다섯 단계로 끝난다"), "",
                       "아래 회사마다 '무엇이 특이한가'와 업무 흐름을 그렸다. 빨간 번호 단계가 보통 회사에는 없는, 더 받거나 따로 판단한 부분이다."))
    return out


# ── 2부 ──────────────────────────────────────────────────────────────────────
R2, PV = P2, P2 / "data/prev_year/2026-11-16/data"


def c2_window():
    win = [
        {"공시": "사업보고서", "기준": "기준일", "기간": "기준일 전 1년(접수일). 회사마다 결산기가 가장 늦은 1건", "a": "2025-11-16 ~ 2026-11-16", "b": "2025-12-12 ~ 2026-12-12"},
        {"공시": "정관", "기준": "고른 사업보고서", "기간": "기간 없음(그 보고서에 첨부된 정관)", "a": "보고서를 따라감", "b": "리츠 5사는 새 정관"},
        {"공시": "소집공고 ① 낸 뒤", "기준": "회사마다 사업보고서 원본을 처음 낸 날", "기간": "그날 ~ 기준일", "a": "삼성전자 03-10 ~ 11-16", "b": "삼성전자 03-10 ~ 12-12"},
        {"공시": "소집공고 ② 내기 전", "기준": "〃", "기간": "그날 전 90일 ~ 전날", "a": "삼성전자 2025-12-10 ~ 2026-03-09", "b": "같음"},
        {"공시": "소집공고 ③ 그 앞", "기준": "〃", "기간": "기준일 2년 전 해 1월 1일 ~ ② 시작 전날", "a": "삼성전자 2024-01-01 ~ 2025-12-09", "b": "같음"},
        {"공시": "주주총회 결과 (KIND)", "기준": "기준일 조항을 바꾸는 안건이 든 공고", "기간": "공고일 ~ 80일 뒤", "a": "", "b": ""},
        {"공시": "상장회사 목록 (KIND)", "기준": "기준일", "기간": "그날 현재 목록", "a": "11/16 목록", "b": "12/12 목록"},
    ]
    alpha = [{"": "쓰는 사업보고서", "a": "(2026.03)기 · 05-28 제출", "b": "(2026.09)기 · 11-27 제출"},
             {"": "① 낸 뒤", "a": "2026-05-28 ~ 11-16", "b": "2026-11-27 ~ 12-12"},
             {"": "② 내기 전 90일", "a": "2026-02-27 ~ 05-27", "b": "2026-08-29 ~ 11-26"},
             {"": "③ 그 앞", "a": "2024-01-01 ~ 2026-02-26", "b": "2024-01-01 ~ 2026-08-28"}]
    return [card("공시별 받는 기간", None, None, table(win, ["공시", "기준", "기간", "a", "b"], ["공시", "무엇을 기준으로", "받는 기간", "11/16 기준", "12/12 기준"]), wide=True),
            card("새 사업보고서를 낸 회사는 소집공고 창이 통째로 옮긴다: 신한알파리츠", None, None,
                 table(alpha, ["", "a", "b"], ["", "11/16 기준", "12/12 기준"]), note="그래서 같은 공고가 ①→②, ②→③으로 자리를 옮긴다. 없어진 것이 아니다.", wide=True)]


def c2_2():
    return [card("작년 판 보관본", PV.parent, R2, listing(PV.parent), "탐색기", "<code>s09n archive</code> 가 만든다. 작년 결과 표 · 중간 파일 · 웹페이지 데이터")]


def c2_3():
    R = R2
    meta, mn = rj(R / "data/interim/s01_meta.json"), rj(R / "data/interim/s02_market.json")
    prev = PV / "interim/s01_reports.json"
    ro = {r["rcept_no"] for r in rj(prev if prev.exists() else P1 / "data/interim/s01_reports.json")}
    newk = [r for r in rj(R / "data/interim/s01_reports.json") if r["rcept_no"] not in ro and mn[r["rcept_no"]]["market"] == "코스피"]
    return [card("s01_meta.json: 같은 보고서 명단", R / "data/interim/s01_meta.json", R,
                 jpre({k: v for k, v in meta.items() if k != "same_as_prev"} | {"same_as_prev": trim(meta["same_as_prev"], items=3)}), "메모장",
                 f"전체 시장 {meta['n_reports']:,}사 중 같은 보고서 <b>{meta['n_same_as_prev']:,}</b> · 바뀐 보고서 <b>{meta['n_reports'] - meta['n_same_as_prev']}</b>"),
            card(f"코스피에서 새로 들어온 보고서 {len(newk)}건", R / "data/final/kospi_charter.xlsx", R,
                 table(newk, ["rcept_dt", "stock_code", "corp_name", "report_nm", "rcept_no"], ["접수일", "종목코드", "회사", "보고서", "접수번호"],
                       mark=lambda r: "리츠" in r["corp_name"]), "엑셀",
                 "칠한 행 = 리츠 5사(새 결산기). 나머지는 정정. 빠진 회사 1: 코람코더원리츠(12/12 상장 목록에 없음)", wide=True)]


def c2_4():
    R = R2
    dm = R / "data/raw/dart_main"
    ad = sorted((R / "data/charter").glob("293940_*/*"))
    sk = sorted((R / "data/charter").glob("395400_*/*/charter.txt"))
    diff = ""
    if len(sk) >= 2:
        a, b = sk[-2].read_text(encoding="utf-8").splitlines(), sk[-1].read_text(encoding="utf-8").splitlines()
        dl = [x for x in difflib.unified_diff(a, b, "작년 정관", "새 정관", lineterm="", n=1) if not x.startswith("@@")]
        diff = "\n".join(cut(x, 200) for x in dl[:24])
    cards = [card("DART 화면: 실제로 받은 것", dm, R, pre(log_text("2-4", "s03").strip()) + listing(dm), "탐색기",
                  "같은 보고서는 받아 둔 기록(git 의 <code>s03_main.json</code>)을 쓰고, 새 보고서 화면만 받는다")]
    for d in ad[-2:]:
        cards.append(card(f"정관 폴더: 신한알파리츠 {'작년' if d == ad[-2] else '새것'}", d, R, listing(d, 8), "탐색기"))
    if diff:
        cards.append(card("SK리츠: 새 정관이 작년과 다른 곳", sk[-1], R, pre(diff, "diff"), "메모장 두 개를 나란히",
                          "리츠 4사는 글자가 똑같고 SK리츠만 166자 늘었다. 2026.9.17 개정(전자주주총회 조항 신설 등)이다. 글이 바뀌어 배당 조항 발췌도 달라졌으므로 다시 판별 → 그래도 정관yes", wide=True,
                          src=[("작년 " + lab, u) for lab, u in dart_src(sk[-2])]))
    return cards


def c2_5():
    R = R2

    def rows(p):
        return {r["rcept_no"]: r for r in rcsv(p)}
    prev = PV / "final/agm_notices.csv"
    ao, an = rows(prev if prev.exists() else P1 / "data/final/agm_notices.csv"), rows(R / "data/final/agm_notices.csv")
    na = sorted((r for k, r in an.items() if k not in ao), key=lambda r: r["rcept_no"])
    cj = next((R / "data/agm").glob("000120_*/20261118_20261118000109"), None)
    yes = lambda r: str(r["has_charter_amend"]).lower() in ("true", "1", "y")  # noqa: E731
    cards = [card(f"새 소집공고 {len(na)}건 (11/17 ~ 12/12 · 작년 {len(ao)} → {len(an)})", R / "data/final/agm_notices.csv", R,
                  table(na, ["rcept_dt", "corp_name", "report_nm", "rcept_no", "agm_kind", "has_charter_amend"], ["접수일", "회사", "보고서명", "접수번호", "주총", "정관의 변경"], mark=yes),
                  "엑셀", f"칠한 행 = '정관의 변경' 안건이 있는 공고 {sum(map(yes, na))}건. 그중 배당기준일 문구가 걸린 것은 CJ대한통운 1건", wide=True)]
    if cj:
        cards.append(card("CJ대한통운 11/18 임시주총: 정관의변경.txt", cj / "정관의변경.txt", R, pre(excerpt(cj / "정관의변경.txt", ["기준일", "배당"], 4, 16)), "메모장",
                          "분기배당 조항(제39조의2)의 '기준일' 문구가 걸려 판별로 넘어간다(2-10)"))
    return cards


def c2_7():
    cr = rj(R2 / "data/interim/s09n_carry.json")
    return [card("정관 판별 이어받기: s09n_carry.json", R2 / "data/interim/s09n_carry.json", R2,
                 jpre({"counts": cr.get("counts"), "changed": cr.get("changed"), "gone": cr.get("gone")}), "메모장",
                 "배당 조항 발췌가 작년 글자와 같은 회사는 작년 판정을 그대로 → Claude 는 <b>달라진 회사만</b> 읽는다")]


def c2_8():
    return [card("새로 판별한 정관 (서브에이전트): s09b_agent/out", R2 / "data/interim/s09b_agent/out", R2, subagent_table(R2, "s09b_agent"), "탐색기 · 메모장",
                 "둘 다 작년과 같은 판정", wide=True)]


def c2_9():
    return [card("주총 안건 판별 이어받기: carry-agm", None, None, pre(log_text("2-9", "carry_agm").strip()), "",
                 "같은 공고 · 같은 첨부 정관 판정이면 작년 안건 판별 그대로. 남은 회사만 2-10 에서 판별한다")]


def c2_10():
    out = []
    for sub, lab in [("s09d_agent", "사업보고서 뒤 안건 (s09d)"), ("s09i_agent", "사업보고서 전 90일 안건 (s09i)"), ("s09j_agent", "그 앞 안건 (s09j)")]:
        out.append(card(lab, R2 / "data/interim" / sub / "out", R2, subagent_table(R2, sub), "탐색기 · 메모장",
                        "'태그' = 안건이 가결되면 바뀔 태그(tag_after)", wide=True))
    return out


def c2_11():
    return [card("전년도 정관 판별 (서브에이전트): s09f_agent_kospi/out", R2 / "data/interim/s09f_agent_kospi/out", R2, subagent_table(R2, "s09f_agent_kospi"),
                 "탐색기 · 메모장", "첨부 정관 PDF 가 잠긴 OCI · 삼양패키징, 사업보고서보다 앞선 안건이 걸린 SK이터닉스", wide=True)]


def c2_12():
    return [card("웹페이지 (대시보드): 1부 결과와 2부 결과 (먼저 돌린 결과)", R2 / "site" / "index.html", R2,
                 '<p class="dash"><a class="open" href="site_part1/index.html" target="_blank" rel="noopener">1부 결과 (11/16 기준)</a><a class="open" href="site_part2/index.html" target="_blank" rel="noopener">2부 결과 (12/12 기준)</a></p>'
                 "<p>두 화면을 나란히 연다. 예: <b>신한알파리츠</b>는 2부에서 새 사업보고서(2026.11.27)로 근거가 바뀌고, <b>CJ대한통운</b>은 11/18 임시주총 공고가 소집공고 표에 새로 들어온다.</p>",
                 "크롬", "내 PC 의 대시보드는 Claude 에게 \"내 2부 대시보드 열어 줘\"라고 하면 연다.")]


def c2_13():
    from collections import Counter
    yoy = rcsv(R2 / "data/final/dividend_yoy.csv")
    cnt = Counter(r.get("change") for r in yoy)
    other = [r for r in yoy if r.get("change") != "같음"]
    cols = [c for c in ("stock_code", "corp_name", "table", "change", "tag_before", "tag_after", "reason") if yoy and c in yoy[0]]
    return [card(f"작년 대비: dividend_yoy.csv ({', '.join(f'{k} {v:,}' for k, v in cnt.items())})", R2 / "data/final/dividend_yoy.csv", R2,
                 table(other, cols), "엑셀", "판정이 바뀐 회사 0 · 빠진 회사 1(상장폐지)", wide=True)]


CARDS = {"1-1": c1_1, "1-2": c1_2, "1-3": c1_3, "1-4": c1_4, "1-5": c1_5, "1-6": c1_6, "1-7": c1_7, "1-8": c1_8, "1-9": c1_9,
         "1-10": c1_10, "1-11": c1_11, "1-12": c1_12, "1-13": c1_13,
         "2-2": c2_2, "2-3": c2_3, "2-4": c2_4, "2-5": c2_5, "2-7": c2_7, "2-8": c2_8, "2-9": c2_9, "2-10": c2_10, "2-11": c2_11,
         "2-12": c2_12, "2-13": c2_13}


def build() -> tuple[str, str]:
    """(본문, 목차)."""
    secs, nav = [], []

    def nv(href, text, sid=None):
        mark = ""
        if MINE and sid:
            mark = {"done": "○ ", "failed": "× ", "agents": "… "}.get(STATE.get(sid, {}).get("status"), "")
        nav.append(f'<a href="#{href}">{E(mark + text)}</a>')

    nav.append("<h2>시작</h2>")
    secs.append('<div class="part"><h2>0. 한눈에 · 준비</h2><p>무엇을 어디서 받아 어디에 쓰는지 먼저 보고, 내 PC 를 준비한다.</p></div>')
    secs.append(static("p0", "0", "어떤 데이터를 어디서 받아, 어느 단계에서 어떻게 쓰나",
                       "1부 · 2부의 모든 단계를 한 장에. 원천 넷(OpenDART API · DART 공시 화면 · KIND · Claude)에서 받은 데이터가 일곱 단계를 거쳐 웹페이지의 지금 태그가 된다.", c_overview))
    nv("p0", "0 한눈에")
    heads = {1: ("1부: 올해 어떻게 했나", "코스피 14사를 지우고 처음부터 다시 받아 같은 결과가 나오는지 본다. (기준일 2026-11-16)"),
             2: ("2부: 내년에 새 인수자는 어떻게 하나", "기준일만 11/16 → 12/12 로 옮겨 다시 돌리면 무엇이 새로 나오고, 무엇을 그대로 쓰는가.")}
    for part in (0, 1, 2):
        if part in heads:
            secs.append(f'<div class="part"><h2>{heads[part][0]}</h2><p>{heads[part][1]}</p></div>')
            nav.append(f"<h2>{heads[part][0]}</h2>")
        if part == 2:
            secs.append(static("p2-0", "2-0", "무엇을 기준으로 어느 기간을 받나",
                               "기준일 하나(이 날까지 접수된 공시)에서 공시마다 기간을 정한다. <b>1년 창은 사업보고서에만</b> 있고, 정관은 그 보고서를 따라가며, 소집공고는 회사마다 사업보고서 낸 날을 기준으로 앞뒤를 자른다.",
                               c2_window))
            nv("p2-0", "2-0 받는 기간")
        for s in ST.STEPS:
            if s["part"] != part:
                continue
            secs.append(step(s["id"], CARDS.get(s["id"])))
            nv(f"s{s['id']}", f"{s['id']} {s['title']}", s["id"])
        if part == 1:
            secs.append(static("p1-sp", "1-특이", "특이 케이스: 받는 공시 · 판별 · 저장 위치",
                               "첨부 정관만으로 지금 정관을 알 수 없거나, 정관 구조 · 공시가 남달라 따로 판단한 회사들. 회사마다 무엇이 특이한지와 업무 흐름을 그리고, 그 아래 결과물을 붙였다.",
                               c1_special, gate="1-13"))
            nv("p1-sp", "1-특이 특이 케이스")
    return "".join(secs), "".join(nav)


CSS = """
:root{color-scheme:light dark;
 --bg:light-dark(#ffffff,#121418);--ink:light-dark(#10131a,#e7e9ee);--mut:light-dark(#5d6573,#9aa2b1);
 --line:light-dark(#e4e6ea,#2a2e36);--rule:light-dark(#10131a,#e7e9ee);--acc:light-dark(#0b4f8a,#7fb0e0);
 --hot:light-dark(#c1121f,#ff6b6b);--code:light-dark(#f6f7f8,#1b1e24);--mark:light-dark(#fff5d1,#3a3216);--soft:light-dark(#f4f6f9,#1a1d23)}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:16px}
body{margin:0;background:var(--bg);color:var(--ink);font:15.5px/1.65 "Pretendard","Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif;overflow-x:clip;-webkit-font-smoothing:antialiased}
a{color:var(--acc)}
header{padding:40px max(4vw,16px) 22px;border-bottom:2px solid var(--rule)}
header h1{margin:0;font-size:34px;line-height:1.1;font-weight:700;letter-spacing:-.01em}
header p{margin:10px 0 0;color:var(--mut);font-size:13.5px;max-width:980px}header p code{font-size:13px}
.wrap{display:flex;align-items:flex-start}
nav{position:sticky;top:0;width:250px;flex:none;height:100vh;overflow:auto;padding:22px 14px 40px max(2vw,16px);border-right:1px solid var(--line)}
nav h2{font-size:13px;color:var(--ink);margin:20px 0 6px;font-weight:700}nav h2:first-child{margin-top:0}
nav a{display:block;padding:4px 0 4px 10px;border-left:2px solid transparent;color:var(--mut);text-decoration:none;font-size:13.5px;line-height:1.45}
nav a:hover{color:var(--ink)}nav a.on{color:var(--ink);border-left-color:var(--acc);font-weight:600}
main{flex:1;min-width:0;max-width:1120px;padding:6px max(3vw,16px) 100px}
.part{margin-top:48px;padding-top:14px;border-top:2px solid var(--rule)}.part:first-child{margin-top:26px}
.part h2{margin:0;font-size:28px;line-height:1.15;font-weight:700}.part p{margin:6px 0 0;color:var(--mut)}
section{margin:34px 0 46px}
section h3{font-size:21px;line-height:1.3;margin:0 0 10px;font-weight:700;display:flex;align-items:baseline;gap:12px}
.num{flex:none;color:var(--acc);font-weight:700;font-size:16px;font-variant-numeric:tabular-nums;min-width:34px}
.does,.runs{margin:3px 0;font-size:14.5px;display:grid;grid-template-columns:76px minmax(0,1fr);gap:8px}
.does b,.runs b{color:var(--mut);font-weight:600;font-size:13.5px}
.tip{border:1px solid var(--line);padding:10px 14px;font-size:14px;margin:12px 0 0}
.cards{display:flex;flex-direction:column;gap:0;margin-top:18px}
.card{border-top:1px solid var(--line);padding:18px 0 22px;min-width:0}
.card h4{margin:0 0 6px;font-size:16px;line-height:1.4;font-weight:700}
.loc{font-size:13px;color:var(--mut);word-break:break-all}.loc code{font-size:13px}
.open{margin-left:8px;font-size:13px;color:var(--acc);text-decoration:none;white-space:nowrap;border-bottom:1px solid currentColor}
.open::after{content:" ↗"}
.dash .open{margin:0 18px 0 0;font-size:15px;font-weight:600}
.src{font-size:13px;color:var(--mut);margin-top:2px}.src span{margin-right:2px}.src .open{margin-left:10px}
.how{font-size:13px;color:var(--mut);margin:2px 0 10px}
.body{margin-top:8px}
pre{margin:0;background:var(--code);border:1px solid var(--line);border-radius:3px;padding:12px 14px;font:13px/1.55 Consolas,"D2Coding",monospace;white-space:pre-wrap;word-break:break-all;max-height:360px;overflow:auto}
pre.diff{max-height:420px}
.note{font-size:14px;color:var(--ink);margin:10px 0 0;max-width:900px}.muted{color:var(--mut);font-size:13px}
.tw{overflow:auto;max-height:420px;border-top:1.5px solid var(--rule);border-bottom:1px solid var(--line)}
table{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}
th,td{border-bottom:1px solid var(--line);padding:6px 10px 6px 0;text-align:left;vertical-align:top}
th{position:sticky;top:0;background:var(--bg);font-weight:700;white-space:nowrap;border-bottom:1px solid var(--rule)}
tr.mark td{background:var(--mark)}
.ls{list-style:none;margin:0;padding:0;font-size:13.5px}.ls li{padding:2px 0}.ls a{color:var(--acc);text-decoration:none}.ico{display:inline-block;width:22px}
.imgs{display:flex;gap:14px;flex-wrap:wrap}.imgs figure{margin:0}.imgs img{height:240px;max-width:100%;border:1px solid var(--line);background:#fff}
.imgs figcaption{font-size:13px;color:var(--mut);text-align:center}
code{font-family:Consolas,"D2Coding",monospace;font-size:.9em;overflow-wrap:anywhere}
.say{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:6px 0 14px;padding:12px 14px;border:2px solid var(--acc);border-radius:6px;background:var(--soft)}
.say .lab{flex:none;font-size:12.5px;font-weight:700;color:#fff;background:var(--acc);padding:2px 8px;border-radius:3px}
.say .q{flex:1;min-width:0;font-size:17px;font-weight:700;line-height:1.45;word-break:break-all}
.say .cp{flex:none;font:inherit;font-size:13px;padding:5px 14px;border:1px solid var(--acc);background:var(--bg);color:var(--acc);border-radius:4px;cursor:pointer}
.say .cp.ok{background:var(--acc);color:#fff}
.res{margin:12px 0 0;border:1px solid var(--line);border-radius:4px;padding:8px 12px;font-size:14px}
.res summary{cursor:pointer}.res.wait{background:var(--soft);color:var(--mut)}
.res .cmd{margin-top:10px}.res .cmd code{font-size:13px}pre.tail{margin-top:4px;max-height:220px;font-size:12.5px}
.b{display:inline-block;font-size:12px;font-weight:700;padding:1px 7px;border-radius:9px;border:1px solid var(--line);color:var(--mut)}
.b.ok{border-color:#2e7d32;color:#2e7d32}.b.no{border-color:var(--hot);color:var(--hot)}
.start{border:2px solid var(--hot);border-radius:6px;padding:12px 18px;margin:16px 0 0;max-width:980px;font-size:15.5px;background:var(--soft)}
.start ol{margin:6px 0 4px;padding-left:22px}.start li{margin:3px 0}.start p{margin:6px 0 0;color:var(--mut);font-size:13.5px}
.nolink{color:var(--ink)}.here{margin-left:8px;font-size:12.5px;color:var(--mut)}
.fresh{position:fixed;top:14px;right:18px;z-index:9;background:var(--acc);color:#fff;padding:8px 14px;border-radius:6px;font-size:14px;box-shadow:0 2px 8px rgba(0,0,0,.2)}
.guide{border:1px solid var(--line);border-left:4px solid var(--acc);padding:12px 16px;margin:16px 0 0;font-size:14.5px;max-width:980px}
.guide ol{margin:6px 0 0;padding-left:22px}
@media(max-width:820px){.wrap{display:block}nav{position:static;width:auto;height:auto;border-right:0;border-bottom:1px solid var(--line)}}
@media print{nav{display:none}pre,.tw{max-height:none}.card{break-inside:avoid}}
"""


def main() -> None:
    body, nav = build()
    now = f"{datetime.now():%Y-%m-%d %H:%M}"
    if MINE:
        n = sum(1 for x in ST.ORDER if done(x))
        intro = (f"<p><b>내 PC 판</b> — 내가 한 단계의 결과를 내 실습 사본에서 읽어 넣었다({now} · {n}/{len(ST.ORDER)} 단계). "
                 f'단계가 끝나면 <b>이 페이지가 몇 초 안에 스스로 새로고침된다</b>(보던 자리 그대로). 먼저 돌려 본 결과: <a href="{PAGES}" target="_blank" rel="noopener">웹 판</a>.</p>')
    else:
        intro = ('<div class="start"><b>이 페이지는 이렇게 씁니다</b><ol>'
                 f"<li><b>맨 처음 한 번:</b> 먼저 인수인계 zip 을 <a href=\"{ZIP_URL}\" target=\"_blank\" rel=\"noopener\">Google Drive 에서 내려받으세요</a>"
                 "(약 1.9GB, 압축은 풀지 않습니다. '바이러스 검사를 할 수 없습니다'가 나오면 '무시하고 다운로드'). "
                 "그다음 아래 0-1 의 파란 상자 문장을 복사해 Claude 앱에 붙여 넣고, 문장 속 '(zip 위치)'를 내려받은 파일 위치로 바꾸세요. "
                 "Claude 가 실습 자료를 내 PC 에 받아 줍니다.</li>"
                 "<li><b>준비가 끝나면:</b> Claude 앱 Code 탭에서 폴더를 <code>C:\\실습\\case-projects\\kospi-charter-lecture</code> 로 바꾸고 "
                 "<b>\"단계별 보기 열어 줘\"</b>라고 입력하세요. 이 페이지와 똑같이 생긴 <b>내 PC 판</b>이 열리고, 거기에는 <b>내가 돌린 결과</b>가 나옵니다.</li>"
                 "<li><b>0-2 부터는 내 PC 판을 보며</b> 파란 상자 문장을 하나씩 입력합니다.</li></ol>"
                 f"<p>이 웹 페이지의 결과는 진행자가 먼저 돌려 본 것입니다({now}). 내 결과와 견줄 때 다시 보세요.</p></div>")
    guide = ('<div class="guide"><b>이렇게 따라 한다</b><ol>'
             "<li>파란 상자 <b>'Claude 앱에 입력'</b>의 말을 복사해 Claude 앱(Code 탭)에 붙여 넣고 보낸다. 명령어는 몰라도 된다.</li>"
             "<li>Claude 가 그 단계를 돌리고, 받은 것 · 먼저 돌린 결과와 같은지 · 다음에 입력할 말을 알려 준다. 서브에이전트 단계는 Claude 가 서브에이전트를 띄워 기다린다.</li>"
             "<li>단계가 끝나면 열어 둔 <code>단계별보기_내PC.html</code> 이 스스로 새로고침되어, 그 단계에 <b>내 PC 에서 돈 결과</b>(받은 파일 · 표 · 먼저 돌린 결과와 같음/다름)가 나온다.</li>"
             "<li>단계는 차례대로만 돈다. 0-1 준비는 처음 한 번, 0-2 키 넣기는 <b>사람이</b> 메모장에 붙여 넣는다(대화창에 붙여 넣지 않는다).</li></ol></div>")
    ver = f"{datetime.now():%Y%m%d%H%M%S%f}"
    # 내 PC 판: step.py 가 단계마다 이 페이지와 옆의 단계별보기_내PC.js(판 번호)를 다시 쓴다 → 3초마다 판 번호를 읽어 바뀌었으면 새로고침
    watch = ("" if not MINE else
             "<script>(function(){const V='" + ver + "',K='kc-scroll';"
             "const y=sessionStorage.getItem(K);if(y!==null){sessionStorage.removeItem(K);addEventListener('load',()=>{scrollTo(0,+y);"
             "const n=document.createElement('div');n.className='fresh';n.textContent='새 결과로 바뀌었습니다';document.body.appendChild(n);setTimeout(()=>n.remove(),4000)})}"
             "setInterval(()=>{const s=document.createElement('script');s.src='" + VER_JS.name + "?t='+Date.now();"
             "s.onload=()=>{s.remove();if(window.KC_VER&&window.KC_VER!==V){sessionStorage.setItem(K,String(scrollY));location.reload()}};"
             "s.onerror=()=>s.remove();document.head.appendChild(s)},3000)})()</script>")
    page = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>kospi-charter 실습: 단계별 보기{" (내 PC)" if MINE else ""}</title><style>{CSS}{VD.CSS}</style></head><body>
<header><h1>kospi-charter 실습: 단계별 보기{" · 내 PC" if MINE else ""}</h1>{intro}{guide}</header>
<div class="wrap"><nav>{nav}</nav><main>
{body}
</main></div>
<script>{{const L=[...document.querySelectorAll('nav a')],M=new Map(L.map(a=>[a.getAttribute('href').slice(1),a]));
const io=new IntersectionObserver(es=>{{for(const e of es)if(e.isIntersecting){{L.forEach(a=>a.classList.remove('on'));M.get(e.target.id)?.classList.add('on')}}}},{{rootMargin:'0px 0px -70% 0px'}});
document.querySelectorAll('section[id]').forEach(s=>io.observe(s));
document.querySelectorAll('.cp').forEach(b=>b.addEventListener('click',async()=>{{const t=b.dataset.t;
try{{await navigator.clipboard.writeText(t)}}catch(e){{const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove()}}
b.textContent='복사됨';b.classList.add('ok');setTimeout(()=>{{b.textContent='복사';b.classList.remove('ok')}},1500)}}))}}</script>{watch}</body></html>"""
    page = page.replace("—", "-")  # 페이지에 넣은 파일 내용(로그 · 지시문 등)의 em-dash 도 없앤다 (2026-12-13 요청)
    page = re.sub(r"[A-Za-z]:(?:\\\\|\\|/)+Users(?:\\\\|\\|/)+[^\\/\s`'\"&<]+(?:\\\\|\\|/)+", "~/", page)  # 넣은 파일 속 이 PC 사용자 폴더를 가린다 (공개 레포)
    OUT.write_text(page, encoding="utf-8")
    if MINE:  # 페이지를 다 쓴 뒤 판 번호를 바꾼다 — 열어 둔 페이지가 이것을 보고 새로고침한다
        VER_JS.write_text(f'window.KC_VER="{ver}";\n', encoding="utf-8")
    print(f"→ {OUT}  ({OUT.stat().st_size / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
