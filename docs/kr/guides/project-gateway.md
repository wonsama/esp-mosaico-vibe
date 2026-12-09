# 프로젝트 Gateway, 클라이언트 및 디바이스 소유권

[English](../../project-gateway.md) | [简体中文](../../project-gateway_CN.md) | [문서 인덱스](../README.md)

동일한 OS 사용자, 워크스페이스 및 애플리케이션 경로는 하나의 Gateway를 공유합니다. 서로 다른 프로젝트는 별도의 주소, 로그 및 작업 기록을 가지며, 사용자 수준 레지스트리와 OS 잠금(lock)을 통해 디바이스 소유권을 조율합니다. 이 정보는 호스트의 프로젝트 세션을 설명하며, 실제 Device ID와 Boot ID는 여전히 실시간 핸드셰이크와 조회를 통해 검증해야 합니다.

## 디버깅 시작 및 종료

```sh
python mosaico.py iris run --project projects/my_app
```

각 `iris run`은 Gateway가 이미 실행 중이더라도 독립된 클라이언트를 등록하고 포그라운드에 유지됩니다. 개발자는 출력된 URL을 열어 Web 워크벤치에 접속할 수 있습니다. 다른 터미널이나 에이전트에서 실행하는 디바이스 명령은 같은 프로젝트의 Gateway 인스턴스를 자동으로 재사용합니다. 일반 명령도 애플리케이션 빌드, 설치 및 재연결 대기 중에는 클라이언트를 유지합니다. 워크벤치의 이벤트 연결은 클라이언트 1개로 유지되며 페이지 내 여러 패널을 열어도 추가 클라이언트를 등록하지 않습니다.

Ctrl+C는 다른 클라이언트가 사용 중인 Gateway를 종료하지 않고 현재 `iris run` 클라이언트만 해제합니다. 일반 명령 역시 종료 시 자신의 클라이언트만 해제합니다. 모든 클라이언트가 떠나고 활성 요청, 업데이트, 디바이스 Job, 호스트 작업 및 스트림 태스크가 모두 끝나면 Gateway는 **유휴 상태 10초 후** 자동 종료됩니다. 새 클라이언트나 작업이 들어오면 카운트다운은 취소됩니다. 별도의 중지(stop) 명령은 없으며, 디바이스 소유권만으로는 Gateway가 무한정 유지되지 않습니다.

CLI는 5초마다 클라이언트 리스를 갱신합니다. 20초 동안 갱신이 없으면 클라이언트가 만료되고 이어서 10초 유휴 대기가 시작됩니다. 워크벤치 연결은 WebSocket 하트비트로 생존 여부를 추적하므로 새로고침이나 짧은 연결 끊김으로 Gateway가 즉시 종료되지 않습니다. 클라이언트를 닫아도 이미 제출된 디바이스 쓰기 작업은 취소되지 않으며 백그라운드에서 계속 진행되어 작업 결과를 보존합니다.

Gateway가 종료된 뒤에는 워크벤치가 자동으로 Gateway를 깨울 수 없습니다. `iris run`이나 디바이스 명령을 다시 실행하고 새로 출력된 워크벤치 URL을 사용하세요. Gateway는 동적 포트를 사용하므로 이전 주소가 계속 유효하다고 보장되지 않습니다.

## 디바이스 사용 주체 확인

```sh
python mosaico.py iris status --project projects/my_app
python mosaico.py iris status --all
python mosaico.py iris status --all --json
```

이 조회 명령은 Gateway를 시작하거나 호스트 환경을 설치하지 않으며, 클라이언트를 등록하거나 유휴 카운트다운을 연장하지도 않습니다. `--all`과 `--project`는 함께 사용할 수 없습니다. 현재 프로젝트에 Gateway가 없더라도 다른 워크스페이스의 인스턴스를 조회할 수 있습니다.

