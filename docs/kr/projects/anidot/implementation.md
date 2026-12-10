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

## 3. 후속 UX 개선 및 실기 검증 (v1.1)

### 3.1 ESP-Mosaico 단말 (`projects/anidot`)
- **회전 0° ↔ 180° 방향 교정 (`app_imu_rot.c`)**: `ay > 0`을 `0°`, `ay < 0`을 `180°`로 반전하여 실제 파지 방향과 일치시킴.
- **최대 3개 씬 슬롯 영속 저장 (`app_storage.c`, `app_hello.c`)**: NVS `anidot_store` 3슬롯 링(`hdr3`, `m0..m2`, `b0..b2`)으로 확장하여 동일 제목 덮어쓰기·최대 3개 저장 및 부팅 시 PSRAM 복원 지원(활성 슬롯 변경은 별도 내부 RAM FreeRTOS 태스크 `slot_save`에서 비동기 저장).
- **좌우 스와이프 전환 + 우측 상단 슬롯 배지 (`app_hello.c`, `anidot_overlay.c`)**: `esp_gsp_set_pointer_observer` 기반으로 현재 회전 각도에 맞춘 터치 좌표 변환 후 좌우 스와이프 시 슬롯 순환 및 우측 상단 R60 안전 영역에 `1/3`~`3/3` 배지 2초 표시 후 자동 페이드아웃.
- **상하 드래그 밝기 조절 + 우측 밝기 게이지**: 터치 후 위로 드래그 시 밝기 증가, 아래로 드래그 시 밝기 감소(`5~100%`, `bsp_display_brightness_set` 즉시 반영) 및 우측 안전 영역에 세로 밝기 게이지 3초 표시 후 자동 사라짐.
- **장치 정보 팝업 말줄임 처리**: `draw_text_ellipsized` 도입으로 모든 텍스트(장치명, MAC, 씬 제목, 상태 등)가 카드 폭을 초과하지 않도록 `...` 말줄임 처리.
- **실기 검증**: `gsp-sim` 통과 + `system-update` 완료(Operation `92deb254-ba28-4156-96b4-c7f7a8b1484c`, Boot ID `1504162724577055099`, `free_internal: 169,171 B`, `crash_count: 0`, 실기 캡처에서 실시간 시계 `12/10 목 01:49` 및 우측 밝기 게이지 `55%` 확인).

### 3.2 Android 제어 앱 (`projects/anidot-android`)
- **보기 탭 미리보기 크기 통일**: `보기` 탭 프리뷰 높이를 `만들기` 탭과 동일한 `210.dp`로 조정하여 하단 콤보박스·버튼을 덮지 않도록 수정.
- **전체화면 2배 배율 드래그 이동**: `2.0x` 배율 상태에서 `detectDragGestures`로 상하좌우 패닝 이동 지원(배율 전환 시 위치 초기화).
- **최초 기동 자동 빠른 연결**: `MainActivity` 기동 및 권한 허용 직후 최근 연결 BLE MAC이 저장되어 있으면 자동으로 `quickConnect` 1회 실행.
- **BLE 연결/빠른연결 3회 리트라이 제한**: `AnidotBleManager`에 연결 타임아웃(`8s`) 및 최대 `3회`(`1/3`~`3/3`) 리트라이 상한 적용(초과 시 중단 및 오류 안내).
- **실기 검증**: `./gradlew assembleDebug` 경고 0건 성공(`12s`), `SM_F971N` (`R5KL70800BR`) 설치 및 실행 확인(`PID 28397`, 크래시 0건).

