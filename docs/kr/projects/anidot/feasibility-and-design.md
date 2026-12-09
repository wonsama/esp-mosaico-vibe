# `anidot` — Baby-G / G-Shock 스타일 도트 애니메이션 뷰어 구현 가능성 검토 및 설계 초안

[한국어 문서 인덱스](../../README.md) | [전체 문서 인덱스](../../../README.md) | [하드웨어 스펙](../../workspace/hardware-and-modules.md)

> **문서 상태:** Draft v0.1 (구현 가능성 검토 완료 · 상세 기획/디자인 디벨롭 진행 예정)  
> **대상 앱:** `projects/anidot` (`ESP-Mosaico` / `esp32s31`)

---

## 1. 앱 개요 및 핵심 요구사항

- **앱 이름**: `anidot`
- **핵심 컨셉**: Baby-G / G-Shock 디지털 시계에서 보여지는 감성의 **도트(Dot) 애니메이션 뷰어**
- **주요 요구사항**:
  1. **도트 애니메이션 표현**: 레트로 LCD / LED 도트 매트릭스 스타일의 캐릭터·아이콘·이펙트 애니메이션 재생
  2. **개체(Object) 기반 모델**: 색상과 도트(DOT)를 독립된 개체 타입으로 정의하고, 각 개체에 애니메이션 동작(이동·프레임 전환·점멸 등)을 부가하는 구조
  3. **JSON 기반 관리·표현**: 씬(Scene), 팔레트, 도트 개체, 동작 규칙을 JSON 포맷으로 직렬화해 관리·재사용
  4. **`gemini-api` 자동 생성 연동**: 프로토타입 구축 후 자연어 프롬프트로 `anidot` JSON을 자동 생성·검증하는 워크플로우 연동

---

## 2. 구현 가능성 검토 (Feasibility Analysis)

**결론: ESP-Mosaico 하드웨어 및 현재 워크스페이스 스택에서 매우 높은 완성도로 구현 가능합니다.**

| 검토 영역 | 판정 | 기술적 근거 및 적합성 |
| :--- | :--- | :--- |
| **디스플레이·렌더링 성능** | **매우 적합** | `ESP32-S31`(320 MHz) + `16 MB PSRAM` + `480×480` RGB565 QSPI AMOLED(`CO5300`). `16×16`~`32×32` 논리 도트 그리드를 정수 배율로 확대해 30~60 fps 렌더링 시 CPU·내부 RAM 부하가 극히 낮음 |
| **포터블 C 엔진 + JSON 파싱** | **매우 적합** | ESP-IDF 6.2 + `espressif/cjson` 조합으로 단말 내 JSON 파싱 검증 완료. 렌더링·애니메이션 엔진(`anidot_engine.c`)을 포터블 C로 작성하면 PC 시뮬레이터(`gsp-sim`)와 실물 단말이 100% 동일한 동작을 공유 |
| **스토리지 및 프리셋 확장** | **적합** | 1단계는 펌웨어 내장 JSON 프리셋으로 경량 구현, 2단계에서 `128 MB SPI NAND` 영구 저장 및 BLE/Wi-Fi/USB 외부 JSON 주입으로 자연스럽게 확장 가능 |
| **`gemini-api` 자동 생성** | **매우 적합** | Gemini API의 **Structured Output(`response_schema` JSON Schema 강제)**을 활용하면 구문 오류 없는 `anidot` JSON을 안정적으로 생성 가능 |
| **전력·메모리 안정성** | **우수** | 프로토타입 단계에서는 FreeType 및 상시 Wi-Fi/BLE 없이 순수 GSP 캔버스만으로 동작 가능해 내부 DMA SRAM 여유가 넉넉하고 저배터리 브라운아웃 리스크가 낮음 |

---

## 3. 권장 시스템 아키텍처

```mermaid
flowchart LR
    PROMPT["자연어 프롬프트\n(예: 점프하는 고양이)"]
    GEMINI["Gemini API\n(Structured Output / JSON Schema)"]
    VALID["호스트 검증·변환기\ntools/anidot_gen.py\n(스키마·좌표·상한 체크)"]
    JSON["anidot Scene JSON\n(presets/*.json)"]
    SIM["PC 시뮬레이터\ngsp-sim\n(즉시 시각 프리뷰)"]
    MCU["ESP-Mosaico 단말\nprojects/anidot\n(cJSON + anidot_engine + GSP 캔버스)"]

    PROMPT --> GEMINI --> VALID --> JSON
    JSON --> SIM
    JSON -->|"내장 프리셋 / (추후) NAND·BLE·Wi-Fi"| MCU
```

