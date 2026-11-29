import Toybox.Application.Storage;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.System;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.WatchUi;

class ChanghoCheonmunView extends WatchUi.WatchFace {

    const FACE_HANJI = 0;
    const FACE_ANGBU = 1;
    const FACE_ORLOJ = 2;
    const FACE_COUNT = 3;

    // 시험 전용 판 고정 (-1=순환, 0=창호, 1=앙부일구, 2=천문)
    const FORCE_FACE = -1;
    const STORAGE_KEY_NEXT_FACE = "next_face_idx";

    private var mFace as Number = FACE_HANJI;
    private var mNextFaceFallback as Number = FACE_HANJI;
    private var mLoadedFace as Number = -1;
    private var mIsAwake as Boolean = true;

    // 배경·글꼴·달·앙부일구 비트맵은 현재 판에 필요한 것만 적재해 메모리 점유를 최소화
    private var mBgBitmap as BitmapResource? = null;
    private var mFontWd as FontResource? = null;
    private var mFontDig as FontResource? = null;
    private var mFontSeal as FontResource? = null;
    private var mMoonBmp as BitmapResource? = null;
    private var mLoadedMoonIdx as Number = -1;
    private var mAngbuWdBmp as BitmapResource? = null;
    private var mAngbuD10Bmp as BitmapResource? = null;
    private var mAngbuD01Bmp as BitmapResource? = null;
    private var mAngbuSealBmp as BitmapResource? = null;
    private var mLoadedAngbuWd as Number = -1;
    private var mLoadedAngbuD10 as Number = -1;
    private var mLoadedAngbuD01 as Number = -1;
    private var mLoadedAngbuSeal as Number = -1;

    // 일출·일몰 일별 캐시 (서울 기본값 07:28, 17:15)
    private var mSunCacheKey as Number = -1;
    private var mSunriseMin as Number = 448;
    private var mSunsetMin as Number = 1035;

    private function getMoonResourceId(idx as Number) as ResourceId {
        switch (idx) {
            case 0: return Rez.Drawables.Moon00;
            case 1: return Rez.Drawables.Moon01;
            case 2: return Rez.Drawables.Moon02;
            case 3: return Rez.Drawables.Moon03;
            case 4: return Rez.Drawables.Moon04;
            case 5: return Rez.Drawables.Moon05;
            case 6: return Rez.Drawables.Moon06;
            case 7: return Rez.Drawables.Moon07;
            case 8: return Rez.Drawables.Moon08;
            case 9: return Rez.Drawables.Moon09;
            case 10: return Rez.Drawables.Moon10;
            case 11: return Rez.Drawables.Moon11;
            case 12: return Rez.Drawables.Moon12;
            case 13: return Rez.Drawables.Moon13;
            case 14: return Rez.Drawables.Moon14;
            case 15: return Rez.Drawables.Moon15;
            case 16: return Rez.Drawables.Moon16;
            case 17: return Rez.Drawables.Moon17;
            case 18: return Rez.Drawables.Moon18;
            case 19: return Rez.Drawables.Moon19;
            case 20: return Rez.Drawables.Moon20;
            case 21: return Rez.Drawables.Moon21;
            case 22: return Rez.Drawables.Moon22;
            case 23: return Rez.Drawables.Moon23;
            case 24: return Rez.Drawables.Moon24;
            case 25: return Rez.Drawables.Moon25;
            case 26: return Rez.Drawables.Moon26;
            case 27: return Rez.Drawables.Moon27;
            case 28: return Rez.Drawables.Moon28;
            default: return Rez.Drawables.Moon29;
        }
    }

    private function getAngbuWdResourceId(idx as Number) as ResourceId {
        switch (idx) {
            case 0: return Rez.Drawables.AngbuWdSun;
            case 1: return Rez.Drawables.AngbuWdMon;
            case 2: return Rez.Drawables.AngbuWdTue;
            case 3: return Rez.Drawables.AngbuWdWed;
            case 4: return Rez.Drawables.AngbuWdThu;
            case 5: return Rez.Drawables.AngbuWdFri;
            default: return Rez.Drawables.AngbuWdSat;
        }
    }

    private function getAngbuD10ResourceId(d as Number) as ResourceId {
        switch (d) {
            case 0: return Rez.Drawables.AngbuD10_0;
            case 1: return Rez.Drawables.AngbuD10_1;
            case 2: return Rez.Drawables.AngbuD10_2;
            default: return Rez.Drawables.AngbuD10_3;
        }
    }

    private function getAngbuD01ResourceId(d as Number) as ResourceId {
        switch (d) {
            case 0: return Rez.Drawables.AngbuD01_0;
            case 1: return Rez.Drawables.AngbuD01_1;
            case 2: return Rez.Drawables.AngbuD01_2;
            case 3: return Rez.Drawables.AngbuD01_3;
            case 4: return Rez.Drawables.AngbuD01_4;
            case 5: return Rez.Drawables.AngbuD01_5;
            case 6: return Rez.Drawables.AngbuD01_6;
            case 7: return Rez.Drawables.AngbuD01_7;
            case 8: return Rez.Drawables.AngbuD01_8;
            default: return Rez.Drawables.AngbuD01_9;
        }
    }