### 3.3 QSPI 화면 깨짐 해소 및 실시간 FPS 동기화 (v1.2)
- **QSPI 구동력 상향 (`sdkconfig.defaults`)**: `CONFIG_BSP_LCD_QSPI_DRIVE_CAP=2` 적용 (실기 로그 `drive=2` 확인, 부팅 이후 `TE overrun` 경고 0건).
- **실제 단조 경과 시간(`dt_ms`) 기반 FPS 누적 (`app_hello.c`)**: `esp_timer_get_time()`/`CLOCK_MONOTONIC` 기반 실제 `dt_ms`를 누적하고 타이머 주기를 `16ms`로 조정하여 `1~60 FPS` 어떤 설정이든 휴대폰과 1:1 동일한 실시간 재생 템포 유지.
- **정적 씬 불필요 리프레시 제거 & 밝기 드래그 스로틀링 (`app_hello.c`, `anidot_engine.c`)**: 활성 `behaviors`가 없는 정적 씬은 시계/이벤트 변경 시에만 갱신하고, 밝기 `0x51` 커맨드를 `50ms` 단위로 스로틀링하여 QSPI 버스 경합 제거 + 32비트 배경 채우기 최적화.
- **안드로이드 `설정` 저장 버튼 & 목록 FPS 표기 (`AnidotScreen.kt`, `SceneRepository.kt`)**: `만들기 → 설정` 서브탭 하단에 `설정 저장` 버튼을 추가하고 `보기` 목록에 `48×48 · 24fps` 형태로 FPS를 함께 표기.
- **실기 검증**: 단말 `system-update` 완료(Operation `fce78ed1-1c3a-467c-8dae-17fe1902b115`, Boot ID `4131047943662889084`, `drive=2`, NVS 3슬롯 자동 복원 `active=3`, `free_internal: 166,827 B`, `crash_count: 0`), 안드로이드 `SM_F971N` 설치 및 기동 확인(`PID 15702`, 빌드 경고 0건).

### 3.4 안드로이드 Gemini 생성 수정 및 키보드 가림 해소 (v1.3)
- **Gemini Interactions API `steps` 응답 파싱 (`GeminiAnidotClient.kt`)**: 폐기된 레거시 `outputs` 대신 현행 `v1` 스펙의 `steps[]` (`type == "model_output"` → `content[].text`)를 우선 추출하도록 수정하고, `status == "failed"` / API `error.message`를 정확히 파싱.
- **경량 JSON Schema 정규화 및 400 폴백 (`GeminiAnidotClient.kt`)**: `anidot.schema.json`에서 제약 디코딩 상태 폭발을 유발하는 `$schema`·`minItems`·`maxItems`·`minimum`·`maximum`을 제거해 전달하고, HTTP 400 시 `mime_type: "application/json"` 전용 모드로 자동 1회 폴백. `store: false`, `generation_config.thinking_level: "medium"`, `readTimeout: 180s`, `Log.w/e("GeminiAnidot", ...)` 진단 로깅 추가.
- **오류 UX 보호 (`AnidotViewModel.kt`, `AnidotScreen.kt`)**: Gemini 생성 실패 시 기존 에디터 `jsonInput`을 덮어쓰지 않도록 보호하고, `GeminiGenerateDialog` 내부에 빨간 오류 카드를 직접 표시(모달 뒤 Snackbar 가림 해소).
- **만들기 탭 키보드 가림 해소 (`MainActivity.kt`, `AnidotScreen.kt`)**: `enableEdgeToEdge` + `Scaffold` 콘텐츠 `consumeWindowInsets(innerPadding).imePadding()` 적용으로 Android 15+ (`targetSdk = 35`) 환경에서 IME 높이를 정확히 반영하고, 키보드 표시 시 상단 `210.dp` 미리보기를 `AnimatedVisibility`로 자동 접어 `제목`/`JSON` 입력란과 하단 버튼이 키보드 위에 확보되도록 개선(서브탭 우측 `키보드 닫기` 버튼 + 제목 `Done` 액션 추가).
- **실기 검증**: `./gradlew assembleDebug --no-daemon` 성공(`12s`, 경고 0건), `SM_F971N` (`R5KL70800BR`) 설치 및 실행 확인(`PID 16522`, 크래시 0건).

