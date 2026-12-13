#!/bin/bash
# 2부 다시 돌리기 — 기준일 2026-12-12, 코스피만. s09b 서브에이전트 앞까지
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(dirname "$HERE")"
cd "$REPO/work/part2/kospi-charter" || exit 1
export KC_AS_OF=2026-12-12
L="$REPO/run_logs/part2"; mkdir -p "$L"
run(){ n=$1; shift; s=$(date +%s); python -X utf8 "$@" > "$L"/p2_$n.log 2>&1; rc=$?; echo "$n rc=$rc $(( $(date +%s)-s ))s :: $*"; tail -3 "$L"/p2_$n.log | sed 's/^/     /'; [ $rc -ne 0 ] && exit $rc; true; }
KC_AS_OF=2026-11-16 run 00_archive scripts/s09n_carry_over.py archive --label 2026-11-16
KC_AS_OF=2026-11-16 run 00_reset scripts/s09n_carry_over.py reset --label 2026-11-16 --yes
# 코스닥 · 사업보고서 없는 회사는 작년 그대로 (코스피만 돌린다)
P=data/prev_year/2026-11-16/data/interim; n=0
for f in $P/*_kosdaq.* $P/*_absent.*; do b=$(basename $f); case $b in s09*) cp -p $f data/interim/$b; n=$((n+1));; esac; done
echo "   코스닥 · absent 중간 파일 되돌림 $n개"
run 01_s01 scripts/s01_list.py
run 02_s02 scripts/s02_market.py
run 03_s03 scripts/s03_dart_main.py
run 04_s04 scripts/s04_charter.py
run 05_s04c scripts/s04c_charter_pdf.py
run 06_s04b scripts/s04b_charter_ocr.py
run 07_s04d_pack scripts/s04d_charter_llm_ocr.py pack
run 08_s05 scripts/s05_agm_list.py
run 09_s06 scripts/s06_agm_xml.py
run 10_s07 scripts/s07_build.py
run 10_s09j_list scripts/s09j_early_agm.py list
run 10_s09i_targets scripts/s09i_pre_agm.py targets
run 10_s09i_fetch scripts/s09i_pre_agm.py fetch
run 10_s09j_targets scripts/s09j_early_agm.py targets
run 10_s09j_fetch scripts/s09j_early_agm.py fetch
run 11_s09a scripts/s09a_dividend_excerpt.py --src data/final/kospi_charter.json
run 12_carry scripts/s09n_carry_over.py carry --prev 2026-11-16 --apply
run 13_s09b_pack scripts/s09b_dividend_tag_llm.py pack
echo DONE
