# `anidot` 구현 내역 및 실기 검증 리포트

[한국어 문서 인덱스](../../README.md) | [단말·안드로이드 설계서](app-design.md) | [Scene JSON 명세](anidot-spec.md) | [퀵스타트 가이드](quickstart.md)

---

## 1. 구현 완료 산출물

### 1.1 ESP-Mosaico 단말 앱 (`projects/anidot`)
- **포터블 C 엔진 & 한글 오버레이 (`components/app_hello/`)**:
  - `anidot_engine.c`: `anidot-spec.md` v1 `cJSON` 파서/검증기 + Stage 1 결정론적 그리드 합성기(`1..48`, `sprite`, `frame_cycle`/`move`/`bounce`/`blink`, `z`-sort, `flip_x/y`, `palette_map`, `tint`) + Stage 2 `480×480` RGB565 도트 렌더러(`square`/`round`/`lcd_segment`, 테마 4종, `full_bleed`/R60 안전 영역) + `5×7` ASCII & `8×9` 한글 요일(`일`~`토`) 시계 오버레이.
  - `anidot_overlay.c`: 내장 경량 한글 TTF(`builtin_kr.ttf`) + FreeType 2 기반 UI 오버레이:
    - BLE 연결 시 상단 R60 안전 영역 **`연결되었습니다`** 토스트(`2.5초` 자동 소멸)
    - 화면 터치 시 **연결 및 장치 정보 팝업** 토글 (BLE 상태·이름·MAC·씬 이름/해상도·회전 각도·시간 동기화 상태)
    - BLE 데이터 수신 중 **`DIMMED`** 배경 + 중앙 프로그래스 바(`0~100%`)
  - `app_hello.c`: 최초 부팅 내장 데모 씬(`Jumping Cat (Demo) 16×16` + 실시간 시계), `0°/90°/180°/270°` 소프트웨어 회전 블릿, 크로스-태스크 스레드 안전 갱신 큐.
- **BMI270 4방향 자동 회전 (`components/app_imu_rot/`)**:
  - 10 Hz 폴링, 평면 데드존(`|az| > 0.85g`), 히스테리시스(`0.55g`), `400ms` 디바운스 후 화면 방향 전환.
- **BLE Peripheral (`components/app_ble_anidot/`)**:
  - 광고명 `Mosaico-Anidot-<MAC4>`, NimBLE Peripheral 전용(`0 dBm`, `MTU 512`), 자동 재광고.
  - `SCENE_TX`(`0x01 BEGIN`/`0x02 DATA`/`0x03 COMMIT`/`0x04 CANCEL`, `zlib` 압축 해제 + `esp_rom_crc32_le` 검증 + 스키마 검증), `TIME_SYNC`(`settimeofday` + 타임존 오프셋), `STATUS` JSON.
- **NVS 영속 저장 (`components/app_storage/`)**:
  - 마지막으로 수신한 씬의 압축 블롭과 메타데이터(`raw_len`, `crc32`, `title`)를 NVS `anidot_store`에 저장하여 재부팅 시 자동 복원.

### 1.2 Android 제어 앱 (`projects/anidot-android`, `dev.wonsama.anidot`)
- **자산 내장 (`app/src/main/assets/`)**:
  - `anidot-spec.md`, `anidot.schema.json` 내장 (Gemini 시스템 프롬프트 & Structured Output 스키마 주입)
  - 최초 실행 시 `filesDir/scenes/`에 자동 시드되는 기본 프리셋 4종: `Jumping_Cat_16.json`, `Countryside_Bike_48.json`, `Usagi_Meadow_Run_48.json`, `Kurimanju_Kya_Face_48.json`
- **상단 바**:
  - 좌측: 앱 이름 `AniDot` + 설정 아이콘 → `GEMINI API KEY` 마스킹 입력/저장 팝업(`취소`, `저장`)
  - 우측: `빠른연결`(저장된 최근 BLE MAC 즉시 연결) + `앱연결`(BLE 검색/연결/해제 다이얼로그)
- **탭 1 (`만들기`)**:
  - **TOP**: 실시간 `480×480` R60 Compose `Canvas` 프리뷰 (무효 JSON 시 박스 영역 + `"유효하지 않은 JSON 입니다."`)
  - **서브탭 `JSON`**: `제목`(실제 `.json` 파일명), 멀티라인 JSON 편집기(붙여넣기 가능), `저장`(유효 JSON일 때만 활성화), `GEMINI 생성` 버튼(API KEY 미설정 시 설정 팝업 자동 전환; 설정 시 프롬프트·해상도·참조 이미지 선택[48×48 온디바이스 Mode B+A 양자화 지원]·참조 URL[YouTube 시작/종료 초 및 이미지 URL] 입력 후 Interactions API `gemini-4-hydrogen` 호출 및 자동 자가복구 검증)
  - **서브탭 `설정`**: `캔버스 & 테마`, `시계 오버레이` 설정을 접기/펼치기 그룹 카드(기본 펼침)로 제공하고 JSON/프리뷰와 양방향 실시간 동기화
