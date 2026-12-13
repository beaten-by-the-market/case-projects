#!/bin/bash
# 2부 다시 돌리기 — 기준일 2026-12-12, 코스피만. s09b 판별 뒤 ~ 안건 · s09f 서브에이전트 앞
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(dirname "$HERE")"
cd "$REPO/work/part2/kospi-charter" || exit 1
export KC_AS_OF=2026-12-12
L="$REPO/run_logs/part2"; mkdir -p "$L"
run(){ n=$1; shift; s=$(date +%s); python -X utf8 "$@" > "$L"/p2_$n.log 2>&1; rc=$?; echo "$n rc=$rc $(( $(date +%s)-s ))s :: $*"; tail -3 "$L"/p2_$n.log | sed 's/^/     /'; [ $rc -ne 0 ] && exit $rc; true; }
run 14_s09b_ingest scripts/s09b_dividend_tag_llm.py ingest
run 15_s09d_pack scripts/s09d_dividend_after_agm.py --pack
run 15_s09i_pack scripts/s09i_pre_agm.py pack
run 15_s09j_pack scripts/s09j_early_agm.py pack
run 16_carry_agm scripts/s09n_carry_over.py carry-agm --prev 2026-11-16 --apply
run 16_s09d_pack2 scripts/s09d_dividend_after_agm.py --pack
run 16_s09i_pack2 scripts/s09i_pre_agm.py pack
run 16_s09j_pack2 scripts/s09j_early_agm.py pack
run 17_s09f_fetch scripts/s09f_prev_charter.py fetch
run 17_s09f_pack scripts/s09f_prev_charter.py pack
echo DONE
