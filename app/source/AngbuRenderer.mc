import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.Time.Gregorian;
import Toybox.WatchUi;

module AngbuRenderer {

    const C = 227.0f;
    const CD = 227.0d;
    const R = 164.0d;
    const SIN_E = 0.8480480961564260d;
    const COS_E = 0.5299192642332049d;
    const RY = 139.07988776965386d;
    const H0 = 6.0d;
    const H1 = 18.0d;
    const ARC_STEPS = 48;
    const SUN_R = 6.5d;

        const COLOR_ORANGE = 0xF0501E;
    const COLOR_NICKEL_L = 0xF2EFE6;
    const COLOR_NICKEL_D = 0x7A766B;
    const COLOR_HAND_EDGE = 0x0C0A07;
    const COLOR_RIDGE = 0xD3D1CB;
    const COLOR_CAP_EDGE = 0x3A352C;
    const COLOR_BOWL_MID = 0x261E15;
    const COLOR_SUN_EDGE = 0x1A140C;

    // 구면 투영 알파 비트맵 화면 좌상단 오프셋 [x, y]
    // 요일 (0=일, 1=월, 2=화, 3=수, 4=목, 5=금, 6=토)
    const WD_POS = [
        [ 248, 301 ], [ 248, 300 ], [ 247, 301 ], [ 248, 302 ], [ 248, 300 ], [ 248, 300 ], [ 248, 300 ]
    ];
    // 날짜 십의 자리 (0~3)
    const D10_POS = [
        [ 241, 326 ], [ 245, 327 ], [ 240, 326 ], [ 242, 325 ]
    ];
    // 날짜 일의 자리 (0~9)
    const D01_POS = [
        [ 257, 324 ], [ 261, 325 ], [ 256, 324 ], [ 257, 323 ], [ 256, 320 ], [ 257, 323 ], [ 257, 324 ], [ 258, 323 ], [ 257, 324 ], [ 257, 324 ]
    ];
    // 시간대 낙관 (0=새벽녘, 1=아침, 2=한낮, 3=해거름, 4=저녁, 5=한밤)
    const SEAL_POS = [
        [ 178, 292 ], [ 178, 302 ], [ 178, 302 ], [ 178, 292 ], [ 178, 302 ], [ 178, 302 ]
    ];

    // 해 고도별 색 보간 정지점 (고도 도, R, G, B)
    const SUN_STOP_ALT = [ 0.0d, 10.0d, 30.0d, 50.0d, 76.0d ];
    const SUN_STOP_R = [ 0xD9, 0xE3, 0xEB, 0xF0, 0xF6 ];
    const SUN_STOP_G = [ 0x85, 0xA5, 0xC1, 0xD8, 0xED ];
    const SUN_STOP_B = [ 0x3A, 0x50, 0x70, 0x9A, 0xCF ];

    // 백동 비녀 시침 반쪽 다각형 (length=118, bud_w=8.6, shaft_w=4.1, shaft_ratio=0.57, tail=12)
    const HOUR_HALF = [
        [ 0.0f, 12.0f ], [ 4.1f, 12.0f ], [ 4.1f, -67.26f ],
        [ 6.7f, -64.26f ], [ 6.7f, -70.26f ], [ 1.6f, -71.26f ],
        [ 3.36f, -75.15f ], [ 5.42f, -79.05f ], [ 6.71f, -82.94f ],
        [ 7.26f, -86.84f ], [ 7.11f, -90.73f ], [ 6.33f, -94.63f ],
        [ 5.04f, -98.53f ], [ 3.36f, -102.42f ], [ 1.43f, -106.31f ],
        [ 1.20f, -110.21f ], [ 1.20f, -114.10f ], [ 0.0f, -118.0f ]
    ];

    // 백동 비녀 분침 반쪽 다각형 (length=200, bud_w=5.6, shaft_w=2.9, shaft_ratio=0.62, tail=14)
    const MIN_HALF = [
        [ 0.0f, 14.0f ], [ 2.9f, 14.0f ], [ 2.9f, -124.0f ],
        [ 5.5f, -121.0f ], [ 5.5f, -127.0f ], [ 1.6f, -128.0f ],
        [ 2.19f, -134.0f ], [ 3.53f, -140.0f ], [ 4.37f, -146.0f ],
        [ 4.73f, -152.0f ], [ 4.63f, -158.0f ], [ 4.12f, -164.0f ],
        [ 3.28f, -170.0f ], [ 2.19f, -176.0f ], [ 1.20f, -182.0f ],
        [ 1.20f, -188.0f ], [ 1.20f, -194.0f ], [ 0.0f, -200.0f ]
    ];

    const SEC_POLY = [
        [ -0.85f, 24.0f ], [ 0.85f, 24.0f ],
        [ 0.85f, -205.0f ], [ -0.85f, -205.0f ]
    ];

    function timeWordIndex(nowMin as Number, srMin as Number, ssMin as Number) as Number {
        if (nowMin < srMin + 30) {
            return 0;
        }
        if (nowMin < 660) {
            return 1;
        }
        if (nowMin < ssMin - 90) {
            return 2;
        }
        if (nowMin < ssMin + 30) {
            return 3;
        }
        if (nowMin < 1320) {
            return 4;
        }
        return 5;
    }

