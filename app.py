# -*- coding: utf-8 -*-
"""스타트 잉글리시 — 월별 영어 회화 학습 앱.

data/<YYYY-MM>/lessons.json 과 data/<YYYY-MM>/audio/*.mp3 만 읽는다.
새 달 자료는 data/2026-13/ 처럼 폴더를 추가하면 앱 수정 없이 목록에 나타난다.
"""

import html
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

import config
import pdf_export

st.set_page_config(page_title="스타트 잉글리시", page_icon="📘", layout="centered")
SEOUL = ZoneInfo("Asia/Seoul")


# --------------------------------------------------------------------------
# 데이터
# --------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def get_month(month):
    return config.load_month(month)


@st.cache_data(show_spinner=False)
def make_pdf(month, day):
    data = get_month(month)
    lesson = next(l for l in data["lessons"] if l["day"] == day)
    return pdf_export.build_lesson_pdf(lesson, data["label"])


@st.cache_data(show_spinner=False, max_entries=4)
def read_audio(path, size):
    with open(path, "rb") as f:
        return f.read()


months = config.list_months()
if not months:
    st.error("data/ 폴더에 월별 lessons.json 이 없습니다. `python scripts/build_month.py` 로 자료를 먼저 만들세요.")
    st.stop()


def default_lesson_id(month):
    """그 달을 처음 열 때 보여 줄 회차. 이번 달이면 오늘 이전의 가장 최근 회차."""
    data = get_month(month)
    today = datetime.now(SEOUL).date()
    if month == today.strftime("%Y-%m"):
        past = [l for l in data["lessons"] if l["day"] <= today.day]
        if past:
            return past[-1]["id"]
    return data["lessons"][0]["id"]


def parse_day(text):
    """'12', '12일', '11월 12일', '11/12', '2026-11-12' -> 12"""
    t = (text or "").strip().replace(" ", "")
    if not t:
        return None
    for pattern in (r"\d{4}-\d{2}-(\d{1,2})", r"\d{1,2}월(\d{1,2})일?", r"\d{1,2}[/.](\d{1,2})", r"(\d{1,2})일?", r"(\d{1,2})"):
        if re.fullmatch(pattern, t):
            day = int(re.fullmatch(pattern, t).group(1))
            if 1 <= day <= 31:
                return day
    return None


if "month_sel" not in st.session_state:
    st.session_state.month_sel = months[0]
if "lesson_id" not in st.session_state:
    st.session_state.lesson_id = default_lesson_id(st.session_state.month_sel)


def on_month_change():
    st.session_state.lesson_id = default_lesson_id(st.session_state.month_sel)
    st.session_state.day_query = ""
    st.session_state.notice = ""


def on_day_submit():
    text = st.session_state.day_query
    st.session_state.day_query = ""  # 입력창은 항상 비워 둔다
    day = parse_day(text)
    data = get_month(st.session_state.month_sel)
    if day is None:
        return
    match = next((l for l in data["lessons"] if l["day"] == day), None)
    if match:
        st.session_state.lesson_id = match["id"]
        st.session_state.notice = ""
    else:
        days = ", ".join(str(l["day"]) for l in data["lessons"])
        st.session_state.notice = f"{data['label']}에는 {day}일 회차가 없습니다. 수록일: {days}일"


# --------------------------------------------------------------------------
# 상단 조작부
# --------------------------------------------------------------------------
st.title("📘 스타트 잉글리시")
st.caption("월을 고르고 날짜(일)를 입력하거나 이전·다음으로 넘기세요.")

col_month, col_input, col_prev, col_next = st.columns([1.15, 1.25, 0.8, 0.8], vertical_alignment="bottom")
with col_month:
    st.selectbox("월 선택", months, format_func=config.month_label,
                 key="month_sel", on_change=on_month_change)
with col_input:
    st.text_input("날짜(일) 입력 후 Enter", key="day_query", on_change=on_day_submit,
                  placeholder=f"예: {get_month(st.session_state.month_sel)['lessons'][0]['day']}")

data = get_month(st.session_state.month_sel)
lessons = data["lessons"]
ids = [l["id"] for l in lessons]
if st.session_state.lesson_id not in ids:
    st.session_state.lesson_id = default_lesson_id(st.session_state.month_sel)
index = ids.index(st.session_state.lesson_id)

with col_prev:
    if st.button("⏮ 이전", use_container_width=True, disabled=index == 0):
        st.session_state.lesson_id = ids[index - 1]
        st.session_state.notice = ""
        st.rerun()
with col_next:
    if st.button("⏭ 다음", use_container_width=True, disabled=index == len(lessons) - 1):
        st.session_state.lesson_id = ids[index + 1]
        st.session_state.notice = ""
        st.rerun()

if st.session_state.get("notice"):
    st.warning(st.session_state.notice)

lesson = lessons[index]
st.caption(f"{data['label']} · {index + 1} / {len(lessons)}회차")


