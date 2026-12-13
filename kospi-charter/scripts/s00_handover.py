"""s00 인수인계 — 깃허브에 올리지 않는 파일을 zip 하나로 묶고, 새 컴퓨터에서 풀고, 준비가 됐는지 본다

    python -X utf8 scripts/s00_handover.py pack --out ../../kospi-charter-handover-2026-11-16.zip
    python -X utf8 scripts/s00_handover.py unpack kospi-charter-handover-2026-11-16.zip
    python -X utf8 scripts/s00_handover.py check

pack   — 아래 네 가지를 kospi-charter 폴더 기준 경로 그대로 zip 에 넣고, 파일마다 sha256 을
         zip 안 HANDOVER_MANIFEST.json 에 적는다. 이미지는 줄어들지 않아 압축하지 않고 넣는다.
           1 전사 결과   data/raw/llm_ocr*/results.jsonl   (다음 해 전사 이어받기가 여기서 글을 복사한다 — 꼭 필요)
           2 정관 이미지  data/charter*/**/img/*            (meta.json 에 sha256 — 다시 받을 수 있다)
           3 소집공고 원문 data/agm*/**/*.xml                (meta.json 에 sha256 — 다시 받을 수 있다)
           4 PDF 쪽 그림  data/charter*_prev/*/*/pdf_pages/* (OCR 글은 charter_ocr.txt 로 남아 있다)
         .env(키)와 나머지 data/raw(다음 해에 지우고 다시 받는 캐시)는 넣지 않는다.
unpack — zip 을 kospi-charter 폴더에 푼다. data/ 밖으로 나가는 경로는 거부하고, 푼 파일의 sha256 을
         목록과 맞춘다. 이미 있는 파일은 같으면 건너뛰고, 다르면 덮어쓰지 않고 알린다(--force 로 덮어씀).
check  — 새 컴퓨터 준비 확인: DART 키 개수(값은 보이지 않음) · 파이썬 패키지 · Windows 한국어 OCR ·
         전사 결과 · 정관 이미지 개수.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import AS_OF, ROOT, dart_keys  # noqa: E402

MANIFEST = "HANDOVER_MANIFEST.json"
GROUPS = [
    ("전사 결과", ["data/raw/llm_ocr*/results.jsonl"]),
    ("정관 이미지", ["data/charter*/**/img/*"]),
    ("소집공고 원문", ["data/agm*/**/*.xml"]),
    ("PDF 쪽 그림", ["data/charter*_prev/*/*/pdf_pages/**/*"]),
]
STORED = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".pdf"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def collect() -> list[tuple[str, Path]]:
    seen, out = set(), []
    for name, pats in GROUPS:
        for pat in pats:
            for p in sorted(ROOT.glob(pat)):
                if p.is_file() and p not in seen:
                    seen.add(p)
                    out.append((name, p))
    return out


def git_head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return ""


def cmd_pack(out: Path) -> None:
    out = out.resolve()
    if out.exists():
        raise SystemExit(f"{out} 가 이미 있습니다 — 지우거나 다른 이름으로")
    files = collect()
    if not any(n == "전사 결과" for n, _ in files):
        raise SystemExit("data/raw/llm_ocr*/results.jsonl 이 없습니다 — 전사 결과 없이 넘기면 다음 해 스캔 정관을 모두 다시 전사해야 합니다")
    entries, counts = [], {}
    tmp = out.with_suffix(".part")
    with zipfile.ZipFile(tmp, "w", allowZip64=True) as z:
        for i, (name, p) in enumerate(files, 1):
            rel = p.relative_to(ROOT).as_posix()
            comp = zipfile.ZIP_STORED if p.suffix.lower() in STORED else zipfile.ZIP_DEFLATED
            z.write(p, rel, compress_type=comp)
            entries.append({"path": rel, "group": name, "size": p.stat().st_size, "sha256": sha256(p)})
            c = counts.setdefault(name, {"files": 0, "bytes": 0})
            c["files"] += 1
            c["bytes"] += p.stat().st_size
            if i % 1000 == 0:
                print(f"  {i:,}/{len(files):,}")
        man = {"made_at": datetime.now().isoformat(timespec="seconds"), "as_of": AS_OF.isoformat(),
               "git_head": git_head(), "groups": counts, "files": entries}
        z.writestr(MANIFEST, json.dumps(man, ensure_ascii=False, indent=1))
    tmp.replace(out)
    for name, c in counts.items():
        print(f"  {name:8s} {c['files']:6,}개 {c['bytes'] / 1e6:8.1f}MB")
    print(f"→ {out} ({out.stat().st_size / 1e6:,.1f}MB)")


def safe_rel(rel: str) -> Path:
    pp = PurePosixPath(rel)
    if pp.is_absolute() or ".." in pp.parts or not pp.parts or pp.parts[0] != "data" or ":" in rel:
        raise SystemExit(f"zip 안 경로가 이상합니다: {rel}")
    return ROOT.joinpath(*pp.parts)


def cmd_unpack(src: Path, force: bool) -> None:
    with zipfile.ZipFile(src) as z:
        if MANIFEST not in z.namelist():
            raise SystemExit(f"{MANIFEST} 가 없습니다 — s00_handover.py pack 으로 만든 zip 이 아닙니다")
        man = json.loads(z.read(MANIFEST).decode("utf-8"))
        listed = {e["path"] for e in man["files"]}
        extra = [n for n in z.namelist() if n != MANIFEST and n not in listed and not n.endswith("/")]
        if extra:
            raise SystemExit(f"목록에 없는 파일이 zip 에 있습니다: {extra[:3]}")
        print(f"zip: 기준일 {man['as_of']} · 만든 때 {man['made_at']} · 파일 {len(man['files']):,}개")
        n_new = n_same = n_diff = 0
        diffs = []
        for i, e in enumerate(man["files"], 1):
            dst = safe_rel(e["path"])
            if dst.exists() and not force:
                if sha256(dst) == e["sha256"]:
                    n_same += 1
                else:
                    n_diff += 1
                    diffs.append(e["path"])
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            with z.open(e["path"]) as r, dst.open("wb") as w:
                while b := r.read(1 << 20):
                    w.write(b)
            if sha256(dst) != e["sha256"]:
                raise SystemExit(f"푼 파일이 목록과 다릅니다(zip 이 깨졌을 수 있음): {e['path']}")
            n_new += 1
            if i % 1000 == 0:
                print(f"  {i:,}/{len(man['files']):,}")
    print(f"→ 새로 풂 {n_new:,} · 이미 같음 {n_same:,} · 이미 있고 다름(그대로 둠) {n_diff:,}")
    for d in diffs[:10]:
        print("   다름:", d)
    if diffs:
        print("   덮어쓰려면 --force")


def cmd_check() -> None:
    ok = True

    def line(good: bool, what: str, note: str = "") -> None:
        nonlocal ok
        ok &= good
        print(f"  {'○' if good else '×'} {what}" + (f" — {note}" if note else ""))

    print("새 컴퓨터 준비 확인")
    line(sys.version_info >= (3, 11), f"파이썬 {platform.python_version()}", "3.11 이상")
    line(platform.system() == "Windows", f"운영체제 {platform.system()}", "보조 글자 인식(s04c PDF 스캔 쪽 · s09g 근거 그림 위치 · s09k)이 Windows 기능")
    try:
        n = len(dart_keys())
        line(True, f"DART 인증키 {n}개", ".env")
    except SystemExit:
        line(False, "DART 인증키", "kospi-charter 폴더에 .env 가 없거나 DART_API_KEY 가 비어 있음")
    for mod, pkg in [("requests", "requests"), ("pandas", "pandas"), ("bs4", "beautifulsoup4"), ("lxml", "lxml"),
                     ("openpyxl", "openpyxl"), ("PIL", "pillow"), ("krx_kind_data_api", "krx-kind-data-api"),
                     ("cv2", "opencv-python-headless"), ("numpy", "numpy"), ("winocr", "winocr"),
                     ("fitz", "pymupdf")]:
        try:
            __import__(mod)
            line(True, f"패키지 {pkg}")
        except Exception:
            line(False, f"패키지 {pkg}", "pip install -r requirements.txt")
    try:
        from winrt.windows.media.ocr import OcrEngine  # type: ignore
        langs = [l.language_tag for l in OcrEngine.available_recognizer_languages]
        line(any(t.lower().startswith("ko") for t in langs), "Windows 한국어 OCR",
             "설정 → 시간 및 언어 → 언어 및 지역 → 한국어 언어팩(광학 문자 인식 포함)")
    except Exception:
        line(False, "Windows 한국어 OCR", "winocr 를 불러오지 못함")
    res = sorted(ROOT.glob("data/raw/llm_ocr*/results.jsonl"))
    line(len(res) >= 3, f"전사 결과 {len(res)}개", "인수인계 zip 을 unpack — 다음 해 전사 이어받기에 꼭 필요")
    imgs = sum(1 for p in ROOT.glob("data/charter*/**/img/*") if p.is_file())
    line(True, f"정관 이미지 {imgs:,}장", "없어도 다음 해 작업은 된다(참고용)")
    print("준비 끝" if ok else "× 표시를 먼저 해결하세요")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack")
    p.add_argument("--out", type=Path, required=True)
    u = sub.add_parser("unpack")
    u.add_argument("zip", type=Path)
    u.add_argument("--force", action="store_true")
    sub.add_parser("check")
    a = ap.parse_args(argv)
    if a.cmd == "pack":
        cmd_pack(a.out)
    elif a.cmd == "unpack":
        cmd_unpack(a.zip, a.force)
    else:
        cmd_check()


if __name__ == "__main__":
    main()
