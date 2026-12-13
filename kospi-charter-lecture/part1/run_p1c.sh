#!/bin/bash
# 1부 — 판별 서브에이전트 뒤 ~ 끝
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(dirname "$HERE")"
cd "$REPO/work/part1/kospi-charter" || exit 1
unset KC_AS_OF
L="$REPO/run_logs/part1"; mkdir -p "$L"
run(){ n=$1; shift; s=$(date +%s); python -X utf8 "$@" > "$L"/p1_$n.log 2>&1; rc=$?; echo "$n rc=$rc $(( $(date +%s)-s ))s :: $*"; tail -2 "$L"/p1_$n.log | sed 's/^/     /'; [ $rc -ne 0 ] && exit $rc; true; }
run 26_s09b_ingest scripts/s09b_dividend_tag_llm.py ingest
run 27_s09b_ingest_absent scripts/s09b_dividend_tag_llm.py ingest --sfx absent
run 28_s09f_ingest scripts/s09f_prev_charter.py ingest
run 29_s09c scripts/s09c_dividend_build.py
run 30_s09c_absent scripts/s09c_dividend_build.py --sfx absent
run 31_s08 scripts/s08_site.py
run 31_s10 scripts/s10_dividend_site.py
python -X utf8 "$REPO/lecture/check_set.py" --root . | tee "$L"/p1_32_check.log
