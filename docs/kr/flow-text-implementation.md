# flow-text / Mosaico Text 구현 내역 및 실기 검증 리포트

[한국어 문서 인덱스](README.md) | [전체 문서 인덱스](../README.md) | [설계 시안 및 프로토콜 명세](flow-text-design.md) | [빌드·배포 트러블슈팅 노트](build-and-deploy-notes.md)

이 문서는 [요구사항 초안(todo)](todo.md)과 [설계 시안 및 프로토콜 명세](flow-text-design.md)를 바탕으로 구현한 ESP-Mosaico 전광판 펌웨어(`projects/flow_text`)와 Android 컨트롤러 앱(`projects/mosaico-text-android`)의 구현 구조, 검증 증거, 트러블슈팅 기록을 정리합니다.

---

## 1. 프로젝트 산출물 개요

| 구분 | 경로 | 식별자 / 결과물 | 상태 |
| :--- | :--- | :--- | :--- |
| **설계 시안·프로토콜 문서** | `docs/kr/flow-text-design.md` | BLE GATT UUID, 청크 JSON, 바이너리 `FONT_TX`, ESP-NOW 명세 | 완료 |
| **ESP-Mosaico 펌웨어** | `projects/flow_text/` | `flow_text` (`v1.0.0`, `esp32s31`) | 시뮬레이터 + 실기 배포·검증 완료 |
| **Android 컨트롤러 앱** | `projects/mosaico-text-android/` | `dev.wonsama.mosaicotext` (`Mosaico Text`), `app/build/outputs/apk/debug/app-debug.apk` | 디버그 APK 빌드 완료 |

> **프로젝트명 참고:** `mosaico.py project init`은 ASCII 영문자·숫자·밑줄(`_`)만 허용하므로 단말 펌웨어 프로젝트 디렉터리와 이름은 `projects/flow_text`로 생성했습니다.

---

## 2. ESP-Mosaico 펌웨어 구현 (`projects/flow_text`)

### A. 컴포넌트별 책임 및 주요 파일

| 컴포넌트 / 경로 | 주요 파일 | 구현 책임 |
| :--- | :--- | :--- |
| **전광판 UI·렌더러** (`components/app_hello/`) | `include/app_hello.h`, `app_hello.c`, `flow_renderer.h`, `flow_renderer.c`, `ui/main.json`, `fonts/builtin_kr.ttf` | 포터블 FreeType 2 8-bit 안티앨리어싱 렌더러, 내장 한글+영문 TTF(`JalnanGothicTTF`) 임베딩, 2색 선형 그라데이션(좌→우·상→하) / 무지개 HSV / 단색 / 배경색, `NONE` R60 자동 피팅 및 4방향(`L→R`, `R→L`, `T→B`, `B→T`) 스크롤, 속도 3단, 글자 크기 3단, 목록 순차 반복 재생, 짧은 탭(일시정지/재개) & 롱터치(R60 안전 영역 상태 오버레이) |
| **디스플레이 어댑터** (`components/app_display/`) | `app_display.c` | CO5300 480×480 QSPI AMOLED + 터치 초기화, GSP 커스텀 캔버스 FreeType 실행용 `esp_gsp` 렌더 태스크 스택 32 KB PSRAM 할당(`task_stack_psram=true`, `task_stack_size=32768`) |
| **Vibe 설정 재사용** (`components/app_config/`) | `app_config.c` | `sysmeta` 파티션 `vibe_prefs/brightness`를 `NVS_READONLY`로 읽어 화면 밝기 반영(범위 20~100, 기본 80) |
| **NAND 폰트 저장소 & 영속화** (`components/app_font_store/`) | `app_font_store.c` | SPI NAND 상단 영역 CRC32 기반 폰트 카탈로그, zlib 압축 TTF 스트림 수신·해제·CRC32 무결성 검증, `FONT_LIST` JSON 생성, NVS 설정 영속화(재부팅 후 마지막 상태 복원) |
| **BLE GATT 서버** (`components/app_ble_text/`) | `app_ble_text.c` | NimBLE Peripheral(`Mosaico-Text-<MAC하위4자리>`, MTU 512, 연결 해제 시 자동 재광고), 청크 JSON 프레이밍(`STATE_CTRL`, `FONT_LIST`), 바이너리 `FONT_TX`(`0x01` BEGIN ~ `0x05` DELETE, 진행률·취소·삭제 Notify) |
| **N대 자석 확장 (ESP-NOW)** (`components/app_mesh_sync/`) | `app_mesh_sync.c` | 듀얼 BMM150 자석 스냅 감지(`mosaico_mag_classifier`), `mosaico_peer_link` + `mosaico_mesh` 격자 토폴로지(최대 16대), BLE 연결 단말 자동 마스터 승격, 설정 청크 브로드캐스트, 200 ms 위상 틱 동기화, 미보유 폰트 온디맨드 ESP-NOW 전파 |
| **앱 진입점·설정** (`main/`, `sdkconfig.defaults`) | `main/main.c`, `main/idf_component.yml`, `sdkconfig.defaults` | 컴포넌트 배선, NimBLE + Wi-Fi SW 공존(`CONFIG_ESP_COEX_SW_COEXIST_ENABLE=y`), PSRAM 오프로드 및 내부 DMA SRAM 예약 설정 |

