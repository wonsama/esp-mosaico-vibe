# Mosaico 게임 개발 시작 가이드

[English](../../game-development.md) | [简体中文](../../game-development_CN.md) | [문서 인덱스](../README.md)

게임 개발에는 **Raylib Lite Engine**(`espressif2022/raylib-lite-engine`, `0.1.1` 버전 고정)을 우선 사용하세요. 엔진은 완성된 레퍼런스 게임, 런타임, 렌더링, 에셋, 동작 테스트 및 Host 시뮬레이션을 담당합니다. BSP는 제품 보드 지원과 주변장치 예제를 담당합니다. 네이티브 엔진 예제는 자체 Board Manager 어댑터를 사용하므로 네이티브 빌드만으로는 Iris나 유지되는 Vibe Mode 레이아웃이 추가되지 않습니다.

## 문서 읽기 경로 및 버전

이 문서는 **Mosaico에서의 게임 생성, 시뮬레이션, 빌드 및 설치**를 다룹니다. 게임 아키텍처와 API 세부 사항은 아래 엔진 문서에서 관리하며, 관련 스킬은 전체 절차를 반복하는 대신 실행 제약 사항을 유지합니다.

런타임은 `0.1.1`에 고정되어 있으며, 도구와 아래 기술 레퍼런스는 `utils`의 `raylib-toolchain.json`에 기록된 리비전을 사용합니다. 컴포넌트 업데이트 없이도 그대로 사용할 수 있습니다. 문서는 도구 캐시가 아닌 소유 저장소에서 관리합니다.

| 작업 | 기술 레퍼런스 |
| --- | --- |
| 모델/뷰/피드백/모듈 코드 구조화 및 `game.sim.json` 선언 | [게임 개발 가이드 (EN)](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/docs/game-development.EN.md) |
| 렌더링 경로 선택 및 입력·피드백·에셋 매니페스트 설계 | [재사용 가능한 설계 (EN)](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/docs/reference-designs.EN.md) |
| 스레드, 수명 주기, 프레임 소유권, 입력, 오디오 및 저장 확인 | [공개 API 계약](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/API.md) |
| 공개, 저수준 또는 Raylib 호환 인터페이스 선택 | [API 사용 경계 (CN)](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/docs/custom-api.CN.md) |
| Scene 수명 주기, 히트 테스트, 멀티 포인터 및 포커스 구현 | [Scene/UI 계약 (CN)](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/docs/scene-ui.CN.md) |
| 녹화된 입력, 상태 출력 및 Host 옵션 설정 | [Host 레퍼런스](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/host/README.md) |
| 완성된 레퍼런스 게임 선택 | [예제 및 보드 매트릭스](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/examples/README.md) |

위 자료는 단계별 튜토리얼이 아닌 아키텍처·API 레퍼런스입니다. 먼저 아래 절차대로 프로젝트를 생성한 뒤 필요한 레퍼런스를 참고하세요. 엔진 단독 CLI 대신 이 페이지의 `mosaico.py` 명령을 사용하며, 설치와 복구는 [제품 CLI 가이드](mosaico-cli.md)를 따릅니다. 도구 캐시 위치를 확인하려면 `python mosaico.py game prepare --json`을 실행하세요. 오프라인 환경에서도 해당 캐시에서 동일한 문서와 `include/` 헤더를 읽을 수 있습니다.

## 빈 게임(blank)으로 시작하기

Python 3.10+, Git 2.28+ 및 호스트 C 컴파일러가 필요합니다. `mosaico.py`를 실행하는 Python 환경에 Host 의존성을 설치하세요(예제 에셋 생성기에는 NumPy가 필요합니다). `utils`와 `BSP`를 초기화하며, 엔진은 Registry 의존성으로 해결됩니다:

```sh
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python -m pip install Pillow numpy
python mosaico.py game prepare
python mosaico.py game create my_game
python mosaico.py game sim --project projects/my_game
python mosaico.py game sim --project projects/my_game --headless --frames 120
# 첫 빌드 시 의존성 다운로드와 Board Manager 설정 생성이 자동으로 수행됩니다.
python mosaico.py game build --project projects/my_game
python mosaico.py iris system-update --project projects/my_game
```

기본 `game build`는 펌웨어를 컴파일합니다. Iris가 통합된 이 프로젝트에서는 `iris system-update --project`가 `.irisfw` 번들을 생성하고 설치합니다.

