#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""전체 검증 스크립트.

    python scripts/verify_all.py

검사 항목
 1. data/<월>/lessons.json 구조와 내용(날짜·필수 항목·회차 수)
 2. 오디오 파일 존재와 파일명 규칙(Se<YYYYMM>_<DD>) 일치
 3. 회차별 PDF 생성: 내용이 JSON과 일치하는지, 한글 폰트가 내장됐는지, 1~3쪽인지
 4. Streamlit 앱(AppTest): 모든 회차를 열어 예외가 없는지, 오디오·PDF 버튼이 있는지,
    날짜 입력·이전·다음·월 변경이 동작하는지
"""

from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import config  # noqa: E402
import pdf_export  # noqa: E402

AUDIO_RE = re.compile(r"^[Ss]e(\d{6})[_\-\s]*(\d{1,2})\.\s*(.+)\.mp3$")

failures: list[str] = []
checks = 0


def check(condition: bool, message: str) -> bool:
    global checks
    checks += 1
    if not condition:
        failures.append(message)
    return condition


def norm(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


HANGUL_RE = re.compile(r"[\uac00-\ud7a3]")
LATIN_RE = re.compile(r"[A-Za-z]")


def _has_en(text: str) -> bool:
    return bool(LATIN_RE.search(text))


def _has_ko(text: str) -> bool:
    return bool(HANGUL_RE.search(text))

# --------------------------------------------------------------------------
# 1~2. 데이터와 오디오
# --------------------------------------------------------------------------
def check_data() -> dict[str, dict]:
    months = config.list_months()
    check(bool(months), "data/ 아래에 월 폴더가 없습니다")
    data_by_month = {}
    for month in months:
        data = config.load_month(month)
        data_by_month[month] = data
        lessons = data["lessons"]
        check(data["month"] == month, f"{month}: lessons.json의 month 값 불일치")
        check(data["lesson_count"] == len(lessons), f"{month}: lesson_count 불일치")
        check(data["days"] == [l["day"] for l in lessons], f"{month}: days 목록 불일치")
        check(len({l["day"] for l in lessons}) == len(lessons), f"{month}: 같은 날짜가 두 번 있습니다")
        check(lessons == sorted(lessons, key=lambda l: l["day"]), f"{month}: 회차가 날짜순이 아닙니다")

        for l in lessons:
            where = f"{month} {l['date']}"
            for field in ("id", "date", "weekday", "title", "key_en", "key_ko", "note"):
                check(bool(l.get(field)), f"{where}: {field} 값이 비었습니다")
            check(bool(l["dialogue"]) and all(d["en"] and d["ko"] for d in l["dialogue"]),
                  f"{where}: 대화에 빈 문장이 있습니다")
            check(bool(l["expressions"]) and all(e["term"] and e["meaning"] for e in l["expressions"]),
                  f"{where}: 표현에 빈 항목이 있습니다")
            pattern = l.get("key_pattern", "")
            check(bool(pattern), f"{where}: key_pattern 이 비었습니다")
            check(pattern.count(" : ") == 1, f"{where}: key_pattern 형식이 '영어 : 한국어'가 아닙니다 - {pattern!r}")
            sims = l.get("similar_expressions") or []
            check(2 <= len(sims) <= 3, f"{where}: 비슷한 활용 표현이 {len(sims)}개입니다(2~3개 필요)")
            check(all(isinstance(s, dict) and s.get("en") and s.get("ko") for s in sims),
                  f"{where}: 비슷한 활용 표현에 빈 문장이 있습니다")
            check(all(_has_en(s.get("en", "")) and _has_ko(s.get("ko", "")) for s in sims),
                  f"{where}: 비슷한 활용 표현의 영어·한국어가 뒤바뀌었거나 비었습니다")
            check(l["id"] == f"{month}-{l['day']:02d}", f"{where}: id 형식이 다릅니다")

            audio_name = l.get("audio", "")
            check(bool(audio_name), f"{where}: 오디오 파일이 연결되지 않았습니다")
            if audio_name:
                m = AUDIO_RE.match(audio_name)
                check(bool(m), f"{where}: 오디오 파일명 규칙 위반 - {audio_name}")
                if m:
                    check(m.group(1) == month.replace("-", ""), f"{where}: 오디오의 연월이 다릅니다")
                    check(int(m.group(2)) == l["day"], f"{where}: 오디오의 날짜가 다릅니다")
                path = os.path.join(config.DATA_DIR, month, "audio", audio_name)
                check(os.path.isfile(path) and os.path.getsize(path) > 10_000,
                      f"{where}: 오디오 파일이 없거나 너무 작습니다 - {audio_name}")

        audio_files = [f for f in os.listdir(os.path.join(config.DATA_DIR, month, "audio"))
                       if f.lower().endswith(".mp3")] if os.path.isdir(os.path.join(config.DATA_DIR, month, "audio")) else []
        check(len(audio_files) == len(lessons),
              f"{month}: 오디오 파일 수({len(audio_files)})와 회차 수({len(lessons)})가 다릅니다")
    return data_by_month


# --------------------------------------------------------------------------
# 3. PDF
# --------------------------------------------------------------------------
def check_pdfs(data_by_month: dict[str, dict]) -> None:
    import pymupdf

    for month, data in data_by_month.items():
        for l in data["lessons"]:
            where = f"{month} {l['date']} PDF"
            pdf = pdf_export.build_lesson_pdf(l, data["label"])
            check(pdf[:4] == b"%PDF", f"{where}: PDF 시그니처가 없습니다")
            doc = pymupdf.open(stream=pdf, filetype="pdf")
            check(1 <= len(doc) <= 3, f"{where}: 쪽수가 {len(doc)}쪽입니다")
            text = norm("".join(page.get_text() for page in doc))
            check(norm(l["key_en"]) in text, f"{where}: 핵심 문장이 빠졌습니다")
            check(norm(l["key_ko"]) in text, f"{where}: 핵심 문장 번역이 빠졌습니다")
            check(norm(l["title"]) in text, f"{where}: 제목이 빠졌습니다")
            check(norm(l["key_pattern"]) in text, f"{where}: 핵심 패턴이 빠졌습니다")
            check("비슷한활용표현" in text, f"{where}: '비슷한 활용 표현' 항목이 없습니다")
            for s in l["similar_expressions"]:
                if norm(s["en"]) not in text:
                    failures.append(f"{where}: 비슷한 활용 표현 누락 - {s['en'][:40]}")
                    break
            for s in l["similar_expressions"]:
                if norm(s["ko"]) not in text:
                    failures.append(f"{where}: 비슷한 활용 표현 해석 누락 - {s['ko'][:30]}")
                    break
            for d in l["dialogue"]:
                if norm(d["en"]) not in text:
                    failures.append(f"{where}: 대화 문장 누락 - {d['en'][:40]}")
                    break
            fonts = {f[3] for page in doc for f in page.get_fonts()}
            check(any("NanumGothic" in f for f in fonts),
                  f"{where}: 한글 폰트가 내장되지 않았습니다 ({sorted(fonts)})")
            # 한글 글리프가 실제로 들어 있는지(두부 문자 대체 여부) 확인
            check(re.search(r"[가-힣]", "".join(page.get_text() for page in doc)) is not None,
                  f"{where}: 한글이 추출되지 않습니다")


# --------------------------------------------------------------------------
# 4. 앱
# --------------------------------------------------------------------------
def check_app(data_by_month: dict[str, dict]) -> None:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=120).run()
    check(not at.exception, f"앱 첫 실행 예외: {[str(e.value) for e in at.exception]}")
    check(len(at.selectbox) == 1, "월 선택 위젯이 없습니다")
    check(len(at.text_input) == 1, "날짜 입력 위젯이 없습니다")
    check(len(at.get("download_button")) == 1, "PDF 다운로드 버튼이 없습니다")

    for month, data in data_by_month.items():
        at.selectbox[0].set_value(month).run()
        check(not at.exception, f"{month}: 월 변경 후 예외 {[str(e.value) for e in at.exception]}")
        check(len(at.get("audio")) == 1, f"{month}: 오디오 플레이어가 없습니다")

        for l in data["lessons"]:
            at.text_input[0].set_value(str(l["day"])).run()
            check(not at.exception, f"{month} {l['date']}: 예외 {[str(e.value) for e in at.exception]}")
            heads = [m.value for m in at.markdown if m.value.startswith("### ")]
            check(bool(heads) and l["title"] in heads[0], f"{month} {l['date']}: 본문 제목이 다릅니다 ({heads[:1]})")
            check(at.text_input[0].value == "", f"{month} {l['date']}: 날짜 입력창이 비워지지 않았습니다")
            check(len(at.get("audio")) == 1, f"{month} {l['date']}: 오디오 플레이어가 없습니다")
            check(len(at.get("download_button")) == 1, f"{month} {l['date']}: PDF 버튼이 없습니다")
            texts = [html.unescape(m.value) for m in at.markdown]
            check(any("핵심 표현 & 비슷한 활용 표현" in t for t in texts),
                  f"{month} {l['date']}: 3번 항목(핵심 표현 & 비슷한 활용 표현)이 없습니다")
            check(not any("주요 단어와 표현" in t for t in texts),
                  f"{month} {l['date']}: 예전 3번 항목(주요 단어와 표현)이 남아 있습니다")
            check(any(norm(l["key_pattern"]) in norm(t) for t in texts),
                  f"{month} {l['date']}: 핵심 패턴이 화면에 없습니다")
            check(all(any(norm(s["en"]) in norm(t) for t in texts) for s in l["similar_expressions"]),
                  f"{month} {l['date']}: 비슷한 활용 표현이 화면에 없습니다")

    # 이전/다음 버튼
    at.selectbox[0].set_value(sorted(data_by_month)[0]).run()
    at.text_input[0].set_value(str(data_by_month[sorted(data_by_month)[0]]["lessons"][0]["day"])).run()
    before = [m.value for m in at.markdown if m.value.startswith("### ")][0]
    at.button[1].click().run()  # ⏭ 다음
    after = [m.value for m in at.markdown if m.value.startswith("### ")][0]
    check(before != after, "⏭ 다음 버튼이 동작하지 않습니다")
    at.button[0].click().run()  # ⏮ 이전
    back = [m.value for m in at.markdown if m.value.startswith("### ")][0]
    check(before == back, "⏮ 이전 버튼이 처음 위치로 돌아오지 않습니다")

    # 없는 날짜 입력 안내
    at.text_input[0].set_value("31").run() if "31" not in [str(l["day"]) for l in data_by_month["2026-11"]["lessons"]] else None
    check(not at.exception, "없는 날짜 입력에서 예외가 났습니다")


def main() -> int:
    print("1) 데이터·오디오 검사")
    data_by_month = check_data()
    for month, data in data_by_month.items():
        print(f"   {month}: {len(data['lessons'])}회차, 오디오 {len(data['lessons'])}개")

    print("2) PDF 생성 검사")
    check_pdfs(data_by_month)
    print(f"   PDF {sum(len(d['lessons']) for d in data_by_month.values())}개 생성·확인")

    print("3) 앱(AppTest) 검사")
    check_app(data_by_month)
    print("   회차 이동·월 변경·날짜 입력 확인")

    print()
    if failures:
        print(f"❌ 실패 {len(failures)}건 / 검사 {checks}건")
        for f in failures:
            print("  -", f)
        return 1
    print(f"✅ 모든 검사 통과 ({checks}건)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
