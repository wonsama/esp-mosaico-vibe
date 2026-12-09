# 프로젝트 생성 및 선택

[English](../../project-init.md) | [简体中文](../../project-init_CN.md) | [문서 인덱스](../README.md)

초기 워크스페이스에는 미리 생성된 애플리케이션이 없습니다. 개별 공개 도구가 더 낮은 버전을 지원하더라도 이 워크스페이스는 **Python 3.10+** 및 **Git 2.28+** 를 요구합니다. 애플리케이션을 생성하려면 `utils` 서브모듈만 초기화하면 됩니다.

```sh
git submodule update --init submodule/esp-mosaico-utils
python mosaico.py project init my_app --dry-run
python mosaico.py project init my_app
```

템플릿은 `esp-mosaico-utils/mosaico-tools/templates/hello_world/`에 있습니다. 새 프로젝트는 기본적으로 `projects/my_app`에 생성됩니다. 프로젝트 생성에는 BSP, 게임 엔진, ESP-IDF 또는 실물 디바이스가 필요하지 않으며 Gateway도 시작하지 않습니다. 생성에 실패하면 해당 시도에서 기록된 파일을 정리합니다. 기존 대상 경로를 덮어쓰지 않으며 기본 프로젝트 설정도 자동으로 변경하지 않습니다.

워크스페이스 `.mosaico.json`은 `schema_version: 2`를 사용하며, 템플릿 디스크립터는 스키마 1을 유지합니다. 기존 워크스페이스는 [마이그레이션 가이드](workspace-migration.md)를 참고하세요. `workspace.init_template`으로 사용자 정의 디스크립터를 지정할 수 있고, `workspace.projects_dir`로 출력 위치를 변경할 수 있습니다(단, 워크스페이스 내부 경로여야 함). 템플릿 형식과 경로 변수는 [애플리케이션 통합 가이드](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/docs/application-integration.md)를 참고하세요.

생성 시 `main` 브랜치로 독립된 Git 저장소를 초기화하고, 누락된 Git/에디터/품질 검사 설정을 보완하면서 템플릿 고유 설정을 유지합니다. 파일을 스테이징하거나 커밋하지 않으며 원격 저장소 설정이나 훅 설치도 수행하지 않습니다. 새 프로젝트 디렉터리에서 `tools/quality/README.md`를 따라 고정된 품질 검사를 설치하고 활성화하세요. 공용 체커는 `utils`에 유지되며, 프로젝트에는 정책 파일과 상대 참조만 포함됩니다.

Hello World 템플릿의 디렉터리 구조는 책임별로 분리되어 있습니다:

| 경로 | 역할 |
| --- | --- |
| `main/main.c` | 디바이스 시작 및 의존성 조합(composition) |
| `components/app_hello/` | 포터블 C UI 컨트롤러 및 공개 API |
| `components/app_hello/ui/` | 작성된 씬(scene) 및 폰트 |
| `components/app_hello/host/` | 동일한 컨트롤러를 사용하는 데스크톱 네이티브 어댑터 |
| `components/app_display/` | BSP 디스플레이 및 터치 정책 |

`project sim`은 컴포넌트의 씬과 Host 백엔드를 자동으로 찾습니다. 이전 방식인 루트 `ui/main.json` 및 `pc/` 구조도 계속 지원됩니다. 씬이 여러 개인 경우 `--scene PATH`를 사용할 수 있지만, 이 옵션은 C 콜백 없는 씬 전용 렌더링을 선택하므로 애플리케이션 동작을 검증할 때는 생략해야 합니다.

프로젝트 선택은 다음 순서를 따릅니다: 명시적 `--project` → 현재 작업 중인 프로젝트 → 사용자가 설정한 유효한 기본 프로젝트 → 생성된 유일한 프로젝트. 프로젝트가 없으면 CLI가 생성을 안내하고, 여러 개가 있으면 명시적 선택을 요구합니다. 애플리케이션 선택 대상에서 Recovery 스테이징 프로젝트는 제외됩니다. 명시적 `--project` 경로는 명령을 호출한 디렉터리를 기준으로 해석됩니다. 워크스페이스 내 어느 하위 디렉터리에서든 진입점을 호출할 수 있으며 `--workspace PATH`로 워크스페이스를 지정할 수도 있습니다.

