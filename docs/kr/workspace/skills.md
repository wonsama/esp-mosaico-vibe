# ESP-Mosaico 스킬(Skills) 정리 가이드

[한국어 문서 인덱스](../README.md) | [전체 문서 인덱스](../../README.md) | [스킬 원본 인덱스](../../../.agents/skills/README.md)

이 워크스페이스에서는 AI 에이전트가 작업 목적에 맞는 규칙과 절차를 정확히 따를 수 있도록 **10개의 워크스페이스 공용 스킬**(`.agents/skills/`)을 제공하고 있습니다.  
각 스킬은 독립적으로 동작하며, 하나의 작업에서 여러 스킬을 조합해 사용할 수 있습니다.

---

## 1. 한눈에 보는 스킬 목록

| 카테고리 | 스킬 이름 | 핵심 역할 | 주로 사용하는 상황 |
| --- | --- | --- | --- |
| **환경 구축** | [`espressif-env-setup`](../../../.agents/skills/espressif-env-setup/SKILL.md) | ESP-IDF / AT / ADF 개발 환경 신규 설치 | ESP-IDF가 없는 PC에서 처음부터 툴체인 설치 및 첫 검증 빌드까지 진행할 때 |
| **빌드 / 진단** | [`idf-low-noise-build`](../../../.agents/skills/idf-low-noise-build/SKILL.md) | 저소음 ESP-IDF 빌드 및 로그 분석 | `idf.py build` 실행, 컴파일/링커 오류 진단, 경고 요약, 바이너리 산출물 확인 시 |
| **UI 개발** | [`mosaico-ui`](../../../.agents/skills/mosaico-ui/SKILL.md) | 디바이스 UI 설계 → 시뮬레이터 → 실물 검증 | 새 디바이스 UI 앱/페이지 설계, 디자인 변경, 화면 레이아웃·성능 개선 시 |
| **UI 프리뷰** | [`gsp-sim`](../../../.agents/skills/gsp-sim/SKILL.md) | GSP 앱 PC 네이티브 시뮬레이터 실행 | 단말 배포 전 PC에서 GSP 1.5.1 앱의 화면·터치·타이머 동작을 미리 검증할 때 |
| **게임 개발** | [`mosaico-game-development`](../../../.agents/skills/mosaico-game-development/SKILL.md) | Raylib Lite Engine 기반 게임 개발·검증 | Mosaico용 게임 생성, 호스트 시뮬레이터 테스트, Iris 펌웨어 패키징 시 |
| **전력 최적화** | [`mosaico-power`](../../../.agents/skills/mosaico-power/SKILL.md) | 전력 모드(DFS, Sleep) 및 전류 최적화 | 소비전력 절감, DFS, Light/Deep Sleep, OLED 대기, 터치 웨이크업 설정 시 |
| **단말 운영** | [`mosaico-device-operations`](../../../.agents/skills/mosaico-device-operations/SKILL.md) | 실물 단말 진단, 설치/업데이트, 복구 | 연결된 보드 상태/로그/스크린샷 확인, 앱 설치(`system-update`/`app-update`), `recover` 복구 시 |
| **작업 자동화** | [`todo`](../../../.agents/skills/todo/SKILL.md) | `docs/kr/todo.md` 검토 → 승인 후 실행 → 초기화·자동 푸시 | `docs/kr/todo.md`에 작성된 작업 지시 내역을 검토·보완한 뒤 수행하고 완료 시 `todo.md` 초기화 및 `main` 커밋·푸시할 때 |
| **Git 배포** | [`push`](../../../.agents/skills/push/SKILL.md) | 미커밋 변경 검토 → 커밋 메시지 자동 생성 → `origin` 푸시 | 작업 중 쌓인 미커밋 파일에 대해 요약 커밋 메시지를 생성하고 `origin`으로 커밋·푸시할 때 (`/push`) |
| **에셋 생성** | [`anidot-gen`](../../../.agents/skills/anidot-gen/SKILL.md) | `anidot-spec.md` 준수 도트 애니메이션 JSON 생성·검증 | 장면 프롬프트·참조 이미지로 `anidot` Scene JSON(방식 A 직접 / 방식 B+A 하이브리드)을 생성할 때 (`/anidot-gen`) |

