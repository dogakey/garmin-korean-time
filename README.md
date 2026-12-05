# Korean Time — Garmin Connect IQ watch face (454×454)

[한국어](README.ko.md) | **English**

Three watch faces inspired by traditional Korean timekeeping, in one Connect IQ
app. The face changes **every time you raise your wrist** in the order
Changho → Angbuilgu → Cheonmun.

![three faces](preview/three.png)

| Face | Idea |
|---|---|
| **창호 Changho** (window paper) | Hanji paper and lattice frame, a red seal showing the part of day (새벽녘·아침·한낮·해거름·저녁·한밤) |
| **앙부일구 Angbuilgu** (concave sundial) | The 15th-century bowl-shaped sundial seen from the south. Today's sun path and a sun marker coloured by solar altitude; the seal and date are warped onto the bowl surface. |
| **천문 Cheonmun** (astronomical dial) | 24 solar terms (절기) ring, sun position along the ecliptic in a navy window, moon phase |

Sun position, solar altitude, sunrise/sunset and moon phase are computed on the
watch (`app/source/AstroCalc.mc`) from the watch's last known location (activity GPS or weather observation; falls back to Seoul).

## Compatible devices

Built and checked with Connect IQ SDK 9.3.0 for **454×454 round AMOLED devices
with 131,072 B watch-face memory and CIQ 5.1+** only:

`approachs7047mm`, `approachs7247mm`, `d2mach2`, `d2mach2pro`,
`descentmk351mm`, `epix2pro51mm`, `fenix847mm`, `fenix8pro47mm`,
`fenix947mm`, `fenix9pro47mm`, `fr57047mm`, `fr965`, `fr970`, `marq3`,
`venu3`, `venu445mm`

All 16 compile without errors. The artwork is pre-rendered at 454×454, so other
screen sizes need the backgrounds re-baked (`tools/bake_assets.py`) and the
pixel coordinates in the renderers adjusted.

Available for free on the [Garmin Connect IQ Store](https://apps.garmin.com/apps/08d43ce9-0072-4843-b436-04364d5e0ea1).
Feel free to fork it, adapt it to other devices, or build your own version.

## Build

```sh
# developer key: see Connect IQ docs (openssl genrsa / pkcs8 -outform DER)
monkeyc -f app/monkey.jungle -d fenix847mm -o build/korean-time.prg -y developer_key.der
```

Sideload: copy the `.prg` to `GARMIN/Apps` on the watch over USB (MTP).

## Layout

```
app/       Connect IQ app (Monkey C source, baked resources, manifest)
tools/     bake_assets.py  – renders SVG mock-ups to 454×454 RGB565-dithered PNGs and bitmap fonts
           render_preview.py – previews / sanity checks for sun path and dates
mock/      SVG mock-up generators the assets are baked from
preview/   screenshots
```

Re-baking needs Python 3 with Pillow and NumPy, headless Chrome/Chromium
(for SVG rendering; set `CHROME` if it is not on the default path) and the
fonts listed in [FONTS.md](FONTS.md).

## License

MIT — the license covers everything in this repository: source code, scripts
and all images (backgrounds, sprites, bitmap fonts, previews). See [LICENSE](LICENSE). Font notices in
[FONTS.md](FONTS.md).