## 첫 네이티브 프리뷰 실행

`esp32s31` 타겟용으로 정확히 **`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`** 커밋의 ESP-IDF를 활성화하세요(최신 `master`를 사용하지 마세요). 초기 워크스페이스 루트 기준 전체 절차는 아래와 같습니다(`my_app`이 이미 있으면 생성 단계는 건너뜁니다):

```sh
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python mosaico.py project init my_app
git -C "$IDF_PATH" rev-parse HEAD
idf.py -C projects/my_app -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

`reconfigure`는 고정된 ESP-GSP 1.5.1 및 기타 컴포넌트 의존성을 해결할 뿐 펌웨어를 컴파일하지는 않습니다. 프리뷰 명령은 `build-sim/`에 애플리케이션의 네이티브 C 백엔드를 빌드하고 일치하는 GSP 도구를 자동으로 받습니다. 호스트 C 컴파일러, CMake 및 미캐시 도구 다운로드를 위한 네트워크 연결이 필요합니다. 전체 펌웨어 빌드는 실물 배포 시 필요하며 이 첫 프리뷰 단계에는 필요하지 않습니다. 제한된 시간의 스모크 테스트에는 `--interactive` 대신 `--headless --duration 3`을 사용하세요. 이 모드는 C 콜백을 실행하며, 씬 전용 렌더링과는 다릅니다. 로컬/SSH 브라우저 접속 문제는 [시뮬레이터 프리뷰 연결 문제 해결](simulator-preview.md)을 참고하세요.

UI 애플리케이션에는 GSP 사용을 권장합니다. 디자인 확정 후 시뮬레이터를 사용해 레이아웃, 클리핑, 리소스 표시, 클릭 피드백, 페이지 전환, 타이머 및 상태 변경 문제를 찾아 수정하고, 디바이스 검증 전에 해당 흐름을 다시 실행하세요. 시뮬레이션은 디바이스와 공유되는 네이티브 C UI 및 인터랙션 로직을 실행해야 하며, 정적 스크린샷은 인터랙션 검증을 대체하지 못합니다. 실제 하드웨어에 의존하거나 시뮬레이터가 다루지 않는 동작에 대해서만 하드웨어에서 진단을 시작하고, 남은 검증 공백을 명시하세요.

시뮬레이터 검증이 끝나면 제품 CLI로 설치한 뒤 물리 디스플레이, 입력 및 하드웨어 인터랙션을 검증하세요. 현재 Hello World 템플릿은 Iris 스크린샷은 제공하지만 선택적 포인터 RPC는 등록하지 않으므로 물리 화면에서 직접 터치를 검증해야 합니다. 일반적인 RPC/input 기능 존재 여부가 포인터 핸들러 등록을 의미하지는 않습니다:

```sh
python mosaico.py recover
python mosaico.py iris system-update --project projects/my_app
```

빈 보드 또는 미검증 디바이스의 첫 설치 전에는 `recover`를 실행하여 베이스 펌웨어를 기록합니다. 기존 Vibe Mode에 진입하는 방법은 [디바이스 모드](device-modes.md)를 참고하세요. 새 애플리케이션 설치, 파티션 레이아웃 변경 또는 외부 리소스 변경에는 `system-update`를 사용하고, 전체 파티션 테이블이 동일하고 리소스 변경이 없는 순수 코드 수정에만 `app-update`를 사용하세요.

생성된 Hello World 소스에는 개발 머신의 절대 경로가 포함되지 않습니다. 전체 워크스페이스를 이동하거나 복제한 뒤에는 고정된 의존성을 다시 초기화하고 새로 빌드하세요. 기존 빌드 캐시는 이식 가능한 산출물이 아닙니다.
