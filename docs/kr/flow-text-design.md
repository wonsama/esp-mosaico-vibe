# flow-text / Mosaico Text 설계 시안 및 프로토콜 명세

[한국어 문서 인덱스](README.md) | [전체 문서 인덱스](../README.md) | [확정 설계 명세](projects/flow_text/spec.md) | [구현 내역 및 실기 검증 리포트](flow-text-implementation.md)

이 문서는 ESP-Mosaico 단말 앱(`projects/flow_text`)과 Android 앱(`projects/mosaico-text-android`, `dev.wonsama.mosaicotext`)의 확정 UI 시안, BLE GATT 프로토콜, ESP-NOW N대 확장 동기화 구조 및 단계별 구현 계획을 기록합니다.

---

## 1. 시각 시안 (Design Mockups)

### A. ESP-Mosaico 단말 UI (`projects/flow-text`, 480×480 AMOLED · R60)

![ESP-Mosaico flow-text UI 시안](assets/flow_text_device_mockup.png)

- **① 기본 화면 (1×1)**: 순수 검정 AMOLED 배경(사용자 변경 가능) 위 8-bit 안티앨리어싱 FreeType 렌더링 + 단색 / 2색 선형 그라데이션(좌→우·상→하) / 무지개 셰이더.
- **② N대 확장 화면 (1×2 등 최대 16대)**: 자석 합체 시 `mosaico_mesh`가 `(x, y)` 격자 좌표와 회전각을 자동 계산하고, BLE 메인 단말이 설정·동기화 타임스탬프를 ESP-NOW로 브로드캐스트해 전체 가상 캔버스(`cols×480`, `rows×480`)에 걸쳐 연속 스크롤.
- **③ 롱터치(700ms+) 상태 오버레이**: 모든 요소가 R60 물리 라운드 코너 안전 영역 안에 배치되며 BLE 장치명, 연결 상태, 합체 단말 수(`1/N`), 재생 문구/흐름/속도, 적용 폰트, 색상/배경 정보를 표시.
- **짧은 탭**: 일시정지 / 재생 토글(일시정지 시 상단 안전 영역에 상태 배지 표시).

### B. Android 앱 UI (`projects/mosaico-text-android` · `Mosaico Text`)

![Android Mosaico Text UI 시안](assets/mosaico_text_android_mockup.png)

- **상단 바**: 좌측 앱명(`Mosaico Text`), 우측 BLE 연결 상태 배지(탐색·연결·자동 재연결 및 합체 대수 표시).
- **텍스트 목록**: 비어 있으면 공란, `+ 추가` 버튼, 항목별 `[드래그 핸들]` / `[텍스트]` / `[수정↔저장]` / `[삭제]`. 목록 순서대로 단말에서 순차 반복 재생.
- **흐름 및 속도**: `NONE`(가변 크기 자동 맞춤), `L→R`, `R→L`, `T→B`, `B→T` + 속도 3단(`느림`/`보통`/`빠름`).
- **폰트 설정**: 콤보박스 + `추가(TTF)` / `삭제` / `전송`, zlib 압축 전송 진행률(%) 바 & 취소, 크기 3종(`작음`/`보통`/`큼`). 최초 연결 시 단말 NAND 보유 폰트 목록(SHA-256)을 읽어 신규 폰트만 전송, 삭제 시 단말에서도 동기 삭제.
- **색상 및 배경색**: `단일색` / `2색 그라데이션(좌→우·상→하)` / `무지개색`, 최근 사용 5색(FIFO) + 6번째 팔레트 피커, 배경색 기본 검정(`#000000`) + 프리셋/팔레트.

---

## 2. 시스템 아키텍처

```mermaid
flowchart LR
    AND["Android 앱\nMosaico Text (Kotlin/Compose)"]
    MAIN["메인 Mosaico 단말\nprojects/flow-text\n(NimBLE + ESP-NOW + FreeType)"]
    EXT1["확장 단말 #2\n(ESP-NOW + FreeType)"]
    EXTN["확장 단말 #N\n(최대 16대)"]
    NAND["128MB SPI NAND\n(TTF 폰트 + 설정 영구 저장)"]

    AND <-->|"BLE GATT (MTU 512)\n제어/상태 + zlib TTF 청크"| MAIN
    MAIN <-->|"ESP-NOW (mosaico_mesh)\n토폴로지 + 텍스트/틱 + 폰트 동기화"| EXT1
    EXT1 <-->|"ESP-NOW Mesh"| EXTN
    MAIN --- NAND
```

