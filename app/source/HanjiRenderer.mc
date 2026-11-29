import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.Time.Gregorian;
import Toybox.WatchUi;

module HanjiRenderer {

    const C = 227.0f;
    const COLOR_ORANGE = 0xF0501E;
    const COLOR_INK = 0x1F2328;
    const COLOR_INK_L = 0x3A4049;
    const COLOR_INK_D = 0x1F2328;
    const COLOR_STEEL = 0xC9CED6;
    const COLOR_RIDGE = 0x8A9098;
    const COLOR_CAP_EDGE = 0x5E636B;
    const COLOR_SEAL_TEXT = 0xFBF3EA;

    // 족자 좌표 (시안 gen_hanji.py 기준)
    const SCROLL_CX = 305;
    const SCROLL_TOP = 161;

    // 주홍 낙관 중심 좌표
    const SEAL_NX = 160;
    const SEAL_NY = 277;

    // Gregorian.Info.day_of_week: 1=일, 2=월, ..., 7=토
    const WD_CHARS = [ "일", "월", "화", "수", "목", "금", "토" ];

    // 비녀형 시침 반쪽 다각형 (length=114, bud_w=8.8, shaft_w=4.3, shaft_ratio=0.58, tail=12)
    const HOUR_HALF = [
        [ 0.0f, 12.0f ], [ 4.3f, 12.0f ], [ 4.3f, -66.12f ],
        [ 6.9f, -63.12f ], [ 6.9f, -69.12f ], [ 1.6f, -70.12f ],
        [ 3.44f, -73.78f ], [ 5.55f, -77.43f ], [ 6.86f, -81.09f ],
        [ 7.43f, -84.75f ], [ 7.27f, -88.40f ], [ 6.48f, -92.06f ],
        [ 5.16f, -95.72f ], [ 3.44f, -99.37f ], [ 1.47f, -103.03f ],
        [ 1.20f, -106.69f ], [ 1.20f, -110.34f ], [ 0.0f, -114.0f ]
    ];

    // 비녀형 분침 반쪽 다각형 (length=180, bud_w=5.8, shaft_w=3.1, shaft_ratio=0.64, tail=14)
    const MIN_HALF = [
        [ 0.0f, 14.0f ], [ 3.1f, 14.0f ], [ 3.1f, -115.20f ],
        [ 5.7f, -112.20f ], [ 5.7f, -118.20f ], [ 1.6f, -119.20f ],
        [ 2.27f, -124.27f ], [ 3.66f, -129.33f ], [ 4.52f, -134.40f ],
        [ 4.89f, -139.47f ], [ 4.79f, -144.53f ], [ 4.27f, -149.60f ],
        [ 3.40f, -154.67f ], [ 2.27f, -159.73f ], [ 1.20f, -164.80f ],
        [ 1.20f, -169.87f ], [ 1.20f, -174.93f ], [ 0.0f, -180.0f ]
    ];

    const SEC_POLY = [
        [ -0.8f, 24.0f ], [ 0.8f, 24.0f ],
        [ 0.8f, -183.0f ], [ -0.8f, -183.0f ]
    ];

    function timeWordChars(nowMin as Number, srMin as Number, ssMin as Number) as Array<String> {
        if (nowMin < srMin + 30) {
            return [ "새", "벽", "녘" ];
        }
        if (nowMin < 660) {
            return [ "아", "침" ];
        }
        if (nowMin < ssMin - 90) {
            return [ "한", "낮" ];
        }
        if (nowMin < ssMin + 30) {
            return [ "해", "거", "름" ];
        }
        if (nowMin < 1320) {
            return [ "저", "녁" ];
        }
        return [ "한", "밤" ];
    }

