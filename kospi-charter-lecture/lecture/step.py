"""강의 한 단계 돌리기 — 직원이 Claude 앱에 "1-3 단계 해 줘"라고 하면 Claude 가 이것을 돌린다 (CLAUDE.md).

    python -X utf8 lecture/step.py 1-3             한 단계
    python -X utf8 lecture/step.py 1-5             서브에이전트 단계: 준비(pack) 뒤, 띄울 서브에이전트와 그 지시를 출력
    python -X utf8 lecture/step.py 1-5 --finish    서브에이전트가 다 쓴 뒤: 결과 넣기(ingest)
    python -X utf8 lecture/step.py --list          단계 목록과 한 것
    python -X utf8 lecture/step.py 1-3 --redo      이미 한 단계를 다시
    python -X utf8 lecture/step.py --open          내 PC 판 단계별 보기를 브라우저로 연다
    python -X utf8 lecture/step.py --dashboard 1   내 1부(2 면 2부) 대시보드를 연다 — 끝날 때까지 도는 서버라 백그라운드로 돌린다

* 단계는 차례대로만 돈다(앞 단계를 안 했으면 거부). 단계 정의는 아래 STEPS — 단계별 보기(make_viewer.py)도 이것을 읽는다.
* 실행 기록: run_logs/steps/part1 · part2 (명령마다 한 파일) · 한 것: run_logs/steps/state.json (둘 다 git 에 넣지 않는다).
* 먼저 돌려 본 기록: lecture/ref_logs/ — 같은 이름의 기록과 견줘 '먼저 돌린 결과와 같음 / 다름'을 보인다.
* 단계가 끝나면 lecture/단계별보기_내PC.html 을 내 결과로 다시 만든다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import P1, P2, REPO, WORK  # noqa: E402

HERE = Path(__file__).resolve().parent
LOGS = REPO / "run_logs" / "steps"
STATE = LOGS / "state.json"
REF = HERE / "ref_logs"
AS_OF2 = "2026-12-12"
ZIP_URL = "https://drive.google.com/file/d/1z_emv-B8XQLAH56qw53FuQ2hITYIYMmk/view?usp=sharing"  # 인수인계 zip (2026-11-16 판, Google Drive)
PREV = "2026-11-16"


# ── 단계 정의 ──────────────────────────────────────────────────────────────────
# cmd: (기록 이름, [인자…], {환경}) — 인자 첫째가 '@' 로 시작하면 강의 폴더의 스크립트(작업 폴더도 강의 폴더), 아니면 사본의 scripts/…
#      '!' 로 시작하면 이 파일 안의 동작(아래 ACTIONS)
# agents: (data/interim 아래 서브에이전트 폴더, 'pages' | 'codes', 설명)
def C(label, *args, env=None, fail=None, skip_if=None):
    return (label, list(args), env or {}, {"fail": fail, "skip_if": skip_if})


# 넣기(ingest)가 '넣음'만 하고 형식 오류 · 빠진 결과를 남겨도 끝나는 코드는 0 이다 — 그런 줄이 있으면 실패로 본다
INGEST_BAD = r"(형식 오류|아직 없음|실패)\s*[1-9]"


STEPS: list[dict] = [
    # 0 · 준비
    dict(id="0-1", part=0, title="준비: 실습 자료 받기 · 사본 세우기", kind="setup",
         say="https://github.com/beaten-by-the-market/case-projects/tree/main/kospi-charter-lecture 의 README 에 있는 '다른 PC 에서 준비하기'대로 이 폴더에 준비해 줘. Git · Python 이 없으면 먼저 설치해 줘. 인수인계 zip 은 (zip 위치)에 있어. 키는 내가 .env 에 직접 넣을게.",
         does=f"먼저 인수인계 zip 을 <a href=\"{ZIP_URL}\" target=\"_blank\" rel=\"noopener\">Google Drive 에서 내려받는다</a>(약 1.9GB, 풀지 않는다). "
              "파란 상자 문장의 '(zip 위치)'를 내려받은 파일 위치로 바꾼다(예: '다운로드 폴더의 kospi-charter-handover-2026-11-16.zip'). "
              "Claude 가 README 를 읽고 Git · Python 설치(없을 때) → 실습 자료 받기 → 1부 사본 만들기 → 패키지 설치 → zip 풀기 → 11/16 목록 넣기까지 한다. 끝나면 Claude 앱에서 <code>case-projects\\kospi-charter-lecture</code> 폴더를 다시 열고 \"단계별 보기 열어 줘\" → 내 PC 판에서 0-2 부터.",
         cmds=[C("ready", "!ready")]),
    dict(id="0-2", part=0, title="키 넣기 (사람이 직접)", kind="person",
         does="Claude 가 <code>.env</code> 파일을 메모장으로 열어 준다. <b>사람이</b> <code>DART_API_KEY=</code> 뒤에 OpenDART 인증키를 붙여 넣고 저장한다. 키는 대화창에 붙여 넣지 않는다.",
         cmds=[C("env", "!env")]),
    dict(id="0-3", part=0, title="준비 확인", does="파이썬 · 패키지 · 한국어 글자 인식 · 키 개수(값은 안 보인다) · zip 에서 푼 파일을 확인한다. 모두 ○ 면 된다.",
         cmds=[C("check", "scripts/s00_handover.py", "check", fail=r"(?m)^\s*×")]),
    # 1부 — 11/16 기준, 14사를 지우고 다시
    dict(id="1-1", part=1, title="세트 빼기: 받은 것이 없는 상태에서 시작",
         does="시연 세트 14사의 정관 · 소집공고 폴더, DART 화면 기록, 전사 쪽, 판별 결과를 사본에서 지운다(백업을 남긴다).",
         cmds=[C("reset", "@lecture/reset_set.py", "--apply")]),
    dict(id="1-2", part=1, title="사업보고서 공시 목록 받기",
         does="OpenDART 에 '최근 1년 사업보고서 최종본 목록'을 3개월씩 나눠 받는다 → 회사마다 가장 최근 1건 → 소속시장(KIND 상장 목록)을 붙인다.",
         cmds=[C("s01", "scripts/s01_list.py"), C("s02", "scripts/s02_market.py")]),
    dict(id="1-3", part=1, title="접수번호로 정관 받기 (텍스트 · 그림)",
         does="사업보고서 화면(DART <code>main.do?rcpNo=접수번호</code>)의 첨부 목록에서 '정관'을 찾아 그 화면을 저장하고, 그림이면 쪽 그림을 받는다.",
         cmds=[C("s03", "scripts/s03_dart_main.py"), C("s04", "scripts/s04_charter.py")]),
    dict(id="1-4", part=1, title="PDF 정관 받기 · 참고용 글자 인식(OCR)",
         does="PDF 로 붙은 정관을 받아 글자층을 뽑고, 그림 정관은 Windows 글자 인식(OCR)으로 참고용 글을 만든다.",
         cmds=[C("s04c", "scripts/s04c_charter_pdf.py"), C("s04b", "scripts/s04b_charter_ocr.py")]),
    dict(id="1-5", part=1, title="서브에이전트로 정관 그림을 글자로 (전사)", kind="agent",
         does="그림 정관을 Claude 서브에이전트가 한 쪽씩 읽어 그대로 옮겨 적는다. 같은 그림(파일 지문 sha256 같음)을 이미 옮겼으면 다시 옮기지 않는다.",
         cmds=[C("s04d_pack", "scripts/s04d_charter_llm_ocr.py", "pack")],
         agents=[("s04d_agent", "pages", "정관 그림 전사")],
         finish=[C("s04d_ingest", "scripts/s04d_charter_llm_ocr.py", "ingest", fail=INGEST_BAD)]),
    dict(id="1-6", part=1, title="주주총회소집공고 목록 · 원문 받기",
         does="OpenDART 에 소집공고(E006) 목록을 받아 코스피 회사만 거르고, 공고마다 원문 XML 을 받아 '정관의 변경' 절을 <code>정관의변경.txt</code> 로 뽑는다.",
         cmds=[C("s05", "scripts/s05_agm_list.py"), C("s06", "scripts/s06_agm_xml.py")]),
    dict(id="1-7", part=1, title="사업보고서보다 앞선 소집공고 · 전년도 정관 받기",
         does="사업보고서를 내기 전 90일(s09i) · 그 앞(s09j)의 소집공고 원문과, 첨부 정관을 읽을 수 없는 삼양패키징의 전년도 정관(s09f)을 받는다.",
         cmds=[C("s09i_fetch", "scripts/s09i_pre_agm.py", "fetch"), C("s09j_fetch", "scripts/s09j_early_agm.py", "fetch"),
               C("s09f_fetch", "scripts/s09f_prev_charter.py", "fetch", "--codes", "272550")]),
    dict(id="1-8", part=1, title="사업보고서 없는 회사: 분할계획서 속 정관 (서브에이전트)", kind="agent",
         does="한화머시너리앤서비스홀딩스는 사업보고서가 없어 분할계획서(증권신고서 첨부)의 정관 그림을 받아 서브에이전트가 전사한다.",
         cmds=[C("s04e_fetch", "scripts/s04e_absent_charter.py", "fetch"), C("s04e_ocr", "scripts/s04e_absent_charter.py", "ocr"),
               C("s04e_pack", "scripts/s04e_absent_charter.py", "llm", "pack")],
         agents=[("absent/ocr_agent", "pages", "분할계획서 정관 전사")],
         finish=[C("s04e_ingest", "scripts/s04e_absent_charter.py", "llm", "ingest", fail=INGEST_BAD), C("s04e_agm", "scripts/s04e_absent_charter.py", "agm")]),
    dict(id="1-9", part=1, title="목록 합치기",
         does="사업보고서 · 정관 · 소집공고를 회사마다 한 줄로 합쳐 결과 표(<code>kospi_charter</code> · <code>absent_charter</code>)를 만든다.",
         cmds=[C("s07", "scripts/s07_build.py"), C("s07e", "scripts/s07e_absent_build.py")]),
    dict(id="1-10", part=1, title="배당 조항 발췌",
         does="정관 전체에서 결산배당 기준일과 관련된 대목만 뽑는다. Claude 는 이 발췌를 읽고 판별한다.",
         cmds=[C("s09a", "scripts/s09a_dividend_excerpt.py"),
               C("s09a_absent", "scripts/s09a_dividend_excerpt.py", "--sfx", "absent", "--src", "data/final/absent_charter.json")]),
    dict(id="1-11", part=1, title="서브에이전트로 태그 판별", kind="agent",
         does="발췌를 서브에이전트가 읽고 결산배당 기준일 태그(정관yes · 정관no · YorN …)와 근거 조문을 판별한다.",
         cmds=[C("s09b_pack", "scripts/s09b_dividend_tag_llm.py", "pack"),
               C("s09b_pack_absent", "scripts/s09b_dividend_tag_llm.py", "pack", "--sfx", "absent", "--exclude-ocr")],
         agents=[("s09b_agent", "codes", "코스피 태그 판별"), ("s09b_agent_absent", "codes", "사업보고서 없는 회사 태그 판별")],
         finish=[C("s09b_ingest", "scripts/s09b_dividend_tag_llm.py", "ingest", fail=INGEST_BAD),
                 C("s09b_ingest_absent", "scripts/s09b_dividend_tag_llm.py", "ingest", "--sfx", "absent", fail=INGEST_BAD)]),
    dict(id="1-12", part=1, title="서브에이전트로 전년도 정관 판별 (삼양패키징)", kind="agent",
         does="올해 첨부 정관 PDF 가 잠겨 읽을 수 없어, 전년도 사업보고서 정관과 2026.02 주총 안건으로 판별한다.",
         cmds=[C("s09f_pack", "scripts/s09f_prev_charter.py", "pack", "--codes", "272550")],
         agents=[("s09f_agent_kospi", "codes", "전년도 정관 · 안건 판별")],
         finish=[C("s09f_ingest", "scripts/s09f_prev_charter.py", "ingest")]),
    dict(id="1-13", part=1, title="결과 표 · 웹페이지 만들기",
         does="판별에 주총 안건 · 가결을 반영해 '지금 태그'를 정하고 결과 표와 웹페이지(대시보드) 데이터를 만든다.",
         cmds=[C("s09c", "scripts/s09c_dividend_build.py"), C("s09c_absent", "scripts/s09c_dividend_build.py", "--sfx", "absent"),
               C("s08", "scripts/s08_site.py"), C("s10", "scripts/s10_dividend_site.py")]),
    dict(id="1-14", part=1, title="확인: 14사가 원래 판정으로 돌아왔나",
         does="세트 14사의 첨부 정관 태그 · 지금 태그를 원래 판정과 견준다. '다름 0' 이면 1부 끝.",
         cmds=[C("check_set", "@lecture/check_set.py", "--root", "@P1")]),
    # 2부 — 기준일만 12/12 로 옮겨 다시
    dict(id="2-1", part=2, title="2부 사본 만들기",
         does="1부를 끝낸 사본을 통째로 복사해 2부 사본(<code>work/part2/kospi-charter</code>)을 만든다. 약 2.7GB, 몇 분 걸린다.",
         cmds=[C("copy", "!copy_part2")]),
    dict(id="2-2", part=2, title="작년 판 보관 · 정리",
         does="11/16 판 결과와 중간 파일을 <code>data/prev_year/2026-11-16</code> 에 보관하고, 다시 만들 파일을 치운다. 코스닥 · 사업보고서 없는 회사는 작년 것을 그대로 둔다(2부는 코스피만). 12/12 에 받아 둔 공시 목록 · 상장회사 목록을 넣어, 언제 실습해도 같은 목록으로 돈다.",
         cmds=[C("archive", "scripts/s09n_carry_over.py", "archive", "--label", PREV, env={"KC_AS_OF": PREV},
                 skip_if=f"data/prev_year/{PREV}"),
               C("reset", "scripts/s09n_carry_over.py", "reset", "--label", PREV, "--yes", env={"KC_AS_OF": PREV}),
               C("keep", "!keep_kosdaq"), C("seed", "!seed_part2")]),
    dict(id="2-3", part=2, title="사업보고서 목록: 새로 나온 보고서",
         does="기준일을 12/12 로 옮겨 목록을 새로 받고, 작년 목록과 접수번호 · 보고서명이 같은 보고서를 골라 둔다. 같은 보고서는 뒤 단계에서 다시 받지 않는다.",
         cmds=[C("s01", "scripts/s01_list.py"), C("s02", "scripts/s02_market.py")]),
    dict(id="2-4", part=2, title="DART 화면 · 정관: 새 보고서만 받기",
         does="같은 보고서는 DART 화면을 다시 받지 않고, 같은 첨부 정관은 받아 둔 폴더를 그대로 쓴다. 새 정관은 작년 폴더 옆에 새 폴더로 생긴다.",
         cmds=[C("s03", "scripts/s03_dart_main.py"), C("s04", "scripts/s04_charter.py"), C("s04c", "scripts/s04c_charter_pdf.py"),
               C("s04b", "scripts/s04b_charter_ocr.py"),
               C("s04d_pack", "scripts/s04d_charter_llm_ocr.py", "pack", fail=r"전사할 쪽 [1-9]")]),
    dict(id="2-5", part=2, title="소집공고: 새 공고만 받기",
         does="소집공고 목록은 매번 새로 받고(사업보고서가 그대로여도 그 뒤 주총에서 정관을 바꿀 수 있다), 원문은 받은 접수번호면 다시 받지 않는다. 목록을 다시 합친다.",
         cmds=[C("s05", "scripts/s05_agm_list.py"), C("s06", "scripts/s06_agm_xml.py"), C("s07", "scripts/s07_build.py")]),
    dict(id="2-6", part=2, title="앞선 소집공고: 새 공고만 받기",
         does="사업보고서보다 앞선 공고의 대상 목록을 새로 쓰며 지난번 '절 없음' 표시를 이어받고, 새로 나온 공고 원문만 받는다.",
         cmds=[C("s09j_list", "scripts/s09j_early_agm.py", "list"), C("s09i_targets", "scripts/s09i_pre_agm.py", "targets"),
               C("s09i_fetch", "scripts/s09i_pre_agm.py", "fetch"), C("s09j_targets", "scripts/s09j_early_agm.py", "targets"),
               C("s09j_fetch", "scripts/s09j_early_agm.py", "fetch")]),
    dict(id="2-7", part=2, title="발췌 · 판별 이어받기",
         does="배당 조항을 다시 발췌하고, 발췌가 작년 글자와 같은 회사는 작년 판정을 그대로 가져온다. Claude 는 달라진 회사만 읽는다.",
         cmds=[C("s09a", "scripts/s09a_dividend_excerpt.py", "--src", "data/final/kospi_charter.json"),
               C("carry", "scripts/s09n_carry_over.py", "carry", "--prev", PREV, "--apply")]),
    dict(id="2-8", part=2, title="서브에이전트로 태그 판별 (달라진 회사만)", kind="agent",
         does="발췌가 작년과 달라진 회사(리츠 2사)만 서브에이전트가 판별한다.",
         cmds=[C("s09b_pack", "scripts/s09b_dividend_tag_llm.py", "pack")],
         agents=[("s09b_agent", "codes", "태그 판별")],
         finish=[C("s09b_ingest", "scripts/s09b_dividend_tag_llm.py", "ingest", fail=INGEST_BAD)]),
    dict(id="2-9", part=2, title="주총 안건 판별 이어받기",
         does="정관의 변경 안건 판별도, 같은 공고 · 같은 첨부 정관 판정이면 작년 것을 그대로 가져온다.",
         cmds=[C("s09d_pack", "scripts/s09d_dividend_after_agm.py", "--pack"), C("s09i_pack", "scripts/s09i_pre_agm.py", "pack"),
               C("s09j_pack", "scripts/s09j_early_agm.py", "pack"),
               C("carry_agm", "scripts/s09n_carry_over.py", "carry-agm", "--prev", PREV, "--apply")]),
    dict(id="2-10", part=2, title="서브에이전트로 남은 안건 판별", kind="agent",
         does="이어받지 못한 안건(새 공고 · 판정이 바뀐 회사)만 서브에이전트가 판별한다.",
         cmds=[C("s09d_pack2", "scripts/s09d_dividend_after_agm.py", "--pack"), C("s09i_pack2", "scripts/s09i_pre_agm.py", "pack"),
               C("s09j_pack2", "scripts/s09j_early_agm.py", "pack")],
         agents=[("s09d_agent", "codes", "사업보고서 뒤 안건"), ("s09i_agent", "codes", "사업보고서 전 90일 안건"),
                 ("s09j_agent", "codes", "그 앞 안건")],
         finish=[C("s09d_ingest", "scripts/s09d_dividend_after_agm.py", "--ingest", fail=INGEST_BAD), C("s09i_ingest", "scripts/s09i_pre_agm.py", "ingest", fail=INGEST_BAD),
                 C("s09j_ingest", "scripts/s09j_early_agm.py", "ingest", fail=INGEST_BAD)]),
    dict(id="2-11", part=2, title="서브에이전트로 전년도 정관 판별", kind="agent",
         does="첨부 정관을 읽을 수 없거나 사업보고서보다 앞선 안건이 걸린 회사는 전년도 정관을 받아 판별한다.",
         cmds=[C("s09f_fetch", "scripts/s09f_prev_charter.py", "fetch"), C("s09f_pack", "scripts/s09f_prev_charter.py", "pack")],
         agents=[("s09f_agent_kospi", "codes", "전년도 정관 · 안건 판별")],
         finish=[C("s09f_ingest", "scripts/s09f_prev_charter.py", "ingest")]),
    dict(id="2-12", part=2, title="주총 결과 · 결과 표 · 웹페이지",
         does="KIND 주주총회결과로 가결 여부를 보고, 지금 태그 · 근거 그림 · 웹페이지 데이터를 12/12 기준으로 다시 만든다.",
         cmds=[C("s09e", "scripts/s09e_agm_result_kind.py"), C("s09c", "scripts/s09c_dividend_build.py"),
               C("s09c_absent", "scripts/s09c_dividend_build.py", "--sfx", "absent"), C("s09g", "scripts/s09g_dividend_evidence.py"),
               C("s08", "scripts/s08_site.py"), C("s10", "scripts/s10_dividend_site.py")]),
    dict(id="2-13", part=2, title="작년과 비교",
         does="세 표를 종목코드로 합쳐 작년 '지금 태그'와 올해 '지금 태그'를 견준다: 같음 · 바뀜 · 새로 들어옴 · 빠짐.",
         cmds=[C("compare", "scripts/s09n_carry_over.py", "compare", "--prev", PREV)]),
]
BY = {s["id"]: s for s in STEPS}
ORDER = [s["id"] for s in STEPS]
for s in STEPS:
    s.setdefault("kind", "run")
    s.setdefault("say", f"{s['id']} 단계 해 줘")


def root_of(s: dict) -> Path:
    return P2 if s["part"] == 2 else P1


def env_of(s: dict, extra: dict) -> dict:
    e = dict(os.environ, PYTHONIOENCODING="utf-8")
    e.pop("KC_AS_OF", None)
    if s["part"] == 2:
        e["KC_AS_OF"] = AS_OF2
    e.update(extra)
    return e


def log_path(base: Path, s: dict, k: int, label: str) -> Path:
    return base / f"part{s['part']}" / f"{s['id']}_{k:02d}_{label}.log"


def cmd_text(c) -> str:
    """보이는 명령 (단계별 보기 · 출력용)."""
    label, args, env = c[:3]
    if args[0].startswith("!"):
        return {"!ready": "(준비가 됐는지 확인)", "!env": "notepad .env", "!copy_part2": "work/part1/kospi-charter → work/part2/kospi-charter 복사",
                "!keep_kosdaq": "코스닥 · 사업보고서 없는 회사 중간 파일을 작년 것으로 되돌림",
                "!seed_part2": "seed/2026-12-12 (12/12 공시 목록 · 상장회사 목록) → 2부 사본"}[args[0]]
    a = [x.replace("@P1", "work/part1/kospi-charter") for x in args]
    a[0] = a[0].lstrip("@")
    pre = " ".join(f"{k}={v}" for k, v in env.items())
    return (pre + " " if pre else "") + " ".join(a)


# ── 한 것 기록 ──────────────────────────────────────────────────────────────────
def load_state() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}


def save_state(st: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


# ── 먼저 돌린 결과와 견주기 ──────────────────────────────────────────────────────────
NOISE = [
    (re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?"), "<시각>"),
    (re.compile(r"[A-Za-z]:[\\/][^\s'\"]*|~/[^\s'\"]*"), "<경로>"),
    (re.compile(r"\b(?=[0-9]*[a-f])[0-9a-f]{7,40}\b"), "<해시>"),  # 숫자만인 접수번호 · 날짜는 그대로 견준다
    (re.compile(r"\bgit [0-9a-f]{7,40}\b"), "git <해시>"),
    # s09g 근거 조항 개수는 서브에이전트가 고른 인용 문구에 따라 한두 개씩 다르다 (회사 수 · 잘라 낸 그림 · 근거 없음은 견준다)
    (re.compile(r"조항 [\d,]+개\(조 단위 [\d,]+ · 창 [\d,]+\)"), "조항 <인용에 따라 다름>"),
    (re.compile(r"\d+(\.\d+)?\s*(초|ms|s)\b"), "<시간>"),
    (re.compile(r"(걸린 시간|벽시계|처리)[^·)]*"), "<시간>"),
    (re.compile(r"\(\d[\d,.]*\s*(MB|KB|GB|B)\)|\d[\d,.]*\s*(MB|KB|GB)\b"), "<크기>"),
]


# 서브에이전트가 옮겨 쓴 글자 수에 따라 매번 조금씩 다른 줄 — 견주지 않는다
VARIES = re.compile(r"글자 합|누적 토큰|^정리: 문서|유사도")


def norm(text: str) -> list[str]:
    out = []
    for f in {str(REPO), REPO.as_posix()}:  # 실습 폴더 자리(띄어쓰기가 있어도) — 앞서 돌린 기록은 ~/…/kospi-charter-lecture 로 지워져 있다
        text = text.replace(f, "<실습폴더>")
    text = re.sub(r"~/[^\n]*?kospi-charter-lecture", "<실습폴더>", text)
    skip = False
    for ln in text.splitlines():
        ln = ln.strip()
        # s09c 집계 중 서브에이전트가 쓰는 칸(첫 판정 · 판정 경로 · 중간 · 분기배당 · 확신도 · 인용 확인)의 건수는 돌릴 때마다
        # 흔들린다(경계에 있는 현대모비스 첫 판정이 정관no ↔ 정관yesorno). 재검토를 거친 최종 태그 건수(tag · tag_after_agm …)만 견준다
        if re.match(r'"(llm_tag|rule_vs_llm|route|interim|quarterly|confidence|quote_ok)"\s*:\s*\{', ln):
            skip = True
            continue
        if skip:
            skip = not ln.startswith("}")
            continue
        if not ln or re.fullmatch(r"\d+/\d+.*", ln) or VARIES.search(ln):  # 진행 표시 · 흔들리는 글자 수
            continue
        for rx, rep in NOISE:
            ln = rx.sub(rep, ln)
        out.append(ln)
    return out


def compare(s: dict, k: int, label: str, mine: Path) -> tuple[str, list[str]]:
    """('같음' | '다름' | '기록 없음' | '견주지 않음', 다른 줄 몇 개)."""
    if s["part"] == 0:  # 준비 단계는 PC 마다 다르다(키 개수 · 파이썬 판)
        return "견주지 않음", []
    ref = log_path(REF, s, k, label)
    if not ref.exists() or not mine.exists():
        return "기록 없음", []
    a, b = norm(ref.read_text(encoding="utf-8", errors="replace")), norm(mine.read_text(encoding="utf-8", errors="replace"))
    if a == b:
        return "같음", []
    import difflib
    d = [x for x in difflib.unified_diff(a, b, "먼저 돌린 결과", "내 PC", lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")]
    return "다름", d[:8]


# ── 이 파일 안의 동작 ───────────────────────────────────────────────────────────
def act_ready(s, log) -> int:
    lists = P1 / "data" / "raw" / "opendart_list"
    need = [("1부 사본", P1 / "scripts" / "s01_list.py"),
            ("11/16 공시 목록(seed 에서 복사)", next(iter(sorted(lists.glob("A001_Y_*_20261116_p001.json"))), lists / "A001_Y_…_20261116_p001.json")),
            ("인수인계 zip 에서 푼 전사 결과", P1 / "data" / "raw" / "llm_ocr" / "results.jsonl")]
    bad = 0
    for name, p in need:
        ok = p.exists()
        bad += not ok
        log(f"{'○' if ok else '×'} {name}: {p.relative_to(REPO).as_posix() if REPO in p.parents else p}")
    log("준비됨" if not bad else "아직 준비가 덜 됐다 — README '다른 PC 에서 준비하기'를 마저 한다")
    return 1 if bad else 0


def act_env(s, log) -> int:
    env, ex = P1 / ".env", P1 / ".env.example"
    if not env.exists():
        if not ex.exists():
            log("× .env.example 이 없다 — 0-1 준비가 덜 됐다")
            return 1
        shutil.copyfile(ex, env)
        log("○ .env.example → .env 로 복사")
    filled = any(re.match(r"\s*DART_API_KEY\s*=\s*\S+", ln) for ln in env.read_text(encoding="utf-8", errors="replace").splitlines())
    if os.name == "nt" and not os.environ.get("KC_NO_NOTEPAD"):  # 먼저 돌려 볼 때 · 시험에서는 메모장을 띄우지 않는다
        subprocess.Popen(["notepad", str(env)])
        log("메모장으로 .env 를 열었다 — DART_API_KEY= 뒤에 키를 붙여 넣고 저장한 뒤 메모장을 닫는다")
    log("키가 이미 들어 있다" if filled else "키는 아직 비어 있다 (저장한 뒤 0-3 준비 확인에서 본다)")
    return 0


def act_copy_part2(s, log) -> int:
    dst = P2.parent
    if P2.exists():
        old = WORK / f"part2_이전_{datetime.now():%Y%m%d_%H%M}"
        try:
            P2.parent.rename(old)
        except OSError as e:
            log(f"× 있던 2부 사본(work/part2)을 옮기지 못했다: {e}")
            log("  2부 대시보드 서버 · 엑셀처럼 그 안의 파일을 연 프로그램을 닫고 다시 한다")
            return 1
        log(f"있던 2부 사본은 {old.relative_to(REPO).as_posix()} 로 옮겨 두었다 (약 2.7GB — 필요 없으면 지운다)")
    dst.mkdir(parents=True, exist_ok=True)
    t = time.time()
    shutil.copytree(P1, P2, symlinks=True)
    n = sum(1 for _ in P2.rglob("*"))
    log(f"복사 끝: 파일 · 폴더 {n:,}개 · {time.time() - t:.0f}초")
    return 0


def act_keep_kosdaq(s, log) -> int:
    src = P2 / "data" / "prev_year" / PREV / "data" / "interim"
    n = 0
    for f in sorted(list(src.glob("*_kosdaq.*")) + list(src.glob("*_absent.*"))):
        if f.name.startswith("s09"):
            shutil.copy2(f, P2 / "data" / "interim" / f.name)
            n += 1
    log(f"코스닥 · absent 중간 파일 되돌림 {n}개")
    return 0


def act_seed_part2(s, log) -> int:
    """12/12 에 받아 둔 공시 목록 · 상장회사 목록을 2부 사본에 넣는다 — 없으면 2-3 · 2-5 · 2-6 이 오늘의 OpenDART · KIND 에 묻는다
    (그 사이 정정공시 · 상장 변동이 있으면 먼저 돌린 결과와 숫자가 달라진다)."""
    src = REPO / "seed" / AS_OF2 / "data"
    if not src.exists():
        log(f"× {src.relative_to(REPO).as_posix()} 가 없다")
        return 1
    n = 0
    for f in src.rglob("*"):
        if f.is_file():
            t = P2 / "data" / f.relative_to(src)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
            n += 1
    log(f"12/12 공시 목록 · 상장회사 목록 {n}개를 넣었다")
    return 0


ACTIONS = {"!ready": act_ready, "!env": act_env, "!copy_part2": act_copy_part2, "!keep_kosdaq": act_keep_kosdaq,
           "!seed_part2": act_seed_part2}


# ── 명령 돌리기 ────────────────────────────────────────────────────────────────
def run_cmds(s: dict, cmds: list, k0: int) -> tuple[int, list[dict]]:
    res = []
    for i, c in enumerate(cmds, k0):
        label, args, extra, opt = c
        lp = log_path(LOGS, s, i, label)
        lp.parent.mkdir(parents=True, exist_ok=True)
        t = time.time()
        if opt["skip_if"] and (root_of(s) / opt["skip_if"]).exists():
            rc = 0
            lp.write_text(f"이미 있다 — 건너뜀: {opt['skip_if']}\n", encoding="utf-8")
        elif args[0].startswith("!"):
            lines: list[str] = []
            rc = ACTIONS[args[0]](s, lines.append)
            lp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        else:
            a = [x.replace("@P1", str(P1)) for x in args]
            if a[0].startswith("@"):
                cwd, a[0] = REPO, str(REPO / a[0][1:])
            else:
                cwd = root_of(s)
            if not cwd.exists():
                print(f"× 사본이 없다: {cwd.relative_to(REPO).as_posix()} — 앞 단계를 먼저")
                return 1, res
            with lp.open("w", encoding="utf-8") as f:
                rc = subprocess.call([sys.executable, "-X", "utf8", *a], cwd=cwd, env=env_of(s, extra), stdout=f, stderr=subprocess.STDOUT)
        sec = time.time() - t
        out = lp.read_text(encoding="utf-8", errors="replace")
        if rc == 0 and opt["fail"] and re.search(opt["fail"], out):
            rc = 9
            bad = [x.strip() for x in out.splitlines() if re.search(opt["fail"], x)][:5]
            with lp.open("a", encoding="utf-8") as f:
                f.write("\n× 실패로 본다 — 출력에 이런 줄이 있다:\n" + "\n".join("  " + x for x in bad) + "\n")
        same, diff = compare(s, i, label, lp)
        tail = [x for x in lp.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()][-(6 if rc else 3):]
        mark = "○" if rc == 0 else "×"
        print(f"{mark} {cmd_text(c)}  ({sec:.0f}초 · 먼저 돌린 결과와 {same})")
        for x in tail:
            print("     " + x)
        for x in diff:
            print("     " + ("먼저 돌린 결과 " if x[0] == "-" else "내 PC ") + x[1:])
        res.append({"cmd": cmd_text(c), "log": lp.relative_to(REPO).as_posix(), "rc": rc, "sec": round(sec, 1), "same": same})
        if rc != 0:
            print(f"   → 멈춤. 기록: {lp.relative_to(REPO).as_posix()}")
            return rc, res
    return 0, res


# ── 서브에이전트 차례 ───────────────────────────────────────────────────────────
def pending(s: dict, t0: float) -> list[dict]:
    """띄울 서브에이전트 — [{dir, batch, what, prompt}]."""
    out = []
    for sub, kind, what in s.get("agents", []):
        d = root_of(s) / "data" / "interim" / sub
        guide = (d / "지시.md").as_posix()
        pk = json.loads((d / "packets.json").read_text(encoding="utf-8"))["packets"] if (d / "packets.json").exists() else None
        if kind == "pages":
            for b, items in (pk or {}).items():
                left = [x for x in items if not (d / "out" / f"{x['id']}.txt").exists() and not (d / "out" / f"{x['id']}.err.txt").exists()]
                if left:
                    out.append({"dir": sub, "batch": b, "what": f"{what} {len(left)}쪽",
                                "prompt": f"{guide} 를 Read 로 읽고 그 지시를 그대로 따라라. 너의 묶음 번호는 {b} 이다(그 묶음만). 지시에 적힌 도구 제한을 지킨다."})
            continue
        fresh = sorted(p.stem for p in (d / "in").glob("*.txt") if p.stat().st_mtime >= t0 - 1) if (d / "in").exists() else []
        left = [c for c in fresh if not (d / "out" / f"{c}.json").exists()]
        if not left:
            continue
        if pk is None:  # 묶음 표가 없는 폴더(s09f) — 입력 폴더 전부
            out.append({"dir": sub, "batch": "", "what": f"{what} {len(left)}사 ({', '.join(left)})",
                        "prompt": f"{guide} 를 Read 로 읽고 그 지시를 그대로 따라라. 입력 폴더의 회사 {len(left)}곳({', '.join(left)})을 맡는다. 지시에 적힌 도구 제한을 지킨다."})
            continue
        names = {}
        for b, items in pk.items():  # 같은 회사가 여러 묶음에 있으면 마지막(새) 묶음
            for x in items:
                if x.get("code") in left:
                    names[x["code"]] = (b, x.get("name", ""))
        for b in sorted({v[0] for v in names.values()}):
            cs = [f"{c} ({n})" for c, (bb, n) in sorted(names.items()) if bb == b]
            out.append({"dir": sub, "batch": b, "what": f"{what} {len(cs)}사 ({', '.join(cs)})",
                        "prompt": f"{guide} 를 Read 로 읽고 그 지시를 그대로 따라라. 너의 묶음 번호는 {b} 이고(그 묶음만), 맡은 회사는 {', '.join(cs)} 이다. 지시에 적힌 도구 제한을 지킨다."})
    return out


def show_agents(s: dict, ag: list[dict]) -> None:
    print(f"\n=== 서브에이전트 차례: {len(ag)}개를 동시에 띄운다 (Agent 도구, general-purpose, 프롬프트는 아래 그대로) ===")
    for i, a in enumerate(ag, 1):
        print(f"\n[{i}] {a['what']}\n프롬프트: {a['prompt']}")
    print(f"\n=== 모두 끝나면: python -X utf8 lecture/step.py {s['id']} --finish ===")


# ── 단계 하나 ──────────────────────────────────────────────────────────────────
def viewer() -> None:
    r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "make_viewer.py"), "--mine"], capture_output=True, text=True, encoding="utf-8")
    print("\n단계별 보기를 내 결과로 다시 만들었다 → lecture/단계별보기_내PC.html (열어 두었으면 몇 초 안에 스스로 바뀐다)" if r.returncode == 0
          else "\n(단계별 보기를 다시 만들지 못했다: " + (r.stderr.strip().splitlines() or ["?"])[-1] + ")")


def do_step(sid: str, finish: bool, redo: bool, force: bool) -> int:
    s, st = BY[sid], load_state()
    i = ORDER.index(sid)
    prev = ORDER[i - 1] if i else None
    if prev and st.get(prev, {}).get("status") != "done" and not force:
        print(f"× 앞 단계 {prev} ({BY[prev]['title']}) 를 아직 안 했다 — 먼저 \"{prev} 단계 해 줘\"")
        return 2
    if st.get(sid, {}).get("status") == "done" and not redo and not finish:
        print(f"이미 한 단계다 ({st[sid]['at']}). 다시 하려면 --redo")
        return 0
    print(f"■ {sid} {s['title']}")
    print("하는 일: " + re.sub(r"<[^>]+>", "", s["does"]).replace("\\\\", "\\"))
    if finish:
        if s["kind"] != "agent" or st.get(sid, {}).get("status") != "agents":
            print("× 서브에이전트 차례인 단계가 아니다 — 먼저 단계를 시작한다")
            return 2
        left = pending(s, st[sid]["t0"])
        if left:
            print(f"× 아직 결과가 없는 서브에이전트가 {len(left)}개 있다 — 이것들을 마저 띄운다")
            show_agents(s, left)
            return 3
        rc, res = run_cmds(s, s["finish"], len(s["cmds"]) + 1)
        rec = st[sid]
        rec["cmds"] += res
    else:
        later = [x for x in ORDER[i + 1:] if x in st]
        if later:  # 앞 단계를 다시 하면 뒤 단계 결과는 옛것이 된다
            for x in later:
                st.pop(x)
            print(f"(뒤 단계 {', '.join(later)} 는 '안 함'으로 돌렸다 — 차례대로 다시 한다)")
        t0 = time.time()
        rc, res = run_cmds(s, s["cmds"], 1)
        rec = {"t0": t0, "cmds": res}
        if rc == 0 and s["kind"] == "agent":
            ag = pending(s, t0)
            if ag:
                rec |= {"status": "agents", "at": f"{datetime.now():%Y-%m-%d %H:%M}", "agents": [a["what"] for a in ag]}
                st[sid] = rec
                save_state(st)
                show_agents(s, ag)
                return 0
            print("판별 · 전사할 것이 없다 — 서브에이전트 없이 넘어간다")
            rc2, res2 = run_cmds(s, s["finish"], len(s["cmds"]) + 1)
            rc, rec["cmds"] = rc2, res + res2
    rec |= {"status": "done" if rc == 0 else "failed", "at": f"{datetime.now():%Y-%m-%d %H:%M}",
            "sec": round(sum(c["sec"] for c in rec["cmds"]), 1)}
    st[sid] = rec
    save_state(st)
    same = [c["same"] for c in rec["cmds"]]
    print(f"\n{'끝' if rc == 0 else '실패'}: {sid} · 명령 {len(same)}개 · 먼저 돌린 결과와 같음 {same.count('같음')} · 다름 {same.count('다름')}"
          + (f" · 기록 없음 {same.count('기록 없음')}" if same.count("기록 없음") else ""))
    if rc == 0:
        nxt = ORDER[i + 1] if i + 1 < len(ORDER) else None
        print(f"다음: \"{nxt} 단계 해 줘\" — {BY[nxt]['title']}" if nxt else "다음: 끝 (1부 · 2부 모두 했다)")
    viewer()
    return rc


def list_steps() -> None:
    st = load_state()
    for s in STEPS:
        r = st.get(s["id"], {})
        mark = {"done": "○", "failed": "×", "agents": "…"}.get(r.get("status"), " ")
        print(f"{mark} {s['id']:>5}  {s['title']}" + (f"  ({r.get('at')})" if r else ""))


def open_mine() -> int:
    f = HERE / "단계별보기_내PC.html"
    if not f.exists():
        viewer()
    import webbrowser
    webbrowser.open(f.resolve().as_uri())
    print(f"브라우저로 열었다: lecture/{f.name} — 단계가 끝나면 몇 초 안에 스스로 새로고침된다")
    return 0


def dashboard(part: int) -> int:
    root = P2 if part == 2 else P1
    if not (root / "site" / "index.html").exists():
        print(f"× {part}부 사본의 대시보드가 아직 없다 — {'2-12' if part == 2 else '1-13'} 단계를 먼저 한다")
        return 2
    import functools
    import http.server
    import threading
    import webbrowser
    srv = None
    for port in range(8000, 8010):
        try:
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root)))
            break
        except OSError:
            continue
    if srv is None:
        print("× 8000 ~ 8009 번 자리가 모두 쓰이고 있다")
        return 2
    url = f"http://127.0.0.1:{srv.server_port}/site/"
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    print(f"{part}부 대시보드: {url} — 다 보면 이 서버를 끈다", flush=True)
    srv.serve_forever()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", nargs="?")
    ap.add_argument("--finish", action="store_true")
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--force", action="store_true", help="앞 단계를 안 했어도 돈다 (진행자용)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--open", action="store_true", help="내 PC 판 단계별 보기를 연다")
    ap.add_argument("--dashboard", type=int, choices=(1, 2), help="내 1부 · 2부 대시보드를 연다 (백그라운드로)")
    a = ap.parse_args()
    if a.open:
        return open_mine()
    if a.dashboard:
        return dashboard(a.dashboard)
    if a.list or not a.step:
        list_steps()
        return 0
    if a.step not in BY:
        print(f"× 그런 단계가 없다: {a.step} — 있는 단계: {', '.join(ORDER)}")
        return 2
    return do_step(a.step, a.finish, a.redo, a.force)


if __name__ == "__main__":
    sys.exit(main())