각 인스턴스는 프로젝트·워크스페이스 경로, URL, 소스 버전, 세션 ID, 소유 중인 디바이스, 클라이언트 목록, keepalive 사유 및 유휴 카운트다운을 보고합니다. 클라이언트 정보에는 유형, 명령, PID(해당 시), 연결 시각 및 최근 keepalive 시각이 포함됩니다. 비밀번호가 포함된 자격 증명과 명령 인자는 표시되지 않으며, 프로세스 식별자를 실제 사람 이름으로 해석하지 않습니다.

JSON에서 `running`은 세션 프로세스 잠금이 아직 유지되는지를, `reachable`은 HTTP 조회 성공 여부를 나타냅니다. `state`는 `running`, `idle`, `draining`, `unreachable`, `legacy`, `orphaned` 중 하나입니다. `lifecycle.clients`는 클라이언트 목록을, `lifecycle.keepalive`는 Gateway가 계속 실행되어야 하는 작업 목록을 보여 줍니다. 실행 중인 인스턴스가 없는 단일 프로젝트 조회는 `{"running": false, "session": null}`을 반환하며 유지된 소유권은 별도로 나열됩니다.

`device_ids`는 디바이스 ID 기준으로 중복을 제거하며, ID가 검증되지 않은 엔드포인트는 별도로 표시됩니다. 소유권은 디바이스 재부팅이나 연결 해제 후에도 유지될 수 있으므로 소유권이 있다고 해서 디바이스가 온라인이라는 뜻은 아닙니다. 과거 레지스트리 세션은 디바이스의 현재 ID를 증명하지 않습니다.

## 디바이스 검색 및 선택

`iris list`는 디바이스를 점유하지 않고 후보 엔드포인트와 알려진 디바이스를 나열합니다. 선택한 프로젝트의 Gateway를 시작하거나 재사용할 수 있으므로 빈 워크스페이스에서는 먼저 애플리케이션을 생성하세요. `iris status --all`은 수동 호스트 조회로 유지됩니다. 검색 기록에는 캐시된 오프라인 디바이스가 포함될 수 있으므로, 실제 Device ID, Boot ID 및 온라인 상태는 작업 시점의 핸드셰이크로 검증해야 합니다.

```sh
python mosaico.py iris list --project projects/my_app
python mosaico.py iris claim --project projects/my_app --endpoint '<discovered-endpoint>'
python mosaico.py iris logs --project projects/my_app --device-id '<Device-ID>'
```

단일 디바이스 환경에서는 선택 인자를 생략할 수 있으며 선택은 다음 순서를 따릅니다:

1. 명시적인 `--device-id` / `--endpoint`가 최우선입니다. 실패 시 다른 디바이스로 자동 전환하지 않습니다.
2. 현재 프로젝트에 연결된 유일한 디바이스를 사용합니다.
3. 연결된 디바이스가 없으면 현재 프로젝트가 단독으로 소유 중인 기존 디바이스(오프라인 디바이스의 재연결 대기 포함)를 따릅니다.
4. 기존 소유권이 없으면 로컬 USB 디바이스를 실시간 검색해 유일한 가용 후보를 점유합니다. USB 검색에서 후보가 없으면 저장된 페어링이 있는 유일한 실시간 mDNS 디바이스를 시도합니다. 캐시된 엔드포인트, 페어링되지 않은 네트워크 디바이스, ROM 인터페이스 및 USB Serial/JTAG 인터페이스는 자동 선택에서 제외됩니다.
5. 조건에 맞는 후보가 여러 대이면 목록을 표시하고 명시적 대상을 요구합니다. 다른 세션의 소유권, 인계(takeover) 예약 및 고아 소유권은 자동으로 선점되거나 해제되지 않습니다. 핸드셰이크로 Device ID가 검증되면 이후 작업은 해당 ID를 계속 추적합니다.

