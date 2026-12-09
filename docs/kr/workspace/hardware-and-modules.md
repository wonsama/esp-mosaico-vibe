# ESP-Mosaico 하드웨어 스펙 및 확장 모듈 가이드

[한국어 문서 인덱스](../README.md) | [전체 문서 인덱스](../../README.md) | [BSP 원본 README](../../../submodule/esp-mosaico-bsp/README.md)

이 문서는 ESP-Mosaico 기본 단말의 하드웨어 스펙과 앱 개발 시 활용할 수 있는 주요 기능, 그리고 BSP에서 지원하는 확장 기능 모듈의 종류·사양·구매처 정보를 정리합니다.

---

## 1. ESP-Mosaico 기본 단말 스펙 및 사용 가능 기능

| 분류 | 부품 / 규격 | 상세 스펙 | 앱에서 구현 가능한 주요 기능 |
| :--- | :--- | :--- | :--- |
| **SoC / CPU** | **ESP32-S31** (`ESP32-S31NRV16`) | Dual-core 32-bit RISC-V, 최대 **320 MHz** | 고프레임 UI/2D 게임 렌더링, 물리 연산, 로컬 AI/DSP 처리 |
| **Wi-Fi** | 2.4 GHz **Wi-Fi 6** (`802.11ax`) | `802.11b/g/n/ax`, 20/40 MHz(최대 150 Mbps), OFDMA, MU-MIMO, TWT, Station/SoftAP, `802.11mc` FTM | HTTP/WebSocket/MQTT 연동, NTP 시간 동기화, **ESP-NOW**(저지연 단말 간 직접 통신), 실내 거리 측정(FTM) |
| **Bluetooth** | **BLE 5.4** + **BT Classic** | BLE 5.4(LE Audio, Direction Finding, Bluetooth Mesh 1.1) 및 BR/EDR | 스마트폰 연동, BLE HID(무선 리모컨/키보드), 비콘/스캐너, 근거리 데이터 동기화 |
| **802.15.4 무선** | **Thread / Zigbee / Matter** | Thread 1.4, Zigbee 3.0, Matter 지원 | 스마트홈 컨트롤러, IoT 메쉬 네트워크 노드 |
| **메모리 / 저장공간** | PSRAM + NOR + NAND Flash | **16 MB** 인패키지 PSRAM (250 MHz)<br>**16 MB** SPI NOR Flash (QIO)<br>**1 Gbit (128 MB)** SPI NAND Flash (QIO, 40 MHz) | 대용량 프레임버퍼/폰트 캐싱, 오디오·이미지·리소스 저장, 로컬 데이터베이스/앱 스토리지 |
| **디스플레이** | 2.16" QSPI **AMOLED** (`CO5300`) | **480 × 480**, 16-bit RGB565, 40 MHz QSPI, TE 동기화, 라운드 코너 R60, 0/90/180/270° 회전, 밝기 제어 | 풀컬러 UI, 시계·대시보드·미니게임, 저전력 대기 화면 |
| **터치** | 정전식 멀티터치 (`CST9217` / `CST9220` 호환) | I2C 기반 멀티터치, 절전/웨이크업 지원 | 탭·더블탭·롱터치·스와이프·드래그 UI, 터치로 절전 깨우기 |
| **사운드 (오디오)** | `ES8311` 코덱 + `NS4150B` 앰프 | 온보드 **마이크 + 스피커**, I2S 48 kHz / 16-bit 기본 지원 | 알람·효과음·MP3 재생, 음성 녹음, 소음 측정, TTS / Wake Word 음성 인터페이스 |
| **6축 IMU 센서** | `BMI270` | 3축 가속도계 + 3축 자이로스코프 | 기울기/중력 기반 물리 시뮬레이션, 흔들기·뒤집기 제스처, 자동 화면 회전, 만보기 |
| **지자기 센서** | `BMM150` × 2 (듀얼) | I2C `0x11` / `0x12` 듀얼 3축 자기장 센서 | 디지털 나침반, 자석 근접 감지, **다중 Mosaico 단말 자석 합체 방향 감지** (`mosaico_interaction`) |
| **배터리 게이지** | `BQ27220` Fuel Gauge + `TP4057` 충전 IC | 내장 3.7 V 리튬이온 배터리(공식 65 mAh / BSP 프로파일 80 mAh) | 배터리 잔량(%), 전압/전류/전력, 내부 온도(°C), 충전/잔여 시간 모니터링 |
| **버튼 / 햅틱** | AI 버튼 / BOOT 버튼 / 진동 모터 | AI 버튼(GPIO7), BOOT 버튼(GPIO61), PWM 진동 모터(GPIO8, 0~100% 강도)<br>*(상태 LED GPIO3은 v1.0 보드 한정)* | 촉각 피드백(햅틱 알림/게임 타격감), 물리 단축키, Vibe Mode / ROM Download Mode 진입 |
| **USB / 전력** | USB Type-C (**USB 2.0 HS OTG**) | ESP-Iris 고속 디버깅/OTA, DFS·Light Sleep 지원 | 고속 로그·스크린샷·앱 배포, USB HID/UAC/MSC 및 보조 디스플레이 확장 |
| **확장 슬롯** | 좌/우 **2개 핫플러그 슬롯** | 2×10핀 2.54 mm 헤더/포고핀 + `AT24C02` EEPROM 자동 인식(`0x50` 좌 / `0x51` 우) | 확장 모듈 장착 시 `mosaico_module_mgr`가 자동 감지·드라이버 바인딩 |

