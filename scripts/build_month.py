#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""스타트 잉글리쉬 월별 PDF -> lessons.json 변환 + 오디오 매칭 검증 스크립트.

사용 예 (저장소 루트에서 실행):

    python scripts/build_month.py \
        --pdf "source/스타트잉글리쉬_2026년13월.pdf" \
        --audio-dir data/2026-13/audio \
        --out-dir data/2026-13

`--month`를 생략하면 PDF 표지의 "2026년 N월"에서 자동으로 읽습니다.
`--audio-dir`를 생략하면 data/<month>/audio 를 봅니다.

스크립트가 하는 일
 1. PDF 각 페이지의 글자 위치를 읽어 날짜 / 제목 / 핵심 문장 / 전체 대화 /
    주요 단어와 표현 / 학습 포인트를 추출한다.
    - 대화·표현은 글자 x좌표로 영어(왼쪽)와 한국어(오른쪽 들여쓰기)를 구분하므로
      줄바꿈으로 잘린 문장도 정확히 이어 붙는다.
 2. 오디오 파일명 규칙 `Se<YYYYMM>_<DD>. 제목.mp3`으로 날짜와 파일을 연결한다.
 3. 회차 수, 필수 항목 누락, 오디오 누락/중복을 검사하고 결과를 출력한다.
 4. data/<month>/lessons.json 을 쓴다. (앱은 이 파일만 읽는다)
    - `key_pattern` / `similar_expressions` 는 PDF에서 뽑을 수 없으므로 사람이 쓴다.
      같은 폴더의 기존 lessons.json 에 있으면 날짜(day) 기준으로 그대로 이어받고,
      비어 있는 회차는 '채울 항목'으로 알려 준다.
    - `expressions`(주요 단어와 표현)는 자료로 보관하지만 앱·PDF의 3번 항목에는 쓰지 않는다.

검사에서 문제가 있으면 종료 코드 1로 끝난다.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter

HANGUL = re.compile(r"[\uac00-\ud7a3\u3131-\u318e]")
DATE_RE = re.compile(r"^(\d{1,2})월\s*(\d{1,2})일\s*\((.+)\)$")
SPEAKER_RE = re.compile(r"^([A-Za-z])\s*[:：]\s*(.*)$")
KEY_HEADER_RE = re.compile(r"^TODAY.?S KEY SENTENCE$", re.IGNORECASE)
COVER_MONTH_RE = re.compile(r"(\d{4})년\s*(\d{1,2})월")
AUDIO_RE = re.compile(r"^[Ss]e(\d{6})[_\-\s]*(\d{1,2})\.\s*(.+)\.mp3$", re.IGNORECASE)

SECTION_DIALOGUE = "전체 대화"
SECTION_EXPRESSIONS = "주요 단어와 표현"
SECTION_NOTE = "학습 포인트"

# 글자 위치로 영어/한국어 열을 나누는 기준값 (PDF 좌표, pt)
DIALOGUE_KO_X = 72      # 대화: 영어 63 / 한국어 77
EXPRESSION_MEANING_X = 140  # 표현: 용어 63~69 / 뜻 213~219

WEEKDAY_KO = {
    "mon": "월요일", "tue": "화요일", "wed": "수요일", "thu": "목요일",
    "fri": "금요일", "sat": "토요일", "sun": "일요일",
}
WEEKDAY_SHORT_KO = {"월": "월요일", "화": "화요일", "수": "수요일", "목": "목요일",
                    "금": "금요일", "토": "토요일", "일": "일요일"}
# 원본 PDF가 "at 8:15" 같은 표현을 콜론에서 잘라 "at 8" / "15: ..."로 만든 경우 복원
COLON_SPLIT_RE = re.compile(r"^(\d{1,2}):\s*(.+)$")

# lessons.json 에 쓰는 필드 순서 (key_pattern·similar_expressions 는 사람이 채우는 값)
FIELD_ORDER = ["month", "day", "date", "weekday", "title", "key_en", "key_ko",
               "key_pattern", "similar_expressions", "dialogue", "expressions",
               "note", "page", "id", "audio"]


def has_hangul(text: str) -> bool:
    return bool(HANGUL.search(text or ""))


def normalize_weekday(raw: str) -> str:
    raw = raw.strip()
    if has_hangul(raw):
        return WEEKDAY_SHORT_KO.get(raw, raw)
    return WEEKDAY_KO.get(raw.lower()[:3], raw)