기본 `blank` 템플릿은 검은색 480×480 RGB565 화면으로 시작합니다. Host/디바이스 진입점, Iris 서비스 및 유지 레이아웃(retained layout)이 포함되어 있으며, 예제 게임플레이, GSP 캔버스 플레이스홀더, 아틀라스, 오디오 또는 게임 리소스 파티션은 포함하지 않습니다. 펌웨어는 워크스페이스에 고정된 ESP-IDF를 사용합니다. 빈 보드나 미검증 보드는 [업데이트 방식 선택](mosaico-cli.md#업데이트-방식-선택)에 따라 먼저 프로비저닝하세요.

| 경로 | 역할 |
| --- | --- |
| `components/app_game/` | 순수 C 모델 및 게임플레이 상태 |
| `components/app_game_runtime/` | 엔진 수명 주기/입력 어댑터, 렌더링 및 JSON 직렬화 |
| `main/game_entry.c` | 게임 모듈 선택 |
| `game.sim.json` | Host와 디바이스가 공유하는 소스 목록 |

위 표는 `blank` 템플릿의 코드 위치를 설명하며, 레퍼런스 게임의 모델/뷰/피드백 아키텍처는 상단 기술 레퍼런스를 참고하세요. 밝기, Wi-Fi, 언어 등의 설정 상속은 [Vibe Mode 설정 재사용](vibe-settings.md)에 따라 디바이스 어댑터에서 읽으세요.

## Registry 런타임과 고정된 개발 도구

새 게임은 `override_path` 없이 `espressif2022/raylib-lite-engine: "==0.1.1"`을 선언하며, IDF가 `managed_components/`로 펌웨어 런타임을 다운로드합니다. 이 컴포넌트에는 Host 시뮬레이터가 포함되지 않으므로, `game prepare`가 고정된 소스 아카이브에서 일치하는 Host 도구와 빈 게임 런처/Board 헬퍼를 다운로드하고 SHA-256을 검증한 뒤 워크스페이스 실행 디렉터리 아래에 캐시합니다. 버전, 리비전, 해시 정보는 `utils`의 `mosaico-tools/raylib-toolchain.json`에 기록되어 있습니다. Host에서 사용하는 캐시된 런타임 소스는 Registry 컴포넌트 소스와 일치합니다. 첫 실행에는 네트워크가 필요하지만 이후에는 검증된 캐시를 오프라인으로 재사용합니다. `game create`, `game sim`, `game build`는 캐시를 자동으로 준비합니다(단, 빈 게임 `game create --dry-run`은 다운로드하지 않음). 자동화나 Board Manager 생성에 정확한 경로가 필요하면 `game prepare --json`을 사용하세요.

엔진 개발 목적에 한해 `.mosaico.json`의 `dependencies.raylib`을 로컬 소스 체크아웃으로 지정할 수 있습니다(유효하지 않은 명시 경로는 폴백 없이 오류를 발생시킵니다). 이 설정은 Host 및 빈 게임 도구에만 적용되며 Registry 예제나 펌웨어 런타임에는 적용되지 않습니다. 수정된 런타임을 컴파일하려면 앱의 엔진 매니페스트 의존성에 `override_path`를 명시적으로 추가해야 합니다. 일반 애플리케이션은 정확한 Registry 고정 버전을 유지합니다.

기존 게임은 자동으로 재작성되지 않습니다. 마이그레이션하려면 엔진 `override_path`를 제거하고 `==0.1.1`로 고정한 뒤, `RAYLIB_LITE_ENGINE_ROOT`가 준비된 툴체인(CLI 환경 변수 권장)을 가리키도록 하고 해당 경로 기준으로 Board Manager 파일을 재생성하세요. 마이그레이션을 위해 기존 빌드나 소스 체크아웃을 삭제하지 말고, 오래된 경로 때문에 재구성이 막히면 별도의 빌드 디렉터리를 사용하세요.

## 엔진 예제로 시작하기

`game create`/`game new`는 `blank` 외에 `shooter`, `sky-hop`, `tower-defense`, `last-zone`, `living-worlds`, `neon-rift-rally` 템플릿을 지원합니다. 예제는 Registry `0.1.1` 버전에서 전용 `shared/` 런처 및 Board와 함께 다운로드되어 사용자 프로젝트로 복사됩니다. 첫 다운로드에는 고정된 ESP-IDF 환경(`IDF_PATH` 또는 `--idf-path`)이 필요하지만, 이미 캐시된 예제는 SDK나 네트워크 없이 생성할 수 있습니다. 빈 게임과 예제 생성 모두 `--dry-run` 시 아무것도 다운로드하지 않습니다.

예제를 독립적으로 다운로드해 위치를 확인하는 업스트림 명령은 다음과 같습니다:

```sh
# last_zone_extraction/ 디렉터리를 생성할 위치에서 실행하세요.
idf.py create-project-from-example "espressif2022/raylib-lite-engine=0.1.1:last_zone_extraction"
```

워크스페이스에서는 동일한 작업을 버전별 캐시로 다운로드하고 경로를 출력합니다:

```sh
python mosaico.py game prepare --example last_zone_extraction --json
```

`game build last_zone_extraction --target iris` 및 이름 기반 게임 시뮬레이션은 같은 이름의 소스 트리 예제가 아니라 이 Registry 예제 캐시를 사용합니다. 직접 수정할 복사본에는 명시적 프로젝트 경로를 사용하세요.

```sh
python mosaico.py game create my_platformer --template sky-hop
python mosaico.py game sim --project projects/my_platformer
python mosaico.py game build --project projects/my_platformer --target iris
```

CLI가 해당 프로젝트의 Gateway를 선택하도록 게임 프로젝트 디렉터리에서 빌드가 출력한 절대 번들 경로(`--bundle`)로 설치하세요 (`--bundle` 없이 `--project`만으로 실행하면 래퍼 밖 원본 디렉터리를 직접 빌드하려다 `gen_bmgr_codes` 누락 오류가 발생합니다):

```sh
(
    cd projects/my_platformer &&
    python ../../mosaico.py iris system-update \
        --bundle "/absolute/path/to/my_platformer-system-update.irisfw"
)
```

`game build`의 기본값은 `--target native`이며 제공된 소스를 그대로 빌드합니다. `--target iris`는 워크스페이스 실행 디렉터리 아래에 생성된 프로젝트로 제품 서비스와 호환 파티션을 추가한 뒤 System Update 번들을 출력합니다. `game build sky_hop --target iris`처럼 이름 기반 Registry 예제도 지원합니다. 빌드는 펌웨어를 설치하지 않으며 Native와 Iris 출력은 별도 디렉터리를 사용합니다. 래퍼는 `main/`과 선택적 `components/`만 참조하며, 소스의 최상위 파티션 테이블이나 사용자 정의 최상위 CMake 로직은 사용하지 않습니다. 리소스는 컴포넌트 CMake 파일에 선언하세요. 자세한 내용은 [통합 계약](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/docs/application-integration.md#user-owned-raylib-lite-games)을 참고하세요.

모든 생성 명령은 `--dry-run`을 지원하며, 기존 대상 경로 덮어쓰기를 거부하고 독립 Git 저장소와 품질 검사 설정을 초기화합니다([프로젝트 생성 및 선택](project-init.md) 참고).

네이티브 `game build`, `game sim`, `game run`에서 사용하는 이름 기반 예제는 빌드/설정 출력을 포함해 공용 Registry 예제 캐시를 임시 작업 공간으로 사용합니다. 같은 이름의 예제에 대한 작업은 순차적으로 실행하세요. 동시 작업이나 코드 수정이 필요하면 `game create`로 별도 프로젝트를 생성하세요(Iris 빌드는 별도의 래퍼 디렉터리를 사용합니다).

## 자동 Board Manager 준비

`game build`는 누락된 Board Manager 설정을 자동으로 준비하므로 초기 빌드 실패를 거치거나 전역 생성기를 따로 설치할 필요가 없습니다. 기존 설정은 보존되며 Iris 빌드는 별도 래퍼 설정을 사용합니다. CLI가 불완전하거나 불일치하는 설정을 보고하면 `components/gen_bmgr_codes`를 `components/` 바깥으로 백업한 뒤 빌드를 다시 실행하세요. Board YAML을 수정한 뒤에도 동일하게 진행합니다. 생성 및 검증 세부 사항은 [통합 계약](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/docs/application-integration.md#user-owned-raylib-lite-games)을 참고하세요.

빌드할 때는 일반 콘솔 출력을 유지하세요. 현재 리비전의 `game build --target iris`는 성공 시 번들 경로를 콘솔에 출력하며, `--json`은 구조화된 결과 객체를 출력하지 않습니다. 설치는 별도의 `mosaico.py` 작업으로 수행합니다. 네이티브 펌웨어 산출물은 소스 프로젝트의 `build/` 디렉터리(`build/<CMake-project-name>.bin`)에 유지되며 네이티브 CLI 요약에는 해당 경로가 출력되지 않습니다.

기본 제품 게임 빌드는 유지되는 베이스 부트로더를 다시 빌드하지 않고 애플리케이션과 리소스만 컴파일합니다. 명시적인 부트로더 빌드 및 호환성 검사는 그대로 사용할 수 있으며 파티션 오프셋은 변경되지 않습니다.

## 시뮬레이터 및 디바이스 검증

Host에는 C 컴파일러와 Pillow가 필요하며 텍스처/에셋 변환 도구에는 NumPy도 필요합니다. 별도의 브라우저 게임 로직이 아니라 디바이스와 공유되는 C 모델과 RGB565 렌더링을 실행하세요. 입력, 점수, 충돌, 일시정지 및 재시작 흐름을 검증하고 반복 가능한 검사를 위해 녹화된 입력을 활용하세요. 고정 프레임 수만 실행했다고 인터랙션 동작이 검증되는 것은 아닙니다.

표시된 크기에서 실제 브라우저 클릭, 키보드 입력 및 좌표 매핑을 확인하세요. 로컬/SSH 연결 문제는 [시뮬레이터 프리뷰 연결 문제 해결](simulator-preview.md)을 참고하세요. Host 시뮬레이터가 모든 Scene, UI, 저장 또는 오디오 모듈을 다루지는 않으므로, 터치·디스플레이·오디오 및 성능은 [디바이스 증거 워크플로우](project-gateway.md#실시간-증거-및-다음-단계)로 실물에서 검증해야 합니다(Host 타이밍은 실물 FPS와 다릅니다).
