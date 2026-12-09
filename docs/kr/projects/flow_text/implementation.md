# flow-text / Mosaico Text 구현 내역 및 실기 검증 리포트

[한국어 문서 인덱스](../../README.md) | [전체 문서 인덱스](../../../README.md) | [설계 시안 및 프로토콜 명세](design.md) | [빌드·배포 트러블슈팅 노트](../../workspace/build-and-deploy-notes.md)

이 문서는 [확정 설계 명세](spec.md)와 [설계 시안 및 프로토콜 명세](design.md)를 바탕으로 구현한 ESP-Mosaico 전광판 펌웨어(`projects/flow_text`)와 Android 컨트롤러 앱(`projects/mosaico-text-android`)의 구현 구조, 검증 증거, 트러블슈팅 기록을 정리합니다.

---

## 1. 프로젝트 산출물 개요

| 구분 | 경로 | 식별자 / 결과물 | 상태 |
| :--- | :--- | :--- | :--- |
| **설계 시안·프로토콜 문서** | `docs/kr/projects/flow_text/design.md` | BLE GATT UUID, 청크 JSON, 바이너리 `FONT_TX`, ESP-NOW 명세 | 완료 |
| **ESP-Mosaico 펌웨어** | `projects/flow_text/` | `flow_text` (`v1.0.0` `FTM3`, `esp32s31`) | 시뮬레이터 + 3대 실기 배포·멀티스크린 검증 완료 |
| **Android 컨트롤러 앱** | `projects/mosaico-text-android/` | `dev.wonsama.mosaicotext` (`Mosaico Text`), `app/build/outputs/apk/debug/app-debug.apk` | 디버그 APK 빌드 및 실기기(`SM_F971N`) 설치·실행 완료 |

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
| **BLE GATT 서버** (`components/app_ble_text/`) | `app_ble_text.c` | NimBLE Peripheral-only(`Mosaico-Text-<MAC하위4자리>`, MTU 512, 연결 해제 시 자동 재광고), `ble_npl_callout` 기반 Notify 오프로드, 청크 JSON 프레이밍(`STATE_CTRL`, `FONT_LIST`), 바이너리 `FONT_TX`(`0x01` BEGIN ~ `0x05` DELETE, 진행률·취소·삭제 Notify, BLE 연결 단말 전용 정책 3.2-C) |
| **N대 자석 확장 (ESP-NOW)** (`components/app_mesh_sync/`) | `app_mesh_sync.c` | 듀얼 BMM150 자석 스냅 감지(`mosaico_mag_classifier`), `mosaico_peer_session` + `mosaico_mesh` 물리 토폴로지, `FTM3` 프로토콜(87 B 2청크 콤팩트 설정 + CRC16 + `config_rev` Pull 복구, 마스터 단일 권위 레이아웃 테이블 `cols`/`rows`/`slots[0..11]` 및 `cycle_ms` 위상 200 ms 브로드캐스트, 무선 `1×N` 상시 유지 + 자석 물리 순서 우선·기억 정책 3.1-A, `stale_timeout=6000ms` / `MAG_LINK_STALE_MS=8000ms`) |
| **앱 진입점·설정** (`main/`, `sdkconfig.defaults`) | `main/main.c`, `main/idf_component.yml`, `sdkconfig.defaults` | 컴포넌트 배선, NimBLE + Wi-Fi SW 공존(`CONFIG_ESP_COEX_SW_COEXIST_ENABLE=y`), PSRAM 오프로드 및 내부 DMA SRAM 예약 설정 |

### B. 시뮬레이터 및 실기 검증 결과

1. **호스트 시뮬레이터 (`gsp-sim`) 검증**
   - 명령: `.venv/bin/python mosaico.py project sim --project projects/flow_text --headless --duration 2`
   - 결과: 종료 코드 `0`, `hello_backend: count=2, last_error=0` (macOS FreeType 2 연동 렌더링 정상)

