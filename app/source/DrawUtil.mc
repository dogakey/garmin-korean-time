import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;

module DrawUtil {

    // 시계 방향 각도(12시=0도)로 점 목록을 회전 변환
    function rotatePoints(
        pts as Array<Array<Float>>,
        cx as Float,
        cy as Float,
        angleDeg as Float,
        mirrorX as Boolean
    ) as Array<Array<Number>> {
        var rad = Math.toRadians(angleDeg.toDouble());
        var cosA = Math.cos(rad);
        var sinA = Math.sin(rad);
        var n = pts.size();
        var out = new Array<Array<Number>>[n];
        for (var i = 0; i < n; i++) {
            var px = pts[i][0].toDouble();
            if (mirrorX) {
                px = -px;
            }
            var py = pts[i][1].toDouble();
            var rx = Math.round(cx.toDouble() + px * cosA - py * sinA).toNumber();
            var ry = Math.round(cy.toDouble() + px * sinA + py * cosA).toNumber();
            out[i] = [ rx, ry ];
        }
        return out;
    }

    function rotatePoint(
        px as Float,
        py as Float,
        cx as Float,
        cy as Float,
        angleDeg as Float
    ) as Array<Number> {
        var rad = Math.toRadians(angleDeg.toDouble());
        var cosA = Math.cos(rad);
        var sinA = Math.sin(rad);
        var rx = Math.round(cx.toDouble() + px.toDouble() * cosA - py.toDouble() * sinA).toNumber();
        var ry = Math.round(cy.toDouble() + px.toDouble() * sinA + py.toDouble() * cosA).toNumber();
        return [ rx, ry ];
    }

    function drawPolyOutline(dc as Dc, pts as Array<Array<Number>>, color as Number, penWidth as Number) as Void {
        var n = pts.size();
        if (n < 2) {
            return;
        }
        dc.setColor(color, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(penWidth);
        for (var i = 0; i < n; i++) {
            var next = (i + 1) % n;
            dc.drawLine(pts[i][0], pts[i][1], pts[next][0], pts[next][1]);
        }
    }

    // 좌우 대칭 반쪽 좌표(x >= 0)로 외곽선 + 2톤 다각형 그리기
    function drawTwoToneSymPoly(
        dc as Dc,
        halfPts as Array<Array<Float>>,
        cx as Float,
        cy as Float,
        angleDeg as Float,
        colorLeft as Number,
        colorRight as Number,
        outlineColor as Number,
        outlineWidth as Number
    ) as Void {
        var leftPts = rotatePoints(halfPts, cx, cy, angleDeg, true);
        var rightPts = rotatePoints(halfPts, cx, cy, angleDeg, false);

        if (outlineWidth > 0) {
            var n = halfPts.size();
            var full = new Array<Array<Number>>[n * 2];
            for (var i = 0; i < n; i++) {
                full[i] = leftPts[i];
                full[n + i] = rightPts[n - 1 - i];
            }
            drawPolyOutline(dc, full, outlineColor, outlineWidth);
        }

        dc.setColor(colorLeft, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon(leftPts as Array<[Numeric, Numeric]>);
        dc.setColor(colorRight, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon(rightPts as Array<[Numeric, Numeric]>);
    }

    // 회전축 상의 2톤 고리(테두리 + 좌우 2톤 원호)
    function drawTwoToneRing(
        dc as Dc,
        localY as Float,
        radius as Number,
        strokeW as Number,
        cx as Float,
        cy as Float,
        angleDeg as Float,
        colorLeft as Number,
        colorRight as Number,
        outlineColor as Number
    ) as Void {
        var center = rotatePoint(0.0f, localY, cx, cy, angleDeg);
        var rx = center[0];
        var ry = center[1];

        dc.setColor(outlineColor, Graphics.COLOR_TRANSPARENT);
        dc.setPenWidth(strokeW + 3);
        dc.drawCircle(rx, ry, radius);

        // dc.drawArc 각도는 3시=0도, 반시계 방향 증가
        var topArc = (90.0f - angleDeg).toNumber();
        var botArc = topArc + 180;

        dc.setPenWidth(strokeW);
        dc.setColor(colorLeft, Graphics.COLOR_TRANSPARENT);
        dc.drawArc(rx, ry, radius, Graphics.ARC_COUNTER_CLOCKWISE, topArc, botArc);
        dc.setColor(colorRight, Graphics.COLOR_TRANSPARENT);
        dc.drawArc(rx, ry, radius, Graphics.ARC_CLOCKWISE, topArc, botArc);
    }
}