`iris run`은 세션이 최초 생성될 때 한 번만 자동 연결을 시도합니다. 디바이스가 없거나 선택이 모호해도 Gateway는 계속 실행되며, 이후 디바이스 명령이나 `iris claim`이 연결을 시작합니다. 의도적으로 해제(`release`)한 디바이스는 백그라운드에서 다시 점유하지 않습니다. 공유 세션에서는 `iris claim`에 디바이스 인자를 생략할 수 있습니다. `iris release`는 디바이스가 일시적으로 오프라인이어도 단독 소유 중인 디바이스를 자동으로 해제합니다. 같은 디바이스의 USB/TCP 소유권은 하나로 계산됩니다. `iris takeover start`에는 명시적인 `--device-id` 또는 `--endpoint`가 필요하며 재시도 시 동일한 `--takeover-id`를 재사용합니다. `reconcile`과 인계 기록 명령 역시 명시적 대상 또는 기록 ID를 요구합니다.

`recover`는 먼저 유일한 ESP-Iris 디바이스 연결을 시도하고, 가용 대상이 없을 때만 ROM 인터페이스 감지로 넘어갑니다. 대상이 다른 곳에 소유되어 있거나, 선택이 모호하거나, 기존 대상 연결에 실패한 경우 복구는 다른 보드로 전환하지 않습니다. 명시적 `--hardware-mac`은 하드웨어 ID 선택 워크플로우를 유지합니다.

`iris list`와 `iris status`는 디바이스를 점유하지 않습니다. `--gateway-profile`은 지정한 외부 Gateway에 이미 연결된 디바이스에만 동작하며 현재 PC의 USB 디바이스를 자동으로 점유하지 않습니다.

`--device-id`는 단독으로 디바이스를 선택할 수 있습니다. Gateway는 먼저 검증된 연결을 재사용하고, 없으면 다른 후보 엔드포인트를 검증하기 전에 온라인 USB를 시도합니다. HELLO ID가 일치해야 하며, 새 연결에 실패하면 해당 시도에서 획득한 소유권을 해제합니다. `--endpoint`는 엄격하게 동작하여 다른 워크스페이스의 소유권을 선점하지 않습니다. 후보 연결 재시도는 쓰기 작업이 제출되기 전에만 발생합니다.

레거시 무작위 Device ID에서 eFuse Base MAC 기반 ID로 업그레이드할 때는 `iris list`로 저장된 선택자를 갱신하세요. 이전 ID의 작업 이력은 보존됩니다. 일반 펌웨어와 Vibe Mode 펌웨어는 호환되는 ID 규칙을 사용해야 합니다.

### TCP 페어링

검증된 USB 데이터 인터페이스를 통해 `iris pair --endpoint <usb-endpoint>` 또는 워크벤치에서 페어링하세요. 호스트는 Device ID 기준으로 자격 증명을 저장해 여러 프로젝트에서 함께 사용할 수 있습니다. 향후 연결에서 저장된 자격 증명을 제거하려면 `iris forget-pairing --device-id <Device-ID>`를 사용하세요(기존 세션과 명시적 자격 증명은 유지됩니다).

## 프로젝트 이력 및 증거

선택한 애플리케이션의 `.gateway/` 디렉터리에 `state/gateway.sqlite3`, `state/events/` 아래의 분할 이력, `state/artifacts/` 아래의 아티팩트 및 `gateway.log`가 저장됩니다. 이는 `build/`와 독립적이며 Git 무시 파일을 포함합니다. 호스트 자격 증명, ID/TLS 키, 실행 잠금 및 프로젝트 간 소유권은 호스트에 보관되므로 프로젝트를 복사해도 활성 연결이나 인증 정보는 복사되지 않습니다. 읽기 전용이거나 네트워크 마운트된 프로젝트에는 `iris run --project ... --gateway-data-dir /local/disk/project-gateway`를 사용하세요. 로컬 오버라이드는 해당 프로젝트에 기억되며 변경 전에는 Gateway를 중지해야 합니다.

