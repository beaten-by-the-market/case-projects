"""강의용 대시보드 사본 — 강의 사본의 대시보드(site/)를 lecture/ 아래로 복사해 웹(GitHub Pages)에서도 열리게 한다.

    python -X utf8 lecture/make_site_copy.py                 # 셋 다
    python -X utf8 lecture/make_site_copy.py reset part1     # 고른 것만

| 이름   | 만드는 곳            | 원본                               | 무엇                                             |
|--------|----------------------|------------------------------------|--------------------------------------------------|
| reset  | lecture/site_reset/  | 1부 사본 work/part1/kospi-charter  | 표에서 시연 세트 14사 행을 뺀 것 (1-1: 받기 전) |
| part1  | lecture/site_part1/  | 1부 사본 work/part1/kospi-charter  | 1부를 다 돌린 뒤 (기준일 2026-11-16)            |
| part2  | lecture/site_part2/  | 2부 사본 work/part2/kospi-charter  | 2부를 다 돌린 뒤 (기준일 2026-12-12)            |

* 화면(index.html · app.js · style.css)은 그대로, 표 데이터(data.js · dividend.js)만 고쳐 쓴다.
* 대시보드는 프로젝트 파일(근거 그림 site/evidence/ · 정관 글 data/… · 문서 docs/…)을 '../' + 경로로 연다(app.js href).
  사본은 lecture/site_*/ 에 있으므로 그 경로 앞에 '../../kospi-charter/' 를 붙여 원본 폴더를 가리키게 한다.
  case-projects 를 받은 PC 와 GitHub Pages 에서 그대로 보인다. 근거 그림은 회사마다 같아 원본 것을 써도 된다.
* 원본 폴더에 없는 파일(2부에서 새로 받은 소집공고 · 정관의 글 · meta.json)은 사본 안 files/ 에 같이 넣고 그쪽을 가리킨다.
  원문 XML · 쪽 그림은 원본 프로젝트 규칙대로 넣지 않는다(용량). 그 링크는 웹에서 열리지 않는다.
* reset 은 맨 위 요약 숫자(태그 분포 · 교차표)를 다시 세지 않는다. 화면 위 안내 띠에 그렇게 적는다.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P1, P2  # noqa: E402

PROJ = "../../kospi-charter/"
ORIG = HERE.parent.parent / "kospi-charter"      # case-projects 안의 원본 프로젝트
SKIP_EXT = (".xml", ".jpg", ".jpeg", ".png", ".pdf")
ROOTS = ("site/", "data/", "docs/", "logs/", "scripts/", "notebooks/", ".claude/")
COPY = ("index.html", "app.js", "style.css", "next-year.html")
FULL = "../../../kospi-charter/site/index.html"
MODES = {
    "reset": (P1, "site_reset"),
    "part1": (P1, "site_part1"),
    "part2": (P2, "site_part2"),
}


def load(p: Path) -> tuple[str, dict]:
    t = p.read_text(encoding="utf-8")
    i = t.index("=")
    return t[:i + 1], json.loads(t[i + 1:].strip().rstrip(";"))


def dump(p: Path, head: str, d: dict) -> None:
    p.write_text(head + " " + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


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


def reroot(x, local: dict[str, str] | None = None):
    if isinstance(x, str):
        s = x.replace("\\", "/")
        if not s.startswith(ROOTS):
            return x
        return (local or {}).get(s) or PROJ + s
    if isinstance(x, list):
        return [reroot(v, local) for v in x]
    if isinstance(x, dict):
        return {k: reroot(v, local) for k, v in x.items()}
    return x


def paths_in(x, acc: set[str]) -> set[str]:
    if isinstance(x, str):
        s = x.replace("\\", "/")
        if s.startswith(ROOTS):
            acc.add(s)
    elif isinstance(x, list):
        for v in x:
            paths_in(v, acc)
    elif isinstance(x, dict):
        for v in x.values():
            paths_in(v, acc)
    return acc


def bring_missing(d: dict, v: dict, root: Path, out: Path) -> tuple[dict[str, str], int, int]:
    """원본 폴더에 없고 강의 사본에만 있는 파일을 out/files/ 로 복사한다. 돌려주는 것: 경로 → 새 링크."""
    files = out / "files"
    if files.exists():
        shutil.rmtree(files)
    local, n, skipped = {}, 0, 0
    for s in sorted(paths_in(v, paths_in(d, set()))):
        if (ORIG / s).exists() or not (root / s).exists():
            continue
        src = root / s
        items = [src] if src.is_file() else [p for p in src.rglob("*") if p.is_file()]
        took = False
        for p in items:
            if p.suffix.lower() in SKIP_EXT or "img" in p.relative_to(root).parts:
                skipped += 1
                continue
            dst = files / p.relative_to(root)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
            n += 1
            took = True
        if took:
            local[s] = f"{out.name}/files/{s}"       # app.js 가 '../' 를 붙인다 → lecture/site_*/files/…
    return local, n, skipped


def band(mode: str, names: str) -> str:
    sty = "background:#fff4d6;border-bottom:1px solid #e0c46c;color:#4a3b00;padding:10px 16px;font-size:14px;line-height:1.55"
    other = (f'<a href="../site_reset/index.html">세트를 뺀 대시보드</a> · <a href="../site_part1/index.html">1부 결과</a> · '
             f'<a href="../site_part2/index.html">2부 결과</a> · <a href="{FULL}">원래 대시보드</a>')
    txt = {
        "reset": f"<b>강의 1-1 사본: 시연 세트 14사를 뺀 대시보드</b>. 표에서 다음 회사가 빠져 있어 검색해도 나오지 않는다: {names}. "
                 "맨 위 요약 숫자는 다시 세지 않아 원래 판 그대로다.",
        "part1": "<b>강의 1부 결과 대시보드</b> (기준일 2026-11-16). 1부 강의 사본에서 14사를 지우고 처음부터 다시 받아 돌린 뒤의 화면이다. "
                 "14사가 다시 들어와 있고 판정은 원래와 같다.",
        "part2": "<b>강의 2부 결과 대시보드</b> (기준일 2026-12-12). 2부 강의 사본에서 기준일만 옮겨 다음 해 절차로 다시 돌린 뒤의 화면이다. "
                 "11/17 ~ 12/12 에 새로 나온 사업보고서 · 소집공고가 반영되어 있다.",
    }[mode]
    return f'<div style="{sty}">{txt} 다른 화면: {other}.</div>'


def make(mode: str, src: Path, sset: list[dict]) -> str:
    root, name = MODES[mode]
    site = src or (root / "site")
    out = HERE / name
    out.mkdir(exist_ok=True)
    for n in COPY:
        if (site / n).exists():
            shutil.copy2(site / n, out / n)
    codes = {r["종목코드"] for r in sset}

    head, d = load(site / "data.js")
    nd = drop_rows(d["tables"], codes) if mode == "reset" else {}
    if mode == "reset":
        d["check_group"] = {k: v for k, v in (d.get("check_group") or {}).items() if k not in codes}
    head2, v = load(site / "dividend.js")
    nv = drop_rows(v["tables"], codes) if mode == "reset" else {}
    if mode == "reset":
        for k in ("no_but_q_fixed", "no_but_i_fixed"):
            for s in [v.get("stats") or {}, *(v.get("stats_by_market") or {}).values()]:
                if isinstance(s.get(k), list):
                    s[k] = [c for c in s[k] if c not in codes]
    local, nf, ns = bring_missing(d, v, root, out)
    dump(out / "data.js", head, reroot(d, local))
    dump(out / "dividend.js", head2, reroot(v, local))

    ix = (out / "index.html").read_text(encoding="utf-8")
    ix = ix.replace("<body>", "<body>\n" + band(mode, " · ".join(r["회사"] for r in sset)), 1)
    (out / "index.html").write_text(ix, encoding="utf-8")
    return f"→ {out.name}  원본 {site}" + (f" · 빠진 행 data.js {sum(nd.values())} · dividend.js {sum(nv.values())}" if mode == "reset" else "") + f" · 배당기준일 행 {len(v['tables']['dividend']['rows']):,} · 원본에 없어 넣은 파일 {nf} (XML · 그림 {ns} 뺌)"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("modes", nargs="*", help="reset · part1 · part2 (없으면 셋 다)")
    ap.add_argument("--src", type=Path, help="원본 site/ 폴더를 직접 줄 때 (모드 하나만)")
    a = ap.parse_args()
    with (HERE / "lecture_set.csv").open(encoding="utf-8-sig") as f:
        sset = list(csv.DictReader(f))
    bad = [m for m in a.modes if m not in MODES]
    if bad:
        sys.exit(f"모르는 이름: {bad} — reset · part1 · part2 중에서")
    for m in a.modes or list(MODES):
        print(make(m, a.src, sset))


if __name__ == "__main__":
    main()
