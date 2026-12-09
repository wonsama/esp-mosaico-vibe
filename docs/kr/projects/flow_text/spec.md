# flow-text / Mosaico Text 설계 명세 (확정본)

[한국어 문서 인덱스](../../README.md) | [설계 시안 및 프로토콜 명세](../../flow-text-design.md) | [구현 내역 및 실기 검증 리포트](../../flow-text-implementation.md)

## 1. 개요

> Android 앱(**Mosaico Text**)과 ESP-Mosaico 단말(**flow-text**)이 Wi-Fi 인프라가 제약된 공간에서도 **BLE 통신**으로 텍스트·흐름·폰트·색상 설정을 주고받으며 전광판(LED 사인보드)처럼 동작하는 시스템.  
> N대의 Mosaico 단말을 자석으로 합체하면 **BLE 연결된 메인 단말 1대**가 제어·동기화를 담당하고, 나머지 단말은 **ESP-NOW(`mosaico_mesh`)**로 연결되어 디스플레이 영역을 자동으로 확장해 연속 표시한다.

---

## 2. 프로젝트 구성

| 구분 | 항목 | 확정 값 |
| :--- | :--- | :--- |
| **단말 펌웨어** | 프로젝트 경로 | `projects/flow_text` (`mosaico.py project init flow_text` 기반 — CLI 규칙상 언더스코어 사용) |
| **단말 펌웨어** | 무선 통신 | NimBLE (Android ↔ 메인 단말) + ESP-NOW (`mosaico_peer_link` / `mosaico_mesh`, SW Coexistence) |
| **단말 펌웨어** | 렌더링 / 폰트 | 480×480 AMOLED (R60 라운드 코너 대응), **온보드 FreeType 8-bit 알파 + PSRAM 색상 셰이더 캔버스**, 128 MB NAND 영구 저장 |
| **Android 앱** | 프로젝트 경로 | `projects/mosaico-text-android` |
| **Android 앱** | 패키지명 / 앱명 | `dev.wonsama.mosaicotext` / `Mosaico Text` |
| **Android 앱** | 언어 / UI | Kotlin / Jetpack Compose (Material 3) |

---

## 3. 확정 기능 명세

### 3.1 통신 및 N대 디스플레이 확장
- **BLE 통신 (Android ↔ 메인 단말)**:
  - 주변 `Mosaico-Text-*` BLE 광고 탐색, 연결/해제, **연결 끊김 시 자동 재연결** 및 상단 연결 상태 배지 표시
  - MTU 512 협상 + 커스텀 GATT 서비스:
    - `STATE_CTRL` (Write/Read/Notify): 텍스트 목록, 흐름 방향/속도, 폰트 선택/크기, 전경/배경 색상, 재생/일시정지, 단말 상태(`1/N` 합체 수, 현재 재생 인덱스)
    - `FONT_LIST` (Read/Notify): 단말 NAND에 설치된 폰트 목록(ID=SHA-256 앞 16바이트, 이름, 파일 크기)
    - `FONT_TX` (Write Without Response + Notify ACK): **zlib 압축 TTF 청크 전송**(CRC32 검증, 진행률 %, 취소 지원) 및 폰트 삭제 명령
- **N대 디스플레이 확장 (`mosaico_interaction` + `mosaico_mesh`, 최대 16대)**:
  - 메인 BLE 단말이 합체 토폴로지 `(x, y, rotation)` 및 전체 가상 캔버스 크기(`cols × 480`, `rows × 480`)를 산출
  - 메인 단말이 텍스트/색상/흐름 설정과 동기화 타임스탬프를 ESP-NOW로 브로드캐스트
  - 확장 단말에 선택된 폰트가 NAND에 없으면 메인 단말이 ESP-NOW 청크로 1회 자동 동기화

### 3.2 텍스트 목록 및 재생 규칙
- **Android 텍스트 목록 UI**:
  - 목록이 비어 있으면 공란 표시, 하단 `+` 버튼으로 새 문구 추가
  - 각 항목 구성: `[좌1] 드래그 이동 바(홀드 후 드래그앤드랍 순서 변경)` | `[좌2] 입력 텍스트` | `[우1] 수정 ↔ 저장 버튼` | `[우2] 삭제 버튼`
- **단말 다중 문구 재생 규칙 (A안 확정)**:
  - 목록 순서대로 **순차 반복 재생** (`1번 문구 → 2번 문구 → ... → 1번`)
  - 스크롤 모드(`L→R`, `R→L`, `T→B`, `B→T`): 문구 1개가 전체 확장 화면을 완전히 통과하면 다음 문구로 전환
  - `NONE` 모드: 글자 수에 맞춰 R60 안전 영역 내에 가변 폰트 크기로 중앙 맞춤 표시 후 일정 간격(기본 4초, 목록이 1개면 고정 유지)으로 다음 문구 전환

