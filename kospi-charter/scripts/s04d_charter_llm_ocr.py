"""s04d 스캔 정관 → Claude Opus 5.5 가 직접 읽어 옮기기 (Message Batches API, 일괄)

왜: s04b 의 Windows 내장 OCR 은 선명한 장은 약 99% 맞지만 작은 스캔은 80~93% 로 틀린다
    (ㅊ→ㅈ, 'ㅐ'→'0H', 동그라미 숫자 빠짐 …). 사용자 지시(2026-11-16): Opus 로 전부 다시 읽는다.
    Windows OCR 결과(charter_ocr.txt)는 그대로 두고, Opus 결과를 따로 charter_llm.txt 로 남긴다.

대상 (쪽 하나 = 요청 하나)
  · 스캔 이미지 정관(content_type image·mixed)의 이미지 전부 — meta.json images[] 중 받은 것 (DART 미서비스 1장 제외)
  · PDF 정관에서 글자층이 없어 글자 인식한 쪽 — charter_pdf.txt 의 '[쪽 N · OCR]' (s04c 가 그린 PNG, 없으면 다시 그림)

요청
  · 모델 claude-opus-5-5, Message Batches API(값 50%), effort low(전사는 깊은 추론이 필요 없다), max_tokens 8000
  · 이미지: 회색조 → 긴 변 2,576px·3.6MP 이하로 줄임(Opus 가 줄이지 않고 그대로 읽는 최대 크기) → JPEG 품질 85
    (data/raw/llm_ocr/img/{custom_id}.jpg 에 보낸 그대로 저장)
  · 배치 하나 180MB 이하로 나눠 보낸다(한도 256MB)
  · 프롬프트는 PROMPT — 보이는 글자만 그대로, 고치지·요약하지 않음, 표는 ' | ', 못 읽으면 [?]

정리 (문서 폴더)
  charter_llm.txt  이미지 정관: charter.txt 틀 그대로, 이미지 자리 줄 아래에 그 쪽의 Opus 전사
                   PDF 정관: charter_pdf.txt 틀 그대로, '[쪽 N · OCR]' 쪽만 Opus 전사로 바꾸고 '[쪽 N · Opus]' 로 표시
  llm_ocr.json     모델·배치 ID·쪽별 {file, sha256, input/output 토큰, stop_reason, chars}·합계·실패

사용법 — 2026-11-17 부터 Claude API 를 쓰지 않는다(사용자 지시). 세션 안 서브에이전트가 같은 지시문으로 전사한다.
  python -X utf8 scripts/s04d_charter_llm_ocr.py pack          # 결과 없는 쪽 → 이어받기 · JPEG · 묶음(packets.json) · 지시.md
      (서브에이전트: data/interim/s04d_agent/지시.md + 묶음 번호 → out/{id}.txt)
  python -X utf8 scripts/s04d_charter_llm_ocr.py ingest        # out/ → results.jsonl → 문서별 정리(organize)
  python -X utf8 scripts/s04d_charter_llm_ocr.py organize      # results.jsonl → charter_llm.txt 만 다시

  pack 의 요청 ID: 이미 있는 쪽(같은 폴더·파일·쪽, 같은 해시)은 그 ID(p00001 … 또는 a…)를 그대로 쓰고, 새 쪽은
  'a' + md5(폴더|파일|쪽|해시) 12자리 — 폴더 순서로 매기는 p00001 … 은 문서가 더해지면 밀리기 때문이다(s04e 와 같다).
  이어받기: 쪽 해시(이미지 sha256 · PDF 파일 sha256 + 쪽 번호)가 이미 전사한 쪽과 같으면 그 글을 복사한다
  (source = 'carried:{옛 ID}'). 다음 해 사업보고서에 같은 스캔을 다시 붙인 정관은 전사하지 않는다(01 '다음 해 다시 돌리기').

  API 로 돌리던 명령(옛 기록 — --allow-api 를 줘야 돈다)
  python -X utf8 scripts/s04d_charter_llm_ocr.py pilot --n 3 --allow-api   # 동기 호출로 몇 장 시험, 토큰·예상 비용
  python -X utf8 scripts/s04d_charter_llm_ocr.py submit --allow-api        # 결과 없는 쪽 전부 배치로 보냄
  python -X utf8 scripts/s04d_charter_llm_ocr.py status | collect --allow-api
  키: .env 의 ANTHROPIC_API_KEY (git 제외)
"""
import argparse
import base64
import hashlib
import io
import json
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _common import CHARTER, INTERIM, RAW, ROOT, load_env, now_iso, read_json, write_json  # noqa: E402

