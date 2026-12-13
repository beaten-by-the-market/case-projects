"""강의 1부 — 삼양패키징(확인필요 회사)의 전년도 정관 + 그 뒤 소집공고 안건을 서브에이전트 판별용으로 싸기

왜: s09f fetch 는 소집공고 목록(notices)을 새로 쓰면서 안건 판별 결과(output)를 지운다(2026-12-12 강의 예행에서 찾음).
    s09f 의 판별(tag)은 Anthropic API 라 쓰지 않는다. 코스닥(s09f_agent_kosdaq)과 같은 꼴로 서브에이전트 입력을 만든다.

    python -X utf8 lecture/prev_pack.py --root <사본>/kospi-charter [--codes 272550]
    → <사본>/data/interim/s09f_agent_kospi/in/{코드}.txt · 지시.md   (s09f ingest 는 sfx 가 없으면 'kospi' 폴더를 읽는다)
    서브에이전트 → out/{코드}.json → python -X utf8 scripts/s09f_prev_charter.py ingest   (그다음 s09c · s10)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WRAP = 1000


def wrap(t: str) -> str:
    return "\n".join(line[i:i + WRAP] for line in t.splitlines() for i in range(0, max(len(line), 1), WRAP))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--codes", default="272550")
    a = ap.parse_args()
    root = a.root.resolve()
    sys.path.insert(0, str(root / "scripts"))
    import s09a_dividend_excerpt as X  # noqa: E402
    import s09d_dividend_after_agm as D  # noqa: E402

    prev = json.loads((root / "data/interim/s09f_prev.json").read_text(encoding="utf-8"))
    d = root / "data/interim/s09f_agent_kospi"
    (d / "in").mkdir(parents=True, exist_ok=True)
    (d / "out").mkdir(parents=True, exist_ok=True)
    for code in a.codes.split(","):
        rec = prev[code]
        names = {t["stock_code"]: t["corp_name"] for t in json.loads((root / "data/interim/s09_targets.json").read_text(encoding="utf-8"))}
        row = {"stock_code": code, "corp_name": rec.get("corp_name") or names.get(code, code), "charter_fulltext_txt": rec["charter_fulltext_txt"]}
        e = X.excerpt_of(row)
        lines = [f"회사: {row['corp_name']} ({code})",
                 f"정관: {rec['prev_rcept_dt']} 전년도 사업보고서({rec['prev_report_nm']}) 첨부본 · {rec.get('charter_content_type')}",
                 f"아래는 정관 전문 {e['full_chars']:,}자 가운데 배당·기준일 관련 키워드 주변 {e['n_windows']}곳({e['excerpt_chars']:,}자)을 발췌한 것이다.",
                 "", "<발췌>", e["excerpt"], "</발췌>"]
        for n in rec.get("notices") or []:
            if n.get("txt"):
                lines += ["", f"<정관의 변경 안건 · 소집공고 {n['rcept_dt']}_{n['rcept_no']}>", D.amend_excerpt(n["txt"]), "</정관의 변경 안건>"]
        (d / "in" / f"{code}.txt").write_text(wrap("\n".join(lines)) + "\n", encoding="utf-8")
        old = d / "out" / f"{code}.json"
        if old.exists():
            old.unlink()
        print(f"{code}: 발췌 {e['excerpt_chars']:,}자 · 안건 {sum(1 for n in rec.get('notices') or [] if n.get('txt'))}건 → {d / 'in' / (code + '.txt')}")

    src = root / "data/interim/s09f_agent_kosdaq/지시.md"
    t = src.read_text(encoding="utf-8")
    t = re.sub(r"[A-Za-z]:/[^\s`'\"]*?/case-projects/kospi-charter(?![-\w])", root.as_posix(), t)
    t = t.replace("s09f_agent_kosdaq", "s09f_agent_kospi").replace("정관 원문이 없는 코스닥 회사", "첨부 정관을 읽을 수 없는 코스피 회사")
    t = t.replace("8~70행만 읽는다(Read, offset 8, limit 63)", "10~72행만 읽는다(Read, offset 10, limit 63)")
    (d / "지시.md").write_text(t, encoding="utf-8")
    print(f"지시 → {d / '지시.md'}")


if __name__ == "__main__":
    main()
