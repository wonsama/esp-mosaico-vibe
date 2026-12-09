# ESP-Mosaico 로컬 빌드·배포 빠른 가이드 및 트러블슈팅 노트

[한국어 문서 인덱스](../README.md) | [전체 문서 인덱스](../../README.md) | [CLI 레퍼런스](../guides/mosaico-cli.md) | [게임 개발 가이드](../guides/game-development.md)

이 문서는 현재 로컬 개발 환경(macOS Apple Silicon + `fish`)에서 검증된 빌드·시뮬레이터·단말 배포 절차와 작업 중 확인·해결한 환경 이슈를 정리한 실전 노트입니다. 이후 빌드 및 단말 배포 작업 시 이 문서를 우선 참조합니다.

---

## 1. 로컬 개발 환경 요약

| 항목 | 설정 / 경로 | 비고 |
| :--- | :--- | :--- |
| **호스트 OS / 셸** | macOS (arm64) / `fish` | [`~/.config/fish/config.fish`](file:///Users/wonsama/.config/fish/config.fish)에 `pyenv` 및 `IDF_PATH` 등록 완료 |
| **호스트 Python** | `pyenv` Python `3.13.3` (`/Users/wonsama/.pyenv/shims/python`) | 워크스페이스 가상환경 `.venv/bin/python` (3.13.3)도 사용 가능 |
| **고정 ESP-IDF** | `/Users/wonsama/esp/esp-idf-master` | 고정 커밋 `7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe` (`esp32s31`, `v6.2.0`) |
| **ESP-IDF Python venv** | `/Users/wonsama/.espressif/python_env/idf6.2_py3.13_env` | Raylib 에셋 패킹용 `pillow`, `numpy` 설치 완료 |
| **컴파일러 (Host Sim)** | Apple Clang 21 (`/usr/bin/cc`) | `raylib-lite-engine` 캐시 들여쓰기 1줄 패치 적용 완료 |
| **한국어 문서 관리** | `docs/kr/` | 한국어 추가 문서는 모두 `docs/kr/`에 작성하고 인덱스에 등록 |

환경 상태 점검:

```fish
python mosaico.py doctor
```

---

## 2. 빠른 빌드·배포 치트시트

### A. 일반 앱 (`projects/<app>`) — GSP / ESP-IDF 앱

```fish
# 1. 앱 빌드 + 시스템 전체 업데이트 (신규 앱 / 파티션·리소스 변경 시)
python mosaico.py iris system-update --project projects/<app>

# 2. 코드만 변경된 경우 (파티션 테이블 동일 시 빠른 업데이트)
python mosaico.py iris app-update --project projects/<app>
```

### B. Raylib Lite 게임 (`projects/<game>`)

```fish
# 1. 브라우저 시뮬레이터 실행 (또는 헤드리스 스모크 테스트)
python mosaico.py game sim --project projects/<game>
python mosaico.py game sim --project projects/<game> --headless --frames 3

# 2. Iris 배포용 번들(.irisfw) 빌드
python mosaico.py game build --project projects/<game> --target iris
# → 콘솔 마지막 줄에 출력되는 절대 번들 경로 확인:
#   system update bundle: /Users/.../.codex-runs/mosaico/raylib-iris/<game>-bmgr-.../project/build/<game>-system-update.irisfw

# 3. 반드시 게임 프로젝트 디렉터리 안에서 --bundle로 설치 (--project와 병용 불가)
cd projects/<game>
python ../../mosaico.py iris system-update \
  --bundle "/절대경로/<game>-system-update.irisfw"
```

### C. 설치 후 필수 검증 (실물 증거 확인)

```fish
# 1. 라이브 단말 상태 확인 (Device ID, Boot ID, firmware_mode=normal, project_name, crash_count=0)
python mosaico.py iris device-status --project projects/<project> --json

# 2. 단말 화면 스크린샷 캡처 및 육안 확인
python mosaico.py iris screenshot /tmp/<project>_screen.png --project projects/<project> --json
# 3. 라이브 부팅/동작 로그 스냅샷 확인 (DMA 오류·BLE 광고 등 점검)
python mosaico.py iris logs --project projects/<project> --snapshot --disable-auto-color
```

> **다중 단말 연결 시:** `python mosaico.py iris list --details --json --project projects/<project>`로 대상 `device_id`를 확인한 뒤 `--device-id <DEVICE_ID>`를 추가합니다.

---

## 3. 확인된 오류 및 해결 기록 (트러블슈팅)

| 증상 / 오류 메시지 | 원인 | 해결 방법 / 주의사항 |
| :--- | :--- | :--- |
| **`fish`에서 `python` 명령을 찾지 못함** | `~/.zshrc`에만 `pyenv`가 설정되어 있고 `config.fish`에는 누락됨 | `~/.config/fish/config.fish`에 `pyenv init - fish` 및 `$PYENV_ROOT/shims` PATH 추가 완료 (`source ~/.config/fish/config.fish`) |
| **`mosaico.py doctor`에서 `idf-python`, `idf-environment` FAIL** | `fish` 환경에 `IDF_PATH`가 미설정되어 고정 체크아웃을 찾지 못함 | `~/.config/fish/config.fish`에 `set -gx IDF_PATH $HOME/esp/esp-idf-master` 추가 완료 |
| **`Project Gateway exited` (Gateway 로그에는 에러 없음)** | 실행 환경에 `HTTP_PROXY`/`HTTPS_PROXY`가 켜져 있고 `NO_PROXY`가 없어 `http://127.0.0.1:<port>/v2/health` 요청이 프록시로 우회 실패 후 10초 뒤 idle 종료됨 | 에이전트/프록시 셸에서 `mosaico.py iris ...` 실행 시 **`NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost`** 를 반드시 함께 지정 |
| **`game sim` 컴파일 실패 (`-Werror,-Wmisleading-indentation` in `raylib_lite_renderer.c:1688`)** | Apple Clang 21 + `-Wall -Wextra -Werror` 조합에서 업스트림 캐시의 `for`/`if` 뒤 같은 줄 `return;}`이 경고→에러로 중단됨 | `.codex-runs/mosaico/toolchains/raylib-lite-engine/040b84e75640c325bca45515a4135f4b1640fd82/src/renderer/raylib_lite_renderer.c` 1685행의 `return;`을 다음 줄로 분리 완료 *(캐시 삭제 후 `game prepare` 재실행 시 재적용 필요)* |
| **`game build --target iris` 실패 (`ModuleNotFoundError: No module named 'PIL'` / `numpy`)** | `raylib_lite_native_assets.cmake`가 호스트 Python이 아닌 **ESP-IDF 전용 가상환경**(`/Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python`)으로 `prepare_sprites.py`, `generate_audio.py`, `pack_game_assets.py`를 실행함 | ESP-IDF 가상환경에 `pillow`, `numpy` 설치 완료 (`/Users/wonsama/.espressif/python_env/idf6.2_py3.13_env/bin/python -m pip install pillow numpy`) *(ESP-IDF venv 재생성 시 재설치 필요)* |
| **Raylib 게임 배포 시 `Failed to resolve component 'gen_bmgr_codes'`** | `--bundle` 없이 `mosaico.py iris system-update --project projects/<game>`을 실행하면 Iris 래퍼가 아닌 원본 게임 폴더에서 직접 빌드를 시도함 | `game build --target iris`가 생성한 `.irisfw` 경로를 `--bundle`로 전달해야 함 |
| **`--bundle cannot be combined with --project or --skip-build`** | CLI 정책상 `--bundle`은 `--project`와 함께 쓸 수 없고, 멀티 프로젝트 워크스페이스 루트에서는 프로젝트 자동 선택도 실패함 | 반드시 **`cd projects/<game>`** 으로 이동한 뒤 `python ../../mosaico.py iris system-update --bundle "<절대경로>"` 실행 |
| **단말 1대 연결인데 `doctor`가 `Detected 2 compatible USB device(s)` 표시** | ESP-Iris 0.2 펌웨어가 물리 보드 1대당 USB CDC 2개(`ESP-Iris 0.2 console` + `ESP-Iris 0.2 data`)를 동시에 노출하고, `doctor`는 시리얼 포트 개수를 그대로 셈 | 정상 동작 (`serial_number` 동일). 실제 `iris` 명령은 1대 단말로 묶어 처리하므로 1대 연결 시 `--device-id` 생략 가능 |
| **`mosaico.py project init <name>` 실패 (exit 2)** | 프로젝트 이름에 하이픈(`-`) 등 허용되지 않는 문자가 포함됨 | ASCII 영문자·숫자·밑줄(`_`)만 사용 (예: `flow-text` → `flow_text`) |
| **`Failed to resolve component 'json'` (ESP-IDF 6.2)** | 고정 ESP-IDF 6.2 체크아웃에서 내장 `json` 컴포넌트가 제거되고 ESP Component Registry의 `espressif/cjson`으로 이동함 | `main/idf_component.yml`에 `espressif/cjson: "*"` 추가 후 `CMakeLists.txt`에서 `espressif__cjson` 참조 |
| **BT + Wi-Fi 동시 활성화 시 `idf.py build`에서 `Bootloader binary size 0x6120 bytes is too large` (`0x6000` 초과)** | 일반 Mosaico 앱은 보존된 Vibe Mode 부트로더를 재사용하는데, 일반 `idf.py build`가 부트로더까지 컴파일하려고 시도함 | `sdkconfig.defaults`에 `CONFIG_APP_BUILD_BOOTLOADER=n`을 두고, 앱 빌드는 `idf.py app` 또는 `mosaico.py iris system-update --project projects/<app>`(`system-update-bundle` 타깃) 사용 |
| **GSP 커스텀 캔버스에서 FreeType 2 직접 호출 시 `A stack overflow in task esp_gsp`** | GSP 자체 동적 TTF 페이스가 연결되지 않으면 `esp_gsp` 렌더 태스크에 기본 12 KB 스택만 할당되지만, FreeType 2 윤곽선 래스터라이저는 16~24 KB 이상 스택을 사용함 | `esp_gsp_esp_lcd_config_t`의 `task_stack_size = 32768` / `task_stack_size_freetype = 32768` 및 `sdkconfig.defaults`의 `CONFIG_ESP_GSP_RENDER_TASK_STACK_SIZE=32768` 설정 |
| **BLE + Wi-Fi(ESP-NOW) + FreeType 동시 실행 시 `panel_io_spi_tx_color` / `TE ticket submit failed: ESP_ERR_NO_MEM`** | CO5300 OLED QSPI DMA 전송이 `BSP_LCD_DMA_CHUNK_LINES=8` (`480×8×2=7,680 B`) × `trans_queue_depth=10` = **75 KB**의 내부 DMA 바운스 버퍼를 동시에 요구하는데, `esp_gsp` 32 KB 스택·NimBLE·Wi-Fi IRAM/AMPDU 버퍼가 내부 SRAM을 점유해 `free_internal`이 48 KB 이하로 고갈됨 (스크린샷은 정상이나 실물 OLED 갱신 실패) | 렌더 콜백에서 Flash/NVS I/O를 하지 않는 전제로 `config.task_stack_psram = true`, `CONFIG_FREERTOS_TASK_CREATE_ALLOW_EXT_MEM=y`, `CONFIG_ESP_GSP_RENDER_TASK_STACK_PSRAM=y`, `CONFIG_BT_NIMBLE_MEM_ALLOC_MODE_EXTERNAL=y`, `CONFIG_BT_NIMBLE_ROLE_CENTRAL=n`, `CONFIG_BT_NIMBLE_ROLE_OBSERVER=n`, `CONFIG_SPIRAM_TRY_ALLOCATE_WIFI_LWIP=y`, `CONFIG_ESP_WIFI_AMPDU_TX_ENABLED=n`, `CONFIG_ESP_WIFI_AMPDU_RX_ENABLED=n`, `CONFIG_ESP_WIFI_*IRAM_OPT=n`, `CONFIG_ESP_GSP_ENABLE_ASYNC_DECODE=n`, `CONFIG_ESP_GSP_ENABLE_IMAGE_CACHE=n`, `CONFIG_ESP_GSP_ENABLE_TRANSITION_SNAPSHOTS=n`, `CONFIG_SPIRAM_MALLOC_ALWAYSINTERNAL=512`, `CONFIG_SPIRAM_MALLOC_RESERVE_INTERNAL=131072` 적용 후 `build/sdkconfig` 삭제·재빌드 (`free_internal` `48 KB → 106~117 KB` 확보) |
| **`WIFI_RX_BA_WIN should not be larger than double of the WIFI_STATIC_RX_BUFFER_NUM`** | 내부 RAM 절감을 위해 `CONFIG_ESP_WIFI_STATIC_RX_BUFFER_NUM`만 줄이고 `WIFI_RX_BA_WIN`을 기본값으로 두어 컴파일 타임 체크에 걸림 | `CONFIG_ESP_WIFI_STATIC_RX_BUFFER_NUM=6`, `CONFIG_ESP_WIFI_RX_BA_WIN=6`처럼 `RX_BA_WIN <= 2 * STATIC_RX_BUFFER_NUM` 조건 유지 (또는 `CONFIG_ESP_WIFI_AMPDU_RX_ENABLED=n`으로 BA 비활성화) |
| **NimBLE/ESP-NOW 콜백에서 잠재적 스택 오버플로 위험** | `flow_text_config_t`(~3.2 KB)나 512 B 패킷 버퍼를 NimBLE 호스트 태스크(6 KB) 등 스택 지역 변수로 선언함 | `projects/AGENTS.md` 규칙(>128 B 스택 금지)에 따라 PSRAM 힙(`heap_caps_malloc(..., MALLOC_CAP_SPIRAM)`) 또는 모듈 소유 버퍼로 이동 |
| **BLE 연결 메인 단말 정지 + `mosaico_peer: receive queue full`** | 비재귀 뮤텍스(`s_mesh.lock`)를 잡은 상태(`recompute_view_locked`)에서 `on_mesh_view_changed` 콜백 → `app_ble_text_notify_state()` → `app_mesh_sync_get_view()`가 같은 락을 재획득하려다 자기 데드락(self-deadlock) 발생 (`mosaico_peer`·`flow_mesh`·`NimBLE`·`esp_gsp` 연쇄 정지) | 뮤텍스 해제(`xSemaphoreGive`) 후에만 외부 콜백을 호출하고, BLE 상태/폰트 목록 Notify는 `ble_npl_callout`으로 NimBLE 호스트 태스크에 오프로드 |
| **자석 탈부착 시 N대 확장 화면 출렁임(`2×1 ↔ 1×1`) 및 설정 전파 누락** | 3.2 KB(39청크) 설정 브로드캐스트의 무선 손실 및 슬레이브의 독립적인 레이아웃 폴백으로 자석 재결합/이탈 직후 화면 영역이 흔들리고 설정이 누락됨 | `FTM3` 프로토콜 적용: 87 B(2청크) 콤팩트 직렬화 + CRC16 + 64-bit 비순차 청크 마스크 + 3회 버스트 + `config_rev` Pull 복구(`SUB_CFG_REQ`), 마스터가 `SUB_TICK`(200 ms)에 단일 권위 레이아웃 테이블(`cols`, `rows`, `slots[0..11]`, 96 B)과 `cycle_ms` 위상 방송, 무선 `1×N` 상시 유지 + 자석 물리 순서 기억(`remembered_order_ids`) + `stale_timeout=6000ms` / `MAG_LINK_STALE_MS=8000ms` |
| **배터리 단독 구동 시 부팅 ~4초 지점 무한 재부팅 (`reset_reason: 1`, `crash_count: 0`, 신규 코어덤프 없음, USB 연결 시 정상)** | 소프트웨어 패닉이 아닌 **배터리 저전압 하드웨어 브라운아웃(Brownout) 리셋**. 부팅 4.0~4.4초 시점에 ① 480×480 CO5300 AMOLED 패널 점등, ② Wi-Fi 전체 RF 캘리브레이션(`phy_init: failed to load RF calibration data (0xffffffff), falling back to full calibration`) + 기본 최대 송신 출력 `CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=20`(+20 dBm), ③ BLE 기본 최대 송신 출력 `CONFIG_BT_LE_DFT_TX_POWER_LEVEL_P9=y`(+9 dBm)의 피크 전류가 겹치면서 배터리 전압이 순간 강하해 `CONFIG_ESP_BROWNOUT_DET_LVL=7`(최고 민감도) 또는 PMIC 저전압 리셋을 유발 | USB 전원으로 배터리를 충분히 충전. 저배터리 환경에서도 안정 구동하려면 근거리 ESP-NOW/BLE용으로 `sdkconfig.defaults`에 `CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10`(+20 dBm → +10 dBm) 및 `CONFIG_BT_LE_DFT_TX_POWER_LEVEL_P0=y`(+9 dBm → 0 dBm)를 추가하고 `build/sdkconfig` 삭제 후 재빌드·배포 |
| **`mosaico.py iris logs --tail` / `--duration` 인식 불가 오류** | `iris logs` 서브커맨드가 `--tail`/`--duration` 옵션을 지원하지 않음 | 보유 로그 즉시 조회는 `--snapshot --disable-auto-color`, 시간 제한 추적은 `--timeout <초>` 사용 |

---

## 4. 확인된 로컬 단말 목록 (참고)

| Device ID | MAC 주소 | 비고 |
| :--- | :--- | :--- |
| `4553502d4952495301001c2904d105cc` | `1c:29:04:d1:05:cc` | `flow_text` (`v1.0.0` `FTM3`, `sha256: 21969ee0...`, BLE `Mosaico-Text-05CD`) 설치 및 3대 멀티스크린·전원 진단 검증 완료 (`2026-12-09`) / 이전 `my_platformer` 검증 이력 |
| `4553502d4952495301001c2904d121f6` | `1c:29:04:d1:21:f6` | `flow_text` (`v1.0.0` `FTM3`, `sha256: 21969ee0...`, BLE `Mosaico-Text-21F7`) 설치 및 실기 검증 완료 (`2026-12-09`) / 이전 `my_app` 배포 이력 |
| `4553502d4952495301001c2904d11f88` | `1c:29:04:d1:1f:88` | `flow_text` (`v1.0.0` `FTM3`, `sha256: 21969ee0...`, BLE `Mosaico-Text-1F89`) 설치 및 실기 검증 완료 (`2026-12-09`) / 이전 `my_app` 배포 이력 |
