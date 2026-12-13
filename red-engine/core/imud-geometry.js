// red-engine/core/imud-geometry.js — חוזה גאומטרי מכויל
// גרסת TorahTypeset 2.0.0RED: הקבועים מחושבים ממפרט חיצוני (global.__TORAH_GEOMETRY_SPEC)
// שנקבע על ידי red-renderer.js לפני טעינת כל מודולי המנוע.
// ברירת המחדל = ערכי הייחוס המקוריים (A4/IMUD) — התנהגות זהה כשאין מפרט.
'use strict';

/**
 * מקור-אמת יחיד לגאומטריית העמוד. יחידות: px @96dpi; PDF = px×0.75.
 * המפרט (TORAH_GEOMETRY_SPEC) נבנה ב-red-renderer/configToGeometrySpec מתוך
 * config.json של TorahTypeset (גודל עמוד, שוליים, טורים, גדלי גופן וכו').
 * חובה להציב את הגלובל לפני ה-require הראשון של מודול מנוע כלשהו —
 * הצרכנים מפרקים (destructure) את הסקלרים בזמן ה-require.
 */

const SPEC = (typeof global !== 'undefined' && global.__TORAH_GEOMETRY_SPEC) || null;

// ---------- גיאומטריית עמוד ----------
// ברירות מחדל = חוזה הייחוס (A4, ספר IMUD).
const GEO = SPEC && SPEC.geo ? { ...SPEC.geo } : {
  PAGE_W: 793.7, PAGE_H: 1122.5,               // A4
  COL_W: 269.41,
  COL_R_X: 403.61, COL_L_X: 120.72,
  MARGIN_R_X: 686.3, MARGIN_L_X: 56.7, MARGIN_W: 50.5,
  FLOW_TOP: 107.2,
  FLOW_H: 915,
  LINE_H: 21.44,
  H2_SPACER: 180,
  HEADER_BASELINE: 71.9,
  FOLIO_BASELINE: 1054.5,
  FN_AREA_TOP: 969.5,
  FN_PITCH: 16.7,
  TOC_NUM_X: 66.1,
  TOC_TITLE_X1: 727.4,
  TOC_STAIR: 8,
  MN_PITCH: 9.6
};

// ---------- קבועים אנכיים נגזרים ----------
const FLOW_BOTTOM = SPEC && Number.isFinite(SPEC.flowBottom) ? SPEC.flowBottom
  : GEO.FLOW_TOP + GEO.FLOW_H;               // 1022.2px בייחוס
const H2_AREA_H = SPEC && Number.isFinite(SPEC.h2AreaH) ? SPEC.h2AreaH : 284.25;
const H2_SPAN_AREA_H = SPEC && Number.isFinite(SPEC.h2SpanAreaH) ? SPEC.h2SpanAreaH : 261.3;
const H2_SIMAN_Y = SPEC && Number.isFinite(SPEC.h2SimanY) ? SPEC.h2SimanY : 307.88;
const H2_SIMAN_Y_SPAN = SPEC && Number.isFinite(SPEC.h2SimanYSpan) ? SPEC.h2SimanYSpan : 284.9;
const H2_TITLE_Y = SPEC && Number.isFinite(SPEC.h2TitleY) ? SPEC.h2TitleY : 344.05;
const H2_TITLE_Y_SPAN = SPEC && Number.isFinite(SPEC.h2TitleYSpan) ? SPEC.h2TitleYSpan : 321.1;
const H2_TITLE_LINE_PITCH_PX = SPEC && Number.isFinite(SPEC.h2TitlePitch) ? SPEC.h2TitlePitch : 30;
const HDR_SIDE_SLOT_CENTER_OFFSET_PX = SPEC && Number.isFinite(SPEC.hdrSideSlotOffset)
  ? SPEC.hdrSideSlotOffset : 170.2;
const H0_AREA_H = SPEC && Number.isFinite(SPEC.h0AreaH) ? SPEC.h0AreaH : 249.2;
const SINGLE_W = SPEC && Number.isFinite(SPEC.singleW) ? SPEC.singleW : 552.3;
const TITLE_W_PCT = SPEC && Number.isFinite(SPEC.titleWPct) ? SPEC.titleWPct : 0.6;
const H23_TITLE_W = SINGLE_W * TITLE_W_PCT;
const H0_LINE_H = SPEC && Number.isFinite(SPEC.h0LineH) ? SPEC.h0LineH : 20.55;
const H0_TITLE_Y = SPEC && Number.isFinite(SPEC.h0TitleY) ? SPEC.h0TitleY : 309.0;
const TOC_TITLE_BLOCK_H = SPEC && Number.isFinite(SPEC.tocTitleBlockH) ? SPEC.tocTitleBlockH : 213;
const TOC_FIRST_TOP = SPEC && Number.isFinite(SPEC.tocFirstTop) ? SPEC.tocFirstTop : 370.7;
const TOC_CONT_TOP = SPEC && Number.isFinite(SPEC.tocContTop) ? SPEC.tocContTop : 113.7;
const TOC_STRETCH_BOTTOM = SPEC && Number.isFinite(SPEC.tocStretchBottom) ? SPEC.tocStretchBottom : 1005.7;
const TOC_STREAM_X1 = (SPEC && Number.isFinite(SPEC.tocStreamX1) ? SPEC.tocStreamX1 : GEO.TOC_TITLE_X1) - 30;
const TOC_STREAM_PITCH = SPEC && Number.isFinite(SPEC.tocStreamPitch) ? SPEC.tocStreamPitch : 21;
const TOC_STREAM_BLOCK_MARGIN = SPEC && Number.isFinite(SPEC.tocStreamBlockMargin) ? SPEC.tocStreamBlockMargin : 49;
const TOC_STREAM_ROW_H = SPEC && SPEC.tocStreamRowH ? { ...SPEC.tocStreamRowH } : { 1: 70, 2: 60 };
const TOC_STREAM_TITLE_PITCH = SPEC && Number.isFinite(SPEC.tocStreamTitlePitch) ? SPEC.tocStreamTitlePitch : 26;
const TOC_STREAM_PIPE_PT = SPEC && Number.isFinite(SPEC.tocStreamPipePt) ? SPEC.tocStreamPipePt : 9;