### 참고: 주요 전력 모드별 실측 소비전력

상세 측정 조건과 전력 설정 방법은 [`mosaico-power` 측정 레퍼런스](../../../.agents/skills/mosaico-power/references/measurements.md)를 참고하세요.

| 동작 상태 | 설정 요약 | 평균 소비전류 (참고치) |
| :--- | :--- | :--- |
| **고성능 활성** | CPU 320 MHz, 화면 밝기 80% | 약 102 mA |
| **저전력 활성 (DFS)** | CPU 40 MHz (DFS), 화면 밝기 20% | 약 66 mA |
| **Light Sleep (화면 유지)** | OLED 표시 유지 + 터치 웨이크업 대기 | 약 12.3 mA |
| **Light Sleep (화면 분리)** | OLED 절전/분리 + 터치/버튼 웨이크업 대기 | 약 2.98 mA |

---

## 2. 확장 기능 모듈 종류, 사양 및 가격

현재 [`esp-mosaico-bsp`](../../../submodule/esp-mosaico-bsp/README.md)에는 **6종의 공식 확장 모듈 드라이버**가 포함되어 있습니다.

> **판매 형태 유의사항:**  
> 글로벌 공식 리테일에서는 **카메라 모듈 + 인터랙션 모듈**이 함께 구성된 **Vision Combo Kit** 번들이 우선 판매 중입니다. 나머지 4종(조이스틱·ToF·열화상·매트릭스 LED)은 BSP 드라이버와 예제가 이미 제공되지만, **공식 스냅온 단품 SKU와 글로벌 정가는 아직 별도로 등록되지 않았습니다.** 아래 표에는 공식 번들 기준가와 범용 센서 부품(DIY) 시세를 구분해 정리했습니다.

| 모듈명 (BSP 컴포넌트) | 주요 하드웨어 / 기능 | 장착 슬롯 제약 | 판매 형태 및 예상 가격 |
| :--- | :--- | :--- | :--- |
| **카메라 모듈**<br>(`mosaico_module_camera`) | `OV3640` / `SC101IOT` 1MP(1280×720) DVP 카메라, 플래시 LED<br>→ 사진 촬영, 실시간 프리뷰, 얼굴/사물 감지 AI | **좌측 슬롯 전용**<br>(`0x50` 고정) | **Vision Combo Kit 기본 포함**<br>(본체+카메라+인터랙션 번들 약 **\$59 ~ \$70 USD**) |
| **인터랙션 모듈**<br>(`mosaico_module_interact`) | 터치/GPIO 버튼, **PIR 인체감지**, **조도(LDR)**, **WS2812 RGB LED 6구**, **NEC 적외선(IR) 송신**<br>→ 스마트홈 리모컨, 인체감지 조명/알람 | 좌/우 슬롯<br>(공유 버스 1개) | **Vision Combo Kit 기본 포함**<br>(번들 약 **\$59 ~ \$70 USD**) |
| **조이스틱 모듈**<br>(`mosaico_module_joystick`) | 2축 아날로그 조이스틱 + 5개 버튼<br>→ 아케이드/듀얼 스크린 게임 컨트롤러 | 좌/우 슬롯 | 공식 단품가 미공개 (BSP 드라이버 지원)<br>*(참고: 범용 조이스틱 부품 DIY 시 약 **\$2 ~ \$5 USD**)* |
| **ToF 거리 센서 모듈**<br>(`mosaico_module_tof`) | `VL53L0X` 레이저 ToF 거리 측정 센서<br>→ 정밀 거리 측정, 비접촉 제스처, 장애물 감지 | 좌/우 슬롯<br>(공유 버스 1개) | 공식 단품가 미공개 (BSP 드라이버 지원)<br>*(참고: 범용 VL53L0X 브레이크아웃 약 **\$3 ~ \$8 USD**)* |
| **열화상 카메라 모듈**<br>(`mosaico_module_thermal`) | `MLX90640` 32×24 적외선 열화상 어레이<br>→ 실시간 열화상 뷰어, 비접촉 온도 분포 측정 | 좌/우 슬롯<br>(공유 버스 1개) | 공식 단품가 미공개 (BSP 드라이버 지원)<br>*(참고: 범용 MLX90640 모듈 약 **\$45 ~ \$75 USD**)* |
| **8×8 매트릭스 LED 모듈**<br>(`mosaico_module_matrix_led`) | 8×8(64구) WS2812 RGB LED (RMT DMA)<br>→ 픽셀 아트, 무드등, 이퀄라이저/알림 보드 | 좌/우 슬롯 | 공식 단품가 미공개 (BSP 드라이버 지원)<br>*(참고: 범용 8×8 WS2812 패널 약 **\$3 ~ \$8 USD**)* |