### 아키텍처 핵심 결정
1. **프레임워크**: `GSP` + `gsp-sim` (RGB565 커스텀 캔버스) 우선 채택 — PC에서 즉시 프리뷰하고 동일 C 소스로 단말 빌드.
2. **Gemini 호출 위치**: API 키 보안, 네트워크 의존성, 단말 배터리 전력을 고려해 **호스트 CLI(또는 추후 컴패니언 앱/웹)**에서 JSON을 생성·검증한 뒤 단말로 전달하는 구조를 권장.
3. **LLM 생성 품질 최적화**: 대형 그리드의 프레임별 비트맵 덤프 대신 **소형 도트 개체(5×5~12×12) + 선언적 모션(Behavior)** 조합으로 설계해 Gemini가 형태 붕괴 없이 일관된 애니메이션을 생성하도록 유도.

---

## 4. `anidot` JSON 데이터 모델 초안 (v0.1 Draft)

### 4.1 설계 원칙 (개체 + 액터 + 동작 분리)
- **`canvas`**: 논리 도트 해상도(`width × height`), FPS, 테마(`lcd_classic` / `oled_neon`), 도트 형태(`square` / `round` / `lcd_segment`), 도트 간격(`gap`)
- **`palette`**: 1문자 키(`"1"`, `"2"`, …)와 `#RRGGBB` 색상 매핑 (`"."`은 투명/꺼진 도트)
- **`objects` (개체 타입 정의)**:
  - `sprite`: 문자열 행 배열로 표현된 1개 이상의 도트 프레임 (LLM 가독성·정확도 최상)
  - `primitive`: `dot`, `line`, `rect`, `circle`, `dot_text` 등 기하 도형 개체
- **`actors` (씬 배치 및 애니메이션 부여)**:
  - 특정 `object_id`를 씬 좌표`(x, y)`·레이어(`z`)에 인스턴스화하고, 색상 오버라이드(`tint`)와 `behaviors` 배열을 부착
  - 지원 후보 `behavior`: `frame_cycle`(프레임 순환), `move`(경로/속도/왕복), `bounce`(상하 탄성), `blink`(점멸), `color_shift`(팔레트 순환), `scroll`(무한 스크롤), `flip`(좌우/상하 반전)

### 4.2 예시 JSON (`cat_jump.json`)

```json
{
  "schema_version": 1,
  "id": "cat_jump_01",
  "name": "Jumping Cat",
  "canvas": {
    "width": 16,
    "height": 16,
    "fps": 12,
    "theme": "lcd_classic",
    "dot_shape": "square",
    "bg_color": "#9BBC0F",
    "off_dot_color": "#8BAC0F"
  },
  "palette": {
    "1": "#0F380F",
    "2": "#306230",
    "3": "#FF4D8D"
  },
  "objects": [
    {
      "id": "cat",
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
        ],
        [
          "1...1..",
          "11111..",
          "12121..",
          "111111.",
          ".1111..",
          "1.....1"
        ]
      ]
    },
    {
      "id": "heart",
      "type": "sprite",
      "size": [5, 4],
      "frames": [
        [
          ".3.3.",
          "33333",
          ".333.",
          "..3.."
        ]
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
    },
    {
      "id": "floating_heart",
      "object_id": "heart",
      "x": 10,
      "y": 2,
      "z": 2,
      "behaviors": [
        { "type": "blink", "on_frames": 6, "off_frames": 4 },
        { "type": "move", "dx": 0, "dy": -1, "step_frames": 6, "range": 2, "mode": "pingpong" }
      ]
    }
  ]
}
```

### 4.3 단말 안전 리소스 상한 (권장)

