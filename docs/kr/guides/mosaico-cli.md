# mosaico.py 명령어 레퍼런스

[English](../../mosaico-cli.md) | [简体中文](../../mosaico-cli_CN.md) | [문서 인덱스](../README.md)

워크스페이스 루트에서 `python mosaico.py --help`를 실행하면 최상위 명령 목록을 확인할 수 있습니다. 세부 인자는 `python mosaico.py iris --help`, `python mosaico.py iris takeover --help` 또는 각 명령의 `--help`로 확인하세요.

```text
mosaico.py
├── doctor
├── project init / sim / package / validate / upload
├── account login / status / logout
├── iris
│   ├── run / status
│   ├── list / claim / pair / forget-pairing / release / reconcile
│   ├── takeover start / status / resume / abort / reconcile
│   ├── logs / memory / crash / rpc
│   ├── device-status / screenshot / oper``ation-status
│   ├── operation-reconcile
│   ├── app-update
│   ├── system-update
│   ├── flash / app-flash / run-app
│   └── test enter-recovery / recovery-wifi
├── recover
└── game prepare/create/new/sim/run/build (빈 템플릿, 엔진 예제 및 Host)
```

모드 정의와 AI/Boot 버튼 구분은 [디바이스 모드](device-modes.md)를 참고하세요. `recover`는 베이스 펌웨어를 기록하고, `iris test enter-recovery`는 기존 Vibe Mode로 진입만 수행합니다.

## 명령어별 역할

| 명령어 | 역할 |
| --- | --- |
| `doctor` | Gateway를 시작하지 않고 호스트 환경을 점검 |
| `project init <name>` | Gateway를 시작하지 않고 워크스페이스 템플릿으로 애플리케이션 생성 |
| `project sim` | 애플리케이션의 네이티브 C UI 백엔드 실행(명시적 scene/dump 옵션은 씬 전용 렌더링) |
| `project package/validate/upload` | Ideas ZIP 오프라인 패키징, 유효성 검증 또는 기존 ZIP의 초안(draft) 업로드 |
| `account login/status/logout` | Mosaico Ideas 브라우저 로그인 및 자격 증명 관리 |
| `iris run` | 공유 Gateway에 클라이언트를 유지. 최초 생성 시 유일한 디바이스 연결 시도. Ctrl+C는 현재 클라이언트만 해제 |
| `iris status [--all]` | 현재 프로젝트 Gateway 또는 같은 OS 사용자의 전체 워크스페이스 Gateway 상태(클라이언트·디바이스 소유권 포함)를 수동 조회. Gateway를 시작하거나 유지하지 않음 |
| `iris list` | 선택한 프로젝트 Gateway를 통해 엔드포인트/디바이스 목록 조회(필요 시 Gateway 시작). 검색만으로 디바이스를 점유·연결하지 않음 |
| `iris pair/forget-pairing` | 검증된 디바이스에 대한 이 호스트의 TCP 페어링 저장 또는 제거. 페어링에는 디바이스의 USB 데이터 인터페이스가 필요 |
| `iris claim/release/reconcile` | 디바이스 점유/해제, 또는 만료(stale)로 확인된 일반 소유권 명시적 정리 |
| `iris takeover start/status/resume/abort/reconcile` | 타 프로젝트로부터 디바이스 인계(takeover) 요청, 상태 조회, 검증 재개, 중단 또는 소유권 정리 |
| `iris logs` | 보관된 로그를 출력하고 새 로그를 실시간 추적(`--snapshot`은 보관된 로그만 읽기) |
| `iris memory` | 메모리 상태 조회(`--follow`로 연속 샘플링) |
| `iris crash` | 크래시 정보 조회(`--archive`로 Core Dump 아카이브 및 디코딩) |
| `iris rpc` | 지정한 애플리케이션 RPC 호출 |
| `iris device-status` | 실시간 Device ID, Boot ID 및 펌웨어 상태 조회(오래되었거나 불일치하는 응답 거부) |
| `iris screenshot <output>` | 디바이스 화면 이미지를 직접 저장하고 이미지/작업 메타데이터 반환(캡처 전후 동일한 Device ID·Boot ID 검증) |
| `iris operation-status <operation-id>` | 기존 작업 기록을 실제 상태 그대로 조회(디바이스를 새로 점유하거나 작업을 재실행하지 않음) |
| `iris operation-reconcile <operation-id>` | 검증 재개. ROM 복구 시 재기록이나 리셋 없이 기록된 ID로 재연결하여 확인 |
| `iris app-update` | 일반 애플리케이션 코드만 업데이트(전체 파티션 테이블이 디바이스와 완전히 일치해야 함) |
| `iris system-update` | 새 애플리케이션, 파티션 레이아웃 변경 또는 리소스 변경 시 권장 진입점(업데이트 번들 매니페스트에 따라 기록) |
| `iris run-app` | Vibe Mode에서 설치된 애플리케이션 실행을 재시도하고 ESP-Iris 복귀를 검증 |
| `iris flash/app-flash` | 명시적으로 필요한 워크플로우에 대해 Gateway를 통한 네이티브 IDF 플래싱 실행 |
| `recover` | ESP-Iris에 연결할 수 없는 경우를 포함해 디바이스의 베이스 펌웨어 프로비저닝 또는 복구 |
| `game` | 빈 게임 또는 엔진 예제 생성, Host 시뮬레이션 및 Native/Iris 빌드 실행([게임 개발 가이드](game-development.md) 참고) |

