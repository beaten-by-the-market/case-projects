#!/bin/bash
# 1부 다시 돌리기 — 서브에이전트 앞까지
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(dirname "$HERE")"
cd "$REPO/work/part1/kospi-charter" || exit 1
unset KC_AS_OF
L="$REPO/run_logs/part1"; mkdir -p "$L"
run(){ n=$1; shift; s=$(date +%s); python -X utf8 "$@" > "$L"/p1_$n.log 2>&1; rc=$?; echo "$n rc=$rc $(( $(date +%s)-s ))s :: $*"; tail -2 "$L"/p1_$n.log | sed 's/^/     /'; [ $rc -ne 0 ] && exit $rc; true; }
run 01_s01 scripts/s01_list.py
run 02_s02 scripts/s02_market.py
run 03_s03 scripts/s03_dart_main.py
run 04_s04 scripts/s04_charter.py
run 05_s04c scripts/s04c_charter_pdf.py
run 06_s04b scripts/s04b_charter_ocr.py
run 07_s04d_pack scripts/s04d_charter_llm_ocr.py pack
run 08_s05 scripts/s05_agm_list.py
run 09_s06 scripts/s06_agm_xml.py
run 10_s09i_fetch scripts/s09i_pre_agm.py fetch
run 11_s09j_fetch scripts/s09j_early_agm.py fetch
run 12_s09f_fetch scripts/s09f_prev_charter.py fetch --codes 272550
run 13_s04e_fetch scripts/s04e_absent_charter.py fetch
run 14_s04e_ocr scripts/s04e_absent_charter.py ocr
run 15_s04e_pack scripts/s04e_absent_charter.py llm pack
echo DONE
