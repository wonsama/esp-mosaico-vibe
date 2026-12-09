# ESP-Mosaico Fork 저장소 Git 작업 및 동기화 가이드

[한국어 문서 인덱스](../README.md) | [전체 문서 인덱스](../../README.md) | [서브모듈 구성 가이드](submodules.md)

이 문서는 공식 [`esp-mosaico/esp-mosaico-vibe`](https://github.com/esp-mosaico/esp-mosaico-vibe) 저장소를 Fork(`wonsama/esp-mosaico-vibe`)해 사용할 때, 충돌과 서브모듈·중첩 저장소 오류 없이 커밋·푸시 및 업스트림 동기화를 관리하는 표준 절차를 정리합니다.

---

## 1. 원격 저장소(Remote) 구성

| Remote 이름 | URL | 역할 |
| :--- | :--- | :--- |
| **`origin`** | `https://github.com/wonsama/esp-mosaico-vibe.git` | 개인 Fork 저장소 (커밋·푸시 대상) |
| **`upstream`** | `https://github.com/esp-mosaico/esp-mosaico-vibe.git` | 공식 원본 저장소 (읽기 전용 동기화 대상) |

확인 명령:

```fish
git remote -v
```

> **새 PC에서 Fork를 다시 클론할 때 주의 (서브모듈 상대 URL):**  
> [`.gitmodules`](../../../.gitmodules)는 `../esp-mosaico-bsp`, `../esp-mosaico-utils.git`처럼 **상대 경로**를 사용합니다.  
> 다른 PC에서 본인 Fork를 새로 클론한 뒤 `git submodule update --init`을 실행하면 `github.com/wonsama/esp-mosaico-bsp` 등을 찾게 되므로, GitHub에서 두 서브모듈 저장소도 함께 Fork해 두거나 클론 후 `.git/config`의 서브모듈 URL을 공식 주소(`https://github.com/esp-mosaico/...`)로 지정하세요.

---

## 2. 루트 워크스페이스와 앱(`projects/`) 분리 관리

`mosaico.py project init` 및 `game create`로 만든 `projects/<앱>` 폴더는 **각각 독립된 `.git` 저장소**를 가집니다([`projects/AGENTS.md`](../../../projects/AGENTS.md) 참고).

- **루트에서 `projects/`를 커밋하지 않음:** 루트 저장소에서 중첩 `.git` 폴더를 `git add`하면 실제 소스 대신 빈 gitlink만 올라갑니다. 이를 방지하기 위해 로컬 `.git/info/exclude`에 `projects/`를 제외 등록해 두었습니다.
- **루트(`esp-mosaico-vibe` Fork)에서 관리할 항목:**
  - 한국어 문서(`docs/kr/`, `docs/README.md`)
  - 워크스페이스 설정 및 에이전트 로컬 노트(`AGENTS.md`)
- **각 앱(`projects/<app>`)의 관리 방식:**
  - 각 앱 디렉터리 안으로 들어가 독립 저장소로 커밋하고, 필요 시 앱별 GitHub 저장소를 연결해 푸시합니다.

```fish
cd projects/my_app
git status
git add .
git commit -m "feat: implement physics hourglass app"
git remote add origin https://github.com/wonsama/<app-repo>.git
git push -u origin main
```

---

## 3. 단일 `main` 브랜치 커밋·푸시 및 업스트림 동기화

개인 Fork 저장소에서는 별도 작업 브랜치 없이 **`main` 브랜치 하나만 관리**하고 `origin/main`으로 푸시합니다.

### A. 일반 작업 커밋·푸시

```fish
# 1) 현재 변경 확인 (projects/는 .git/info/exclude로 자동 제외)
git status

# 2) 목적별로 나누어 스테이징 & 커밋
git add docs/kr/ docs/README.md
git commit -m "docs(kr): update Korean documentation"

# 3) 본인 Fork(origin/main)로 푸시
git push origin main
```

### B. 공식 저장소(`upstream/main`) 최신 업데이트 반영

공식 저장소에 새 커밋이 올라왔을 때, 내 커스텀 커밋을 최신 `upstream/main` 위로 깔끔하게 재배치(`rebase`)해 동기화합니다:

```fish
# 1) 공식 최신 변경 가져오기
git fetch upstream

# 2) 내 main 커밋을 최신 upstream/main 위로 재배치
git rebase upstream/main

# 3) 고정된 서브모듈 커밋 동기화
git submodule update --init --recursive

# 4) 본인 Fork(origin/main) 반영 (rebase 후에는 --force-with-lease 사용)
git push --force-with-lease origin main
```

> **충돌이 발생하면:** 충돌 파일을 수정한 뒤 `git add <파일>` → `git rebase --continue`를 실행합니다. (`rebase` 대신 병합 이력을 남기고 싶다면 `git merge upstream/main` 후 일반 `git push origin main`을 사용해도 됩니다.)

---

## 4. Antigravity 자동화 훅(Hooks) 및 에이전트 규칙

이 워크스페이스에는 Antigravity 라이프사이클 훅([`.agents/hooks.json`](../../../.agents/hooks.json))과 [`AGENTS.md`](../../../AGENTS.md) 규칙이 설정되어 있습니다.

| 시점 | 구성 파일 | 동작 내용 |
| :--- | :--- | :--- |
| **세션 최초 기동 (`SessionStart`)** | [`.agents/hooks/sync-upstream.sh`](../../../.agents/hooks/sync-upstream.sh) | `git fetch upstream` 실행 후 `main` 브랜치가 깨끗하고 새 커밋이 있으면 `git rebase upstream/main` + 서브모듈 동기화 + `origin/main` 반영 *(로컬 미커밋 변경이 있거나 충돌 시 안전하게 건너뛰고/중단하고 상태 알림)* |
| **작업 완료 시 (에이전트 규칙 + `Stop` 훅)** | [`AGENTS.md`](../../../AGENTS.md)<br>[`.agents/hooks/check-uncommitted.sh`](../../../.agents/hooks/check-uncommitted.sh) | 루트 워크스페이스 파일 변경이 있는 작업을 마치면 작업 내역 기반 커밋 메시지를 생성해 `main`에 커밋하고 `origin/main`에 자동 푸시 *(읽기 전용 질문·변경 없는 작업 및 `todo` 스킬 진행 중(`.mosaico-state/todo-active` 또는 미실행 `docs/kr/todo.md` 초안 단독 변경)은 `Stop` 훅 예외 처리)* |

---

## 5. 커밋 제외 대상 체크리스트

아래 경로는 커밋하지 않도록 유지하세요([`.gitignore`](../../../.gitignore) 및 `.git/info/exclude` 기준):

- 빌드·캐시 산출물: `**/build*/`, `**/managed_components/`, `**/sdkconfig`, `**/.codex-runs/`, `**/assets/generated/`
- 로컬 상태·Gateway 데이터: `projects/*/.gateway/`, `/.mosaico-state/`
- 중첩 앱 저장소(루트 커밋 시): `projects/` (`.git/info/exclude`로 보호)
- 개인 인증 정보·토큰 파일