    function drawBinyeoHand(
        dc as Dc,
        halfPts as Array<Array<Float>>,
        angleDeg as Float,
        tail as Float,
        tipLen as Float,
        beadR as Float
    ) as Void {
        DrawUtil.drawTwoToneSymPoly(
            dc, halfPts, C, C, angleDeg,
            COLOR_INK_L, COLOR_INK_D, COLOR_STEEL, 2
        );

        var p0 = DrawUtil.rotatePoint(0.0f, tail, C, C, angleDeg);
        var p1 = DrawUtil.rotatePoint(0.0f, -tipLen + 3.0f, C, C, angleDeg);
        dc.setColor(COLOR_RIDGE, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawLine(p0[0], p0[1], p1[0], p1[1]);

        if (beadR > 0.0f) {
            var bc = DrawUtil.rotatePoint(0.0f, tail + beadR, C, C, angleDeg);
            var r = Math.round(beadR.toDouble()).toNumber();
            dc.setColor(COLOR_INK_D, Graphics.COLOR_TRANSPARENT);
            dc.fillCircle(bc[0], bc[1], r);
            dc.setColor(COLOR_STEEL, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(1);
            dc.drawCircle(bc[0], bc[1], r);
        }
    }

    function draw(
        dc as Dc,
        localInfo as Gregorian.Info,
        srMin as Number,
        ssMin as Number,
        showSecond as Boolean,
        fontWd as FontResource,
        fontDig as FontResource,
        fontSeal as FontResource
    ) as Void {
        var h = localInfo.hour;
        var m = localInfo.min;
        var s = localInfo.sec;
        var ha = ((h % 12) * 30.0f) + (m * 0.5f);
        var ma = (m * 6.0f) + (s * 0.1f);
        var sa = s * 6.0f;

        // 족자 요일·날짜 (먹색 세로쓰기)
        var wdIdx = (localInfo.day_of_week - 1) % 7;
        if (wdIdx < 0) {
            wdIdx += 7;
        }
        var d0 = (localInfo.day / 10).toString();
        var d1 = (localInfo.day % 10).toString();
        dc.setColor(COLOR_INK, Graphics.COLOR_TRANSPARENT);
        dc.drawText(SCROLL_CX, SCROLL_TOP + 11, fontWd, WD_CHARS[wdIdx], Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(SCROLL_CX, SCROLL_TOP + 44, fontDig, d0, Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(SCROLL_CX, SCROLL_TOP + 72, fontDig, d1, Graphics.TEXT_JUSTIFY_CENTER);

        // 시간대 주홍 낙관
        var nowMin = h * 60 + m;
        var word = timeWordChars(nowMin, srMin, ssMin);
        var n = word.size();
        var cs = 20.0f;
        var gap = 2.5f;
        var pad = 5.0f;
        var sw = 30;
        var sh = Math.round((pad * 2.0f + cs * n + gap * (n - 1)).toDouble()).toNumber();
        var rx = SEAL_NX - (sw / 2);
        var ry = SEAL_NY - (sh / 2);

        dc.setColor(COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.fillRoundedRectangle(rx, ry, sw, sh, 3);
        dc.setColor(COLOR_SEAL_TEXT, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawRoundedRectangle(rx + 3, ry + 3, sw - 6, sh - 6, 2);

        for (var j = 0; j < n; j++) {
            var cy = Math.round((SEAL_NY - (sh / 2.0f) + pad + j * (cs + gap)).toDouble()).toNumber();
            dc.drawText(SEAL_NX, cy, fontSeal, word[j], Graphics.TEXT_JUSTIFY_CENTER);
        }

        // 시침·분침
        drawBinyeoHand(dc, HOUR_HALF, ha, 12.0f, 114.0f, 3.4f);
        drawBinyeoHand(dc, MIN_HALF, ma, 14.0f, 180.0f, 0.0f);

        // 초침 (저전력 상태에서는 숨김)
        if (showSecond) {
            var secPts = DrawUtil.rotatePoints(SEC_POLY, C, C, sa, false);
            var tailPt = DrawUtil.rotatePoint(0.0f, 24.0f, C, C, sa);
            dc.setColor(COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
            dc.fillPolygon(secPts as Array<[Numeric, Numeric]>);
            dc.fillCircle(tailPt[0], tailPt[1], 3);
        }

        // 중심 축 캡
        dc.setColor(COLOR_STEEL, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(227, 227, 6);
        dc.setColor(COLOR_CAP_EDGE, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawCircle(227, 227, 6);
        dc.setColor(COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(227, 227, 2);
    }
}
