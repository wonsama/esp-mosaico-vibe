# `anidot` 단말 앱 & 안드로이드 앱 설계서

[한국어 문서 인덱스](../../README.md) | [anidot 스펙 (v1)](anidot-spec.md) | [퀵스타트 가이드](quickstart.md) | [브라우저 프리뷰](anidot-preview.html)

> ESP-Mosaico 단말(`projects/anidot`)과 Android 제어 앱(`projects/anidot-android`, 패키지 `dev.wonsama.anidot`)의 통합 아키텍처, BLE GATT 전송 프로토콜, UI/UX 및 Gemini 생성 파이프라인 설계 문서입니다.

---

## 1. 시스템 구성 개요

```mermaid
flowchart LR
    subgraph Android["Android 앱 (dev.wonsama.anidot)"]
        Editor["탭1: 만들기<br/>JSON / 설정 양방향 편집<br/>+ Gemini 생성 (Mode A / B+A)"]
        Viewer["탭2: 보기<br/>프리뷰 / 저장목록 / 전체화면"]
        BleClient["AnidotBleManager<br/>MTU 512 / zlib+CRC32 청크 / TIME_SYNC"]
        Editor --> Viewer --> BleClient
    end

    subgraph Gemini["Google Gemini API"]
        API["Interactions API<br/>gemini-4-hydrogen<br/>Structured Output (anidot.schema.json)"]
    end

    subgraph Device["ESP-Mosaico 단말 (projects/anidot)"]
        BleSrv["app_ble_anidot<br/>NimBLE Peripheral<br/>Mosaico-Anidot-<MAC4>"]
        Store["app_storage<br/>NVS 청크 영속 저장"]
        Imu["app_imu_rot<br/>BMI270 4방향 자동 회전"]
        Engine["app_anidot<br/>1:1 도트 엔진 + 시계 + FreeType KR UI"]
        Disp["app_display<br/>CO5300 480x480 RGB565 GSP"]
        BleSrv --> Store
        BleSrv --> Engine
        Imu --> Engine
        Engine --> Disp
    end

    Editor <-->|"HTTPS (x-goog-api-key)"| API
    BleClient <-->|"BLE GATT"| BleSrv
```

---

## 2. BLE GATT 프로토콜 (`anidot` v1)

### 2.1 광고 및 연결 정책
- **광고 이름**: `Mosaico-Anidot-<MAC4>` (예: `Mosaico-Anidot-7F3A`, 단말 BLE MAC 하위 2바이트 대문자 HEX)
- **역할**: NimBLE Peripheral 전용 (`CENTRAL=n`, `OBSERVER=n`), 송신 출력 `0 dBm` (`CONFIG_BT_LE_DFT_TX_POWER_LEVEL_P0=y`, 배터리 브라운아웃 방지)
- **MTU**: 연결 직후 Android에서 `MTU 512` 협상 요청 (단말 `CONFIG_BT_NIMBLE_ATT_PREFERRED_MTU=512`)
- **재광고**: 연결 해제(`BLE_GAP_EVENT_DISCONNECT`) 시 즉시 자동 재광고

### 2.2 Service & Characteristics UUID

| 역할 | UUID | 속성 | 설명 |
| :--- | :--- | :--- | :--- |
| **Service** | `4d534300-414e-4944-4f54-000000000001` | Primary | `anidot` 제어 서비스 (`MSC-ANIDOT-1`) |
| **`SCENE_TX`** | `4d534300-414e-4944-4f54-000000000002` | `WRITE`, `WRITE_NO_RSP`, `NOTIFY` | 청크 JSON 전송(zlib + CRC32), 진행률·ACK·취소 알림 |
| **`TIME_SYNC`** | `4d534300-414e-4944-4f54-000000000003` | `WRITE` | Unix Epoch(초) + 타임존 오프셋(초) 동기화 |
| **`STATUS`** | `4d534300-414e-4944-4f54-000000000004` | `READ`, `NOTIFY` | 단말 상태 JSON (`ble_name`, `mac`, `scene_name`, `grid`, `rotation`, `time_synced`) |

### 2.3 `SCENE_TX` 청크 전송 프레임 포맷 (Little-Endian)

