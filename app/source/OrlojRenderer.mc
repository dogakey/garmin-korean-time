import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.Time.Gregorian;
import Toybox.WatchUi;

module OrlojRenderer {

    const C = 227.0f;
        const COLOR_ORANGE = 0xF0501E;
    const COLOR_GOLD_L = 0xF2DC97;
    const COLOR_GOLD_D = 0xB4893A;
    const COLOR_GOLD_LINE = 0xC9A55A;
    const COLOR_SUN_WIN = 0x060D26;
    const COLOR_SUN_NIGHT = 0x3A2E14;
    const COLOR_GOLD_EDGE = 0x1A1204;
    const COLOR_SUN_EDGE = 0x2B1F06;
    const COLOR_IVORY = 0xF1E6B8;
    const COLOR_SAT_BLUE = 0x8CB8FF;
    const COLOR_SUN_RED = 0xFF7A6B;

    // 6시 달 위상 중심 (36x36 비트맵 좌상단 209, 293)
    const MOON_X = 209;
    const MOON_Y = 293;

    // 3시 요일·날짜 창 (wx=263, wy=204, ww=80, wh=46)
    const WIN_WD_CX = 280;
    const WIN_DAY_CX = 320;
    const WIN_CY = 227;

    const WD_CHARS = [ "일", "월", "화", "수", "목", "금", "토" ];

    // 시침 다각형 (시안 gen_orloj63.py 기준)
    const HOUR_STEM = [
        [ 0.0f, 22.0f ], [ 3.2f, 18.0f ], [ 2.6f, -58.0f ], [ 0.0f, -58.0f ]
    ];
    const HOUR_TIP = [
        [ 0.0f, -75.0f ], [ 5.2f, -82.0f ], [ 0.0f, -124.0f ]
    ];

    // 분침 다각형
    const MIN_STEM = [
        [ 0.0f, 28.0f ], [ 3.2f, 24.0f ], [ 1.5f, -100.0f ], [ 0.0f, -100.0f ]
    ];
    const MIN_DIAMOND = [
        [ 0.0f, -98.0f ], [ 6.0f, -111.0f ], [ 0.0f, -124.0f ]
    ];
    const MIN_TIP = [
        [ 0.0f, -122.0f ], [ 1.4f, -126.0f ], [ 0.0f, -170.0f ]
    ];

    // 초침 다각형
    const SEC_BAR = [
        [ -1.2f, 52.0f ], [ 1.2f, 52.0f ], [ 1.2f, -176.0f ], [ -1.2f, -176.0f ]
    ];
    const SEC_TAIL = [
        [ -3.0f, 52.0f ], [ 3.0f, 52.0f ], [ 3.0f, 18.0f ], [ -3.0f, 18.0f ]
    ];

