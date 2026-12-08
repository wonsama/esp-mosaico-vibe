# ESP-Mosaico Fork 저장소 Git 작업 및 동기화 가이드

[한국어 문서 인덱스](README.md) | [전체 문서 인덱스](../README.md) | [서브모듈 구성 가이드](submodules.md)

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
> [`.gitmodules`](../../.gitmodules)는 `../esp-mosaico-bsp`, `../esp-mosaico-utils.git`처럼 **상대 경로**를 사용합니다.  
> 다른 PC에서 본인 Fork를 새로 클론한 뒤 `git submodule update --init`을 실행하면 `github.com/wonsama/esp-mosaico-bsp` 등을 찾게 되므로, GitHub에서 두 서브모듈 저장소도 함께 Fork해 두거나 클론 후 `.git/config`의 서브모듈 URL을 공식 주소(`https://github.com/esp-mosaico/...`)로 지정하세요.

---

## 2. 루트 워크스페이스와 앱(`projects/`) 분리 관리

`mosaico.py project init` 및 `game create`로 만든 `projects/<앱>` 폴더는 **각각 독립된 `.git` 저장소**를 가집니다([`projects/AGENTS.md`](../../projects/AGENTS.md) 참고).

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

## 3. 브랜치 전략 및 커밋·푸시 절차

`main` 브랜치는 공식 `upstream/main`을 깨끗하게 따라가는 용도로 유지하고, 본인 커스텀 문서·설정은 **작업 브랜치**에서 관리하면 업스트림 동기화 시 충돌을 최소화할 수 있습니다.

### A. 작업 브랜치 생성 및 최초 커밋·푸시

```fish
# 1) 현재 변경 사항을 전용 작업 브랜치로 분리
git checkout -b custom/kr-docs

# 2) 목적별로 나누어 커밋
git add docs/kr/ docs/README.md
git commit -m "docs(kr): add Korean documentation, hardware specs, submodules and workflow guides"

git add AGENTS.md
git commit -m "chore: add local build and deploy workflow notes to AGENTS.md"

# 3) 본인 Fork(origin)로 푸시
git push -u origin custom/kr-docs
```

### B. 공식 저장소(`upstream`) 최신 업데이트 반영

```fish
# 1) 공식 최신 변경 가져오기 및 main 동기화
git fetch upstream
git checkout main
git merge --ff-only upstream/main
git push origin main

# 2) 고정된 서브모듈 커밋 동기화
git submodule update --init --recursive

# 3) 내 작업 브랜치를 최신 main 위로 재배치
git checkout custom/kr-docs
git rebase main
git push --force-with-lease origin custom/kr-docs
```

---

## 4. 커밋 제외 대상 체크리스트

아래 경로는 커밋하지 않도록 유지하세요([`.gitignore`](../../.gitignore) 및 `.git/info/exclude` 기준):

- 빌드·캐시 산출물: `**/build*/`, `**/managed_components/`, `**/sdkconfig`, `**/.codex-runs/`, `**/assets/generated/`
- 로컬 상태·Gateway 데이터: `projects/*/.gateway/`, `/.mosaico-state/`
- 중첩 앱 저장소(루트 커밋 시): `projects/` (`.git/info/exclude`로 보호)
- 개인 인증 정보·토큰 파일