최대 `32,768 B` JSON을 Android에서 `Deflater`(표준 zlib 스트림)로 압축한 뒤, 협상된 `MTU - 6` 크기의 청크로 분할 전송합니다.

**Android → Mosaico (Write / WriteNoRsp):**

| Opcode | 이름 | 페이로드 포맷 | 동작 |
| :--- | :--- | :--- | :--- |
| `0x01` | `BEGIN` | `[raw_size: u32][comp_size: u32][raw_crc32: u32][title_len: u8][title_utf8: N]` | 전송 세션 시작 (`raw_size <= 32768`, `comp_size <= 32768`). 단말은 즉시 `DIMMED` + 진행률 바(`0%`) 표시 |
| `0x02` | `DATA` | `[seq: u16][chunk_bytes: 1..(MTU-6)]` | 순차 청크 수신 (`seq == expected_seq` 검증, 중복/누락 시 즉시 오류 알림). 진행률 `%` 갱신 |
| `0x03` | `COMMIT` | (없음) | `rx_len == comp_size` 검증 → zlib 해제(`raw_size` 일치 검증) → `CRC32` 대조 → `anidot_engine` 파싱/검증 → 화면 적용 및 NVS 영속 저장 |
| `0x04` | `CANCEL` | (없음) | 수신 버퍼 해제 및 `DIMMED` 오버레이 즉시 종료 (기존 씬 유지) |

**Mosaico → Android (Notify, `ble_npl_callout` 오프로드):**

| Opcode | 이름 | 페이로드 포맷 | 의미 |
| :--- | :--- | :--- | :--- |
| `0x81` | `ACK_BEGIN` | `[max_chunk: u16]` | `BEGIN` 수락 및 권장 청크 크기 통지 |
| `0x82` | `ACK_PROGRESS` | `[seq: u16][percent: u8]` | 4청크 단위 또는 마지막 청크 수신 확인 + 단말 기준 진행률(`0..100`) |
| `0x83` | `ACK_COMMIT_OK` | `[percent: u8 = 100]` | 무결성 검증·파싱·렌더링 완료 |
| `0x84` | `ERR` | `[err_code: u8]` | 오류 발생 (`1`: 크기 초과, `2`: 시퀀스 불일치, `3`: 압축 해제 실패, `4`: CRC32 불일치, `5`: JSON 스키마 오류, `6`: 취소됨) |

### 2.4 `TIME_SYNC` 포맷 (12 bytes, Little-Endian)
- `[epoch_sec: int64 LE (8B)][tz_offset_sec: int32 LE (4B)]`
- Android는 **(1) BLE 연결 및 CCCD 활성화 직후**, **(2) `SCENE_TX` `ACK_COMMIT_OK` 수신 직후** 자동 전송합니다.
- 단말은 `settimeofday()`로 시스템 시각을 설정하고, `tz_offset_sec`를 저장하여 `clock` 오버레이에 정확한 현지 시각(`YYYY/MM/DD`, 요일, `HH:mm:ss`)을 표시합니다.

---

## 3. ESP-Mosaico 단말 앱 설계 (`projects/anidot`)

### 3.1 컴포넌트 구조
- `components/app_anidot/` — **하드웨어 비의존 포터블 C 코어** (`gsp-sim` 및 ESP32-S31 공용):
  - `anidot_engine.h/.c`: `anidot-spec.md` v1 `cJSON` 파서 + Stage 1 논리 그리드 합성기(`1..48`, `sprite`, `frame_cycle`/`move`/`bounce`/`blink`, `z`-sort, `flip_x/y`, `palette_map`, `tint`) + Stage 2 `480×480` RGB565 도트 렌더러(`square`/`round`/`lcd_segment`, 테마, `5×7` ASCII + `8×9` 한글 요일 `clock` 오버레이, `0°/90°/180°/270°` 소프트웨어 회전).
  - `anidot_ui.h/.c`: FreeType 2 한글 폰트 렌더러(내장 경량 한글 TTF `builtin_kr.ttf`), 초기 내장 데모 씬(Jumping Cat `16×16` + 시계), `"연결되었습니다"` 토스트(`2.5초`), 터치 연결 정보 팝업, `DIMMED` + 중앙 프로그래스 바(`0~100%`) 오버레이.
  - `host/`: `gsp-sim` 네이티브 시뮬레이터 어댑터.