MODEL = "claude-opus-5-5"
EFFORT = "low"
MAX_TOKENS = 8000
LONG_EDGE, MAX_PIX = 2576, 3_600_000          # Opus 고해상도 한도(2,576px · 3.75MP) 안쪽
JPEG_Q = 85
BATCH_BYTES = 180_000_000
PRICE_IN, PRICE_OUT = 4.0 / 1e6, 20.0 / 1e6   # 일반 호출 $/토큰. 배치는 절반
LLM = RAW / "llm_ocr"
PAGES_F = INTERIM / "s04d_pages.json"
BATCHES_F = INTERIM / "s04d_batches.json"
RESULTS_F = LLM / "results.jsonl"            # custom_id 별 마지막 결과 (덧붙여 쓰고 읽을 때 마지막 것을 씀)
INDEX_F = INTERIM / "s04d_llm.json"
AGENT_DIR = INTERIM / "s04d_agent"           # pack → 서브에이전트 → ingest (gitignore)
PER_PACKET = 40                              # 묶음 하나의 쪽 수 (서브에이전트 하나가 맡는 양)

SYSTEM = "너는 문서 전사기다. 이미지에 보이는 글자를 그대로 옮겨 적고, 그 밖의 말은 하지 않는다."
PROMPT = """이 이미지는 한국 상장회사 정관(Articles of Incorporation)의 한 쪽을 스캔한 것이다. 보이는 글자를 빠짐없이 그대로 옮겨 적어라.
- 원문의 순서와 줄바꿈을 따른다(위에서 아래, 왼쪽에서 오른쪽). 문단 안에서 자동으로 줄이 바뀐 곳은 이어 써도 된다.
- 고치거나 요약하거나 설명을 붙이지 않는다. 맞춤법·띄어쓰기·숫자도 원문 그대로 쓴다.
- ①②③ 같은 원문자, 「」, ·, ※, 괄호 등 기호도 그대로 쓴다.
- 표는 행마다 한 줄로, 칸 사이를 ' | ' 로 잇는다.
- 쪽 번호·머리말·꼬리말·도장 안의 글자도 보이는 대로 쓴다. 로고·그림은 건너뛴다.
- 읽을 수 없는 글자는 [?] 로 쓴다. 글자가 없는 쪽이면 [빈 쪽] 한 줄만 쓴다.
- 전사한 본문만 출력한다."""
_MARK = re.compile(r"^\[이미지 [^\n]*?\] → (img/\S+?)\s*$")
_PDF_HEAD = re.compile(r"^\[PDF (\d{3}): .*\] → (pdf/\S+)\s*$")
_PDF_PAGE = re.compile(r"^\[쪽 (\d+)( · OCR)?\]\s*$")


def client():
    import anthropic
    key = load_env().get("ANTHROPIC_API_KEY")
    if not key:
        raise SystemExit("ANTHROPIC_API_KEY 가 .env 에 없습니다")
    return anthropic.Anthropic(api_key=key, max_retries=4)


# ── 대상 쪽 목록 ─────────────────────────────────────────────────────────────
def pdf_ocr_pages(d: Path) -> list[tuple[str, int]]:
    f = d / "charter_pdf.txt"
    if not f.exists():
        return []
    cur, out = None, []
    for line in f.read_text(encoding="utf-8").splitlines():
        m = _PDF_HEAD.match(line)
        if m:
            cur = m.group(2)
            continue
        m = _PDF_PAGE.match(line)
        if m and m.group(2) and cur:
            out.append((cur, int(m.group(1))))
    return out