### 3.3 흐름 및 속도 설정
- **흐름 방향 (5종)**:
  - `NONE` (폰트 크기 프리셋 무시, 텍스트 수·줄 길이에 맞춰 가변 자동 맞춤)
  - `LEFT → RIGHT`, `RIGHT → LEFT`, `TOP → BOTTOM`, `BOTTOM → TOP`
- **스크롤 속도 (3단 프리셋)**:
  - `느림` / `보통` / `빠름`

### 3.4 폰트 설정 및 전송 (A안 확정)
- **단말 내장 기본 폰트 1종** 포함(영문 + 한글 지원 경량 TTF) — 폰트 추가 전에도 즉시 한글/영문 표시 가능
- **Android 폰트 관리 UI**:
  - 폰트 목록 콤보박스 + `추가(TTF 파일 선택)` / `삭제` / `전송(동기화)` 버튼 + **전송 진행률(%) 바 및 취소 버튼**
  - 최초 BLE 연결 시 단말 설치 폰트 목록(SHA-256 해시)을 수집해 **신규 폰트만 zlib 압축 전송**, Android에서 삭제 시 **단말 NAND에서도 동기 삭제**
- **폰트 크기 프리셋 (3종)**: `작음` / `보통` / `큼` (`NONE` 모드에서는 자동 가변)

### 3.5 색상 및 배경색 설정
- **전경 색상 모드 (3종)**:
  - `단일색`
  - `2색 선형 그라데이션` (글자 전체에 걸친 선형 그라데이션 — 좌→우 / 상→하 방향 지원)
  - `무지개색` (글자 전체에 걸친 HSV 무지개 그라데이션)
- **색상 팔레트 UX**:
  - 기본 프리셋 **5종** 제공 + 6번째 슬롯은 **색상 팔레트(Color Picker)**
  - 신규 색상 선택 시 **마지막 사용한 색이 1번째로 이동**하고 기존 5번째 색상은 제거(FIFO 최근 5색 유지)
  - 2색 모드에서는 시작색 / 끝색 각각 동일 프리셋·팔레트 UX 적용
- **배경색 설정**:
  - 기본 순수 검정(`#000000`, AMOLED 절전) + 프리셋/팔레트로 배경색 변경 가능

### 3.6 단말 UX · 영속화 · 시스템 통합
- **설정 영속화 (NVS / NAND)**: BLE 연결이 끊기거나 단말을 재부팅해도 마지막 텍스트 목록·흐름·속도·폰트·전경/배경 색상 유지
- **단말 터치 인터랙션**:
  - **짧은 탭**: 일시정지 / 재생 토글 (일시정지 시 상단 중앙에 작은 `❚❚` 인디케이터 표시)
  - **롱터치 (700ms 이상)**: 상태 오버레이 토글 (BLE 장치명, BLE 연결 여부, 합체 단말 수 `1/N` 및 배치 미니맵, 현재 폰트·흐름·속도 표시 — R60 안전 영역 내부 배치)
- **Vibe 밝기 재사용**: [`docs/kr/vibe-settings.md`](../../vibe-settings.md) 규칙에 따라 `sysmeta` NVS `vibe_prefs/brightness`를 `NVS_READONLY`로 읽어 패널 밝기 반영

---

## 4. 구현 단계

1. [x] **시안 확인 (Loop 1)**: 단말(480×480 R60) & Android 앱 시각 시안 확정 → [설계 시안 및 프로토콜 명세](../../flow-text-design.md)
2. [x] **단말 코어 + 시뮬레이터 검증 (Loop 2)**: `projects/flow_text` 생성, 포터블 FreeType 렌더링/스크롤/그라데이션/상태 엔진 구현 및 `gsp-sim` 검증 완료
3. [x] **단말 하드웨어 기능 통합 + 실물 검증 (Loop 3)**: NimBLE GATT, NAND 폰트 저장 + FreeType 8-bit, ESP-NOW `mosaico_mesh` N대 확장, NVS 영속화, 실물 배포 및 스크린샷·로그 검증 완료 → [구현 내역 및 실기 검증 리포트](../../flow-text-implementation.md)
4. [x] **Android 앱 구현 (`projects/mosaico-text-android`)**: Kotlin + Jetpack Compose UI, BLE 스캔/자동 재연결/GATT 프로토콜/zlib TTF 전송 및 디버그 APK 빌드 완료
5. [x] **실기 배포 및 3대 멀티스크린 확인**: Android 실기기(`SM_F971N`) `app-debug.apk` 설치 및 3대 Mosaico 단말(`05cc`, `21f6`, `1f88`) `FTM3` 배포·멀티스크린 검증 완료