### B. 시뮬레이터 및 실기 검증 결과

1. **호스트 시뮬레이터 (`gsp-sim`) 검증**
   - 명령: `.venv/bin/python mosaico.py project sim --project projects/flow_text --headless --duration 2`
   - 결과: 종료 코드 `0`, `hello_backend: count=2, last_error=0` (macOS FreeType 2 연동 렌더링 정상)

2. **실기 배포 및 라이브 상태 증거 (`2026-12-09`)**
   - **대상 단말**: Device ID `4553502d4952495301001c2904d105cc` (Wi-Fi MAC `1c:29:04:d1:05:cc`, BT MAC `1c:29:04:d1:05:cd`)
   - **배포 Operation ID**: `f67da147-70fa-4189-bb7b-8dff7fae344b` (`status: succeeded`, `validated: true`, `healthy: true`)
   - **라이브 상태 (`device-status`)**:
     - `firmware_mode`: `normal`
     - `project_name`: `flow_text`, `app_version`: `1.0.0`
     - `boot_id`: `2412343592909634403`, `crash_count`: `0`
     - 가용 메모리: `free_spiram` 약 27 MB (`26,969,540` B), CO5300 QSPI DMA 프레임 오류 `0`건
   - **라이브 부팅 로그 (`mosaico.py iris logs --snapshot`)**:
     - `ESP-NOW peer link & mesh ready (id=0x1c2904d105cc)`
     - `Dual BMM150 magnetic snap detection ready`
     - `BLE advertising as 'Mosaico-Text-05CD'`
     - `flow-text ready (Mosaico-Text-05CD)`
   - **실기 라이브 스크린샷**:

![실기 flow_text 라이브 스크린샷](assets/flow_text_device_live.png)

> 순수 검정 OLED 배경 위 한글(`다!`) + 영문(`ESP-Mo`) FreeType 8-bit 안티앨리어싱 및 2색 가로 선형 그라데이션 렌더링 확인 완료.

---

## 3. Android 컨트롤러 앱 구현 (`projects/mosaico-text-android`)

