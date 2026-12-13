"""강의 2부 — 원본 세트(기준일 2026-11-16) 뒤에 새로 나온 사업보고서 · 주주총회소집공고

    python -X utf8 lecture/new_filers.py                     # 2026-11-17 ~ 오늘
    python -X utf8 lecture/new_filers.py --end 2026-12-31     # 끝 날짜 바꾸기

OpenDART list.json 만 부른다(A001 사업보고서 · E006 주주총회소집공고, 최종본). DART 웹은 열지 않는다.
응답은 lecture/raw/ 에, 결과는 lecture/new_filers_{끝날짜}.csv 에 쓴다. 프로젝트 폴더에는 아무것도 쓰지 않는다.
소속시장은 원본 세트의 data/final/annual_reports.csv(기준일 현재 시장)로 맞추고, 없으면 OpenDART corp_cls 로 본다.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import source_root  # noqa: E402

ROOT = source_root()   # 원본 세트 (읽기만) — 환경변수 KC_SOURCE, 없으면 work/part1/kospi-charter
LIST_URL = "https://opendart.fss.or.kr/api/list.json"
CLS = {"Y": "코스피", "K": "코스닥", "N": "코넥스", "E": "기타"}


def api_key() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        k, _, v = line.partition("=")
        if k.strip().startswith("DART_API_KEY") and v.strip():
            return v.strip().strip('"').strip("'")
    sys.exit(".env 에 DART_API_KEY 가 없습니다")


def fetch(kind: str, b: date, e: date, key: str) -> list[dict]:
    out, page = [], 1
    while True:
        f = HERE / "raw" / f"{kind}_{b:%Y%m%d}_{e:%Y%m%d}_p{page:03d}.json"
        if f.exists():
            j = json.loads(f.read_text(encoding="utf-8"))
        else:
            r = requests.get(LIST_URL, params=dict(crtfc_key=key, bgn_de=f"{b:%Y%m%d}", end_de=f"{e:%Y%m%d}",
                                                   pblntf_detail_ty=kind, last_reprt_at="Y",
                                                   page_no=page, page_count=100), timeout=30)
            j = r.json()
            if j.get("status") not in ("000", "013"):
                sys.exit(f"OpenDART 오류 {j.get('status')}: {j.get('message')}")
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(0.8)
        out += j.get("list") or []
        if page >= int(j.get("total_page") or 1):
            return out
        page += 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--begin", default="2026-11-17")
    ap.add_argument("--end", default=date.today().isoformat())
    a = ap.parse_args()
    b, e = date.fromisoformat(a.begin), date.fromisoformat(a.end)
    if (e - b) > timedelta(days=92):
        sys.exit("구간은 3개월 이내로 (OpenDART 제한)")

    with (ROOT / "data/final/annual_reports.csv").open(encoding="utf-8-sig") as f:
        prev = {r["corp_code"]: r for r in csv.DictReader(f)}

    key = api_key()
    rows = []
    for kind, label in (("A001", "사업보고서"), ("E006", "주주총회소집공고")):
        for r in fetch(kind, b, e, key):
            if not r.get("stock_code"):
                continue
            if kind == "A001" and "기한연장" in r["report_nm"]:
                continue
            p = prev.get(r["corp_code"])
            mkt = p["market"] if p else CLS.get(r.get("corp_cls"), r.get("corp_cls"))
            rows.append({
                "공시": label, "market": mkt, "stock_code": r["stock_code"], "corp_name": r["corp_name"],
                "report_nm": r["report_nm"].strip(), "rcept_no": r["rcept_no"], "rcept_dt": r["rcept_dt"],
                "원본세트_사업보고서": (p["report_nm"] + " " + p["rcept_dt"]) if p else "(원본 세트에 없음)",
                "dart_url": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={r['rcept_no']}",
            })
    order = {"코스피": 0, "코스닥": 1}
    rows.sort(key=lambda x: (x["공시"] != "사업보고서", order.get(x["market"], 9), x["rcept_dt"], x["stock_code"]))

    out = HERE / f"new_filers_{e:%Y%m%d}.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["공시"])
        w.writeheader(); w.writerows(rows)

    print(f"{b} ~ {e} 접수 (최종본, 상장회사만)\n")
    for label in ("사업보고서", "주주총회소집공고"):
        sub = [x for x in rows if x["공시"] == label]
        kp = [x for x in sub if x["market"] == "코스피"]
        kd = [x for x in sub if x["market"] == "코스닥"]
        print(f"── {label}: 코스피 {len(kp)} · 코스닥 {len(kd)} · 그 밖 {len(sub) - len(kp) - len(kd)}")
        for x in kp + kd:
            print(f"   {x['market']:<3} {x['stock_code']} {x['corp_name'][:14]:<14} {x['rcept_dt']} {x['report_nm'][:40]}")
        print()
    print(f"→ {out}")


if __name__ == "__main__":
    main()