def squeeze(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


# --------------------------------------------------------------------------
# PDF -> 줄 목록 (좌표 포함)
# --------------------------------------------------------------------------

def read_pdf_pages(pdf_path: str) -> list:
    try:
        import pymupdf  # type: ignore
    except ImportError:  # 구버전 모듈명
        import fitz as pymupdf  # type: ignore
    doc = pymupdf.open(pdf_path)
    return [page.get_text("dict") for page in doc]


def page_lines(page_dict: dict) -> list[dict]:
    lines = []
    for block in page_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            text = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
            if not text:
                continue
            x0, y0, x1, y1 = line["bbox"]
            if y0 < 40 or y1 > 795:
                continue  # 페이지 머리글(스타트 잉글리쉬 | ...)과 쪽번호 제외
            lines.append({"text": text, "x0": x0, "y0": y0, "x1": x1, "y1": y1})
    lines.sort(key=lambda l: (round(l["y0"], 1), l["x0"]))
    return lines


def find_header(lines: list[dict], predicate, after_y: float = -1) -> dict | None:
    for line in lines:
        if line["y0"] > after_y and predicate(line["text"]):
            return line
    return None


def band(lines: list[dict], top_y: float, bottom_y: float) -> list[dict]:
    return [l for l in lines if l["y0"] > top_y + 0.5 and (bottom_y is None or l["y0"] < bottom_y - 0.5)]


# --------------------------------------------------------------------------
# 페이지 파싱
# --------------------------------------------------------------------------

def parse_dialogue(lines: list[dict], problems: list[str], where: str) -> list[dict]:
    dialogue: list[dict] = []
    cur: dict | None = None
    for line in lines:
        text = line["text"]
        if line["x0"] >= DIALOGUE_KO_X:  # 들여쓴 줄 = 한국어 번역
            if cur is None:
                problems.append(f"{where}: 번역만 있는 줄 - {text!r}")
                continue
            cur["ko"] = squeeze(f"{cur['ko']} {text}")
            continue
        m = SPEAKER_RE.match(text)
        if m:
            cur = {"speaker": m.group(1).upper(), "en": squeeze(m.group(2)), "ko": ""}
            dialogue.append(cur)
        elif cur is not None:
            cur["en"] = squeeze(f"{cur['en']} {text}")
        else:
            problems.append(f"{where}: 화자 표시 없이 시작하는 줄 - {text!r}")

    for d in dialogue:
        if not d["en"]:
            problems.append(f"{where}: 영어 문장이 비어 있는 대화 줄 ({d['speaker']})")
        if not d["ko"]:
            problems.append(f"{where}: 번역이 비어 있는 대화 줄 ({d['speaker']}: {d['en']})")
    return dialogue


def parse_expressions(lines: list[dict], problems: list[str], where: str) -> list[dict]:
    items: list[dict] = []
    cur: dict | None = None
    meaning_rows = {round(l["y0"]) for l in lines if l["x0"] >= EXPRESSION_MEANING_X}
    for line in lines:
        text = line["text"]
        if line["x0"] >= EXPRESSION_MEANING_X:  # 뜻 열
            if cur is None:
                problems.append(f"{where}: 뜻만 있고 표현이 없는 줄 - {text!r}")
                continue
            cur["meaning"] = squeeze(f"{cur['meaning']} {text}")
            continue
        starts_new_row = round(line["y0"]) in meaning_rows
        continues_previous = (
            cur is not None
            and not starts_new_row
            and 0 <= line["y0"] - cur["_y"] <= 17  # 바로 위 용어 줄의 줄바꿈
        )
        if continues_previous:
            cur["term"] = squeeze(f"{cur['term']} {text}")
            continue
        cur = {"term": squeeze(text), "meaning": "", "_y": line["y0"]}
        items.append(cur)

    for it in items:
        it.pop("_y", None)
        m = COLON_SPLIT_RE.match(it["meaning"])
        if m and re.search(r"\d$", it["term"]):
            it["term"] = f"{it['term']}:{m.group(1)}"
            it["meaning"] = squeeze(m.group(2))
        if not it["meaning"]:
            problems.append(f"{where}: 뜻이 비어 있는 표현 - {it['term']!r}")
    return items


def parse_page(page_dict: dict, problems: list[str]) -> dict | None:
    lines = page_lines(page_dict)

    date_line = None
    m = None
    for line in lines:
        m = DATE_RE.match(line["text"])
        if m and line["y0"] < 120:  # 본문 날짜(상단), 표지/푸터 제외
            date_line = line
            break
        m = None
    if not date_line:
        return None

    mon, day = int(m.group(1)), int(m.group(2))
    weekday = normalize_weekday(m.group(3))
    where = f"{mon}월 {day}일"

    # 날짜 바로 아래 첫 줄이 제목
    title_line = None
    for line in lines:
        if line["y0"] >= date_line["y1"] - 0.5:
            title_line = line
            break
    title = squeeze(title_line["text"]) if title_line else ""

    key_head = find_header(lines, lambda t: bool(KEY_HEADER_RE.match(t)), after_y=date_line["y1"])
    dlg_head = find_header(lines, lambda t: t == SECTION_DIALOGUE, after_y=date_line["y1"])
    exp_head = find_header(lines, lambda t: t == SECTION_EXPRESSIONS, after_y=date_line["y1"])
    note_head = find_header(lines, lambda t: t == SECTION_NOTE, after_y=date_line["y1"])
    for name, head in ((KEY_HEADER_RE.pattern, key_head), (SECTION_DIALOGUE, dlg_head),
                       (SECTION_EXPRESSIONS, exp_head), (SECTION_NOTE, note_head)):
        if head is None:
            problems.append(f"{where}: '{name}' 구역을 찾지 못했습니다")

    key_en = key_ko = ""
    if key_head and dlg_head:
        key_lines = band(lines, key_head["y1"], dlg_head["y0"])
        en_parts, ko_parts = [], []
        for line in key_lines:
            (ko_parts if has_hangul(line["text"]) else en_parts).append(line["text"])
        key_en, key_ko = squeeze(" ".join(en_parts)), squeeze(" ".join(ko_parts))

    dialogue = []
    if dlg_head and exp_head:
        dialogue = parse_dialogue(band(lines, dlg_head["y1"], exp_head["y0"]), problems, where)

    expressions = []
    if exp_head and note_head:
        expressions = parse_expressions(band(lines, exp_head["y1"], note_head["y0"]), problems, where)

    note = ""
    if note_head:
        note = squeeze(" ".join(l["text"] for l in band(lines, note_head["y1"], None)))

    if not title:
        problems.append(f"{where}: 제목이 없습니다")
    if not key_en:
        problems.append(f"{where}: 핵심 문장(영어)이 없습니다")
    if not key_ko:
        problems.append(f"{where}: 핵심 문장(한국어)이 없습니다")
    if len(dialogue) < 2:
        problems.append(f"{where}: 대화가 {len(dialogue)}줄뿐입니다")
    if len(expressions) < 2:
        problems.append(f"{where}: 주요 표현이 {len(expressions)}개뿐입니다")
    if not note:
        problems.append(f"{where}: 학습 포인트가 없습니다")

    return {
        "month": None,  # 호출부에서 채움
        "day": day,
        "date": f"{mon}월 {day}일",
        "weekday": weekday,
        "title": title,
        "key_en": key_en,
        "key_ko": key_ko,
        "dialogue": dialogue,
        "expressions": expressions,
        "note": note,
    }


def detect_month(pages: list[dict]) -> str | None:
    for page in pages[:2]:
        for line in page_lines(page):
            m = COVER_MONTH_RE.search(line["text"])
            if m:
                return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}"
    return None


