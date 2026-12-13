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
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import viewer_diagrams as VD  # 개괄 · 특이 케이스 도식 (같은 폴더)
from paths import LOGS, P1, P2, REPO

HERE = Path(__file__).resolve().parent
OUT = HERE / "단계별보기.html"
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


def listing(d: Path, limit: int = 14) -> str:
    if not d.exists():
        return f'<p class="muted">(폴더 없음: {E(d.name)})</p>'
    items = sorted(d.iterdir(), key=lambda x: (x.is_file(), x.name))
    rows = []
    for x in items[:limit]:
        if x.is_dir():
            n = sum(1 for _ in x.iterdir())
            rows.append(f'<li><span class="ico">📁</span><a href="{url(x)}">{E(x.name)}/</a> <span class="muted">{n}개</span></li>')
        else:
            rows.append(f'<li><span class="ico">📄</span><a href="{url(x)}">{E(x.name)}</a> <span class="muted">{size(x.stat().st_size)}</span></li>')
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
            out += f'<figure><a href="{url(p)}"><img src="{thumb(p)}" alt="{E(n)}"></a><figcaption>{E(n)}</figcaption></figure>'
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
        loc = (f'<div class="loc"><code>{E(r)}</code> <a class="open" href="{url(path)}">{kind} 열기</a></div>')
    hw = f'<div class="how">여는 법 · {how}</div>' if how else ""
    nt = f'<p class="note">{note}</p>' if note else ""
    return f'<div class="card{" wide" if wide else ""}"><h4>{title}</h4>{loc}{sl}{hw}<div class="body">{body}</div>{nt}</div>'


def step(sid: str, num: str, title: str, does: str, runs: str, cards: list[str], tip: str = "") -> str:
    tp = f'<p class="tip">{tip}</p>' if tip else ""
    return (f'<section id="{sid}"><h3><span class="num">{num}</span>{title}</h3>'
            f'<div class="does"><b>하는 일</b><span>{does}</span></div>'
            f'<div class="runs"><b>돌리는 것</b><span>{runs}</span></div>{tp}'
            f'<div class="cards">{"".join(cards)}</div></section>')


def code(s: str) -> str:
    return f"<code>{E(s)}</code>"


# ── 0 · 한눈에 ──────────────────────────────────────────────────────────────────
def part0() -> tuple[str, list]:
    cards = [
        card("받는 원천 넷", None, None, VD.sources_table(), "",
             "DART 는 둘로 나눠 본다: 인증키로 부르는 <b>OpenDART API</b>(목록 · 소집공고 원문)와 사람이 보는 <b>DART 공시 화면</b>(사업보고서 첨부 정관). Claude 는 API 가 아니라 이 대화에서 서브에이전트로 읽는다."),
        card("데이터가 단계를 거쳐 결과가 되기까지", None, None, VD.legend() + VD.overview(), "",
             "왼쪽이 그 단계에 들어오는 데이터(색 = 원천), 가운데가 단계와 스크립트, 오른쪽이 만드는 파일과 다음에 쓰이는 곳이다. 1 → 7 을 위에서 아래로 내려간다. "
             "<b>첨부 정관 태그</b>(4)는 사업보고서에 붙은 정관 그대로의 판정, <b>지금 태그</b>(7)는 그 뒤 주총에서 바뀐 것까지 반영한 판정이다."),
    ]
    sec = (f'<section id="p0"><h3><span class="num">0</span>어떤 데이터를 어디서 받아, 어느 단계에서 어떻게 쓰나</h3>'
           f'<div class="does"><b>하는 일</b><span>1부 · 2부의 모든 단계를 한 장에. 원천 넷(OpenDART API · DART 공시 화면 · KIND · Claude)에서 받은 데이터가 일곱 단계를 거쳐 웹페이지의 지금 태그가 된다.</span></div>'
           f'<div class="cards">{"".join(cards)}</div></section>')
    return '<div class="part"><h2>0. 한눈에</h2><p>강의를 시작하며: 무엇을 어디서 받아 어디에 쓰는지 먼저 본다.</p></div>' + sec, []