> **참고 (서브모듈 내 배포 스킬):** 워크스페이스 루트 `.agents/skills/` 외에 `esp-mosaico-utils` 서브모듈 안에 Mosaico Ideas 플랫폼 업로드용 [`mosaico-ideas-upload`](../../../submodule/esp-mosaico-utils/mosaico-tools/skills/mosaico-ideas-upload/SKILL.md) 스킬도 포함되어 있습니다. (아래 [4절](#4-참고-서브모듈-내-추가-스킬) 참고)

---

## 2. 개발 단계별 스킬 활용 흐름

```text
[1. 환경 설치]       espressif-env-setup (고정 ESP-IDF 설치 & 첫 검증 빌드)
        │
        ▼
[2. 앱/게임 개발]    mosaico-ui (일반/GSP UI)  또는  mosaico-game-development (게임)
        │            └─ 전력 최적화가 필요할 때: mosaico-power
        ▼
[3. 시뮬레이터 검증] gsp-sim (GSP 앱 프리뷰) / game sim (게임 프리뷰)
        │
        ▼
[4. 펌웨어 빌드]     idf-low-noise-build (doctor 점검 → 증분 빌드 → 오류 로그 분석)
        │
        ▼
[5. 실물 단말 배포]  mosaico-device-operations (연결/소유권 확인 → 설치/업데이트 → 스크린샷·상태 검증)
```

---

## 3. 스킬별 상세 설명

### 3.1 `espressif-env-setup` — Espressif 개발 환경 신규 구축
- **경로**: [`.agents/skills/espressif-env-setup/SKILL.md`](../../../.agents/skills/espressif-env-setup/SKILL.md)
- **언제 사용하나요?**
  - macOS / Linux / Windows에 **ESP-IDF, ESP-AT, ESP-ADF** 환경을 처음부터 새로 설치할 때
  - 이 워크스페이스에서 요구하는 고정 ESP-IDF 커밋(`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`, 타겟 `esp32s31`)이 설치되어 있지 않을 때
- **언제 사용하지 않나요?**
  - 이미 설치된 SDK의 활성화, 기존 프로젝트의 컴파일/런타임 오류, 단말 플래싱·디버깅 작업
- **핵심 절차**:
  1. Python 3.10+ / Git 2.x 등 필수 도구 확인
  2. GitHub 직결 vs Espressif 미러 속도 비교 및 저장소 클론(서브모듈 분리 초기화)
  3. 툴체인 설치(`install.sh`) 및 환경 활성화(`export.sh`)
  4. `hello_world` 샘플 빌드 후 비어 있지 않은 `.bin` 산출물 생성까지 검증 완료

---

### 3.2 `idf-low-noise-build` — 저소음 ESP-IDF 빌드 및 로그 진단
- **경로**: [`.agents/skills/idf-low-noise-build/SKILL.md`](../../../.agents/skills/idf-low-noise-build/SKILL.md)
- **언제 사용하나요?**
  - ESP-IDF 프로젝트 빌드(`build`), 환경 사전 점검(`doctor`), 컴파일/링커/CMake/Ninja/파티션 크기 오류 분석 시
- **언제 사용하지 않나요?**
  - ESP-IDF 신규 설치, 단말 플래싱(`flash`), 시리얼 모니터, OTA 업데이트, 단말 복구
- **핵심 특징 및 대표 명령어**:
  - 전체 원본 로그(`raw.log`)와 ANSI 코드 제거 로그(`clean.log`)를 `build/` 바깥(`.codex-runs/idf-low-noise-build/`)에 보존하면서, 화면에는 핵심 요약과 최초 원인(root-cause)만 간결하게 출력합니다.
  - `IDF LOW-NOISE BUILD: OK` 및 종료 코드 `0`을 기준으로 빌드 성공을 판정합니다.
  ```sh
  # 빌드 환경 사전 점검
  python3 submodule/esp-mosaico-utils/mosaico-tools/skills/idf-low-noise-build/scripts/idf_low_noise_build.py \
    --project projects/<app> doctor

  # 일반 증분 빌드
  python3 submodule/esp-mosaico-utils/mosaico-tools/skills/idf-low-noise-build/scripts/idf_low_noise_build.py \
    --project projects/<app> build

  # 최근 빌드 로그에서 특정 오류 검색
  python3 submodule/esp-mosaico-utils/mosaico-tools/skills/idf-low-noise-build/scripts/idf_low_noise_build.py \
    --project projects/<app> inspect --run latest --grep "undefined reference" --context 4
  ```

---

### 3.3 `mosaico-ui` — 디바이스 UI 설계·구현·검증 워크플로우
- **경로**: [`.agents/skills/mosaico-ui/SKILL.md`](../../../.agents/skills/mosaico-ui/SKILL.md)
- **언제 사용하나요?**
  - ESP-Mosaico 단말용 새 UI 앱/페이지 제작, 레이아웃·시각 디자인·인터랙션 개선, UI 성능 문제 해결 시
- **언제 사용하지 않나요?**
  - 일반 웹 브라우저 앱 또는 Gateway Web 워크벤치 UI 수정
- **핵심 규칙 (3단계 피드백 루프)**:
  1. **디자인 확인 (Design confirmation)**: 화면 구성과 인터랙션이 확정되지 않았으면 코드 작성 전 시안/목업으로 먼저 합의합니다.
  2. **시뮬레이터 검증 (Simulator validation)**: 실물 배포 전에 PC 시뮬레이터에서 클릭·상태 전환·타이머·클리핑 결함을 먼저 검증합니다.
  3. **실물 단말 검증 (Device validation)**: `mosaico.py iris screenshot` 등으로 실제 화면과 물리 터치/반응 속도를 검증합니다.
- **디스플레이 안전 영역 (R60)**:
  - 480×480 화면의 네 모서리는 물리적으로 **반지름 60px(R60)** 둥근 모서리이므로, 핵심 텍스트·상태 아이콘·버튼 터치 영역이 모서리에 잘리지 않도록 배치해야 합니다.
  - 밝기·Wi-Fi·언어 등 Vibe Mode 공용 설정이 필요하면 [`docs/kr/guides/vibe-settings.md`](../guides/vibe-settings.md)를 따릅니다.

---

### 3.4 `gsp-sim` — GSP 앱 PC 시뮬레이터 프리뷰
- **경로**: [`.agents/skills/gsp-sim/SKILL.md`](../../../.agents/skills/gsp-sim/SKILL.md)
- **언제 사용하나요?**
  - ESP-GSP 1.5.1 기반 애플리케이션의 C UI 로직과 480×480 RGB565 화면을 PC에서 빠르게 미리 보고 동작을 검증할 때
- **핵심 특징 및 대표 명령어**:
  - 단말과 동일한 포터블 C UI 컨트롤러를 `sim_bridge` 네이티브 백엔드로 실행합니다. (`components/<name>/host/`에는 보드·FreeRTOS·Iris 의존성을 넣지 않음)
  - `--scene`, `--scene-only`, `--dump-ppm`은 정적 렌더링 전용이므로 C 콜백/타이머/클릭 검증은 일반 네이티브 백엔드 모드로 실행해야 합니다.
  ```sh
  # 브라우저 인터랙티브 프리뷰
  python mosaico.py project sim --project projects/<name> --interactive

  # 헤드리스 스모크 테스트 (3초 실행)
  python mosaico.py project sim --project projects/<name> --headless --duration 3
  ```

---

### 3.5 `mosaico-game-development` — Raylib Lite Engine 게임 개발
- **경로**: [`.agents/skills/mosaico-game-development/SKILL.md`](../../../.agents/skills/mosaico-game-development/SKILL.md)
- **언제 사용하나요?**
  - Mosaico용 신규 게임 제작(`blank` 또는 레퍼런스 템플릿), 게임플레이 시뮬레이션 검증, Iris 펌웨어 번들 빌드 시
- **핵심 규칙**:
  - 게임 개발 시 **Raylib Lite Engine**(Registry `0.1.1`)을 우선 사용하며, 사용자 게임은 `projects/` 아래에 위치합니다.
  - Host와 디바이스에서 동일한 C 게임 로직/렌더링을 공유하며, 별도의 Python/브라우저 렌더러를 만들지 않습니다.
  - 헤드리스 성공만으로 완료 처리하지 않고, 실제 브라우저 입력과 게임플레이 흐름을 시뮬레이터에서 검증한 뒤 `mosaico.py`를 통해 배포합니다.
  - 상세 절차는 [`docs/kr/guides/game-development.md`](../guides/game-development.md)를 참고합니다.

---

### 3.6 `mosaico-power` — 전력 모드 및 저전력 최적화
- **경로**: [`.agents/skills/mosaico-power/SKILL.md`](../../../.agents/skills/mosaico-power/SKILL.md)
- **언제 사용하나요?**
  - ESP32-S31, CO5300 OLED, CST9217 터치, Wi-Fi/USB의 소비전력 최적화, DFS(동적 주파수 스케일링), Light Sleep / Deep Sleep, 화면 대기 및 터치 웨이크업 구현 시
- **포함된 상세 레퍼런스**:
  - [`runtime-modes.md`](../../../.agents/skills/mosaico-power/references/runtime-modes.md): 실행 모드, DFS, Light/Deep Sleep 설정 및 Vibe Mode 버전 경계
  - [`dfs-display.md`](../../../.agents/skills/mosaico-power/references/dfs-display.md): DFS 동작 중 디스플레이 DMA 전송 보호 방법
  - [`sleep-peripherals.md`](../../../.agents/skills/mosaico-power/references/sleep-peripherals.md): 디스플레이·터치·Wi-Fi·USB 절전 및 복귀 절차
  - [`measurements.md`](../../../.agents/skills/mosaico-power/references/measurements.md): 모드별 실측 전류, 밝기 및 OLED 색상별 소비전력 데이터

---

### 3.7 `mosaico-device-operations` — 실물 단말 진단·설치·복구
- **경로**: [`.agents/skills/mosaico-device-operations/SKILL.md`](../../../.agents/skills/mosaico-device-operations/SKILL.md)
- **언제 사용하나요?**
  - 연결된 Mosaico 단말의 상태·로그·메모리·크래시·스크린샷 조회, 앱 설치/업데이트, 빈 보드 프로비저닝 또는 복구 시
- **언제 사용하지 않나요?**
  - 소스 수정만 하는 작업, 빌드만 하는 작업, 시뮬레이터 전용 작업
- **핵심 안전 원칙**:
  - 모든 단말 작업은 반드시 **`python mosaico.py`** 를 통해서만 수행합니다. (`idf.py flash`, `esptool` 직접 쓰기, 전체 플래시 삭제 금지)
  - 연결 전 다른 프로젝트의 Gateway 소유권을 먼저 확인(`iris status --all --json`, `iris list --details --json`)하고, 무단으로 타 프로젝트 Gateway를 종료하지 않습니다.
  - **업데이트 방식 구분**:
    - 새 앱 / 파티션 테이블 변경 / 외부 리소스 변경 → `python mosaico.py iris system-update --project projects/<app>`
    - 파티션 테이블이 완전히 동일한 코드만 수정 → `python mosaico.py iris app-update --project projects/<app>`
    - 빈 보드 또는 Normal / Vibe Mode 모두 응답 없을 때 → `python mosaico.py recover`
  - **완료 판정(Acceptance)**: 단순 업로드 성공이 아니라, 동일한 `Device ID` 유지 + 재부팅 후 새 `Boot ID` 확인 + 정상 펌웨어(`normal`) 및 `healthy` 상태·실제 동작 증거(스크린샷/로그)로 검증합니다.

---

### 3.8 `todo` — `docs/kr/todo.md` 기반 검토·실행·초기화 자동화
- **경로**: [`.agents/skills/todo/SKILL.md`](../../../.agents/skills/todo/SKILL.md)
- **언제 사용하나요?**
  - [`docs/kr/todo.md`](../todo.md)에 적어 둔 작업 지시 내역을 에이전트에게 검토받고 승인 후 일괄 수행할 때
- **핵심 절차**:
  1. **파일/내용 점검**: `docs/kr/todo.md`가 없거나 비어 있으면(공백/`# TODO` 헤더/주석만 존재) 즉시 중단하고 생성 또는 내용 입력 안내를 출력합니다.
  2. **사전 검토 및 피드백 게이트**: 바로 작업에 착수하지 않고 요청 요약, 개선·추가 제안, 리스크, 실행·검증 계획을 정리해 사용자 피드백 및 승인을 먼저 받습니다.
  3. **실행 및 검증**: 피드백을 반영해 작업을 수행하고 빌드·테스트·실기 확인 등으로 결과를 검증합니다. (실패·중단 시 `todo.md`를 초기화하거나 커밋하지 않습니다.)
  4. **초기화 및 자동 커밋·푸시**: 작업이 정상 완료되면 `docs/kr/todo.md`를 빈 템플릿 상태로 초기화하고, 수행 내역을 요약한 커밋 메시지로 `main` 브랜치에 자동 커밋 및 `origin/main` 푸시합니다.

---

### 3.9 `push` — 미커밋 변경사항 자동 커밋 메시지 생성 및 푸시
- **경로**: [`.agents/skills/push/SKILL.md`](../../../.agents/skills/push/SKILL.md)
- **언제 사용하나요?**
  - 루트 워크스페이스에 커밋되지 않은 변경 파일(또는 미푸시 로컬 커밋)이 쌓였을 때 `/push`로 한 번에 정리해 커밋·푸시할 때
- **핵심 절차**:
  1. **상태 점검**: 현재 브랜치, `git status --short`, `git diff`, 미푸시 커밋 수를 확인합니다. (변경과 미푸시 커밋이 모두 없으면 즉시 안내 후 종료)
  2. **안전성 확인**: 시크릿(`.env`/인증 키), 빌드 산출물, `/projects/` 독립 저장소 등 제외 대상이 포함되지 않았는지 검증합니다.
  3. **커밋 및 푸시**: 변경 내용을 요약한 Conventional Commit 메시지를 생성해 커밋한 뒤 `git push origin <branch>`로 푸시하고 커밋 해시·결과를 보고합니다.

---

### 3.10 `anidot-gen` — `anidot-spec.md` 기반 도트 애니메이션 JSON 생성
- **경로**: [`.agents/skills/anidot-gen/SKILL.md`](../../../.agents/skills/anidot-gen/SKILL.md)
- **언제 사용하나요?**
  - 장면 프롬프트 및 선택적 참조 이미지를 바탕으로 [`anidot-spec.md`](../projects/anidot/anidot-spec.md)를 준수하는 `anidot` Scene JSON v1을 생성·검증할 때
- **핵심 절차**:
  1. **모드 선택**: `16×16`~`24×24` 또는 순수 텍스트 프롬프트는 **방식 A(직접 생성)**, 참조 이미지·YouTube 링크·로컬 영상이 포함된 `32×32`~`48×48` 씬은 **방식 B+A(구간 프레임 추출 + 도트 양자화 + LLM 배경·동작·시계 조립)**를 자동 선택(명시 지정 가능).
  2. **도구 연동**: `docs/kr/projects/anidot/tools/`의 `video_to_frames.py`(`yt-dlp`+`ffmpeg`), `image_to_sprite.py`, `anidot_gen.py`(Gemini `gemini-4-hydrogen` Structured Output + 네이티브 YouTube 폴백), `validate_anidot.py`를 통해 규격 및 `32 KB` 상한을 자동 검증·보정합니다.
  3. **즉시 프리뷰**: 생성된 `.json`은 [`anidot-preview.html`](../projects/anidot/anidot-preview.html)에 드래그&드롭해 바로 확인할 수 있습니다.

---

## 4. 참고: 서브모듈 내 추가 스킬

워크스페이스의 `submodule/esp-mosaico-utils/mosaico-tools/skills/`에는 도구 배포용 스킬이 별도로 관리됩니다.

| 스킬 이름 | 위치 | 핵심 역할 |
| --- | --- | --- |
| `mosaico-ideas-upload` | [`submodule/esp-mosaico-utils/mosaico-tools/skills/mosaico-ideas-upload/SKILL.md`](../../../submodule/esp-mosaico-utils/mosaico-tools/skills/mosaico-ideas-upload/SKILL.md) | `mosaico-ideas.json` 메타데이터 작성, `.irisfw` 번들/ZIP 패키징 및 검증, Mosaico Ideas 플랫폼 초안(Draft) 업로드 및 버전 업데이트 (단말 플래싱·정식 공개 배포는 범위 외) |

---

## 5. 관련 문서

- [워크스페이스 에이전트 규칙 (`AGENTS.md`)](../../../AGENTS.md)
- [디바이스 모드: Vibe Mode vs ROM Download Mode](../guides/device-modes.md)
- [CLI 명령어 레퍼런스 (`mosaico.py`)](../guides/mosaico-cli.md)
- [프로젝트 생성 및 선택 가이드](../guides/project-init.md)
- [Gateway 및 단말 소유권 관리](../guides/project-gateway.md)