기존 0.2 이력은 명시적 이전이 필요합니다. 업그레이드 전에 작업을 마치고 소유 Gateway를 중지한 뒤 전체 상태(WAL/SHM 파일, 로그, 아티팩트, 이벤트 세그먼트 포함)와 자격 증명을 별도로 백업하세요. 스키마 200/201 데이터베이스를 열면 202로 업그레이드되며, 코드 롤백만으로는 되돌릴 수 없으므로 업그레이드 전 독립 백업을 복원해야 합니다. 이전 소스 디렉터리가 여전히 활성 자격 증명 저장소일 수 있으므로 롤백 백업으로 취급하거나 사용 중 삭제하지 마세요. 자세한 내용은 [저장소 마이그레이션 가이드](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/ESP-Iris/components/esp_iris/tools/README.md#runtime-and-storage-model)를 따르세요.

이력은 용량 제한과 분할(segmented) 방식으로 관리됩니다. 기본 이벤트 보존 한도는 7일, 200,000행, 512 MiB이며 영구 작업 증거는 별도로 보관됩니다. 느린 구독자, 큐 압박 또는 저장소 오류로 명시적인 이력 공백이 생길 수 있으므로 보관된 로그가 완전하다고 가정하지 말고 상태 및 손실 지표를 확인하세요. 대용량 증거 내보내기는 제한된 백그라운드 작업으로 실행되며 워크벤치에서 진행률 추적, 취소 및 완료 ZIP 다운로드를 지원합니다. API 계약은 [보존 정책](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/ESP-Iris/components/esp_iris/tools/README.md#diagnostic-retention-and-storage-failures)과 [백그라운드 내보내기](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/ESP-Iris/components/esp_iris/tools/README.md#background-evidence-exports)를 참고하세요. 에이전트는 계속해서 CLI 상태, 로그, 작업 기록 및 저장된 스크린샷을 디바이스 증거로 사용합니다.

## 프로젝트 간 조율 (Takeover)

공유 레지스트리는 현재 사용자의 상태 디렉터리 아래 `esp-mosaico/0.2/ownership/ownership.sqlite3`에 위치합니다. Linux는 `XDG_STATE_HOME`(미설정 시 `~/.local/state`), macOS는 Application Support, Windows는 LOCALAPPDATA를 사용합니다. 다른 사용자, 다른 호스트 또는 격리된 상태 디렉터리는 이 조율 뷰를 공유하지 않으며, 독립·원격 Gateway도 자동 참여하지 않습니다.

디바이스는 한 번에 하나의 프로젝트 세션에만 속합니다. 다른 프로젝트가 자동으로 선점할 수 없으며 HTTP 타임아웃만으로 소유자가 종료되었다고 단정할 수 없습니다. 프로젝트 잠금은 중복 인스턴스를 방지하고, 세션 잠금은 생존 여부를 판별하며, 엔드포인트 잠금은 물리 연결을 보호합니다.

디바이스를 넘겨받을 프로젝트는 인계(takeover)를 요청할 수 있으며, 이 명령은 수신 측 Gateway를 시작하거나 재사용합니다:

```sh
python mosaico.py iris takeover start --project projects/my_app --endpoint /dev/ttyACM0
python mosaico.py iris takeover start --project projects/my_app --device-id '<Device-ID>' --force --timeout 120
```

기본적으로 유휴(idle) 상태인 디바이스만 인계되며, 사용 중(busy) 응답에는 활성 작업·미러·Job 정보가 표시됩니다. `--force`는 기존 Gateway가 해당 디바이스에 대한 새 작업을 받지 못하게 막고, 시작되지 않은 작업을 취소하며, 진행 중인 쓰기가 안전하게 끝나기를 기다린 뒤 화면/이미지/오디오 미러를 중지하고 백그라운드 Job 취소를 요청합니다. 종료가 확인된 후에만 인계가 진행됩니다. 기존 Gateway의 다른 디바이스와 클라이언트는 계속 실행됩니다. 열려 있는 Web 로그 화면이나 유지 중인 `iris run` 클라이언트만으로는 인계를 막지 않습니다.

타임아웃이 발생하면 원래 소유권이 유지되고 새 요청 수락이 복원됩니다. 중지된 미러와 취소된 작업은 자동으로 재시작되지 않으며 진행 중인 쓰기는 중단되지 않습니다. 명령은 takeover ID를 출력하므로 통신 실패 시 먼저 상태를 조회하세요:

```sh
python mosaico.py iris takeover status --project projects/my_app --takeover-id '<ID>'
python mosaico.py iris takeover resume --project projects/my_app --takeover-id '<ID>'
```

`status`는 수동 조회이며 Gateway를 시작하지 않습니다. `resume`은 원래 수신 세션에서 ID 검증을 이어갑니다. 예약 기록이 생성되지 않았다면 같은 ID로 `start`를 다시 실행하세요. 활성 요청은 검증이 끝날 때까지 수신 Gateway를 유지하며 예약은 연결 해제와 재연결 사이 구간을 보호합니다. 활성 요청 없이는 기록만으로 Gateway가 계속 실행되지는 않습니다.

완료되지 않은 인계를 철회하려면 **원래 소유 프로젝트**에서 `iris takeover abort --takeover-id ...`를 실행하세요. 이미 완료된 인계는 롤백할 수 없으며, 수신 세션이 아직 살아 있는 동안에는 중단(abort)을 강제할 수 없습니다. 원래 두 세션이 모두 종료된 경우 참여 프로젝트 중 어느 쪽에서든 `iris takeover reconcile --takeover-id ...`를 실행해 포트 잠금을 확인하고 예약을 정리할 수 있습니다. 크래시 후 남은 일반 소유권에는 기존과 같이 `iris reconcile`을 사용합니다.

Takeover는 새 도구를 사용하는 동일 OS 사용자의 로컬 프로젝트 세션 간에만 조율됩니다. 기존 CLI의 `iris transfer` 명령 그룹, 레거시 별칭 및 구 HTTP 전송 엔드포인트는 제거되었으며 워크벤치도 takeover만 제공합니다. Gateway 재시작은 디바이스 쓰기 작업을 자동으로 재실행하지 않습니다.

## 자주 발생하는 문제

| 증상 | 조치 방법 |
| --- | --- |
| 이전 워크벤치 주소가 더 이상 열리지 않음 | `iris run --project ...`로 세션을 유지하고 새로 출력된 URL을 열기 |
| 다른 프로젝트가 디바이스를 소유 중임 | `iris status --all`로 소유자를 확인한 뒤, 다른 클라이언트를 종료하지 말고 수신 프로젝트에서 `iris takeover start` 실행 |
| 명시적으로 선택한 디바이스가 오프라인임 | 해당 ID가 재연결될 때까지 대기하고 연결 상태를 점검(실패 후 다른 디바이스를 선택하지 않음) |
| 크래시 이후 일반 소유권이 남아 있음 | 원래 세션이 더 이상 실행 중이 아님을 확인한 뒤 `iris reconcile` 실행(인계 기록 조회·복구는 `iris takeover` 사용) |
| 업데이트한 애플리케이션이 응답하지 않음 | 로그와 유효한 Core Dump를 보존한 뒤 [CLI 복구 진입점](mosaico-cli.md#디버깅-및-복구-진입점) 절차 따르기 |

## 레거시 인스턴스 및 외부 Gateway

0.2 도구는 Gateway API 2와 별도의 `esp-mosaico/0.2` 호스트 상태 네임스페이스를 사용합니다. 0.1 기록을 가져오거나 실행 중인 구 Gateway를 인계받지 않습니다. 마이그레이션 전에 원래 환경과 소유 터미널에서 진행 중인 작업을 마치고 해제하세요([워크스페이스 마이그레이션](workspace-migration.md) 참고). `--gateway-profile` 사용 시 수명 주기는 외부에서 관리되며 연결 실패 시 로컬 인스턴스로 폴백하지 않습니다.

## 컴포넌트 경계 및 버전 정책

호스트 도구와 공개 Recovery ABI는 `submodule/esp-mosaico-utils/mosaico-tools/`에 있습니다. Vibe Mode 펌웨어 번들은 `utils` 내부의 `firmware/recovery/`에 있으며 `mosaico-tools/recovery/`가 이를 ROM 복구용으로 스테이징합니다. 경로 마이그레이션 후에는 새 빌드 디렉터리를 사용하세요. CLI는 공개 ESP-Iris 호스트 API를 통해 로컬 상태를 조회합니다.

기본적으로 인스턴스 재사용 여부는 도구 저장소의 전체 Git 커밋 일치가 아니라 명령에 필요한 Gateway API와 기능(capability) 지원 여부에 따라 결정됩니다. 실제 실행 중인 소스를 엄격하게 고정하려면 `.mosaico.json`에 `"gateway": {"source_policy": "exact"}`를 추가하세요. 이 모드는 커밋되지 않은 변경을 포함해 Python 소스, 의존성 락 및 워크벤치 빌드 산출물을 핑거프린트하며, 불일치 시 다른 사용자의 Gateway를 종료하지 않고 오류를 반환합니다.

제품 CLI는 필요한 Vibe Mode 버전과 파티션 해시를 Gateway에 전달합니다. Gateway는 하나의 작업 안에서 전환, 재연결, 검증, 쓰기 및 상태(health) 확인을 모두 수행하며 검증 실패 시 쓰기를 방지합니다. 자세한 책임과 인터페이스는 [컴포넌트 경계 문서](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/docs/component-boundaries.md)를 참고하세요.

## 디바이스 상태 및 ROM 복구

Vibe Mode와 ROM Download Mode의 정의는 [디바이스 모드](device-modes.md)를 참고하세요. 워크벤치의 Recovery 라벨은 ESP-Mosaico의 Vibe Mode에 대응하며 기계 판독 필드에는 `recovery` 표기가 유지됩니다. `needs_recovery`는 펌웨어 모드가 아니라 디바이스 상태입니다.

디바이스는 `offline`, `connecting`, `idle`, `busy`, `needs recovery`의 5가지 상태를 노출합니다. 프로젝트 소유권과 펌웨어 모드(Normal / Vibe Mode / ROM / unknown)는 별도로 표시됩니다. 로그 페이지 열람과 클라이언트 keepalive는 디바이스를 `busy`로 만들지 않으며, 미러링·백그라운드 Job·진행 중인 작업은 구체적인 `busy` 사유를 보고합니다.

### 실시간 증거 및 다음 단계

디바이스 작업 전에는 호스트 소유권과 수동 검색 결과를 먼저 확인하세요:

```sh
python mosaico.py iris status --all --json
python mosaico.py iris list --details --json
```

소유권 조율 후 `iris run --project <project>` 또는 `iris claim`으로 실시간 핸드셰이크를 맺고, `python mosaico.py iris device-status --project <project> --json`으로 실시간 Device ID, Boot ID, 펌웨어 모드 및 `stale=false`를 확인하세요. 이 명령은 캐시된 상태를 실시간 증거로 인정하지 않습니다. 디바이스가 오프라인이거나 핸드셰이크가 실패한 경우 이전 조회 결과로 현재 상태를 단정할 수 없습니다.

에이전트는 CLI JSON으로 상태, 로그 및 작업 기록을 수집합니다. 기존 작업은 `python mosaico.py iris operation-status <operation-id> --project <project> --json`으로 조회하고, 디바이스 화면은 `python mosaico.py iris screenshot device.png --project <project> --json`으로 캡처해 저장된 이미지를 직접 검사하면서 반환된 ID와 작업 메타데이터를 함께 보관하세요. 워크벤치 웹 페이지를 스크린샷하여 디바이스 데이터나 화면 증거로 대체해서는 안 됩니다. 개발자 관찰용으로 워크벤치 URL을 공유할 수 있으며, 브라우저 자동화와 CLI/Web 비교는 워크벤치 테스트나 명시적 사용자 요청 시에만 수행합니다.

아래 표는 상황별 판단 기준입니다. 펌웨어 모드, 연결 상태 및 활성 작업은 단일 열거형이 아니므로 각각 분리해서 확인해야 합니다:

| 상황 | 필수 증거 및 다음 단계 |
| --- | --- |
| 일반 애플리케이션 | 실시간 `firmware_mode=normal`, Device ID, Boot ID 및 기대 프로젝트/버전. 설치 완료 판정에는 `healthy` 상태와 의도된 제품 동작 확인도 필요 |
| Vibe Mode | 동일한 Device ID의 실시간 `firmware_mode=recovery`. 업데이트 전 기대 Vibe Mode 버전과 `capability_names` 내 `ota` 포함 여부 확인(USB 재연결만으로는 불충분) |
| 업데이트, 재부팅 또는 인계 중 | 활성 작업 또는 인계(takeover) 기록을 조회하고 해당 기록과 선택한 Device ID를 추적하며 완료까지 대기. 쓰기 반복이나 다른 보드 선택 금지 |
| ROM 다운로드 | `mosaico.py recover` 워크플로우가 실시간 ROM 엔드포인트를 확인. ESP-Iris 핸드셰이크나 Boot ID가 없으므로 프로비저닝 전 하드웨어 ID 검증 |
| 오프라인 또는 알 수 없음 | 실시간 핸드셰이크 성공 기록이 없거나 캐시된 검색/소유권만 존재. 먼저 소유자, 활성 전환 및 연결 상태를 확인하며 이것만으로 ROM 모드, 빈 플래시 또는 하드웨어 손상을 단정하지 않음 |

Gateway의 `running`/`reachable`은 호스트 프로세스 상태이지 디바이스 정상 상태가 아닙니다. 소유권은 연결 해제 후에도 유지될 수 있습니다. 실제 재부팅 이후에는 동일한 Device ID와 **새로운 Boot ID**가 필요합니다. 포트 이름이나 화면만 보고 펌웨어 모드를 판단하지 마세요. 증거를 파괴할 수 있는 복구 전에는 제품 도구로 원본 로그, 구조화된 증거 및 유효한 Core Dump를 저장하세요. 전체 업데이트 완료 기준은 [CLI 업데이트 방식 선택](mosaico-cli.md#업데이트-방식-선택)을 참고하세요.

### ROM 복구 작업

펌웨어를 준비한 뒤 `python mosaico.py recover`는 Gateway를 통해 하나의 ROM 복구 작업을 제출합니다. 이 작업은 일반 작업 기록·조회 인터페이스를 사용하여 독점 포트 접근, 증거 보존, ROM 플래싱 및 재연결 검증을 수행합니다. 실행 중인 프로세스가 물리 포트 잠금을 보유하므로 CLI를 닫거나 Gateway가 예기치 않게 종료되어도 플래싱이 진행 중인 포트를 조기에 해제하지 않습니다. 대기가 타임아웃되면 쓰기를 자동 재시도하지 말고 출력된 operation ID로 진행 상태를 확인하세요.

별도의 maintenance 상태, maintenance lease 또는 갱신 인터페이스는 존재하지 않습니다. 작업이 끝나면 결과와 로그가 보존되고 임시 소유권은 해제됩니다. 플래싱 중 예상되는 연결 끊김 동안에도 상태는 `busy`로 표시됩니다. 복구가 필요하다는 판단은 실시간 디바이스 증거로만 내릴 수 있으며, 일반적인 통신 타임아웃이 펌웨어 손상을 의미하지는 않습니다. 레거시 lease 워크플로우는 더 이상 호환되지 않으므로 새 호스트 도구를 일관되게 사용하세요.
