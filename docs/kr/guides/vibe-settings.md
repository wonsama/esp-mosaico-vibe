# 애플리케이션에서 Vibe Mode 설정 재사용하기

[English](../../vibe-settings.md) | [简体中文](../../vibe-settings_CN.md) | [문서 인덱스](../README.md)

저장된 Vibe Mode 환경설정은 다른 펌웨어 애플리케이션에 자동으로 적용되지 않습니다. 애플리케이션에 필요한 설정을 선택해 해당 앱의 디바이스 어댑터에서 직접 읽어야 하며, NVS 및 Wi-Fi 드라이버 접근 코드는 포터블 게임/UI 모델 바깥에 두어야 합니다.

## 저장소 규칙 및 소유권

아래 항목은 기존 Vibe Mode의 저장소 규약이며, 새로 보장되는 안정적 공개 API가 아닙니다. `utils` v0.4.1 공개 스냅샷에는 비공개 Vibe 설정 소스가 포함되지 않으므로 펌웨어 업그레이드 시 일치하는 펌웨어 프로젝트에서 타입과 기본값을 확인하세요. 기존 공개 리더가 있다면 이를 우선 사용하고, 없다면 앱 어댑터 한곳에 읽기 전용 접근을 집중시키세요. 파티션 이름은 `mosaico_recovery_contract.h`의 `MOSAICO_SYSMETA_PARTITION`에서 가져오며 현재 값은 `sysmeta`입니다.

| 설정 | 네임스페이스 / 키 | 타입 및 의미 |
| --- | --- | --- |
| Wi-Fi 자격 증명 | `shared` / `wifi_ssid`, `wifi_password` | NVS 문자열. 쌍과 길이를 검증해야 하며 개방형 네트워크는 비밀번호가 비어 있을 수 있음 |
| 화면 밝기 | `vibe_prefs` / `brightness` | `u32`, 현재 범위 20–100, 기본값(fallback) 80. 소프트웨어 RGB 게인이 아닌 패널 밝기(%) |
| 언어 | `vibe_prefs` / `lang` | `u32`, 1 영어, 2 중국어 간체. Vibe가 레거시 `settings/language`를 마이그레이션하므로 앱이 쓰기 마이그레이션을 중복 수행해서는 안 됨 |
| 화면 꺼짐 시간 | `vibe_prefs` / `timeout` | `u32` 초 단위, 0은 자동 절전 비활성화. 현재 상한 600, 기본값 0 |
| 화면 회전, 햅틱 | `vibe_prefs` / `rotate`, `haptics` | `u32` 불리언. 현재 기본값은 각각 꺼짐(off), 켜짐(on) |
| 사용자 정의 공용 항목 | `shared` / 사용자 키 | NVS 문자열. 앱에 필요한 키만 읽기 |

`open_confirm` 및 `confirm_cnt`는 일반 앱 내부 인터랙션이 아니라 Vibe의 애플리케이션 실행 확인 동작을 제어합니다. Vibe의 네트워크 서비스는 레거시 `wifi` 자격 증명을 `shared`로 마이그레이션하므로 앱이 이 마이그레이션을 되돌리거나 별도의 전역 자격 증명 저장소를 만들어서는 안 됩니다. 저장된 자격 증명이 실시간 네트워크 연결을 보장하지는 않으므로, 연결 상태는 앱 자체의 네트워크 서비스에서 확인하세요.

## 애플리케이션 어댑터 구현 지침

- 필요에 따라 기존 NVS 파티션을 초기화하고 네임스페이스는 **`NVS_READONLY`** 로 엽니다. 초기화/읽기 오류를 처리하고 핸들을 닫은 뒤 앱에 문서화된 기본값(fallback)을 적용하세요. 읽기 오류 복구를 위해 `sysmeta`를 지우거나 포맷해서는 절대 안 됩니다.
- NVS 타입, 문자열 버퍼 크기/널 종료, 반환 코드 및 수치 범위를 검증하세요. 자격 증명이 누락된 경우는 미설정 상태이며, 오류나 길이 초과 비밀번호를 개방형 네트워크로 해석해서는 안 됩니다. 비밀번호나 토큰을 하드코딩하거나 로그에 출력하지 마세요.
- 패널 밝기는 패널 초기화 이후 보드 인터페이스를 통해 적용합니다. 일시적인 화면 어둡게 하기(dimming), AOD, 절전 상태에서도 사용자 밝기 값을 보존하며, 임시 전력 설정을 영구 저장하지 마세요. 화면 타임아웃은 애니메이션/DFS 유휴 상태와 분리해 관리하세요.
- 시뮬레이션에서는 동등한 설정 스냅샷을 주입해 테스트합니다. 실물 하드웨어에서는 Vibe 환경설정 변경 후 앱 실행, 누락/유효하지 않은 값 처리, 네트워크 실패 및 절전 복귀 시 복원 동작을 검증하고 전역 설정이 변경되지 않았는지 확인하세요.

공개 ABI는 [`mosaico_recovery_contract.h`](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/include/mosaico_recovery_contract.h)에 정의되어 있습니다. Wi-Fi 읽기 예제는 [Hello World 템플릿](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/templates/hello_world/README.md)을 참고하세요. 밝기나 언어 같은 비공개 환경설정은 대응하는 외부 Vibe 펌웨어 프로젝트의 `components/app_settings/src/vibe_settings.c` 및 `components/app_network/src/factory_network.c`에서 확인하며, 해당 비공개 펌웨어 컴포넌트를 앱에 통째로 링크하지 마세요. 프로비저닝 방법은 [CLI 명령어 가이드](mosaico-cli.md#명령어별-역할)를 참고하고, 디바이스 쓰기 작업은 항상 `mosaico.py`만 사용하세요.
