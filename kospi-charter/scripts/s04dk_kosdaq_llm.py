"""s04dk 코스닥 스캔 쪽 전사 — s04d_charter_llm_ocr.py 를 그대로, 위치만 코스닥

  · 대상·프롬프트·이미지 크기는 s04d 와 같다 (01 R5-9)
  · 요청 ID 는 시장마다 따로 매겨진다 → 코스닥 결과·배치 기록·보낸 JPEG·서브에이전트 폴더는
    data/raw/llm_ocr_kosdaq/ · data/interim/kosdaq/s04d_*.json · data/interim/kosdaq/s04d_agent/ 에 따로 둔다
    (코스피 results.jsonl 과 섞이지 않게)
  · 2026-11-17 부터 Claude API 를 쓰지 않는다 — pack → 서브에이전트 → ingest (API 명령은 --allow-api 를 줘야 돈다)

사용법 (s04d 와 같다)
  python -X utf8 scripts/s04dk_kosdaq_llm.py pack | ingest | organize
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _kosdaq import KQ_CHARTER, KQ_INTERIM, KQ_LLM, patch  # noqa: E402
import s04d_charter_llm_ocr as s4d  # noqa: E402

patch(s4d, CHARTER=KQ_CHARTER, INTERIM=KQ_INTERIM, LLM=KQ_LLM,
      PAGES_F=KQ_INTERIM / "s04d_pages.json", BATCHES_F=KQ_INTERIM / "s04d_batches.json",
      RESULTS_F=KQ_LLM / "results.jsonl", INDEX_F=KQ_INTERIM / "s04d_llm.json", AGENT_DIR=KQ_INTERIM / "s04d_agent")

if __name__ == "__main__":
    s4d.main()