// ---------- מתיחת סוף-עמוד + משיכת זנב-יתום (ערכי הייחוס) ----------
const PAGE_STRETCH_MAX = 48;
const JUSTIFY_MAX_GAP = 9;
const JUSTIFY_MAX_LH_EXTRA = 3;
const ORPHAN_RECLAIM_BUFFER = 12;
const RECLAIM_BELOW_BASE = 2;

// ---------- גדלי גופן (pt) ----------
const SZ_CORE = SPEC && SPEC.szCore ? { ...SPEC.szCore } : {
  body: 12, h0Title: 17, h0Body: 11.5, h2: 17, siman: 20, h3: 13.5,
  h4: 12.5, h5: 11.5, h6: 10.5, parenDelta: -2,
  fnBody: 8.5, fnMarker: 8, marginNote: 6, folio: 10.5,
  hdrR: 15, hdrC: 11, hdrL: 15, divider: 6.75,
  tocNum: 10.5, tocTitle: 17,
  tocLevel: { 1: 12, 2: 11, 3: 10.5, 4: 10, 5: 9.5, 6: 9, 7: 8.8 }
};

// ---------- D-09 / D-152 — עיטור נפרד ל«סימן» ----------
const SIMAN_ORN_KINDS = ['pyramid', 'lance', 'shoshanta', 'scroll'];
const SIMAN_ORN_POSITIONS = ['above', 'sides', 'above-below'];
function simanOrnamentSpec(settings) {
  const s = settings || {};
  const kind = String(s['siman-orn-kind'] || 'none');
  const enabled = s['siman-enabled'] !== false && s['siman-enabled'] !== 'false';
  if (!enabled || !SIMAN_ORN_KINDS.includes(kind)) return null;
  const pos = SIMAN_ORN_POSITIONS.includes(s['siman-orn-position']) ? s['siman-orn-position'] : 'above';
  const sizePt = Number(s['siman-size-pt']) > 0 ? Number(s['siman-size-pt']) : SZ_CORE.siman;
  const fontPx = sizePt * 96 / 72;
  const w = Math.round(3 * fontPx), h = Math.max(4, Math.round(0.6 * fontPx));
  const gap = Math.max(2, Math.round(0.15 * fontPx));
  const sideW = Math.round(1.2 * fontPx), sideH = Math.max(4, Math.round(0.8 * fontPx));
  const shiftPx = pos === 'above-below' ? h + 2 * gap : 0;
  return { kind, pos, sizePt, fontPx, w, h, gap, sideW, sideH, shiftPx };
}

module.exports = {
  simanOrnamentSpec, SIMAN_ORN_KINDS, SIMAN_ORN_POSITIONS,
  GEO,
  FLOW_BOTTOM, H2_AREA_H, H0_AREA_H, SINGLE_W, TITLE_W_PCT, H23_TITLE_W,
  H2_SPAN_AREA_H, H2_SIMAN_Y, H2_SIMAN_Y_SPAN, H2_TITLE_Y, H2_TITLE_Y_SPAN,
  H2_TITLE_LINE_PITCH_PX,
  HDR_SIDE_SLOT_CENTER_OFFSET_PX,
  H0_LINE_H, H0_TITLE_Y,
  TOC_TITLE_BLOCK_H, TOC_FIRST_TOP, TOC_CONT_TOP, TOC_STRETCH_BOTTOM,
  TOC_STREAM_X1, TOC_STREAM_PITCH, TOC_STREAM_BLOCK_MARGIN, TOC_STREAM_ROW_H, TOC_STREAM_TITLE_PITCH, TOC_STREAM_PIPE_PT,
  PAGE_STRETCH_MAX, JUSTIFY_MAX_GAP, JUSTIFY_MAX_LH_EXTRA, ORPHAN_RECLAIM_BUFFER, RECLAIM_BELOW_BASE,
  SZ_CORE
};
