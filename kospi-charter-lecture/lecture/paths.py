"""강의 폴더 안의 자리 — 어느 PC 에서 받아도 이 폴더(kospi-charter-lecture)를 기준으로 찾는다.

    kospi-charter-lecture/
      lecture/                 강의 자료 (이 파일)
      part1/ · part2/          단계를 묶은 실행 스크립트
      run_logs/part1 · part2   실행 기록
      work/part1/kospi-charter 1부 강의 사본 (git 에 넣지 않는다 — README '다른 PC 에서 준비하기')
      work/part2/kospi-charter 2부 강의 사본 (〃)
"""
from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORK = REPO / "work"
P1 = WORK / "part1" / "kospi-charter"
P2 = WORK / "part2" / "kospi-charter"
LOGS = REPO / "run_logs"


def source_root() -> Path:
    """읽기만 하는 원본 세트 — 환경변수 KC_SOURCE 가 있으면 그 폴더, 없으면 1부 사본."""
    return Path(os.environ["KC_SOURCE"]).resolve() if os.environ.get("KC_SOURCE") else P1


def in_work(p: Path) -> bool:
    """강의 사본(work/ 아래)인가 — 지우는 스크립트는 여기 밖에서는 돌지 않는다."""
    w = WORK.resolve()
    return w in p.resolve().parents