`iris test` 하위 명령은 개별 Vibe Mode 워크플로우를 검증합니다:

| 명령어 | 사전 조건 및 성공 기준 |
| --- | --- |
| `enter-recovery` | 일반 애플리케이션이 ESP-Iris로 응답한 뒤 Vibe Mode로 재부팅하며, 동일한 Device ID가 새 Boot ID로 재연결될 때까지 대기. 이미 Vibe Mode라면 현재 상태 반환 |
| `recovery-wifi` | ESP-Iris USB가 연결된 Vibe Mode 필요. Wi-Fi SSID와 비밀번호를 전송한 뒤 네트워크 연결 완료까지 대기 |

## Ideas 파일 릴리스

먼저 `mosaico-ideas/project-release/1` 형식으로 `mosaico-ideas.json`을 작성하고 애플리케이션의 `.irisfw`를 빌드하세요. 패키징을 실행하면 웹사이트 콘텐츠, 펌웨어 및 중문/영문 디바이스 표시 리소스가 담긴 불변(immutable) ZIP이 생성됩니다:

```sh
python mosaico.py project package --project projects/my_app --output dist/release.zip
python mosaico.py project validate dist/release.zip --json
python mosaico.py account login
python mosaico.py project upload dist/release.zip --create --yes --json
# 대상 클라우드 프로젝트의 public ID 사용:
python mosaico.py project upload dist/release.zip --update PUBLIC_ID --yes --json
```

`package`와 `validate`는 오프라인으로 동작합니다. `upload`는 기존 ZIP을 다시 빌드하지 않고 그대로 사용하여 미제출 초안(draft)을 생성하거나 교체합니다. 공개 배포(publishing)는 별도 단계입니다. 일반 릴리스에는 Vibe Mode나 부트로더 컴포넌트를 포함할 수 없습니다. 의존성, 리소스, 인증 및 서버 검증 규칙은 [파일 릴리스 가이드](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/docs/ideas-file-release/README.md)를 참고하세요.

## 빌드 도구 호환성 및 진단

`doctor`는 먼저 `tools/cmake/version.cmake`를 기준으로 ESP-IDF 제약 조건을 검사합니다. JSON 출력에서 이 버전은 `idf.version`으로, 출처는 `idf.version_source`로 표시되며 `idf.py --version`의 Git 설명은 `idf.reported_version`에 유지됩니다(소스 버전을 읽거나 파싱할 수 없을 때 폴백으로 사용). 로컬에 `v6.2-dev` 태그가 없어도 됩니다. 저소음 빌드 `doctor`도 동일한 규칙을 적용하며 Python 및 타겟 검사 역시 함께 실행됩니다.