    private function getAngbuSealResourceId(idx as Number) as ResourceId {
        switch (idx) {
            case 0: return Rez.Drawables.AngbuSeal0;
            case 1: return Rez.Drawables.AngbuSeal1;
            case 2: return Rez.Drawables.AngbuSeal2;
            case 3: return Rez.Drawables.AngbuSeal3;
            case 4: return Rez.Drawables.AngbuSeal4;
            default: return Rez.Drawables.AngbuSeal5;
        }
    }

    function initialize() {
        WatchFace.initialize();
    }

    function onLayout(dc as Dc) as Void {
    }

    // 화면이 켜질 때마다 창호 → 앙부일구 → 천문 순서로 다음 판 선택
    private function selectNextFace() as Void {
        if (FORCE_FACE >= 0 && FORCE_FACE < FACE_COUNT) {
            mFace = FORCE_FACE;
            ensureFaceResources();
            return;
        }
        var idx = mNextFaceFallback;
        try {
            var stored = Storage.getValue(STORAGE_KEY_NEXT_FACE);
            if (stored instanceof Number) {
                var s = stored as Number;
                if (s >= 0 && s < FACE_COUNT) {
                    idx = s;
                }
            }
        } catch (ex) {
        }
        mFace = idx;
        var nextIdx = (idx + 1) % FACE_COUNT;
        mNextFaceFallback = nextIdx;
        try {
            Storage.setValue(STORAGE_KEY_NEXT_FACE, nextIdx);
        } catch (ex) {
        }
        ensureFaceResources();
    }

    private function releaseFaceResources() as Void {
        mBgBitmap = null;
        mFontWd = null;
        mFontDig = null;
        mFontSeal = null;
        mMoonBmp = null;
        mLoadedMoonIdx = -1;
        mAngbuWdBmp = null;
        mAngbuD10Bmp = null;
        mAngbuD01Bmp = null;
        mAngbuSealBmp = null;
        mLoadedAngbuWd = -1;
        mLoadedAngbuD10 = -1;
        mLoadedAngbuD01 = -1;
        mLoadedAngbuSeal = -1;
        mLoadedFace = -1;
    }

    private function ensureFaceResources() as Void {
        if (mLoadedFace == mFace && mBgBitmap != null) {
            return;
        }
        // 이전 판의 배경·글꼴을 먼저 해제해 두 배경이 동시에 메모리에 남지 않도록 함
        releaseFaceResources();
        if (mFace == FACE_HANJI) {
            mBgBitmap = WatchUi.loadResource(Rez.Drawables.BgHanji) as BitmapResource;
            mFontWd = WatchUi.loadResource(Rez.Fonts.FontHanjiWd) as FontResource;
            mFontDig = WatchUi.loadResource(Rez.Fonts.FontHanjiDig) as FontResource;
            mFontSeal = WatchUi.loadResource(Rez.Fonts.FontHanjiSeal) as FontResource;
        } else if (mFace == FACE_ANGBU) {
            mBgBitmap = WatchUi.loadResource(Rez.Drawables.BgAngbu) as BitmapResource;
        } else {
            mBgBitmap = WatchUi.loadResource(Rez.Drawables.BgOrloj) as BitmapResource;
            mFontWd = WatchUi.loadResource(Rez.Fonts.FontOrlojWd) as FontResource;
            mFontDig = WatchUi.loadResource(Rez.Fonts.FontOrlojDig) as FontResource;
        }
        mLoadedFace = mFace;
    }

    private function ensureAngbuBitmaps(wdIdx as Number, d10 as Number, d01 as Number, sealIdx as Number) as Void {
        if (mLoadedAngbuWd != wdIdx || mAngbuWdBmp == null) {
            mAngbuWdBmp = null;
            mAngbuWdBmp = WatchUi.loadResource(getAngbuWdResourceId(wdIdx)) as BitmapResource;
            mLoadedAngbuWd = wdIdx;
        }
        if (mLoadedAngbuD10 != d10 || mAngbuD10Bmp == null) {
            mAngbuD10Bmp = null;
            mAngbuD10Bmp = WatchUi.loadResource(getAngbuD10ResourceId(d10)) as BitmapResource;
            mLoadedAngbuD10 = d10;
        }
        if (mLoadedAngbuD01 != d01 || mAngbuD01Bmp == null) {
            mAngbuD01Bmp = null;
            mAngbuD01Bmp = WatchUi.loadResource(getAngbuD01ResourceId(d01)) as BitmapResource;
            mLoadedAngbuD01 = d01;
        }
        if (mLoadedAngbuSeal != sealIdx || mAngbuSealBmp == null) {
            mAngbuSealBmp = null;
            mAngbuSealBmp = WatchUi.loadResource(getAngbuSealResourceId(sealIdx)) as BitmapResource;
            mLoadedAngbuSeal = sealIdx;
        }
    }

