#!/bin/bash
# 2부 다시 돌리기 — 기준일 2026-12-12, 코스피만. 안건 · s09f 판별 뒤 ~ 끝
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(dirname "$HERE")"
cd "$REPO/work/part2/kospi-charter" || exit 1
export KC_AS_OF=2026-12-12
L="$REPO/run_logs/part2"; mkdir -p "$L"
run(){ n=$1; shift; s=$(date +%s); python -X utf8 "$@" > "$L"/p2_$n.log 2>&1; rc=$?; echo "$n rc=$rc $(( $(date +%s)-s ))s :: $*"; tail -3 "$L"/p2_$n.log | sed 's/^/     /'; [ $rc -ne 0 ] && exit $rc; true; }
run 18_s09d_ingest scripts/s09d_dividend_after_agm.py --ingest
run 18_s09i_ingest scripts/s09i_pre_agm.py ingest
run 18_s09j_ingest scripts/s09j_early_agm.py ingest
run 19_s09f_ingest scripts/s09f_prev_charter.py ingest
run 20_s09e scripts/s09e_agm_result_kind.py
run 21_s09c scripts/s09c_dividend_build.py
run 21_s09c_absent scripts/s09c_dividend_build.py --sfx absent
run 21_s09g scripts/s09g_dividend_evidence.py
run 21_s08 scripts/s08_site.py
run 21_s10 scripts/s10_dividend_site.py
run 22_compare scripts/s09n_carry_over.py compare --prev 2026-11-16
echo DONE
