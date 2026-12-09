# 워크스페이스 및 의존성 마이그레이션

[English](../../workspace-migration.md) | [简体中文](../../workspace-migration_CN.md) | [문서 인덱스](../README.md)

워크스페이스를 이동하거나 복제할 때는 각 사용자 애플리케이션의 독립 Git 저장소와 고정된 `utils`/`BSP` 서브모듈을 포함해 워크스페이스 전체를 함께 이동·복제하세요. Hello World와 빈 게임(blank) 프로젝트는 `utils`, `BSP` 및 캐시된 엔진 도구를 상대 경로로 참조합니다. 새 게임은 소스 오버라이드 없이 Registry에서 런타임을 해결합니다. 복제 후 `python mosaico.py game prepare`를 실행하세요. 소스 오버라이드가 있는 기존 앱은 [게임 마이그레이션](game-development.md#registry-런타임과-고정된-개발-도구)을 참고하세요. 빌드 캐시에는 절대 경로가 포함되므로 워크스페이스를 이동하거나 통합 구조를 바꾼 뒤에는 새 빌드 디렉터리를 구성해야 합니다. 이 워크스페이스는 단일 애플리케이션 단독 내보내기를 제공하지 않습니다.

이전에 생성된 Board Manager 코드도 `components/gen_bmgr_codes/gen_board_metadata.yaml`에 절대 경로 `board_path`를 기록합니다. 따라서 이미 빌드된 빈 게임/제품 게임에서는 `build/`만 지워서는 충분하지 않습니다. 생성된 컴포넌트를 `components/` 바깥으로 보관해 둔 뒤 `game build`가 새 워크스페이스 경로에 맞춰 재생성하도록 하세요. 사용자 정의 Board YAML은 소스 파일로 보존해야 합니다:

```sh
# 워크스페이스 전체를 이동하고 기존 빌드 캐시를 제거한 뒤:
python mosaico.py game prepare
# 해당 생성 디렉터리가 존재하고 이전 위치를 참조하는 경우에만 실행:
mv projects/my_game/components/gen_bmgr_codes projects/my_game/gen_bmgr_codes.before-move
python mosaico.py game build --project projects/my_game --target native
python mosaico.py game build --project projects/my_game --target iris
```

새 Registry 예제를 마이그레이션할 때 생성된 경로를 수동 편집하거나 절대 경로의 엔진 `override_path`를 추가하지 마세요. Iris 래퍼는 현재 소스 경로에서 생성되므로 이전 래퍼의 빌드 디렉터리나 설치 번들을 재사용하지 마세요. 의도적으로 로컬 엔진 체크아웃을 사용하는 기존 앱은 여전히 게임 가이드에 설명된 소스 오버라이드 마이그레이션이 필요합니다.

## 현재 소스 구조

| 소유 대상 | 경로 |
| --- | --- |
| 제품 런처, 템플릿 및 빌드 러너 | `submodule/esp-mosaico-utils/mosaico-tools/` |
| Vibe Mode 펌웨어 번들 | `submodule/esp-mosaico-utils/firmware/recovery/` |
| Recovery 스테이징 프로젝트 | `submodule/esp-mosaico-utils/mosaico-tools/recovery/` |
| 애플리케이션 어댑터 및 Recovery ABI | `submodule/esp-mosaico-utils/mosaico-tools/` |
| 공용 GSP 획득 도구 및 Ideas 리소스 | `submodule/esp-mosaico-utils/shared/` |
| 제품 보드 지원 및 주변장치 예제 | `submodule/esp-mosaico-bsp/` |
| 게임 런타임 | Registry `espressif2022/raylib-lite-engine` `0.1.1` |
| Host 및 빈 게임 런처/Board 도구 | `game prepare --json`이 보고하는 검증된 소스 캐시 |
| 공개 게임 및 전용 런처/Board 어댑터 | `game prepare --example <name> --json`이 보고하는 Registry 예제 캐시 |

Vibe Mode 소스는 `utils`에 포함되지 않으며, `firmware/recovery/`에는 검증된 번들이 들어 있습니다. 소스 빌드를 하려면 별도의 외부 펌웨어 프로젝트가 필요합니다. CMake include, 컴포넌트 경로, 자동화 및 픽스처는 공개 [애플리케이션 통합 계약](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/docs/application-integration.md)에 맞춰 업데이트하세요. 기존 컴포넌트 이름, 명령 이름, 프로토콜 필드 및 ABI 식별자의 `recovery` 표기는 그대로 유지되므로 모든 `recovery`를 기계적으로 치환하지 마세요.

## 워크스페이스 설정 및 애플리케이션

워크스페이스 `.mosaico.json`은 `schema_version: 2`를 사용합니다. 커밋된 설정과 경로를 대조·재생성하세요(CLI는 스키마 1을 거부합니다). 템플릿 디스크립터는 별개로 스키마 1을 계속 사용합니다. 프로젝트/디바이스 선택은 명시적으로 유지하며, 프로젝트 생성은 기본 프로젝트를 바꾸지 않습니다.

새 애플리케이션은 `main` 브랜치로 Git을 초기화하고 공용 품질 검사 설정을 포함합니다. 기존 애플리케이션은 자동으로 재작성되지 않습니다. 로컬 변경 사항을 보존하면서 현재 컴포넌트 구조와 검사를 의도적으로 통합하세요. Hello World는 씬/Host 어댑터를 `components/app_hello/`에, 디스플레이 정책을 `components/app_display/`에 둡니다. 빈 게임은 모델과 런타임 컴포넌트를 분리합니다. 엔진 예제 복사본은 제품 설치 전에 Iris 래퍼가 필요하므로 [게임 개발 가이드](game-development.md)를 참고하세요.

## 디바이스 및 Gateway 호환성

0.2 버전은 Gateway API 2, Iris 와이어 버전 2, Recovery ABI 2, `mosaico-retained-test-2m-v2` 레이아웃 및 `esp-iris-system-update/0.2` 번들을 사용합니다. 유지 파티션은 `vibe_mode`(`app/test`), 애플리케이션 파티션은 `main_app`(`app/ota_0`)입니다. 구버전 번들은 버전 문자열만 바꿔 마이그레이션할 수 없습니다. 기존 0.1 디바이스/Gateway는 원래 환경에서 증거를 보존하고 진행 중인 작업을 완료해야 합니다. 호스트 상태는 `esp-mosaico/0.2` 아래에 격리되며 구버전 계정과 재개 가능한 업로드 상태는 자동으로 가져오지 않습니다.

베이스 복구 전에는 로그, 유효한 Core Dump 및 필수 데이터를 보존하고, 기존 소유자의 정상 워크플로우로 소유권을 해제한 뒤 [업데이트 방식 선택](mosaico-cli.md#업데이트-방식-선택)을 따르세요. 미검증/비호환 베이스에는 `mosaico.py recover`를 사용하고, 재부팅 전후로 실시간 Device ID, Vibe Mode 준비 상태 및 목표 애플리케이션을 검증하세요. 마이그레이션 검사를 우회하기 위해 플래시를 지우거나 유지된 ID/자격 증명을 덮어쓰지 마세요. 기존 0.2 Gateway 이력은 데이터베이스 업그레이드 전 독립적인 상태/자격 증명 백업을 포함해 [프로젝트 이력 및 증거](project-gateway.md#프로젝트-이력-및-증거)를 따르세요.

정확한 ESP-IDF 리비전과 Python/타겟 요구사항은 [`AGENTS.md`](../../../AGENTS.md)에 명시된 기준을 따릅니다. 소스 업데이트가 검증된 사전 빌드 펌웨어를 자동으로 교체하거나 연결된 디바이스를 자동 업데이트하지는 않습니다.
