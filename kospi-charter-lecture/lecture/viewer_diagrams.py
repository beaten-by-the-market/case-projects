"""단계별 보기의 도식 — 개괄(어떤 데이터를 어디서 받아 어디에 쓰나)과 특이 케이스별 업무 흐름.

make_viewer.py 가 불러 쓴다. 외부 스크립트(Mermaid 등) 없이 HTML · CSS 로만 그린다 —
강의장 인터넷이 막히거나 미리보기 창(네트워크 없음)에서 열어도 도식이 그대로 보이게 (2026-12-13).
사실(날짜 · 조항 · 판정)은 1부 사본의 결과 파일과 lecture_set.csv 에서 확인해 적었다.
"""
from __future__ import annotations

import html

E = html.escape

# 원천 — 색으로 구분한다
SRC = {
    "od": ("OpenDART API", "s-od"),
    "dw": ("DART 공시 화면", "s-dw"),
    "kind": ("KIND", "s-kind"),
    "ai": ("Claude 서브에이전트", "s-ai"),
    "loc": ("사본 안 처리", "s-loc"),
    "man": ("손으로 정한 것", "s-man"),
}

CSS = """
:root{--c-od:light-dark(#0b4f8a,#7fb0e0);--c-dw:light-dark(#4f7cac,#a9c4e3);--c-kind:light-dark(#2d6a4f,#7cc3a0);
 --c-ai:light-dark(#6a4c93,#b9a2dd);--c-loc:light-dark(#7a828f,#9aa2b1);--c-man:light-dark(#9a6200,#e0b058);
 --t-y:light-dark(#1f6b45,#8fd4ad);--t-n:light-dark(#b0161f,#ff8a8a);--t-q:light-dark(#8a6400,#e7c46a)}
.sc{display:inline-flex;align-items:center;gap:5px;font-size:13px;line-height:1.4;color:var(--mut);margin:0 10px 2px 0;white-space:nowrap;font-weight:600}
.sc::before{content:"";width:9px;height:9px;border-radius:2px;background:currentColor;flex:none}
.s-od{color:var(--c-od)}.s-dw{color:var(--c-dw)}.s-kind{color:var(--c-kind)}.s-ai{color:var(--c-ai)}.s-loc{color:var(--c-loc)}.s-man{color:var(--c-man)}
.tg{display:inline-block;padding:0 4px;font-weight:700;font-size:13px;margin:0 2px;border:1px solid currentColor;border-radius:3px;line-height:1.35}
.tg-Y{color:var(--t-y)}.tg-N{color:var(--t-n)}.tg-YorN{color:var(--t-q)}.tg-Q{color:var(--mut)}
.why{margin:4px 0 16px;font-size:15px;max-width:920px}
.why b.h{display:block;font-size:13px;color:var(--mut);font-weight:700;margin-bottom:3px}
.fh{font-size:13px;color:var(--mut);font-weight:700;margin:6px 0 8px}
.flow{margin:0 0 18px;max-width:980px}
.fn{display:grid;grid-template-columns:30px minmax(0,1fr);column-gap:12px;position:relative}
.fn:not(:last-child)::before{content:"";position:absolute;left:11px;top:24px;bottom:2px;width:1px;background:var(--line)}
.fn .no{width:23px;height:23px;border-radius:50%;border:1.5px solid var(--ink);background:var(--bg);color:var(--ink);display:flex;align-items:center;justify-content:center;font-size:12.5px;font-weight:700;position:relative;z-index:1;font-variant-numeric:tabular-nums}
.fn.extra .no{border-color:var(--hot);color:var(--hot)}
.fn.check .no{border-color:var(--acc);color:var(--acc);border-radius:3px;transform:rotate(45deg)}.fn.check .no>*{transform:rotate(-45deg)}
.fn.end .no{background:var(--ink);color:var(--bg);border-radius:3px}
.fb{padding:1px 0 14px;min-width:0}
.fb .ft{font-weight:700;font-size:14.5px}
.fn.end .fb .ft{font-weight:700}
.fb .fd{font-size:14px;color:var(--ink);margin-top:2px}
.fb .fs{float:right;font-size:13px;color:var(--mut);margin-left:12px}
.fb .br{display:block;font-size:14px;margin-top:3px}
.fb .xl{display:inline-block;font-size:13px;color:var(--hot);margin-left:8px;font-weight:600}
.lg{font-size:13px;color:var(--mut);margin:0 0 14px;display:flex;flex-wrap:wrap;align-items:center;gap:2px 0}
.lg i{font-style:normal;margin:0 6px 0 14px;font-weight:700}.lg .x{color:var(--hot)}.lg .c{color:var(--acc)}
.dgx{overflow-x:auto;padding-bottom:4px}
.ipo{display:grid;grid-template-columns:minmax(250px,1.15fr) 34px minmax(210px,.9fr) 34px minmax(250px,1.15fr);min-width:880px;align-items:stretch}
.ipo .hd{font-size:13px;color:var(--mut);font-weight:700;padding:0 0 8px}
.ipo .ar{position:relative}
.ipo .ar::before{content:"";position:absolute;left:6px;right:9px;top:50%;height:1px;background:var(--mut)}
.ipo .ar::after{content:"";position:absolute;right:4px;top:calc(50% - 4px);border:4px solid transparent;border-left:6px solid var(--mut);border-right:0}
.ipo .dn{position:relative;height:22px}
.ipo .dn::before{content:"";position:absolute;left:50%;top:3px;bottom:7px;width:1px;background:var(--mut)}
.ipo .dn::after{content:"";position:absolute;left:calc(50% - 4px);bottom:2px;border:4px solid transparent;border-top:6px solid var(--mut);border-bottom:0}
.ipo .in,.ipo .ou{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:8px 2px;font-size:13.5px}
.ipo .in div{margin:1px 0 4px}
.ipo .st{border:1.5px solid var(--ink);border-radius:3px;padding:8px 12px;background:var(--bg)}
.ipo .st b{font-size:15px;display:block;line-height:1.35}.ipo .st code{color:var(--mut);font-size:13px}
.ipo .st .n{color:var(--acc);margin-right:8px;font-variant-numeric:tabular-nums}
.ipo .st.opt{border:1.5px dashed var(--hot)}.ipo .st.opt .n{color:var(--hot)}
.ipo .in.opt,.ipo .ou.opt{border-color:var(--line)}
.ipo .ou .use{color:var(--mut);display:block;margin-top:3px}
.ipo .sep{grid-column:1/-1;font-size:13.5px;color:var(--hot);font-weight:700;padding:18px 0 8px;margin-top:14px;border-top:1px dashed var(--line)}
table.srct td:first-child{white-space:nowrap}
"""


