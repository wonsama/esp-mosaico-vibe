# `anidot` Scene JSON Specification (v1)

[한국어 문서 인덱스](../../README.md) | [퀵스타트 가이드](quickstart.md) | [구현 가능성 및 설계](feasibility-and-design.md) | [브라우저 프리뷰](anidot-preview.html) | [JSON Schema](anidot.schema.json)

> 이 문서는 **LLM 프롬프트 주입**, **JSON 검증기(`tools/validate_anidot.py`)**, **HTML5 프리뷰([anidot-preview.html](anidot-preview.html))**, 그리고 향후 **ESP-Mosaico C 엔진(`anidot_engine.c`)**이 공유하는 `anidot` Scene JSON **단일 기준 명세(Single Source of Truth)**입니다.

---

## 1. 하드 리미트 (MCU / Validator 필수 제약)

생성되는 모든 `anidot` JSON은 아래 상한을 반드시 지켜야 합니다.

| 항목 | 제한 | 비고 |
| :--- | :--- | :--- |
| `schema_version` | `1` (정수) | 현재 유일 지원 버전 |
| `canvas.width` / `canvas.height` | `1 ~ 48` (정수) | 권장 해상도: `16×16`, `24×24`, `48×48` |
| `canvas.fps` | `1 ~ 60` (숫자) | 권장: `8 ~ 14` |
| `palette` 키 수 | 최대 `16`개 | 키는 반드시 `"."`과 공백이 아닌 **1글자** (`"1"~"9"`, `"A"~"G"`), 값은 `#RRGGBB` |
| `objects` 개수 | `1 ~ 16`개 | 각 `id`는 고유 문자열 |
| `objects[].frames` 개수 | `1 ~ 96`개 | 모든 프레임 행 수 == `size[1]`, 모든 행 문자열 길이 == `size[0]` |
| `actors` 개수 | `0 ~ 32`개 | 모든 `object_id`는 `objects[]`에 실존해야 함 |
| `actors[].behaviors` 개수 | 최대 `6`개 | 1차 지원 4종만 사용 |
| Minified JSON 바이트 크기 | 최대 **`262,144` B (`256 KB`)** | 공백 제거(`JSON.stringify`) 기준 (단말 SPI NAND 최대 `20`슬롯 저장) |

---

## 2. 루트 JSON 구조

```json
{
  "schema_version": 1,
  "id": "unique_snake_case_id",
  "name": "Human Readable Title",
  "canvas": { ... },
  "palette": { "1": "#RRGGBB", ... },
  "clock": { ... },
  "objects": [ ... ],
  "actors": [ ... ]
}
```

### 2.1 `canvas` (필수)

| 필드 | 타입 | 허용값 / 기본값 | 설명 |
| :--- | :--- | :--- | :--- |
| `width`, `height` | `integer` | `1 ~ 48` (필수) | 논리 도트 그리드 해상도 |
| `fps` | `number` | `1 ~ 60` (기본 `12`) | 1초당 `tick` 진행 횟수 |
| `theme` | `string` | `"color_matrix"` \| `"lcd_classic"` \| `"lcd_ice"` \| `"oled_neon"` | 프리뷰/단말 테마 힌트 |
| `dot_shape` | `string` | `"square"` \| `"round"` \| `"lcd_segment"` | 물리 도트 렌더링 형태 |
| `gap` | `integer` | `0 ~ 8` (선택) | 도트 간격(px). `48×48`은 `1`, `24×24`는 `2`, `16×16`은 `3~4` 권장 |
| `full_bleed` | `boolean` | `true` \| `false` (기본 `false`) | `true` 시 `480×480` 전체 채움(`48×48` 권장), `false` 시 R60 안전 영역(`360×360`) |
| `bg_color` | `string` | `#RRGGBB` (선택) | 디스플레이 배경색 |
| `off_dot_color` | `string` | `#RRGGBB` (선택) | 꺼진 도트(고스트 격자) 색상 |

### 2.2 `palette` (필수)
- Key: `"."`과 공백(`" "`)을 제외한 정확히 **1글자** (`"1"~"9"`, `"A"~"G"`).
- Value: 6자리 HEX 색상 `"#RRGGBB"`.
- `"."`은 항상 **투명(꺼진 도트)**을 의미하며 `palette`에 정의하지 않습니다.

### 2.3 `objects` (필수, 1~16개)
현재 1차 스펙은 `type: "sprite"`만 지원합니다.

```json
{
  "id": "hero",
  "type": "sprite",
  "size": [7, 6],
  "frames": [
    [
      "1...1..",
      "11111..",
      "12121..",
      "11111.1",
      ".11111.",
      ".1...1."
    ]
  ]
}
```

