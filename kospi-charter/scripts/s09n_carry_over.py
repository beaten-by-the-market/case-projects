"""s09n 다음 해 다시 돌리기 — 작년 판 보관 · 정리 · 판정 이어받기 · 작년↔올해 태그 비교

왜: 사용자 지시(2026-12-10). 1년 뒤 같은 작업은 기준일을 옮겨 수집을 처음부터 다시 한다(거의 모든 회사가 새 사업보고서를 낸다).
    정관을 바꾸지 않은 회사가 많으므로, 결산배당 기준일 조항(s09a 발췌)이 작년과 같은 회사는 작년 판별·재검토를 이어받고
    달라진 회사만 새로 판별한다. 작년 판을 남겨 두고 올해 결과와 회사별로 견준다. 절차는 docs/01 '다음 해 다시 돌리기'.

하위 명령 (차례대로)
  archive [--label 기준일]   작년 결과를 data/prev_year/{기준일}/ 에 복사한다(gitignore — 원본은 git 태그).
                            data/final/* · 중간 파일(s02d · s02e · s09* · s10*) · site/data.js · dividend.js 와 manifest.json(sha256 · git HEAD).
  reset --label 기준일 [--yes]
                            보관본과 같은지 sha256 으로 확인한 뒤, 해마다 새로 만드는 중간 파일을 지운다(아래 RESET).
                            그대로 두면 s09a 가 작년 대상 표를 다시 쓰고, s09b·s09d·s09i·s09j 의 pack 이 작년 결과를 '끝남'으로 본다.
                            s09m_other_basis.json 은 머리 항목(_로 시작)만 남긴다(s10d 가 파일을 읽는다). 서브에이전트 폴더
                            (s09b · s09d · s09f · s09i · s09j)는 보관 폴더로 옮긴다 — 남은 out/{종목코드}.json 을 ingest 가 집어 가지 않게.
                            s09e(접수번호가 키) · s09k(그해 반기보고서로 다시 씀)는 둔다. --yes 가 없으면 목록만 보인다.
  carry --prev 기준일 [--sfx kosdaq|absent] [--apply]
                            올해 s09a 뒤, s09b pack 전에. 회사마다 올해 발췌와 작년 발췌를 견주어(머리말 · 이미지 표시 줄 · 공백 ·
                            표 칸 구분을 뺀 글) 같으면 작년 s09b 결과를 같은 custom_id 로 올해 결과 파일에 넣고(runner='carried',
                            carried_from), 작년 재검토(s09_review)도 옮긴다. 작년에 전문(f_)으로 다시 본 회사(weak)는 정관 전문을 견준다.
                            달라진 회사에 있던 작년 재검토는 옮기지 않고 목록으로 남긴다. --apply 가 없으면 건수만 보인다.
                            보고 → data/interim/s09n_carry{_sfx}.json (s09h 가 개별 판정 CASES 를 이어받은 회사에만 쓴다)
  carry-agm --prev 기준일 [--sfx kosdaq|absent] [--apply]
                            s09d · s09i · s09j 의 pack 뒤에. 정관 판별을 이어받은 회사 가운데 걸린 공고 접수번호들과 첨부 정관 태그가
                            작년과 같은 회사는 작년 안건 판별을 올해 결과에 넣는다(runner='carried'). 그다음 pack 을 다시 돌리면
                            남은 회사만 묶인다(2026-12-13).
  compare --prev 기준일      올해 s09c · s10 뒤. 세 표(코스피 · 코스닥 · 사업보고서 없는 회사)를 종목코드로 합쳐 작년 tag_current 와
                            올해 tag_current 를 견준다 → data/final/dividend_yoy.json · .csv
                            '판정 변경 이력'(s10c, 배포 뒤 같은 기준일 안에서 바뀐 판정)과는 따로 둔다.

    python -X utf8 scripts/s09n_carry_over.py archive
    python -X utf8 scripts/s09n_carry_over.py reset --label 2026-11-16 --yes
    KC_AS_OF=2027-11-16 … (s01 ~ s09a)
    python -X utf8 scripts/s09n_carry_over.py carry --prev 2026-11-16 --apply   (--sfx kosdaq · --sfx absent 도)
    … (s09b pack/ingest · s09d --pack · s09i pack · s09j pack)
    python -X utf8 scripts/s09n_carry_over.py carry-agm --prev 2026-11-16 --apply   → 그 세 pack 을 다시
    … (s09b pack/ingest ~ s10)
    python -X utf8 scripts/s09n_carry_over.py compare --prev 2026-11-16
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import AS_OF, FINAL, INTERIM, ROOT, now_iso, read_json, write_json  # noqa: E402
import s09a_dividend_excerpt as X  # noqa: E402

PREV = ROOT / "data" / "prev_year"
SITE = ROOT / "site"
SFXS = ["", "kosdaq", "absent"]
ARCHIVE_INTERIM = re.compile(r"^(?:s02d_|s02e_|s09|s10)[^/]*\.jsonl?$")
# 해마다 새로 만드는 중간 파일 — 남아 있으면 다음 단계가 작년 것을 '끝남'으로 본다
RESET = re.compile(r"^(?:s09_targets|s09a_excerpts|s09b_results|s09b_batches|s09_review|s09c_summary|s09d_after_agm|"
                   r"s09f_prev|s09g_evidence|s09i_|s09j_)[^/]*\.jsonl?$")
RESET_AGENT = re.compile(r"^s09[bdfij]_agent")
OTHER = "s09m_other_basis.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sfx_name(name: str, sfx: str) -> str:
    stem, ext = name.rsplit(".", 1)
    return f"{stem}_{sfx}.{ext}" if sfx else name


# ── archive · reset ────────────────────────────────────────────────────────
def archive_files() -> list[Path]:
    fs = sorted(p for p in FINAL.iterdir() if p.is_file())
    fs += sorted(p for p in INTERIM.iterdir() if p.is_file() and ARCHIVE_INTERIM.match(p.name))
    fs += [p for p in (SITE / "data.js", SITE / "dividend.js") if p.exists()]
    return fs


def cmd_archive(label: str, force: bool) -> None:
    dest = PREV / label
    if dest.exists() and not force:
        raise SystemExit(f"{dest.relative_to(ROOT)} 가 이미 있습니다 (--force 로 덮어씀)")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "data/final", "site"], cwd=ROOT,
                           capture_output=True, text=True).stdout.strip()
    files = []
    for p in archive_files():
        rel = p.relative_to(ROOT)
        q = dest / rel
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, q)
        files.append({"path": rel.as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)})
    write_json(dest / "manifest.json", {"as_of": label, "archived_at": now_iso(), "git_head": head,
                                        "git_dirty_final_or_site": bool(dirty), "files": files})
    print(f"보관 {len(files)}개 ({sum(f['bytes'] for f in files) / 1e6:.0f}MB) → {dest.relative_to(ROOT).as_posix()} · git {head[:8]}"
          + (" · 주의: data/final · site 에 커밋하지 않은 변경이 있다" if dirty else ""))


def cmd_reset(label: str, yes: bool) -> None:
    dest = PREV / label
    man = read_json(dest / "manifest.json")
    kept = {f["path"]: f["sha256"] for f in man["files"]}
    rm, bad = [], []
    for p in sorted(INTERIM.iterdir()):
        if p.is_file() and RESET.match(p.name):
            rel = p.relative_to(ROOT).as_posix()
            (rm if kept.get(rel) == sha(p) else bad).append(p)
    agents = sorted(p for p in INTERIM.iterdir() if p.is_dir() and RESET_AGENT.match(p.name))
    of = INTERIM / OTHER
    if bad:
        print("보관본과 다르거나 보관되지 않은 파일 — archive 를 다시 하고 지운다:")
        for p in bad:
            print("  ", p.name)
        raise SystemExit(1)
    print(f"지울 중간 파일 {len(rm)}개: {' '.join(p.name for p in rm)}")
    print(f"옮길 서브에이전트 폴더 {len(agents)}개 → {(dest / 'agent_dirs').relative_to(ROOT).as_posix()}: {' '.join(p.name for p in agents)}")
    print(f"{OTHER}: 머리 항목만 남김")
    if not yes:
        print("(--yes 를 주면 실행)")
        return
    for p in rm:
        p.unlink()
    for p in agents:
        shutil.move(str(p), str(dest / "agent_dirs" / p.name))
    if of.exists():
        write_json(of, {k: v for k, v in read_json(of).items() if k.startswith("_")})
    print("정리 끝")


# ── carry ──────────────────────────────────────────────────────────────────
HDR = re.compile(r"^\[발췌 \d+ · [^\]\n]*\]$", re.M)
MARK = re.compile(r"^\[(?:PDF|쪽|이미지)[^\]\n]*\][^\n]*$", re.M)


def norm(s: str) -> str:
    """견줄 글 — 발췌 머리말(글자 위치가 들어 있다) · 이미지/PDF 쪽 표시 줄 · 공백 · 제어문자 · 표 칸 구분을 뺀다."""
    return re.sub(r"[\s\x00-\x1f|]+", "", MARK.sub("", HDR.sub("", s)))


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def last_by_cid(p: Path) -> dict[str, dict]:
    out = {}
    for r in read_jsonl(p):
        out[r["custom_id"]] = r
    return out


def full_text(src: str | None) -> str | None:
    f = ROOT / src if src else None
    return f.read_text(encoding="utf-8") if f and f.exists() else None


def check_this_year(sfx: str, tg: dict[str, dict]) -> None:
    """올해 대상 표가 올해 수집으로 만든 것인지 — 아니면 멈춘다.
    예전에는 '접수번호가 절반 넘게 작년과 같으면' 멈췄는데, 같은 보고서는 원래 이어받을 대상이고(기준일을 한 달만 옮긴
    강의 예행에서는 99% 가 같다) 실수를 가리키지 않는다. 그 검사가 막으려던 실수 — 올해 목록을 안 받았거나, reset 뒤
    s07 · s09a 를 다시 돌리지 않아 작년 대상 표가 남은 것 — 를 직접 본다(2026-12-13).
      ① s01_meta.json 의 기준일이 올해 기준일(KC_AS_OF)인가
      ② 대상 표가 그 s01 보다 뒤에 만들어졌나
      ③ (코스피 · 코스닥) 대상 표의 접수번호가 모두 올해 s01 목록에 있나"""
    mf = INTERIM / "s01_meta.json"
    if not mf.exists() or read_json(mf).get("as_of") != AS_OF.isoformat():
        got = read_json(mf).get("as_of") if mf.exists() else "없음"
        raise SystemExit(f"올해 기준일({AS_OF})로 s01 을 돌리지 않았습니다(s01_meta.json 기준일: {got}) — 수집부터 다시")
    tf = X.paths(sfx)["targets"]
    if tf.stat().st_mtime < mf.stat().st_mtime:
        raise SystemExit(f"{tf.relative_to(ROOT)} 이 올해 s01 보다 먼저 만들어졌습니다 — reset 뒤 올해 s07 · s09a 를 돌렸는지 확인")
    if sfx != "absent":
        cur = {r["rcept_no"] for r in read_json(INTERIM / "s01_reports.json")}
        stale = sorted(c for c, t in tg.items() if t.get("rcept_no") and t["rcept_no"] not in cur)
        if stale:
            raise SystemExit(f"대상 표 {len(stale)}사의 접수번호가 올해 s01 목록에 없습니다(예 {stale[:5]}) — s07 · s09a 를 다시")


def cmd_carry(prev: str, sfx: str, apply: bool) -> None:
    P = X.paths(sfx)
    pdir = PREV / prev
    pi = lambda name: pdir / "data" / "interim" / sfx_name(name, sfx)  # noqa: E731
    p_ex = {e["stock_code"]: e for e in read_jsonl(pi("s09a_excerpts.jsonl"))}
    p_res = last_by_cid(pi("s09b_results.jsonl"))
    p_tg = {t["stock_code"]: t for t in (read_json(pi("s09_targets.json")) if pi("s09_targets.json").exists() else [])}
    p_rv = read_json(pi("s09_review.json")) if pi("s09_review.json").exists() else {}
    if not p_ex:
        raise SystemExit(f"작년 발췌가 없습니다: {pi('s09a_excerpts.jsonl').relative_to(ROOT)}")
    ex = {e["stock_code"]: e for e in read_jsonl(P["excerpts"])}
    tg = {t["stock_code"]: t for t in read_json(P["targets"])}
    check_this_year(sfx, tg)
    same_rc = sum(1 for c, t in tg.items() if t.get("rcept_no") and t["rcept_no"] == p_tg.get(c, {}).get("rcept_no"))
    print(f"대상 {len(tg)}사 · 사업보고서 접수번호가 작년과 같은 회사 {same_rc}사")
    cur_res = last_by_cid(P["results"])
    cur_rv = read_json(P["review"]) if P["review"].exists() else {}
    rep = {"prev": prev, "as_of": AS_OF.isoformat(), "built_at": now_iso(), "sfx": sfx,
           "carried": [], "changed": [], "new": [], "gone": sorted(set(p_ex) - set(ex)), "has_result": [],
           "review_carried": [], "review_dropped": []}
    recs, why = [], Counter()
    for code, e in ex.items():
        pe = p_ex.get(code)
        if pe is None:
            rep["new"].append(code)
            continue
        if any(cid in cur_res and cur_res[cid].get("output") for cid in (f"d_{code}", f"f_{code}")):
            rep["has_result"].append(code)
            continue
        pr = [p_res[c] for c in (f"d_{code}", f"f_{code}") if p_res.get(c, {}).get("output")]
        reason = None
        if (tg[code].get("corp_code") or "") != (p_tg.get(code, {}).get("corp_code") or ""):
            reason = "회사 다름(고유번호)"
        elif e["no_text"] or pe["no_text"]:
            reason = "본문 없음"
        elif not pr:
            reason = "작년 판별 없음"
        elif any(r["custom_id"].startswith("f_") for r in pr) or pe["weak"] or e["weak"]:
            a, b = full_text(e["src"]), full_text(pe["src"])
            reason = None if a is not None and b is not None and norm(a) == norm(b) else \
                ("작년 전문 없음" if b is None else "전문 다름")
        elif norm(e["excerpt"]) != norm(pe["excerpt"]):
            reason = "발췌 다름"
        if reason:
            why[reason] += 1
            rep["changed"].append({"stock_code": code, "corp_name": e["corp_name"], "why": reason})
            if code in p_rv:
                rep["review_dropped"].append({"stock_code": code, "corp_name": e["corp_name"], "why": reason,
                                              "prev_review": p_rv[code]})
            continue
        frm = {"as_of": prev, "rcept_no": p_tg.get(code, {}).get("rcept_no"),
               "charter_att_date": p_tg.get(code, {}).get("charter_att_date"), "src": pe["src"]}
        for r in pr:
            recs.append({**r, "runner": "carried", "carried_from": frm, "batch_id": f"carried:{prev}", "at": now_iso()})
        rep["carried"].append(code)
        if code in p_rv and code not in cur_rv:
            cur_rv[code] = {**p_rv[code], "carried_from": prev}
            rep["review_carried"].append(code)
    rep["counts"] = {"올해": len(ex), "이어받음": len(rep["carried"]), "새로 판별": len(rep["changed"]),
                     "작년에 없던 회사": len(rep["new"]), "올해 빠진 회사": len(rep["gone"]),
                     "이미 결과 있음": len(rep["has_result"]), "재검토 이어받음": len(rep["review_carried"]),
                     "재검토 버림(새로 판별)": len(rep["review_dropped"]), "새로 판별 까닭": dict(why)}
    print(json.dumps(rep["counts"], ensure_ascii=False, indent=1))
    for d in rep["review_dropped"]:
        print(f"  재검토 다시 볼 것: {d['stock_code']} {d['corp_name']} ({d['why']}) — 작년 {d['prev_review'].get('tag')}: "
              f"{(d['prev_review'].get('why') or '')[:80]}")
    if not apply:
        print("(--apply 를 주면 결과 파일 · 재검토 파일 · 보고를 쓴다)")
        return
    with P["results"].open("a", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if rep["review_carried"]:
        write_json(P["review"], cur_rv)
    write_json(INTERIM / sfx_name("s09n_carry.json", sfx), rep)
    print(f"결과 {len(recs)}줄 → {P['results'].name} · 보고 → {sfx_name('s09n_carry.json', sfx)}")


# ── carry-agm ──────────────────────────────────────────────────────────────
# 주총 안건 판별(s09d 제출 뒤 · s09i 제출 전 90일 · s09j 2024년부터)도 같은 공고면 다시 판별하지 않는다(사용자 지시 2026-12-13
# "접수번호가 같으면 건너뛰자"). 기준일을 1년 옮기면 s09i 는 대부분 새 공고지만 s09j(2년 창)는 작년과 거의 겹치고, 강의 예행처럼
# 한 달만 옮기면 셋 다 거의 같다. 이어받는 조건 셋: ① 그 회사의 정관 판별을 carry 가 이어받았다(발췌가 작년 글자와 같다)
# ② 걸린 공고 접수번호들이 같다 ③ 첨부 정관 태그(base_tag)가 같다. 공고가 하나라도 더 걸리거나 빠지면 새로 판별한다.
AGM_STEPS = [("s09d", "a_", "s09d_after_agm.jsonl", "s09d_agent.json"),
             ("s09i", "b_", "s09i_pre_agm.jsonl", "s09i_agent.json"),
             ("s09j", "j_", "s09j_early_agm.jsonl", "s09j_agent.json")]


def cmd_carry_agm(prev: str, sfx: str, apply: bool) -> None:
    carried = carried_codes(sfx)
    if carried is None:
        raise SystemExit("먼저 carry --apply 를 돌린다(정관 발췌가 같은 회사만 안건 판별을 이어받는다)")
    pdir = PREV / prev / "data" / "interim"
    total = 0
    for step, pre, res_name, agent_name in AGM_STEPS:
        res_f, man_f = X.interim_of(sfx, res_name), X.interim_of(sfx, agent_name).with_suffix("") / "packets.json"
        p_res = {cid: r for cid, r in last_by_cid(pdir / res_f.name).items() if r.get("output")}
        if not man_f.exists():
            if p_res:
                print(f"{step}: 올해 pack 이 없다 — 먼저 {step} pack")
            continue
        cur = last_by_cid(res_f)
        items = [it for pk in read_json(man_f)["packets"].values() for it in pk]
        recs, why = [], Counter()
        for it in items:
            code = it["code"]
            pr = p_res.get(pre + code)
            if cur.get(pre + code, {}).get("output"):
                why["이미 결과 있음"] += 1
            elif code not in carried:
                why["정관 발췌가 다름 · 새 회사"] += 1
            elif not pr:
                why["작년 판별 없음"] += 1
            elif sorted(pr.get("rcept_nos") or []) != sorted(it["rcept_nos"]):
                why["걸린 공고가 다름"] += 1
            elif pr.get("base_tag") != it.get("base_tag"):
                why["첨부 정관 태그가 다름"] += 1
            else:
                recs.append({**pr, "rcept_nos": it["rcept_nos"], "runner": "carried", "batch_id": f"carried:{prev}",
                             "carried_from": {"as_of": prev, "runner": pr.get("runner"), "at": pr.get("at")}, "at": now_iso()})
        print(f"{step}: 올해 pack {len(items)}사 → 이어받음 {len(recs)} · 새로 판별 {len(items) - len(recs)} {dict(why)}")
        total += len(recs)
        if apply and recs:
            with res_f.open("a", encoding="utf-8") as f:
                for r in recs:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"합계 이어받음 {total}" + ("" if apply else " (--apply 를 주면 결과 파일에 넣는다)")
          + (" → 각 단계 pack 을 다시 돌리면 남은 회사만 묶는다" if apply and total else ""))


def carried_codes(sfx: str) -> set[str] | None:
    """carry 보고가 있으면 이어받은 종목코드 — 없으면 None (이어받기를 하지 않은 해)."""
    f = INTERIM / sfx_name("s09n_carry.json", sfx)
    return set(read_json(f)["carried"]) if f.exists() else None


# ── compare ────────────────────────────────────────────────────────────────
KEEP = ["stock_code", "corp_name", "market", "tag_current", "basis_kind", "charter_att_date", "rcept_no",
        "basis_notice_rcept_no", "basis_agm_date"]


def rows_of(base: Path) -> dict[str, dict]:
    out = {}
    for sfx in SFXS:
        f = base / sfx_name("charter_dividend_record_date.json", sfx)
        for r in (read_json(f) if f.exists() else []):
            out.setdefault(r["stock_code"], {**{k: r.get(k) for k in KEEP}, "table": sfx or "kospi"})
    return out


def cmd_compare(prev: str) -> None:
    before = rows_of(PREV / prev / "data" / "final")
    after = rows_of(FINAL)
    same: dict[str, bool] = {}
    for sfx in SFXS:
        f = INTERIM / sfx_name("s09n_carry.json", sfx)
        if f.exists():
            rp = read_json(f)
            same.update({c: True for c in rp["carried"]})
            same.update({d["stock_code"]: False for d in rp["changed"]})
    out = []
    for code in sorted(set(before) | set(after)):
        b, a = before.get(code), after.get(code)
        row = {"stock_code": code, "corp_name": (a or b)["corp_name"],
               "market_before": (b or {}).get("market"), "market_after": (a or {}).get("market"),
               "tag_before": (b or {}).get("tag_current"), "tag_after": (a or {}).get("tag_current"),
               "basis_before": (b or {}).get("basis_kind"), "basis_after": (a or {}).get("basis_kind"),
               "charter_before": (b or {}).get("charter_att_date"), "charter_after": (a or {}).get("charter_att_date"),
               "rcept_no_before": (b or {}).get("rcept_no"), "rcept_no_after": (a or {}).get("rcept_no"),
               "notice_after": (a or {}).get("basis_notice_rcept_no"), "agm_date_after": (a or {}).get("basis_agm_date"),
               "charter_same": same.get(code)}
        if b is None:
            row["change"], row["reason"] = "새로 들어옴", f"작년 표에 없음 (올해 근거 {row['basis_after']})"
        elif a is None:
            row["change"], row["reason"] = "빠짐", "올해 표에 없음 — 상장폐지 · 이전상장 등은 KIND 목록으로 확인"
        elif row["tag_before"] == row["tag_after"]:
            row["change"] = "같음"
            row["reason"] = "" if row["basis_before"] == row["basis_after"] else f"근거 {row['basis_before']} → {row['basis_after']}"
        else:
            row["change"] = "바뀜"
            if row["charter_same"] is True:
                row["reason"] = f"첨부 정관 기준일 조항은 작년과 같음 — 근거 {row['basis_before']} → {row['basis_after']}"
            elif row["charter_same"] is False and row["basis_after"] == "사업보고서":
                row["reason"] = "첨부 정관의 결산배당 기준일 조항이 바뀜 (그사이 주총 개정)"
            elif row["charter_same"] is False:
                row["reason"] = f"첨부 정관이 바뀜 · 올해 근거 {row['basis_after']}"
            else:
                row["reason"] = f"근거 {row['basis_before']} → {row['basis_after']}"
        out.append(row)
    write_json(FINAL / "dividend_yoy.json", out)
    with (FINAL / "dividend_yoy.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f"작년 {prev} {len(before):,}사 · 올해 {AS_OF} {len(after):,}사 → data/final/dividend_yoy.json · .csv")
    print(" ", dict(Counter(r["change"] for r in out)))
    for k, n in Counter(f"{r['tag_before']} → {r['tag_after']}" for r in out if r["change"] == "바뀜").most_common():
        print(f"  {k}: {n}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["archive", "reset", "carry", "carry-agm", "compare"])
    ap.add_argument("--label", default=AS_OF.isoformat(), help="archive · reset: 보관 폴더 이름 (기본: 지금 기준일)")
    ap.add_argument("--prev", help="carry · compare: 작년 보관 폴더 이름 (예: 2026-11-16)")
    ap.add_argument("--sfx", default="", choices=SFXS)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.cmd in ("carry", "carry-agm", "compare") and not a.prev:
        raise SystemExit("--prev 를 주세요")
    if a.cmd in ("carry", "carry-agm", "compare") and a.prev == AS_OF.isoformat():
        print(f"주의: --prev 가 지금 기준일({AS_OF})과 같습니다 — 시험으로만 쓴다")
    {"archive": lambda: cmd_archive(a.label, a.force), "reset": lambda: cmd_reset(a.label, a.yes),
     "carry": lambda: cmd_carry(a.prev, a.sfx, a.apply), "carry-agm": lambda: cmd_carry_agm(a.prev, a.sfx, a.apply),
     "compare": lambda: cmd_compare(a.prev)}[a.cmd]()


if __name__ == "__main__":
    main()