def sc(k: str) -> str:
    lab, cls = SRC[k]
    return f'<span class="sc {cls}">{lab}</span>'


def tg(t: str) -> str:
    cls = {"Y": "tg-Y", "N": "tg-N", "YorN": "tg-YorN"}.get(t, "tg-Q")
    return f'<span class="tg {cls}">{E(t)}</span>'


def flow(steps: list[dict], head: str = "업무 흐름") -> str:
    """세로 흐름 도식. step = {src: [키…], t: 제목, d: 설명(HTML), s: 스크립트, k: base|extra|check|end, br: [갈래 문장…]}"""
    out = []
    for i, s in enumerate(steps, 1):
        k = s.get("k", "base")
        srcs = "".join(sc(x) for x in s.get("src", []))
        scr = f'<span class="fs"><code>{E(s["s"])}</code></span>' if s.get("s") else ""
        xl = '<span class="xl">보통 회사에는 없는 단계</span>' if k == "extra" else ""
        d = f'<div class="fd">{s["d"]}</div>' if s.get("d") else ""
        br = "".join(f'<span class="br">{b}</span>' for b in s.get("br", []))
        mark = "" if k in ("check", "end") else str(i)
        out.append(f'<div class="fn {k}"><div class="no"><span>{mark}</span></div><div class="fb">{scr}{srcs}'
                   f'<span class="ft">{s["t"]}</span>{xl}{d}{br}</div></div>')
    return f'<div class="fh">{E(head)}</div><div class="flow">{"".join(out)}</div>'


def legend() -> str:
    return ('<div class="lg"><i style="margin-left:0">원천</i>' + "".join(sc(k) for k in SRC)
            + '<i>단계</i><span class="x">빨간 번호 = 보통 회사에는 없는 단계</span>&nbsp;·&nbsp;<span class="c">마름모 = 판단</span>&nbsp;·&nbsp;검은 네모 = 결과</div>')


