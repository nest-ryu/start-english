# -*- coding: utf-8 -*-
"""경로 설정과 월별 데이터 탐색.

data/
  2026-11/
    lessons.json
    audio/
      Se202611_02. 오늘 저녁에 시간 있어요.mp3
  2026-12/
    ...

다음 달 자료는 data/2026-13/ 폴더를 추가하기만 하면 된다.
앱은 data/ 아래의 'YYYY-MM' 폴더를 자동으로 찾아 월 선택 목록에 넣는다.
"""

import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
FONT_DIR = os.path.join(BASE_DIR, "assets", "fonts")

MONTH_DIR_RE = re.compile(r"^\d{4}-\d{2}$")


def list_months():
    """data/ 아래 사용 가능한 월 폴더를 최신 월이 앞에 오도록 돌려준다."""
    if not os.path.isdir(DATA_DIR):
        return []
    months = []
    for name in os.listdir(DATA_DIR):
        path = os.path.join(DATA_DIR, name)
        if MONTH_DIR_RE.match(name) and os.path.isfile(os.path.join(path, "lessons.json")):
            months.append(name)
    return sorted(months, reverse=True)


def month_json_path(month):
    return os.path.join(DATA_DIR, month, "lessons.json")


def load_month(month):
    """lessons.json 을 읽어 dict 로 돌려준다."""
    with open(month_json_path(month), "r", encoding="utf-8") as f:
        return json.load(f)


def month_label(month):
    """'2026-11' -> '2026년 11월'"""
    return f"{month[:4]}년 {int(month[5:]):02d}월"


def audio_path(month, lesson):
    """레슨에 연결된 오디오 파일의 실제 경로(없으면 None)."""
    name = lesson.get("audio") or ""
    if not name:
        return None
    path = os.path.join(DATA_DIR, month, "audio", name)
    return path if os.path.isfile(path) else None