### 3.5 안드로이드 단일 화면 통합(시안 A) 및 참조 이미지 EXIF 자동 방향·회전 (v1.4)
- **단일 화면 통합 (`AnidotViewModel.kt`, `AnidotScreen.kt`)**:
  - 기존 `만들기`/`보기` 2탭과 중복 미리보기를 제거하고, 단일 활성 씬 상태(`sceneParse`) 기반의 **시안 A 워크스페이스**로 통합.
  - 상단 1줄 저장 목록 드롭다운 + `[+]`(새 초안) / `[🗑]`(삭제), 좌우 분할 컴팩트 히어로 카드(좌 `128dp` 실시간 프리뷰·탭 시 전체화면 / 우 제목·상태·2×2 액션 `전체화면`·`GEMINI`·`저장`·`전송`), `[설정 | JSON]` 세그먼트 + `[확대/복원]` 토글(히어로 자동 접기) 적용.
  - BLE 전송(`sendActiveToDevice`)이 현재 편집/선택 중인 유효 씬을 별도 탭 전환 없이 바로 전송하도록 개선.
- **참조 이미지 EXIF 자동 방향 보정 및 수동 회전 (`ImageOrientationUtils.kt`, `AnidotScreen.kt`, `GeminiAnidotClient.kt`)**:
  - `android.media.ExifInterface` 기반으로 이미지 로드 시 EXIF 방향(`90°`/`180°`/`270°`/좌우·상하 반전)을 자동 적용하고 고해상도 사진은 안전하게 다운샘플링(`maxSide=1024`)하여 가로/세로 원본 방향 그대로 초기 로드.
  - `GeminiGenerateDialog` 참조 이미지 카드에 `ContentScale.Fit` 미리보기, 방향·해상도·회전각(`가로/세로 W×H · N°`) 표기 및 `↺ -90°` / `↻ +90°` 수동 회전 버튼 추가(회전 결과가 프리뷰·온디바이스 도트 추출·Gemini 업로드에 일관 반영).
- **실기 검증**: `./gradlew assembleDebug --no-daemon` 성공(`11s`, 경고 0건), `SM_F971N` (`R5KL70800BR`) 설치 및 실행 확인(`PID 24713`, 크래시 0건).

### 3.6 단말 롱 터치 이미지 삭제 컨폼 및 NVS 슬롯 압축 (v1.5)
- **롱 터치 감지 & 모달 잠금 (`app_hello.c`, `app_hello.h`)**: 이동 거리 `< 18px` 상태에서 `750ms` 이상 누르면 즉시 삭제 컨폼 창 표시(`DRAG_LONG_PRESS` 소비로 릴리즈 시 정보 팝업 오작동 차단). 컨폼 창 활성 중 스와이프·밝기 드래그 차단, 카드 바깥 탭 = 취소, `10초` 무입력 자동 닫힘. 저장 슬롯 `0`개(내장 데모 씬)에서는 `"삭제할 저장 이미지가 없습니다"` 토스트만 표시하고, 마지막 1개 삭제 시 내장 데모 씬으로 자동 복귀.
- **삭제 컨폼 오버레이 (`anidot_overlay.h`, `anidot_overlay.c`)**: 전체 `65%` DIMMED + R60 안전 중앙 카드(`340×220`), 말줄임 대상 제목(`[N/M] 제목`), 넉넉한 2버튼(`취소` / 빨간 `삭제`) 렌더링 및 4방향 회전 정방향 히트 테스트 좌표 공유.
- **스레드 안전 NVS 슬롯 삭제·압축 (`app_storage.h`, `app_storage.c`, `main.c`)**: `app_storage_init()` 뮤텍스 보호 + `app_storage_delete_slot()`(뒤 슬롯 압축 이동 + 마지막 키 `nvs_erase_key` + `hdr3` 갱신). PSRAM 렌더 태스크 Flash I/O 금지를 지키기 위해 내부 RAM 전용 `slot_persist_task` 큐를 `SET_ACTIVE` / `DELETE` 공용 커맨드로 확장.
- **실기 검증**: `gsp-sim` 헤드리스 통과(`last_error=0`) + `system-update` 완료(Operation `4f09d6d1-f055-4345-a79e-11881d0419fa`, Boot ID `15677400301633761126`, `free_internal: 167,615 B`, `crash_count: 0`). 실기 로그에서 `270°` 회전 상태 롱 터치 삭제 동작 확인(`Deleted slot 1 from NVS (remaining=2, active=1)`).

