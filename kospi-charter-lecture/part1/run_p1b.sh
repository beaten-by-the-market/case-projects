#!/bin/bash
# 1부 — 전사 서브에이전트 뒤 ~ 판별 서브에이전트 앞
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(dirname "$HERE")"
cd "$REPO/work/part1/kospi-charter" || exit 1
unset KC_AS_OF
L="$REPO/run_logs/part1"; mkdir -p "$L"
run(){ n=$1; shift; s=$(date +%s); python -X utf8 "$@" > "$L"/p1_$n.log 2>&1; rc=$?; echo "$n rc=$rc $(( $(date +%s)-s ))s :: $*"; tail -2 "$L"/p1_$n.log | sed 's/^/     /'; [ $rc -ne 0 ] && exit $rc; true; }
run 16_s04d_ingest scripts/s04d_charter_llm_ocr.py ingest
run 17_s04e_ingest scripts/s04e_absent_charter.py llm ingest
run 18_s04e_agm scripts/s04e_absent_charter.py agm
run 19_s07 scripts/s07_build.py
run 20_s07e scripts/s07e_absent_build.py
run 21_s09a scripts/s09a_dividend_excerpt.py
run 22_s09a_absent scripts/s09a_dividend_excerpt.py --sfx absent --src data/final/absent_charter.json
run 23_s09b_pack scripts/s09b_dividend_tag_llm.py pack
run 24_s09b_pack_absent scripts/s09b_dividend_tag_llm.py pack --sfx absent --exclude-ocr
run 25_s09f_pack scripts/s09f_prev_charter.py pack --codes 272550
echo DONE
