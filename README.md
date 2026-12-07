# 📘 스타트 잉글리시 (Start English)

매달 받는 **스타트 잉글리시** 학습지(PDF)와 회화 오디오(mp3)를 한 화면에서 학습하는 Streamlit 앱입니다.
달마다 새 자료 폴더만 추가하면 **앱 코드를 고치지 않고** 목록에 새 달이 나타납니다.

- 현재 수록: **2026년 11월 21회차 · 2026년 12월 23회차 (총 44회차)**
- 배포: [Streamlit Cloud에서 바로 배포하기](https://share.streamlit.io/deploy?repository=nest-ryu/start-english&branch=main&mainModule=app.py)

## 화면에서 할 수 있는 것

| 기능 | 설명 |
| --- | --- |
| 월 선택 | `2026-12`, `2026-11` … 최신 달이 기본 |
| 날짜 입력 | `12` 입력 후 Enter → 그 달 12일 회차로 이동(입력창은 자동으로 비워짐). `12일`, `12월 12일`, `12/12` 형식도 인식 |
| ⏮ 이전 / ⏭ 다음 | 그 달의 회차를 차례로 이동 |
| 오디오 | 제목 바로 아래에서 회화 mp3 재생 |
| 본문 | 핵심 문장 → 전체 대화(영어·한국어) → 주요 단어와 표현 → 학습 포인트 |
| 학습지 PDF | 지금 회차를 인쇄용 A4 PDF로 내려받기(흰 바탕·연한 구분선, 나눔고딕 내장) |
| 학습 체크 | 오늘의 학습 체크 3항목 진행률 |
| 전체 회차 | 이 달의 회차 목록에서 바로 이동 |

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
│   └── 2026-12/
│       ├── lessons.json        # 12월 23회차
│       └── audio/              # Se202612_01. 우리는 서로 알고 지낸 지 몇 년 됐어요.mp3 …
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

## 검증 결과 (2026-12-07 기준)

`python scripts/verify_all.py` → **모든 검사 통과 (1,212건)**

- 2026-11: 21회차 / 오디오 21개, 2026-12: 23회차 / 오디오 23개 — 누락·불일치 없음
- 회차별 PDF 44개 생성: 핵심 문장·대화·제목이 JSON과 일치, 한글 폰트 내장 확인
- AppTest: 두 달 44회차를 모두 열어 예외 없음, 오디오 플레이어·PDF 버튼 표시, 날짜 입력·이전·다음·월 변경 동작

## 자료 출처

구글 드라이브 `03_영어·학습/[영어 학습지]/스타트 잉글리쉬` (사용자 제공 스크립트 기반 학습지).
원본 PDF는 개인 학습자료라 저장소에 포함하지 않습니다(`.gitignore`).