2. **실기 배포 및 라이브 상태 증거 (`2026-12-09`, 최신 `FTM3` 빌드)**
   - **공통 펌웨어 SHA-256**: `21969ee0bd77574d0567bade9e1e11fec12be4495718ee813175d84023a7cce4` (`flow_text` `v1.0.0`, `firmware_mode: normal`, `crash_count: 0`, CO5300 QSPI DMA 프레임 오류 `0`건)
   - **3대 물리 단말 배포·검증 결과**:

   | Device ID | Wi-Fi MAC / BLE 이름 | Operation ID | `boot_id` | 가용 내부 RAM (`free_internal`) | 비고 |
   | :--- | :--- | :--- | :--- | :--- | :--- |
   | `4553502d4952495301001c2904d105cc` | `1c:29:04:d1:05:cc` / `Mosaico-Text-05CD` | `30765488-e31a-4cca-9515-d5d89fbd2faa` | `11347559332695024283` | `115.7~117.7 KB` | 3대 라이브 메시 `total=3 grid=3x1 pos=(0,0) MASTER` 검증 완료 |
   | `4553502d4952495301001c2904d121f6` | `1c:29:04:d1:21:f6` / `Mosaico-Text-21F7` | `e7e7d297-d626-4c74-be54-495fb25c201a` | `3476738739828447515` | `106.6 KB` | 정상 구동 및 3대 연동 확인 |
   | `4553502d4952495301001c2904d11f88` | `1c:29:04:d1:1f:88` / `Mosaico-Text-1F89` | `f9e4c9b8-37e2-4f93-a35b-a94712497a17` | `12051470246465323676` | `106.4 KB` | 정상 구동 및 3대 연동 확인 |

   - **라이브 부팅 로그 (`mosaico.py iris logs --snapshot`)**:
     - `ESP-NOW peer link & mesh ready (id=0x1c2904d105cc)`
     - `Dual BMM150 magnetic snap detection ready` / `mosaico_mag: baseline captured`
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
- **빌드·설치 검증**: `./gradlew assembleDebug` 성공 → `projects/mosaico-text-android/app/build/outputs/apk/debug/app-debug.apk` 생성 및 실기기 `SM_F971N` (`R5KL70800BR`)에 `adb install -r -t` 설치 후 `MainActivity` 실행 확인

---

## 4. 구현·배포 중 해결한 주요 기술 이슈