- **엄격 제약**:
  - `frames.length >= 1` (`<= 16`)
  - 각 `frame.length === size[1]`
  - 각 `frame[row].length === size[0]`
  - 행 문자열의 모든 문자는 `"."`, `" "`, 또는 `palette`에 정의된 1글자 키여야 합니다.

### 2.4 `actors` (필수, 0~32개)
`z` 오름차순(동일 `z`는 배열 순서)으로 논리 그리드에 합성됩니다.

| 필드 | 타입 | 설명 |
| :--- | :--- | :--- |
| `id` | `string` | 액터 식별자 |
| `object_id` | `string` | `objects[]`에 정의된 `id` 참조 (필수) |
| `x`, `y` | `integer` | 초기 좌상단 논리 그리드 좌표 |
| `z` | `integer` | 레이어 깊이 (낮을수록 뒤, 높을수록 앞) |
| `flip_x`, `flip_y` | `boolean` | 좌우/상하 반전 (선택) |
| `palette_map` | `object` | 팔레트 키 치환 맵 (예: `{"3": "5"}`, 선택) |
| `tint` | `string` | 단일 `#RRGGBB` 색상 강제 덮어쓰기 (선택) |
| `behaviors` | `array` | 아래 4종 동작 객체 배열 (최대 6개) |

#### 지원 `behaviors` 4종 (정수 `tick` 기반 결정론적 평가)
1. **`frame_cycle`**: `{ "type": "frame_cycle", "interval_frames": 3, "loop": true }`
   - `interval_frames` 틱마다 다음 프레임으로 전환 (`loop: false`면 마지막 프레임 유지).
2. **`move`**: `{ "type": "move", "dx": -1, "dy": 0, "step_frames": 2, "range": 48, "mode": "wrap" }`
   - `mode`: `"pingpong"` (왕복) | `"loop"` (리셋 반복) | `"wrap"` (그리드 경계 래핑 무한 스크롤) | `"clamp"` (1회 이동 후 정지).
3. **`bounce`**: `{ "type": "bounce", "axis": "y", "amplitude": 2, "period_frames": 12, "phase_frames": 0 }`
   - `axis: "y"`는 바닥 기준 위로 튀는 `-round(|sin| * amp)`, `axis: "x"`는 좌우 진동 `round(sin * amp)`.
4. **`blink`**: `{ "type": "blink", "on_frames": 6, "off_frames": 4, "phase_frames": 0 }`
   - 주기 `on_frames + off_frames` 중 `on_frames` 동안만 표시.

### 2.5 `clock` (선택 — Stage 2 물리 `480×480` 시계 오버레이)
생략하거나 `enabled: false`이면 표시하지 않습니다.

| 필드 | 허용값 / 기본값 | 설명 |
| :--- | :--- | :--- |
| `enabled` | `boolean` (기본 `false`) | 시계 표시 여부 |
| `position` | `"1h"` \| `"5h"` \| `"7h"` \| `"11h"` \| `"center"` | R60 안전 인셋(`28px`) 배치 5종 |
| `size` | `"sm"` \| `"md"` \| `"lg"` | 소·중·대 3종 |
| `background` | `"opaque"` \| `"translucent"` \| `"transparent"` | 불투명 / 반투명 / 투명 |
| `frame` | `"none"` \| `"style_1"` \| `"style_2"` \| `"style_3"` | 없음 / G-Shock 8각 / 픽셀 이중선 / HUD 브래킷 |
| `format` | `"12h"` \| `"24h"` | 12시간제 / 24시간제 |
| `time_format` | 토큰 문자열 (기본 `"HH:mm"` / `"A hh:mm"`) | `HH`/`H`, `hh`/`h`, `mm`/`m`, `ss`/`s`, `A` 자유 조합 |
| `blink_colon` | `boolean` (기본 `true`) | `:` 1초 주기 점멸 (500ms ON/OFF) |
| `show_weekday` | `boolean` (기본 `true`) | 요일 표시 여부 |
| `weekday_lang` | `"en"` \| `"ko"` | 영문(`SUN`~`SAT`) / 한국어(`일`~`토` 8×9 도트) |
| `show_date` | `boolean` (기본 `true`) | 날짜 표시 여부 |
| `date_format` | 토큰 문자열 (기본 `"MM/DD"`) | `YYYY`/`YY`, `MM`/`M`, `DD`/`D` 조합 |
| `bg_color` / `text_color` / `accent_color` | `#RRGGBB` (선택) | 미지정 시 `canvas.theme`에 맞춰 자동 적용 |

---

## 3. 생성 모드 선택 기준 (방식 A vs 방식 B+A)

