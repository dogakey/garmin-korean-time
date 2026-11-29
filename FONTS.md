# Fonts

No font files are distributed in this repository. Some glyphs were rendered
into images and bitmap fonts (`app/resources/fonts`, `app/resources/drawables`)
from the fonts below. Their licenses allow this kind of embedding.

| Font | Used for | License |
|---|---|---|
| Noto Serif CJK KR / Noto Sans CJK KR | Weekday glyphs on the Cheonmun face, labels | SIL Open Font License 1.1 |
| DejaVu Serif | Date digits on the Cheonmun face | Bitstream Vera / DejaVu license (free) |
| Song Myung | Labels in some mock-up sheets | SIL Open Font License 1.1 |

The weekday, digit, and seal glyphs on the Changho and Angbuilgu faces are
hand-drawn vector shapes (`mock/glyphs.py`) based on the Hunminjeongeum
haerye woodblock style, not taken from any font.

To re-run the bake scripts you need these fonts installed locally
(e.g. `fonts-noto-cjk`, `fonts-dejavu`).
