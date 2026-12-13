"""강의 1-1 — 시연 세트 14사를 뺀 대시보드 사본(lecture/site_reset/)을 만든다.

    python -X utf8 lecture/make_reset_site.py            # 기본: 1부 강의 사본(work/part1/kospi-charter)의 site/ 에서
    python -X utf8 lecture/make_reset_site.py --src <사본>/site

* 대시보드(site/)의 표 데이터(data.js · dividend.js)에서 14사 행을 빼고, 화면(index.html · app.js · style.css)은 그대로 복사한다.
  그래서 이 사본에서 '현대모비스'를 검색하면 나오지 않는다. 다 받은 뒤의 모습은 원래 대시보드(kospi-charter/site/)다.
* 대시보드는 프로젝트 파일(근거 그림 site/evidence/ · 정관 글 data/… · 문서 docs/…)을 '../' + 경로로 연다(app.js href).
  사본은 lecture/site_reset/ 에 있으므로 그 경로 앞에 '../../kospi-charter/' 를 붙여 원본 폴더를 가리키게 한다.
  case-projects 를 받은 PC 와 GitHub Pages 에서 그대로 보인다.
* 맨 위 요약 숫자(태그 분포 · 교차표)는 다시 세지 않는다. 화면 위 안내 띠에 그렇게 적는다.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
from paths import source_root  # noqa: E402

OUT = HERE / "site_reset"
PROJ = "../../kospi-charter/"
ROOTS = ("site/", "data/", "docs/", "logs/", "scripts/", "notebooks/", ".claude/")
COPY = ("index.html", "app.js", "style.css", "next-year.html")


def load(p: Path) -> tuple[str, dict]:
    t = p.read_text(encoding="utf-8")
    i = t.index("=")
    return t[:i + 1], json.loads(t[i + 1:].strip().rstrip(";"))


def drop_rows(tables: dict, codes: set[str]) -> dict[str, int]:
    n = {}
    for k, tb in tables.items():
        cols = tb.get("cols") or []
        if "stock_code" not in cols:
            continue
        i = cols.index("stock_code")
        before = len(tb["rows"])
        tb["rows"] = [r for r in tb["rows"] if str(r[i] if isinstance(r, list) else r.get("stock_code")) not in codes]
        n[k] = before - len(tb["rows"])
    return n


def reroot(x):
    if isinstance(x, str):
        s = x.replace("\\", "/")
        return PROJ + s if s.startswith(ROOTS) else x
    if isinstance(x, list):
        return [reroot(v) for v in x]
    if isinstance(x, dict):
        return {k: reroot(v) for k, v in x.items()}
    return x


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=source_root() / "site")
    a = ap.parse_args()
    with (HERE / "lecture_set.csv").open(encoding="utf-8-sig") as f:
        sset = list(csv.DictReader(f))
    codes = {r["종목코드"] for r in sset}

    OUT.mkdir(exist_ok=True)
    for n in COPY:
        if (a.src / n).exists():
            shutil.copy2(a.src / n, OUT / n)

    head, d = load(a.src / "data.js")
    nd = drop_rows(d["tables"], codes)
    d["check_group"] = {k: v for k, v in (d.get("check_group") or {}).items() if k not in codes}
    d = reroot(d)
    (OUT / "data.js").write_text(head + " " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

    head, v = load(a.src / "dividend.js")
    nv = drop_rows(v["tables"], codes)
    for k in ("no_but_q_fixed", "no_but_i_fixed"):
        for s in [v.get("stats") or {}, *(v.get("stats_by_market") or {}).values()]:
            if isinstance(s.get(k), list):
                s[k] = [c for c in s[k] if c not in codes]
    v = reroot(v)
    (OUT / "dividend.js").write_text(head + " " + json.dumps(v, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

    names = " · ".join(r["회사"] for r in sset)
    band = ('<div style="background:#fff4d6;border-bottom:1px solid #e0c46c;color:#4a3b00;padding:10px 16px;font-size:14px;line-height:1.55">'
            '<b>강의 1-1 사본: 시연 세트 14사를 뺀 대시보드</b>. 표에서 다음 회사가 빠져 있어 검색해도 나오지 않는다: ' + names + '. '
            '맨 위 요약 숫자는 다시 세지 않아 원래 판 그대로다. 다 받은 뒤의 모습은 '
            '<a href="../../../kospi-charter/site/index.html">원래 대시보드</a>.</div>')
    ix = (OUT / "index.html").read_text(encoding="utf-8")
    ix = ix.replace("<body>", "<body>\n" + band, 1)
    (OUT / "index.html").write_text(ix, encoding="utf-8")

    print(f"→ {OUT}  빠진 행: data.js {sum(nd.values())} {nd} · dividend.js {sum(nv.values())} {nv}")


if __name__ == "__main__":
    main()