    function shadow3(hr as Double, decDeg as Double, sinPhi as Double, cosPhi as Double) as Array<Double> {
        var ha = Math.toRadians((hr - 12.0d) * 15.0d);
        var d = Math.toRadians(decDeg);
        var sinD = Math.sin(d);
        var cosD = Math.cos(d);
        var sinH = Math.sin(ha);
        var cosH = Math.cos(ha);
        var svx = -cosD * sinH;
        var svy = sinD * cosPhi - cosD * cosH * sinPhi;
        var svz = sinD * sinPhi + cosD * cosH * cosPhi;
        return [ -R * svx, -R * svy, -R * svz ];
    }

    function isVisible(p as Array<Double>) as Boolean {
        return (p[1] * (-COS_E) + p[2] * SIN_E) < 0.0d;
    }

    function project2d(p as Array<Double>) as Array<Double> {
        return [
            CD + p[0],
            CD - (p[1] * SIN_E + p[2] * COS_E)
        ];
    }

    function insideRim(x as Double, y as Double, shrink as Double) as Boolean {
        var rx = R - shrink;
        var ry = RY - shrink;
        var dx = (x - CD) / rx;
        var dy = (y - CD) / ry;
        return (dx * dx + dy * dy) <= 1.0d;
    }

    function sunColor(altDeg as Double) as Number {
        var alt = altDeg;
        if (alt < 0.0d) {
            alt = 0.0d;
        } else if (alt > 76.0d) {
            alt = 76.0d;
        }
        var n = SUN_STOP_ALT.size();
        for (var i = 0; i < n - 1; i++) {
            var a0 = SUN_STOP_ALT[i];
            var a1 = SUN_STOP_ALT[i + 1];
            if (alt <= a1) {
                var t = (alt - a0) / (a1 - a0);
                var r = Math.round(SUN_STOP_R[i] + (SUN_STOP_R[i + 1] - SUN_STOP_R[i]) * t).toNumber();
                var g = Math.round(SUN_STOP_G[i] + (SUN_STOP_G[i + 1] - SUN_STOP_G[i]) * t).toNumber();
                var b = Math.round(SUN_STOP_B[i] + (SUN_STOP_B[i + 1] - SUN_STOP_B[i]) * t).toNumber();
                return (r << 16) | (g << 8) | b;
            }
        }
        return 0xF6EDCF;
    }

    function blendRgb(fg as Number, bg as Number, alpha as Double) as Number {
        var fr = (fg >> 16) & 0xFF;
        var fg2 = (fg >> 8) & 0xFF;
        var fb = fg & 0xFF;
        var br = (bg >> 16) & 0xFF;
        var bg2 = (bg >> 8) & 0xFF;
        var bb = bg & 0xFF;
        var inv = 1.0d - alpha;
        var r = Math.round(fr * alpha + br * inv).toNumber();
        var g = Math.round(fg2 * alpha + bg2 * inv).toNumber();
        var b = Math.round(fb * alpha + bb * inv).toNumber();
        return (r << 16) | (g << 8) | b;
    }

