# ESP-Mosaico 워크스페이스 한국어 문서

[English](../README.md) | [简体中文](../README_CN.md)

앞으로 한국어로 작성되는 추가 문서는 `docs/kr/` 아래에서 용도별 폴더(`guides/`, `workspace/`, `projects/<app_name>/`)로 나누어 관리하며, 루트에는 인덱스([README.md](README.md))와 작업 큐([todo.md](todo.md))만 둡니다.

## 공식 가이드 한국어판 (`docs/kr/guides/`)

업스트림 `docs/*.md` 문서와 1:1로 대응하는 한국어 번역본입니다.

- [디바이스 모드: Vibe Mode와 ROM Download Mode](guides/device-modes.md)
- [프로젝트 생성 및 선택](guides/project-init.md)
- [애플리케이션에서 Vibe Mode 설정 재사용하기](guides/vibe-settings.md)
- [코딩 에이전트용 Espressif MCP 서비스](guides/mcp-servers.md)
- [CLI 명령어 레퍼런스 (`mosaico.py`)](guides/mosaico-cli.md)
- [프로젝트 Gateway, 클라이언트 및 디바이스 소유권](guides/project-gateway.md)
- [Mosaico 게임 개발 시작 가이드](guides/game-development.md)
- [시뮬레이터 프리뷰 연결 문제 해결](guides/simulator-preview.md)
- [워크스페이스 및 의존성 마이그레이션](guides/workspace-migration.md)

## 로컬 워크스페이스 가이드 (`docs/kr/workspace/`)

로컬 개발 환경, Fork 워크플로우, 스킬, 하드웨어·서브모듈 정리 문서입니다.

- [ESP-Mosaico 스킬(Skills) 정리 가이드](workspace/skills.md)
- [ESP-Mosaico 하드웨어 스펙 및 확장 모듈 가이드](workspace/hardware-and-modules.md)
- [ESP-Mosaico 서브모듈 및 공식 저장소 구성 가이드](workspace/submodules.md)
- [ESP-Mosaico Fork 저장소 Git 작업 및 동기화 가이드](workspace/git-fork-workflow.md)
- [로컬 빌드·배포 빠른 가이드 및 트러블슈팅 노트](workspace/build-and-deploy-notes.md)

## 프로젝트별 작업 문서 (`docs/kr/projects/<app_name>/`)

신규 앱/게임을 생성하면 `docs/kr/projects/<app_name>/` 폴더를 자동 생성하고 설계·디자인·주요 액션 아이템을 기록합니다.

- **`flow_text`**
  - [설계 명세 (확정본)](projects/flow_text/spec.md)
  - [설계 시안 및 프로토콜 명세](projects/flow_text/design.md)
  - [구현 내역 및 실기 검증 리포트](projects/flow_text/implementation.md)
- **`anidot`**
  - [단말 앱 & 안드로이드 앱 설계서 (`app-design.md`)](projects/anidot/app-design.md)
  - [구현 내역 및 실기 검증 리포트 (`implementation.md`)](projects/anidot/implementation.md)
  - [커맨드 퀵스타트 가이드 (`quickstart.md`)](projects/anidot/quickstart.md)
  - [Scene JSON 공식 명세 (`anidot-spec.md`)](projects/anidot/anidot-spec.md)
  - [구현 가능성 검토 및 설계 초안](projects/anidot/feasibility-and-design.md)
  - [HTML5 Canvas 프리뷰 플레이그라운드 (`anidot-preview.html`)](projects/anidot/anidot-preview.html)

## 소유 저장소별 공개 구현·API·프로토콜 문서

- [utils 컴포넌트 경계](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/docs/component-boundaries.md)
- [공개 애플리케이션 인터페이스](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/docs/application-integration.md)
- [Hello World 템플릿](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/templates/hello_world/README.md)
- [GSP 프리뷰](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/tools/gsp-sim/README.md)
- [Vibe Mode 펌웨어 매니페스트](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/firmware/recovery/manifest.json)
- [BSP 예제 목록](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/5f88b91e1be055d1d3674364123b2779a1758377/README.md#examples)
- [Raylib Lite Engine 소스 레퍼런스 (Registry 0.1.1)](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/README.md)
- [Ideas 파일 릴리스](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/mosaico-tools/docs/ideas-file-release/README.md)
- [Gateway 저장소 및 증거 관리](https://github.com/esp-mosaico/esp-mosaico-utils/blob/f58f4f9e5363f908b17a8e1ea8fdf4dd77561ef1/ESP-Iris/components/esp_iris/tools/README.md#runtime-and-storage-model)
- [BSP 확장 모듈: ToF, 열화상 카메라, 매트릭스 LED 및 EEPROM 프로비저닝](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/5f88b91e1be055d1d3674364123b2779a1758377/README.md#expansion-modules-and-provisioning)

로컬 구현 문서를 읽으려면 고정된 `utils`/`BSP` 서브모듈을 초기화하세요. Raylib은 Registry 컴포넌트를 사용하므로 `python mosaico.py game prepare`로 고정된 Host 도구와 기술 문서를, `python mosaico.py game prepare --example <name>`으로 예제를 받을 수 있습니다. 버전에 맞는 기술 문서 경로는 [게임 개발 가이드](guides/game-development.md)를 참고하세요. 기타 업스트림 링크는 기본 브랜치를 따를 수 있습니다.