def why(text: str) -> str:
    return f'<div class="why"><b class="h">무엇이 특이한가</b>{text}</div>'


# ── 개괄 ─────────────────────────────────────────────────────────────────────
SOURCES = [
    ("od", "opendart.fss.or.kr · 인증키로 부르는 API",
     ["사업보고서 목록 <code>list.json</code> (A001)", "주주총회소집공고 목록 <code>list.json</code> (E006)", "소집공고 원문 <code>document.xml</code>"],
     "s01 · s05 · s06 · s09i · s09j · s09f · s04e agm"),
    ("dw", "dart.fss.or.kr · 사람이 보는 공시 화면을 그대로 받음 (IP 단위로 막히므로 다른 수집과 동시에 돌리지 않는다)",
     ["사업보고서 화면 <code>main.do</code> 의 본문 · 첨부 목록", "첨부 '정관' 화면 <code>viewer.do</code> · 그림 · PDF",
      "전년도 사업보고서의 정관 (첨부 정관을 못 읽을 때)", "증권신고서 · 분할계획서 (사업보고서가 없을 때)"],
     "s03 · s04 · s04c · s09f · s04e"),
    ("kind", "kind.krx.co.kr · 거래소 공시",
     ["기준일 현재 상장회사 목록 (코스피인지 · 코스닥인지)", "주주총회결과 (안건이 가결됐나)", "기타신고사항 (투자회사 정관)"],
     "s02 · s09e · s04e"),
    ("ai", "API 가 아니라 이 대화의 Claude 가 서브에이전트로 읽음 (지시.md 대로)",
     ["정관 그림 · PDF 쪽을 글자로 옮기기", "첨부 정관의 결산배당 기준일 태그", "소집공고 안건이 기준일 조항을 바꾸나"],
     "s04d · s04e llm · s09b · s09d · s09i · s09j · s09f"),
]


def sources_table() -> str:
    rows = "".join(f'<tr><td>{sc(k)}</td><td>{note}</td><td>{"<br>".join(items)}</td><td><code>{E(steps)}</code></td></tr>'
                   for k, note, items, steps in SOURCES)
    return ('<div class="tw" style="max-height:none"><table class="srct"><tr><th>원천</th><th>무엇인가</th><th>받는 데이터</th><th>받는 단계</th></tr>'
            + rows + "</table></div>")


def _row(inputs: list[tuple[str, str]], n: str, title: str, scripts: str, out: str, use: str, opt: bool = False) -> str:
    o = " opt" if opt else ""
    ins = "".join(f"<div>{sc(k)}{t}</div>" for k, t in inputs)
    return (f'<div class="in{o}">{ins}</div><div class="ar"></div>'
            f'<div class="st{o}"><b><span class="n">{n}</span>{title}</b><code>{E(scripts)}</code></div><div class="ar"></div>'
            f'<div class="ou{o}">{out}<span class="use">{use}</span></div>')


def _down() -> str:
    return '<div></div><div></div><div class="dn"></div><div></div><div></div>'