- **스택**: Gradle 8.12, AGP 8.7.3, Kotlin 2.1.0, Jetpack Compose Material 3 (`compileSdk=35`, `minSdk=26`, `targetSdk=35`)
- **주요 모듈**:
  - `model/FlowTextModels.kt`: 설정 모델, 열거형, 최근 사용 5색 FIFO 규칙(`applyRecentColorFifo`)
  - `data/LocalPrefsStore.kt`: `SharedPreferences` 기반 설정·최근 색상 영속화 및 `filesDir/fonts/` 로컬 TTF 보관
  - `ble/MosaicoBleManager.kt`: `Mosaico-Text-*` BLE 스캔, GATT 연결·MTU 512 협상·CCCD 구독·자동 재연결, 청크 JSON 송수신, `Deflater`(zlib) + `CRC32` 기반 바이너리 `FONT_TX` 업로드·진행률·취소·삭제
  - `ui/ColorPickerDialog.kt`: 인터랙티브 2D SV 영역 + Hue 레인보우 슬라이더 + HEX 직접 입력 피커
  - `ui/MosaicoTextViewModel.kt`: 단말 상태 동기화, TTF `OpenDocument` 임포트·SHA-256 해시 비교, 신규 폰트만 선택 전송 및 동기 삭제
  - `ui/MosaicoTextScreen.kt`: 다크 Material 3 UI(BLE 연결·합체 대수 배지, 롱프레스 드래그 순서 변경·수정↔저장·삭제·`+ 추가` 문구 목록, 흐름·속도 선택, 폰트 콤보·전송 진행률·취소·크기 3단, 단일색/2색 좌→우·상→하 그라데이션/무지개색 + 최근 5색 FIFO + 6번째 팔레트 + 배경색)
- **빌드 검증**: `./gradlew assembleDebug` 성공 → `projects/mosaico-text-android/app/build/outputs/apk/debug/app-debug.apk` 생성

---

## 4. 구현·배포 중 해결한 주요 기술 이슈

상세 원인 및 재사용 설정은 [로컬 빌드·배포 트러블슈팅 노트](build-and-deploy-notes.md#3-확인된-오류-및-해결-기록-트러블슈팅)와 저장소 루트 [AGENTS.md](../../AGENTS.md#local-host--workflow-notes)에 반영했습니다.

1. **`mosaico.py project init` 하이픈 불가**: `flow-text` 대신 `flow_text` 사용.
2. **ESP-IDF 6.2 `json` 컴포넌트 이동**: `espressif/cjson`을 Registry 의존성으로 추가하고 `espressif__cjson` 링크.
3. **BT+Wi-Fi 활성화 시 `idf.py build` 부트로더 크기 초과**: `CONFIG_APP_BUILD_BOOTLOADER=n` 및 `idf.py app` / `mosaico.py iris system-update`로 `system-update-bundle` 빌드.
4. **`esp_gsp` 태스크 스택 오버플로**: 커스텀 캔버스 내 FreeType 2 호출 시 기본 12 KB 스택 초과 → 32 KB로 확장.
5. **CO5300 OLED QSPI DMA `ESP_ERR_NO_MEM`**: BLE+Wi-Fi+FreeType 동시 사용 시 내부 SRAM 부족 → `esp_gsp` 32 KB 스택·NimBLE·Wi-Fi/LWIP 버퍼를 PSRAM으로 오프로드하고 내부 DMA 예약 SRAM을 64 KB로 확보(동시에 `WIFI_RX_BA_WIN=6`과 `WIFI_STATIC_RX_BUFFER_NUM=6` 제약 충족).
6. **대형 구조체 스택 할당 제거**: `flow_text_config_t`(~3.2 KB) 및 512 B BLE 송수신 버퍼를 태스크 스택에서 제거해 PSRAM/모듈 상태로 이동.

---

## 5. 남은 수동 실기 확인 항목

- Android 실기기에 `app-debug.apk`를 설치하고 `Mosaico-Text-05CD`에 BLE 연결하여 문구·색상 실시간 반영, 커스텀 TTF 업로드·취소·삭제 E2E 테스트 수행.
- 2대 이상의 Mosaico 단말 자석 결합 상태에서 ESP-NOW 멀티 스크린 확장·위상 동기화 및 확장 단말 온디맨드 폰트 전파 확인.