| 입력 조건 | 권장 모드 | 동작 방식 |
| :--- | :--- | :--- |
| **`16×16` ~ `24×24`** 또는 **순수 텍스트 / YouTube 링크 직접 분석** | **방식 A (`direct`)** | LLM(Gemini Structured Output)이 `anidot-spec.md`와 `anidot.schema.json`을 참조해 전체 Scene JSON을 직접 생성 *(공개 YouTube URL은 `start_offset`/`end_offset` 네이티브 클리핑 지원)* |
| **`48×48` (또는 `32×32+`) + 참조 이미지 / YouTube 링크 / 로컬 영상** | **방식 B+A (`hybrid`)** | **0단계(영상 입력 시)**: `tools/video_to_frames.py`(`yt-dlp` + `ffmpeg`)가 지정 구간(`--start`~`--end`)에서 N장 키프레임 PNG 추출 + 중앙/지정 크롭<br>**1단계(방식 B)**: `tools/image_to_sprite.py`가 전경 크롭·배경 투명화(또는 `--full-frame`)·최대 10~14색 양자화로 픽셀 정확한 멀티프레임 `sprite` 추출<br>**2단계(방식 A)**: 추출된 `sprite` 메타데이터·팔레트와 참조 프레임을 LLM에 전달해 배경 타일·이펙트·`actors`/`behaviors`/`clock`을 조립하고 최종 병합 *(YouTube 다운로드 불가 시 `--mode auto`에서 네이티브 방식 A로 자동 폴백)* |

> CLI(`tools/anidot_gen.py`)는 `--mode auto`가 기본이며, `--image`, `--youtube`, `--video` 입력과 `--mode direct` / `--mode hybrid` 옵션을 모두 지원합니다.

---

## 4. LLM 도트 아트 작성 베스트 프랙티스

1. **풀프레임 덤프 금지**: `48×48` 전체 배경을 매 프레임 반복하지 말고, 배경은 `16×H` 또는 `24×H` 타일로 1프레임만 만든 뒤 `actors` 2~3개를 나란히 배치하고 `move(dx: -1, mode: "wrap")`으로 무한 스크롤하세요.
2. **동기화 루프 설계**: 여러 레이어가 함께 스토리를 진행할 때 `frames.length × interval_frames`가 동일하도록 맞추면 루프가 어긋나지 않습니다.
3. **홀수 대칭 원칙**: 원형 마법진·얼굴·아이콘 등 좌우 대칭 개체는 홀수 크기(예: `13×13`, `35×35`, `43×43`)를 사용하면 중앙 축이 정확히 맞습니다.
4. **R60 안전 영역 고려**: `full_bleed: true`일 때도 주인공 캐릭터와 시계는 네 모서리 60px 라운드 커팅을 피해 중앙(`x, y ∈ [6..42]` 수준)에 배치하세요.
5. **팔레트 절약 (하이브리드 모드)**: 방식 B 추출 시 팔레트를 최대 `10~12`색으로 제한해 나머지 `4~6`색 슬롯을 배경·불꽃·반짝임 이펙트에 할당하세요.

---

## 5. 최소 골든 예시 (`16×16`)

```json
{
  "schema_version": 1,
  "id": "golden_cat_16",
  "name": "Golden Cat",
  "canvas": {
    "width": 16,
    "height": 16,
    "fps": 12,
    "theme": "lcd_classic",
    "dot_shape": "square",
    "gap": 3,
    "full_bleed": false,
    "bg_color": "#9BBC0F",
    "off_dot_color": "#8BAC0F"
  },
  "palette": {
    "1": "#0F380F",
    "2": "#306230",
    "3": "#D92662"
  },
  "clock": {
    "enabled": true,
    "position": "1h",
    "size": "sm",
    "background": "translucent",
    "frame": "style_1",
    "format": "24h",
    "time_format": "HH:mm",
    "show_weekday": true,
    "weekday_lang": "en",
    "show_date": true,
    "date_format": "MM/DD",
    "blink_colon": true
  },
  "objects": [
    {
      "id": "cat",
      "type": "sprite",
      "size": [7, 6],
      "frames": [
        ["1...1..", "11111..", "12121..", "11111.1", ".11111.", ".1...1."],
        ["1...1..", "11111..", "12121..", "111111.", ".1111..", "1.....1"]
      ]
    }
  ],
  "actors": [
    {
      "id": "main_cat",
      "object_id": "cat",
      "x": 4,
      "y": 9,
      "z": 1,
      "behaviors": [
        { "type": "frame_cycle", "interval_frames": 3, "loop": true },
        { "type": "bounce", "axis": "y", "amplitude": 2, "period_frames": 12 }
      ]
    }
  ]
}
```
