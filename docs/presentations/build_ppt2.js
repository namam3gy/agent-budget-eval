// PPT 2: 논문화 발표용 (paper-style)
// Korean. Structure: intro → related work → problem → method → definitions → experiments → conclusion
// Color: Charcoal Minimal + cherry/amber accent (academic paper feel)

const pptxgen = require("pptxgenjs");

const FIG = "/mnt/ddn/prod-runs/thyun.park/src/agent_budget_eval/docs/figures";

// Palette — Charcoal Minimal w/ academic accents
const C = {
  bg: "FAFAF7",         // warm white paper
  ink: "1F2937",        // graphite (titles, body)
  ink2: "374151",       // slate (body)
  primary: "1F2937",
  accent: "991B1B",     // academic cherry / maroon
  amber: "B45309",      // burnt amber (emphasis numbers)
  green: "047857",      // confirm
  muted: "6B7280",      // captions
  panel: "F3F4F6",      // panel bg
  panel2: "FEF7E6",     // amber-tinted panel
  rule: "D1D5DB",       // light rule
  rule2: "9CA3AF",      // dark rule
  white: "FFFFFF",
  cherryBg: "FEF2F2",   // cherry tinted
  greenBg: "F0FDF4",    // green tinted
};

const KFONT = "Noto Sans CJK KR";
const HFONT = "Noto Sans CJK KR";
const MONO  = "Consolas";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.3 x 7.5
pres.author = "thyun.park";
pres.title = "Iteration is noise — Pareto-optimal stopping for VLM agents";

// Helpers ---------------------------------------------------------
function header(slide, sec, num, title, subtitle) {
  // Section label (left, small caps)
  slide.addText(sec, {
    x: 0.5, y: 0.35, w: 9, h: 0.32,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.accent, charSpacing: 6, margin: 0,
  });
  // Slide num (right)
  slide.addText(num, {
    x: 11.8, y: 0.35, w: 1.0, h: 0.32,
    fontFace: HFONT, fontSize: 11, color: C.muted, align: "right", margin: 0,
  });
  // Underline rule
  slide.addShape(pres.shapes.LINE, {
    x: 0.5, y: 0.72, w: 12.3, h: 0,
    line: { color: C.rule2, width: 0.75 },
  });
  // Title (serif-feel via heavier weight)
  slide.addText(title, {
    x: 0.5, y: 0.85, w: 12.3, h: 0.65,
    fontFace: HFONT, fontSize: 26, bold: true, color: C.ink, margin: 0,
  });
  if (subtitle) {
    slide.addText(subtitle, {
      x: 0.5, y: 1.5, w: 12.3, h: 0.4,
      fontFace: HFONT, fontSize: 14, italic: true, color: C.muted, margin: 0,
    });
  }
}

function footer(slide) {
  slide.addShape(pres.shapes.LINE, {
    x: 0.5, y: 7.05, w: 12.3, h: 0,
    line: { color: C.rule, width: 0.5 },
  });
  slide.addText("Iteration is noise — Pareto-optimal stopping for VLM agents", {
    x: 0.5, y: 7.1, w: 8.0, h: 0.3,
    fontFace: HFONT, fontSize: 9, italic: true, color: C.muted, valign: "middle", margin: 0,
  });
  slide.addText("agent_budget_eval · 2026-04-26", {
    x: 9.5, y: 7.1, w: 3.3, h: 0.3,
    fontFace: HFONT, fontSize: 9, color: C.muted, align: "right", valign: "middle", margin: 0,
  });
}

function findingMark(slide, x, y, label, color) {
  slide.addShape(pres.shapes.OVAL, {
    x, y, w: 0.45, h: 0.45,
    fill: { color: color || C.amber }, line: { type: "none" },
  });
  slide.addText(label, {
    x, y, w: 0.45, h: 0.45,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.white, align: "center", valign: "middle", margin: 0,
  });
}

// =========================================================
// SLIDE 1 — Title
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };

  // Top rule
  s.addShape(pres.shapes.LINE, {
    x: 0.7, y: 0.7, w: 11.9, h: 0,
    line: { color: C.ink, width: 1.5 },
  });
  // Bottom rule
  s.addShape(pres.shapes.LINE, {
    x: 0.7, y: 6.8, w: 11.9, h: 0,
    line: { color: C.ink, width: 1.5 },
  });

  s.addText("AGENT BUDGET EVAL  ·  EMNLP 2026 SUBMISSION DRAFT", {
    x: 0.7, y: 0.95, w: 11.9, h: 0.4,
    fontFace: HFONT, fontSize: 12, bold: true, color: C.accent, charSpacing: 8, margin: 0,
  });

  s.addText("Iteration is noise:", {
    x: 0.7, y: 1.7, w: 11.9, h: 1.0,
    fontFace: HFONT, fontSize: 50, bold: true, color: C.ink, margin: 0,
  });
  s.addText("VLM 에이전트를 위한 Pareto-optimal stopping", {
    x: 0.7, y: 2.65, w: 11.9, h: 0.7,
    fontFace: HFONT, fontSize: 30, color: C.ink2, margin: 0,
  });

  // Subtitle
  s.addText("WebShop과 GAIA 리더보드에서 cost-of-pass 관점의 budget sweep —\n결정론적 stopping policy가 모든 형태의 LLM iteration을 Pareto-dominate함을 보임", {
    x: 0.7, y: 3.7, w: 11.9, h: 1.0,
    fontFace: HFONT, fontSize: 16, italic: true, color: C.muted, margin: 0,
  });

  // Stat row (key numbers)
  const stats = [
    { big: "1,000×", small: "vs Phase 0e baseline\ncost-of-pass(loose) 절감" },
    { big: "1,821×", small: "vs Phase 0e baseline\ncost-of-pass(strict) 절감" },
    { big: "100%", small: "GAIA Pareto frontier가\nleaner framework" },
    { big: "12", small: "findings ㉓–㉞\n(헤리티지 ⑤–㉒에 연속)" },
  ];
  stats.forEach((st, i) => {
    const x = 0.7 + i * 3.0;
    s.addText(st.big, {
      x, y: 5.0, w: 2.8, h: 0.7,
      fontFace: HFONT, fontSize: 32, bold: true, color: C.accent, margin: 0,
    });
    s.addText(st.small, {
      x, y: 5.7, w: 2.8, h: 0.85,
      fontFace: KFONT, fontSize: 11, color: C.muted, margin: 0,
    });
  });

  // Author line
  s.addText([
    { text: "thyun.park", options: { fontSize: 14, bold: true, color: C.ink } },
    { text: "  ·  agent_budget_eval, 2026-04-26  ·  github.com/namam3gy/agent-budget-eval",
      options: { fontSize: 11, color: C.muted } },
  ], { x: 0.7, y: 6.85, w: 11.9, h: 0.35, fontFace: HFONT, valign: "top", margin: 0 });
}

// =========================================================
// SLIDE 2 — Introduction
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "1.  INTRODUCTION", "2 / 21",
    "VLM 에이전트는 정보 충분해도 iterate한다 — 측정·재현 가능한 Pareto 평가가 필요",
    "본 발표의 한 줄 주장 + 핵심 contribution + headline figures");

  // Top: claim box
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 12.3, h: 0.95,
    fill: { color: C.ink }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 0.15, h: 0.95,
    fill: { color: C.amber }, line: { type: "none" },
  });
  s.addText("CLAIM", {
    x: 0.85, y: 2.05, w: 1.5, h: 0.35,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.amber, charSpacing: 6, margin: 0,
  });
  s.addText("WebShop과 GAIA 리더보드에서 LLM의 value-add는 well-set-up retrieval call 한 번 이후 멈춘다 — 모든 형태의 추가 iteration이 결정론적 stopping policy에 의해 Pareto-dominated.",
    { x: 0.85, y: 2.4, w: 11.8, h: 0.55, fontFace: HFONT, fontSize: 14, color: C.white, italic: true, margin: 0 });

  // Three contributions
  const contribs = [
    { num: "C1", title: "Cost-of-pass evaluation protocol", desc: "Wang et al. (2508.02694)의 metric을 multi-step + multi-modal로 확장. Single operating point가 아닌 budget sweep으로 Pareto curve 산출." },
    { num: "C2", title: "Sufficiency-point oracle", desc: "Replayable env에서 ‘에이전트가 답을 일찍 알고 있었나’ 정량화. Heritage ⑧을 multi-step에서 직접 검증." },
    { num: "C3", title: "Cross-benchmark replication", desc: "WebShop (controlled) + GAIA leaderboard (observational)에서 같은 Pareto 모양. 단일 환경의 우연이 아님을 보임." },
  ];
  contribs.forEach((c, i) => {
    const x = 0.5 + i * 4.27;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 3.15, w: 4.05, h: 1.5,
      fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
    });
    s.addText(c.num, {
      x: x + 0.15, y: 3.2, w: 0.8, h: 0.4,
      fontFace: HFONT, fontSize: 18, bold: true, color: C.accent, margin: 0,
    });
    s.addText(c.title, {
      x: x + 0.95, y: 3.2, w: 3.0, h: 0.4,
      fontFace: HFONT, fontSize: 12, bold: true, color: C.ink, margin: 0, valign: "middle",
    });
    s.addText(c.desc, {
      x: x + 0.2, y: 3.65, w: 3.7, h: 0.95,
      fontFace: KFONT, fontSize: 10.5, color: C.ink2, margin: 0,
    });
  });

  // Headline figures (side-by-side)
  s.addText("Figure 1.  Cross-benchmark replication of the same Pareto shape", {
    x: 0.5, y: 4.85, w: 12.3, h: 0.3,
    fontFace: HFONT, fontSize: 11, bold: true, italic: true, color: C.amber, margin: 0,
  });

  s.addImage({
    path: `${FIG}/phase2_pareto.png`,
    x: 0.5, y: 5.2, w: 6.0, h: 1.7,
    sizing: { type: "contain", w: 6.0, h: 1.7 },
  });
  s.addText("(a) WebShop budget sweep (controlled, n=100)", {
    x: 0.5, y: 6.85, w: 6.0, h: 0.18,
    fontFace: KFONT, fontSize: 9, italic: true, color: C.muted, align: "center", margin: 0,
  });

  s.addImage({
    path: `${FIG}/hal_leaderboard_pareto.png`,
    x: 6.8, y: 5.2, w: 6.0, h: 1.7,
    sizing: { type: "contain", w: 6.0, h: 1.7 },
  });
  s.addText("(b) GAIA HAL leaderboard (in-the-wild, 32 agents)", {
    x: 6.8, y: 6.85, w: 6.0, h: 0.18,
    fontFace: KFONT, fontSize: 9, italic: true, color: C.muted, align: "center", margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 3 — Related Work
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "2.  RELATED WORK", "3 / 21",
    "세 갈래의 선행연구와 본 작업의 자리매김",
    "Cost-aware test-time scaling · Web/GUI agent benchmarks · VLM calibration·sufficiency");

  // Three columns
  const cats = [
    {
      h: "2.1  Cost-aware test-time scaling",
      items: [
        { t: "FrugalGPT (Chen et al., 2305)",   d: "model cascading: ‘$0.001 task에 $0.10 모델 안 돌리기’" },
        { t: "RouteLLM (Ong et al., 2024)",    d: "request-level routing" },
        { t: "BATS / Budget Tracker (2511.17006)", d: "예산 인식 LLM agent — 본 작업의 framing competitor" },
        { t: "Efficient Agents (Wang, 2508.02694)", d: "cost-of-pass 정의 채택" },
      ],
      ours: "본 작업: BATS의 multimodal·multi-step counterpart. Image+web env에서 실측.",
    },
    {
      h: "2.2  Web/GUI agent benchmarks",
      items: [
        { t: "WebShop (Yao et al., NeurIPS 2022)", d: "Primary testbed. 1.18M 상품, multi-modal, 연속 reward" },
        { t: "WebArena (Zhou et al., 2024)",    d: "넓은 web env" },
        { t: "OSWorld (Xie et al., 2024)",      d: "OS-level GUI" },
        { t: "GAIA (Mialon et al., 2024)",      d: "multi-tool 연구 보조 — 본 작업 cross-domain" },
      ],
      ours: "Primary WebShop: controllable + multi-modal + 연속 reward + 빠름 (모두 충족하는 환경 드묾).",
    },
    {
      h: "2.3  VLM calibration·sufficiency",
      items: [
        { t: "vlm_budget_eval (직전 프로젝트)", d: "single-image MCQ 18 finding ⑤–㉒" },
        { t: "Selective prediction (Geifman et al.)", d: "abstention literature" },
        { t: "Calibration of VLMs (Kadavath, 2022)", d: "verbalized confidence" },
      ],
      ours: "본 작업: heritage ⑤–㉒의 multi-step 발현 — ⑧ ⑪ ⑮ ㉒ 4개 예측을 agent loop에서 직접 테스트.",
    },
  ];

  cats.forEach((cat, i) => {
    const x = 0.5 + i * 4.27;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 4.05, h: 4.95,
      fill: { color: C.white }, line: { color: C.rule, width: 0.5 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 4.05, h: 0.5,
      fill: { color: C.ink }, line: { type: "none" },
    });
    s.addText(cat.h, {
      x: x + 0.15, y: 2.0, w: 3.85, h: 0.5,
      fontFace: HFONT, fontSize: 12, bold: true, color: C.amber, valign: "middle", margin: 0,
    });
    let y = 2.6;
    cat.items.forEach((it) => {
      s.addText(it.t, {
        x: x + 0.2, y, w: 3.7, h: 0.3,
        fontFace: HFONT, fontSize: 11, bold: true, color: C.ink, margin: 0,
      });
      s.addText(it.d, {
        x: x + 0.2, y: y + 0.3, w: 3.7, h: 0.55,
        fontFace: KFONT, fontSize: 10, color: C.muted, margin: 0,
      });
      y += 0.85;
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 6.0, w: 4.05, h: 0.95,
      fill: { color: C.panel2 }, line: { color: C.amber, width: 0.5 },
    });
    s.addText("OURS", {
      x: x + 0.15, y: 6.05, w: 0.7, h: 0.25,
      fontFace: HFONT, fontSize: 9, bold: true, color: C.amber, charSpacing: 4, margin: 0,
    });
    s.addText(cat.ours, {
      x: x + 0.15, y: 6.3, w: 3.75, h: 0.6,
      fontFace: KFONT, fontSize: 10, italic: true, color: C.ink2, margin: 0,
    });
  });

  footer(s);
}

