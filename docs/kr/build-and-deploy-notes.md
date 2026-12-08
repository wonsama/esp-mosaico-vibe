# ESP-Mosaico 로컬 빌드·배포 빠른 가이드 및 트러블슈팅 노트

[한국어 문서 인덱스](README.md) | [전체 문서 인덱스](../README.md) | [CLI 레퍼런스](mosaico-cli.md) | [게임 개발 가이드](game-development.md)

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

---

## 4. 확인된 로컬 단말 목록 (참고)

| Device ID | MAC 주소 | 비고 |
| :--- | :--- | :--- |
| `4553502d4952495301001c2904d105cc` | `1c:29:04:d1:05:cc` | `my_platformer` 설치 및 검증 완료 (`2026-12-08`) |
| `4553502d4952495301001c2904d121f6` | `1c:29:04:d1:21:f6` | `my_app` (모래시계) 배포 이력 |
| `4553502d4952495301001c2904d11f88` | `1c:29:04:d1:1f:88` | `my_app` (모래시계) 배포 이력 |