    function drawSunArcAndMarker(
        dc as Dc,
        decDeg as Double,
        hr as Double,
        altDeg as Double,
        latDeg as Double
    ) as Void {
        if (hr < H0 || hr > H1 || altDeg <= 0.0d) {
            return;
        }
        var phiRad = Math.toRadians(latDeg);
        var sinPhi = Math.sin(phiRad);
        var cosPhi = Math.cos(phiRad);
        var pSun = shadow3(hr, decDeg, sinPhi, cosPhi);
        if (!isVisible(pSun)) {
            return;
        }
        var sp = project2d(pSun);
        var sx = sp[0];
        var sy = sp[1];
        if (!insideRim(sx, sy, 0.5d)) {
            return;
        }

        var sc = sunColor(altDeg);
        var arcCol = blendRgb(sc, COLOR_BOWL_MID, 0.75d);

        // 오늘 적위 원호 (먼 벽에 맺히고 테두리 안쪽인 점만 연결)
        dc.setColor(arcCol, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(2);
        var hasPrev = false;
        var prevX = 0;
        var prevY = 0;
        for (var i = 0; i <= ARC_STEPS; i++) {
            var t = H0 + (H1 - H0) * i.toDouble() / ARC_STEPS.toDouble();
            var p = shadow3(t, decDeg, sinPhi, cosPhi);
            if (isVisible(p)) {
                var pt = project2d(p);
                if (insideRim(pt[0], pt[1], 0.0d)) {
                    var ix = Math.round(pt[0]).toNumber();
                    var iy = Math.round(pt[1]).toNumber();
                    if (hasPrev) {
                        dc.drawLine(prevX, prevY, ix, iy);
                    }
                    prevX = ix;
                    prevY = iy;
                    hasPrev = true;
                } else {
                    hasPrev = false;
                }
            } else {
                hasPrev = false;
            }
        }

        drawSunBold(dc, sx, sy, SUN_R, sc, COLOR_SUN_EDGE);
    }

    // 작은 화면용 해: 쐐기 빛살 16개(긴 8, 짧은 8) + 원판. 밑동이 넓어 실물 크기에서도 빛살이 보인다.
    function drawSunBold(dc as Dc, sx as Double, sy as Double, r as Double, fill as Number, edge as Number) as Void {
        dc.setColor(fill, Graphics.COLOR_TRANSPARENT);
        for (var k = 0; k < 16; k++) {
            var a = Math.PI * k.toDouble() / 8.0d;
            var isLong = (k % 2 == 0);
            var r1 = r * 1.25d;
            var r2 = r * (isLong ? 2.55d : 1.85d);
            var hw = isLong ? 1.7d : 1.25d;
            var ca = Math.cos(a);
            var sa = Math.sin(a);
            var bx = sx + r1 * sa;
            var by = sy - r1 * ca;
            var pts = [
                [ bx - ca * hw, by - sa * hw ],
                [ sx + r2 * sa, sy - r2 * ca ],
                [ bx + ca * hw, by + sa * hw ]
            ];
            dc.fillPolygon(pts as Array<[Numeric, Numeric]>);
        }
        var cx = Math.round(sx).toNumber();
        var cy = Math.round(sy).toNumber();
        var discR = Math.round(r).toNumber();
        dc.fillCircle(cx, cy, discR);
        dc.setColor(edge, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawCircle(cx, cy, discR);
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
            COLOR_NICKEL_L, COLOR_NICKEL_D, COLOR_HAND_EDGE, 2
        );

        var p0 = DrawUtil.rotatePoint(0.0f, tail, C, C, angleDeg);
        var p1 = DrawUtil.rotatePoint(0.0f, -tipLen + 3.0f, C, C, angleDeg);
        dc.setColor(COLOR_RIDGE, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawLine(p0[0], p0[1], p1[0], p1[1]);

        if (beadR > 0.0f) {
            var bc = DrawUtil.rotatePoint(0.0f, tail + beadR, C, C, angleDeg);
            var r = Math.round(beadR.toDouble()).toNumber();
            dc.setColor(COLOR_NICKEL_D, Graphics.COLOR_TRANSPARENT);
            dc.fillCircle(bc[0], bc[1], r);
            dc.setColor(COLOR_HAND_EDGE, Graphics.COLOR_TRANSPARENT);
            dc.setPenWidth(1);
            dc.drawCircle(bc[0], bc[1], r);
        }
    }

    function draw(
        dc as Dc,
        localInfo as Gregorian.Info,
        decDeg as Double,
        altDeg as Double,
        latDeg as Double,
        showSecond as Boolean,
        wdIdx as Number,
        bmpWd as BitmapResource?,
        d10 as Number,
        bmpD10 as BitmapResource?,
        d01 as Number,
        bmpD01 as BitmapResource?,
        sealIdx as Number,
        bmpSeal as BitmapResource?
    ) as Void {
        var h = localInfo.hour;
        var m = localInfo.min;
        var s = localInfo.sec;
        var ha = ((h % 12) * 30.0f) + (m * 0.5f);
        var ma = (m * 6.0f) + (s * 0.1f);
        var sa = s * 6.0f;

        // 오늘 해 원호·해 표지
        var hr = h.toDouble() + (m.toDouble() / 60.0d) + (s.toDouble() / 3600.0d);
        drawSunArcAndMarker(dc, decDeg, hr, altDeg, latDeg);

        // 요일·날짜 구면 비트맵
        if (bmpWd != null) {
            var wp = WD_POS[wdIdx];
            dc.drawBitmap(wp[0], wp[1], bmpWd);
        }
        if (bmpD10 != null) {
            var p10 = D10_POS[d10];
            dc.drawBitmap(p10[0], p10[1], bmpD10);
        }
        if (bmpD01 != null) {
            var p01 = D01_POS[d01];
            dc.drawBitmap(p01[0], p01[1], bmpD01);
        }

        // 시간대 낙관 구면 비트맵
        if (bmpSeal != null) {
            var sp = SEAL_POS[sealIdx];
            dc.drawBitmap(sp[0], sp[1], bmpSeal);
        }

        // 시침·분침 (백동 비녀)
        drawBinyeoHand(dc, HOUR_HALF, ha, 12.0f, 118.0f, 3.3f);
        drawBinyeoHand(dc, MIN_HALF, ma, 14.0f, 200.0f, 0.0f);

        // 초침 (저전력 상태에서는 숨김)
        if (showSecond) {
            var secPts = DrawUtil.rotatePoints(SEC_POLY, C, C, sa, false);
            var tailPt = DrawUtil.rotatePoint(0.0f, 24.0f, C, C, sa);
            dc.setColor(COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
            dc.fillPolygon(secPts as Array<[Numeric, Numeric]>);
            dc.fillCircle(tailPt[0], tailPt[1], 3);
        }

        // 중심 축 캡
        dc.setColor(COLOR_NICKEL_L, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(227, 227, 6);
        dc.setColor(COLOR_CAP_EDGE, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(1);
        dc.drawCircle(227, 227, 6);
        dc.setColor(COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(227, 227, 2);
    }
}