### 확장 슬롯 관리 및 예약된 보드 타입

- 좌/우 확장 슬롯은 `AT24C02` EEPROM(`0x50` 좌 / `0x51` 우)으로 장착된 모듈의 보드 타입을 자동 식별하며, [`mosaico_module_mgr`](../../../submodule/esp-mosaico-bsp/components/mosaico_module_mgr/include/mosaico_module_mgr.h)가 슬롯 점유 및 핫플러그 충돌을 관리합니다.
- `mosaico_board_type_t` 열거형에는 위 6종 외에도 아래 타입이 예약되어 있어 향후 공식/커스텀 모듈로 확장할 수 있습니다.
  - `POWER`, `DOCK`, `HANDLE`, `BALANCE_CAR`, `DISPLAY`, `SENSOR`, `IO_EXP`, `RELAY`
- 커스텀 확장 모듈용 EEPROM 프로비저닝 절차는 [BSP 확장 모듈 및 EEPROM 프로비저닝 가이드](../../../submodule/esp-mosaico-bsp/README.md)를 참고하세요.

---

## 3. 공식 구매처 및 가격 안내

재고·환율·프로모션에 따라 가격이 수시로 변동되므로, 구매 전 공식 페이지와 각 유통처에서 품번(`ESP-Mosaico-EN`)으로 최신 가격과 재고를 확인하세요.

| 유통처 | 구매 / 안내 링크 | 취급 품목 (품번) | 예상 가격대 (USD) | 비고 |
| :--- | :--- | :--- | :--- | :--- |
| **Espressif 공식 페이지** | https://mosaico.espressif.com/ | ESP-Mosaico 본체 / Vision Combo Kit | 약 **\$59** (공식 기준가) | 공식 스펙 안내 및 글로벌 공식 스토어 연결 허브 |
| **Mouser Electronics** | https://www.mouser.com | `ESP-Mosaico-EN` (Vision Combo Kit) | 약 **\$62** | 공식 글로벌 대리점 (품번 `ESP-Mosaico-EN` 검색) |
| **DigiKey** | https://www.digikey.com | `ESP-Mosaico` 계열 | 약 **\$59 ~ \$65** | 공식 글로벌 대리점 (`ESP-Mosaico` 검색, 입고/리드타임 확인 필요) |
| **AliExpress** | https://www.aliexpress.com | ESP-Mosaico / Vision Combo Kit | 약 **\$59 ~ \$70**<br>*(제3자 리셀러 \$80 ~ \$120+)* | Espressif 공식/인증 스토어 여부 및 쿠폰 적용가 확인 권장 |
| **Electromaker** | https://www.electromaker.io | ESP-Mosaico / 키트 | 약 **\$59 ~ \$70** | 글로벌 메이커 유통처 (`ESP-Mosaico` 검색) |

---

## 4. 관련 로컬 레퍼런스

- BSP 개요 및 확장 모듈 목록: [`submodule/esp-mosaico-bsp/README.md`](../../../submodule/esp-mosaico-bsp/README.md)
- 보드 핀맵 및 온보드 장치 정의: [`esp_mosaico.h`](../../../submodule/esp-mosaico-bsp/components/esp-mosaico-bsp/include/bsp/esp_mosaico.h)
- 확장 모듈 관리자 헤더: [`mosaico_module_mgr.h`](../../../submodule/esp-mosaico-bsp/components/mosaico_module_mgr/include/mosaico_module_mgr.h)
- 전력 모드 및 실측 전류 데이터: [`measurements.md`](../../../.agents/skills/mosaico-power/references/measurements.md)
- 전력 최적화 스킬 가이드: [`mosaico-power/SKILL.md`](../../../.agents/skills/mosaico-power/SKILL.md)