    private function ensureMoonBitmap(idx as Number) as Void {
        if (mLoadedMoonIdx == idx && mMoonBmp != null) {
            return;
        }
        mMoonBmp = null;
        mMoonBmp = WatchUi.loadResource(getMoonResourceId(idx)) as BitmapResource;
        mLoadedMoonIdx = idx;
    }

    private function updateSunTimesIfNeeded(now as Time.Moment, localInfo as Gregorian.Info) as Void {
        var key = (localInfo.year * 10000) + (localInfo.month * 100) + localInfo.day;
        if (key == mSunCacheKey) {
            return;
        }
        var pair = AstroCalc.getSunriseSunsetMinutes(now, localInfo);
        mSunriseMin = pair[0];
        mSunsetMin = pair[1];
        mSunCacheKey = key;
    }

    function onShow() as Void {
        mIsAwake = true;
        selectNextFace();
    }

    function onHide() as Void {
        releaseFaceResources();
    }

    function onEnterSleep() as Void {
        mIsAwake = false;
        WatchUi.requestUpdate();
    }

    function onExitSleep() as Void {
        mIsAwake = true;
        selectNextFace();
        WatchUi.requestUpdate();
    }

    function onUpdate(dc as Dc) as Void {
        ensureFaceResources();

        if (dc has :setAntiAlias) {
            dc.setAntiAlias(true);
        }

        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        dc.clear();

        if (mBgBitmap != null) {
            dc.drawBitmap(0, 0, mBgBitmap);
        }

        var now = Time.now();
        var localInfo = Gregorian.info(now, Time.FORMAT_SHORT);

        if (mFace == FACE_HANJI) {
            updateSunTimesIfNeeded(now, localInfo);
            if (mFontWd != null && mFontDig != null && mFontSeal != null) {
                HanjiRenderer.draw(
                    dc, localInfo, mSunriseMin, mSunsetMin, mIsAwake,
                    mFontWd, mFontDig, mFontSeal
                );
            }
        } else if (mFace == FACE_ANGBU) {
            updateSunTimesIfNeeded(now, localInfo);
            var jd = AstroCalc.julianDayFromEpoch(now.value());
            var sunLong = AstroCalc.sunLongitudeDeg(jd);
            var decDeg = AstroCalc.sunDeclinationDeg(sunLong);
            var latLon = AstroCalc.getLatLonDeg();
            var clock = System.getClockTime();
            var tzHours = clock.timeZoneOffset.toDouble() / 3600.0d;
            var hr = localInfo.hour.toDouble() + (localInfo.min.toDouble() / 60.0d) + (localInfo.sec.toDouble() / 3600.0d);
            var altDeg = AstroCalc.sunAltitudeDeg(hr, decDeg, latLon[0], latLon[1], tzHours);
            var wdIdx = (localInfo.day_of_week - 1) % 7;
            if (wdIdx < 0) {
                wdIdx += 7;
            }
            var d10 = localInfo.day / 10;
            if (d10 < 0) {
                d10 = 0;
            } else if (d10 > 3) {
                d10 = 3;
            }
            var d01 = localInfo.day % 10;
            if (d01 < 0) {
                d01 = 0;
            } else if (d01 > 9) {
                d01 = 9;
            }
            var nowMin = localInfo.hour * 60 + localInfo.min;
            var sealIdx = AngbuRenderer.timeWordIndex(nowMin, mSunriseMin, mSunsetMin);
            ensureAngbuBitmaps(wdIdx, d10, d01, sealIdx);
            AngbuRenderer.draw(
                dc, localInfo, decDeg, altDeg, latLon[0], mIsAwake,
                wdIdx, mAngbuWdBmp,
                d10, mAngbuD10Bmp,
                d01, mAngbuD01Bmp,
                sealIdx, mAngbuSealBmp
            );
        } else {
            var jd = AstroCalc.julianDayFromEpoch(now.value());
            var sunLong = AstroCalc.sunLongitudeDeg(jd);
            var moonIdx = AstroCalc.moonPhaseIndex(jd);
            ensureMoonBitmap(moonIdx);
            var oDec = AstroCalc.sunDeclinationDeg(sunLong);
            var oLatLon = AstroCalc.getLatLonDeg();
            var oTz = System.getClockTime().timeZoneOffset.toDouble() / 3600.0d;
            var oHr = localInfo.hour.toDouble() + (localInfo.min.toDouble() / 60.0d);
            var oAlt = AstroCalc.sunAltitudeDeg(oHr, oDec, oLatLon[0], oLatLon[1], oTz);
            if (mFontWd != null && mFontDig != null) {
                OrlojRenderer.draw(
                    dc, localInfo, sunLong, oAlt, mMoonBmp, mIsAwake,
                    mFontWd, mFontDig
                );
            }
        }
    }
}
