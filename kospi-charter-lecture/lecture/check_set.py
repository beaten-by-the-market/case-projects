"""강의 1부 끝 — 다시 돌린 결과가 원래 판정(lecture_set.csv)과 같은지 맞춰 본다. 읽기만 한다.

    python -X utf8 lecture/check_set.py --root <강의용 사본의 kospi-charter 폴더>
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAG = {"정관no": "N", "정관yes": "Y", "정관yesorno": "YorN", "확인필요": "확인필요"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    root = ap.parse_args().root.resolve()
    now: dict[str, dict] = {}
    for n in ("charter_dividend_record_date.csv", "charter_dividend_record_date_absent.csv"):
        p = root / "data" / "final" / n
        if p.exists():
            with p.open(encoding="utf-8-sig") as f:
                now |= {r["stock_code"]: r for r in csv.DictReader(f)}
    with (HERE / "lecture_set.csv").open(encoding="utf-8-sig") as f:
        sset = list(csv.DictReader(f))

    bad = 0
    for s in sset:
        c = now.get(s["종목코드"])
        if c is None:
            print(f"X  {s['종목코드']} {s['회사']} — 결과 표에 없음"); bad += 1; continue
        a = (TAG.get(c["tag"], c["tag"]), TAG.get(c["tag_current"], c["tag_current"]))
        b = (s["첨부 정관 태그"], s["지금 태그"])
        files_ok = all((root / p).exists() for p in (s["정관 전문(열어 볼 파일)"],) if p)
        mark = "OK" if a == b and files_ok else "!!"
        bad += mark != "OK"
        print(f"{mark} {s['종목코드']} {s['회사'][:12]:<12} 첨부 {a[0]:>5} → 지금 {a[1]:<5}"
              + ("" if a == b else f"   (원래 {b[0]} → {b[1]})") + ("" if files_ok else "   정관 전문 파일 없음"))
    print(f"\n{len(sset)}사 중 다름 {bad}" + (" — 원래와 똑같이 되돌아왔다." if not bad else " — 원인을 확인할 것."))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