---

## 3. BLE GATT 프로토콜 명세

- **광고 이름**: `Mosaico-Text-<MAC하위4자리>` (예: `Mosaico-Text-05CC`)
- **Service UUID**: `4d534300-464c-4f57-5458-540000000001`

| Characteristic | UUID | 속성 | 역할 |
| :--- | :--- | :--- | :--- |
| `STATE_CTRL` | `4d534300-464c-4f57-5458-540000000002` | Read / Write / Notify | 텍스트 목록·흐름·속도·폰트·색상·배경·일시정지 설정 및 단말 상태 통지 |
| `FONT_LIST` | `4d534300-464c-4f57-5458-540000000003` | Read / Notify | 단말 NAND 설치 폰트 목록(`id`, `name`, `size`, `builtin`) 조회 |
| `FONT_TX` | `4d534300-464c-4f57-5458-540000000004` | Write / Write No Rsp / Notify | zlib 압축 TTF 청크 업로드(`CRC32` 검증, 진행률, 취소) 및 삭제 |

### A. JSON 청크 프레이밍 (`STATE_CTRL`, `FONT_LIST`)
- `[0] flags`: `0x01`=START, `0x02`=END (`0x03`=단일 패킷)
- `[1] seq`: `0..255` 청크 순번
- `[2..N] payload`: UTF-8 JSON 바이트

#### 설정 JSON 열거형 값
- `flow`: `0=NONE`, `1=L_TO_R`, `2=R_TO_L`, `3=T_TO_B`, `4=B_TO_T`
- `speed`: `0=SLOW`, `1=NORMAL`, `2=FAST`
- `font_size`: `0=SMALL`, `1=MEDIUM`, `2=LARGE`
- `color_mode`: `0=SINGLE`, `1=GRADIENT_2`, `2=RAINBOW`
- `grad_dir`: `0=HORIZONTAL(좌→우)`, `1=VERTICAL(상→하)`

### B. 바이너리 폰트 전송 프로토콜 (`FONT_TX`)
- `0x01 BEGIN`: `[0x01, id_hex(16B), raw_size(u32 LE), comp_size(u32 LE), raw_crc32(u32 LE), name_len(u8), name_utf8...]` → 응답 Notify `0x81 [status]` (`0=OK`, `1=EXISTS`, `2=NO_SPACE`, `3=IO_ERR`)
- `0x02 DATA`: `[0x02, seq(u16 LE), chunk_bytes...]` → 주기/완료 Notify `0x82 [ack_seq(u16 LE), pct(u8)]`
- `0x03 COMMIT`: `[0x03]` → zlib 해제 및 `raw_size`/`raw_crc32` 검증 후 Notify `0x83 [status]` + `FONT_LIST` 갱신 통지
- `0x04 CANCEL`: `[0x04]` → 임시 파일 정리 후 Notify `0x84 [0]`
- `0x05 DELETE`: `[0x05, id_hex(16B)]` → NAND에서 삭제 후 Notify `0x85 [status]` + `FONT_LIST` 갱신 통지 (`builtin` 보호)

---

## 4. ESP-NOW N대 확장 동기화 프로토콜 (`mosaico_peer_link` / `mosaico_mesh`)

- `MOSAICO_PEER_MSG_APP_DATA` 페이로드(최대 100바이트)에 서브타입 헤더를 두어 아래 3종 메시지를 전송합니다:
  1. **설정 동기화(청크 JSON)**: 메인 BLE 단말이 설정 변경 시 연결된 모든 확장 단말로 브로드캐스트
  2. **재생 틱 동기화(20바이트)**: `[version, playing_index, elapsed_ms, paused, mesh_cols, mesh_rows, min_x, min_y]`를 주기 브로드캐스트하여 모든 단말의 스크롤 위상을 일치시킴
  3. **폰트 동기화(청크 전송)**: 확장 단말에 선택된 `font_id`가 없으면 메인 단말에 요청 → 메인 단말이 88바이트 청크로 해당 TTF를 1회 전송해 확장 단말 NAND에 캐싱
