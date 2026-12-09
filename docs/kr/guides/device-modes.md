# 디바이스 모드

[English](../../device-modes.md) | [简体中文](../../device-modes_CN.md) | [문서 인덱스](../README.md)

**Vibe Mode**는 ESP-Mosaico에 내장된 애플리케이션 설치 및 디바이스 유지보수 모드입니다. ESP-Iris를 실행하며 애플리케이션 업데이트, Wi-Fi 설정 및 **Download Ideas** 기능을 제공합니다. Download Ideas는 네트워크를 통해 애플리케이션을 받아오는 기능이며, 칩을 ROM Download Mode로 전환하지 않습니다.

| 모드 | 실행되는 항목 | 사용 시점 |
| --- | --- | --- |
| 일반 애플리케이션 (Normal application) | 사용자 애플리케이션 (통합 및 시작된 경우 ESP-Iris 사용 가능) | 애플리케이션 실행, 디버깅 및 검증 |
| Vibe Mode | Flash의 `vibe_mode` 파티션(`app/test`)에 유지되는 펌웨어 (ESP-Iris 포함) | 애플리케이션 설치/업데이트 및 디바이스 유지보수 |
| ROM Download Mode | 칩 내장 펌웨어 다운로드 프로그램 (ESP-Iris 없음) | 빈 디바이스 프로비저닝 또는 사용할 수 없는 베이스 펌웨어 복구 |

에이전트는 ESP-Iris가 동작하는 일반 애플리케이션 또는 Vibe Mode 중 어느 쪽에나 연결할 수 있습니다. 디바이스가 오프라인이거나 핸드셰이크가 실패했다는 이유만으로 ROM 모드이거나 펌웨어가 손상되었다고 단정할 수 없습니다. 먼저 [실시간 증거 규칙](project-gateway.md#실시간-증거-및-다음-단계)에 따라 소유권, 진행 중인 작업 및 연결 상태를 확인하세요.

## 작업 선택

`python mosaico.py iris test enter-recovery`는 펌웨어를 새로 설치하지 않고, 연결 가능한 일반 애플리케이션에서 기존 Vibe Mode로 진입합니다. 애플리케이션 업데이트 명령은 이 전환 과정을 자동으로 관리합니다.

`python mosaico.py recover`는 베이스 펌웨어를 기록한 뒤 Vibe Mode 준비 상태를 검증합니다. 연결된 디바이스에서 바로 시작할 수 있으며, 수동 ROM 진입은 워크플로우가 요청할 때만 필요합니다. 프로비저닝 조건과 애플리케이션 업데이트 기준은 [업데이트 방식 선택](mosaico-cli.md#업데이트-방식-선택)을 따르고, Wi-Fi 설정은 [CLI 명령어 레퍼런스](mosaico-cli.md#명령어별-역할)를 참고하세요.

## 물리적 진입 방법

- **Vibe Mode — AI 버튼(GPIO7):** 정상 동작하는 Mosaico 부트로더와 유지 펌웨어(retained firmware)가 있을 때, AI 버튼을 누른 채 전원을 켠 다음 Vibe Mode가 시작되면 버튼에서 손을 뗍니다. 부트로더는 OTA 선택을 변경하지 않고 이번 부팅에 한해 `vibe_mode`(`app/test`)를 선택합니다.
- **ROM Download Mode — Boot 버튼(GPIO61):** `recover`가 수동 진입을 요청한 경우에만 사용합니다. 전원을 끄고 Boot 버튼(USB-C 포트 왼쪽)을 누른 상태에서 전원을 켭니다. ROM Download Mode로 진입한 뒤 Boot 버튼에서 손을 떼고 에이전트에게 물리적 절차가 완료되었음을 알립니다. 에이전트는 ROM 연결을 검증한 후 `recover`를 재개합니다. 이 모드에서는 Vibe Mode와 ESP-Iris가 실행되지 않습니다.

두 버튼과 부팅 경로는 서로 다릅니다. AI 버튼으로 일회성 진입을 한 뒤 AI 버튼을 누르지 않고 재시작하면, 유효한 기존 OTA 선택을 따릅니다. 애플리케이션 업데이트는 설치된 앱을 선택하여 부팅하므로, 앱의 ID(Device ID), 정상(healthy) 상태 및 의도된 동작을 검증해야 합니다. ROM 복구 이후에는 의도한 애플리케이션을 설치하기 전에 먼저 Vibe Mode 준비 상태를 검증하세요.

## Ideas 및 펌웨어 유지보수

Download Ideas는 앞자리 0을 포함한 6자리 애플리케이션 번호를 입력받습니다. 앱 이름, 아이콘, 설명 및 호환 릴리스를 확인한 뒤 NAND로 다운로드를 확정합니다. 다운로드와 부팅 애플리케이션 선택은 별개의 작업입니다. **My Ideas**에서는 로컬 다운로드 항목을 관리하고, **About**에서는 확인된 온라인 Vibe Mode 펌웨어 업데이트를 제공합니다. 다운로드 및 설치 프로토콜은 [Ideas 파일 릴리스 가이드](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/docs/ideas-file-release/README.md)에 설명되어 있습니다.

0.2 제품은 Recovery ABI 2와 유지되는 테스트 파티션 레이아웃(retained test-partition layout)을 사용하며, 일반 펌웨어는 `main_app`(`app/ota_0`)에서 실행됩니다. 소스 업데이트와 검증된 사전 빌드 번들은 별도로 배포됩니다. 이전 버전의 디바이스나 워크스페이스를 현재 도구와 함께 사용하기 전에 [마이그레이션 가이드](workspace-migration.md)를 확인하세요.
