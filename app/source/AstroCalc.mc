import Toybox.Activity;
import Toybox.Lang;
import Toybox.Math;
import Toybox.Position;
import Toybox.System;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.Weather;

module AstroCalc {

    const DEFAULT_LAT_DEG = 37.5665d;
    const DEFAULT_LON_DEG = 126.9780d;

    function julianDayFromEpoch(epochSec as Number) as Double {
        return (epochSec.toDouble() / 86400.0d) + 2440587.5d;
    }

    function normDeg(deg as Double) as Double {
        var r = deg - Math.floor(deg / 360.0d) * 360.0d;
        if (r < 0.0d) {
            r += 360.0d;
        }
        return r;
    }

    // 태양 황경 (도, 0=춘분, 90=하지, 180=추분, 270=동지)
    function sunLongitudeDeg(jd as Double) as Double {
        var n = jd - 2451545.0d;
        var l = 280.460d + 0.9856474d * n;
        var g = Math.toRadians(357.528d + 0.9856003d * n);
        return normDeg(l + 1.915d * Math.sin(g) + 0.020d * Math.sin(2.0d * g));
    }

    // 태양 적위 (도)
    function sunDeclinationDeg(sunLongDeg as Double) as Double {
        var epsRad = Math.toRadians(23.44d);
        var lamRad = Math.toRadians(sunLongDeg);
        var s = Math.sin(epsRad) * Math.sin(lamRad);
        if (s > 1.0d) {
            s = 1.0d;
        } else if (s < -1.0d) {
            s = -1.0d;
        }
        return Math.toDegrees(Math.asin(s));
    }

    // 태양 고도 (도, 경도 보정 평균 태양시)
    function sunAltitudeDeg(
        localHour as Double,
        decDeg as Double,
        latDeg as Double,
        lonDeg as Double,
        tzOffsetHours as Double
    ) as Double {
        var haRad = Math.toRadians((localHour + ((lonDeg - tzOffsetHours * 15.0d) / 15.0d) - 12.0d) * 15.0d);
        var latRad = Math.toRadians(latDeg);
        var decRad = Math.toRadians(decDeg);
        var sinAlt = Math.sin(latRad) * Math.sin(decRad)
                   + Math.cos(latRad) * Math.cos(decRad) * Math.cos(haRad);
        if (sinAlt > 1.0d) {
            sinAlt = 1.0d;
        } else if (sinAlt < -1.0d) {
            sinAlt = -1.0d;
        }
        return Math.toDegrees(Math.asin(sinAlt));
    }

    // 마지막 위치의 [위도, 경도] (도, 없으면 서울)
    function getLatLonDeg() as Array<Double> {
        var deg = getLocation().toDegrees();
        return [ deg[0].toDouble(), deg[1].toDouble() ];
    }

    // 달 위상 (0.0=삭, 0.5=망)
    function moonPhase(jd as Double) as Double {
        var p = (jd - 2451550.26d) / 29.530588853d;
        return p - Math.floor(p);
    }

    // 달 위상 그림 인덱스 (0~29)
    function moonPhaseIndex(jd as Double) as Number {
        var idx = Math.round(moonPhase(jd) * 30.0d).toNumber();
        return idx % 30;
    }

    // 마지막 위치 조회 (없으면 서울 좌표 반환)
    function getLocation() as Position.Location {
        var actInfo = Activity.getActivityInfo();
        if (actInfo != null && actInfo.currentLocation != null) {
            return actInfo.currentLocation as Position.Location;
        }
        if (Toybox has :Weather) {
            var cond = Weather.getCurrentConditions();
            if (cond != null && cond.observationLocationPosition != null) {
                return cond.observationLocationPosition as Position.Location;
            }
        }
        return new Position.Location({
            :latitude => DEFAULT_LAT_DEG,
            :longitude => DEFAULT_LON_DEG,
            :format => :degrees
        });
    }