def overview() -> str:
    rows = [
        _row([("od", "사업보고서 목록 (기준일 전 1년, 정정된 최종본)"), ("kind", "기준일 현재 상장회사 목록")],
             "1", "대상 정하기", "s01 · s02",
             "회사마다 사업보고서 1건 + 소속시장<br><code>annual_reports.csv</code> · <code>kospi_charter.xlsx</code>",
             "→ <b>접수번호</b>가 뒤 단계 전부의 열쇠"),
        _row([("dw", "사업보고서 화면의 첨부 목록 → 첨부 '정관' 화면 · 그림 · PDF")],
             "2", "정관 받기", "s03 · s04 · s04c",
             "<code>data/charter/{코드}_{회사}/…/</code><br><code>charter.txt</code> · <code>img/</code> · <code>pdf/</code> · <code>meta.json</code>",
             "→ 3 (그림 · PDF 면) · 4 (판별 입력)"),
        _row([("loc", "정관 그림 · PDF 쪽"), ("ai", "쪽마다 보이는 글자 그대로 옮기기")],
             "3", "글자로 옮기기", "s04b · s04d",
             "<code>charter_llm.txt</code> (Windows OCR <code>charter_ocr.txt</code> 는 참고)", "→ 4 (판별 입력)"),
        _row([("loc", "정관 글에서 배당 · 기준일 대목 발췌"), ("ai", "판별 기준(tagging-guide)대로 태그")],
             "4", "첨부 정관 판별", "s09a · s09b",
             "<b>첨부 정관 태그</b> <code>tag</code><br>" + tg("Y") + tg("N") + tg("YorN") + tg("확인필요"),
             "→ 7 의 출발점"),
        _row([("od", "소집공고 목록 (E006). 회사마다 사업보고서 낸 날 기준 세 구간: 낸 뒤 ~ 기준일 · 내기 전 90일 · 2024-01-01 ~ 그 앞"),
              ("od", "소집공고 원문 → '정관의 변경' 절"), ("ai", "안건이 결산배당 기준일 조항을 바꾸나 · 첨부 정관에 이미 반영됐나")],
             "5", "그 뒤 정관이 바뀌었나", "s05 · s06 · s09i · s09j · s09d",
             "<code>data/agm*/…/정관의변경.txt</code> · 안건 판별", "→ 7 (바꾸는 안건이면)"),
        _row([("kind", "주주총회결과 (공고일 ~ 80일 안)")],
             "6", "가결됐나", "s09e", "<code>s09e_agm_results.json</code> (가결 · 부결)", "→ 7 (가결된 것만 반영)"),
        _row([("loc", "4 · 5 · 6 합치기"), ("ai", "재검토 기록 (s09_review, Claude 세션이 원문과 대조)")],
             "7", "지금 태그 · 웹페이지", "s09c · s10",
             "<b>지금 태그</b> <code>tag_current</code><br><code>charter_dividend_record_date.csv</code> · <code>site/</code>", "강의에서 여는 결과"),
    ]
    body = _down().join(rows)
    opt = ('<div class="sep">일부 회사만 더 받는 것 (특이 케이스, 1-7)</div>'
           + _row([("dw", "전년도 사업보고서의 첨부 정관"), ("od", "그 뒤 소집공고")],
                  "A", "첨부 정관을 못 읽을 때", "s09f",
                  "전년도 정관 태그 + 그 뒤 안건 판별", "예: 삼양패키징 (정관 PDF 암호화)", opt=True)
           + '<div style="grid-column:1/-1;height:8px"></div>'
           + _row([("kind", "상장했는데 사업보고서가 없는 회사"), ("dw", "증권신고서 · 분할계획서"), ("kind", "기타신고사항")],
                  "B", "사업보고서가 없을 때", "s02b · s04e · s07e",
                  "<code>data/charter_absent/…</code> · <code>absent_charter.csv</code>", "예: 한화머시너리앤서비스홀딩스 (분할 신규상장)", opt=True))
    head = '<div class="hd">받는 데이터 (원천)</div><div></div><div class="hd">단계</div><div></div><div class="hd">만드는 것 · 어디에 쓰나</div>'
    return f'<div class="dgx"><div class="ipo">{head}{body}{opt}</div></div>'


# ── 특이 케이스 ──────────────────────────────────────────────────────────────
BASE = [
    {"src": ["dw"], "t": "사업보고서 첨부 정관 받기", "s": "s03 · s04"},
    {"src": ["ai"], "t": "첨부 정관 태그 판별", "s": "s09b"},
    {"src": ["od", "ai"], "t": "사업보고서를 낸 뒤 소집공고 안건 판별", "s": "s05 · s06 · s09d"},
    {"src": ["kind"], "t": "안건이 가결됐나", "s": "s09e"},
    {"k": "end", "t": "지금 태그", "s": "s09c"},
]

