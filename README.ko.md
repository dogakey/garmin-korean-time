# 한국의 시간(Korean Time) — Garmin Connect IQ 시계판 (454×454)

**한국어** | [English](README.md)

한국의 전통 시간 개념에서 영감을 받은 세 가지 시계판을 하나의 Connect IQ 앱에 담았습니다. **손목을 들어 올릴 때마다** 창호 → 앙부일구 → 천문 순서로 화면이 바뀝니다.

![three faces](preview/three.png)

| 시계판 | 특징 |
|---|---|
| **창호 (Changho)** | 한지와 창살, 시간대를 알리는 붉은 낙관(새벽녘·아침·한낮·해거름·저녁·한밤) |
| **앙부일구 (Angbuilgu)** | 남쪽에서 바라본 15세기 오목 해시계. 오늘의 태양 궤적과 고도에 따라 색이 달라지는 태양 표식을 담았고, 낙관과 날짜를 오목한 그릇 곡면에 맞춰 투영했습니다. |
| **천문 (Cheonmun)** | 24절기 링, 남색 천창 속 황도 위 태양 위치, 달의 위상 |

태양 위치·고도, 일출·일몰 시각, 달의 위상은 시계의 마지막 확인 위치(활동 GPS 또는 날씨 관측 위치, 없으면 서울 기준)를 바탕으로 시계 안에서 직접 계산합니다(`app/source/AstroCalc.mc`).

## 호환 기기

Connect IQ SDK 9.3.0으로 **454×454 원형 AMOLED, 시계판 메모리 131,072B, CIQ 5.1 이상** 기기만 빌드·확인했습니다.

`approachs7047mm`, `approachs7247mm`, `d2mach2`, `d2mach2pro`,
`descentmk351mm`, `epix2pro51mm`, `fenix847mm`, `fenix8pro47mm`,
`fenix947mm`, `fenix9pro47mm`, `fr57047mm`, `fr965`, `fr970`, `marq3`,
`venu3`, `venu445mm`

16종 모두 오류 없이 컴파일됩니다. 배경 이미지는 454×454로 미리 구워져 있어, 다른 해상도 기기에 쓰려면 `tools/bake_assets.py`로 배경을 다시 굽고 렌더러의 픽셀 좌표를 조정해야 합니다.

[Garmin Connect IQ 스토어](https://apps.garmin.com/ko-KR/apps/08d43ce9-0072-4843-b436-04364d5e0ea1)에서 무료로 설치할 수 있습니다. 자유롭게 포크해 다른 기기에 맞추거나 직접 빌드해 사용해도 됩니다.

## 빌드

```sh
# 개발자 키: Connect IQ 문서 참고 (openssl genrsa / pkcs8 -outform DER)
monkeyc -f app/monkey.jungle -d fenix847mm -o build/korean-time.prg -y developer_key.der
```

수동 설치(사이드로드): USB(MTP)로 시계를 연결해 `.prg` 파일을 `GARMIN/Apps` 폴더에 복사합니다.

## 구성

```
app/       Connect IQ 앱 (Monkey C 소스, 구운 리소스, manifest)
tools/     bake_assets.py    – SVG 시안을 454×454 RGB565 디더링 PNG와 비트맵 글꼴로 변환
           render_preview.py – 태양 궤적·날짜 미리보기 및 확인 도구
mock/      리소스를 굽는 원본 SVG 시안 생성 스크립트
preview/   미리보기 화면
```

리소스를 다시 구우려면 Python 3(Pillow, NumPy), 헤드리스 Chrome/Chromium(기본 경로에 없으면 `CHROME` 환경변수 지정), 그리고 [FONTS.md](FONTS.md)에 적힌 글꼴이 필요합니다.

## 라이선스

MIT — 소스 코드, 스크립트, 모든 이미지(배경·스프라이트·비트맵 글꼴·미리보기)에 적용됩니다. 자세한 내용은 [LICENSE](LICENSE), 글꼴 고지는 [FONTS.md](FONTS.md)를 참고하세요.
