"""강의 1부 시연 세트 — 코스피 일반 5사 + 특이케이스 9사, 회사마다 '어디를 열어 보면 되는지'

    python -X utf8 lecture/make_set.py                 # 원본 세트에서 읽음 (환경변수 KC_SOURCE, 없으면 work/part1/kospi-charter)
    python -X utf8 lecture/make_set.py --root <폴더>     # 다른 사본에서 읽음

읽기만 한다. 결과: lecture/lecture_set.csv (엑셀로 열기) · lecture/lecture_set.md (회사별 파일 위치)
경로는 모두 kospi-charter 폴더 기준 상대 경로다 — 원본이든 사본이든 같은 자리에 있다.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import source_root  # noqa: E402

DEFAULT_ROOT = source_root()
DART = "https://dart.fss.or.kr/dsaf001/main.do?rcpNo="

# (구분, 유형, 종목코드, 이 회사로 보여 줄 것)
SET = [
    ("일반", "스캔 이미지 정관", "035720", "정관이 그림 12장 → 서브에이전트가 글자로 옮김(전사). 태그 N"),
    ("일반", "PDF 정관", "001080", "정관이 PDF 파일 → PDF 받기 · 글자 뽑기. 6월 결산. 태그 N"),
    ("일반", "텍스트 정관 · Y", "003650", "정관이 글(HTML)로 첨부 — 가장 흔한 꼴. 태그 Y(결산일 고정)"),
    ("일반", "텍스트 정관 · YorN", "002350", "결산일이 원칙이지만 이사회도 정할 수 있는 정관. 태그 YorN"),
    ("일반", "제출 뒤 소집공고", "001520", "사업보고서 제출 뒤 소집공고에 '정관의 변경'이 있지만 기준일 조항은 그대로. 태그 N 유지"),
    ("특이", "정기주총에서 바뀜(사업보고서보다 먼저 낸 소집공고)", "028670", "첨부 정관은 Y인데, 사업보고서보다 먼저 낸 3월 정기주총 소집공고 안건으로 N이 됨"),
    ("특이", "제출 뒤 주총에서 바뀜", "002870", "사업보고서 제출 뒤 임시주총 안건 → KIND 주주총회결과 가결 확인 → Y에서 N"),
    ("특이", "회사 공시 오류 ① 첨부 정관이 옛 판", "069640", "2025.3 주총에서 바꾼 기준일 조항이 2026 사업보고서 정관엔 옛 문구로 남음 → 2024년부터 소집공고 · 결과로 바로잡음"),
    ("특이", "회사 공시 오류 ② 정관 변경을 다른 안건에 기재", "001550", "소집공고의 '정관의 변경' 항목이 아니라 '재무제표의 승인' 항목에 대비표를 적음 → 글로 찾는 대체 경로"),
    ("특이", "회사 공시 오류 ③ 첨부 정관을 읽을 수 없음", "272550", "첨부 정관 PDF 가 암호화돼 본문 없음 → 전년도 사업보고서 정관 + 그 뒤 소집공고 + KIND 결과"),
    ("특이", "회사 공시 오류 ④ 정관 문구 자체의 오류", "012330", "같은 번호 ⑥항이 두 개(개정 전 문구가 남음) → 개정 연도로 회사 뜻을 정함"),
    ("특이", "사업보고서 없음(분할계획서) — 증권신고서 케이스의 코스피판", "0220W0", "2026.8 분할 신규상장이라 사업보고서가 없음 → 모회사 ㈜한화 회사분할결정의 분할계획서 속 '분할신설회사 정관(안)'"),
    ("특이", "정관 구조가 남달라 해석", "042700", "기준일을 결산일이 아닌 '3월 7일'로 고정 → 날짜를 정관이 박았으니 Y"),
    ("특이", "주총 안건 부결", "000670", "기준일 조항을 바꾸는 안건이 정기주총에서 부결 → 안건을 반영하지 않음"),
]

AGM_DIRS = [("agm", "제출 뒤 소집공고"), ("agm_pre", "제출 전 90일 정기주총 소집공고"),
            ("agm_early", "2024년부터 앞선 소집공고"), ("agm_absent", "소집공고(사업보고서 없는 회사)")]
CHARTER_DIRS = [("charter", "첨부 정관"), ("charter_prev", "전년도 사업보고서 정관"),
                ("charter_absent", "다른 근거문서의 정관"), ("charter_absent_src", "정관을 뽑아낸 원문(분할계획서)")]
TAG = {"정관no": "N", "정관yes": "Y", "정관yesorno": "YorN", "확인필요": "확인필요"}


def load_csv(p: Path) -> dict[str, dict]:
    if not p.exists():
        return {}
    with p.open(encoding="utf-8-sig") as f:
        return {r["stock_code"]: r for r in csv.DictReader(f)}


def rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def folders(root: Path, base: str, code: str) -> list[Path]:
    return sorted((root / "data" / base).glob(f"{code}_*/*/")) if (root / "data" / base).exists() else []


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    root = ap.parse_args().root.resolve()
    F = root / "data" / "final"
    rep = load_csv(F / "kospi_charter.csv") | load_csv(F / "absent_charter.csv")
    tag = load_csv(F / "charter_dividend_record_date.csv") | load_csv(F / "charter_dividend_record_date_absent.csv")
    cases = json.loads((F / "dividend_cases.json").read_text(encoding="utf-8")).get("rows", [])
    case_text = {}
    for c in cases:
        case_text.setdefault(c["stock_code"], c.get("text") or "")

    rows, md = [], ["# 강의 1부 시연 세트 — 회사별 파일 위치", "",
                    f"원본: `{root.name}` 폴더 (기준일 2026-11-16 판) · 경로는 kospi-charter 폴더 기준. `make_set.py` 가 만든 파일이다(손으로 고치지 말 것).", ""]
    for i, (kind, typ, code, show) in enumerate(SET, 1):
        r, t = rep.get(code, {}), tag.get(code, {})
        name = r.get("corp_name") or t.get("corp_name") or "?"
        rc = r.get("rcept_no_new") or r.get("rcept_no") or r.get("charter_source_rcept_no") or ""
        doc = r.get("report_nm") or f"{r.get('charter_source_doc', '')} {r.get('charter_source_nm', '')}".strip()
        if not r.get("report_nm"):          # 사업보고서 없는 회사: '분할계획서 분할계획서' 같은 겹침을 막는다
            sd, sn = r.get("charter_source_doc", ""), r.get("charter_source_nm", "")
            doc = sn if sn.startswith(sd) else f"{sd} · {sn}".strip(" ·")
        main_dir = r.get("charter_dir", "")
        cdirs = []
        for b, lab in CHARTER_DIRS:
            for p in folders(root, b, code):
                if b == "charter" and main_dir and rel(root, p) != main_dir:
                    lab2 = "전년도 사업보고서 정관(첨부 정관을 읽을 수 없어 대신 씀)"
                else:
                    lab2 = lab
                cdirs.append((lab2, p))
        adirs = [(lab, p) for b, lab in AGM_DIRS for p in folders(root, b, code)]
        full = r.get("charter_fulltext_txt") or ""
        imgs = r.get("charter_img_dir") or ""
        row = {
            "순서": i, "구분": kind, "유형": typ, "종목코드": code, "회사": name, "보여 줄 것": show,
            "근거 공시": doc, "접수번호": rc, "DART": (DART + rc) if rc else "",
            "정관 형태": r.get("charter_content_type", ""), "그림 장수": r.get("charter_n_images", ""),
            "첨부 정관 태그": TAG.get(t.get("tag", ""), t.get("tag", "")),
            "지금 태그": TAG.get(t.get("tag_current", ""), t.get("tag_current", "")),
            "근거 종류": t.get("basis_kind", ""), "근거 조문": t.get("basis_article", ""),
            "정관 폴더": r.get("charter_dir", ""), "정관 전문(열어 볼 파일)": full, "그림 폴더": imgs,
            "제출 뒤 소집공고 수": r.get("agm_count", ""), "그중 정관의 변경": r.get("agm_charter_amend_count", ""),
            "근거 소집공고": (DART + t["basis_notice_rcept_no"]) if t.get("basis_notice_rcept_no") else "",
            "KIND 주주총회결과": t.get("basis_result_url") or "",
        }
        rows.append(row)

        md += [f"## {i}. {name} ({code}) — {typ}", "", f"**보여 줄 것.** {show}", "",
               f"* 근거 공시: {doc} · 접수번호 `{rc}` · [DART 에서 열기]({DART}{rc})" if rc else "* 근거 공시: —",
               f"* 태그: 첨부 정관 **{row['첨부 정관 태그']}** → 지금 **{row['지금 태그']}** (근거 종류: {row['근거 종류'] or '—'}, 조문: {row['근거 조문'] or '—'})"]
        if row["근거 소집공고"]:
            md.append(f"* 태그를 바꾼 소집공고: [DART]({row['근거 소집공고']})" +
                      (f" · [KIND 주주총회결과]({row['KIND 주주총회결과']})" if row["KIND 주주총회결과"] else ""))
        if case_text.get(code):
            md.append(f"* 웹페이지 설명: {case_text[code]}")
        md += ["", "| 무엇 | 열어 볼 곳 |", "|---|---|"]
        for lab, p in cdirs:
            files = sorted(x.name for x in p.iterdir() if x.is_file())
            md.append(f"| {lab} 폴더 | `{rel(root, p)}/` — {', '.join(files[:8])}{' …' if len(files) > 8 else ''} |")
            if (p / "img").exists():
                md.append(f"| └ 정관 그림 | `{rel(root, p)}/img/` ({len(list((p / 'img').iterdir()))}장) |")
            if (p / "pdf").exists():
                md.append(f"| └ PDF 원본 | `{rel(root, p)}/pdf/` |")
        if full:
            md.append(f"| **정관 전문 (메모장으로)** | `{full}` |")
        for lab, p in adirs:
            files = sorted(x.name for x in p.iterdir() if x.is_file())
            md.append(f"| {lab} | `{rel(root, p)}/` — {', '.join(files)} |")
        md.append("")

    out = HERE / "lecture_set.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    (HERE / "lecture_set.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for x in rows:
        print(f"{x['순서']:>2} {x['구분']} {x['종목코드']} {x['회사'][:12]:<12} {x['정관 형태']:<6} "
              f"{x['첨부 정관 태그']:>5} → {x['지금 태그']:<5} {x['유형']}")
    print(f"\n→ {out}\n→ {HERE / 'lecture_set.md'}")


if __name__ == "__main__":
    main()