    function draw(
        dc as Dc,
        localInfo as Gregorian.Info,
        sunLongDeg as Double,
        sunAltDeg as Double,
        moonBmp as BitmapResource?,
        showSecond as Boolean,
        fontWd as FontResource,
        fontDig as FontResource
    ) as Void {
        var h = localInfo.hour;
        var m = localInfo.min;
        var s = localInfo.sec;
        var ha = ((h % 12) * 30.0f) + (m * 0.5f);
        var ma = (m * 6.0f) + (s * 0.1f);
        var sa = s * 6.0f;

        // 6시 달 위상 비트맵
        if (moonBmp != null) {
            dc.drawBitmap(MOON_X, MOON_Y, moonBmp);
        }

        // 3시 요일·날짜 창 (토 파랑, 일 빨강, 평일 상아색)
        var dow = localInfo.day_of_week;
        var wdIdx = (dow - 1) % 7;
        if (wdIdx < 0) {
            wdIdx += 7;
        }
        var wdColor = COLOR_IVORY;
        if (dow == 7) {
            wdColor = COLOR_SAT_BLUE;
        } else if (dow == 1) {
            wdColor = COLOR_SUN_RED;
        }
        dc.setColor(wdColor, Graphics.COLOR_TRANSPARENT);
        dc.drawText(
            WIN_WD_CX, WIN_CY, fontWd, WD_CHARS[wdIdx],
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER
        );
        dc.setColor(COLOR_IVORY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(
            WIN_DAY_CX, WIN_CY, fontDig, localInfo.day.toString(),
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER
        );

        // 태양 표시: 숫자 띠 바깥 눈금 위(r=172) 남색 원창 안의 쐐기 빛살 해. 하지=90도를 12시에 둔다.
        // 낮에는 해 높이 색, 해가 진 뒤에는 속이 어두운 해.
        var sunScreenDeg = AstroCalc.normDeg(sunLongDeg - 90.0d);
        var sunRad = Math.toRadians(sunScreenDeg);
        var sxd = 227.0d + 172.0d * Math.sin(sunRad);
        var syd = 227.0d - 172.0d * Math.cos(sunRad);
        var sx = Math.round(sxd).toNumber();
        var sy = Math.round(syd).toNumber();
        dc.setColor(COLOR_SUN_WIN, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(sx, sy, 13);
        dc.setColor(COLOR_GOLD_LINE, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawCircle(sx, sy, 13);
        if (sunAltDeg > 0.0d) {
            AngbuRenderer.drawSunBold(dc, sxd, syd, 5.0d, AngbuRenderer.sunColor(sunAltDeg), COLOR_SUN_EDGE);
        } else {
            AngbuRenderer.drawSunBold(dc, sxd, syd, 5.0d, COLOR_SUN_NIGHT, COLOR_GOLD_D);
        }

        // 시침 (줄기 + 고리 + 창끝)
        DrawUtil.drawTwoToneSymPoly(dc, HOUR_STEM, C, C, ha, COLOR_GOLD_L, COLOR_GOLD_D, COLOR_GOLD_EDGE, 2);
        DrawUtil.drawTwoToneRing(dc, -67.0f, 8, 4, C, C, ha, COLOR_GOLD_L, COLOR_GOLD_D, COLOR_GOLD_EDGE);
        DrawUtil.drawTwoToneSymPoly(dc, HOUR_TIP, C, C, ha, COLOR_GOLD_L, COLOR_GOLD_D, COLOR_GOLD_EDGE, 2);

        // 분침 (줄기 + 마름모 + 끝 + 꼬리 고리)
        DrawUtil.drawTwoToneSymPoly(dc, MIN_STEM, C, C, ma, COLOR_GOLD_L, COLOR_GOLD_D, COLOR_GOLD_EDGE, 2);
        DrawUtil.drawTwoToneSymPoly(dc, MIN_DIAMOND, C, C, ma, COLOR_GOLD_L, COLOR_GOLD_D, COLOR_GOLD_EDGE, 2);
        DrawUtil.drawTwoToneSymPoly(dc, MIN_TIP, C, C, ma, COLOR_GOLD_L, COLOR_GOLD_D, COLOR_GOLD_EDGE, 2);
        DrawUtil.drawTwoToneRing(dc, 20.0f, 5, 3, C, C, ma, COLOR_GOLD_L, COLOR_GOLD_D, COLOR_GOLD_EDGE);

        // 초침 (저전력 상태에서는 숨김)
        if (showSecond) {
            var barPts = DrawUtil.rotatePoints(SEC_BAR, C, C, sa, false);
            var tailPts = DrawUtil.rotatePoints(SEC_TAIL, C, C, sa, false);
            var lolliPt = DrawUtil.rotatePoint(0.0f, -108.0f, C, C, sa);
            dc.setColor(COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
            dc.fillPolygon(barPts as Array<[Numeric, Numeric]>);
            dc.fillPolygon(tailPts as Array<[Numeric, Numeric]>);
            dc.fillCircle(lolliPt[0], lolliPt[1], 5);
            dc.setColor(COLOR_IVORY, Graphics.COLOR_TRANSPARENT);
            dc.fillCircle(lolliPt[0], lolliPt[1], 2);
        }

        // 중심 축 캡
        dc.setColor(COLOR_GOLD_D, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(227, 227, 9);
        dc.setColor(COLOR_GOLD_EDGE, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawCircle(227, 227, 9);
        dc.setColor(COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(227, 227, 4);
    }
}