def build_pages() -> dict:
    """custom_id → 쪽. 정관 폴더·파일 순서로 번호를 매긴다(다시 만들어도 같은 번호)."""
    items = []
    for mf in sorted(CHARTER.glob("*/*/meta.json")):
        d, m = mf.parent, read_json(mf)
        folder = d.relative_to(ROOT).as_posix()
        if m.get("content_type") in ("image", "mixed"):
            for im in m.get("images", []):
                if "error" not in im and (d / im["file"]).exists():
                    items.append({"folder": folder, "kind": "img", "file": im["file"], "sha256": im.get("sha256")})
        for pdf, n in pdf_ocr_pages(d):
            items.append({"folder": folder, "kind": "pdf", "file": pdf, "page": n})
    return {f"p{i:05d}": it for i, it in enumerate(items, 1)}


def source_image(it: dict):
    from PIL import Image
    d = ROOT / it["folder"]
    if it["kind"] == "img":
        return Image.open(d / it["file"])
    png = RAW / "pdf_pages" / Path(it["folder"]).name / f"{Path(it['file']).stem}_p{it['page']:03d}.png"
    if not png.exists():
        import fitz
        with fitz.open(d / it["file"]) as doc:
            page = doc[it["page"] - 1]
            z = 3000 / max(page.rect.width, page.rect.height)
            png.parent.mkdir(parents=True, exist_ok=True)
            page.get_pixmap(matrix=fitz.Matrix(z, z), colorspace=fitz.csGRAY).save(png)
    return Image.open(png)


def prepared_jpeg(cid: str, it: dict) -> bytes:
    """보낼 JPEG (회색조, 긴 변 2,576·3.6MP 이하). 한 번 만들면 data/raw/llm_ocr/img 에서 읽는다."""
    f = LLM / "img" / f"{cid}.jpg"
    if f.exists():
        return f.read_bytes()
    from PIL import Image, ImageOps
    with source_image(it) as im:
        g = ImageOps.grayscale(im)
    s = min(1.0, LONG_EDGE / max(g.size), math.sqrt(MAX_PIX / (g.width * g.height)))
    if s < 0.999:
        g = g.resize((max(1, int(g.width * s)), max(1, int(g.height * s))), Image.LANCZOS)
    buf = io.BytesIO()
    g.save(buf, "JPEG", quality=JPEG_Q, optimize=True)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(buf.getvalue())
    return buf.getvalue()


def params(cid: str, it: dict) -> dict:
    b64 = base64.standard_b64encode(prepared_jpeg(cid, it)).decode("ascii")
    return {"model": MODEL, "max_tokens": MAX_TOKENS, "system": SYSTEM,
            "output_config": {"effort": EFFORT},
            "messages": [{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}},
                {"type": "text", "text": PROMPT}]}]}


# ── 결과 저장 ───────────────────────────────────────────────────────────────
def load_results() -> dict:
    out = {}
    if RESULTS_F.exists():
        for line in RESULTS_F.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["custom_id"]] = r
    return out


def append_result(rec: dict):
    RESULTS_F.parent.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_F, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def message_record(cid: str, msg, source: str) -> dict:
    text = "".join(b.text for b in msg.content if b.type == "text").strip()
    u = msg.usage
    return {"custom_id": cid, "ok": msg.stop_reason in ("end_turn", "stop_sequence") and bool(text),
            "text": text, "stop_reason": msg.stop_reason, "input_tokens": u.input_tokens,
            "output_tokens": u.output_tokens, "source": source, "at": now_iso()}