### 3.7 SPI NAND 20슬롯 전환 및 256 KB · 96프레임 확장 (v1.6)
- **SPI NAND 20슬롯 영속 저장 (`app_storage.c`, `app_storage.h`, `CMakeLists.txt`)**:
  - 기존 NVS(`64 KB`, 3슬롯) 대신 온보드 **SPI NAND (`bsp_nand_flash_init` + Dhara FTL)** 기반으로 전환(`partitions.csv` 무변경).
  - 단일 `2048 B` CRC32 카탈로그 페이지(`AND4`, `catalog_page=4096`) + 물리 슬롯별 전용 논리 페이지 창(`20슬롯 × 256 KB`) 구조로, 삭제 시 타 슬롯 복사 없이 `spi_nand_flash_trim` + 1페이지 카탈로그 갱신으로 즉시 회수.
  - 최초 부팅 시 기존 NVS(`hdr3`)에 저장된 씬을 자동으로 SPI NAND로 1회 마이그레이션하며, 모든 I/O 직후 `bsp_nand_flash_enter_power_save()`(CS# High 스탠바이) 복귀.
- **256 KB · 96프레임 확장 & `cJSON` PSRAM 훅 (`main.c`, `anidot_engine.h/.c`, `app_hello.h`, `app_ble_anidot.c`)**:
  - 파일당 최대 용량 `32 KB → 256 KB (262,144 B)`, 오브젝트당 최대 프레임 `16 → 96`, 단말 저장 슬롯 `3 → 20`으로 상향.
  - `app_main()` 시작 시 `cJSON_InitHooks`를 PSRAM 할당자(`MALLOC_CAP_SPIRAM`)에 연결해 대형 256 KB / 96프레임 JSON 파싱 시 내부 RAM(`156 KB`) 고갈(OOM)을 원천 차단.
- **안드로이드 · 검증기 · 프리뷰 동기화 (`AnidotEngine.kt`, `AnidotBleManager.kt`, `GeminiAnidotClient.kt`, `validate_anidot.py`, `anidot-preview.html`, `anidot.schema.json`, `anidot-spec.md`)**: 모든 클라이언트·검증기 상한을 `256 KB` / `96프레임`으로 통일.
- **실기 검증**: `gsp-sim` 통과(`last_error=0`) + Android APK 빌드(`10s`, 경고 0건) 및 `SM_F971N` 설치(`PID 15425`) + ESP-Mosaico `system-update` 완료(Operation `08ba2692-d80c-4c31-88fd-2f8c412e2bcf`, Boot ID `4236465043571727249`, `free_internal: 156,431 B`, `free_spiram: 27,405,604 B`, `crash_count: 0`, 기존 NVS 3슬롯 SPI NAND 자동 마이그레이션 및 복원 완료).

---

## 4. 남은 실사용 확인 항목 (Interactive Gaps)
- 스마트폰에서 `앱연결` → `Mosaico-Anidot-1F89` 연결 시 단말의 `"연결되었습니다"` 토스트 표시, `보기` 탭에서 대형 `48×48` 프리셋 BLE 전송 중 양쪽 `DIMMED` + 프로그래스 바 + 전송 후 시간 동기화, 그리고 실제 `GEMINI API KEY`를 입력한 `GEMINI 생성` E2E 흐름은 사용자가 직접 폰에서 권한 허용 후 테스트할 수 있습니다.