# --------------------------------------------------------------------------
# 본문
# --------------------------------------------------------------------------
st.markdown(f"### {lesson['date']} ({lesson['weekday']}) — {lesson['title']}")

audio = config.audio_path(st.session_state.month_sel, lesson)
if audio:
    st.audio(read_audio(audio, os.path.getsize(audio)), format="audio/mpeg")
else:
    st.info("🔇 이 회차의 오디오 파일이 없습니다.")

key_html = (
    '<div style="border-left:3px solid #cbd5e1;padding:10px 16px;margin:6px 0 18px 0;">'
    '<div style="font-size:0.7rem;letter-spacing:0.09em;color:#94a3b8;">TODAY\'S KEY SENTENCE</div>'
    f'<div style="font-size:1.45rem;font-weight:700;line-height:1.35;margin-top:4px;">{html.escape(lesson["key_en"])}</div>'
    f'<div style="color:#64748b;margin-top:6px;">{html.escape(lesson["key_ko"])}</div>'
    '</div>'
)
st.markdown(key_html, unsafe_allow_html=True)

st.markdown("#### 전체 대화")
dialogue_html = []
for line in lesson["dialogue"]:
    dialogue_html.append(
        '<div style="margin:0 0 14px 0;">'
        f'<div style="line-height:1.5;"><span style="font-weight:700;">{html.escape(line["speaker"])}</span>'
        f'<span style="margin-left:8px;">{html.escape(line["en"])}</span></div>'
        f'<div style="color:#64748b;margin-top:2px;">{html.escape(line["ko"])}</div>'
        '</div>'
    )
st.markdown("".join(dialogue_html), unsafe_allow_html=True)

st.markdown("#### 핵심 표현 & 비슷한 활용 표현")
practice = ['<div style="border:1px solid #e2e8f0;border-radius:6px;padding:12px 16px;margin:4px 0 16px 0;">'
            '<div style="font-size:1.05rem;font-weight:700;line-height:1.4;">'
            f'{html.escape(lesson["key_en"])}</div>'
            '<div style="color:#64748b;margin-top:3px;">'
            f'{html.escape(lesson["key_ko"])}</div>']
if lesson.get("key_pattern"):
    practice.append('<div style="margin-top:12px;padding-top:10px;border-top:1px solid #eef2f6;">'
                    '<div style="font-size:0.7rem;letter-spacing:0.09em;color:#94a3b8;">핵심 패턴</div>'
                    '<div style="font-weight:700;margin-top:3px;">'
                    f'{html.escape(lesson["key_pattern"])}</div>'
                    '</div>')
if lesson.get("similar_expressions"):
    practice.append('<div style="margin-top:12px;padding-top:10px;border-top:1px solid #eef2f6;">'
                    '<div style="font-size:0.7rem;letter-spacing:0.09em;color:#94a3b8;">비슷한 활용 표현</div>'
                    '<div style="margin-top:6px;">')
    for item in lesson["similar_expressions"]:
        practice.append(
            '<div style="margin:0 0 10px 0;">'
            f'<div style="line-height:1.45;"><span style="color:#94a3b8;margin-right:6px;">·</span>{html.escape(item["en"])}</div>'
            f'<div style="color:#64748b;padding-left:12px;">{html.escape(item["ko"])}</div>'
            '</div>'
        )
    practice.append('</div></div>')
practice.append('</div>')
st.markdown("".join(practice), unsafe_allow_html=True)

st.markdown("#### 학습 포인트")
st.markdown(
    '<div style="border:1px solid #e2e8f0;border-radius:6px;padding:12px 16px;color:#1f2937;">'
    f'{html.escape(lesson["note"])}</div>',
    unsafe_allow_html=True,
)

with st.expander("✅ 오늘의 학습 체크"):
    checked = 0
    for i, item in enumerate(pdf_export.CHECKLIST):
        if st.checkbox(item, key=f"chk_{lesson['id']}_{i}"):
            checked += 1
    st.progress(checked / len(pdf_export.CHECKLIST), text=f"{checked} / {len(pdf_export.CHECKLIST)}")

st.divider()

left, right = st.columns([1, 1], vertical_alignment="center")
with left:
    st.download_button(
        "📄 학습지 PDF 내려받기",
        data=make_pdf(st.session_state.month_sel, lesson["day"]),
        file_name=f"스타트잉글리쉬_{lesson['month']}_{lesson['day']:02d}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
with right:
    st.caption("인쇄용: 흰 바탕·연한 구분선, A4 1~2장")

with st.expander("📅 이 달의 전체 회차"):
    cols = st.columns(4)
    for i, l in enumerate(lessons):
        with cols[i % 4]:
            label = f"{l['day']}일" + (" ✅" if l["id"] == lesson["id"] else "")
            if st.button(label, key=f"jump_{l['id']}", use_container_width=True):
                st.session_state.lesson_id = l["id"]
                st.session_state.notice = ""
                st.rerun()

st.caption("자료 출처: 구글 드라이브 `03_영어·학습/[영어 학습지]/스타트 잉글리쉬`")