SPECIAL: dict[str, dict] = {
    "팬오션": {
        "why": "사업보고서는 정기주총 1주쯤 전에 낸다(팬오션 2026-03-19 제출, 주총 03-27). 그래서 첨부 정관은 <b>주총 전 판</b>이다. "
               "그 주총의 소집공고(03-03)는 사업보고서보다 <b>먼저</b> 나와서, '낸 뒤 소집공고'(s05)만 보면 놓친다. "
               "사업보고서를 내기 전 90일의 공고를 따로 받아 본다.",
        "flow": [
            {"src": ["dw", "ai"], "t": "2026-03-19 사업보고서 첨부 정관 판별", "s": "s04 · s09b",
             "d": "제52조 ③ → 제16조(주주명부 폐쇄 및 기준일)의 12월 31일 → " + tg("Y")},
            {"k": "extra", "src": ["od"], "t": "사업보고서를 내기 전 90일 안의 소집공고 찾기", "s": "s09i targets",
             "d": "2026-03-03 [기재정정] 정기주총 소집공고 (2025-12-19 ~ 2026-03-18 구간)"},
            {"k": "extra", "src": ["od"], "t": "공고 원문을 받아 '정관의 변경' 절만 뽑기", "s": "s09i fetch",
             "d": "<code>data/agm_pre/028670_팬오션/20260303_…/정관의변경.txt</code>"},
            {"k": "check", "src": ["ai"], "t": "안건이 결산배당 기준일 조항을 바꾸나? 첨부 정관에 이미 반영됐나?", "s": "s09i pack · ingest",
             "br": ["→ 바꾼다: 제52조 ③의 '12월 31일 현재 주주' 문구를 이사회 결의로 기준일을 정하는 문구로 → " + tg("N"),
                    "→ 첨부 정관은 옛 문구 그대로라 아직 반영 안 됨"]},
            {"k": "check", "src": ["kind"], "t": "2026-03-27 정기주주총회결과", "s": "s09e", "br": ["→ 정관 안건 모두 가결 → 반영"]},
            {"k": "end", "t": "지금 태그 " + tg("N") + " · 웹페이지 '배당기준일' 탭 근거 종류 '주총소집공고'", "s": "s09c"},
        ],
    },
    "신풍": {
        "why": "사업보고서(2026-03-19)를 낸 <b>뒤</b> 7월 임시주총에서 기준일 조항을 바꿨다. "
               "첨부 정관만 보면 " + tg("Y") + " 이지만, 기준일까지 나온 소집공고 · 주총 결과를 이어 보면 지금은 " + tg("N") + " 이다. "
               "특이 케이스 중 가장 기본형(제출 뒤 주총)이다.",
        "flow": [
            {"src": ["dw", "ai"], "t": "2026-03-19 사업보고서 첨부 정관 판별", "s": "s04 · s09b",
             "d": "제45조 ③ → 제13조 ①의 12월 31일 → " + tg("Y")},
            {"k": "extra", "src": ["od"], "t": "사업보고서를 낸 날 ~ 기준일 사이 소집공고", "s": "s05 · s06",
             "d": "2026-07-06 임시주총 소집공고 → <code>data/agm/002870_신풍/20260706_…/정관의변경.txt</code>"},
            {"k": "check", "src": ["ai"], "t": "안건이 결산배당 기준일 조항을 바꾸나?", "s": "s09d",
             "br": ["→ 바꾼다: 제45조 ③의 '제13조 제1항에서 정한 날 현재' 고정을 이사회 결의 기준일 문구로 → " + tg("N")]},
            {"k": "check", "src": ["kind"], "t": "2026-07-21 임시주주총회 결과", "s": "s09e", "br": ["→ 정관 안건 모두 가결 → 반영"]},
            {"k": "end", "t": "지금 태그 " + tg("N"), "s": "s09c"},
        ],
    },
    "한세엠케이": {
        "why": "<b>회사 공시 오류 ① 첨부 정관이 옛 판.</b> 2025-03-26 정기주총에서 이미 기준일 조항을 이사회 결의로 바꿨는데, "
               "2026-03-18 사업보고서에는 바꾸기 <b>전</b> 문구의 정관을 첨부했다. 1년 전 주총이라 '내기 전 90일'(s09i)에도 들어오지 않는다. "
               "2024-01-01부터 그 앞의 소집공고까지 받아, 안건의 '변경 전' 문구가 첨부 정관과 같으면 옛 판으로 본다.",
        "flow": [
            {"src": ["dw", "ai"], "t": "2026-03-18 사업보고서 첨부 정관 판별", "s": "s04 · s09b",
             "d": "제52조 2항 '매결산기말 현재의 주주명부' → " + tg("Y")},
            {"k": "extra", "src": ["od"], "t": "2024-01-01 ~ '내기 전 90일' 앞의 소집공고 목록 · 원문", "s": "s09j list · targets · fetch",
             "d": "2025-03-11 정기주총 소집공고 → <code>data/agm_early/069640_한세엠케이/20250311_…/정관의변경.txt</code>"},
            {"k": "check", "src": ["ai"], "t": "안건의 '변경 전' 문구 = 첨부 정관 문구인가? (같으면 첨부 정관이 옛 판)", "s": "s09j pack · ingest",
             "br": ["→ 같다: 첨부 정관 = 개정 전 판", "→ '변경 후'는 이사회 결의로 기준일을 정하는 문구만 남음 → " + tg("N")]},
            {"k": "check", "src": ["kind"], "t": "2025-03-26 정기주주총회결과", "s": "s09e", "br": ["→ 제2호 의안 '정관 일부 변경의 건' 원안대로 승인 → 반영"]},
            {"k": "end", "t": "지금 태그 " + tg("N") + " · 웹페이지 '회사 공시 오류' 탭 '첨부 정관이 옛 판'", "s": "s09c"},
        ],
    },
    "조비": {
        "why": "<b>회사 공시 오류 ② 정관 변경을 다른 안건 항목에 기재.</b> 2026-03-11 정기주총 소집공고에서 정관 변경 대비표를 "
               "DART 서식의 '정관의 변경' 항목이 아니라 '재무제표의 승인' 항목 아래에 적었다. 서식 항목으로 찾으면 '정관의 변경 절 없음'이 된다. "
               "그래서 글에서 대비표 머리('변경전 내용 | 변경후 내용')를 찾는 대체 경로로 절을 뽑는다.",
        "flow": [
            {"src": ["dw", "ai"], "t": "2026-03-18 사업보고서 첨부 정관 판별", "s": "s04 · s09b",
             "d": "제41조 ③ → 제14조(기준일) ① → " + tg("Y")},
            {"src": ["od"], "t": "사업보고서를 내기 전 90일 안의 소집공고 원문", "s": "s09i fetch",
             "d": "2026-03-11 정기주총 소집공고 <code>document.xml</code>"},
            {"k": "check", "src": ["loc"], "t": "서식의 '정관의 변경' 항목이 있나?", "s": "s06 · s09i",
             "br": ["→ 없다 (대비표가 '재무제표의 승인' 항목 아래에 있음)"]},
            {"k": "extra", "src": ["loc"], "t": "대체 경로: 글에서 DART 표준 문구 · 대비표 머리로 절을 찾기", "s": "text_fallback",
             "d": "<code>data/agm_pre/001550_조비/20260311_…/정관의변경.txt</code> (앞부분에 재무제표 표가 같이 딸려 온다)"},
            {"k": "check", "src": ["loc"], "t": "바뀐 조항에 결산배당 기준일 문구가 있나?", "s": "s09i pack",
             "br": ["→ 없다: 제24조(대리인) · 제28조(이사 수) · 제33조의2 · 제35조의2 · 제45조(시행일)뿐 → 판별할 것 없음"]},
            {"k": "end", "t": "지금 태그 " + tg("Y") + " 그대로 · 웹페이지 '회사 공시 오류' 탭 '다른 안건 항목에 기재'", "s": "s09c"},
        ],
    },
    "삼양패키징": {
        "why": "<b>회사 공시 오류 ③ 첨부 정관을 읽을 수 없음.</b> 2026-03-13 사업보고서에 첨부한 정관 PDF 가 "
               "Azure Information Protection 으로 암호화돼 열리지 않는다(글자 0). 첨부 정관 태그가 " + tg("확인필요") + " 가 된다. "
               "그래서 <b>전년도</b> 사업보고서의 정관을 받아 판별하고, 그 뒤 소집공고 안건과 주총 결과를 이어 붙인다.",
        "flow": [
            {"src": ["dw"], "t": "2026-03-13 사업보고서 첨부 정관 PDF", "s": "s04 · s04c",
             "d": "PDF 가 암호화돼 본문 없음 → " + tg("확인필요")},
            {"k": "extra", "src": ["dw"], "t": "전년도 사업보고서(2025-03-18 제출, 2024.12)의 첨부 정관 받기", "s": "s09f fetch",
             "d": "<code>data/charter/272550_삼양패키징/20250318_10425470/</code>"},
            {"k": "extra", "src": ["ai"], "t": "전년도 정관 판별", "s": "s09f pack · ingest",
             "d": "제57조 ② '매결산기 말일 현재의 주주명부에 기재된 주주' → " + tg("Y")},
            {"k": "extra", "src": ["od"], "t": "전년도 보고서 뒤 · 올해 보고서 전 소집공고", "s": "s09f fetch · s09i",
             "d": "2026-02-20 정기주총 소집공고 → <code>정관의변경.txt</code>"},
            {"k": "check", "src": ["ai"], "t": "안건이 결산배당 기준일 조항을 바꾸나?", "s": "s09f · s09i",
             "br": ["→ 바꾼다: 제57조 ②의 결산기 말일 고정을 이사회 결의 기준일로 (배당절차 개선) → " + tg("N")]},
            {"k": "check", "src": ["kind"], "t": "2026-03-23 정기주주총회결과", "s": "s09e", "br": ["→ 정관 안건 모두 가결 → 반영"]},
            {"k": "end", "t": "첨부 정관 태그 " + tg("확인필요") + " → 지금 태그 " + tg("N") + " · '회사 공시 오류' 탭 '읽을 수 없음'", "s": "s09c"},
        ],
    },
    "현대모비스": {
        "why": "<b>회사 공시 오류 ④ 정관 문구 자체의 오류.</b> 첨부 정관 제46조에 ⑥항이 <b>두 개</b> 있다. "
               "'개정(23.3.22)' 표시가 붙은 이사회 결의 기준일 항과 '신설(22.3.23)' 표시가 붙은 제13조 ①의 날(12월 31일) 고정 항이다. "
               "개정 전 문구를 지우지 않고 남긴 것이다. 다른 데이터를 더 받지 않고, 재검토(Claude 세션이 원문과 대조, 사람 검토 아님)에서 개정 연도로 회사 뜻을 정했다.",
        "flow": [
            {"src": ["dw", "ai"], "t": "2026-03-09 사업보고서 첨부 정관 판별", "s": "s04 · s09b",
             "d": "⑥항 두 개가 함께 있어 Claude 는 " + tg("YorN") + " (확신 '보통')"},
            {"k": "extra", "src": ["ai"], "t": "재검토(Claude 세션이 원문과 대조): 두 ⑥항의 개정 표시를 견줌", "s": "s09_review.json",
             "br": ["→ '23년 개정이 '22년 신설 문구를 대체한 것으로 봄 → 이사회 결의 기준일 → " + tg("N")]},
            {"k": "end", "t": "첨부 정관 태그 · 지금 태그 " + tg("N") + " · '회사 공시 오류' 탭 '정관 문구 자체의 오류'", "s": "s09c"},
        ],
    },
    "한화머시너리앤서비스홀딩스": {
        "why": "2026-08 ㈜한화에서 인적분할해 새로 상장한 회사라 <b>사업보고서가 아직 없다</b> → s01 사업보고서 목록에 들어오지 않는다. "
               "자기 증권신고서도 없다(재상장). 그래서 모회사 ㈜한화의 회사분할결정 주요사항보고서(2026-05-14 [기재정정])에 첨부된 "
               "분할계획서 44쪽 중 <b>'분할신설회사 정관(안)' 24~38쪽</b>만 잘라 정관으로 쓴다.",
        "flow": [
            {"k": "extra", "src": ["kind", "od"], "t": "상장회사 목록엔 있는데 사업보고서 목록엔 없는 회사 찾기 · 왜 없는지", "s": "s02b",
             "br": ["→ 상장일이 조회기간 안이고 상장 뒤 사업보고서 없음 (신규상장)"]},
            {"k": "extra", "src": ["man"], "t": "근거문서 정하기: 모회사 분할계획서", "s": "s04e plan (MANUAL)", "d": "자동으로 고를 수 없어 스크립트의 MANUAL 목록에 근거와 함께 적어 둔다"},
            {"k": "extra", "src": ["dw"], "t": "㈜한화 회사분할결정의 첨부 '계약서(계획서)' 받기", "s": "s04e fetch",
             "d": "원문 44쪽 → <code>data/charter_absent_src/0220W0_…/</code>"},
            {"k": "extra", "src": ["loc"], "t": "정관(안) 24~38쪽만 잘라 정관 문서로", "s": "s04e fetch",
             "d": "<code>data/charter_absent/0220W0_…/20260514_11377947_p024-038/img/</code> (15장)"},
            {"src": ["ai"], "t": "15쪽 전사", "s": "s04e ocr · llm", "d": "<code>charter_llm.txt</code>"},
            {"src": ["ai"], "t": "정관 태그 판별", "s": "s09a · s09b --sfx absent",
             "d": "제60조(이익배당) 3) '이사회 결의로 … 기준일을 정할 수 있으며' → " + tg("N")},
            {"k": "check", "src": ["od"], "t": "분할계획서 뒤 소집공고", "s": "s04e agm",
             "br": ["→ 2026-09-08 임시주총 소집공고에 '정관의 변경'이 있으나 기준일 문구가 걸리지 않음 → 반영할 것 없음"]},
            {"k": "end", "t": "지금 태그 " + tg("N") + " · '배당 특이사항' 탭 '사업보고서 · 소집공고가 없음' · 엑셀 <code>absent_charter.csv</code>",
             "s": "s07e · s09c --sfx absent"},
        ],
    },
    "한미반도체": {
        "why": "대부분은 '결산기말(12월 31일) 현재 주주'에게 결산배당을 하는데, 한미반도체 정관은 "
               "<b>'3월 7일 24시 현재 주주명부상의 주주'</b>로 날짜를 박았다. 결산일과 다른 날이지만 날짜를 <b>정관이</b> 정했고 "
               "이사회가 정하는 문구가 없으므로 " + tg("Y") + " 이다. 다른 데이터를 더 받지 않는다. 보통 경로 그대로이고 해석만 남다르다.",
        "flow": [
            {"src": ["dw", "ai"], "t": "2026-03-12 사업보고서 첨부 정관 판별", "s": "s04 · s09b", "d": "제44조(이익배당) ②"},
            {"k": "check", "src": ["ai"], "t": "기준일을 정관이 정했나, 이사회가 정하나?",
             "br": ["→ 정관이 '3월 7일'로 고정 (결산일이 아니어도 고정은 고정) → " + tg("Y")]},
            {"k": "end", "t": "지금 태그 " + tg("Y") + " · '배당 특이사항' 탭 '정관 구조가 남달라 해석'", "s": "s09c"},
        ],
    },
    "영풍": {
        "why": "2026-03-10 정기주총 소집공고에 결산배당 기준일이 든 제42조 ①을 고치는 <b>주주제안</b>(제2-6호, 현물배당 도입)이 올라왔지만 "
               "03-25 주총에서 <b>부결</b>됐다. 게다가 그 안건은 배당 재산에 '기타의 재산'만 더하고 '매 결산기말 현재' 문구는 그대로였다. "
               "소집공고 안건만 보고 반영하면 안 되고, KIND 결과로 가결을 확인해야 하는 예.",
        "flow": [
            {"src": ["dw", "ai"], "t": "2026-03-17 사업보고서 첨부 정관 판별", "s": "s04 · s09b",
             "d": "제42조 ① '매 결산기말 현재' → " + tg("Y")},
            {"k": "extra", "src": ["od"], "t": "사업보고서를 내기 전 90일 안의 소집공고", "s": "s09i",
             "d": "2026-03-10 정기주총 소집공고 → <code>data/agm_pre/000670_영풍/20260310_…/정관의변경.txt</code>"},
            {"k": "check", "src": ["ai"], "t": "안건이 결산배당 기준일 조항을 바꾸나?", "s": "s09i pack · ingest",
             "br": ["→ 아니다: 제2-6호는 배당 재산만 넓힘 · 제2-7호는 중간배당 → 분기배당 → " + tg("Y") + " 그대로"]},
            {"k": "check", "src": ["kind"], "t": "2026-03-25 정기주주총회결과", "s": "s09e",
             "br": ["→ 제2-6호 <b>부결</b> → 어느 쪽이든 반영하지 않음"]},
            {"k": "end", "t": "지금 태그 " + tg("Y") + " 유지 · '배당 특이사항' 탭 '주총 안건 반영 주의'", "s": "s09c"},
        ],
    },
}


def special_intro(name: str) -> str:
    s = SPECIAL.get(name)
    return (why(s["why"]) + flow(s["flow"])) if s else ""