- `components/app_display/`: CO5300 OLED `480×480` RGB565 GSP 커스텀 캔버스 어댑터 (`task_stack_size=32768`, `task_stack_psram=true`, Vibe 밝기 상속).
- `components/app_imu_rot/`: `BMI270` IMU 폴링 태스크(약 10 Hz). 평면 데드존(`|az| > 0.85g`), 히스테리시스, `400ms` 디바운스 후 `0° / 90° / 180° / 270°` 회전 상태를 갱신.
- `components/app_storage/`: 마지막 수신 JSON + 제목을 NVS 네임스페이스 `anidot_store`에 분할 청크 블롭으로 영속 저장 (GSP 렌더 콜백 밖의 워커/BLE 컨텍스트에서만 I/O 수행).
- `components/app_ble_anidot/`: NimBLE Peripheral + `SCENE_TX`/`TIME_SYNC`/`STATUS` GATT 서버 + `miniz/zlib` 해제 + `esp_rom_crc32_le` 무결성 검증.

### 3.2 단말 화면 UI (R60 안전 영역 준수)
- **기본 상태**: 현재 로드된 `anidot` 씬(최초 부팅 시 내장 데모 씬, 재부팅 시 마지막 수신 JSON) 애니메이션 재생 + 시계 오버레이.
- **BLE 연결 이벤트**: 상단 안전 영역(`y=42..96`)에 반투명 필(Pill) 토스트 **`연결되었습니다`**를 `2.5초`간 표시 후 자동 소멸.
- **화면 터치**: 중앙 R60 안전 영역(`340×250` 카드)에 연결 정보 팝업 토글 표시:
  - BLE 장치명 (`Mosaico-Anidot-XXXX`), 연결 상태 (`연결됨` / `대기 중`)
  - BLE MAC 주소, 현재 씬 제목 및 그리드 크기 (`48×48`), 화면 회전 각도 (`0°/90°/180°/270°`), 시간 동기화 상태.
  - 팝업 표시 상태에서 아무 곳이나 다시 터치하면 닫힘.
- **BLE 데이터 수신 중**: 전체 화면 `65%` 어두운 `DIMMED` 처리 + 중앙 카드에 `"데이터 수신 중..."`, 전송 중인 제목, 수평 프로그래스 바, `0% ~ 100%` 수치 표시.

### 3.3 메모리 및 전원 안전 설정 (`sdkconfig.defaults`)
- `CONFIG_APP_BUILD_BOOTLOADER=n` (Vibe Mode 부트로더 유지)
- `CONFIG_BT_ENABLED=y`, `CONFIG_BT_NIMBLE_ENABLED=y`, `CONFIG_BT_NIMBLE_ROLE_CENTRAL=n`, `CONFIG_BT_NIMBLE_ROLE_OBSERVER=n`
- `CONFIG_BT_NIMBLE_MEM_ALLOC_MODE_EXTERNAL=y`, `CONFIG_BT_NIMBLE_ATT_PREFERRED_MTU=512`
- `CONFIG_BT_LE_DFT_TX_POWER_LEVEL_P0=y` (0 dBm)
- `CONFIG_FREERTOS_TASK_CREATE_ALLOW_EXT_MEM=y`
- `CONFIG_ESP_GSP_RENDER_TASK_STACK_SIZE=32768`, `CONFIG_ESP_GSP_RENDER_TASK_STACK_PSRAM=y`
- `CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=512`, `CONFIG_SPIRAM_MALLOC_RESERVE_INTERNAL=131072` (CO5300 QSPI DMA 내부 RAM 확보)

---

## 4. Android 앱 설계 (`projects/anidot-android`, `dev.wonsama.anidot`)

### 4.1 자산 내장 (`app/src/main/assets/`)
- `anidot-spec.md`: `docs/kr/projects/anidot/anidot-spec.md` 사본 (Gemini 시스템 프롬프트 주입용)
- `anidot.schema.json`: `docs/kr/projects/anidot/anidot.schema.json` 사본 (Structured Output `response_format.schema`용)
- `presets/*.json`: 최초 실행 시 `filesDir/scenes/`에 자동 시드되는 기본 프리셋 4종:
  1. `Jumping_Cat_16.json` (`16×16` LCD Classic)
  2. `Countryside_Bike_48.json` (`48×48` Color Matrix)
  3. `Usagi_Meadow_Run_48.json` (`48×48` Color Matrix)
  4. `Kurimanju_Kya_Face_48.json` (`48×48` Color Matrix)

