# ESP-Mosaico 서브모듈(Submodules) 및 공식 저장소 구성 가이드

[한국어 문서 인덱스](../README.md) | [전체 문서 인덱스](../../README.md) | [워크스페이스 마이그레이션](../guides/workspace-migration.md)

이 문서는 `esp-mosaico-vibe` 워크스페이스에 연결된 Git 서브모듈 구성, 과거 버전에서 변경된 의존성 구조, 그리고 공식 GitHub 조직 및 ESP Component Registry에서 제공하는 추가 저장소·컴포넌트를 정리합니다.

---

## 1. 워크스페이스 공식 Git 서브모듈 (2개)

[`.gitmodules`](../../../.gitmodules)에 등록되어 이 워크스페이스가 직접 관리하는 공식 서브모듈은 아래 **2개**입니다.

| 서브모듈 경로 | 고정 커밋 | 소유 대상 및 주요 역할 |
| :--- | :--- | :--- |
| [`submodule/esp-mosaico-bsp`](../../../submodule/esp-mosaico-bsp/README.md) | `5f88b91e` | **하드웨어 보드 서포트 패키지(BSP)**<br>- 온보드 장치 드라이버: AMOLED(`CO5300`), 정전식 터치(`CST9220`), 오디오 코덱(`ES8311` + `NS4150B`), 6축 IMU(`BMI270`), 듀얼 지자기 센서(`BMM150`), 배터리 게이지(`BQ27220`), 진동모터, SPI NAND<br>- 다중 단말 연동: `mosaico_interaction`, `mosaico_peer_link`<br>- 핫플러그 확장 모듈 6종 드라이버(`camera`, `interact`, `joystick`, `tof`, `thermal`, `matrix_led`) 및 주변장치 예제 |
| [`submodule/esp-mosaico-utils`](../../../submodule/esp-mosaico-utils/README.md) | `f58f4f9e` | **제품 툴체인·CLI·디바이스 링크**<br>- `mosaico.py` CLI 구현, 프로젝트/게임 생성 템플릿, 저소음 빌드 러너(`mosaico-tools/`)<br>- ESP-Iris 디바이스 링크, 로컬 프로젝트 Gateway, 웹 워크벤치(`ESP-Iris/`)<br>- 사전 검증 완료된 Vibe Mode 복구 펌웨어 번들(`firmware/recovery/`)<br>- GSP 시뮬레이터(`gsp-sim`) 및 Ideas 공용 도구(`shared/`) |

### 서브모듈 초기화 / 상태 확인 명령

```sh
# 서브모듈 상태 및 고정 커밋 확인
git submodule status --recursive

# 필요한 서브모듈만 선택 초기화
git submodule update --init submodule/esp-mosaico-utils
git submodule update --init submodule/esp-mosaico-bsp
```

---

## 2. 구버전 대비 변경 사항 (`raylib-lite-engine`)

이전 버전 워크스페이스에서는 `submodule/raylib-lite-engine`을 Git 서브모듈로 포함하고 있었으나, **v0.2 마이그레이션 이후 서브모듈에서 제거**되었습니다([워크스페이스 마이그레이션](../guides/workspace-migration.md#현재-소스-구조) 참고).

현재 게임 엔진은 아래 두 경로로 자동 관리됩니다:

- **펌웨어 빌드 런타임**: 각 게임 프로젝트의 `idf_component.yml`에 `espressif2022/raylib-lite-engine: "==0.1.1"`을 선언해 **ESP Component Registry**에서 `managed_components/`로 자동 다운로드
- **호스트 시뮬레이터 및 예제 도구**: `python mosaico.py game prepare`가 SHA-256 검증을 거쳐 `.codex-runs/mosaico/toolchains/raylib-lite-engine/` 캐시로 자동 준비

> 로컬 엔진 소스 자체를 수정해야 하는 특수한 개발 목적이 아니라면 `submodule/raylib-lite-engine` 폴더는 필요하지 않으며, 남아 있는 구버전 폴더는 삭제해도 모든 프로젝트에 영향이 없습니다. (엔진 개발 시에만 별도 체크아웃 경로를 `.mosaico.json`의 `dependencies.raylib`로 지정)

---

## 3. 공식 GitHub 조직 및 추가 제공 저장소·컴포넌트

`esp-mosaico-vibe` 워크스페이스에 **추가로 등록해야 할 공식 Git 서브모듈은 더 없습니다.**  
다만 공식 GitHub 조직([github.com/esp-mosaico](https://github.com/esp-mosaico))과 ESP Component Registry에는 서브모듈이 아닌 **별도 독립 저장소 및 관리형 컴포넌트** 형태로 아래 프로젝트들이 제공됩니다.

| 구분 | 이름 / 패키지 | 설명 | 사용 방식 |
| :--- | :--- | :--- | :--- |
| **독립 펌웨어 저장소** | `esp-mosaico/esp-mosaico-claw` | 공장 출하용 AI 에이전트 펌웨어(`ESP-Claw` 런타임, 대화·메모리, MCP 클라이언트/서버, 모자이크 터치 UI 및 주변장치 관리) | 서브모듈이 아닌 별도 독립 저장소로 클론·빌드 |
| **Component Registry** | `espressif2022/raylib-lite-engine` | 2D/2.5D 게임 엔진 및 공식 레퍼런스 게임 6종(`shooter`, `sky-hop`, `tower-defense`, `last-zone`, `living-worlds`, `neon-rift-rally`) | `idf_component.yml` + `mosaico.py game prepare` 자동 관리 |
| **Component Registry** | `espressif/esp-gsp` | ESP-Mosaico 디바이스 UI 프레임워크(GSP) | `idf_component.yml` 자동 설치 (`managed_components/`) |
| **Component Registry** | 온보드 센서·디스플레이 드라이버군 | `espressif/bmi270_sensor`, `espressif/bmm150`, `espressif/bq27220`, `espressif/esp_lcd_co5300`, `espressif/esp_board_manager` 등 | BSP 및 프로젝트 `idf_component.yml`을 통해 자동 설치 |
