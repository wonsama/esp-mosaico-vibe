# 시뮬레이터 프리뷰 연결 문제 해결

[English](../../simulator-preview.md) | [简体中文](../../simulator-preview_CN.md) | [문서 인덱스](../README.md)

프로젝트 시뮬레이터를 시작하고 리스닝 주소와 포트를 기록하세요. 브라우저와 서비스가 같은 머신에서 실행되는 경우 `127.0.0.1`을 사용합니다. SSH 원격 환경에서는 원격의 `localhost`가 사용자 PC와 다릅니다. 기존 포트 포워딩이 있다면 우선 사용하고, 필요한 경우 사용자 PC에서 대문자 플레이스홀더를 실제 값으로 바꿔 아래 명령을 실행한 채 터미널을 유지하세요:

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:LOCAL_PORT:127.0.0.1:REMOTE_PORT USER@HOST
```

브라우저에서 `http://127.0.0.1:LOCAL_PORT/`를 엽니다. 기존 SSH 별칭, 점프 호스트(jump host) 및 포트 설정은 유지하세요. 서비스가 해당 인터페이스에서 리스닝 중이라면 접근 가능한 원격 사설 IP로도 접속할 수 있습니다. `0.0.0.0`은 리스닝 주소이므로 브라우저에서는 실제 호스트 IP로 접속해야 합니다. 프리뷰를 위해 방화벽을 끄거나 공용 서비스를 노출할 필요는 없습니다.

연결에 실패하면 원격 서비스 상태를 먼저 확인한 뒤, 사용자 PC에서 로컬 포워딩 포트와 API 응답을 점검하세요:

```powershell
# Windows PowerShell; LOCAL_PORT를 실제 포트 번호로 바꾸세요.
Test-NetConnection 127.0.0.1 -Port LOCAL_PORT
curl.exe --noproxy "*" --max-time 5 http://127.0.0.1:LOCAL_PORT/api/v1/state
```

```sh
# macOS / Linux
nc -vz 127.0.0.1 LOCAL_PORT
curl --noproxy '*' --max-time 5 http://127.0.0.1:LOCAL_PORT/api/v1/state
```

연결이 거부(refused)되면 SSH 프로세스와 로컬 리스너를 확인하세요. 포트는 연결되지만 HTTP 요청이 실패하면 SSH 로그와 원격 서비스 포트를 점검하세요. 내장 브라우저가 URL을 재작성하는 경우 최종 주소와 실제 포트 매핑을 비교하세요. API가 예상된 게임 식별 정보를 반환하면 의도한 브라우저에서 프레임 렌더링, 클릭 및 키보드 입력을 검증합니다.

페이지는 표시되지만 클릭이 동작하지 않는다면 JS 오류, 입력 요청 및 상태 변경 내역을 확인하세요. 입력 처리 코드는 변경되는 포인터 ID를 지원하고, 좌표를 표시된 이미지 영역에 정확히 매핑하며, press/move/release 순서를 유지해야 합니다. 문제 해결 때마다 모든 항목을 수동으로 반복하기보다 코드와 테스트에서 이러한 동작을 보장하세요.