상세 원인 및 재사용 설정은 [로컬 빌드·배포 트러블슈팅 노트](../../workspace/build-and-deploy-notes.md#3-확인된-오류-및-해결-기록-트러블슈팅)와 저장소 루트 [AGENTS.md](../../../../AGENTS.md#local-host--workflow-notes)에 반영했습니다.

1. **`mosaico.py project init` 하이픈 불가**: `flow-text` 대신 `flow_text` 사용.
2. **ESP-IDF 6.2 `json` 컴포넌트 이동**: `espressif/cjson`을 Registry 의존성으로 추가하고 `espressif__cjson` 링크.
3. **BT+Wi-Fi 활성화 시 `idf.py build` 부트로더 크기 초과**: `CONFIG_APP_BUILD_BOOTLOADER=n` 및 `idf.py app` / `mosaico.py iris system-update`로 `system-update-bundle` 빌드.
4. **`esp_gsp` 태스크 스택 오버플로**: 커스텀 캔버스 내 FreeType 2 호출 시 기본 12 KB 스택 초과 → 32 KB로 확장.
5. **CO5300 OLED QSPI DMA `ESP_ERR_NO_MEM`**: CO5300 DMA 전송이 `8라인 × 480 × 2 B = 7,680 B` × `10` 큐 = **75 KB**의 연속 내부 DMA 버퍼를 필요로 해 `free_internal` 48 KB 상태에서 실패 → `esp_gsp` 32 KB 스택·NimBLE(Peripheral-only)·Wi-Fi/LWIP 버퍼를 PSRAM으로 오프로드하고 Wi-Fi IRAM 옵션·AMPDU·GSP 비동기 디코드/이미지 캐시/전환 스냅샷을 비활성화하며 `CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=512`, `CONFIG_SPIRAM_MALLOC_RESERVE_INTERNAL=131072`로 설정 → `free_internal`을 **`106.4~117.7 KB`**(`total_internal` `414 KB → 497 KB`)까지 확보해 영구 해결.
6. **대형 구조체 스택 할당 제거**: `flow_text_config_t`(~3.2 KB), 512 B BLE 패킷 버퍼, `flat[520]`, `cps[96]` 등을 태스크 스택에서 제거해 PSRAM/모듈 상태로 이동.
7. **BLE 연결 메인 단말 정지 (`s_mesh.lock` 자기 데드락)**: `recompute_view_locked()`가 비재귀 뮤텍스 `s_mesh.lock`을 보유한 채 `on_mesh_view_changed()` → `app_ble_text_notify_state()` → `app_mesh_sync_get_view()`를 호출해 데드락(`mosaico_peer: receive queue full`) 발생 → 콜백 호출 전 락 해제 + `ble_npl_callout`을 통한 NimBLE 호스트 태스크 오프로드로 해결.
8. **자석 탈부착 시 N대 화면 출렁임(`2×1 ↔ 1×1`) 및 설정 전파 누락 (`FTM3` 전환)**:
   - 정책 3.1-A: 무선 `1×N` 확장을 상시 유지해 `1×1` 깜빡임을 제거하고, 자석 스냅 시 `mosaico_peer_session`/`mosaico_mesh` 물리 순서를 우선 반영·기억(`remembered_order_ids`). 마스터가 200 ms `SUB_TICK`마다 단일 권위 레이아웃 테이블(`cols`, `rows`, `slots[0..11]`, 96 B)과 `cycle_ms` 위상을 일괄 방송하며, `stale_timeout=6000ms` / `MAG_LINK_STALE_MS=8000ms`로 일시적 드롭 내성을 확보.
   - 콤팩트 설정 전파: 기존 3.2 KB(39청크) 대신 **87 B(2청크) 콤팩트 직렬화 + CRC16 + 64-bit 비순차 청크 마스크 + 3회 버스트 + `config_rev` Pull 복구(`SUB_CFG_REQ`)** 및 `boot_id` 상위 16-bit 기반 고유 `cfg_rev` 적용.
   - 정책 3.2-C: BLE 폰트 전송(`FONT_TX`)은 BLE 연결 단말 전용으로 유지하고 ESP-NOW 폰트 전파는 제거(슬레이브는 미보유 `font_id` 수신 시 현재 폰트 유지).
9. **배터리 단독 구동 시 부팅 ~4초 무한 재부팅 원인 진단 (`1c:29:04:d1:05:cc`)**:
   - **소프트웨어 패닉 배제 증거**: `mosaico.py iris crash` 조회 결과 `crash_count: 0`, `previous_boot_crash: false`, `crash_loop_triggered: false`, `reset_reason: 1` (`ESP_RST_POWERON`). 플래시에 남아 있던 코어덤프는 초기 개발 시점 구버전(`b7f4fb12...`, `firmware_sha_matches: false`)뿐이며 현재 `FTM3`(`21969ee0...`)에서는 패닉/예외가 단 1건도 발생하지 않음. USB 전원 연결 후 `mosaico.py iris run-app` + 12초 라이브 로그 검증 시 `free_internal: 117.7 KB`, 오류 `0`건으로 완전 정상 구동 확인.
   - **근본 원인 (하드웨어 저전압 브라운아웃)**: 부팅 후 **4.0~4.4초** 구간에 ① 480×480 CO5300 AMOLED 패널 점등, ② Wi-Fi 전체 RF 캘리브레이션(`W (4081) phy_init: failed to load RF calibration data (0xffffffff), falling back to full calibration`) + 기본 최대 송신 출력 **`CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=20` (+20 dBm)**, ③ BLE 기본 최대 송신 출력 **`CONFIG_BT_LE_DFT_TX_POWER_LEVEL_P9=y` (+9 dBm)**가 동시에 작동하며 순간 피크 전류가 급증. 배터리 잔량이 낮을 때 전압 강하(voltage droop)로 **`CONFIG_ESP_BROWNOUT_DET_LVL=7`**(최고 민감도) 또는 PMIC 저전압 리셋이 반복 발동.
   - **대응 및 저배터리 안정화 권장 설정**: 우선 USB로 배터리를 충전해 즉시 해소. 근거리 ESP-NOW/BLE 용도에서 저배터리 구동 내성을 높이려면 `projects/flow_text/sdkconfig.defaults`에 아래 두 항목을 추가한 뒤 `build/sdkconfig` 삭제·재빌드·배포:
     ```ini
     CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10
     CONFIG_BT_LE_DFT_TX_POWER_LEVEL_P0=y
     ```

---

## 5. 남은 수동 실기 확인 및 선택 개선 항목

- 3대 Mosaico 단말(`05cc`, `21f6`, `1f88`)의 자석 탈부착 및 BLE(`SM_F971N` ↔ `Mosaico-Text-*`) 실시간 문구·색상·폰트(`FONT_TX`) 변경 장시간 실사용 확인.
- (선택) 배터리 잔량이 낮은 상태에서도 부팅 ~4초 브라운아웃 없이 기동하도록 `CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10` / `CONFIG_BT_LE_DFT_TX_POWER_LEVEL_P0=y` 적용 빌드 및 3대 재배포 검토.
