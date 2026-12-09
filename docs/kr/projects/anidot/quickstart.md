# `anidot` 커맨드 퀵스타트 가이드

[한국어 문서 인덱스](../../README.md) | [공식 JSON 명세 (`anidot-spec`)](anidot-spec.md) | [구현 가능성 및 설계](feasibility-and-design.md) | [브라우저 프리뷰](anidot-preview.html)

텍스트 프롬프트, 참조 이미지, YouTube 링크, 로컬 영상 파일에서 [`anidot-spec.md`](anidot-spec.md) 준수 Scene JSON v1을 생성·검증하고 [`anidot-preview.html`](anidot-preview.html)에서 바로 확인하는 실전 퀵스타트입니다.

---

## 1. 사전 준비 (최초 1회)

로컬 ESP-IDF 가상환경에 이미지/영상 추출 도구(`pillow`, `numpy`, `yt-dlp`)와 Homebrew `ffmpeg`가 이미 설치되어 있습니다. 편의를 위해 셸에 Python 경로 변수를 잡아두면 짧게 실행할 수 있습니다.

```fish
# fish 셸 기준 (zsh/bash는 export IDF_PY=...)
set -gx IDF_PY /Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python
```

### 라이브 Gemini API 호출 시 추가 설정 (`anidot_gen.py`)
```fish
# 1) 최신 google-genai SDK (>= 3.5.0) 설치
$IDF_PY -m pip install -U google-genai

# 2) API 키 설정 (fish)
set -gx GEMINI_API_KEY "YOUR_GEMINI_API_KEY"
```

> **Tip:** API 키 없이 채팅창에서 바로 생성하려면 워크스페이스 스킬 `/anidot-gen`을 호출해 프롬프트·이미지·YouTube 링크를 전달하세요.

---

## 2. 상황별 퀵스타트 커맨드

### ① 순수 텍스트 프롬프트 (`16×16` ~ `24×24`, 방식 A `direct` 자동 선택)
```fish
$IDF_PY docs/kr/projects/anidot/tools/anidot_gen.py \
  --prompt "Baby-G 스타일로 초록 LCD 위에서 하트를 띄우며 점프하는 고양이" \
  --grid 16x16 \
  --theme lcd_classic \
  --out /tmp/cat_16.json \
  --ascii
```

### ② 참조 이미지 → `48×48` 캐릭터 씬 (방식 B+A `hybrid` 자동 선택)
참조 이미지에서 캐릭터 도트와 팔레트를 정확히 추출(방식 B)한 뒤, Gemini(`gemini-4-hydrogen`)가 배경 타일·이펙트·모션·시계를 조립(방식 A)합니다.
```fish
$IDF_PY docs/kr/projects/anidot/tools/anidot_gen.py \
  --prompt "시골 배경에서 귀엽게 뛰는 캐릭터 애니메이션" \
  --image /path/to/character_ref.png \
  --grid 48x48 \
  --sprite-max-size 34x34 \
  --sprite-colors 10 \
  --out /tmp/char_48.json \
  --ascii
```
*(키프레임 이미지 여러 장을 주려면 `--image frame1.png frame2.png frame3.png`처럼 공백으로 나열합니다.)*

### ③ YouTube 링크 + 구간 지정 (`--youtube`, `--start`, `--end`, `--frames`)
`yt-dlp` + `ffmpeg`로 지정 구간만 경량 추출한 뒤 `48×48` 멀티프레임 도트 씬을 생성합니다. (`yt-dlp` 다운로드가 불가한 경우 `--mode auto`에서 Gemini 네이티브 YouTube URL 클리핑 방식 A로 자동 폴백됩니다.)

```fish
# A) 얼굴·표정 클로즈업 풀프레임 (예: 쿠리만쥬 10.5초~13초 4프레임)
$IDF_PY docs/kr/projects/anidot/tools/anidot_gen.py \
  --youtube "https://www.youtube.com/watch?v=5dTRQblIt-Q" \
  --start 10.5 --end 13.0 --frames 4 \
  --full-frame \
  --prompt "쿠리만쥬가 캬~ 하고 감탄하는 표정 클로즈업" \
  --grid 48x48 \
  --clock-position 1h --clock-lang ko \
  --out /tmp/kurimanju_yt.json \
  --ascii

# B) 캐릭터만 추출 + 배경/이펙트 조립 (16:9 중앙 정사각형 크롭 기본 적용)
$IDF_PY docs/kr/projects/anidot/tools/anidot_gen.py \
  --youtube "https://www.youtube.com/watch?v=kzAfNg6pAvI" \
  --start 0 --end 4 --frames 4 \
  --prompt "파스텔 초원에서 뛰어다니는 우사기" \
  --grid 48x48 \
  --sprite-colors 10 \
  --out /tmp/usagi_yt.json \
  --ascii
```

### ④ 로컬 영상 파일 (`--video`)
```fish
$IDF_PY docs/kr/projects/anidot/tools/anidot_gen.py \
  --video /path/to/clip.mp4 \
  --start 0:11 --end 0:13.5 --frames 4 \
  --full-frame \
  --prompt "클로즈업 표정 변화 장면" \
  --grid 48x48 \
  --out /tmp/local_clip.json
```