    // 오늘의 [일출 분, 일몰 분] (현지 자정 기준 분)
    function getSunriseSunsetMinutes(now as Time.Moment, localInfo as Gregorian.Info) as Array<Number> {
        var loc = getLocation();

        // 기기 Weather API 지원 시 우선 사용
        if (Toybox has :Weather && Weather has :getSunrise && Weather has :getSunset) {
            var srMoment = Weather.getSunrise(loc, now);
            var ssMoment = Weather.getSunset(loc, now);
            if (srMoment != null && ssMoment != null) {
                var srInfo = Gregorian.info(srMoment, Time.FORMAT_SHORT);
                var ssInfo = Gregorian.info(ssMoment, Time.FORMAT_SHORT);
                return [
                    srInfo.hour * 60 + srInfo.min,
                    ssInfo.hour * 60 + ssInfo.min
                ];
            }
        }

        // NOAA 표준 일출·일몰 계산식
        var deg = loc.toDegrees();
        var latDeg = deg[0].toDouble();
        var lonDeg = deg[1].toDouble();
        var clock = System.getClockTime();
        var tzOffsetMin = clock.timeZoneOffset.toDouble() / 60.0d;
        return computeNoaaSunriseSunset(
            localInfo.year,
            localInfo.month,
            localInfo.day,
            latDeg,
            lonDeg,
            tzOffsetMin
        );
    }

    // 그레고리력 날짜(현지 정오)의 율리우스일 계산
    function julianDayNoon(year as Number, month as Number, day as Number, tzOffsetMin as Double) as Double {
        var y = year;
        var m = month;
        if (m <= 2) {
            y -= 1;
            m += 12;
        }
        var a = Math.floor(y.toDouble() / 100.0d);
        var b = 2.0d - a + Math.floor(a / 4.0d);
        var jd0 = Math.floor(365.25d * (y + 4716).toDouble())
                + Math.floor(30.6001d * (m + 1).toDouble())
                + day.toDouble() + b - 1524.5d;
        return jd0 + 0.5d - (tzOffsetMin / 1440.0d);
    }

    function computeNoaaSunriseSunset(
        year as Number,
        month as Number,
        day as Number,
        latDeg as Double,
        lonDeg as Double,
        tzOffsetMin as Double
    ) as Array<Number> {
        var jd = julianDayNoon(year, month, day, tzOffsetMin);
        var t = (jd - 2451545.0d) / 36525.0d;

        var l0 = normDeg(280.46646d + t * (36000.76983d + t * 0.0003032d));
        var mDeg = 357.52911d + t * (35999.05029d - 0.0001537d * t);
        var mRad = Math.toRadians(mDeg);
        var e = 0.016708634d - t * (0.000042037d + 0.0000001267d * t);

        var cDeg = Math.sin(mRad) * (1.914602d - t * (0.004817d + 0.000014d * t))
                 + Math.sin(2.0d * mRad) * (0.019993d - 0.000101d * t)
                 + Math.sin(3.0d * mRad) * 0.000289d;
        var trueLong = l0 + cDeg;
        var omega = Math.toRadians(125.04d - 1934.136d * t);
        var appLong = Math.toRadians(trueLong - 0.00569d - 0.00478d * Math.sin(omega));

        var eps0 = 23.0d + (26.0d + ((21.448d - t * (46.815d + t * (0.00059d - t * 0.001813d))) / 60.0d)) / 60.0d;
        var eps = Math.toRadians(eps0 + 0.00256d * Math.cos(omega));

        var sinDec = Math.sin(eps) * Math.sin(appLong);
        var decl = Math.asin(sinDec);

        var tanHalfEps = Math.tan(eps / 2.0d);
        var y = tanHalfEps * tanHalfEps;
        var l0Rad = Math.toRadians(l0);
        var eqTime = 4.0d * Math.toDegrees(
            y * Math.sin(2.0d * l0Rad)
            - 2.0d * e * Math.sin(mRad)
            + 4.0d * e * y * Math.sin(mRad) * Math.cos(2.0d * l0Rad)
            - 0.5d * y * y * Math.sin(4.0d * l0Rad)
            - 1.25d * e * e * Math.sin(2.0d * mRad)
        );

        var latRad = Math.toRadians(latDeg);
        var cosHa = (Math.cos(Math.toRadians(90.833d)) / (Math.cos(latRad) * Math.cos(decl)))
                  - (Math.tan(latRad) * Math.tan(decl));
        if (cosHa > 1.0d) {
            cosHa = 1.0d;
        } else if (cosHa < -1.0d) {
            cosHa = -1.0d;
        }
        var haDeg = Math.toDegrees(Math.acos(cosHa));

        var solarNoonMin = 720.0d - 4.0d * lonDeg - eqTime + tzOffsetMin;
        var srMin = Math.round(solarNoonMin - haDeg * 4.0d).toNumber();
        var ssMin = Math.round(solarNoonMin + haDeg * 4.0d).toNumber();
        return [ srMin, ssMin ];
    }
}