- **탭 2 (`보기`)**:
  - 선택 씬 프리뷰 + 저장 목록 콤보박스 + `삭제`(확인 경고창) + `전체화면`(터치 시 배율 `[0.5x, 1.0x, 2.0x]` 순환, 우측 상단 닫기 버튼 터치 후 3초 자동 숨김) + `전송`(BLE `zlib`+`CRC32` 분할 전송 + `TIME_SYNC`, 전송 중 `DIMMED` + 중앙 프로그래스 바 + `취소` 버튼만 활성화)

---

## 2. 빌드 및 실기 검증 결과

### 2.1 호스트 시뮬레이터 (`gsp-sim`)
- 명령: `python3 mosaico.py project sim --project projects/anidot --headless --duration 2`
- 결과: 경고 없이 macOS Apple Clang 21 빌드 및 헤드리스 실행 통과 (`anidot_backend: scene=Jumping Cat (Demo) (16x16), rot=0, last_error=0`).

### 2.2 ESP-Mosaico 실기 설치 및 검증
- **초기 부팅 이슈 및 해결**: 최초 설치 시 `anidot_scene_t`(~16 KB)를 6 KB `main` 태스크 스택에 지역 변수로 선언하여 스택 오버플로 롤백 발생 (`iris crash` 코어덤프로 즉시 확인) → `anidot_scene_parse`, `apply_pending`, `app_hello_validate_scene_json`의 임시 구조체를 PSRAM 힙 할당으로 전환하고 렌더 그리드 버퍼를 정적 영역으로 이동하여 해결.
- **최종 설치 (`system-update`)**:
  - Operation ID: `63ed3e94-bfb8-4a54-9aa8-59dc4553a4fa` (`status: succeeded`, `healthy: true`, `validated: true`)
  - Device ID: `4553502d4952495301001c2904d11f88` (`hardware_mac: 1c:29:04:d1:1f:88`)
  - Boot ID: `2812918791776726426` (`firmware_mode: normal`, `project_name: anidot`, `app_version: 1.0.0`, `crash_count: 0`)
  - 메모리 상태: `free_internal: 172,831 B`, `free_spiram: 27,477,224 B` (CO5300 DMA 오류 0건)
- **실기 로그 및 화면 확인**:
  - BLE 광고 확인: `BLE advertising as 'Mosaico-Anidot-1F89' (1C:29:04:D1:1F:89)`
  - BMI270 4방향 자동 회전 실동작 로그 확인: `Screen rotation -> 180 deg`, `Screen rotation -> 0 deg`
  - `iris screenshot` 실기 캡처 검증: `16×16` LCD Classic `Jumping Cat (Demo)`, 우상단 G-Shock 스타일 한국어 요일 시계(`01/01 목 09:16`), 터치 시 한글 연결 정보 팝업(`연결 및 장치 정보`, `Mosaico-Anidot-1F89`, `1C:29:04:D1:1F:89`) 선명하게 렌더링됨.

### 2.3 Android 앱 빌드 및 실기 설치
- 빌드: `cd projects/anidot-android && ./gradlew assembleDebug --no-daemon` → `BUILD SUCCESSFUL in 18s`
- 설치 대상: `SM_F971N` (`R5KL70800BR`)
- 결과: `adb install -r -t app-debug.apk` `Success`, `dev.wonsama.anidot/.MainActivity` 정상 기동 (`PID 5092`, `AndroidRuntime:E` 크래시 0건).

---

## 3. 남은 실사용 확인 항목 (Interactive Gaps)
- 스마트폰에서 `앱연결` → `Mosaico-Anidot-1F89` 연결 시 단말의 `"연결되었습니다"` 토스트 표시, `보기` 탭에서 대형 `48×48` 프리셋 BLE 전송 중 양쪽 `DIMMED` + 프로그래스 바 + 전송 후 시간 동기화, 그리고 실제 `GEMINI API KEY`를 입력한 `GEMINI 생성` E2E 흐름은 사용자가 직접 폰에서 권한 허용 후 테스트할 수 있습니다.