`.mosaico.json`의 `build` 객체는 `"configdep": "auto"`(기본값), `"on"`, `"off"`를 허용합니다. 고정된 configdep 0.2.3은 소스 파일의 `CONFIG_*` 참조를 `AUX` 같은 Windows 예약어가 포함될 수 있는 경로로 매핑합니다. 따라서 `auto`는 Windows에서 이 최적화기를 비활성화하고 다른 OS에서는 IDF 기본값을 유지합니다. `auto`는 기존 `IDF_CONFIGDEP_ENABLE` 환경 변수를 존중하며, 명시적 `on`/`off`는 이를 덮어씁니다. 이 설정은 애플리케이션, Vibe Mode 및 system-update 빌드에 모두 적용되며 단독 저소음 빌드 러너도 동일한 플랫폼 기본값과 환경 변수 오버라이드를 지원합니다. configdep를 비활성화해도 Ninja 증분 빌드는 유지되지만, 설정 변경 시 더 많은 소스 파일이 재컴파일될 수 있습니다.

GSP 애플리케이션은 Python `gsp` 모듈 없이도 고정된 단독 GSPC 컴파일러를 부트스트랩합니다. 캐시가 없는 첫 실행에는 다운로드가 필요하며, 오프라인 빌드에서는 `GSPC_EXECUTABLE`에 호환 컴파일러의 절대 경로를 지정할 수 있습니다. 애플리케이션 버전은 GSPC 0.6.1과 ESP-GSP 1.5.1입니다. Vibe Mode는 자체 경량 UI를 사용하므로 GSP/GSPC가 필요하지 않습니다. 공용 도구 획득 로직은 `utils`의 `shared/gsp`에 있으며, 애플리케이션 버전 고정은 `mosaico-tools/gsp-toolchain.json`에 있습니다.

빌드 오류 요약에는 configdep `touch_file` 실패와 이어지는 경로 상세 정보가 포함되며, 원인을 인식할 수 없을 때는 `FAILED:` 컨텍스트로 폴백합니다. 텍스트 오류는 stderr로 출력되고 JSON 오류에는 `details.diagnostic`이 포함됩니다. 전체 출력은 오류 메시지에 표시된 로그 파일에 보존됩니다.

## 프로젝트 및 디바이스 선택

`--workspace`는 워크스페이스를 지정합니다(기본값은 상위 디렉터리로 올라가며 `.mosaico.json` 검색). `--project`는 애플리케이션과 해당 Gateway 세션을 선택하며 업데이트 명령에서는 빌드 타겟으로도 사용됩니다. 생략 시 현재 애플리케이션 디렉터리 → 워크스페이스 기본 애플리케이션 → 유일한 애플리케이션 후보 순으로 선택됩니다.

프로젝트를 새로 생성해도 기본 프로젝트는 바뀌지 않으므로 아래처럼 `--project`를 명시합니다:

```sh
python mosaico.py iris list --project projects/my_app
python mosaico.py iris logs --project projects/my_app --timeout 20
python mosaico.py iris memory --project projects/my_app
python mosaico.py iris crash --project projects/my_app --archive
```