# ── 1부 ──────────────────────────────────────────────────────────────────────
def part1() -> tuple[str, list[tuple[str, str]]]:
    R = P1
    sset = rcsv(HERE / "lecture_set.csv")
    by = {r["회사"]: r for r in sset}
    nav, secs = [], []

    def add(sid, num, title, *a, **k):
        nav.append((sid, f"{num} {title}"))
        secs.append(step(sid, num, title, *a, **k))

    # 1-1
    add("p1-1", "1-1", "세트 빼기: 받은 것이 없는 상태에서 시작",
        "시연 세트 14사의 정관 · 소집공고 폴더, DART 화면 기록, 전사 쪽, 판별 결과를 사본에서 지운다(백업을 남긴다).",
        code("python -X utf8 lecture/reset_set.py --root <사본>/kospi-charter --apply") + " (강의 전에 해 둔다)",
        [card("시연 세트 14사", HERE / "lecture_set.csv", HERE.parent,
              table(sset, ["순서", "구분", "회사", "종목코드", "정관 형태", "첨부 정관 태그", "지금 태그", "보여 줄 것"]),
              "엑셀", wide=True),
         card("대시보드로 보기: 세트를 뺀 상태와 다 받은 뒤", None, None,
              '<p class="dash"><a class="open" href="site_reset/index.html" target="_blank" rel="noopener">세트를 뺀 대시보드</a><a class="open" href="site_part1/index.html" target="_blank" rel="noopener">1부 결과 대시보드 (다 받은 뒤)</a></p>'
              "<p>두 화면에서 같은 회사를 검색해 본다. 예: <b>현대모비스</b>는 세트를 뺀 대시보드에서는 '조회 결과가 없습니다', 1부 결과 대시보드에서는 정관no 와 근거 조문이 나온다.</p>",
              "", "둘 다 1부 강의 사본의 대시보드(<code>site/</code>)를 <code>lecture/make_site_copy.py</code> 로 복사한 것이다. "
              "세트를 뺀 쪽은 표에서 14사 행만 뺐고 맨 위 요약 숫자는 다시 세지 않았다. "
              '원본 프로젝트의 대시보드: <a href="../../kospi-charter/site/index.html" target="_blank" rel="noopener">원래 대시보드</a>.')])

    # 1-2
    kakao = by["카카오"]
    raw = None
    for f in sorted((R / "data/raw/opendart_list").glob("A001_Y_*.json")):
        j = rj(f)
        it = next((x for x in j.get("list", []) if x["rcept_no"] == kakao["접수번호"]), None)
        if it:
            raw = (f, {k: j[k] for k in ("status", "message", "page_no", "total_count", "total_page") if k in j} | {"list": ["…", it, "…"]})
            break
    ar = rcsv(R / "data/final/annual_reports.csv")
    codes = {r["종목코드"] for r in sset}
    kc = rcsv(R / "data/final/kospi_charter.csv")
    cards = []
    if raw:
        cards.append(card("받은 그대로: OpenDART 응답 한 쪽(카카오가 든 쪽)", raw[0], R, jpre(raw[1]), "메모장 · 크롬",
                          "<code>status 000</code> = 정상. <code>list</code> 안에 공시 한 건씩: 회사명 · 종목코드 · 보고서명 · <b>접수번호(rcept_no)</b> · 접수일."))
    cards.append(card(f"정리한 목록: 모든 시장 {len(ar):,}사 (세트 회사만 보임)", R / "data/final/annual_reports.csv", R,
                      table([r for r in ar if r["stock_code"] in codes][:14], ["corp_name", "stock_code", "report_nm", "rcept_no", "rcept_dt", "market"],
                            ["회사", "종목코드", "보고서", "접수번호", "접수일", "소속시장"]), "엑셀", wide=True))
    cards.append(card(f"코스피만: {len(kc):,}사", R / "data/final/kospi_charter.xlsx", R,
                      f"<p>같은 목록에서 <code>market</code> 이 코스피인 행 + 정관 칸들. 엑셀로 열면 {len(kc):,}행.</p>", "엑셀",
                      f'카카오 행의 <code>dart_url</code>: <a href="{kakao["DART"]}">{E(kakao["DART"])}</a>. "이 번호 하나로 다음 단계가 전부 이어진다"'))
    add("p1-2", "1-2", "사업보고서 공시 목록 받기",
        "OpenDART 에 '최근 1년 사업보고서 최종본 목록'을 3개월씩 나눠 받는다 → 회사마다 가장 최근 1건 → 소속시장(KIND 상장 목록)을 붙인다.",
        code("scripts/s01_list.py") + " → " + code("scripts/s02_market.py"), cards)

    # 1-3
    s03 = rj(R / "data/interim/s03_main.json")
    k3 = s03.get(kakao["접수번호"], {})
    mic = by["미창석유공업"]
    mh = by["MH머트리얼즈"]
    md, kd, hd = R / mic["정관 폴더"], R / kakao["정관 폴더"], R / mh["정관 폴더"]
    imglist = sorted(p.name for p in (kd / "img").glob("*.jpg"))[:3] if (kd / "img").exists() else []
    cards = [
        card("① 사업보고서 화면의 첨부 목록 (카카오)", R / "data/interim/s03_main.json", R,
             jpre({kakao["접수번호"]: {"att": k3.get("att", [])[:6], "rcept_no_new": k3.get("rcept_no_new")}}), "크롬",
             "DART 화면 왼쪽 위 '첨부' 선택 상자의 목록. 제목이 <b>정관</b>인 것을 고른다.", src=[("사업보고서 (카카오)", kakao["DART"])]),
        card("② 텍스트 정관 폴더 (미창석유공업)", md, R, listing(md), "탐색기",
             "<code>viewer_01.html</code> 을 크롬으로 열면 DART 정관 화면 그대로 · <code>charter.txt</code> = 글만 뽑은 것"),
        card("　└ charter.txt: '이익배당' 조", md / "charter.txt", R, pre(excerpt(md / "charter.txt", ["제44조", "이익배당"], 1, 14)), "메모장"),
        card("③ 그림 정관 (카카오): 쪽 그림 12장", kd / "img", R, imgs(kd / "img", imglist, "그림을 누르면 크게"), "사진 보기",
             "<code>charter.txt</code> 에는 글이 거의 없다(그림이라서). 다음 단계(1-4)에서 글자로 옮긴다."),
        card("④ PDF 정관 (MH머트리얼즈)", hd, R, listing(hd) + pre(excerpt(hd / "charter_pdf.txt", ["제38조", "이익배당"], 1, 10)), "탐색기 · PDF 뷰어",
             "<code>pdf/</code> 에 원본 PDF, <code>charter_pdf.txt</code> 에 PDF 글자층에서 뽑은 글"),
        card("받은 내력: meta.json (미창석유공업)", md / "meta.json", R, jpre(trim(rj(md / "meta.json"), items=2)) if (md / "meta.json").exists() else "", "메모장"),
    ]
    add("p1-3", "1-3", "접수번호로 정관 받기 (텍스트 · 그림 · PDF)",
        "사업보고서 화면(DART <code>main.do?rcpNo=접수번호</code>)의 첨부 목록에서 '정관'을 찾아 그 화면을 저장하고, 그림이면 쪽 그림을, PDF 면 PDF 를 받는다.",
        code("scripts/s03_dart_main.py") + " → " + code("scripts/s04_charter.py") + " → " + code("scripts/s04c_charter_pdf.py"), cards)

    # 1-4
    ag = R / "data/interim/s04d_agent"
    llm = kd / "charter_llm.txt"
    page_txt = ""
    if llm.exists():
        t = llm.read_text(encoding="utf-8")
        m = re.search(r"(\[이미지 003[^\n]*\n)(.*?)(?=\n\[이미지 004|\Z)", t, re.S)
        page_txt = (m.group(1) + m.group(2)) if m else t[:1500]
    ocr_txt = ""
    if (kd / "charter_ocr.txt").exists():
        t = (kd / "charter_ocr.txt").read_text(encoding="utf-8")
        m = re.search(r"(\[이미지 003[^\n]*\n)(.*?)(?=\n\[이미지 004|\Z)", t, re.S)
        ocr_txt = (m.group(1) + m.group(2)) if m else ""
    outn = len(list((ag / "out").glob("*.txt"))) if (ag / "out").exists() else 0
    cards = [
        card("서브에이전트 지시문: 지시.md", ag / "지시.md", R, pre(head(ag / "지시.md", 16)), "메모장",
             "'보이는 글자를 그대로, 고치지 말 것'. pack 이 매번 새로 쓴다."),
        card("묶음: packets.json", ag / "packets.json", R, jpre(trim(rj(ag / "packets.json"), items=2)) if (ag / "packets.json").exists() else "", "메모장",
             "어느 쪽을 어느 서브에이전트가 맡는지"),
        card(f"서브에이전트가 쓴 것: out/ ({outn}개)", ag / "out", R, listing(ag / "out", 8), "탐색기",
             "쪽마다 한 파일. 전사가 진행되면 하나씩 늘어난다."),
        card("대조 ① 그림 3쪽 (카카오)", kd / "img" / "003.jpg", R, imgs(kd / "img", ["003.jpg"]), "사진 보기"),
        card("대조 ② Claude 전사: charter_llm.txt 3쪽", llm, R, pre(cut(page_txt, 2400)), "메모장", "결과로 쓰는 글"),
        card("대조 ③ Windows OCR: charter_ocr.txt 3쪽", kd / "charter_ocr.txt", R, pre(cut(ocr_txt, 2400)), "메모장", "참고용. 작은 글씨 · 원문자를 틀린다"),
    ]
    add("p1-4", "1-4", "서브에이전트로 정관 그림을 글자로 (전사)",
        "그림 정관을 Claude 가 한 쪽씩 읽어 그대로 옮겨 적는다. 같은 그림(파일 지문 sha256 같음)을 이미 옮겼으면 다시 옮기지 않는다.",
        code("s04b_charter_ocr.py") + "(참고용 OCR) → " + code("s04d_charter_llm_ocr.py pack") + " → Claude 에게 \"지시.md 대로 전사해 줘\" → " + code("… ingest"), cards)

    # 1-5
    dong = by["동양"]
    an = rcsv(R / "data/final/agm_notices.csv")
    e6 = sorted((R / "data/raw/opendart_list").glob("E006_Y_2026*_p001.json"))
    cards = []
    if e6:
        j = rj(e6[-1])
        cards.append(card("받은 그대로: 소집공고 목록 한 쪽", e6[-1], R,
                          jpre({k: j[k] for k in ("status", "total_count", "total_page") if k in j} | {"list": trim(j.get("list", []), items=2)}), "메모장 · 크롬",
                          "사업보고서 목록과 같은 꼴. <code>report_nm</code> 이 '주주총회소집공고'"))
    cards.append(card(f"정리한 목록: 공고 {len(an):,}건 (세트 회사만)", R / "data/final/agm_notices.csv", R,
                      table([r for r in an if r["stock_code"] in codes], ["corp_name", "rcept_dt", "rcept_no", "report_nm", "agm_kind", "has_charter_amend"],
                            ["회사", "접수일", "접수번호", "보고서명", "주총", "정관의 변경"], mark=lambda r: r["stock_code"] == dong["종목코드"]),
                      "엑셀", "공고 1건 = 1행. 칠한 행 = 동양(제출 뒤 공고 1건, 정관의 변경 있음)", wide=True))
    cards.append(card("주주총회 결과 (KIND): 가결 여부", R / "data/interim/s09e_agm_results.json", R,
                      jpre(trim({k: v for k, v in rj(R / "data/interim/s09e_agm_results.json").items() if v.get("stock_code") == by["신풍"]["종목코드"]}, items=3)),
                      "메모장", "'주주총회소집결의'는 받지 않는다. 가결 여부는 KIND 주주총회결과로 본다. (신풍)",
                      src=[("KIND 주총 결과 (신풍)", by["신풍"]["KIND 주주총회결과"]), ("소집공고 (신풍)", by["신풍"]["근거 소집공고"])]))
    add("p1-5", "1-5", "주주총회소집공고 목록 받기",
        "OpenDART 에 주주총회소집공고(E006) 최종본 목록을 시장 전체로 받아 코스피 회사만 거른다. 회사마다 사업보고서 낸 날 ~ 기준일 공고를 센다(앞선 공고는 s09i · s09j).",
        code("scripts/s05_agm_list.py") + " · " + code("s09i_pre_agm.py") + " · " + code("s09j_early_agm.py list") + " · KIND " + code("s09e_agm_result_kind.py"), cards)

    # 1-6
    sp = next((R / "data/agm").glob(f"{by['신풍']['종목코드']}_*/20260706_20260706000216"), None)
    po = next((R / "data/agm_pre").glob(f"{by['팬오션']['종목코드']}_*/20260303_20260303002348"), None)
    cards = []
    if sp:
        xml = next(sp.glob("*.xml"), None)
        cards += [card("공고 폴더 (신풍 임시주총)", sp, R, listing(sp), "탐색기",
                       f'사람이 읽을 화면은 DART: <a href="{by["신풍"]["근거 소집공고"]}">공고 열기</a> (HTML 은 따로 저장하지 않는다)'),
                  card("원문 XML 앞부분", xml, R, pre(head(xml, 10)) if xml else "", "크롬 (태그째 보인다)"),
                  card("정관의변경.txt: 변경 전 / 변경 후 대비표", sp / "정관의변경.txt", R, pre(excerpt(sp / "정관의변경.txt", ["기준일", "배당"], 4, 16)), "메모장")]
    if po:
        cards.append(card("앞선 공고 (팬오션 3월 정기주총, data/agm_pre)", po / "정관의변경.txt", R, pre(excerpt(po / "정관의변경.txt", ["기준일"], 4, 14)), "메모장"))
    add("p1-6", "1-6", "소집공고 원문 받기 (XML)",
        "공고마다 OpenDART <code>document.xml</code>(원문 XML)을 받고, '정관의 변경' 절이 있으면 그 절만 글로 뽑아 <code>정관의변경.txt</code> 로 둔다.",
        code("scripts/s06_agm_xml.py") + " (앞선 공고는 s09i · s09j " + code("fetch") + ")", cards)

    # 1-6+
    ex = {r["stock_code"]: r for r in rjsonl(R / "data/interim/s09a_excerpts.jsonl")}
    cd = rcsv(R / "data/final/charter_dividend_record_date.csv")
    mx = ex.get(mic["종목코드"], {})
    cards = [
        card("배당 조항 발췌: s09a_excerpts.jsonl (미창석유공업)", R / "data/interim/s09a_excerpts.jsonl", R,
             pre(cut(mx.get("excerpt", ""), 1600)), "크롬", "정관 전체에서 배당기준일 관련 대목만. Claude 는 이것을 읽고 판별한다"),
        card("판별 결과 · 지금 태그: charter_dividend_record_date.csv (세트 회사)", R / "data/final/charter_dividend_record_date.csv", R,
             table([r for r in cd if r["stock_code"] in codes], ["corp_name", "tag", "tag_current", "basis_kind", "basis_article", "confidence"],
                   ["회사", "첨부 정관", "지금", "근거 종류", "근거 조문", "확신도"], mark=lambda r: r["tag"] != r["tag_current"]),
             "엑셀", "칠한 행 = 첨부 정관 태그와 지금 태그가 다른 회사(주총 안건 · 전년도 정관으로 바뀜)", wide=True),
        card("웹페이지 (대시보드)", R / "site" / "index.html", R,
             '<p class="dash"><a class="open" href="site_part1/index.html" target="_blank" rel="noopener">1부 결과 대시보드 열기</a></p>' + "<p>'배당기준일' 탭 → 회사 검색 → 근거 문구 · 근거 그림 · DART/KIND 링크. 14사가 다시 들어와 있다.</p>",
             "크롬 (사본 폴더에서 <code>python -m http.server</code> → localhost:8000/site/)",
             "위 링크는 1부를 다 돌린 사본의 대시보드를 강의 자료로 복사해 둔 것(웹에서도 열린다). '파일 열기'는 이 PC 의 사본을 연다."),
    ]
    add("p1-7a", "1-6+", "태그 달기와 웹페이지 (짧게)",
        "배당 조항을 발췌 → 서브에이전트가 태그 판별 → 주총 안건 · 가결을 반영해 '지금 태그' → 웹페이지.",
        code("s09a") + " → " + code("s09b pack · 서브에이전트 · ingest") + " → " + code("s09c") + " → " + code("s10") + " · 확인 " + code("lecture/check_set.py"), cards)

    # 1-7 특이 케이스
    e9 = rj(R / "data/interim/s09e_agm_results.json")
    cards = []
    special = [("팬오션", "agm_pre", "20260303002348", ["기준일"]), ("신풍", "agm", "20260706000216", ["기준일"]),
               ("한세엠케이", "agm_early", "20250311000547", ["기준일", "배당"]), ("조비", "agm_pre", "", ["기준일", "정관"]),
               ("삼양패키징", "agm_pre", "20260220001743", ["기준일", "배당"]), ("영풍", "agm_pre", "20260310003081", ["기준일", "배당"])]
    for name, base, rc, keys in special:
        r = by[name]
        d = next((R / "data" / base).glob(f"{r['종목코드']}_*/*{rc}"), None) if rc else next((R / "data" / base).glob(f"{r['종목코드']}_*/*"), None)
        res = e9.get(rc) if rc else None
        extra = ""
        if res:
            extra = jpre({k: res.get(k) for k in ("result_title", "agm_date", "passed", "record_date_vote", "note") if k in res})
        body = (pre(excerpt(d / "정관의변경.txt", keys, 3, 12)) if d else '<p class="muted">(폴더 없음)</p>') + extra
        body = VD.special_intro(name) + '<div class="fh">결과물</div>' + body
        cards.append(((int(r['순서']), 0), card(f"{r['순서']}. {name}: {r['보여 줄 것']}", d / "정관의변경.txt" if d else None, R, body, "메모장",
                          f"태그 {r['첨부 정관 태그']} → {r['지금 태그']}" + (" · 아래는 KIND 주주총회결과" if res else ""),
                          src=[("KIND 주총 결과", (res or {}).get("result_url") or r["KIND 주주총회결과"]), ("사업보고서", r["DART"])])))
    for name, keys in [("현대모비스", ["⑥"]), ("한미반도체", ["3월 7일", "3월7일"]), ("한화머시너리앤서비스홀딩스", ["제60조", "이익배당"])]:
        r = by[name]
        f = R / r["정관 전문(열어 볼 파일)"]
        body = pre(excerpt(f, keys, 2, 12))
        if r["그림 폴더"]:
            gd = R / r["그림 폴더"]
            body += imgs(gd, sorted(p.name for p in gd.glob("*.jpg"))[:2]) if gd.exists() else ""
        body = VD.special_intro(name) + '<div class="fh">결과물</div>' + body
        cards.append(((int(r['순서']), 0), card(f"{r['순서']}. {name}: {r['보여 줄 것']}", f, R, body, "메모장", f"태그 {r['첨부 정관 태그']} → {r['지금 태그']} · 근거 {r['근거 조문']}",
                          src=[(r["근거 공시"].split(" ")[0] if name.startswith("한화") else "사업보고서", r["DART"])])))
    sy = rj(R / "data/interim/s09f_prev.json").get(by["삼양패키징"]["종목코드"], {}) if (R / "data/interim/s09f_prev.json").exists() else {}
    if sy:
        cards.append(((int(by["삼양패키징"]["순서"]), 1), card("10. 삼양패키징: 전년도 사업보고서 정관으로 다시 판별 (s09f_prev.json)", R / "data/interim/s09f_prev.json", R,
                          jpre({k: sy.get(k) for k in ("prev_report_nm", "prev_rcept_no", "charter_fulltext_txt")} |
                               {"output.tag": (sy.get("output") or {}).get("tag"),
                                "notices": [{"rcept_no": n["rcept_no"], "tag_after": (n.get("output") or {}).get("tag_after")} for n in sy.get("notices") or []]}),
                          "메모장", "올해 첨부 정관 PDF 가 잠겨 → 전년도 정관(정관yes) + 2026.02 주총 안건(정관no)",
                          src=[("전년도 사업보고서", DART + sy["prev_rcept_no"]) if sy.get("prev_rcept_no") else ("", ""),
                               ("올해 사업보고서", by["삼양패키징"]["DART"])]
                              + [("소집공고 " + n["rcept_no"][:8], DART + n["rcept_no"]) for n in sy.get("notices") or []])))
    cards = [c for _, c in sorted(cards, key=lambda x: x[0])]  # 회사 번호 순 (소집공고 · 정관 글 카드를 따로 만들어 섞였다)
    cards.insert(0, card("견줄 기준: 보통 회사의 경로", None, None, VD.legend() + VD.flow(VD.BASE, "보통 회사는 이 다섯 단계로 끝난다"), "",
                         "아래 회사마다 '무엇이 특이한가'와 업무 흐름을 그렸다. 빨간 번호 단계가 보통 회사에는 없는, 더 받거나 따로 판단한 부분이다."))
    add("p1-8", "1-7", "특이 케이스: 받는 공시 · 판별 · 저장 위치",
        "첨부 정관만으로 지금 정관을 알 수 없거나, 정관 구조 · 공시가 남달라 따로 판단한 회사들. 회사마다 무엇이 특이한지와 업무 흐름(어느 원천에서 무엇을 더 받아 어떻게 판단했나)을 그리고, 그 아래 결과물을 붙였다.",
        "s09i · s09j · s09d · s09e · s09f · s04e (회사마다 다름)", cards)
    return "".join(secs), nav