### ⑤ API 키 없이 로컬 추출·양자화·검증만 테스트 (`--dry-run`)
Gemini API를 호출하지 않고 영상 프레임 추출 → 도트 양자화 → `anidot` 스켈레톤 JSON 생성·검증까지 바로 테스트할 수 있습니다.
```fish
$IDF_PY docs/kr/projects/anidot/tools/anidot_gen.py \
  --youtube "https://www.youtube.com/watch?v=5dTRQblIt-Q" \
  --start 10.5 --end 13.0 --frames 4 --full-frame \
  --prompt "dry-run 테스트" \
  --grid 48x48 --dry-run \
  --out /tmp/dryrun_test.json --ascii
```

---

## 3. 개별 유틸리티 단독 사용 치트시트

단계별로 결과를 먼저 눈으로 확인하고 싶을 때 각 도구를 따로 실행할 수 있습니다.

```fish
# 1) 영상/YouTube에서 PNG 키프레임만 먼저 뽑아 크롭 결과 확인
python3 docs/kr/projects/anidot/tools/video_to_frames.py \
  --youtube "https://www.youtube.com/watch?v=5dTRQblIt-Q" \
  --start 10.5 --end 13.0 --frames 4 --center-crop \
  --out-dir /tmp/yt_frames

# 2) 추출한 PNG를 도트 스프라이트 프래그먼트로만 변환해 ASCII 확인
$IDF_PY docs/kr/projects/anidot/tools/image_to_sprite.py \
  --image /tmp/yt_frames/frame_01.png /tmp/yt_frames/frame_02.png \
  --id hero --size 48x48 --max-colors 14 --bg-mode none --no-crop \
  --out /tmp/hero_fragment.json --ascii

# 3) 완성된 Scene JSON 규격 검증 + 경미한 포맷 자동 보정(--auto-fix)
python3 docs/kr/projects/anidot/tools/validate_anidot.py \
  /tmp/kurimanju_yt.json --auto-fix --write --ascii
```

---

## 4. 주요 CLI 옵션 요약 (`anidot_gen.py`)

| 옵션 | 기본값 | 설명 |
| :--- | :--- | :--- |
| `--mode` | `auto` | `auto` (`>=32×32`+시각참조 시 `hybrid`, 그 외 `direct`) / `direct`(방식 A) / `hybrid`(방식 B+A) |
| `--grid` | `48x48` | 논리 캔버스 크기 (`1x1` ~ `48x48`, 예: `16x16`, `24x24`, `48x48`) |
| `--model` | `gemini-4-hydrogen` | Gemini 모델명 (`gemini-4-hydrogen`, `gemini-4-argon`, `gemini-4-neon` 등) |
| `--youtube` / `--video` | 없음 | 공개 YouTube URL 또는 로컬 영상 파일 경로 |
| `--start` / `--end` / `--frames` | `0` / `+2.5s` / `4` | 영상 클립 시작·종료 시각(초 또는 `MM:SS`) 및 추출 프레임 수(`1~16`) |
| `--full-frame` | `false` | 배경 제거 없이 `grid` 크기 전체를 최대 14색으로 도트화 *(클로즈업 컷 추천)* |
| `--crop x,y,w,h` | 중앙 정사각형 | 영상에서 특정 픽셀 영역만 정밀 크롭 *(해제는 `--no-center-crop`)* |
| `--bg-mode` / `--bg-tolerance` | `auto` / `34` | `auto`(알파 우선, 없으면 외곽 경계 BFS 플러드필) / `alpha` / `corner` / `none` |
| `--clock-position` / `--clock-lang` | `1h` / `ko` | 시계 위치(`1h`/`5h`/`7h`/`11h`/`center`) 및 요일 언어(`ko`/`en`), 제거는 `--no-clock` |
| `--dry-run` | `false` | Gemini API 호출 없이 로컬 추출·양자화·검증 스켈레톤만 생성 |

---

## 5. 브라우저 프리뷰에서 바로 확인하기

1. [`docs/kr/projects/anidot/anidot-preview.html`](anidot-preview.html)을 브라우저로 엽니다(`file://` 직접 열기 지원).
2. 생성된 `/tmp/*.json` 파일을 브라우저 창에 **드래그&드롭**하거나 우측 패널의 **열기** 버튼으로 불러옵니다.
3. 우측 패널에서 **테마(`Color Matrix`/`LCD Classic`/`OLED Neon`)**, **도트 모양**, **R60 마스크**, **시계 오버레이(위치·크기·배경·프레임·포맷·언어)**를 실시간 조정한 뒤 **저장**으로 최종 JSON을 내려받습니다.

---

## 6. 자주 겪는 문제 해결

- **`Pillow and numpy are required`**: 기본 `python3` 대신 `$IDF_PY`(`/Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python`)로 실행하세요.
- **캐릭터 안쪽 흰색(눈·치아·흰 귀)이 투명(`.`)으로 빠질 때**: `--bg-tolerance 20`으로 낮추거나, 클로즈업 컷이라면 `--full-frame`(`--bg-mode none`)을 사용하세요.
- **YouTube 다운로드가 차단/실패할 때**: 공개 영상인지 확인하고, 프록시/제한 환경에서는 `--mode auto`의 Gemini 네이티브 YouTube 폴백 또는 로컬 `--video` / PNG 캡처 입력을 사용하세요.