def index_audio(audio_dir: str, problems: list[str]) -> dict[int, dict]:
    """오디오 폴더에서 {일(day): {'name': 파일명, 'month': YYYYMM}} 매핑을 만든다."""
    mapping: dict[int, dict] = {}
    if not audio_dir or not os.path.isdir(audio_dir):
        return mapping
    for name in sorted(os.listdir(audio_dir)):
        if not name.lower().endswith(".mp3"):
            continue
        m = AUDIO_RE.match(name)
        if not m:
            problems.append(f"오디오 파일명 규칙과 맞지 않음: {name}")
            continue
        month_key, day = m.group(1), int(m.group(2))
        if day in mapping:
            problems.append(f"같은 날짜의 오디오가 두 개입니다({day}일): {mapping[day]['name']} / {name}")
            continue
        mapping[day] = {"name": name, "month": month_key}
    return mapping


def build(pdf_path: str, month: str | None, audio_dir: str, out_dir: str) -> int:
    if not os.path.isfile(pdf_path):
        print(f"[오류] PDF가 없습니다: {pdf_path}")
        return 1

    pages = read_pdf_pages(pdf_path)
    detected = detect_month(pages)
    if month is None:
        if not detected:
            print("[오류] PDF에서 연·월을 읽지 못했습니다. --month 2026-11 처럼 지정하세요.")
            return 1
        month = detected
        audio_dir = audio_dir or os.path.join("data", month, "audio")
        out_dir = out_dir or os.path.join("data", month)
    elif detected and detected != month:
        print(f"[경고] 지정한 월({month})과 PDF 표지({detected})가 다릅니다. 지정한 월로 진행합니다.")

    problems: list[str] = []
    lessons: list[dict] = []
    seen_days: Counter[int] = Counter()

    for page_no, page in enumerate(pages, start=1):
        lesson = parse_page(page, problems)
        if lesson is None:
            continue
        lesson["month"] = month
        lesson["page"] = page_no
        lesson["id"] = f"{month}-{lesson['day']:02d}"
        seen_days[lesson["day"]] += 1
        lessons.append(lesson)

    for day, count in seen_days.items():
        if count > 1:
            problems.append(f"{day}일 회차가 {count}번 나옵니다")

    lessons.sort(key=lambda x: x["day"])

    # ---- 오디오 매칭 ----
    audio_map = index_audio(audio_dir, problems)
    month_audio_prefix = month.replace("-", "")
    for lesson in lessons:
        entry = audio_map.get(lesson["day"])
        if entry:
            if entry["month"] != month_audio_prefix:
                problems.append(
                    f"{lesson['date']}: 오디오 파일의 연월({entry['month']})이 폴더({month_audio_prefix})와 다릅니다")
            lesson["audio"] = entry["name"]
        else:
            lesson["audio"] = ""
            problems.append(f"{lesson['date']} ({lesson['title']}): 오디오 파일 없음")
    lesson_days = {l["day"] for l in lessons}
    for day in sorted(audio_map):
        if day not in lesson_days:
            problems.append(f"오디오는 있지만 대응하는 회차가 없습니다: {audio_map[day]['name']}")

    label = f"{month[:4]}년 {int(month[5:]):02d}월"
    out_path = os.path.join(out_dir, "lessons.json")

    # ---- 핵심 패턴·비슷한 활용 표현: 기존 lessons.json 에서 날짜 기준으로 이어받기 ----
    previous: dict[int, dict] = {}
    if os.path.isfile(out_path):
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                for old in json.load(f).get("lessons", []):
                    previous[old.get("day")] = old
        except (ValueError, OSError):
            previous = {}
    pending: list[str] = []
    for lesson in lessons:
        old = previous.get(lesson["day"], {})
        lesson["key_pattern"] = (old.get("key_pattern") or "").strip()
        lesson["similar_expressions"] = old.get("similar_expressions") or []
        if not lesson["key_pattern"] or len(lesson["similar_expressions"]) < 2:
            pending.append(lesson["date"])
    lessons = [{k: l[k] for k in FIELD_ORDER if k in l} for l in lessons]

    payload = {
        "month": month,
        "label": label,
        "source_pdf": os.path.basename(pdf_path),
        "lesson_count": len(lessons),
        "days": [l["day"] for l in lessons],
        "lessons": lessons,
    }

    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # ---- 결과 요약 ----
    print(f"[{month}] {label} — 회차 {len(lessons)}개, 오디오 {len(audio_map)}개")
    print("  날짜: " + ", ".join(f"{l['day']}일" for l in lessons))
    print(f"  저장: {out_path}")
    if pending:
        print(f"  채울 항목 {len(pending)}회차: 핵심 패턴(key_pattern)과 비슷한 활용 표현 2~3개가 비어 있습니다")
        print("   - " + ", ".join(pending))
        print("   lessons.json 의 key_pattern / similar_expressions 를 채운 뒤 python scripts/verify_all.py 를 실행하세요.")
    if problems:
        print(f"  문제 {len(problems)}건:")
        for p in problems:
            print(f"   - {p}")
        return 1
    print("  검증: 누락·불일치 없음 ✅")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="스타트 잉글리쉬 월별 PDF -> lessons.json")
    ap.add_argument("--pdf", required=True, help="원본 PDF 경로")
    ap.add_argument("--month", default=None, help="예: 2026-11 (생략 시 PDF에서 자동 감지)")
    ap.add_argument("--audio-dir", default=None, help="오디오 폴더 (기본: data/<month>/audio)")
    ap.add_argument("--out-dir", default=None, help="lessons.json 저장 폴더 (기본: data/<month>)")
    args = ap.parse_args()

    month = args.month
    audio_dir = args.audio_dir
    out_dir = args.out_dir
    if month is not None:
        audio_dir = audio_dir or os.path.join("data", month, "audio")
        out_dir = out_dir or os.path.join("data", month)
    else:
        audio_dir = audio_dir or ""
        out_dir = out_dir or ""
    return build(args.pdf, month, audio_dir, out_dir)


if __name__ == "__main__":
    sys.exit(main())