# ── 2부 ──────────────────────────────────────────────────────────────────────
def part2() -> tuple[str, list[tuple[str, str]]]:
    R, O = P2, P1
    PV = R / "data/prev_year/2026-11-16/data"
    logs = LOGS / "part2"
    nav, secs = [], []

    def add(sid, num, title, *a, **k):
        nav.append((sid, f"{num} {title}"))
        secs.append(step(sid, num, title, *a, **k))

    # 2-0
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
    add("p2-0", "2-0", "무엇을 기준으로 어느 기간을 받나",
        "기준일 하나(이 날까지 접수된 공시)에서 공시마다 기간을 정한다. <b>1년 창은 사업보고서에만</b> 있고, 정관은 그 보고서를 따라가며, 소집공고는 회사마다 사업보고서 낸 날을 기준으로 앞뒤를 자른다.",
        "기준일만 바꾼다: " + code("KC_AS_OF=2026-12-12"),
        [card("공시별 받는 기간", None, None, table(win, ["공시", "기준", "기간", "a", "b"], ["공시", "무엇을 기준으로", "받는 기간", "11/16 기준", "12/12 기준"]), wide=True),
         card("새 사업보고서를 낸 회사는 소집공고 창이 통째로 옮긴다: 신한알파리츠", None, None,
              table(alpha, ["", "a", "b"], ["", "11/16 기준", "12/12 기준"]), note="그래서 같은 공고가 ①→②, ②→③으로 자리를 옮긴다. 없어진 것이 아니다.", wide=True)])

    # 2-1 공시 목록
    meta = rj(R / "data/interim/s01_meta.json")
    mn = rj(R / "data/interim/s02_market.json")
    ro = {r["rcept_no"] for r in rj(O / "data/interim/s01_reports.json")}
    newk = [r for r in rj(R / "data/interim/s01_reports.json") if r["rcept_no"] not in ro and mn[r["rcept_no"]]["market"] == "코스피"]
    add("p2-1", "2-1", "사업보고서 목록: 새로 나온 보고서",
        "기준일을 옮겨 목록을 새로 받고, <b>작년(11/16) 목록과 접수번호 · 보고서명이 같은 보고서</b>를 골라 둔다. 같은 보고서는 뒤 단계에서 다시 받지 않는다.",
        code("KC_AS_OF=2026-12-12 python -X utf8 scripts/s01_list.py") + " → " + code("s02_market.py"),
        [card("s01_meta.json: 같은 보고서 명단", R / "data/interim/s01_meta.json", R,
              jpre({k: v for k, v in meta.items() if k != "same_as_prev"} | {"same_as_prev": trim(meta["same_as_prev"], items=3)}), "메모장",
              f"전체 시장 {meta['n_reports']:,}사 중 같은 보고서 <b>{meta['n_same_as_prev']:,}</b> · 바뀐 보고서 <b>{meta['n_reports'] - meta['n_same_as_prev']}</b>"),
         card(f"코스피에서 새로 들어온 보고서 {len(newk)}건", R / "data/final/kospi_charter.xlsx", R,
              table(newk, ["rcept_dt", "stock_code", "corp_name", "report_nm", "rcept_no"], ["접수일", "종목코드", "회사", "보고서", "접수번호"],
                    mark=lambda r: "리츠" in r["corp_name"]), "엑셀",
              "칠한 행 = 리츠 5사(새 결산기). 나머지 3건은 정정. 빠진 회사 1: 코람코더원리츠(12/12 상장 목록에 없음)", wide=True)])

    # 2-2 DART 화면 · 정관
    s03log = (logs / "p2_03_s03.log").read_text(encoding="utf-8") if (logs / "p2_03_s03.log").exists() else ""
    dm = R / "data/raw/dart_main"
    ad = sorted((R / "data/charter").glob("293940_*/*"))
    sk = sorted((R / "data/charter").glob("395400_*/*/charter.txt"))
    diff = ""
    if len(sk) >= 2:
        a, b = sk[-2].read_text(encoding="utf-8").splitlines(), sk[-1].read_text(encoding="utf-8").splitlines()
        dl = [x for x in difflib.unified_diff(a, b, "작년 정관", "새 정관", lineterm="", n=1) if not x.startswith("@@")]
        diff = "\n".join(cut(x, 200) for x in dl[:24])
    cards = [card("DART 화면: 실제로 받은 것", dm, R, pre(s03log.strip()) + listing(dm), "탐색기",
                  "882건 중 873건은 받아 둔 기록(git 의 <code>s03_main.json</code>)을 썼다 → 새로 받은 화면 9개")]
    for d in ad[-2:]:
        cards.append(card(f"정관 폴더: 신한알파리츠 {'작년' if d == ad[-2] else '새것'}", d, R, listing(d, 8), "탐색기"))
    if diff:
        cards.append(card("SK리츠: 새 정관이 작년과 다른 곳", sk[-1], R, pre(diff, "diff"), "메모장 두 개를 나란히",
                          "리츠 4사는 글자가 똑같고 SK리츠만 166자 늘었다. 2026.9.17 개정(전자주주총회 조항 신설 등)이다. 글이 바뀌어 배당 조항 발췌도 달라졌으므로 다시 판별 → 그래도 정관yes", wide=True,
                          src=[("작년 " + lab, u) for lab, u in dart_src(sk[-2])] if len(sk) > 1 else None))
    add("p2-2", "2-2", "DART 화면 · 정관: 새 보고서만 받기",
        "같은 보고서는 DART 화면을 다시 받지 않고, 같은 첨부 정관은 받아 둔 폴더를 그대로 쓴다. 새 정관은 작년 폴더 <b>옆에</b> 새 폴더로 생긴다.",
        code("s03_dart_main.py") + " → " + code("s04_charter.py") + " → " + code("s04c · s04b · s04d pack"), cards)

    # 2-3 소집공고
    def rows(p):
        return {r["rcept_no"]: r for r in rcsv(p)}
    ao, an = rows(O / "data/final/agm_notices.csv"), rows(R / "data/final/agm_notices.csv")
    na = sorted((r for k, r in an.items() if k not in ao), key=lambda r: r["rcept_no"])
    cj = next((R / "data/agm").glob("000120_*/20261118_20261118000109"), None)
    yes = lambda r: str(r["has_charter_amend"]).lower() in ("true", "1", "y")  # noqa: E731
    cards = [card(f"새 소집공고 {len(na)}건 (11/17 ~ 12/12 · 원본 {len(ao)} → {len(an)})", R / "data/final/agm_notices.csv", R,
                  table(na, ["rcept_dt", "corp_name", "report_nm", "rcept_no", "agm_kind", "has_charter_amend"], ["접수일", "회사", "보고서명", "접수번호", "주총", "정관의 변경"], mark=yes),
                  "엑셀", f"칠한 행 = '정관의 변경' 안건이 있는 공고 {sum(map(yes, na))}건. 그중 배당기준일 문구가 걸린 것은 CJ대한통운 1건", wide=True)]
    if cj:
        cards.append(card("CJ대한통운 11/18 임시주총: 정관의변경.txt", cj / "정관의변경.txt", R, pre(excerpt(cj / "정관의변경.txt", ["기준일", "배당"], 4, 16)), "메모장",
                          "분기배당 조항(제39조의2)의 '기준일' 문구가 걸려 판별로 넘어갔다 → 서브에이전트: <b>결산배당</b> 기준일은 안 바뀜 → 정관no 그대로"))
    add("p2-3", "2-3", "소집공고: 새 공고만 받기",
        "소집공고 <b>목록</b>은 회사와 상관없이 매번 새로 받는다(사업보고서가 그대로여도 그 뒤 주총에서 정관을 바꿀 수 있다). 원문은 받은 접수번호면 다시 받지 않는다.",
        code("s05_agm_list.py") + " → " + code("s06_agm_xml.py") + " · " + code("s09i · s09j fetch") + " · " + code("s09e"), cards)

    # 2-4 이어받기
    cr = rj(R / "data/interim/s09n_carry.json")
    ca = (logs / "p2_16_carry_agm.log").read_text(encoding="utf-8") if (logs / "p2_16_carry_agm.log").exists() else ""
    res = {r["stock_code"]: r for r in rjsonl(R / "data/interim/s09b_results.jsonl") if r.get("runner") == "claude-code-subagent"}
    newt = [{"회사": r["corp_name"], "태그": (r.get("output") or {}).get("tag"), "근거": (r.get("output") or {}).get("basis_article"),
             "설명": (r.get("output") or {}).get("note")} for r in res.values()]
    cards = [card("정관 판별 이어받기: s09n_carry.json", R / "data/interim/s09n_carry.json", R,
                  jpre({"counts": cr.get("counts"), "changed": cr.get("changed"), "gone": cr.get("gone")}), "메모장",
                  "배당 조항 발췌가 작년 글자와 같은 회사는 작년 판정을 그대로 → Claude 는 <b>달라진 회사만</b> 읽는다"),
             card("새로 판별한 정관 (서브에이전트)", R / "data/interim/s09b_agent", R, table(newt, ["회사", "태그", "근거", "설명"]), "탐색기 (in/ · out/)",
                  "둘 다 작년과 같은 판정", wide=True),
             card("주총 안건 판별 이어받기: carry-agm", logs / "p2_16_carry_agm.log", REPO, pre(ca.strip()), "메모장",
                  "같은 공고 · 같은 첨부 정관 판정이면 작년 안건 판별 그대로. 새로 판별한 3사: CJ대한통운(새 공고) · 이지스밸류플러스리츠 · 삼양패키징")]
    add("p2-4", "2-4", "판별: 같으면 이어받기",
        "작년 판 보관(<code>s09n archive</code>) 뒤, 발췌가 같은 회사의 판정과 같은 공고의 안건 판별을 작년 것에서 가져온다. 남은 것만 서브에이전트가 판별한다.",
        code("s09a") + " → " + code("s09n carry --apply") + " → " + code("s09b pack · 서브에이전트 · ingest") + " → " + code("s09d/s09i/s09j pack") + " → " + code("s09n carry-agm --apply") + " → 남은 것 판별", cards)

    # 2-5 작년 비교
    yoy = rcsv(R / "data/final/dividend_yoy.csv")
    from collections import Counter
    cnt = Counter(r.get("change") for r in yoy)
    other = [r for r in yoy if r.get("change") != "같음"]
    cols = [c for c in ("stock_code", "corp_name", "table", "change", "tag_before", "tag_after", "reason") if yoy and c in yoy[0]]
    cards = [card(f"작년 대비: dividend_yoy.csv ({', '.join(f'{k} {v:,}' for k, v in cnt.items())})", R / "data/final/dividend_yoy.csv", R,
                  table(other, cols), "엑셀", "판정이 바뀐 회사 0 · 빠진 회사 1(상장폐지)", wide=True),
             card("작년 판 보관본", PV.parent, R, listing(PV.parent), "탐색기", "<code>s09n archive</code> 가 만든다. 작년 결과 표 · 중간 파일 · 웹페이지 데이터"),
             card("웹페이지 (대시보드): 1부 결과와 2부 결과", R / "site" / "index.html", R,
                  '<p class="dash"><a class="open" href="site_part1/index.html" target="_blank" rel="noopener">1부 결과 (11/16 기준)</a><a class="open" href="site_part2/index.html" target="_blank" rel="noopener">2부 결과 (12/12 기준)</a></p>' +
                  "<p>두 화면을 나란히 연다. 예: <b>신한알파리츠</b>는 2부에서 새 사업보고서(2026.11.27)로 근거가 바뀌고, <b>CJ대한통운</b>은 11/18 임시주총 공고가 소집공고 표에 새로 들어온다.</p>",
                  "크롬", "2부 사본의 대시보드(<code>site/</code>)는 <code>run_p2c.sh</code> 의 s10 이 12/12 기준으로 다시 만든다. 위 링크는 그것을 강의 자료로 복사해 둔 것이다.")]
    add("p2-5", "2-5", "작년과 비교",
        "세 표를 종목코드로 합쳐 작년 '지금 태그'와 올해 '지금 태그'를 견준다: 같음 · 바뀜 · 새로 들어옴 · 빠짐.",
        code("s09c") + " → " + code("s10") + " → " + code("s09n compare --prev 2026-11-16"), cards)
    return "".join(secs), nav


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
@media(max-width:820px){.wrap{display:block}nav{position:static;width:auto;height:auto;border-right:0;border-bottom:1px solid var(--line)}}
@media print{nav{display:none}pre,.tw{max-height:none}.card{break-inside:avoid}}
"""


def main() -> None:
    s1, n1 = part1()
    s2, n2 = part2()
    nav = ('<h2>시작</h2><a href="#p0">0 한눈에: 어떤 데이터를 어디서 받아 어디에 쓰나</a>'
           + '<h2>1부: 올해 한 일 (11/16 기준 · 14사)</h2>' + "".join(f'<a href="#{i}">{E(t)}</a>' for i, t in n1)
           + '<h2>2부: 내년 절차 (12/12 기준으로 다시)</h2>' + "".join(f'<a href="#{i}">{E(t)}</a>' for i, t in n2))
    s0, n0 = part0()
    page = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>kospi-charter 강의: 단계별 보기</title><style>{CSS}{VD.CSS}</style></head><body>
<header><h1>kospi-charter 강의: 단계별 보기</h1>
<p>단계마다 <b>무엇이 받아지거나 만들어졌고 · 어디에 있고 · 어떻게 생겼나</b>. 파일 내용은 {datetime.now():%Y-%m-%d %H:%M} 에 강의 사본에서 읽어 넣었다.
1부 <code>{E(rel(P1, REPO))}</code> · 2부 <code>{E(rel(P2, REPO))}</code> (강의 폴더 기준). '열기' 링크는 강의 자료를 받은 PC 의 사본을 연다. 자세한 설명은 <code>lecture/강의안내.md</code>.</p></header>
<div class="wrap"><nav>{nav}</nav><main>
{s0}
<div class="part"><h2>1부: 올해 어떻게 했나</h2><p>코스피 14사를 지우고 처음부터 다시 받아 같은 결과가 나오는지 보인다.</p></div>{s1}
<div class="part"><h2>2부: 내년에 새 인수자는 어떻게 하나</h2><p>기준일만 11/16 → 12/12 로 옮겨 다시 돌렸더니 무엇이 새로 나오고, 무엇을 그대로 쓰는가.</p></div>{s2}
</main></div>
<script>{{const L=[...document.querySelectorAll('nav a')],M=new Map(L.map(a=>[a.getAttribute('href').slice(1),a]));
const io=new IntersectionObserver(es=>{{for(const e of es)if(e.isIntersecting){{L.forEach(a=>a.classList.remove('on'));M.get(e.target.id)?.classList.add('on')}}}},{{rootMargin:'0px 0px -70% 0px'}});
document.querySelectorAll('section[id]').forEach(s=>io.observe(s))}}</script></body></html>"""
    page = page.replace("—", "-")  # 페이지에 넣은 파일 내용(로그 · 지시문 등)의 em-dash 도 없앤다 (2026-12-13 요청)
    page = re.sub(r"[A-Za-z]:(?:\\\\|\\|/)+Users(?:\\\\|\\|/)+[^\\/\s`'\"&<]+(?:\\\\|\\|/)+", "~/", page)  # 넣은 파일 속 이 PC 사용자 폴더를 가린다 (공개 레포)
    OUT.write_text(page, encoding="utf-8")
    print(f"→ {OUT}  ({OUT.stat().st_size / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