// =========================================================
// SLIDE 4 — Heritage from vlm_budget_eval
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "3.  MOTIVATION", "4 / 21",
    "Heritage: 직전 프로젝트의 18 finding (⑤–㉒)이 4개의 testable prediction 제공",
    "Single-image MCQ에서 발견한 패턴이 multi-step agent loop으로 어떻게 확장되는가?");

  // Big context paragraph
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 12.3, h: 1.2,
    fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
  });
  s.addText([
    { text: "vlm_budget_eval (Phase 0–2.1, 18 findings) ", options: { bold: true, color: C.ink } },
    { text: "는 ", options: { color: C.ink2 } },
    { text: "ScienceQA + V*Bench number questions", options: { italic: true, color: C.ink2 } },
    { text: " 위에서 Qwen2.5-VL-7B를 단일 이미지 ", options: { color: C.ink2 } },
    { text: "MCQ", options: { italic: true, color: C.ink2 } },
    { text: " 형태로 평가하면서 budget conditioning과 abstention 동작을 측정한 프로젝트. 핵심 발견: 7B VLM은 budget conditioning 하에 systematically over-iterate · under-abstain · visual modality 무시. 이 4가지 예측을 multi-step agent loop으로 가져온 것이 본 작업.", options: { color: C.ink2 } },
  ], { x: 0.7, y: 2.1, w: 11.9, h: 1.0, fontFace: KFONT, fontSize: 13, valign: "middle", margin: 0 });

  // Mapping table
  const mtbl = [
    [{ text: "Heritage", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "center" } },
     { text: "Single-image MCQ에서의 예측", options: { bold: true, fill: { color: C.ink }, color: C.amber } },
     { text: "본 paper에서 어떻게 테스트", options: { bold: true, fill: { color: C.ink }, color: C.amber } },
     { text: "Verdict", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "center" } }],
    [{ text: "⑧", options: { align: "center", bold: true, color: C.accent } },
     { text: "“model fails to recognize ‘I already know’”", options: { italic: true } },
     { text: "Phase 1 sufficiency oracle (㉓), 모든 후속 phase가 mechanism 검증", options: { fontSize: 11 } },
     { text: "✅ 강력 corroborate", options: { align: "center", bold: true, color: C.green } }],
    [{ text: "⑪", options: { align: "center", bold: true, color: C.accent } },
     { text: "“budget hurts easy / saves hard”", options: { italic: true } },
     { text: "Phase 2 cohort split (㉕, prompt level), Phase 3 cohort harm (㉞, iter level)", options: { fontSize: 11 } },
     { text: "🟡 직접 verdict 둘로 split", options: { align: "center", bold: true, color: C.amber, fontSize: 11 } }],
    [{ text: "⑮", options: { align: "center", bold: true, color: C.accent } },
     { text: "“anti-calibration flip at b=3”", options: { italic: true } },
     { text: "Phase 2 B=3 cell을 직접 실행 (㉕)", options: { fontSize: 11 } },
     { text: "❌ 예측 지점에서 refute", options: { align: "center", bold: true, color: C.accent } }],
    [{ text: "㉒", options: { align: "center", bold: true, color: C.accent } },
     { text: "“vanilla abstention is image-content blind”", options: { italic: true } },
     { text: "Phase 2 paired image-blind ablation (㉖)", options: { fontSize: 11 } },
     { text: "✅ 강력 confirm", options: { align: "center", bold: true, color: C.green } }],
  ];
  s.addTable(mtbl, {
    x: 0.5, y: 3.4, w: 12.3, colW: [1.0, 4.5, 4.5, 2.3],
    fontFace: KFONT, fontSize: 11.5, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Bottom note
  s.addText([
    { text: "본 발표의 핵심 takeaway:  ", options: { bold: true, color: C.accent, fontSize: 13 } },
    { text: "4개 예측 중 3개가 confirm 또는 sharper form으로 corroborate; 1개 (⑮)은 명확히 refute. ‘우리 자신의 예측을 falsify’가 paper Section 3 narrative의 intellectual-honesty signal.", options: { color: C.ink2, fontSize: 12 } },
  ], { x: 0.5, y: 6.55, w: 12.3, h: 0.45, fontFace: KFONT, valign: "middle", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 5 — Problem Definition
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "4.  PROBLEM DEFINITION", "5 / 21",
    "‘낭비된 iteration’을 어떻게 정의하고 측정하는가?",
    "Wasteful iteration의 비공식적 직관 → 정량 metric으로 환원");

  // Left: problem statement
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.cherryBg }, line: { color: C.accent, width: 0.5 },
  });
  s.addText("문제: Wasteful Iteration", {
    x: 0.7, y: 2.1, w: 5.6, h: 0.4,
    fontFace: HFONT, fontSize: 16, bold: true, color: C.accent, margin: 0,
  });
  s.addText([
    { text: "에이전트는 task ", options: { color: C.ink2 } },
    { text: "T", options: { italic: true, bold: true } },
    { text: " 위에서 step ", options: { color: C.ink2 } },
    { text: "k ∈ [0, n]", options: { italic: true, fontFace: MONO } },
    { text: " 동안 LLM 호출 + 환경 step을 반복. 각 step은 토큰 비용 ", options: { color: C.ink2 } },
    { text: "c_k", options: { italic: true, fontFace: MONO } },
    { text: "를 지불.", options: { color: C.ink2 } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: "정의 (비공식): wasted iteration", options: { bold: true, color: C.accent, breakLine: true } },
    { text: "에이전트가 task 답을 step ", options: { color: C.ink2 } },
    { text: "k* < n", options: { italic: true, fontFace: MONO, bold: true } },
    { text: "에 이미 알고 있었음에도, 추가로 ", options: { color: C.ink2 } },
    { text: "(n − k*)", options: { italic: true, fontFace: MONO } },
    { text: " step만큼 호출을 더 한 것.", options: { color: C.ink2 } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: "기존 평가 방법의 한계", options: { bold: true, color: C.accent, breakLine: true } },
    { text: "• 단일 operating point (single B)에서 reward만 보고", options: { color: C.ink2, breakLine: true } },
    { text: "• Cost를 metric에 포함 안 함 (binary success/fail)", options: { color: C.ink2, breakLine: true } },
    { text: "• ‘답을 알고 있었나’를 정량화할 도구가 없음", options: { color: C.ink2 } },
  ], { x: 0.7, y: 2.55, w: 5.6, h: 4.3, fontFace: KFONT, fontSize: 12, paraSpaceAfter: 2, margin: 0 });

  // Right: our approach
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.greenBg }, line: { color: C.green, width: 0.5 },
  });
  s.addText("본 작업의 접근", {
    x: 7.0, y: 2.1, w: 5.6, h: 0.4,
    fontFace: HFONT, fontSize: 16, bold: true, color: C.green, margin: 0,
  });
  s.addText([
    { text: "1.  Budget sweep으로 Pareto curve 산출", options: { bold: true, color: C.ink, breakLine: true } },
    { text: "B ∈ {1, 2, 3, 4, 8, 16, 32}을 sweep, 각 cell의 (cost, accuracy) 위치 측정. 단일 operating point가 아닌 ", options: { color: C.ink2 } },
    { text: "곡선 전체", options: { bold: true, color: C.ink2 } },
    { text: " 보고.", options: { color: C.ink2, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: "2.  Cost-of-pass 채택", options: { bold: true, color: C.ink, breakLine: true } },
    { text: "Wang et al. (2508.02694) 정의. 분자 = 총 토큰, 분모 = 성공 task 수. Reward를 cost 단위로 정규화.", options: { color: C.ink2, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: "3.  Sufficiency oracle로 ‘답을 알고 있었나’ 측정", options: { bold: true, color: C.ink, breakLine: true } },
    { text: "각 step에서 trajectory를 fork하고 결정론적 commit 정책을 실행. 최소 sufficiency-point ", options: { color: C.ink2 } },
    { text: "k*", options: { italic: true, fontFace: MONO } },
    { text: " 추정.", options: { color: C.ink2, breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: "4.  Threshold sweep + paired sign-test", options: { bold: true, color: C.ink, breakLine: true } },
    { text: "loose / medium / strict 임계로 측정 + 같은 N 세션의 paired 비교로 statistical significance 확보.", options: { color: C.ink2 } },
  ], { x: 7.0, y: 2.55, w: 5.6, h: 4.3, fontFace: KFONT, fontSize: 12, paraSpaceAfter: 2, margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 6 — Method: Testbed
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "5.  METHOD — TESTBED", "6 / 21",
    "WebShop env wrapper + Qwen2.5-VL-7B (vllm) + two-Python-env HTTP bridge",
    "Primary testbed의 architecture와 controllability");

  // Diagram (text-based)
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 12.3, h: 2.3,
    fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
  });
  s.addText("System architecture", {
    x: 0.7, y: 2.1, w: 4.0, h: 0.3,
    fontFace: HFONT, fontSize: 12, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });

  // Three boxes connected
  const boxes = [
    { x: 0.8, y: 2.5, lbl: "Driver / Analysis", sub: "Python 3.11\nuv venv (project)", col: C.ink },
    { x: 5.4, y: 2.5, lbl: "WebShop server", sub: "Python 3.9\nFastAPI bridge :8765", col: C.accent },
    { x: 9.8, y: 2.5, lbl: "vllm VLM", sub: "Qwen2.5-VL-7B\nvllm :8001 (GPU 1)", col: C.amber },
  ];
  boxes.forEach((b, i) => {
    s.addShape(pres.shapes.RECTANGLE, {
      x: b.x, y: b.y, w: 2.6, h: 1.5,
      fill: { color: C.white }, line: { color: b.col, width: 1.2 },
    });
    s.addText(b.lbl, {
      x: b.x, y: b.y + 0.15, w: 2.6, h: 0.45,
      fontFace: HFONT, fontSize: 13, bold: true, color: b.col, align: "center", margin: 0,
    });
    s.addText(b.sub, {
      x: b.x, y: b.y + 0.65, w: 2.6, h: 0.7,
      fontFace: KFONT, fontSize: 10.5, color: C.ink2, align: "center", margin: 0,
    });
  });
  // Arrows
  s.addShape(pres.shapes.LINE, {
    x: 3.4, y: 3.25, w: 2.0, h: 0,
    line: { color: C.muted, width: 1.5, endArrowType: "triangle" },
  });
  s.addShape(pres.shapes.LINE, {
    x: 8.0, y: 3.25, w: 1.8, h: 0,
    line: { color: C.muted, width: 1.5, endArrowType: "triangle" },
  });
  s.addText("HTTP\nreset/step", {
    x: 3.4, y: 3.3, w: 2.0, h: 0.5,
    fontFace: KFONT, fontSize: 9, italic: true, color: C.muted, align: "center", margin: 0,
  });
  s.addText("OpenAI-style\nchat completion", {
    x: 8.0, y: 3.3, w: 1.8, h: 0.5,
    fontFace: KFONT, fontSize: 9, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Why this benchmark — left column (3 columns of bullet)
  const cols = [
    { h: "Multi-modal", b: "Text product description + product 이미지를 매 step 관찰" },
    { h: "Continuous reward", b: "0–1 attribute matching score — binary 아님, budget 변화의 미세 영향 측정 가능" },
    { h: "Replayable", b: "각 step에서 trajectory fork 가능 → sufficiency oracle 구현 가능" },
    { h: "Controllable", b: "Goal text·BM25 search·option 모두 source 접근 가능" },
    { h: "Fast", b: "100 task × ≤ 10 step ≈ 7 분 (vllm). 광범위 sweep 가능" },
  ];
  s.addText("Why WebShop is the right primary testbed", {
    x: 0.5, y: 4.5, w: 12.3, h: 0.3,
    fontFace: HFONT, fontSize: 12, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });

  cols.forEach((c, i) => {
    const x = 0.5 + i * 2.46;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 4.85, w: 2.36, h: 1.95,
      fill: { color: C.white }, line: { color: C.rule, width: 0.5 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 4.85, w: 2.36, h: 0.4,
      fill: { color: C.amber }, line: { type: "none" },
    });
    s.addText(c.h, {
      x, y: 4.85, w: 2.36, h: 0.4,
      fontFace: HFONT, fontSize: 11, bold: true, color: C.white, align: "center", valign: "middle", margin: 0,
    });
    s.addText(c.b, {
      x: x + 0.15, y: 5.3, w: 2.06, h: 1.45,
      fontFace: KFONT, fontSize: 10.5, color: C.ink2, margin: 0,
    });
  });

  footer(s);
}

// =========================================================
// SLIDE 7 — Method: Conditions
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "5.  METHOD — CONDITIONS", "7 / 21",
    "테스트한 6개 condition × budget B ∈ {1, 2, 3, 4, 8, 16, 32}",
    "각 condition의 의도 + 어떤 heritage prediction을 테스트하는가");

  // Conditions table
  const ctbl = [
    [{ text: "Condition", options: { bold: true, fill: { color: C.ink }, color: C.amber } },
     { text: "Phase", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "center" } },
     { text: "변경점", options: { bold: true, fill: { color: C.ink }, color: C.amber } },
     { text: "테스트하는 가설", options: { bold: true, fill: { color: C.ink }, color: C.amber } },
     { text: "결과", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "center" } }],
    [{ text: "baseline (vanilla)", options: { bold: true } },
     { text: "0e", options: { align: "center" } },
     { text: "max_steps=15, no fallback", options: { fontSize: 11 } },
     { text: "Phase 1 oracle을 위한 ground truth", options: { fontSize: 11 } },
     { text: "8% loose", options: { align: "center", color: C.accent, fontSize: 11 } }],
    [{ text: "hard_truncation", options: { bold: true } },
     { text: "2", options: { align: "center" } },
     { text: "max_steps=B, naive fallback", options: { fontSize: 11 } },
     { text: "Budget 자체의 효과 (prompt 변화 없이)", options: { fontSize: 11 } },
     { text: "B=1 frontier", options: { align: "center", color: C.green, fontSize: 11 } }],
    [{ text: "budget_prompt", options: { bold: true } },
     { text: "2", options: { align: "center" } },
     { text: "+ system prompt에 budget 명시", options: { fontSize: 11 } },
     { text: "⑪ ⑮ — prompt-level budget conditioning", options: { fontSize: 11 } },
     { text: "⑮ refute", options: { align: "center", color: C.accent, fontSize: 11 } }],
    [{ text: "image_blind", options: { bold: true } },
     { text: "2", options: { align: "center" } },
     { text: "image_url block 제거", options: { fontSize: 11 } },
     { text: "㉒ — visual modality의 reward 기여", options: { fontSize: 11 } },
     { text: "Δ ≈ 0", options: { align: "center", color: C.green, fontSize: 11 } }],
    [{ text: "option_aware", options: { bold: true } },
     { text: "3b", options: { align: "center" } },
     { text: "naive → option-aware fallback", options: { fontSize: 11 } },
     { text: "Strict success ceiling", options: { fontSize: 11 } },
     { text: "0→47", options: { align: "center", color: C.green, bold: true, fontSize: 11 } }],
    [{ text: "asin_disambig", options: { bold: true } },
     { text: "3d-ii", options: { align: "center" } },
     { text: "+ 1 LLM call (ASIN re-rank)", options: { fontSize: 11 } },
     { text: "더 영리한 LLM iteration이 도움?", options: { fontSize: 11 } },
     { text: "47→38", options: { align: "center", color: C.accent, fontSize: 11 } }],
    [{ text: "synonym matcher", options: { bold: true } },
     { text: "3d-i", options: { align: "center" } },
     { text: "결정론적 매처 upgrade", options: { fontSize: 11 } },
     { text: "더 영리한 결정론적 정책이 도움?", options: { fontSize: 11 } },
     { text: "100/100 동일", options: { align: "center", color: C.muted, fontSize: 10 } }],
  ];
  s.addTable(ctbl, {
    x: 0.5, y: 2.0, w: 12.3, colW: [2.4, 0.7, 3.3, 3.8, 2.1],
    fontFace: KFONT, fontSize: 11.5, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Note
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 6.05, w: 12.3, h: 1.0,
    fill: { color: C.panel2 }, line: { color: C.amber, width: 0.5 },
  });
  s.addText([
    { text: "공통점  ", options: { bold: true, color: C.amber, fontSize: 12 } },
    { text: "모든 non-baseline condition이 ", options: { color: C.ink2, fontSize: 11.5 } },
    { text: "결정론적 forced-commit fallback", options: { bold: true, color: C.ink, fontSize: 11.5 } },
    { text: "을 wrap. 이게 없으면 low-B cell이 구조적으로 0-success → Pareto curve가 의미 없음. 다음 슬라이드에서 자세히.", options: { color: C.ink2, fontSize: 11.5 } },
  ], { x: 0.7, y: 6.15, w: 11.9, h: 0.85, fontFace: KFONT, valign: "middle", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 8 — Method: Forced-commit fallback (key methodological move)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "5.  METHOD — FORCED-COMMIT FALLBACK", "8 / 21",
    "핵심 methodological move: ‘LLM이 buy_now하기 전에 budget 소진되면 결정론적 stopping rule’",
    "Naive 변종 + Option-aware 변종 (Phase 3b)");

  // Two variants side by side
  // Variant 1: Naive
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 0.55,
    fill: { color: C.ink }, line: { type: "none" },
  });
  s.addText("Variant 1.  Naive fallback (Phase 2)", {
    x: 0.7, y: 2.0, w: 5.8, h: 0.55,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.amber, valign: "middle", margin: 0,
  });
  s.addText([
    { text: "Pseudocode", options: { bold: true, color: C.accent, fontSize: 11.5, breakLine: true } },
    { text: "if obs has buy_now-clickable:    buy_now()", options: { fontFace: MONO, fontSize: 11, color: C.ink, breakLine: true } },
    { text: "elif obs is search results:       click first ASIN", options: { fontFace: MONO, fontSize: 11, color: C.ink, breakLine: true } },
    { text: "elif obs is home/search bar:      search(goal_keywords)", options: { fontFace: MONO, fontSize: 11, color: C.ink, breakLine: true } },
    { text: "else:                              click first non-nav", options: { fontFace: MONO, fontSize: 11, color: C.ink, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "특성", options: { bold: true, color: C.accent, fontSize: 11.5, breakLine: true } },
    { text: "• 0 LLM 호출 (cost-of-pass의 분자에 0 기여)", options: { fontSize: 11, breakLine: true } },
    { text: "• 옵션 선택 안 함 → strict 성공률 ≤ 4/100", options: { fontSize: 11, breakLine: true } },
    { text: "• Phase 2의 모든 condition이 이 fallback wrap", options: { fontSize: 11, breakLine: true } },
    { text: "• B=1: LLM이 첫 search query 한 번 + 끝까지 fallback", options: { fontSize: 11 } },
  ], { x: 0.7, y: 2.6, w: 5.7, h: 4.3, fontFace: KFONT, color: C.ink2, paraSpaceAfter: 2, margin: 0 });

  // Variant 2: Option-aware
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.greenBg }, line: { color: C.green, width: 0.8 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 0.55,
    fill: { color: C.green }, line: { type: "none" },
  });
  s.addText("Variant 2.  Option-aware fallback (Phase 3b)", {
    x: 7.0, y: 2.0, w: 5.8, h: 0.55,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText([
    { text: "Pseudocode", options: { bold: true, color: C.green, fontSize: 11.5, breakLine: true } },
    { text: "specs = extract_options(goal_text)        # color, size, fit", options: { fontFace: MONO, fontSize: 10.5, color: C.ink, breakLine: true } },
    { text: "if obs has buy_now:                       buy_now()", options: { fontFace: MONO, fontSize: 10.5, color: C.ink, breakLine: true } },
    { text: "elif obs is product page with options:", options: { fontFace: MONO, fontSize: 10.5, color: C.ink, breakLine: true } },
    { text: "    for spec in specs:                     match_and_click(spec)", options: { fontFace: MONO, fontSize: 10.5, color: C.ink, breakLine: true } },
    { text: "    buy_now()", options: { fontFace: MONO, fontSize: 10.5, color: C.ink, breakLine: true } },
    { text: "...                                        # rest same as naive", options: { fontFace: MONO, fontSize: 10.5, color: C.ink, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "효과", options: { bold: true, color: C.green, fontSize: 11.5, breakLine: true } },
    { text: "• Strict 성공률 0–3/100 → ", options: { fontSize: 11 } },
    { text: "47/100", options: { fontSize: 13, bold: true, color: C.green } },
    { text: " (B=1, 같은 토큰)", options: { fontSize: 11, breakLine: true } },
    { text: "• 96/100 goal이 옵션 명시 (㉗)", options: { fontSize: 11, breakLine: true } },
    { text: "• 본 paper의 가장 효과적 방법론 변경", options: { fontSize: 11 } },
  ], { x: 7.0, y: 2.6, w: 5.7, h: 4.3, fontFace: KFONT, color: C.ink2, paraSpaceAfter: 2, margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 9 — Definitions (formal)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "6.  FORMAL DEFINITIONS", "9 / 21",
    "본 paper에서 사용하는 metric과 정의의 formal statement",
    "cost-of-pass · sufficiency-point · wasted-iteration-rate · threshold sweep");

  // Two columns
  // Left: cost-of-pass + threshold
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 2.4,
    fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
  });
  s.addText("Cost-of-pass  (Wang et al., 2508.02694)", {
    x: 0.7, y: 2.1, w: 5.6, h: 0.32,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.amber, margin: 0,
  });
  s.addText("cost-of-pass(θ) = Σ_T tokens(T) / |{T : reward(T) ≥ θ}|", {
    x: 0.7, y: 2.5, w: 5.6, h: 0.45,
    fontFace: MONO, fontSize: 13, color: C.ink, bold: true, margin: 0,
  });
  s.addText([
    { text: "θ는 reward threshold:  ", options: { color: C.ink2 } },
    { text: "loose (>0)", options: { bold: true, color: C.green } },
    { text: ", ", options: { color: C.ink2 } },
    { text: "medium (≥0.5)", options: { bold: true, color: C.amber } },
    { text: ", ", options: { color: C.ink2 } },
    { text: "strict (=1.0)", options: { bold: true, color: C.accent } },
    { text: ".", options: { color: C.ink2, breakLine: true } },
    { text: "단일 metric으로 정확도와 토큰 비용을 결합. 분모가 작으면(어려운 task) cost-of-pass가 폭발 — 본 paper는 cost-of-pass(θ)를 budget B의 함수로 sweep해서 ", options: { color: C.ink2 } },
    { text: "Pareto curve", options: { bold: true, color: C.ink } },
    { text: " 산출.", options: { color: C.ink2 } },
  ], { x: 0.7, y: 3.05, w: 5.6, h: 1.3, fontFace: KFONT, fontSize: 11, margin: 0 });

  // Left: sufficiency-point
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 4.55, w: 6.0, h: 2.4,
    fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
  });
  s.addText("Sufficiency-point  (본 paper의 새 metric)", {
    x: 0.7, y: 4.65, w: 5.6, h: 0.32,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.amber, margin: 0,
  });
  s.addText("k*(T, θ) = min { k ∈ [0, n] : reward(forced_commit(T[:k])) ≥ θ }", {
    x: 0.7, y: 5.05, w: 5.6, h: 0.5,
    fontFace: MONO, fontSize: 11.5, color: C.ink, bold: true, margin: 0,
  });
  s.addText([
    { text: "Trajectory T의 step k에서 ", options: { color: C.ink2 } },
    { text: "강제 commit", options: { bold: true, color: C.ink } },
    { text: "을 실행했을 때 threshold θ를 넘는 가장 작은 k.", options: { color: C.ink2, breakLine: true } },
    { text: "k* = 0이면 ‘에이전트가 step 0에 답을 알고 있었음’ → ", options: { color: C.ink2 } },
    { text: "zi-known", options: { bold: true, color: C.amber } },
    { text: " cohort. 그 외는 zi-unknown.", options: { color: C.ink2, breakLine: true } },
    { text: "Replayable env에서만 정의 가능 (WebShop ✓, GAIA ✗).", options: { italic: true, color: C.muted, fontSize: 10.5 } },
  ], { x: 0.7, y: 5.65, w: 5.6, h: 1.25, fontFace: KFONT, fontSize: 11, margin: 0 });

  // Right: wasted-iter rate + paired sign-test
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 2.4,
    fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
  });
  s.addText("Wasted-iteration rate", {
    x: 7.0, y: 2.1, w: 5.6, h: 0.32,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.amber, margin: 0,
  });
  s.addText("wasted_iter(T, θ) = max(0, n − k*(T, θ)) / n", {
    x: 7.0, y: 2.5, w: 5.6, h: 0.45,
    fontFace: MONO, fontSize: 12, color: C.ink, bold: true, margin: 0,
  });
  s.addText([
    { text: "에이전트가 답을 안 후 추가로 소비한 step의 비율. 0=완벽, 1=항상 max-out.", options: { color: C.ink2, breakLine: true } },
    { text: "Phase 1 ㉓에서 평균 0.971 (zi-known cohort).", options: { color: C.ink2 } },
  ], { x: 7.0, y: 3.05, w: 5.6, h: 1.3, fontFace: KFONT, fontSize: 11, margin: 0 });

  // Right: paired sign-test
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 4.55, w: 6.0, h: 2.4,
    fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
  });
  s.addText("Paired comparison + sign-test", {
    x: 7.0, y: 4.65, w: 5.6, h: 0.32,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.amber, margin: 0,
  });
  s.addText([
    { text: "동일한 100개 세션 (같은 goal·seed)을 두 condition에서 실행 → per-session reward delta. ", options: { color: C.ink2, breakLine: true } },
    { text: "Sign-test로 ‘B=1 vs B=2’ 같은 paired 비교의 statistical significance 검증. (㉘ p≈0.04, ㉜ p≈0.007)", options: { color: C.ink2 } },
  ], { x: 7.0, y: 5.05, w: 5.6, h: 1.85, fontFace: KFONT, fontSize: 11, margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 10 — Experiment 1: Phase 1 Sufficiency (㉓)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "7.  EXPERIMENTS — 7.1  SUFFICIENCY ANALYSIS", "10 / 21",
    "Phase 1 — 70/100 task에서 vanilla agent는 step 0에 이미 답을 알고 있음 (㉓)",
    "Heritage ⑧ ‘the model fails to recognize I already know’의 multi-step 발현");

  findingMark(s, 12.4, 0.85, "23", C.accent);

  // Left: figure
  s.addImage({
    path: `${FIG}/phase1_oracle_vs_agent_reward.png`,
    x: 0.5, y: 2.0, w: 6.0, h: 4.5,
    sizing: { type: "contain", w: 6.0, h: 4.5 },
  });
  s.addText("Figure 2.  Per-task scatter: agent final reward (X) vs oracle k=0 reward (Y).\nVertical band at agent=0 → oracle≈1.0이 핵심 시각화.", {
    x: 0.5, y: 6.5, w: 6.0, h: 0.5,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Right: result
  s.addText("Loose threshold (reward > 0)", {
    x: 6.8, y: 2.0, w: 6.0, h: 0.3,
    fontFace: HFONT, fontSize: 12, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });

  const rtbl = [
    [{ text: "metric", options: { bold: true, fill: { color: C.ink }, color: C.amber } },
     { text: "agent (n=70)", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "right" } },
     { text: "oracle k=0", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "right" } }],
    [{ text: "성공한 task", options: {} },
     { text: "—", options: { align: "right" } },
     { text: "70 / 100", options: { align: "right", bold: true, color: C.green } }],
    [{ text: "평균 reward", options: { fill: { color: C.panel } } },
     { text: "0.016", options: { align: "right", color: C.accent, fill: { color: C.panel } } },
     { text: "0.349 (×22)", options: { align: "right", bold: true, color: C.green, fill: { color: C.panel } } }],
    [{ text: "평균 step", options: {} },
     { text: "14.0 (max-out)", options: { align: "right", color: C.accent } },
     { text: "3.0", options: { align: "right", bold: true, color: C.green } }],
    [{ text: "평균 토큰", options: { fill: { color: C.panel } } },
     { text: "23,451", options: { align: "right", color: C.accent, fill: { color: C.panel } } },
     { text: "0", options: { align: "right", bold: true, color: C.green, fill: { color: C.panel } } }],
    [{ text: "wasted-iter rate", options: {} },
     { text: "—", options: { align: "right" } },
     { text: "0.971", options: { align: "right", bold: true, color: C.accent } }],
  ];
  s.addTable(rtbl, {
    x: 6.8, y: 2.4, w: 6.0, colW: [2.2, 2.0, 1.8],
    fontFace: KFONT, fontSize: 11, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Insight + verdict
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 4.7, w: 6.0, h: 2.25,
    fill: { color: C.panel2 }, line: { color: C.amber, width: 0.5 },
  });
  s.addText("Insight", {
    x: 7.0, y: 4.8, w: 5.6, h: 0.3,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });
  s.addText([
    { text: "Bottleneck은 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "stopping이지 exploration이 아님", options: { bold: true, color: C.ink, fontSize: 13 } },
    { text: ". ", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "Agent는 첫 observation (goal text + search bar)만으로 near-greedy commit 가능했지만, 옵션 클릭 루프에 빠져 ", options: { color: C.ink2, fontSize: 11.5 } },
    { text: "97.1%의 budget을 낭비", options: { bold: true, color: C.accent, fontSize: 12 } },
    { text: ".", options: { color: C.ink2, fontSize: 11.5, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "→ Heritage ⑧ ", options: { color: C.ink2, fontSize: 11.5 } },
    { text: "강력 corroborate", options: { bold: true, color: C.green, fontSize: 12 } },
    { text: " (multi-step에서도 동일 패턴)", options: { color: C.ink2, fontSize: 11.5 } },
  ], { x: 7.0, y: 5.15, w: 5.6, h: 1.7, fontFace: KFONT, valign: "top", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 11 — Experiment 2: Phase 2 Pareto (㉔ ㉕)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "7.  EXPERIMENTS — 7.2  PARETO SWEEP", "11 / 21",
    "Phase 2 — 단 한 번의 LLM 호출 + 결정론적 fallback이 frontier에 위치 (㉔)",
    "Budget B를 sweep해도 cost-of-pass는 거의 지수적으로 증가;  ⑮ refute (㉕)");

  findingMark(s, 11.6, 0.85, "24", C.green);
  findingMark(s, 12.2, 0.85, "25", C.accent);

  // Figure (left)
  s.addImage({
    path: `${FIG}/phase2_pareto.png`,
    x: 0.5, y: 2.0, w: 6.5, h: 4.6,
    sizing: { type: "contain", w: 6.5, h: 4.6 },
  });
  s.addText("Figure 3.  Pareto: cost-of-pass (Y, log) vs loose-success (X). 왼쪽-위가 좋음.\nB=1 hard_truncation = leftmost frontier point (323 토큰 / loose-success).", {
    x: 0.5, y: 6.6, w: 6.5, h: 0.4,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Right: cost-of-pass table
  s.addText("Cost-of-pass(loose) by Budget B", {
    x: 7.3, y: 2.0, w: 5.5, h: 0.3,
    fontFace: HFONT, fontSize: 12, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });

  const cpt = [
    [{ text: "B", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "center" } },
     { text: "budget_prompt", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "right" } },
     { text: "hard_truncation", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "right" } }],
    [{ text: "1", options: { align: "center", bold: true, color: C.green, fill: { color: C.greenBg } } },
     { text: "417", options: { align: "right", fill: { color: C.greenBg } } },
     { text: "323", options: { align: "right", color: C.green, bold: true, fill: { color: C.greenBg } } }],
    [{ text: "2", options: { align: "center" } }, { text: "4,040", options: { align: "right" } }, { text: "3,973", options: { align: "right" } }],
    [{ text: "3", options: { align: "center", color: C.accent, bold: true, fill: { color: C.cherryBg } } },
     { text: "6,209", options: { align: "right", fill: { color: C.cherryBg } } },
     { text: "5,834", options: { align: "right", fill: { color: C.cherryBg } } }],
    [{ text: "4", options: { align: "center" } }, { text: "8,030", options: { align: "right" } }, { text: "7,346", options: { align: "right" } }],
    [{ text: "8", options: { align: "center" } }, { text: "16,566", options: { align: "right" } }, { text: "14,232", options: { align: "right" } }],
    [{ text: "32", options: { align: "center" } }, { text: "60,427", options: { align: "right" } }, { text: "52,871", options: { align: "right" } }],
  ];
  s.addTable(cpt, {
    x: 7.3, y: 2.4, w: 5.5, colW: [0.7, 2.4, 2.4],
    fontFace: KFONT, fontSize: 11, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Insight box
  s.addShape(pres.shapes.RECTANGLE, {
    x: 7.3, y: 5.0, w: 5.5, h: 1.95,
    fill: { color: C.ink }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 7.3, y: 5.0, w: 0.12, h: 1.95,
    fill: { color: C.amber }, line: { type: "none" },
  });
  s.addText("Two findings", {
    x: 7.5, y: 5.05, w: 5.2, h: 0.3,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });
  s.addText([
    { text: "㉔  ", options: { bold: true, color: C.green, fontSize: 13 } },
    { text: "B=1 hard_truncation이 frontier — 단 한 번의 LLM 호출 (~300 토큰) + 결정론적 fallback이 cost-of-pass 323 / loose-success.", options: { color: C.white, fontSize: 11 } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "㉕  ", options: { bold: true, color: C.accent, fontSize: 13 } },
    { text: "B=3 cell을 직접 실행 — anomaly 없음. Single-image MCQ에서의 ‘b=3 anti-calibration flip’ (heritage ⑮)이 agent loop으로 generalize 안 됨.", options: { color: C.white, fontSize: 11 } },
  ], { x: 7.5, y: 5.4, w: 5.2, h: 1.5, fontFace: KFONT, valign: "top", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 12 — Experiment 3: Image-blind (㉖)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "7.  EXPERIMENTS — 7.3  IMAGE-BLIND ABLATION", "12 / 21",
    "Phase 2 — 이미지 제거해도 reward 변화 ≈ 0, 토큰 비용 절반 (㉖)",
    "Heritage ㉒ ‘vanilla abstention is image-blind’를 multi-step에서 강력 confirm");

  findingMark(s, 12.4, 0.85, "26", C.green);

  // Top: 4 stat cards (in a row)
  const stats = [
    { big: "−0.026", small: "reward delta\n(blind − vanilla, NS)", col: C.green },
    { big: "p≈0.6", small: "sign-test (paired)\n23 vs 27 split", col: C.muted },
    { big: "1/2", small: "토큰 비용\n(image_url block 제거)", col: C.amber },
    { big: "0.95", small: "same-first-action rate\n(fallback 공유)", col: C.ink },
  ];
  stats.forEach((st, i) => {
    const x = 0.5 + i * 3.13;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 2.95, h: 1.4,
      fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 0.08, h: 1.4,
      fill: { color: st.col }, line: { type: "none" },
    });
    s.addText(st.big, {
      x: x + 0.2, y: 2.05, w: 2.7, h: 0.7,
      fontFace: HFONT, fontSize: 26, bold: true, color: st.col, valign: "bottom", margin: 0,
    });
    s.addText(st.small, {
      x: x + 0.2, y: 2.78, w: 2.7, h: 0.55,
      fontFace: KFONT, fontSize: 10.5, color: C.ink2, margin: 0,
    });
  });

  // Figure (left)
  s.addImage({
    path: `${FIG}/phase2_image_blind_first_divergence.png`,
    x: 0.5, y: 3.6, w: 6.5, h: 3.0,
    sizing: { type: "contain", w: 6.5, h: 3.0 },
  });
  s.addText("Figure 4.  First-divergence step distribution. Action은 step 0부터 즉시 갈라지지만, reward 분포는 동일.", {
    x: 0.5, y: 6.6, w: 6.5, h: 0.4,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Right: interpretation
  s.addShape(pres.shapes.RECTANGLE, {
    x: 7.3, y: 3.6, w: 5.5, h: 3.4,
    fill: { color: C.greenBg }, line: { color: C.green, width: 0.5 },
  });
  s.addText("Interpretation", {
    x: 7.5, y: 3.7, w: 5.1, h: 0.3,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.green, charSpacing: 4, margin: 0,
  });
  s.addText([
    { text: "에이전트는 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "이미지를 ‘보고’", options: { bold: true, color: C.ink, fontSize: 12 } },
    { text: " 다른 action을 선택 (Jaccard 0.44).", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "그러나 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "최종 reward 분포는 동일", options: { bold: true, color: C.ink, fontSize: 12 } },
    { text: " — 이미지가 final reward를 옮길 정보를 운반 안 함.", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "→ ", options: { color: C.ink2, fontSize: 12 } },
    { text: "Image-blind가 cost-of-pass에서 strict Pareto-better", options: { bold: true, color: C.green, fontSize: 12 } },
    { text: ". Text-only LLM이 절반 비용으로 매칭.", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "Heritage ㉒ ", options: { color: C.ink2, fontSize: 12 } },
    { text: "강력 confirm", options: { bold: true, color: C.green, fontSize: 12 } },
    { text: ".", options: { color: C.ink2, fontSize: 12 } },
  ], { x: 7.5, y: 4.05, w: 5.1, h: 2.85, fontFace: KFONT, valign: "top", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 13 — Experiment 4: Option-aware (㉗ ㉘)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "7.  EXPERIMENTS — 7.4  OPTION-AWARE FALLBACK", "13 / 21",
    "Phase 3b — Strict 0–3/100 → 47/100 같은 토큰 비용에서 (㉘)",
    "Static 분석 (㉗): 96/100 goal이 옵션 명시 → 옵션 처리가 dominant lever");

  findingMark(s, 11.6, 0.85, "27", C.amber);
  findingMark(s, 12.2, 0.85, "28", C.green);

  // Figure (left)
  s.addImage({
    path: `${FIG}/phase3b_pareto_strict.png`,
    x: 0.4, y: 2.0, w: 6.4, h: 4.6,
    sizing: { type: "contain", w: 6.4, h: 4.6 },
  });
  s.addText("Figure 5.  Strict Pareto. Green = option-aware; orange = naive (mostly ∞). B=1 dominant.", {
    x: 0.4, y: 6.6, w: 6.4, h: 0.4,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Right: result table + verdict
  s.addText("Strict success (reward = 1.0) by Budget B", {
    x: 7.0, y: 2.0, w: 5.8, h: 0.3,
    fontFace: HFONT, fontSize: 12, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });

  const stbl = [
    [{ text: "B", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "center" } },
     { text: "Phase 2 naive", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "right" } },
     { text: "Phase 3b option-aware", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "right" } }],
    [{ text: "1", options: { align: "center", bold: true, color: C.green, fill: { color: C.greenBg } } },
     { text: "0 / 100", options: { align: "right", color: C.accent, fill: { color: C.greenBg } } },
     { text: "47 / 100  ★", options: { align: "right", color: C.green, bold: true, fill: { color: C.greenBg } } }],
    [{ text: "2", options: { align: "center" } },
     { text: "1 / 100", options: { align: "right", color: C.accent } },
     { text: "40 / 100", options: { align: "right" } }],
    [{ text: "4", options: { align: "center" } },
     { text: "3 / 100", options: { align: "right", color: C.accent } },
     { text: "44 / 100", options: { align: "right" } }],
    [{ text: "8", options: { align: "center" } },
     { text: "3 / 100", options: { align: "right", color: C.accent } },
     { text: "45 / 100", options: { align: "right" } }],
  ];
  s.addTable(stbl, {
    x: 7.0, y: 2.4, w: 5.8, colW: [0.7, 2.5, 2.6],
    fontFace: KFONT, fontSize: 11, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Big number callout
  s.addShape(pres.shapes.RECTANGLE, {
    x: 7.0, y: 4.5, w: 5.8, h: 1.3,
    fill: { color: C.greenBg }, line: { color: C.green, width: 0.8 },
  });
  s.addText([
    { text: "Cost-of-pass(strict) at B=1:  ", options: { color: C.ink2, fontSize: 13 } },
    { text: "647 토큰", options: { fontSize: 24, bold: true, color: C.green } },
    { text: " / strict-success", options: { color: C.ink2, fontSize: 13, breakLine: true } },
    { text: "Phase 0e baseline 대비 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "1,821× 절감", options: { fontSize: 14, bold: true, color: C.green } },
    { text: " · 이 paper의 cumulative best.", options: { color: C.ink2, fontSize: 12 } },
  ], { x: 7.2, y: 4.6, w: 5.5, h: 1.1, fontFace: KFONT, valign: "middle", margin: 0 });

  // Verdict
  s.addText([
    { text: "관찰  ", options: { bold: true, color: C.amber, fontSize: 11.5 } },
    { text: "B=1이 dominant — option-aware fallback에서도 모든 B≥2가 paired sign-test에서 net-negative (㉘ p≈0.04, ㉜ p≈0.007).", options: { color: C.ink2, fontSize: 11 } },
  ], { x: 7.0, y: 5.95, w: 5.8, h: 1.0, fontFace: KFONT, valign: "top", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 14 — Experiment 5: Iteration mechanism (㉜)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "7.  EXPERIMENTS — 7.5  ITERATION MECHANISM", "14 / 21",
    "Phase 3 — Why does iteration fail?  Re-search가 87% 손해, 66%는 query 정보 떨어뜨림 (㉜)",
    "B=2 step-1 LLM action을 종류로 stratify → mechanism까지 환원");

  findingMark(s, 12.4, 0.85, "32", C.accent);

  // Figure (full width)
  s.addImage({
    path: `${FIG}/phase3b_b2_action_stratified.png`,
    x: 0.4, y: 2.0, w: 12.5, h: 3.2,
    sizing: { type: "contain", w: 12.5, h: 3.2 },
  });
  s.addText("Figure 6.  좌측: B=2 step-1 LLM action을 re-search (n=35) vs click-ASIN (n=65)으로 split. Re-search 13/15 손해, p≈0.007. 우측: re-search query length 분포 — 66%가 원본 query보다 짧음.", {
    x: 0.4, y: 5.2, w: 12.5, h: 0.5,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Concrete example (bottom)
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 5.85, w: 6.0, h: 1.1,
    fill: { color: C.greenBg }, line: { color: C.green, width: 0.5 },
  });
  s.addText("✓  원본 goal-derived query (B=1)", {
    x: 0.7, y: 5.9, w: 5.6, h: 0.28,
    fontFace: HFONT, fontSize: 10, bold: true, color: C.green, margin: 0,
  });
  s.addText("\"x-large lightweight long-sleeve color block hoodies men under 60\"", {
    x: 0.7, y: 6.18, w: 5.6, h: 0.4,
    fontFace: KFONT, fontSize: 11, italic: true, color: C.ink, margin: 0,
  });
  s.addText("→ 모든 attribute 보존 → BM25에 right product 도달", {
    x: 0.7, y: 6.55, w: 5.6, h: 0.3,
    fontFace: KFONT, fontSize: 10, color: C.muted, margin: 0,
  });

  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 5.85, w: 6.0, h: 1.1,
    fill: { color: C.cherryBg }, line: { color: C.accent, width: 0.5 },
  });
  s.addText("✗  LLM의 re-search query (B=2 step 1)", {
    x: 7.0, y: 5.9, w: 5.6, h: 0.28,
    fontFace: HFONT, fontSize: 10, bold: true, color: C.accent, margin: 0,
  });
  s.addText("\"long sleeve hoodies for men\"", {
    x: 7.0, y: 6.18, w: 5.6, h: 0.4,
    fontFace: KFONT, fontSize: 11, italic: true, color: C.ink, margin: 0,
  });
  s.addText("→ size · lightweight · color-block · price 모두 누락 → BM25 노이즈", {
    x: 7.0, y: 6.55, w: 5.6, h: 0.3,
    fontFace: KFONT, fontSize: 10, color: C.muted, margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 15 — Experiment 6: Negative results (㉚ ㉛)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "7.  EXPERIMENTS — 7.6  NEGATIVE RESULTS", "15 / 21",
    "더 영리한 LLM 호출 (㉚) · 더 영리한 결정론적 매처 (㉛) 모두 cost-of-pass 개선 ⊘",
    "이 paper에서 수많은 ‘fix attempt’가 모두 net-negative — frontier B=1+option-aware 변경 못함");

  findingMark(s, 11.6, 0.85, "30", C.accent);
  findingMark(s, 12.2, 0.85, "31", C.muted);

  // Two cards side by side
  // Card 1: ㉚ ASIN re-rank
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.cherryBg }, line: { color: C.accent, width: 0.8 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 0.55,
    fill: { color: C.accent }, line: { type: "none" },
  });
  s.addText("㉚  LLM ASIN re-ranking", {
    x: 0.7, y: 2.0, w: 5.6, h: 0.55,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText("Setup", {
    x: 0.7, y: 2.7, w: 5.6, h: 0.3,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.accent, charSpacing: 4, margin: 0,
  });
  s.addText("Phase 3b option-aware + 1 LLM call: BM25 결과 ASIN 후보 중 best 고르기 (constrained-to-retrieval)", {
    x: 0.7, y: 3.0, w: 5.6, h: 0.5,
    fontFace: KFONT, fontSize: 11, color: C.ink2, margin: 0,
  });
  s.addText("Result", {
    x: 0.7, y: 3.5, w: 5.6, h: 0.3,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.accent, charSpacing: 4, margin: 0,
  });
  const t1 = [
    [{ text: "metric", options: { fill: { color: C.ink }, color: C.amber, bold: true, fontSize: 10 } },
     { text: "B=1 baseline", options: { fill: { color: C.ink }, color: C.amber, bold: true, align: "right", fontSize: 10 } },
     { text: "+ ASIN re-rank", options: { fill: { color: C.ink }, color: C.amber, bold: true, align: "right", fontSize: 10 } }],
    [{ text: "strict success", options: { fontSize: 10.5 } },
     { text: "47", options: { align: "right", fontSize: 10.5 } },
     { text: "38 (−9)", options: { align: "right", color: C.accent, bold: true, fontSize: 10.5 } }],
    [{ text: "mean reward", options: { fontSize: 10.5 } },
     { text: "0.71", options: { align: "right", fontSize: 10.5 } },
     { text: "0.58", options: { align: "right", color: C.accent, bold: true, fontSize: 10.5 } }],
    [{ text: "cost-of-pass(strict)", options: { fontSize: 10.5 } },
     { text: "647", options: { align: "right", fontSize: 10.5 } },
     { text: "≈ 15× 악화", options: { align: "right", color: C.accent, bold: true, fontSize: 10.5 } }],
  ];
  s.addTable(t1, {
    x: 0.7, y: 3.85, w: 5.6, colW: [2.6, 1.5, 1.5],
    fontFace: KFONT, fontSize: 10.5, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 6.05, w: 6.0, h: 0.9,
    fill: { color: C.ink }, line: { type: "none" },
  });
  s.addText([
    { text: "Verdict  ", options: { bold: true, color: C.accent, fontSize: 10 } },
    { text: "가장 LLM-친화적 형태의 추가 호출조차 net-negative. BM25 첫 결과 > LLM 선택 (retrieval-LLM mismatch).", options: { color: C.white, italic: true, fontSize: 10.5 } },
  ], { x: 0.7, y: 6.05, w: 5.6, h: 0.9, fontFace: KFONT, valign: "middle", margin: 0 });

  // Card 2: ㉛ synonym matcher
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.panel }, line: { color: C.muted, width: 0.8 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 0.55,
    fill: { color: C.muted }, line: { type: "none" },
  });
  s.addText("㉛  Synonym + prefix-strip matcher", {
    x: 7.0, y: 2.0, w: 5.6, h: 0.55,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText("Setup", {
    x: 7.0, y: 2.7, w: 5.6, h: 0.3,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.muted, charSpacing: 4, margin: 0,
  });
  s.addText("OptionAwareCommitter + synonym table: heather grey↔gray, prefix-strip 등으로 더 많이 click", {
    x: 7.0, y: 3.0, w: 5.6, h: 0.5,
    fontFace: KFONT, fontSize: 11, color: C.ink2, margin: 0,
  });
  s.addText("Result", {
    x: 7.0, y: 3.5, w: 5.6, h: 0.3,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.muted, charSpacing: 4, margin: 0,
  });
  const t2 = [
    [{ text: "metric", options: { fill: { color: C.ink }, color: C.amber, bold: true, fontSize: 10 } },
     { text: "baseline", options: { fill: { color: C.ink }, color: C.amber, bold: true, align: "right", fontSize: 10 } },
     { text: "+ matcher", options: { fill: { color: C.ink }, color: C.amber, bold: true, align: "right", fontSize: 10 } }],
    [{ text: "n_extra_clicks", options: { fontSize: 10.5 } },
     { text: "—", options: { align: "right", fontSize: 10.5 } },
     { text: "+19", options: { align: "right", fontSize: 10.5 } }],
    [{ text: "strict success", options: { fontSize: 10.5 } },
     { text: "47", options: { align: "right", fontSize: 10.5 } },
     { text: "47 (no change)", options: { align: "right", color: C.muted, bold: true, fontSize: 10.5 } }],
    [{ text: "100/100 reward", options: { fontSize: 10.5 } },
     { text: "—", options: { align: "right", fontSize: 10.5 } },
     { text: "동일", options: { align: "right", color: C.muted, bold: true, fontSize: 10.5 } }],
  ];
  s.addTable(t2, {
    x: 7.0, y: 3.85, w: 5.6, colW: [2.6, 1.5, 1.5],
    fontFace: KFONT, fontSize: 10.5, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 6.05, w: 6.0, h: 0.9,
    fill: { color: C.ink }, line: { type: "none" },
  });
  s.addText([
    { text: "Verdict  ", options: { bold: true, color: C.amber, fontSize: 10 } },
    { text: "WebShop reward는 exact-match만 credit. 결정론적 strict ceiling은 47 (㉗의 정적 96 아님). 더 영리한 매처 ⊘.", options: { color: C.white, italic: true, fontSize: 10.5 } },
  ], { x: 7.0, y: 6.05, w: 5.6, h: 0.9, fontFace: KFONT, valign: "middle", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 16 — Experiment 7: Cohort split (㉞)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "7.  EXPERIMENTS — 7.7  COHORT-STRATIFIED HARM", "16 / 21",
    "Phase 3 — Hard goal에서 iteration이 더 해롭다 (㉞)",
    "Heritage ⑪ ‘saves hard’의 direction-refute — magnitude는 zi-unknown에서 2× 큼");

  findingMark(s, 12.4, 0.85, "34", C.accent);

  // Setup
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 12.3, h: 1.0,
    fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
  });
  s.addText([
    { text: "Setup  ", options: { bold: true, color: C.amber, fontSize: 12 } },
    { text: "㉘의 paired comparison (B=1 vs B=2/4/8)을 Phase 1 sufficiency 라벨로 stratify:  ", options: { color: C.ink2, fontSize: 12 } },
    { text: "zi-known", options: { bold: true, color: C.green, fontSize: 12 } },
    { text: " (n=70, oracle이 step 0에 답 알고 있던 cohort) vs ", options: { color: C.ink2, fontSize: 12 } },
    { text: "zi-unknown", options: { bold: true, color: C.accent, fontSize: 12 } },
    { text: " (n=30, ‘진짜 어려운’ goal cohort).", options: { color: C.ink2, fontSize: 12 } },
  ], { x: 0.7, y: 2.1, w: 11.9, h: 0.8, fontFace: KFONT, valign: "middle", margin: 0 });

  // Result table
  const ctbl = [
    [{ text: "comparison", options: { bold: true, fill: { color: C.ink }, color: C.amber } },
     { text: "cohort", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "center" } },
     { text: "n", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "center" } },
     { text: "worse-rate", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "right" } },
     { text: "mean Δreward", options: { bold: true, fill: { color: C.ink }, color: C.amber, align: "right" } },
     { text: "interpretation", options: { bold: true, fill: { color: C.ink }, color: C.amber } }],
    [{ text: "B=1 vs B=2", options: {} },
     { text: "zi-known", options: { align: "center", color: C.green } },
     { text: "70", options: { align: "center" } },
     { text: "63%", options: { align: "right" } },
     { text: "−0.07", options: { align: "right", color: C.accent } },
     { text: "easy goal에서도 iteration이 손해 (size 작음)", options: { fontSize: 10.5 } }],
    [{ text: "B=1 vs B=2", options: { fill: { color: C.cherryBg } } },
     { text: "zi-unknown", options: { align: "center", color: C.accent, fill: { color: C.cherryBg } } },
     { text: "30", options: { align: "center", fill: { color: C.cherryBg } } },
     { text: "63%", options: { align: "right", fill: { color: C.cherryBg } } },
     { text: "−0.13 (×2)", options: { align: "right", color: C.accent, bold: true, fill: { color: C.cherryBg } } },
     { text: "hard goal에서 iteration이 2× 더 해로움 ★", options: { fontSize: 10.5, bold: true, fill: { color: C.cherryBg } } }],
    [{ text: "B=1 vs B=4", options: {} },
     { text: "zi-known", options: { align: "center", color: C.green } },
     { text: "70", options: { align: "center" } },
     { text: "61%", options: { align: "right" } },
     { text: "−0.06", options: { align: "right", color: C.accent } },
     { text: "B=4도 동일 패턴", options: { fontSize: 10.5 } }],
    [{ text: "B=1 vs B=4", options: { fill: { color: C.cherryBg } } },
     { text: "zi-unknown", options: { align: "center", color: C.accent, fill: { color: C.cherryBg } } },
     { text: "30", options: { align: "center", fill: { color: C.cherryBg } } },
     { text: "67%", options: { align: "right", fill: { color: C.cherryBg } } },
     { text: "−0.12 (≈2×)", options: { align: "right", color: C.accent, bold: true, fill: { color: C.cherryBg } } },
     { text: "확장 — magnitude 일관", options: { fontSize: 10.5, fill: { color: C.cherryBg } } }],
  ];
  s.addTable(ctbl, {
    x: 0.5, y: 3.2, w: 12.3, colW: [1.7, 1.4, 0.6, 1.4, 1.6, 5.6],
    fontFace: KFONT, fontSize: 11, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Verdict
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 5.2, w: 12.3, h: 1.7,
    fill: { color: C.ink }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 5.2, w: 0.15, h: 1.7,
    fill: { color: C.amber }, line: { type: "none" },
  });
  s.addText("Verdict  →  Heritage ⑪의 direction-refute", {
    x: 0.85, y: 5.3, w: 11.8, h: 0.4,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });
  s.addText([
    { text: "Single-image MCQ에서의 ⑪은 “budget hurts easy / saves hard”를 예측. ", options: { color: C.white, fontSize: 12 } },
    { text: "Agent loop에서는 worse-rate가 cohort-invariant (~63%) 이고, magnitude는 hard cohort에서 2× 더 큼 — 즉 ", options: { color: "F3F4F6", fontSize: 12 } },
    { text: "hard goal에서 iteration이 *더* 해롭다", options: { bold: true, color: C.amber, fontSize: 13 } },
    { text: ".", options: { color: "F3F4F6", fontSize: 12, breakLine: true } },
    { text: "이유 (mechanism, ㉜와 일치): re-search가 정보를 떨어뜨릴 때, 검색이 이미 어려웠던 goal에서 정보 손실의 비용이 더 큼.", options: { color: "F3F4F6", fontSize: 11.5 } },
  ], { x: 0.85, y: 5.7, w: 11.8, h: 1.15, fontFace: KFONT, valign: "top", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 17 — Experiment 8: Cross-domain validation (㉝)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "7.  EXPERIMENTS — 7.8  CROSS-DOMAIN VALIDATION", "17 / 21",
    "Phase 4B — HAL GAIA 리더보드 32 agents에서 같은 패턴이 replicate (㉝)",
    "Controlled (WebShop) + observational (GAIA) cross-benchmark replication");

  findingMark(s, 12.4, 0.85, "33", C.green);

  // Stat cards
  const stats = [
    { big: "26 / 32", small: "Pareto-dominated\nagents (81%)", col: C.accent },
    { big: "6 / 6", small: "Frontier 점이 모두\nleaner framework", col: C.green },
    { big: "14 / 15", small: "Same-model paired에서\nleaner win", col: C.amber },
    { big: "3.3×", small: "median cost-of-pass\nadvantage (leaner)", col: C.ink },
  ];
  stats.forEach((st, i) => {
    const x = 0.5 + i * 3.13;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 2.95, h: 1.4,
      fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 0.08, h: 1.4,
      fill: { color: st.col }, line: { type: "none" },
    });
    s.addText(st.big, {
      x: x + 0.2, y: 2.05, w: 2.7, h: 0.7,
      fontFace: HFONT, fontSize: 22, bold: true, color: st.col, valign: "bottom", margin: 0,
    });
    s.addText(st.small, {
      x: x + 0.2, y: 2.78, w: 2.7, h: 0.55,
      fontFace: KFONT, fontSize: 10.5, color: C.ink2, margin: 0,
    });
  });

  // Two figures
  s.addImage({
    path: `${FIG}/hal_leaderboard_pareto.png`,
    x: 0.4, y: 3.55, w: 6.4, h: 3.2,
    sizing: { type: "contain", w: 6.4, h: 3.2 },
  });
  s.addText("Figure 7.  GAIA Pareto. 검은 점선 = frontier; 모든 6 frontier 점이 HAL Generalist (leaner).", {
    x: 0.4, y: 6.75, w: 6.4, h: 0.25,
    fontFace: KFONT, fontSize: 9.5, italic: true, color: C.muted, align: "center", margin: 0,
  });

  s.addImage({
    path: `${FIG}/hal_leaderboard_paired_models.png`,
    x: 6.9, y: 3.55, w: 6.0, h: 3.2,
    sizing: { type: "contain", w: 6.0, h: 3.2 },
  });
  s.addText("Figure 8.  Same-model paired (15 LLMs). 좌: 정확도. 우: cost-of-pass (log). Leaner 14/15 win.", {
    x: 6.9, y: 6.75, w: 6.0, h: 0.25,
    fontFace: KFONT, fontSize: 9.5, italic: true, color: C.muted, align: "center", margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 18 — Discussion: Why iteration fails
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "8.  DISCUSSION", "18 / 21",
    "Why does iteration fail in retrieval-shaped benchmarks?",
    "Information-theoretic + retrieval-LLM mismatch — 두 갈래의 mechanism");

  // Two columns
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.white }, line: { color: C.rule, width: 0.5 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 0.55,
    fill: { color: C.amber }, line: { type: "none" },
  });
  s.addText("8.1  Information-theoretic", {
    x: 0.7, y: 2.0, w: 5.6, h: 0.55,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText([
    { text: "WebShop의 goal text는 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "auto-generated", options: { italic: true, color: C.ink, fontSize: 12 } },
    { text: "이고 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "모든 attribute spec을 포함", options: { bold: true, color: C.ink, fontSize: 12 } },
    { text: ".", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "어떤 LLM rewrite도 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "원본 spec의 strict subset", options: { bold: true, color: C.accent, fontSize: 12 } },
    { text: " — LLM은 inject할 외부 지식이 없음.", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "→ Phase 3 ㉜에서 직접 관찰: 66% re-search query가 원본보다 짧음 (정보 누락).", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "Hard goal (zi-unknown)에서 magnitude 2× — 정보가 이미 부족한 상태에서 추가 손실의 marginal harm이 더 큼 (㉞).", options: { color: C.ink2, fontSize: 11.5 } },
  ], { x: 0.7, y: 2.65, w: 5.6, h: 4.2, fontFace: KFONT, paraSpaceAfter: 2, margin: 0 });

  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.white }, line: { color: C.rule, width: 0.5 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 0.55,
    fill: { color: C.amber }, line: { type: "none" },
  });
  s.addText("8.2  Retrieval-LLM mismatch", {
    x: 7.0, y: 2.0, w: 5.6, h: 0.55,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText([
    { text: "BM25의 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "text-overlap signal", options: { bold: true, color: C.ink, fontSize: 12 } },
    { text: "이 downstream attribute-availability 예측의 right proxy.", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "반면 LLM이 받는 input은 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "product title만", options: { bold: true, color: C.accent, fontSize: 12 } },
    { text: ". 필요한 predictor (product X의 option page에 ‘heather-blue’ 있나?)는 title에서 ", options: { color: C.ink2, fontSize: 12 } },
    { text: "computable 안 함", options: { italic: true, color: C.ink, fontSize: 12 } },
    { text: ".", options: { color: C.ink2, fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "→ LLM은 high-precision text-overlap signal을 high-noise title-semantics signal로 trade. ㉚의 ASIN re-rank 결과가 BM25 첫 결과보다 나쁜 이유.", options: { color: C.ink2, fontSize: 11.5 } },
  ], { x: 7.0, y: 2.65, w: 5.6, h: 4.2, fontFace: KFONT, paraSpaceAfter: 2, margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 19 — Conclusion (operational rule)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "9.  CONCLUSION", "19 / 21",
    "한 줄 운영 규칙 — 그리고 그것이 함축하는 VLM agent design 원칙",
    "‘LLM 호출 수’가 아니라 ‘LLM의 역할’을 specific high-leverage step에 bound");

  // Big rule callout
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 12.3, h: 2.0,
    fill: { color: C.ink }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 0.2, h: 2.0,
    fill: { color: C.amber }, line: { type: "none" },
  });
  s.addText("OPERATIONAL RULE", {
    x: 0.95, y: 2.15, w: 11.5, h: 0.35,
    fontFace: HFONT, fontSize: 11, bold: true, color: C.amber, charSpacing: 6, margin: 0,
  });
  s.addText("“LLM이 retrieval call을 재발행하지 못하게 하라.”", {
    x: 0.95, y: 2.55, w: 11.5, h: 0.7,
    fontFace: HFONT, fontSize: 28, bold: true, italic: true, color: C.white, margin: 0,
  });
  s.addText("한 번의 LLM-generated search query가 retrieval-shaped 벤치마크에서 LLM이 가치 더하는 유일한 step.\n이후 모든 step (옵션 선택, attribute 매칭, stopping)은 결정론적 정책이 더 잘 다룸.", {
    x: 0.95, y: 3.3, w: 11.5, h: 0.65,
    fontFace: KFONT, fontSize: 13, color: "E5E7EB", margin: 0,
  });

  // Implications row
  s.addText("Implications for VLM agent design", {
    x: 0.5, y: 4.2, w: 12.3, h: 0.3,
    fontFace: HFONT, fontSize: 12, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });

  const imps = [
    {
      t: "Shift the framing",
      d: "‘More iteration = more capability’의 reflexive 선택은 retrieval-shaped 벤치마크에서 틀림. Cost-aware design은 LLM 역할의 *bound*가 핵심.",
    },
    {
      t: "Generalize FrugalGPT",
      d: "FrugalGPT의 “$0.001 task에 $0.10 모델 안 돌리기” 원칙의 multimodal 일반화. Model-size level이 아니라 step-type level에 적용.",
    },
    {
      t: "Practical takeaway",
      d: "WebShop 같은 retrieval-shaped 벤치마크 한정: B=1 + option-aware fallback. 다른 환경 (research-style multi-tool)에서는 cost-of-pass sweep으로 다시 측정 필요.",
    },
  ];
  imps.forEach((im, i) => {
    const x = 0.5 + i * 4.27;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 4.55, w: 4.05, h: 2.4,
      fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 4.55, w: 4.05, h: 0.05,
      fill: { color: C.amber }, line: { type: "none" },
    });
    s.addText(im.t, {
      x: x + 0.2, y: 4.7, w: 3.7, h: 0.4,
      fontFace: HFONT, fontSize: 13, bold: true, color: C.ink, margin: 0,
    });
    s.addText(im.d, {
      x: x + 0.2, y: 5.15, w: 3.7, h: 1.7,
      fontFace: KFONT, fontSize: 11.5, color: C.ink2, margin: 0,
    });
  });

  footer(s);
}

// =========================================================
// SLIDE 20 — Novelty + Weakness
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "10.  NOVELTY · WEAKNESS", "20 / 21",
    "이 작업의 강한 부분과 약한 부분 — paper reviewer perspective",
    "Honest self-review;  Section 7 limitations 의 prose 초안");

  // Left: novelty
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.greenBg }, line: { color: C.green, width: 0.8 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 0.55,
    fill: { color: C.green }, line: { type: "none" },
  });
  s.addText("Novelty (이 paper의 강점)", {
    x: 0.7, y: 2.0, w: 5.6, h: 0.55,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText([
    { text: "1.  Cost-of-pass for VLM agents", options: { bold: true, color: C.green, fontSize: 12, breakLine: true } },
    { text: "Wang et al. metric을 multi-step + multi-modal로. 단일 operating point가 아닌 budget sweep으로 Pareto curve 처음 산출.", options: { color: C.ink2, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "2.  Sufficiency-point oracle", options: { bold: true, color: C.green, fontSize: 12, breakLine: true } },
    { text: "Replayable env에서 ‘답을 일찍 알고 있었나’ 정량화. Heritage ⑧의 multi-step 검증 도구.", options: { color: C.ink2, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "3.  Cross-benchmark replication", options: { bold: true, color: C.green, fontSize: 12, breakLine: true } },
    { text: "WebShop (controlled) + GAIA (observational)에서 같은 Pareto 모양. Single-env 결과가 아닌 portability signal.", options: { color: C.ink2, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "4.  Iteration mechanism analysis (㉜)", options: { bold: true, color: C.green, fontSize: 12, breakLine: true } },
    { text: "‘Iteration is noise’를 ‘re-search가 query 정보 떨어뜨림’으로 환원 (p≈0.007).", options: { color: C.ink2, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "5.  ‘우리 자신의 예측을 falsify’의 intellectual-honesty signal", options: { bold: true, color: C.green, fontSize: 12, breakLine: true } },
    { text: "Heritage ⑮ (b=3 flip)을 예측 지점에서 직접 refute (㉕).", options: { color: C.ink2, fontSize: 11 } },
  ], { x: 0.7, y: 2.65, w: 5.6, h: 4.2, fontFace: KFONT, paraSpaceAfter: 2, margin: 0 });

  // Right: weakness
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 4.95,
    fill: { color: C.cherryBg }, line: { color: C.accent, width: 0.8 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.8, y: 2.0, w: 6.0, h: 0.55,
    fill: { color: C.accent }, line: { type: "none" },
  });
  s.addText("Weakness (Section 7 limitations 후보)", {
    x: 7.0, y: 2.0, w: 5.6, h: 0.55,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText([
    { text: "1.  Single controlled benchmark (WebShop)", options: { bold: true, color: C.accent, fontSize: 12, breakLine: true } },
    { text: "GAIA에서는 leaderboard 점들의 Pareto만; 같은 agent의 budget sweep 부재 (Phase 4A, ~8h, 미실행).", options: { color: C.ink2, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "2.  Single VLM (Qwen2.5-VL-7B-Instruct)", options: { bold: true, color: C.accent, fontSize: 12, breakLine: true } },
    { text: "Pixtral·LLaVA·Gemini family에서 ㉚ 결과 미검증. ㉝ HAL leaderboard는 일부 cross-model coverage.", options: { color: C.ink2, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "3.  WebShop의 BM25 dominance가 env-specific 가능", options: { bold: true, color: C.accent, fontSize: 12, breakLine: true } },
    { text: "Goal text가 BM25에 잘 tuned. ‘BM25 이김’ 결과가 다른 retrieval substrate에서 shift 가능.", options: { color: C.ink2, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "4.  Temperature=0.0 (결정론적 sampling)", options: { bold: true, color: C.accent, fontSize: 12, breakLine: true } },
    { text: "Stochastic sampling으로 일부 iteration 회복 가능 — 미검증.", options: { color: C.ink2, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "5.  HAL leaderboard는 observational", options: { bold: true, color: C.accent, fontSize: 12, breakLine: true } },
    { text: "Different agents, not same agent at varying B. Causal claim은 WebShop에 의존.", options: { color: C.ink2, fontSize: 11 } },
  ], { x: 7.0, y: 2.65, w: 5.6, h: 4.2, fontFace: KFONT, paraSpaceAfter: 2, margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 21 — Future Work + References
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.bg };
  header(s, "11.  FUTURE WORK · REFERENCES", "21 / 21",
    "남은 두 가지 옵션 + 핵심 references",
    "Phase 4A causal sweep · Phase 5 prose draft · Acknowledgments");

  // Left: future work
  s.addText("Future Work", {
    x: 0.5, y: 2.0, w: 6.0, h: 0.35,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });

  const fws = [
    { t: "Phase 4A — GAIA controlled sweep", d: "Qwen2.5-VL-7B를 GAIA Level 1 50 task에 budget sweep. ~8h GPU. Reviewer 요구 시 추가." },
    { t: "Multi-VLM extension", d: "Pixtral, LLaVA, Gemini, Claude family에서 ㉚ 결과의 cross-model 검증. 각 family의 retrieval-LLM mismatch 양상 확인." },
    { t: "Stochastic sampling", d: "Temperature > 0에서 일부 iteration 회복 여부. Sampling-based exploration의 cost-of-pass impact." },
    { t: "Other retrieval substrates", d: "BM25 외의 retrieval (dense, hybrid)에서 LLM iteration이 도움되는지 — env-specificity 검증." },
  ];
  fws.forEach((f, i) => {
    const y = 2.4 + i * 1.05;
    s.addShape(pres.shapes.RECTANGLE, {
      x: 0.5, y, w: 6.0, h: 0.95,
      fill: { color: C.panel }, line: { color: C.rule, width: 0.5 },
    });
    s.addText(f.t, {
      x: 0.7, y: y + 0.08, w: 5.6, h: 0.32,
      fontFace: HFONT, fontSize: 12, bold: true, color: C.ink, margin: 0,
    });
    s.addText(f.d, {
      x: 0.7, y: y + 0.4, w: 5.6, h: 0.5,
      fontFace: KFONT, fontSize: 10.5, color: C.ink2, margin: 0,
    });
  });

  // Right: references
  s.addText("Selected references", {
    x: 6.8, y: 2.0, w: 6.0, h: 0.35,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.amber, charSpacing: 4, margin: 0,
  });

  const refs = [
    { t: "Yao et al., NeurIPS 2022", d: "WebShop: Towards scalable real-world web interaction with grounded language agents" },
    { t: "Wang et al., 2025 (2508.02694)", d: "Efficient Agents — cost-of-pass metric 정의" },
    { t: "BATS (2025, 2511.17006)", d: "Budget Tracker — 본 paper의 framing competitor" },
    { t: "Mialon et al., 2024", d: "GAIA: a benchmark for General AI Assistants" },
    { t: "Chen et al., 2305", d: "FrugalGPT: cost-effective use of LLMs" },
    { t: "vlm_budget_eval (직전 프로젝트)", d: "18 findings ⑤–㉒ (heritage)" },
  ];
  s.addText(
    refs.flatMap((r, idx) => [
      { text: r.t + ".  ", options: { bold: true, color: C.ink, fontSize: 11 } },
      { text: r.d, options: { color: C.ink2, italic: true, fontSize: 11, breakLine: idx < refs.length - 1 } },
      ...(idx < refs.length - 1 ? [{ text: " ", options: { fontSize: 4, breakLine: true } }] : []),
    ]),
    { x: 6.8, y: 2.4, w: 6.0, h: 4.0, fontFace: KFONT, margin: 0 }
  );

  // Acknowledgments
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 6.5, w: 12.3, h: 0.5,
    fill: { color: C.ink }, line: { type: "none" },
  });
  s.addText("Acknowledgments  ·  vllm 인프라 공유  ·  vlm_budget_eval의 18개 finding 토대  ·  Princeton HAL leaderboard 공개 데이터", {
    x: 0.7, y: 6.5, w: 11.9, h: 0.5,
    fontFace: KFONT, fontSize: 11, italic: true, color: C.amber, valign: "middle", margin: 0,
  });

  footer(s);
}

// Save
pres.writeFile({ fileName: "/mnt/ddn/prod-runs/thyun.park/src/agent_budget_eval/docs/presentations/02_paper_summary.pptx" })
  .then((f) => console.log("PPT 2 saved:", f));
