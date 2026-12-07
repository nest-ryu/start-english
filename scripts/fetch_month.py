#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""구글 드라이브의 '스타트 잉글리쉬' 폴더에서 한 달치 PDF와 오디오를 내려받는다.

이 스크립트는 이 PC(gog CLI가 연결된 환경)에서만 쓴다. Streamlit Cloud에서는 필요 없다.
내려받은 뒤에는 scripts/build_month.py 로 lessons.json 을 만든다.

사용 예:
    python scripts/fetch_month.py --month 2027-01
    python scripts/fetch_month.py --month 2027-01 --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER_NAME = "스타트 잉글리쉬"


def run_gog(args: list[str]) -> dict:
    """gog 명령을 실행하고 JSON 결과를 돌려준다."""
    proc = subprocess.run(["gog", "--readonly"] + args, capture_output=True, text=True)
    text = proc.stdout
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise RuntimeError(f"gog 결과를 읽지 못했습니다: {proc.stderr[:400]}")
    return json.loads(text[start:end + 1])


def find_folder(name: str) -> dict | None:
    result = run_gog(["drive", "search", f"name = '{name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"])
    files = result.get("data", {}).get("files", [])
    return files[0] if files else None


def list_children(folder_id: str) -> list[dict]:
    result = run_gog(["drive", "ls", "--parent", folder_id, "--max", "200"])
    return result.get("data", {}).get("files", [])


def download(file_id: str, out_path: str) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
        print(f"  · 이미 있음 {os.path.basename(out_path)}")
        return
    rel = os.path.relpath(out_path, ROOT)
    proc = subprocess.run(["gog", "--readonly", "drive", "download", file_id, "--out", rel],
                          capture_output=True, text=True, cwd=ROOT)
    if proc.returncode != 0:
        raise RuntimeError(f"내려받기 실패 {rel}: {proc.stderr[:200]}")
    print(f"  · 저장 {rel}")


def main() -> int:
    ap = argparse.ArgumentParser(description="드라이브에서 스타트 잉글리쉬 한 달치 내려받기")
    ap.add_argument("--month", required=True, help="예: 2027-01")
    ap.add_argument("--folder-name", default=FOLDER_NAME, help="드라이브 폴더 이름")
    ap.add_argument("--dry-run", action="store_true", help="내려받지 않고 목록만 확인")
    args = ap.parse_args()

    year, month = args.month.split("-")
    month = f"{int(month):02d}"
    pdf_name = f"스타트잉글리쉬_{year}년{int(month)}월.pdf"
    audio_folder = f"스타트잉글리쉬_{year}년{int(month)}월"

    root = find_folder(args.folder_name)
    if not root:
        print(f"[오류] 드라이브에서 '{args.folder_name}' 폴더를 찾지 못했습니다.")
        return 1

    children = list_children(root["id"])
    pdf = next((c for c in children if c["name"] == pdf_name), None)
    folder = next((c for c in children if c["name"] == audio_folder and c["mimeType"].endswith("folder")), None)
    if not pdf:
        print(f"[오류] '{pdf_name}' 파일이 폴더에 없습니다. 폴더 안: " + ", ".join(c["name"] for c in children))
        return 1
    if not folder:
        print(f"[오류] '{audio_folder}' 하위 폴더가 없습니다.")
        return 1

    audios = [c for c in list_children(folder["id"]) if c["name"].lower().endswith(".mp3")]
    audios.sort(key=lambda c: c["name"])
    print(f"[{args.month}] PDF 1개, 오디오 {len(audios)}개")
    if args.dry_run:
        for a in audios:
            print("  ·", a["name"])
        return 0

    download(pdf["id"], os.path.join(ROOT, "source", pdf_name))
    for a in audios:
        download(a["id"], os.path.join(ROOT, "data", args.month, "audio", a["name"]))

    print("\n다음 명령으로 lessons.json 을 만드세요:")
    print(f'  python scripts/build_month.py --pdf "source/{pdf_name}" --month {args.month}')
    return 0


if __name__ == "__main__":
    sys.exit(main())