### 4.2 화면 구성
1. **상단 바 (Top Bar)**:
   - 좌측: 앱 이름 `AniDot` + 설정 아이콘(톱니바퀴) → `GEMINI API KEY` 설정 팝업(마스킹 입력 + `취소` / `저장`, 앱 전용 `SharedPreferences` 저장, 로그 출력 금지).
   - 우측:
     - `빠른연결`: 마지막 연결된 BLE MAC이 있으면 즉시 직접 연결(없으면 안내 토스트).
     - `앱연결`: BLE 스캔 다이얼로그에서 `Mosaico-Anidot-*` 장치 선택/연결 및 연결 해제.
2. **메인 탭 1 — `만들기`**:
   - **TOP (미리보기)**: `480×480` R60 Compose `Canvas` 실시간 애니메이션 프리뷰. JSON이 유효하지 않으면 박스 테두리와 `"유효하지 않은 JSON 입니다."` 안내 문구 표시.
   - **BODY 서브탭 1 (`JSON`)**:
     - 상단: `제목` 입력란(실제 저장 파일명 `<제목>.json`으로 사용).
     - 중앙: 멀티라인 `JSON` 입력창(붙여넣기 가능, `설정` 탭과 양방향 즉시 동기화).
     - 하단: `저장` 버튼(**유효한 JSON + 비어있지 않은 제목일 때만 활성화**), `GEMINI 생성` 버튼.
     - **`GEMINI 생성` 팝업**:
       - `GEMINI API KEY` 미설정 시 → 즉시 설정 팝업을 대신 표시.
       - 설정 완료 시 → 프롬프트 입력, 그리드 크기(`16×16`/`24×24`/`48×48`), 참조 이미지 선택(`ActivityResultContracts.GetContent`, `48×48`일 때 온디바이스 Mode B+A 양자화 추출 옵션 자동 지원), 참조 URL 입력(공개 YouTube URL + 선택 시작/종료 초, 또는 직접 이미지 URL), `취소` / `생성`.
       - 호출: Gemini Interactions API (`POST https://generativelanguage.googleapis.com/v1/interactions`, 모델 `gemini-4-hydrogen`, `response_format` JSON Schema 적용 + 검증 실패 시 1회 자동 자가복구 재요청). 생성 결과를 JSON 입력창 및 제목에 자동 반영.
   - **BODY 서브탭 2 (`설정`)**:
     - `anidot-preview.html`의 모든 설정을 접기/펼치기 가능한 그룹 카드(**기본 펼침 상태**)로 표시:
       - 그룹 1: **캔버스 & 테마** (`width`, `height`, `fps`, `theme`, `dot_shape`, `gap`, `full_bleed`, `bg_color`, `off_dot_color`)
       - 그룹 2: **시계 오버레이** (`enabled`, `position`, `size`, `background`, `frame`, `format`, `time_format`, `blink_colon`, `show_date`, `date_format`, `show_weekday`, `weekday_lang`)
     - 값 변경 시 JSON 입력창과 상단 프리뷰에 즉시 반영.
3. **메인 탭 2 — `보기`**:
   - **BODY 1**: 선택한 저장 씬 실시간 프리뷰.
   - **BODY 2**: 저장된 JSON 목록 콤보박스(`ExposedDropdownMenuBox`, 파일명·해상도·크기 표시).
   - **BOTTOM**:
     - `삭제`: 확인 경고 다이얼로그 후 파일 삭제.
     - `전체화면`: 검은 배경 전체화면 프리뷰 액티비티/오버레이. 화면 터치 시 배율 순환 (`0.5x → 1.0x → 2.0x → 0.5x`), 동시에 우측 상단 닫기(`X`) 버튼이 나타나고 **3초 후 자동 숨김**.
     - `전송`: 연결된 Mosaico로 BLE `SCENE_TX` 전송 후 `TIME_SYNC` 수행. 전송 중에는 전체 화면 `DIMMED` + 중앙 프로그래스 바(`0~100%`) + **`취소` 버튼만 활성화**.
