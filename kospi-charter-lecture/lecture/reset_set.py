"""강의 1부 — 시연 세트 14사의 '받은 것 전부'를 사본에서 빼기. 기본은 미리보기, --apply 를 주면 지운다.

    python -X utf8 lecture/reset_set.py              # 미리보기 (기본: work/part1/kospi-charter)
    python -X utf8 lecture/reset_set.py --apply      # 실행
    python -X utf8 lecture/reset_set.py --root <사본> --apply

* 강의 폴더의 work/ 아래 강의 사본에만 --apply 한다(원본 프로젝트 폴더는 거부). README '다른 PC 에서 준비하기'로 사본을 만든다.
* 지우기 전에 lecture/backup_{part1 · part2}/ 으로 복사한다(git 에 넣지 않음). 되돌리려면 그 내용을 사본 위에 덮어쓴다.
* 지우는 것 (회사 = lecture_set.csv 의 14사)
    1. 정관 · 소집공고 폴더   data/charter* · data/agm* 아래 {종목코드}_*      → s04 · s04c · s04e · s06 · s09f · s09i · s09j 가 다시 받는다
    2. DART 화면 캐시         data/raw/dart_main/{접수번호}.html · dart_att/{rcpNo}_{dcmNo}.html → 실제로 DART 에 다시 접속해 받는 모습을 보인다
       + s03_main.json 의 그 접수번호 기록 — s03 은 작년과 같은 보고서면 이 기록을 쓰고 받지 않는다(2026-12-13 부터)
    3. 전사 결과              s04d_pages.json · data/raw/llm_ocr*/results.jsonl 의 그 정관 쪽 → s04d pack 이 '전사할 쪽'으로 다시 묶는다
       + 서브에이전트가 쓴 그 쪽 전사(s04d_agent · absent/ocr_agent 의 out/) — 남기면 다시 돌릴 때 전사 없이 옛 글이 들어간다(2026-12-14)
    4. 태그 판별 결과         s09b_results*.jsonl 의 그 회사 줄 · s09b_agent*/out/{코드}.json · s09f_agent_kospi/out/{코드}.json → 다시 판별
    5. 앞선 소집공고 표시     s09i_targets · s09j_targets 의 그 회사 공고에 붙은 no_section · txt · error → fetch 가 원문(캐시)을 다시 읽는다
       (남기면 '절 없음'으로 표시된 뒤 대체 규칙으로 읽힌 공고(조비)가 다시 생기지 않는다 — 2026-12-13 단계별 보기를 만들다 찾음)
  재검토 기록(s09_review*)은 두므로 s09c 를 돌리면 원래 판정이 그대로 되돌아와야 한다(회귀 확인).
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
from paths import P1, in_work  # noqa: E402
DATA_DIRS = ("charter", "charter_prev", "charter_absent", "charter_absent_src",
             "agm", "agm_pre", "agm_early", "agm_absent")
PAGES = [("data/interim/s04d_pages.json", "data/raw/llm_ocr/results.jsonl"),
         ("data/interim/absent/s04d_pages.json", "data/raw/llm_ocr_absent/results.jsonl")]
RESULTS = ["data/interim/s09b_results.jsonl", "data/interim/s09b_results_absent.jsonl"]


def jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def write_jsonl(p: Path, recs: list[dict]) -> None:
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=P1)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = a.root.resolve()
    if not (root / "scripts" / "_common.py").exists():
        sys.exit(f"kospi-charter 폴더가 아닙니다: {root}")
    if a.apply and not in_work(root):
        sys.exit(f"강의 사본(강의 폴더의 work/ 아래)에만 지웁니다: {root}")
    backup = HERE / f"backup_{root.parent.name}"

    with (HERE / "lecture_set.csv").open(encoding="utf-8-sig") as f:
        sset = list(csv.DictReader(f))
    codes = {r["종목코드"] for r in sset}

    def save(p: Path) -> None:
        q = backup / p.relative_to(root)
        q.parent.mkdir(parents=True, exist_ok=True)
        if p.is_dir():
            if not q.exists():
                shutil.copytree(p, q)
        elif not q.exists():
            shutil.copy2(p, q)

    print("=" * 72)
    print(f"시연 세트 {len(codes)}사 빼기 — {'실행' if a.apply else '미리보기 (--apply 를 주면 실행)'}")
    print(f"사본: {root}")
    print("=" * 72)

    # 1 · 폴더 (정관 meta.json 에서 DART 화면 캐시 이름도 모은다)
    dirs = [d for b in DATA_DIRS if (root / "data" / b).exists()
            for c in sorted(codes) for d in sorted((root / "data" / b).glob(f"{c}_*"))]
    charter_folders, att_keys, rcepts = set(), set(), set()
    for d in dirs:
        for m in d.rglob("meta.json"):
            j = json.loads(m.read_text(encoding="utf-8"))
            charter_folders.add(m.parent.relative_to(root).as_posix())
            if j.get("rcpNo") and j.get("dcmNo"):
                att_keys.add(f"{j['rcpNo']}_{j['dcmNo']}")
    for r in sset:
        if r["접수번호"]:
            rcepts.add(r["접수번호"])
    nf = sum(1 for d in dirs for x in d.rglob("*") if x.is_file())
    print(f"\n1) 정관 · 소집공고 폴더 {len(dirs)}개 ({nf:,}개 파일)")
    for d in dirs:
        print(f"   {d.relative_to(root).as_posix()}")

    # 2 · DART 화면 캐시
    raw = [root / "data/raw/dart_main" / f"{rc}.html" for rc in sorted(rcepts)]
    raw += [root / "data/raw/dart_att" / f"{k}.html" for k in sorted(att_keys)]
    raw = [p for p in raw if p.exists()]
    print(f"\n2) DART 화면 캐시 {len(raw)}개 (사업보고서 화면 · 정관 첨부 화면)")
    s03_f = root / "data/interim/s03_main.json"
    s03 = json.loads(s03_f.read_text(encoding="utf-8")) if s03_f.exists() else {}
    s03_gone = sorted(rc for rc in rcepts if rc in s03)
    print(f"   s03_main.json 의 기록 {len(s03_gone)}개 — 지우면 s03 이 이 보고서 화면을 다시 받는다")

    # 3 · 전사 쪽
    print("\n3) 전사 결과")
    page_jobs = []
    for pf_s, rf_s in PAGES:
        pf, rf = root / pf_s, root / rf_s
        if not pf.exists():
            continue
        pages = json.loads(pf.read_text(encoding="utf-8"))
        gone = {cid for cid, it in pages.items() if it.get("folder") in charter_folders}
        res = jsonl(rf) if rf.exists() else []
        n_res = sum(1 for x in res if x.get("custom_id") in gone)
        print(f"   {pf_s}: {len(gone)}쪽 · {rf_s}: {n_res}줄")
        if gone:
            page_jobs.append((pf, rf, pages, gone, res))
    stale_pages = []
    for ad in ("data/interim/s04d_agent", "data/interim/absent/ocr_agent"):
        pk = root / ad / "packets.json"
        if pk.exists():
            for items in json.loads(pk.read_text(encoding="utf-8")).get("packets", {}).values():
                for it in items:
                    if any(f"/{c}_" in it.get("folder", "") for c in codes):  # 회사 코드로 (폴더가 이미 지워졌어도)
                        stale_pages += [f for f in (root / ad / "out" / f"{it['id']}.txt", root / ad / "out" / f"{it['id']}.err.txt") if f.exists()]
    print(f"   서브에이전트가 쓴 그 쪽 전사: {len(stale_pages)}개")

    # 4 · 판별 결과
    print("\n4) 태그 판별 결과")
    res_jobs = []
    for rs in RESULTS:
        p = root / rs
        if not p.exists():
            continue
        recs = jsonl(p)
        keep = [x for x in recs if x.get("stock_code") not in codes]
        print(f"   {rs}: {len(recs) - len(keep)}줄")
        if len(keep) != len(recs):
            res_jobs.append((p, keep))
    # 서브에이전트 출력에 남은 옛 판별 — 남겨 두면 ingest 가 새로 판별하지 않고 옛 결과를 그대로 넣는다(2026-12-12 강의 예행에서 찾음)
    agent_dirs = ("data/interim/s09b_agent", "data/interim/s09b_agent_absent", "data/interim/s09f_agent_kospi")
    stale = [f for d in agent_dirs if (root / d / "out").exists() for c in sorted(codes) for f in sorted((root / d / "out").glob(f"{c}.*json"))]
    print(f"   서브에이전트 출력에 남은 옛 판별: {len(stale)}개 {[f.name for f in stale]}")

    # 5 · 앞선 소집공고 표시
    tg_jobs = []
    for tn in ("data/interim/s09i_targets.json", "data/interim/s09j_targets.json"):
        tf = root / tn
        if not tf.exists():
            continue
        ts = json.loads(tf.read_text(encoding="utf-8"))
        n = sum(1 for x in ts if x["stock_code"] in codes for nn in x["notices"] if any(k in nn for k in ("no_section", "txt", "error")))
        print(f"\n5) {tn}: 세트 회사 공고 표시 {n}개")
        if n:
            tg_jobs.append((tf, ts))

    if not a.apply:
        print("\n아직 아무것도 지우지 않았습니다. 실행하려면 --apply")
        return 0

    for d in dirs:
        save(d); shutil.rmtree(d)
    for p in raw:
        save(p); p.unlink()
    if s03_gone:
        save(s03_f)
        s03_f.write_text(json.dumps({k: v for k, v in s03.items() if k not in s03_gone}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
    for pf, rf, pages, gone, res in page_jobs:
        save(pf)
        pf.write_text(json.dumps({k: v for k, v in pages.items() if k not in gone}, ensure_ascii=False, indent=1),
                      encoding="utf-8")
        if rf.exists():
            save(rf); write_jsonl(rf, [x for x in res if x.get("custom_id") not in gone])
    for p, keep in res_jobs:
        save(p); write_jsonl(p, keep)
    for f in stale + stale_pages:
        save(f); f.unlink()
    for tf, ts in tg_jobs:
        save(tf)
        for x in ts:
            if x["stock_code"] in codes:
                for nn in x["notices"]:
                    for k in ("no_section", "txt", "error"):
                        nn.pop(k, None)
        tf.write_text(json.dumps(ts, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n완료. 백업: {backup}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