# ── 명령 ────────────────────────────────────────────────────────────────────
def cmd_pilot(n: int, ids: list[str]):
    pages = build_pages()
    write_json(PAGES_F, pages)
    if not ids:                                   # 작은 스캔·큰 스캔·PDF 쪽을 골고루
        def h(cid):
            it = pages[cid]
            return 0 if it["kind"] == "pdf" else 1
        pool = sorted(pages, key=lambda c: (h(c), c))
        step = max(1, len(pool) // n)
        ids = pool[::step][:n]
    c = client()
    tin = tout = 0
    for cid in ids:
        t = time.time()
        msg = c.messages.create(**params(cid, pages[cid]))
        rec = message_record(cid, msg, "pilot")
        append_result(rec)
        tin += rec["input_tokens"]
        tout += rec["output_tokens"]
        it = pages[cid]
        print(f"== {cid} {it['folder']} {it['file']}{' p' + str(it['page']) if it['kind'] == 'pdf' else ''} "
              f"· in {rec['input_tokens']} · out {rec['output_tokens']} · {rec['stop_reason']} · {time.time() - t:.1f}s")
        print(rec["text"][:600] + ("\n…" if len(rec["text"]) > 600 else ""))
    k = len(ids)
    est = len(pages) * (tin / k * PRICE_IN + tout / k * PRICE_OUT) * 0.5
    print(f"\n시험 {k}장 · 장당 입력 {tin / k:,.0f} · 출력 {tout / k:,.0f} 토큰"
          f"\n전체 {len(pages):,}장 배치 예상 비용 약 ${est:,.0f} (일반 호출이면 약 ${est * 2:,.0f})")


def cmd_submit():
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    pages = build_pages()
    write_json(PAGES_F, pages)
    done = {k for k, r in load_results().items() if r.get("ok")}
    batches = read_json(BATCHES_F) if BATCHES_F.exists() else []
    pending = {cid for b in batches if b.get("status") != "collected" for cid in b["cids"]}
    todo = [cid for cid in pages if cid not in done and cid not in pending]
    print(f"쪽 {len(pages):,} · 끝남 {len(done):,} · 진행 중 배치 {len(pending):,} · 보낼 것 {len(todo):,}", flush=True)
    c = client()
    chunk, size = [], 0

    def send(chunk):
        reqs = [Request(custom_id=cid, params=MessageCreateParamsNonStreaming(**p)) for cid, p in chunk]
        b = c.messages.batches.create(requests=reqs)
        batches.append({"id": b.id, "created_at": now_iso(), "n": len(chunk), "cids": [cid for cid, _ in chunk],
                        "status": b.processing_status})
        write_json(BATCHES_F, batches)
        print(f"  배치 {b.id} · {len(chunk)}건 · {size / 1e6:.0f}MB", flush=True)

    for i, cid in enumerate(todo, 1):
        p = params(cid, pages[cid])
        sz = len(p["messages"][0]["content"][0]["source"]["data"]) + 4000
        if chunk and size + sz > BATCH_BYTES:
            send(chunk)
            chunk, size = [], 0
        chunk.append((cid, p))
        size += sz
        if i % 500 == 0:
            print(f"  준비 {i}/{len(todo)}", flush=True)
    if chunk:
        send(chunk)
    print(f"배치 {sum(1 for b in batches if b.get('status') != 'collected')}개 진행 중")


def cmd_status():
    batches = read_json(BATCHES_F) if BATCHES_F.exists() else []
    c = client()
    for b in batches:
        if b.get("status") == "collected":
            continue
        r = c.messages.batches.retrieve(b["id"])
        rc = r.request_counts
        b["status"] = r.processing_status if b.get("status") != "collected" else b["status"]
        print(f"{b['id']} · {r.processing_status} · 처리 중 {rc.processing} · 성공 {rc.succeeded} · 오류 {rc.errored} · "
              f"만료 {rc.expired} · 취소 {rc.canceled}")
    write_json(BATCHES_F, batches)


def cmd_collect():
    batches = read_json(BATCHES_F) if BATCHES_F.exists() else []
    c = client()
    got = 0
    for b in batches:
        if b.get("status") == "collected":
            continue
        r = c.messages.batches.retrieve(b["id"])
        if r.processing_status != "ended":
            print(f"{b['id']} 아직 {r.processing_status}")
            continue
        for res in c.messages.batches.results(b["id"]):
            t = res.result.type
            if t == "succeeded":
                rec = message_record(res.custom_id, res.result.message, b["id"])
            else:
                err = getattr(res.result, "error", None)
                rec = {"custom_id": res.custom_id, "ok": False, "text": "", "stop_reason": t,
                       "error": str(getattr(err, "error", err))[:300] if err else t, "source": b["id"], "at": now_iso()}
            append_result(rec)
            got += 1
        b["status"] = "collected"
        b["collected_at"] = now_iso()
        write_json(BATCHES_F, batches)
        print(f"{b['id']} 결과 받음", flush=True)
    print(f"이번에 받은 결과 {got:,}건")
    organize()


def organize():
    """결과 → 문서별 charter_llm.txt · llm_ocr.json · 색인."""
    pages = read_json(PAGES_F) if PAGES_F.exists() else build_pages()
    res = load_results()
    by_doc = {}
    for cid, it in pages.items():
        by_doc.setdefault(it["folder"], []).append((cid, it))
    index = {}
    for folder, items in sorted(by_doc.items()):
        d = ROOT / folder
        if not (d / "meta.json").exists():           # pack 은 지운 문서의 쪽도 이어받기 색인으로 남긴다 — 정리는 건너뛴다
            continue
        recs = {cid: res.get(cid) for cid, _ in items}
        if not any(r and r.get("ok") for r in recs.values()):
            continue
        img_text = {it["file"]: (cid, recs[cid]) for cid, it in items if it["kind"] == "img"}
        pdf_text = {(it["file"], it["page"]): (cid, recs[cid]) for cid, it in items if it["kind"] == "pdf"}

        def body(rec):
            if rec and rec.get("ok"):
                return rec["text"].splitlines()
            return [f"[Opus 실패: {rec.get('error') or rec.get('stop_reason') if rec else '아직 결과 없음'}]"]

        out, used = [], set()
        if pdf_text:                                   # PDF 정관
            cur, skip = None, False
            for line in (d / "charter_pdf.txt").read_text(encoding="utf-8").splitlines():
                m = _PDF_HEAD.match(line)
                if m:
                    cur, skip = m.group(2), False
                    out.append(line)
                    continue
                m = _PDF_PAGE.match(line)
                if m:
                    key = (cur, int(m.group(1)))
                    if m.group(2) and key in pdf_text:
                        out.append(f"[쪽 {m.group(1)} · Opus]")
                        out += body(pdf_text[key][1])
                        used.add(key)
                        skip = True
                    else:
                        out.append(line)
                        skip = False
                    continue
                if not skip:
                    out.append(line)
        else:                                          # 이미지 정관
            for line in (d / "charter.txt").read_text(encoding="utf-8").splitlines():
                out.append(line)
                m = _MARK.match(line)
                if m and m.group(1) in img_text and m.group(1) not in used:
                    out += body(img_text[m.group(1)][1])
                    used.add(m.group(1))
            for f, (cid, rec) in img_text.items():
                if f not in used:
                    out.append(f"[이미지 {Path(f).stem}: charter.txt 에 표시 줄 없음] → {f}")
                    out += body(rec)
        text = "\n".join(out).rstrip() + "\n"
        (d / "charter_llm.txt").write_text(text, encoding="utf-8")
        page_recs = []
        for cid, it in items:
            r = recs[cid] or {}
            page_recs.append({"custom_id": cid, "file": it["file"], "page": it.get("page"), "sha256": it.get("sha256"),
                              "ok": bool(r.get("ok")), "stop_reason": r.get("stop_reason"),
                              "input_tokens": r.get("input_tokens"), "output_tokens": r.get("output_tokens"),
                              "chars": len(re.sub(r"\s", "", r.get("text") or "")), "batch": r.get("source")})
        chars = sum(p["chars"] for p in page_recs)
        errors = [p for p in page_recs if not p["ok"]]
        rec = {"model": MODEL, "effort": EFFORT, "prompt_sha256": hashlib.sha256(
            (SYSTEM + PROMPT).encode()).hexdigest()[:16], "image": {"long_edge": LONG_EDGE, "max_pixels": MAX_PIX,
            "gray": True, "jpeg_quality": JPEG_Q}, "pages": page_recs, "total_chars": chars,
            "n_errors": len(errors), "created_at": now_iso()}
        old = read_json(d / "llm_ocr.json") if (d / "llm_ocr.json").exists() else None
        same = isinstance(old, dict) and {k: v for k, v in old.items() if k != "created_at"} == {
            k: v for k, v in json.loads(json.dumps(rec, ensure_ascii=False)).items() if k != "created_at"}
        if not same:                       # 다시 정리해 결과가 같으면 created_at 만 바뀌는 헛변경을 만들지 않는다
            write_json(d / "llm_ocr.json", rec)
        index[folder] = {"llm_txt": f"{folder}/charter_llm.txt", "pages": len(items), "total_chars": chars,
                         "errors": len(errors)}
    write_json(INDEX_F, index)
    tin = sum((r or {}).get("input_tokens") or 0 for r in res.values())
    tout = sum((r or {}).get("output_tokens") or 0 for r in res.values())
    print(f"정리: 문서 {len(index)}개 · 쪽 {sum(v['pages'] for v in index.values()):,} · "
          f"글자 {sum(v['total_chars'] for v in index.values()):,} · 실패 쪽 {sum(v['errors'] for v in index.values())}"
          f" · 누적 토큰 입력 {tin:,} · 출력 {tout:,}")


# ── API 대신 서브에이전트 (pack → 에이전트 → ingest) ──────────────────────────────────────────────
_FILE_SHA: dict[Path, str] = {}


def page_hash(it: dict) -> str | None:
    """쪽 해시 — 이미지는 받은 파일의 sha256(meta.json 과 같은 값), PDF 쪽은 PDF 파일 sha256 + ':p쪽'. 파일이 없으면 None."""
    if it["kind"] == "img" and it.get("sha256"):
        return it["sha256"]
    f = ROOT / it["folder"] / it["file"]
    if not f.exists():
        return None
    if f not in _FILE_SHA:
        _FILE_SHA[f] = hashlib.sha256(f.read_bytes()).hexdigest()
    return _FILE_SHA[f] + (f":p{it['page']}" if it["kind"] == "pdf" else "")


def stable_cid(it: dict, h: str | None) -> str:
    return "a" + hashlib.md5(f"{it['folder']}|{it['file']}|{it.get('page') or ''}|{h or ''}".encode()).hexdigest()[:12]


AGENT_GUIDE = """# 서브에이전트 지시: 스캔 정관 쪽 전사 (s04d — Claude API 대신)

너는 문서 전사기다. 이미지에 보이는 글자를 그대로 옮겨 적고, 그 밖의 말은 하지 않는다.
Read·Write 도구만 쓴다. 스크립트·셸 명령을 돌리지 않고, 웹을 보지 않으며, 다른 파일을 고치지 않는다.

## 할 일
1. `{packets}` 에서 너를 부른 메시지의 묶음 번호(o001 …)에 든 쪽 목록을 읽는다(그 묶음만).
2. 쪽마다 차례로:
   a. 출력 `{out}/{{id}}.txt` 가 이미 있으면 건너뛴다.
   b. `image` 경로의 그림을 Read 로 연다.
   c. 아래 '전사 지시'대로 옮겨 적는다.
   d. 바로 Write 로 `{out}/{{id}}.txt` 에 전사한 본문만 쓴다(JSON·코드블록 표시 없이, 글 그대로).
      그림을 열 수 없으면 `{out}/{{id}}.err.txt` 에 이유 한 줄을 쓴다.
3. 마지막 답: 쪽마다 한 줄 `{{id}} {{folder 의 마지막 두 단계}} {{file}} {{글자 수}}자`. 그 밖의 말은 쓰지 않는다.

## 전사 지시 (s04d PROMPT 와 같다)
{prompt}
"""


def cmd_pack(per_packet: int = PER_PACKET) -> None:
    """결과 없는 쪽을 서브에이전트 묶음으로 — API 호출 없음. 해시가 같은 쪽은 전사를 이어받는다."""
    built = build_pages()
    pages = read_json(PAGES_F) if PAGES_F.exists() else {}
    for it in pages.values():                         # 옛 항목(PDF 쪽)에 해시 채우기 — 파일이 남아 있을 때만
        if not it.get("hash"):
            h = page_hash(it)
            if h:
                it["hash"] = h
    by_key = {(it["folder"], it["file"], it.get("page"), it.get("hash")): cid for cid, it in pages.items()}
    live = set()
    for it in built.values():
        h = page_hash(it)
        k = (it["folder"], it["file"], it.get("page"), h)
        cid = by_key.get(k)
        if cid is None:
            cid = stable_cid(it, h)
            while cid in pages:                       # 같은 자리 · 다른 해시가 또 생긴 경우
                cid = stable_cid(dict(it, file=it["file"] + "#"), cid)
            pages[cid] = dict(it, hash=h) if h else dict(it)
            by_key[k] = cid
        live.add(cid)
    live_folders = {pages[c]["folder"] for c in live}
    for cid in [c for c, it in pages.items() if c not in live and it["folder"] in live_folders]:
        del pages[cid]                                 # 같은 폴더에서 바뀐 쪽의 옛 항목 (지운 문서의 쪽은 이어받기 색인으로 남긴다)
    write_json(PAGES_F, pages)
    res = load_results()
    done = {c for c, r in res.items() if r.get("ok")}
    have = {}                                          # 해시 → (ID, 결과) — 이미 전사한 쪽
    for cid, it in pages.items():
        if cid in done and it.get("hash"):
            have.setdefault(it["hash"], (cid, res[cid]))
    carried = 0
    for cid in sorted(live - done):
        h = pages[cid].get("hash")
        if h in have:
            old, r = have[h]
            append_result({**r, "custom_id": cid, "source": f"carried:{old}", "at": now_iso()})
            done.add(cid)
            carried += 1
    # 다른 단계가 전사해 둔 문서(s09f 전년도 정관 — charter_llm.txt 는 있는데 이 결과에는 그 문서 쪽이 하나도 없음)는 건너뛴다
    by_folder: dict[str, set] = {}
    for cid in live:
        by_folder.setdefault(pages[cid]["folder"], set()).add(cid)
    elsewhere = {f for f, cs in by_folder.items() if not (cs & done) and (ROOT / f / "charter_llm.txt").exists()}
    if elsewhere:
        print(f"다른 단계가 전사한 문서 {len(elsewhere)}개는 건너뜀: {sorted(elsewhere)[:5]}")
    todo = []
    for cid in sorted((c for c in live - done if pages[c]["folder"] not in elsewhere),
                      key=lambda c: (pages[c]["folder"], pages[c]["file"], pages[c].get("page") or 0)):
        it = pages[cid]
        prepared_jpeg(cid, it)                         # 로컬에서 줄인 JPEG 만 만든다
        todo.append({"id": cid, "image": str((LLM / "img" / f"{cid}.jpg").resolve()).replace("\\", "/"),
                     "folder": it["folder"], "file": it["file"], "page": it.get("page")})
    out = AGENT_DIR / "out"
    out.mkdir(parents=True, exist_ok=True)
    packets = {f"o{i // per_packet + 1:03d}": todo[i:i + per_packet] for i in range(0, len(todo), per_packet)}
    pf = AGENT_DIR / "packets.json"
    write_json(pf, {"built_at": now_iso(), "prompt_sha256": hashlib.sha256((SYSTEM + PROMPT).encode()).hexdigest()[:16],
                    "results_jsonl": RESULTS_F.relative_to(ROOT).as_posix(), "packets": packets})
    posix = lambda p: str(p.resolve()).replace("\\", "/")  # noqa: E731
    (AGENT_DIR / "지시.md").write_text(AGENT_GUIDE.format(packets=posix(pf), out=posix(out), prompt=PROMPT), encoding="utf-8")
    print(f"쪽 {len(live):,} · 끝남 {len(live & done) - carried:,} · 이어받음 {carried:,} · 전사할 쪽 {len(todo):,} "
          f"→ {len(packets)}묶음 · {AGENT_DIR.relative_to(ROOT).as_posix()}")


def cmd_ingest(force: bool = False) -> None:
    """서브에이전트 출력(out/{id}.txt · .err.txt, 옛 형식 .json)을 results.jsonl 에 넣고 문서별로 정리한다."""
    man = read_json(AGENT_DIR / "packets.json")
    if man.get("prompt_sha256") != hashlib.sha256((SYSTEM + PROMPT).encode()).hexdigest()[:16]:
        print("주의: pack 뒤 전사 지시(PROMPT)가 바뀌었습니다")
    res = load_results()
    out = AGENT_DIR / "out"
    n = bad = 0
    missing: dict[str, int] = {}
    for pid, items in man["packets"].items():
        for it in items:
            cid = it["id"]
            if res.get(cid, {}).get("ok") and not force:
                continue
            txt, err, js = out / f"{cid}.txt", out / f"{cid}.err.txt", out / f"{cid}.json"
            base = {"custom_id": cid, "stop_reason": "end_turn", "input_tokens": None, "output_tokens": None,
                    "source": f"agent:{pid}", "runner": "claude-code-subagent", "at": now_iso()}
            if txt.exists():
                text = txt.read_text(encoding="utf-8").strip()
                append_result({**base, "ok": bool(text), "text": text, **({} if text else {"error": "빈 출력"})})
            elif js.exists():
                try:
                    o = json.loads(js.read_text(encoding="utf-8"))
                    append_result({**base, "ok": bool(o.get("ok")) and bool(o.get("text")), "text": o.get("text") or "",
                                   **({"error": o["error"]} if o.get("error") else {})})
                except json.JSONDecodeError as e:
                    print(f"  {pid}:{cid} json {e}")
                    bad += 1
                    continue
            elif err.exists():
                append_result({**base, "ok": False, "text": "", "stop_reason": "agent_error",
                               "error": err.read_text(encoding="utf-8").strip()[:300]})
                bad += 1
                continue
            else:
                missing[pid] = missing.get(pid, 0) + 1
                continue
            n += 1
    print(f"넣음 {n:,} · 실패 {bad} · 아직 없음 {sum(missing.values())} {missing if missing else ''}")
    organize()


API_CMDS = ("pilot", "submit", "status", "collect")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pack", "ingest", "organize", *API_CMDS])
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--ids", nargs="*", default=[])
    ap.add_argument("--per-packet", type=int, default=PER_PACKET, help="pack: 묶음 하나의 쪽 수")
    ap.add_argument("--force", action="store_true", help="ingest: 이미 결과가 있어도 다시 넣음")
    ap.add_argument("--allow-api", action="store_true", help="API 명령(pilot·submit·status·collect)을 돌린다 — 2026-11-17 부터 쓰지 않음")
    a = ap.parse_args(argv)
    if a.cmd in API_CMDS and not a.allow_api:
        raise SystemExit("Claude API 는 쓰지 않는다(사용자 지시 2026-11-17) — pack · ingest · organize 를 쓴다")
    {"pack": lambda: cmd_pack(a.per_packet), "ingest": lambda: cmd_ingest(a.force), "organize": organize,
     "pilot": lambda: cmd_pilot(a.n, a.ids), "submit": cmd_submit, "status": cmd_status,
     "collect": cmd_collect}[a.cmd]()


if __name__ == "__main__":
    main()