사용 가능한 USB 디바이스가 1대이거나(또는 USB 검색 후보가 없을 때 실시간 페어링된 네트워크 디바이스가 1대일 때) 디바이스 선택 인자를 생략할 수 있습니다. 디바이스가 여러 대라면 `--device-id` 또는 `--endpoint`를 지정하세요. `--device-id`는 실시간 연결을 통해 검증된 값을 사용해야 합니다. 자동 선택 순서, 재연결 대기 및 소유권 제약은 [Gateway 디바이스 선택](project-gateway.md#디바이스-검색-및-선택)을 참고하세요.

## 업데이트 방식 선택

| 시나리오 | 명령어 |
| --- | --- |
| 빈 보드·미검증 디바이스이거나 연결 확인 후 일반 모드·Vibe Mode 모두 응답하지 않을 때 | `python mosaico.py recover` |
| 새 애플리케이션 설치, 파티션 레이아웃 변경 또는 외부 리소스 변경 | `python mosaico.py iris system-update --project projects/my_app` |
| 전체 파티션 테이블이 디바이스와 완전히 일치하는 순수 애플리케이션 코드 변경 | `python mosaico.py iris app-update --project projects/my_app` |

`recover`는 검증된 베이스 펌웨어를 준비하고 Vibe Mode 준비 상태를 검증합니다. 이후 목표 애플리케이션을 별도로 설치·검증해야 합니다. `recover`는 로컬 Gateway만 지원하며 기본적으로 `utils` 내부 `firmware/recovery/`의 검증된 번들을 사용합니다. 별도 Vibe Mode 펌웨어 프로젝트의 후보 빌드를 사용할 때는 `recover --source current --source-path PATH`를, 해당 후보를 대상으로 앱 업데이트를 검증할 때는 `iris app-update --recovery-source current --recovery-source-path PATH`를 사용하세요(두 경로 모두 현재 작업 디렉터리 기준의 펌웨어 프로젝트 경로).

프로젝트에서 빌드한 `system-update` 번들에는 애플리케이션, 파티션 테이블 및 프로젝트가 선언한 리소스 이미지가 포함되며 고정된 Vibe Mode 프리픽스와 부트로더는 보존됩니다. 예약되어 있지만 미사용인 `game_assets` 파티션에는 이미지가 필요 없으며, 외부 리소스를 사용하는 앱은 CMake로 이미지를 선언해 번들에 포함시킵니다. 기존 번들 파일을 쓰려면 `--bundle PATH`를 사용하세요. Vibe Mode 유지보수는 [utils 명령어 가이드](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/README.md) 및 [디바이스 모드](device-modes.md#ideas-및-펌웨어-유지보수)를 참고하세요.

파티션 테이블이 다르면 `app-update`는 `partition_layout_mismatch`, 디바이스·빌드 SHA-256 해시 및 `system-update` 권고를 반환하며, 쓰기 범위를 자동으로 넓히거나 프로젝트 파티션 테이블을 수정하지 않습니다. 이 검사를 우회하려고 의도한 파티션 레이아웃을 변형하지 말고 업데이트 방식을 다시 선택하세요. `--skip-build`를 포함한 유효 빌드 설정과 업데이트 대상 앱은 역할(role), 제품, 보드, 레이아웃 계약 및 Recovery ABI 검사를 통과해야 합니다.

업데이트 전에는 제품 도구를 사용해 유효한 Core Dump, 구조화된 증거 및 원본 로그를 보존하세요. 완료 판정(Acceptance)은 동일한 Device ID가 `normal → Vibe Mode → normal` 전환을 새 Boot ID와 함께 완료하고, 목표 펌웨어를 실행하며, `healthy` 상태를 보고하고 의도된 제품 동작을 보이는 것을 요구합니다. 빈 디바이스는 앱 설치 전에 Vibe Mode 준비 상태를 먼저 검증해야 합니다. 업로드 완료나 재연결만으로는 완료 판정이 성립하지 않습니다.

## 디버깅 및 복구 진입점

디버깅 세션을 유지하려면 `python mosaico.py iris run --project projects/my_app`을 실행하세요. 출력되는 워크벤치 URL로 개발자가 실시간 관찰할 수 있으며, 에이전트는 CLI 출력을 디바이스 증거로 사용합니다:

```sh
python mosaico.py iris device-status --project projects/my_app --json
python mosaico.py iris screenshot device.png --project projects/my_app --json
python mosaico.py iris operation-status <operation-id> --project projects/my_app --json
```

저장된 디바이스 이미지를 직접 확인하세요. 스크린샷 출력에는 파일 경로, Device ID, Boot ID, operation ID 및 Gateway 아티팩트 메타데이터가 포함됩니다. 캡처 도중 재부팅이 발생하면 검증에 실패하며 저장된 이미지는 현재 부팅의 증거가 되지 못합니다. 작업 상태 조회는 보관된 기록을 읽기 위해 프로젝트 Gateway를 시작/재사용할 수 있지만 디바이스에 연결하지는 않습니다. `ok: true`는 조회 요청이 성공했다는 뜻이며, 실제 작업 결과(`failed`, `outcome_unknown` 포함)는 `operation.status`에서 확인해야 합니다.

ROM 쓰기는 완료되었지만 Vibe Mode 검증이 타임아웃된 경우 `python mosaico.py iris operation-reconcile <operation-id> --project projects/my_app --json`으로 이어서 검증하세요. 이 명령은 원래 대상과 기록된 쓰기 결과를 사용하고 Gateway 소유권 검사를 거쳐 재연결한 뒤 Vibe Mode의 ID, 부팅, 펌웨어 및 OTA 준비 상태를 검증하며 쓰기나 리셋을 반복하지 않습니다. 원래 작업 상태는 유지되고, 충분한 증거가 확보된 경우에만 새 `reconciliation.outcome`이 `observed_success`를 보고합니다. 증거가 부족하거나 쓰기 프로세스가 아직 실행 중이면 성공으로 간주하지 않습니다. Gateway 크래시로 고아 소유권(orphaned ownership)이 남았다면 쓰기 종료를 기다린 뒤 `iris reconcile --device-id <Device-ID> --project projects/my_app`으로 만료 점유를 정리한 다음 `operation-reconcile`을 재시도하세요.

브라우저 자동화와 CLI/Web 비교는 워크벤치 자체를 테스트하거나 사용자가 명시적으로 요청한 경우에만 사용합니다. 수명 주기, 디바이스 소유권 및 인계(takeover) 규칙은 [Gateway 가이드](project-gateway.md)를 참고하세요.

연결 확인 후 일반 앱과 Vibe Mode 모두 응답하지 않을 때 `recover`를 사용합니다. 수동 ROM 진입이 필요하면 개발자가 [물리적 진입 방법](device-modes.md#물리적-진입-방법)을 수행하고, 에이전트가 ROM 연결을 검증한 뒤 `recover`를 재개하여 디바이스와 목표 앱을 확인합니다. 연결성만 복구하려고 전체 플래시를 지우거나, 승인 없이 자격 증명·ID·Vibe Mode 데이터·파티션을 덮어쓰지 마세요.

애플리케이션 플래싱과 모니터링에는 USB Serial/JTAG를 피하고, Gateway가 점유 중인 인터페이스를 동시에 열지 마세요. Vibe Mode는 항상 High-Speed USB를 ESP-Iris에 할당하며 일반 애플리케이션도 기본적으로 동일합니다. 제품 기능상 해당 인터페이스가 꼭 필요한 일반 앱은 예외를 문서화하고 다른 가용 전송 경로로 ESP-Iris 디바이스 작업과 복구를 유지해야 합니다.

## 레거시 명령 호환성

구버전 진입점은 호환성 별칭(alias)으로 임시 유지됩니다. 새 문서와 자동화에는 위 공식 진입점을 사용하세요:

| 레거시 진입점 | 현재 공식 진입점 |
| --- | --- |
| `init` | `project init` |
| `session run/status` | `iris run/status` |
| `list`, `device claim/release/reconcile` | `iris list/claim/release/reconcile` |
| `monitor` | `iris logs` |
| `memory/crash/rpc` | `iris memory/crash/rpc` |
| `install` | `iris app-update` |
| `system-update` | `iris system-update` |
| `enter-recovery/recovery-wifi` | `iris test enter-recovery/recovery-wifi` |

`recover`, `doctor` 및 워크스페이스의 `game` 진입점은 그대로 유지됩니다. 작업 기록의 내부 작업 식별자, JSON 결과 형식 및 증거 디렉터리 형식도 변경되지 않았으며 `iris status`에는 `running` 필드가 추가되었습니다.

GSP 프리뷰에는 `python mosaico.py project sim --project projects/my_app`을 사용합니다. 워크스페이스에는 미리 생성된 앱이 없으므로 먼저 `project init`을 실행하세요. 공개 구현은 `utils`에 있습니다.
