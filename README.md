# 📘 스타트 잉글리쉬 (Start English)

매달 받는 **스타트 잉글리쉬** 학습지(PDF)와 회화 오디오(mp3)를 한 화면에서 학습하는 Streamlit 앱입니다.
달마다 새 자료 폴더만 추가하면 **앱 코드를 고치지 않고** 목록에 새 달이 나타납니다.

- 현재 수록: **2026년 11월 21회차 · 2026년 12월 23회차 · 2027년 1월 21회차 (총 65회차)**
- 배포: [Streamlit Cloud에서 바로 배포하기](https://share.streamlit.io/deploy?repository=nest-ryu/start-english&branch=main&mainModule=app.py)

## 화면에서 할 수 있는 것

| 기능 | 설명 |
| --- | --- |
| 월 선택 | `2026-12`, `2026-11` … 최신 달이 기본 |
| 날짜 입력 | `12` 입력 후 Enter → 그 달 12일 회차로 이동(입력창은 자동으로 비워짐). `12일`, `12월 12일`, `12/12` 형식도 인식 |
| ⏮ 이전 / ⏭ 다음 | 그 달의 회차를 차례로 이동 |
| 오디오 | 제목 바로 아래에서 회화 mp3 재생 |
| 본문 | 핵심 문장 → 전체 대화(영어·한국어) → 핵심 표현 & 비슷한 활용 표현 → 학습 포인트 |
| 학습지 PDF | 지금 회차를 인쇄용 A4 PDF로 내려받기(흰 바탕·연한 구분선, 나눔고딕 내장) |
| 학습 체크 | 오늘의 학습 체크 3항목 진행률 |
| 전체 회차 | 이 달의 회차 목록에서 바로 이동 |

## 3번 항목: 핵심 표현 & 비슷한 활용 표현

회차마다 **핵심 문장 → 핵심 패턴 → 비슷한 활용 표현 2~3개** 순서로 같은 틀을 반복 연습합니다.
앱 화면과 학습지 PDF가 같은 내용을 같은 순서로 보여 줍니다.

```
핵심 문장        Do you offer gift wrapping? / 선물 포장 서비스를 제공하시나요?
핵심 패턴        Do you offer ~? : ~을 제공하시나요?
비슷한 활용 표현  Do you offer free delivery? / 무료 배송을 제공하시나요?
                 Do you offer gift cards? / 상품권을 제공하시나요?
                 Do you offer a student discount? / 학생 할인을 해주시나요?
```

원본 PDF의 `주요 단어와 표현`(단어 뜻풀이)은 `lessons.json` 의 `expressions` 에 자료로 남겨 두지만,
앱 본문과 학습지에는 표시하지 않습니다.

원본 PDF에 번역이 `번역 확인 필요`로만 적혀 있던 3줄(2026년 11월 10·23·30일)은 뜻을 채워 넣었습니다.
이 회차들을 `build_month.py` 로 다시 만들면 원본 값으로 돌아가므로, 손으로 고친 뒤에는 그대로 두세요.

## 폴더 구조

```
start-english/
├── app.py                  # Streamlit 메인 화면
├── config.py               # 경로 설정, 월 폴더 자동 탐색
├── pdf_export.py           # 인쇄용 학습지 PDF 생성
├── requirements.txt        # 앱 실행에 필요한 패키지
├── requirements-scripts.txt# 변환·검증 스크립트용(pymupdf)
├── .streamlit/config.toml  # 밝은 테마
├── assets/fonts/           # 나눔고딕(Regular, Bold) — PDF에 내장
├── data/
│   ├── 2026-11/
│   │   ├── lessons.json        # 11월 21회차
│   │   └── audio/              # Se202611_02. 오늘 저녁에 시간 있어요.mp3 …
│   ├── 2026-12/
│   │   ├── lessons.json        # 12월 23회차
│   │   └── audio/              # Se202612_01. 우리는 서로 알고 지낸 지 몇 년 됐어요.mp3 …
│   └── 2027-01/
│       ├── lessons.json        # 1월 21회차
│       └── audio/              # Se202701_01. 모퉁이에서 내려 주기.mp3 …
└── scripts/
    ├── fetch_month.py      # (선택) 드라이브에서 한 달치 PDF·mp3 내려받기 — 이 PC에서만
    ├── build_month.py      # PDF → lessons.json 변환 + 오디오 매칭 검증
    └── verify_all.py       # 데이터·오디오·PDF·앱 전체 검증
```

## 실행

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 매달 새 자료 추가하기 (5분)

1. **자료 내려받기** — 구글 드라이브 `03_영어·학습/[영어 학습지]/스타트 잉글리쉬` 안의
   `스타트잉글리쉬_YYYY년M월.pdf` 와 같은 이름의 하위 폴더에 있는 mp3 전체.

   ```bash
   pip install -r requirements-scripts.txt
   python scripts/fetch_month.py --month 2027-01 --dry-run   # 목록 확인
   python scripts/fetch_month.py --month 2027-01             # 내려받기
   ```

   손으로 받을 때는 mp3를 `data/2027-01/audio/` 에, PDF는 `source/` 에 넣으면 됩니다.

2. **변환 + 오디오 매칭 검증**

   ```bash
   python scripts/build_month.py --pdf "source/스타트잉글리쉬_2027년1월.pdf" --month 2027-01
   ```

   회차 수, 필수 항목, 오디오 누락·중복을 검사하고 `data/2027-01/lessons.json` 을 만듭니다.
   문제가 있으면 무엇이 빠졌는지 출력합니다(종료 코드 1).

   PDF에서 뽑을 수 없는 두 항목은 사람이 채웁니다(같은 폴더의 기존 lessons.json 값은 날짜 기준으로 그대로 이어받습니다).
   비어 있으면 어떤 회차를 채워야 하는지 알려 줍니다.

   | 필드 | 내용 | 예 |
   | --- | --- | --- |
   | `key_pattern` | 그 회차 핵심 문장의 재사용 틀 (`영어 : 한국어` 한 줄) | `Do you offer ~? : ~을 제공하시나요?` |
   | `similar_expressions` | 같은 틀로 만든 실용 예문 2~3개 (`{"en": ..., "ko": ...}`) | `Do you offer free delivery?` / `무료 배송을 제공하시나요?` |

3. **전체 검증**

   ```bash
   python scripts/verify_all.py
   ```

4. **올리기** — commit & push 하면 Streamlit Cloud가 자동으로 새 달을 읽습니다.

### 폴더·파일 이름 규칙

- 월 폴더: `data/YYYY-MM/` (예: `data/2027-01/`) — 폴더만 있으면 앱이 자동으로 인식합니다.
- 오디오: `Se<YYYYMM>_<DD>. 제목.mp3` (예: `Se202611_02. 오늘 저녁에 시간 있어요.mp3`)
  `DD`는 **그 달의 날짜**입니다. lessons.json의 `audio` 값으로 재생하므로 파일명이 규칙과 달라도
  `build_month.py`가 경고를 냅니다.

## 검증 결과 (2026-12-27 기준)

`python scripts/verify_all.py` → **모든 검사 통과 (2,502건)**

- 2026-11: 21회차 / 오디오 21개, 2026-12: 23회차 / 오디오 23개, 2027-01: 21회차 / 오디오 21개 — 누락·불일치 없음
- 모든 회차에 `key_pattern`(영어 : 한국어 형식)과 `similar_expressions` 2~3개가 채워져 있음
- 회차별 PDF 65개 생성: 모두 1쪽, 핵심 문장·대화·제목·핵심 패턴·비슷한 활용 표현이 JSON과 일치, 한글 폰트 내장 확인
- AppTest: 세 달 65회차를 모두 열어 예외 없음, 3번 항목이 `핵심 표현 & 비슷한 활용 표현`으로 표시되고 예전 `주요 단어와 표현`은 나오지 않음,
  오디오 플레이어·PDF 버튼 표시, 날짜 입력·이전·다음·월 변경 동작

## 자료 출처

구글 드라이브 `03_영어·학습/[영어 학습지]/스타트 잉글리쉬` (사용자 제공 스크립트 기반 학습지).
원본 PDF는 개인 학습자료라 저장소에 포함하지 않습니다(`.gitignore`).