| 항목 | 권장 상한 | 비고 |
| :--- | :--- | :--- |
| 논리 캔버스 크기 | 최대 `32 × 32` (권장 `16 × 16` / `24 × 24`) | `16×16` 기준 480×480 R60 안전 영역(`352×352`)에서 도트당 `22×22 px` 정수 배율 |
| 팔레트 색상 수 | 최대 `16`색 | 1문자 키(`1`~`9`, `A`~`G`)로 직관적 매핑 |
| `objects` 개수 | 최대 `16`개 (개체당 프레임 최대 `16`) | 정적/PSRAM 풀로 단편화 방지 |
| `actors` 개수 | 최대 `32`개 (액터당 `behaviors` 최대 `6`) | 60 fps에서도 연산량 극소 |
| 단일 JSON 크기 | 최대 `16 KB` | `cJSON` 파싱 메모리 및 추후 BLE/Wi-Fi 전송 효율 확보 |

---

## 5. 표현 스타일 · UI/UX 디벨롭 후보

1. **R60 라운드 코너 대응 레이아웃**
   - 480×480 화면 네 모서리의 물리적 R60 라운드 영역을 피해 중앙 안전 영역(`352×352` 또는 `360×360`)에 도트 매트릭스를 배치하고, 외곽은 Baby-G 스타일 베젤/인디케이터(선택)로 활용.
2. **디스플레이 테마 2종**
   - **`LCD Classic`**: 연녹/아이스블루/실버 LCD 배경 + 꺼진 도트 고스트 격자 + 미세 픽셀 그림자 (Baby-G/G-Shock 감성 극대화)
   - **`OLED Neon`**: 순수 검정(`#000000`) 배경 + 고채도 컬러 발광 도트 (AMOLED 명암비·절전 최적화)
3. **단말 인터랙션**
   - 좌/우 스와이프(또는 짧은 탭): 프리셋 애니메이션 전환
   - 롱터치(700 ms+): 설정 오버레이 (테마 전환, 재생/일시정지, 배속, 프리셋 정보)
   - *(선택)* `BMI270` 6축 IMU 흔들기(Shake) 감지 시 특별 리액션 애니메이션 트리거
   - *(선택)* 상/하단 3×5 도트 숫자 미니 시계·배터리 표시 토글

---

## 6. 단계별 로드맵 및 디벨롭 결정 사항

### 단계별 구현 로드맵
1. **Phase 1 — 기획·스키마 확정 (현재 디벨롭 단계)**: 그리드 규격, 개체/동작 스펙, UI/테마 시안 확정
2. **Phase 2 — 프로토타입 뷰어 (`projects/anidot`)**: `mosaico.py project init anidot` + 포터블 C 도트 엔진 + `cJSON` 파서 + 내장 프리셋 3~5종 + `gsp-sim` 시뮬레이터 및 실기 검증
3. **Phase 3 — `gemini-api` 자동 생성기 (`tools/anidot_gen.py`)**: JSON Schema 기반 Structured Output 호출 + 자동 스키마/좌표 검증 + 시뮬레이터 즉시 프리뷰 파이프라인
4. **Phase 4 — 확장 (선택)**: SPI NAND 프리셋 저장, BLE/Wi-Fi/웹 에디터를 통한 실시간 JSON 푸시, IMU 인터랙션

### 다음 디벨롭 시 확정할 항목 (Open Questions)

| 항목 | 선택지 / 검토 포인트 | 결정 상태 |
| :--- | :--- | :--- |
| **기본 논리 그리드 크기** | `16×16` (클래식 Baby-G) vs `24×24` (디테일) vs JSON별 가변(`8~32`) | 미정 |
| **기본 테마 구성** | `LCD Classic` + `OLED Neon` 2종 모두 지원 여부 | 미정 |
| **개체 타입 1차 범위** | `sprite`(비트맵) + `primitive`(`dot`/`line`/`rect`/`circle`/`dot_text`) 중 1차 필수 범위 | 미정 |
| **동작(Behavior) 1차 범위** | `frame_cycle`, `move`, `bounce`, `blink`, `color_shift`, `scroll` 외 추가 필요 동작 | 미정 |
| **JSON 주입 방식** | 1단계 펌웨어 내장(컴파일 포함) vs 2단계 BLE/Wi-Fi/웹/USB 동적 주입 시점 | 미정 |
| **시계·센서 부가 기능** | 미니 도트 시계 오버레이, `BMI270` 흔들기 리액션, 햅틱/사운드 포함 여부 | 미정 |
| **`gemini-api` 사용 형태** | 로컬 Python CLI(`tools/anidot_gen.py`) vs 로컬 웹 프리뷰 UI | 미정 |
