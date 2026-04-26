// PPT 1: 교수님 발표용 (Phase 별 진행 보고)
// Color: Ocean Gradient + warm highlight
// Korean font: Noto Sans CJK KR

const pptxgen = require("pptxgenjs");

const FIG = "/mnt/ddn/prod-runs/thyun.park/src/agent_budget_eval/docs/figures";

// Palette — Ocean Gradient w/ warm accent
const C = {
  primary: "065A82",      // deep blue (titles, accents)
  secondary: "1C7293",    // teal
  midnight: "21295C",     // dark navy bg
  light: "F5F8FA",        // panel background
  ink: "1A2533",          // body text
  muted: "5C6B7A",        // captions
  accent: "F59E0B",       // amber for key numbers
  cherry: "B91C1C",       // red for refute / warning
  green: "059669",        // for confirm / positive
  white: "FFFFFF",
  rule: "C9D5DD",
};

const KFONT = "Noto Sans CJK KR";
const HFONT = "Noto Sans CJK KR";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.3 x 7.5
pres.author = "thyun.park";
pres.title = "VLM Agent Budget Eval — 진행 보고";

// Helpers ---------------------------------------------------------
function header(slide, num, title, subtitle) {
  // Top accent bar
  slide.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 0, w: 13.3, h: 0.55,
    fill: { color: C.midnight }, line: { type: "none" },
  });
  slide.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 0.55, w: 13.3, h: 0.06,
    fill: { color: C.accent }, line: { type: "none" },
  });
  // Slide number left
  slide.addText(`Slide ${num.toString().padStart(2,"0")}`, {
    x: 0.4, y: 0.05, w: 1.5, h: 0.45,
    fontFace: HFONT, fontSize: 12, color: C.white, valign: "middle",
    charSpacing: 3, bold: true,
  });
  // Project label right
  slide.addText("agent_budget_eval · 2026-04", {
    x: 10.5, y: 0.05, w: 2.6, h: 0.45,
    fontFace: HFONT, fontSize: 11, color: "BFD7E5", align: "right", valign: "middle",
  });
  // Title
  slide.addText(title, {
    x: 0.5, y: 0.75, w: 12.3, h: 0.7,
    fontFace: HFONT, fontSize: 26, bold: true, color: C.midnight, margin: 0,
  });
  if (subtitle) {
    slide.addText(subtitle, {
      x: 0.5, y: 1.45, w: 12.3, h: 0.4,
      fontFace: HFONT, fontSize: 14, color: C.secondary, margin: 0,
    });
  }
}

function footer(slide, leftText) {
  slide.addShape(pres.shapes.LINE, {
    x: 0.5, y: 7.05, w: 12.3, h: 0,
    line: { color: C.rule, width: 0.5 },
  });
  slide.addText(leftText || "VLM Agent Budget Eval — Progress Report", {
    x: 0.5, y: 7.1, w: 9.0, h: 0.3,
    fontFace: HFONT, fontSize: 9, color: C.muted, valign: "middle",
  });
  slide.addText("thyun.park", {
    x: 9.5, y: 7.1, w: 3.3, h: 0.3,
    fontFace: HFONT, fontSize: 9, color: C.muted, align: "right", valign: "middle",
  });
}

function statCard(slide, x, y, w, h, big, small, color) {
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h,
    fill: { color: C.light }, line: { color: C.rule, width: 0.5 },
  });
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w: 0.08, h,
    fill: { color: color || C.primary }, line: { type: "none" },
  });
  slide.addText(big, {
    x: x + 0.2, y: y + 0.1, w: w - 0.3, h: h * 0.5,
    fontFace: HFONT, fontSize: 28, bold: true, color: color || C.primary, margin: 0, valign: "bottom",
  });
  slide.addText(small, {
    x: x + 0.2, y: y + h * 0.62, w: w - 0.3, h: h * 0.34,
    fontFace: KFONT, fontSize: 11, color: C.ink, margin: 0, valign: "top",
  });
}

function findingPill(slide, x, y, label, color) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w: 0.7, h: 0.4,
    fill: { color: color || C.accent }, line: { type: "none" }, rectRadius: 0.08,
  });
  slide.addText(label, {
    x, y, w: 0.7, h: 0.4,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.white, align: "center", valign: "middle", margin: 0,
  });
}

// =========================================================
// SLIDE 1 — Title
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.midnight };
  // Decorative band
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 6.4, w: 13.3, h: 0.08,
    fill: { color: C.accent }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 6.48, w: 13.3, h: 0.04,
    fill: { color: C.secondary }, line: { type: "none" },
  });

  s.addText("agent_budget_eval", {
    x: 0.7, y: 0.7, w: 12, h: 0.5,
    fontFace: HFONT, fontSize: 16, color: C.accent, charSpacing: 8, bold: true, margin: 0,
  });

  s.addText("VLM 에이전트의 비용 인식\n순차적 의사결정", {
    x: 0.7, y: 1.4, w: 12, h: 2.2,
    fontFace: HFONT, fontSize: 50, bold: true, color: C.white, margin: 0,
    paraSpaceAfter: 8,
  });

  s.addText("WebShop과 GAIA 리더보드에서의 Pareto-optimal stopping —\n12 findings (㉓–㉞), Phase 0–4B 진행 보고", {
    x: 0.7, y: 3.7, w: 12, h: 1.4,
    fontFace: HFONT, fontSize: 22, color: "C9D5DD", margin: 0,
  });

  // bottom info bar
  s.addText([
    { text: "발표자  ", options: { color: "8DA9BC", fontSize: 14 } },
    { text: "thyun.park", options: { bold: true, color: C.white, fontSize: 14 } },
    { text: "     ·     ", options: { color: "8DA9BC", fontSize: 14 } },
    { text: "날짜  ", options: { color: "8DA9BC", fontSize: 14 } },
    { text: "2026-04-26", options: { bold: true, color: C.white, fontSize: 14 } },
    { text: "     ·     ", options: { color: "8DA9BC", fontSize: 14 } },
    { text: "직전 프로젝트  ", options: { color: "8DA9BC", fontSize: 14 } },
    { text: "vlm_budget_eval (18 findings ⑤–㉒)", options: { bold: true, color: C.white, fontSize: 14 } },
  ], {
    x: 0.7, y: 6.65, w: 12, h: 0.5, fontFace: HFONT, valign: "middle", margin: 0,
  });
}

// =========================================================
// SLIDE 2 — 연구 배경 / Heritage
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 2, "연구 배경 — 직전 프로젝트로부터의 헤리티지", "single-image MCQ에서 multi-step agent loop으로");

  // Left side — origin story
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 5.8, h: 4.7,
    fill: { color: C.light }, line: { color: C.rule, width: 0.5 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 0.1, h: 4.7,
    fill: { color: C.primary }, line: { type: "none" },
  });
  s.addText("vlm_budget_eval (직전 프로젝트)", {
    x: 0.8, y: 2.15, w: 5.4, h: 0.4,
    fontFace: HFONT, fontSize: 16, bold: true, color: C.primary, margin: 0,
  });
  s.addText([
    { text: "테스트베드: ", options: { bold: true } },
    { text: "ScienceQA + V*Bench (single-image MCQ, number questions)", options: { breakLine: true } },
    { text: "모델: ", options: { bold: true } },
    { text: "Qwen2.5-VL-7B-Instruct", options: { breakLine: true } },
    { text: "결과: ", options: { bold: true } },
    { text: "18개 finding ⑤–㉒ (Phase 0–2.1)", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: "핵심 통찰", options: { bold: true, color: C.primary, breakLine: true, fontSize: 13 } },
    { text: "• ⑧ 모델은 ‘이미 안다’를 인식 못 함", options: { breakLine: true } },
    { text: "• ⑪ budget이 easy hurt / hard save", options: { breakLine: true } },
    { text: "• ⑮ b=3에서 anti-calibration flip", options: { breakLine: true } },
    { text: "• ㉒ vanilla abstention은 image-blind", options: { } },
  ], {
    x: 0.8, y: 2.6, w: 5.4, h: 4.0,
    fontFace: KFONT, fontSize: 12.5, color: C.ink, margin: 0, paraSpaceAfter: 4,
  });

  // Arrow + label (centered between)
  s.addShape(pres.shapes.RIGHT_TRIANGLE, {
    x: 6.5, y: 4.0, w: 0.5, h: 0.6,
    fill: { color: C.accent }, line: { type: "none" }, rotate: 90,
  });

  // Right side — this project
  s.addShape(pres.shapes.RECTANGLE, {
    x: 7.2, y: 2.0, w: 5.6, h: 4.7,
    fill: { color: C.midnight }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 7.2, y: 2.0, w: 0.1, h: 4.7,
    fill: { color: C.accent }, line: { type: "none" },
  });
  s.addText("agent_budget_eval (이 프로젝트)", {
    x: 7.5, y: 2.15, w: 5.2, h: 0.4,
    fontFace: HFONT, fontSize: 16, bold: true, color: C.accent, margin: 0,
  });
  s.addText([
    { text: "테스트베드: ", options: { bold: true, color: C.white } },
    { text: "WebShop (live env, 1.18M 상품) + GAIA leaderboard", options: { color: "C9D5DD", breakLine: true } },
    { text: "모델: ", options: { bold: true, color: C.white } },
    { text: "Qwen2.5-VL-7B-Instruct (continuity)", options: { color: "C9D5DD", breakLine: true } },
    { text: "결과: ", options: { bold: true, color: C.white } },
    { text: "12개 finding ㉓–㉞ (Phase 0–4B)", options: { color: "C9D5DD", breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 4 } },
    { text: "핵심 차별점", options: { bold: true, color: C.accent, breakLine: true, fontSize: 13 } },
    { text: "• Single-image MCQ → multi-step agent loop", options: { color: "C9D5DD", breakLine: true } },
    { text: "• Continuous reward (binary 아님)", options: { color: "C9D5DD", breakLine: true } },
    { text: "• Replayable env → sufficiency oracle 구현 가능", options: { color: "C9D5DD", breakLine: true } },
    { text: "• Budget sweep으로 Pareto curve 산출", options: { color: "C9D5DD" } },
  ], {
    x: 7.5, y: 2.6, w: 5.2, h: 4.0,
    fontFace: KFONT, fontSize: 12.5, margin: 0, paraSpaceAfter: 4,
  });

  footer(s);
}

// =========================================================
// SLIDE 3 — 연구 질문 / Research Question
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 3, "연구 질문", "에이전트 프레임워크는 정보가 충분해도 iterate한다 — 어떻게 측정·줄이나?");

  // Big quote
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 1.95, w: 12.3, h: 1.45,
    fill: { color: C.light }, line: { color: C.rule, width: 0.5 },
  });
  s.addText([
    { text: "“ ", options: { fontSize: 36, color: C.accent, bold: true } },
    { text: "Operator·Claude Computer Use·OS-Atlas 같은 상용 에이전트는\n한 task에 수십 번 LLM을 호출하면서, ", options: { fontSize: 17, color: C.ink } },
    { text: "정보가 이미 충분해도 iterate", options: { fontSize: 17, bold: true, color: C.cherry } },
    { text: "한다.\n토큰 비용은 task 가치보다 클 때가 많다.", options: { fontSize: 17, color: C.ink } },
    { text: " ”", options: { fontSize: 36, color: C.accent, bold: true } },
  ], {
    x: 0.8, y: 2.0, w: 11.7, h: 1.35,
    fontFace: KFONT, valign: "middle", margin: 0,
  });

  // Three questions
  const qs = [
    { num: "Q1", t: "낭비를 어떻게 정량화할까?", d: "Wasted-iteration rate, sufficiency-point 같은 단일 metric으로 trajectory를 점수화" },
    { num: "Q2", t: "성공률 잃지 않고 줄일 수 있나?", d: "Cost-of-pass = total_tokens / n_successful; budget B를 sweep해서 Pareto curve 산출" },
    { num: "Q3", t: "결과가 도메인 간에 옮겨가나?", d: "WebShop (controlled) + GAIA leaderboard (in-the-wild)에서 같은 패턴이 나타나는가" },
  ];
  qs.forEach((q, i) => {
    const x = 0.5 + i * 4.27;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 3.7, w: 4.05, h: 2.85,
      fill: { color: C.white }, line: { color: C.primary, width: 1.0 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 3.7, w: 4.05, h: 0.5,
      fill: { color: C.primary }, line: { type: "none" },
    });
    s.addText(q.num, {
      x: x + 0.2, y: 3.7, w: 1.0, h: 0.5,
      fontFace: HFONT, fontSize: 14, bold: true, color: C.accent, valign: "middle", margin: 0,
    });
    s.addText(q.t, {
      x: x + 1.0, y: 3.7, w: 2.9, h: 0.5,
      fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
    });
    s.addText(q.d, {
      x: x + 0.25, y: 4.3, w: 3.6, h: 2.1,
      fontFace: KFONT, fontSize: 13, color: C.ink, margin: 0,
    });
  });

  // Bottom: pointer to headline metric
  s.addText([
    { text: "본 발표의 핵심 metric:  ", options: { fontSize: 13, color: C.muted } },
    { text: "cost-of-pass = ", options: { fontSize: 14, bold: true, color: C.ink } },
    { text: "총 토큰 / 성공한 task 수", options: { fontSize: 14, color: C.primary, bold: true } },
    { text: "   (Wang et al., 2508.02694 ‘Efficient Agents’ 정의 채택)", options: { fontSize: 12, color: C.muted, italic: true } },
  ], { x: 0.5, y: 6.65, w: 12.3, h: 0.35, fontFace: KFONT, margin: 0, valign: "middle" });

  footer(s);
}

// =========================================================
// SLIDE 4 — Setup: WebShop
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 4, "Setup — WebShop 환경 + Qwen2.5-VL-7B", "Yao et al., NeurIPS 2022. ~1.18M 상품, ~12k goal, continuous reward");

  // Left: env description
  s.addText("환경 특성", {
    x: 0.5, y: 2.0, w: 6.0, h: 0.4,
    fontFace: HFONT, fontSize: 16, bold: true, color: C.primary, margin: 0,
  });
  s.addText([
    { text: "• ", options: { color: C.accent, bold: true } },
    { text: "Multi-modal: 텍스트 product description + product 이미지", options: { breakLine: true } },
    { text: "• ", options: { color: C.accent, bold: true } },
    { text: "Continuous reward (0–1): attribute matching 정확도 기반", options: { breakLine: true } },
    { text: "• ", options: { color: C.accent, bold: true } },
    { text: "Action space: search · click[product] · click[option] · buy_now", options: { breakLine: true } },
    { text: "• ", options: { color: C.accent, bold: true } },
    { text: "Episode 길이: ≤ 10 step (보통)", options: { breakLine: true } },
    { text: "• ", options: { color: C.accent, bold: true } },
    { text: "Replayable: 모든 step에서 강제 commit 가능 → sufficiency oracle 구현 가능" },
  ], {
    x: 0.5, y: 2.45, w: 6.0, h: 2.5,
    fontFace: KFONT, fontSize: 13, color: C.ink, paraSpaceAfter: 5, margin: 0,
  });

  // Goal example box
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 5.05, w: 6.0, h: 1.9,
    fill: { color: "FEF3C7" }, line: { color: C.accent, width: 0.8 },
  });
  s.addText("실제 Goal 예시 (session 12)", {
    x: 0.65, y: 5.1, w: 5.7, h: 0.32,
    fontFace: HFONT, fontSize: 11, bold: true, color: "78350F", margin: 0,
  });
  s.addText("\"i'm looking for x-large lightweight long-sleeve color block hoodies for men, and price lower than 60.00 dollars\"", {
    x: 0.65, y: 5.45, w: 5.7, h: 1.0,
    fontFace: KFONT, fontSize: 12.5, italic: true, color: "1F2937", margin: 0,
  });
  s.addText([
    { text: "Required attributes: ", options: { bold: true, color: "78350F" } },
    { text: "size=XL · sleeve=long · style=color-block · category=hoodie · gender=men · price<$60", options: { color: "78350F" } },
  ], {
    x: 0.65, y: 6.45, w: 5.7, h: 0.45,
    fontFace: KFONT, fontSize: 11, margin: 0,
  });

  // Right: stack diagram
  s.addText("실험 스택", {
    x: 7.0, y: 2.0, w: 5.8, h: 0.4,
    fontFace: HFONT, fontSize: 16, bold: true, color: C.primary, margin: 0,
  });

  const stack = [
    { lbl: "VLM",     val: "Qwen2.5-VL-7B-Instruct", sub: "open-weight, vllm 서버 (GPU 1)", col: C.primary },
    { lbl: "Env",     val: "WebShop (Python 3.9 venv)", sub: "FastAPI bridge — 3.11 main 분리", col: C.secondary },
    { lbl: "Agent",   val: "ReAct prompt + action-only", sub: "all thumbnails, max 15 step", col: C.midnight },
    { lbl: "Metric",  val: "cost-of-pass + sufficiency", sub: "loose / medium / strict 임계", col: C.accent },
  ];
  stack.forEach((row, i) => {
    const y = 2.45 + i * 1.05;
    s.addShape(pres.shapes.RECTANGLE, {
      x: 7.0, y, w: 5.8, h: 0.95,
      fill: { color: C.light }, line: { color: C.rule, width: 0.5 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x: 7.0, y, w: 0.08, h: 0.95,
      fill: { color: row.col }, line: { type: "none" },
    });
    s.addText(row.lbl, {
      x: 7.2, y, w: 1.2, h: 0.95,
      fontFace: HFONT, fontSize: 11, bold: true, color: C.muted, charSpacing: 4, valign: "middle", margin: 0,
    });
    s.addText(row.val, {
      x: 8.4, y: y + 0.1, w: 4.3, h: 0.4,
      fontFace: HFONT, fontSize: 14, bold: true, color: C.ink, margin: 0,
    });
    s.addText(row.sub, {
      x: 8.4, y: y + 0.5, w: 4.3, h: 0.4,
      fontFace: KFONT, fontSize: 11, color: C.muted, margin: 0,
    });
  });

  footer(s);
}

// =========================================================
// SLIDE 5 — Phase 0 Vanilla Baseline
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 5, "Phase 0 — Vanilla Baseline (현실 확인)", "n=100, max 15 step, no fallback. 92%가 옵션 클릭 루프로 종료");

  // Stat cards
  statCard(s, 0.5, 2.0, 2.95, 1.4, "8%", "loose-success rate\n(reward > 0)", C.cherry);
  statCard(s, 3.55, 2.0, 2.95, 1.4, "23k", "평균 입력 토큰 / episode\n(prompt + image tokens)", C.primary);
  statCard(s, 6.6, 2.0, 2.95, 1.4, "14.04", "평균 step 수\n(거의 항상 max-out)", C.secondary);
  statCard(s, 9.65, 2.0, 3.15, 1.4, "323k", "cost-of-pass (loose)\n토큰 / 성공 task", C.midnight);

  // Failure mode
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 3.65, w: 6.5, h: 3.25,
    fill: { color: C.light }, line: { color: C.rule, width: 0.5 },
  });
  s.addText("실패 패턴 — 옵션 클릭 루프", {
    x: 0.7, y: 3.75, w: 6.1, h: 0.35,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.cherry, margin: 0,
  });
  s.addText([
    { text: "Step 1  ", options: { bold: true, color: C.primary } },
    { text: "search['x-large hoodie under $60']", options: { fontFace: "Consolas" } },
    { text: "  → 결과 페이지", options: { color: C.muted, breakLine: true } },
    { text: "Step 2  ", options: { bold: true, color: C.primary } },
    { text: "click[B07KQT...]", options: { fontFace: "Consolas" } },
    { text: "  → 상품 페이지 (옵션 표시)", options: { color: C.muted, breakLine: true } },
    { text: "Step 3  ", options: { bold: true, color: C.primary } },
    { text: "click['x-large']", options: { fontFace: "Consolas" } },
    { text: "  → 옵션 선택", options: { color: C.muted, breakLine: true } },
    { text: "Step 4  ", options: { bold: true, color: C.cherry } },
    { text: "click['x-large']", options: { fontFace: "Consolas", color: C.cherry } },
    { text: "  ← 같은 옵션 반복 클릭", options: { color: C.cherry, italic: true, breakLine: true } },
    { text: "Step 5  ", options: { bold: true, color: C.cherry } },
    { text: "click['long-sleeve']", options: { fontFace: "Consolas", color: C.cherry } },
    { text: "  ← 다른 옵션 반복", options: { color: C.cherry, italic: true, breakLine: true } },
    { text: "...", options: { color: C.cherry, breakLine: true } },
    { text: "Step 15 ", options: { bold: true, color: C.cherry } },
    { text: "(timeout, no buy_now)", options: { color: C.cherry, italic: true } },
  ], {
    x: 0.7, y: 4.2, w: 6.1, h: 2.6,
    fontFace: KFONT, fontSize: 12, color: C.ink, paraSpaceAfter: 1, margin: 0,
  });

  // Right: figure
  s.addImage({
    path: `${FIG}/phase0e_steps_hist.png`,
    x: 7.4, y: 3.7, w: 5.4, h: 3.2,
    sizing: { type: "contain", w: 5.4, h: 3.2 },
  });
  s.addText("Step distribution: 거의 모든 task가 max-out (15 steps)", {
    x: 7.4, y: 6.85, w: 5.4, h: 0.25,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 6 — Phase 1 ㉓ Sufficiency Oracle
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 6, "Phase 1 — Sufficiency Oracle (㉓)", "‘에이전트가 답을 일찍 알고 있었나?’ Replayable env에서 강제 commit으로 검증");

  // Pill — finding number
  findingPill(s, 12.0, 1.55, "㉓", C.accent);

  // Method box (top-left)
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.5, h: 1.8,
    fill: { color: C.light }, line: { color: C.rule, width: 0.5 },
  });
  s.addText("방법", {
    x: 0.65, y: 2.05, w: 6.2, h: 0.3,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.primary, margin: 0,
  });
  s.addText([
    { text: "각 step k 에서 trajectory를 fork → ", options: {} },
    { text: "deterministic forced-commit", options: { bold: true, color: C.primary } },
    { text: " 정책 실행:", options: { breakLine: true } },
    { text: "  buy_now > search(goal_keywords) > first_asin > first_non_nav", options: { fontFace: "Consolas", fontSize: 11.5, color: C.midnight, breakLine: true } },
    { text: "최소 k 부터 reward ≥ θ → ", options: {} },
    { text: "sufficiency_point", options: { bold: true, color: C.primary } },
    { text: ". wasted-iter rate = (n − suff)/n.", options: {} },
  ], {
    x: 0.65, y: 2.4, w: 6.2, h: 1.35,
    fontFace: KFONT, fontSize: 12, color: C.ink, margin: 0,
  });

  // Result table (bottom-left)
  s.addText("Loose threshold (reward > 0) 결과", {
    x: 0.5, y: 4.0, w: 6.5, h: 0.3,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.primary, margin: 0,
  });
  const tbl = [
    [{ text: "metric", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } },
     { text: "agent", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } },
     { text: "oracle", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } }],
    [{ text: "성공한 task 수", options: { fill: { color: C.light } } },
     { text: "70 / 100", options: { align: "center" } },
     { text: "98 / 100", options: { align: "center", bold: true, color: C.primary } }],
    [{ text: "step 0에 답을 알고 있는 task", options: { fill: { color: C.light } } },
     { text: "—", options: { align: "center" } },
     { text: "70 / 100", options: { align: "center", bold: true, color: C.accent } }],
    [{ text: "평균 reward (zi-known cohort)", options: { fill: { color: C.light } } },
     { text: "0.016", options: { align: "center" } },
     { text: "0.349 (22×)", options: { align: "center", bold: true, color: C.primary } }],
    [{ text: "평균 step 수 (zi-known)", options: { fill: { color: C.light } } },
     { text: "14.0", options: { align: "center", color: C.cherry } },
     { text: "3.0", options: { align: "center", bold: true, color: C.primary } }],
    [{ text: "wasted-iteration rate", options: { fill: { color: C.light } } },
     { text: "—", options: { align: "center" } },
     { text: "0.971", options: { align: "center", bold: true, color: C.cherry } }],
  ];
  s.addTable(tbl, {
    x: 0.5, y: 4.35, w: 6.5, colW: [3.0, 1.6, 1.9],
    fontFace: KFONT, fontSize: 11.5, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Right: figure
  s.addImage({
    path: `${FIG}/phase1_oracle_vs_agent_reward.png`,
    x: 7.3, y: 2.0, w: 5.5, h: 4.2,
    sizing: { type: "contain", w: 5.5, h: 4.2 },
  });
  s.addText("Per-task scatter: agent reward (X) vs oracle k=0 reward (Y).\nVertical band at agent=0 → oracle≈1.0 — 답을 알고도 헤매다 종료.", {
    x: 7.3, y: 6.25, w: 5.5, h: 0.65,
    fontFace: KFONT, fontSize: 10.5, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Insight bar
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 6.55, w: 6.5, h: 0.45,
    fill: { color: C.midnight }, line: { type: "none" },
  });
  s.addText([
    { text: "💡 Insight  ", options: { color: C.accent, bold: true, fontSize: 11 } },
    { text: "Heritage ⑧ 강력 corroborate — bottleneck은 stopping이지 exploration 아님", options: { color: C.white, fontSize: 12 } },
  ], { x: 0.65, y: 6.55, w: 6.4, h: 0.45, fontFace: KFONT, valign: "middle", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 7 — Phase 2 ㉔ Pareto Curve (HEADLINE)
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 7, "Phase 2 — Pareto Curve (㉔)  ★ HEADLINE ★", "B=1 + 결정론적 fallback이 cost-of-pass 323 토큰/loose-success — Phase 0e 대비 1000×");

  findingPill(s, 12.0, 1.55, "㉔", C.accent);

  // Figure (left, large)
  s.addImage({
    path: `${FIG}/phase2_pareto.png`,
    x: 0.4, y: 2.0, w: 7.0, h: 4.5,
    sizing: { type: "contain", w: 7.0, h: 4.5 },
  });
  s.addText("Cost-of-pass (Y, log) vs loose-success rate (X). 왼쪽-위가 좋음.\nB=1 hard_truncation = leftmost frontier point.", {
    x: 0.4, y: 6.5, w: 7.0, h: 0.5,
    fontFace: KFONT, fontSize: 10.5, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Right: result table + key insight
  const tbl = [
    [{ text: "Condition", options: { bold: true, fill: { color: C.primary }, color: C.white } },
     { text: "B", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } },
     { text: "Tokens/ep", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "right" } },
     { text: "Success", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "right" } },
     { text: "Cost-of-pass", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "right" } }],
    [{ text: "Phase 0e vanilla", options: {} },
     { text: "15", options: { align: "center" } },
     { text: "22,648", options: { align: "right" } },
     { text: "7%", options: { align: "right" } },
     { text: "323,540", options: { align: "right", color: C.cherry, bold: true } }],
    [{ text: "hard_truncation", options: { fill: { color: "F0FDF4" } } },
     { text: "1", options: { align: "center", fill: { color: "F0FDF4" } } },
     { text: "304", options: { align: "right", fill: { color: "F0FDF4" } } },
     { text: "94%", options: { align: "right", fill: { color: "F0FDF4" } } },
     { text: "323", options: { align: "right", color: C.green, bold: true, fill: { color: "F0FDF4" } } }],
    [{ text: "budget_prompt", options: {} },
     { text: "1", options: { align: "center" } },
     { text: "396", options: { align: "right" } },
     { text: "95%", options: { align: "right" } },
     { text: "417", options: { align: "right" } }],
    [{ text: "hard_truncation", options: {} },
     { text: "8", options: { align: "center" } },
     { text: "12,809", options: { align: "right" } },
     { text: "90%", options: { align: "right" } },
     { text: "14,232", options: { align: "right" } }],
    [{ text: "hard_truncation", options: {} },
     { text: "32", options: { align: "center" } },
     { text: "48,113", options: { align: "right" } },
     { text: "91%", options: { align: "right" } },
     { text: "52,871", options: { align: "right" } }],
  ];
  s.addTable(tbl, {
    x: 7.5, y: 2.0, w: 5.5, colW: [1.65, 0.5, 1.1, 0.85, 1.4],
    fontFace: KFONT, fontSize: 10.5, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Insight box
  s.addShape(pres.shapes.RECTANGLE, {
    x: 7.5, y: 5.2, w: 5.5, h: 1.75,
    fill: { color: C.midnight }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 7.5, y: 5.2, w: 0.1, h: 1.75,
    fill: { color: C.accent }, line: { type: "none" },
  });
  s.addText("💡 핵심 통찰", {
    x: 7.7, y: 5.25, w: 5.2, h: 0.3,
    fontFace: HFONT, fontSize: 12, bold: true, color: C.accent, margin: 0,
  });
  s.addText([
    { text: "LLM의 marginal contribution = ", options: { color: C.white, fontSize: 12 } },
    { text: "search query 생성", options: { bold: true, color: C.accent, fontSize: 12, breakLine: true } },
    { text: "그 한 번의 호출 (~300 토큰) 후의 모든 추가 step은", options: { color: "C9D5DD", fontSize: 11.5, breakLine: true } },
    { text: "가치를 더하지 못하고 토큰만 ~선형으로 증가시킨다.", options: { color: "C9D5DD", fontSize: 11.5 } },
  ], {
    x: 7.7, y: 5.6, w: 5.2, h: 1.3,
    fontFace: KFONT, valign: "top", margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 8 — Phase 2 ㉕ Budget hurts uniformly
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 8, "Phase 2 — Budget는 일률적으로 손해 (㉕)", "B 두 배 → cost-of-pass 두 배. ⑮ ‘b=3 anti-calibration flip’은 예측 지점에서 직접 refute");

  findingPill(s, 12.0, 1.55, "㉕", C.cherry);

  // Left: cost-of-pass by B (table)
  s.addText("Cost-of-pass (loose) by Budget B", {
    x: 0.5, y: 2.0, w: 6.0, h: 0.35,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.primary, margin: 0,
  });
  const cptbl = [
    [{ text: "B", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } },
     { text: "budget_prompt", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "right" } },
     { text: "hard_truncation", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "right" } }],
    [{ text: "1", options: { align: "center", bold: true, color: C.green, fill: { color: "F0FDF4" } } },
     { text: "417", options: { align: "right", color: C.green, fill: { color: "F0FDF4" } } },
     { text: "323", options: { align: "right", color: C.green, bold: true, fill: { color: "F0FDF4" } } }],
    [{ text: "2", options: { align: "center" } }, { text: "4,040", options: { align: "right" } }, { text: "3,973", options: { align: "right" } }],
    [{ text: "3", options: { align: "center", bold: true, color: C.cherry } },
     { text: "6,209", options: { align: "right", color: C.cherry } },
     { text: "5,834", options: { align: "right", color: C.cherry, bold: true } }],
    [{ text: "4", options: { align: "center" } }, { text: "8,030", options: { align: "right" } }, { text: "7,346", options: { align: "right" } }],
    [{ text: "8", options: { align: "center" } }, { text: "16,566", options: { align: "right" } }, { text: "14,232", options: { align: "right" } }],
    [{ text: "16", options: { align: "center" } }, { text: "30,383", options: { align: "right" } }, { text: "26,979", options: { align: "right" } }],
    [{ text: "32", options: { align: "center" } }, { text: "60,427", options: { align: "right" } }, { text: "52,871", options: { align: "right" } }],
  ];
  s.addTable(cptbl, {
    x: 0.5, y: 2.4, w: 6.0, colW: [1.0, 2.5, 2.5],
    fontFace: KFONT, fontSize: 11, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Right: cohort figure
  s.addImage({
    path: `${FIG}/phase2_cohort_reward_vs_budget.png`,
    x: 6.7, y: 2.0, w: 6.2, h: 4.0,
    sizing: { type: "contain", w: 6.2, h: 4.0 },
  });
  s.addText("Cohort split (Heritage ⑪ at prompt level): budget이 easy(zi-known)는 −0.036 손해, hard(zi-unknown)는 +0.024 도움.", {
    x: 6.7, y: 6.05, w: 6.2, h: 0.5,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Bottom verdict bar
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 6.5, w: 12.3, h: 0.45,
    fill: { color: C.cherry }, line: { type: "none" },
  });
  s.addText([
    { text: "❌ Heritage ⑮ ", options: { color: C.white, bold: true } },
    { text: "“b=3 anti-calibration flip” — B=3 cell에서 직접 실행 결과 anomaly 없음. ", options: { color: C.white } },
    { text: "Single-image MCQ에서의 flip이 agent loop으로 generalize 안 됨.", options: { color: "FECACA", italic: true } },
  ], { x: 0.65, y: 6.5, w: 12.0, h: 0.45, fontFace: KFONT, fontSize: 12, valign: "middle", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 9 — Phase 2 ㉖ Image-blind ablation
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 9, "Phase 2 — Image-blind Ablation (㉖)", "Image 제거 → reward 변화 ≈ 0, 토큰 비용 절반. Heritage ㉒ 강력 confirm");

  findingPill(s, 12.0, 1.55, "㉖", C.accent);

  // Left: paired comparison table
  s.addText("Paired sessions (n=100, fallback B=8)", {
    x: 0.5, y: 2.0, w: 6.5, h: 0.35,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.primary, margin: 0,
  });
  const ptbl = [
    [{ text: "metric", options: { bold: true, fill: { color: C.primary }, color: C.white } },
     { text: "with image", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } },
     { text: "image-blind", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } }],
    [{ text: "tokens / episode", options: {} },
     { text: "12,809", options: { align: "center" } },
     { text: "5,840", options: { align: "center", color: C.green, bold: true } }],
    [{ text: "loose success", options: {} },
     { text: "90 / 100", options: { align: "center" } },
     { text: "94 / 100", options: { align: "center", color: C.green, bold: true } }],
    [{ text: "cost-of-pass", options: {} },
     { text: "14,232", options: { align: "center" } },
     { text: "6,213 (≈2× cheaper)", options: { align: "center", color: C.green, bold: true } }],
    [{ text: "n_same_reward (paired)", options: {} },
     { text: "—", options: { align: "center" } },
     { text: "50 / 100", options: { align: "center" } }],
    [{ text: "blind better / vanilla better", options: {} },
     { text: "—", options: { align: "center" } },
     { text: "23 / 27 (sign-test p≈0.6)", options: { align: "center", color: C.muted } }],
    [{ text: "reward delta mean", options: { fill: { color: "F0FDF4" } } },
     { text: "—", options: { align: "center", fill: { color: "F0FDF4" } } },
     { text: "−0.026 (NS)", options: { align: "center", bold: true, fill: { color: "F0FDF4" } } }],
  ];
  s.addTable(ptbl, {
    x: 0.5, y: 2.4, w: 6.5, colW: [3.0, 1.7, 1.8],
    fontFace: KFONT, fontSize: 10.5, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Right: figure
  s.addImage({
    path: `${FIG}/phase2_image_blind_first_divergence.png`,
    x: 7.3, y: 2.0, w: 5.6, h: 4.0,
    sizing: { type: "contain", w: 5.6, h: 4.0 },
  });
  s.addText("Action 은 step 0부터 즉시 갈라지지만, reward 분포는 동일.", {
    x: 7.3, y: 6.05, w: 5.6, h: 0.4,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Insight bar
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 6.55, w: 12.3, h: 0.45,
    fill: { color: C.midnight }, line: { type: "none" },
  });
  s.addText([
    { text: "💡 Insight  ", options: { color: C.accent, bold: true, fontSize: 11 } },
    { text: "에이전트는 이미지를 ‘보고’ action을 다르게 고르지만 (Jaccard 0.44), final reward에 옮길 정보를 운반하지 않음. Text-only LLM이 절반 비용으로 매칭.", options: { color: C.white, fontSize: 11.5 } },
  ], { x: 0.65, y: 6.55, w: 12.0, h: 0.45, fontFace: KFONT, valign: "middle", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 10 — Phase 3 ㉗ ㉘ Strict + Option-aware
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 10, "Phase 3 — Strict success + Option-aware Fallback (㉗ ㉘)", "Goal의 96/100이 옵션 명시. OptionAwareCommitter → strict 0–3 → 47/100");

  findingPill(s, 11.4, 1.55, "㉗", C.secondary);
  findingPill(s, 12.15, 1.55, "㉘", C.accent);

  // Left top: ㉗ static analysis
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.0, h: 1.85,
    fill: { color: C.light }, line: { color: C.rule, width: 0.5 },
  });
  s.addText("㉗  옵션이 dominant lever", {
    x: 0.65, y: 2.05, w: 5.7, h: 0.35,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.secondary, margin: 0,
  });
  s.addText([
    { text: "정적 goal text 분석 결과:", options: { breakLine: true } },
    { text: "  • ", options: { color: C.accent } },
    { text: "96 / 100", options: { bold: true, color: C.primary } },
    { text: " goal이 색상·사이즈·fit 옵션 1개+ 명시", options: { breakLine: true } },
    { text: "  • Phase 2 naive fallback (first ASIN → buy_now) 의 ", options: {} },
    { text: "strict ceiling ≈ 4/100", options: { bold: true, color: C.cherry, breakLine: true } },
    { text: "  • 실제 Phase 2 strict 성공: ", options: {} },
    { text: "0–3 / 100", options: { bold: true, color: C.cherry } },
  ], {
    x: 0.65, y: 2.4, w: 5.7, h: 1.4,
    fontFace: KFONT, fontSize: 12, color: C.ink, paraSpaceAfter: 2, margin: 0,
  });

  // Left bottom: ㉘ option-aware
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 4.0, w: 6.0, h: 2.65,
    fill: { color: C.midnight }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 4.0, w: 0.1, h: 2.65,
    fill: { color: C.accent }, line: { type: "none" },
  });
  s.addText("㉘  Option-aware Committer (deterministic)", {
    x: 0.7, y: 4.05, w: 5.7, h: 0.35,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.accent, margin: 0,
  });
  s.addText([
    { text: "Goal text → spec 추출 (e.g. size=XL, sleeve=long, color=black)", options: { color: "C9D5DD", fontSize: 11.5, breakLine: true } },
    { text: "→ product page의 매칭 option 클릭 → buy_now (0 LLM 호출)", options: { color: "C9D5DD", fontSize: 11.5, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "Phase 2 strict ", options: { color: C.white, fontSize: 13 } },
    { text: "0–3 ", options: { color: C.cherry, bold: true, fontSize: 16 } },
    { text: "→  Phase 3b strict ", options: { color: C.white, fontSize: 13 } },
    { text: "47", options: { color: C.green, bold: true, fontSize: 22 } },
    { text: " / 100  (B=1, 같은 토큰 비용)", options: { color: "C9D5DD", fontSize: 11.5, breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "Cost-of-pass(strict) = ", options: { color: C.white, fontSize: 12 } },
    { text: "647 토큰", options: { color: C.accent, bold: true, fontSize: 16 } },
    { text: " / strict-success  (Phase 0e baseline 대비 1,821×)", options: { color: "C9D5DD", fontSize: 11 } },
  ], {
    x: 0.7, y: 4.4, w: 5.7, h: 2.2,
    fontFace: KFONT, margin: 0,
  });

  // Right: figure
  s.addImage({
    path: `${FIG}/phase3b_pareto_strict.png`,
    x: 6.8, y: 2.0, w: 6.1, h: 4.5,
    sizing: { type: "contain", w: 6.1, h: 4.5 },
  });
  s.addText("Strict threshold Pareto. Green = option-aware (finite cost-of-pass);  orange = naive (mostly ∞). B=1이 여전히 dominant.", {
    x: 6.8, y: 6.5, w: 6.1, h: 0.5,
    fontFace: KFONT, fontSize: 10, italic: true, color: C.muted, align: "center", margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 11 — Phase 3 ㉜ Why does iteration fail?
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 11, "Phase 3 — Why Does Iteration Fail? Mechanism (㉜)", "B=2 step-1 LLM action을 종류로 stratify → re-search가 87% 손해, 66%는 query 정보 떨어뜨림");

  findingPill(s, 12.0, 1.55, "㉜", C.cherry);

  // Top: figure (full width)
  s.addImage({
    path: `${FIG}/phase3b_b2_action_stratified.png`,
    x: 0.4, y: 2.0, w: 12.5, h: 3.4,
    sizing: { type: "contain", w: 12.5, h: 3.4 },
  });
  s.addText("좌측: B=2 step-1 LLM action을 re-search (35) vs click-ASIN (65)으로 split. Re-search 13/15 손해, p≈0.007. 우측: re-search 길이 분포 — 66%가 원본 query보다 짧음 (정보 손실 시각화).", {
    x: 0.4, y: 5.4, w: 12.5, h: 0.4,
    fontFace: KFONT, fontSize: 10.5, italic: true, color: C.muted, align: "center", margin: 0,
  });

  // Bottom: example pair
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 5.95, w: 6.1, h: 1.0,
    fill: { color: "FEF3C7" }, line: { color: C.accent, width: 0.5 },
  });
  s.addText("원본 goal-derived query (B=1)", {
    x: 0.65, y: 5.95, w: 5.8, h: 0.28,
    fontFace: HFONT, fontSize: 10, bold: true, color: "78350F", margin: 0,
  });
  s.addText("\"x-large lightweight long-sleeve color block hoodies men under 60\"", {
    x: 0.65, y: 6.2, w: 5.8, h: 0.7,
    fontFace: KFONT, fontSize: 11, italic: true, color: "1F2937", margin: 0,
  });

  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.7, y: 5.95, w: 6.2, h: 1.0,
    fill: { color: "FEE2E2" }, line: { color: C.cherry, width: 0.5 },
  });
  s.addText("LLM의 re-search query (B=2 step 1)  ❌ 정보 손실", {
    x: 6.85, y: 5.95, w: 5.9, h: 0.28,
    fontFace: HFONT, fontSize: 10, bold: true, color: "7F1D1D", margin: 0,
  });
  s.addText("\"long sleeve hoodies for men\"   ← size, lightweight, color-block, price 모두 누락", {
    x: 6.85, y: 6.2, w: 5.9, h: 0.7,
    fontFace: KFONT, fontSize: 11, italic: true, color: "991B1B", margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 12 — Phase 3 ㉚ ㉛ Negative results
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 12, "Phase 3 — Negative Results (㉚ ㉛ ㉞)", "더 영리한 LLM 호출도, 더 영리한 결정론적 매처도 cost-of-pass를 못 개선");

  // Three negative-result cards
  const negs = [
    {
      pill: "㉚",
      pcol: C.cherry,
      title: "LLM ASIN re-ranking",
      sub: "constrained-to-retrieval extra LLM call",
      bullets: [
        "Phase 3b strict 47 → 38 (−9)",
        "mean reward 0.71 → 0.58",
        "cost-of-pass(strict) 15× 악화",
        "BM25 첫 결과 > LLM 선택",
      ],
      verdict: "가장 LLM-친화적 형태의 추가 호출도 net-negative",
    },
    {
      pill: "㉛",
      pcol: C.muted,
      title: "Synonym matcher",
      sub: "결정론적 option-matcher 업그레이드",
      bullets: [
        "heather grey ↔ gray, prefix-strip 등",
        "100/100 세션 reward 완전히 동일",
        "WebShop reward는 exact-match만 credit",
        "Strict ceiling 47 (㉗의 96 아님)",
      ],
      verdict: "매처를 똑똑하게 해도 reward 함수가 credit 안 함",
    },
    {
      pill: "㉞",
      pcol: C.cherry,
      title: "Cohort-stratified harm",
      sub: "B=1 vs B=2, zi-known/unknown split",
      bullets: [
        "worse-rate cohort-invariant (~63%)",
        "magnitude는 zi-unknown에서 2× 큼",
        "Δreward −0.13 (hard) vs −0.07 (easy)",
        "Heritage ⑪ direction-refute",
      ],
      verdict: "Hard goal에서 iteration이 더 해롭다",
    },
  ];

  negs.forEach((n, i) => {
    const x = 0.45 + i * 4.32;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 4.13, h: 4.6,
      fill: { color: C.light }, line: { color: C.rule, width: 0.5 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 4.13, h: 0.55,
      fill: { color: n.pcol }, line: { type: "none" },
    });
    s.addText(n.pill, {
      x: x + 0.15, y: 2.0, w: 0.7, h: 0.55,
      fontFace: HFONT, fontSize: 18, bold: true, color: C.white, valign: "middle", margin: 0,
    });
    s.addText(n.title, {
      x: x + 0.85, y: 2.0, w: 3.2, h: 0.55,
      fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
    });
    s.addText(n.sub, {
      x: x + 0.2, y: 2.6, w: 3.8, h: 0.4,
      fontFace: KFONT, fontSize: 11, italic: true, color: C.muted, margin: 0,
    });
    const blines = n.bullets.map((b, idx) => ({
      text: "• " + b,
      options: { breakLine: idx < n.bullets.length - 1 },
    }));
    s.addText(blines, {
      x: x + 0.2, y: 3.05, w: 3.8, h: 2.4,
      fontFace: KFONT, fontSize: 11.5, color: C.ink, paraSpaceAfter: 4, margin: 0,
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 5.7, w: 4.13, h: 0.9,
      fill: { color: C.midnight }, line: { type: "none" },
    });
    s.addText(n.verdict, {
      x: x + 0.2, y: 5.7, w: 3.8, h: 0.9,
      fontFace: KFONT, fontSize: 11, bold: true, color: C.accent, italic: true, valign: "middle", margin: 0,
    });
  });

  // Bottom note
  s.addText([
    { text: "공통 결론  ", options: { bold: true, color: C.cherry } },
    { text: "·  추가 LLM iteration이든 결정론적 매처 개선이든, 이 testbed에서 cost-of-pass를 개선한 시도는 ", options: { color: C.ink } },
    { text: "0개", options: { bold: true, color: C.cherry, fontSize: 13 } },
    { text: ". B=1 + 결정론적 option-aware fallback이 frontier.", options: { color: C.ink } },
  ], { x: 0.5, y: 6.7, w: 12.3, h: 0.3, fontFace: KFONT, fontSize: 11, valign: "middle", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 13 — Phase 4B ㉝ HAL Leaderboard
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 13, "Phase 4B — Cross-domain Validation (㉝)", "HAL GAIA 리더보드 32 agents — WebShop의 패턴이 in-the-wild에서 replicate");

  findingPill(s, 12.0, 1.55, "㉝", C.green);

  // Stat cards
  statCard(s, 0.5, 2.0, 4.05, 1.4, "26/32", "Pareto-dominated agents (81%)", C.cherry);
  statCard(s, 4.65, 2.0, 4.05, 1.4, "6/6", "Frontier 점이 모두 leaner framework", C.green);
  statCard(s, 8.8, 2.0, 4.0, 1.4, "14/15", "Same-model paired에서 leaner win\n(median 3.3× cost-of-pass advantage)", C.primary);

  // Figure (left, large)
  s.addImage({
    path: `${FIG}/hal_leaderboard_pareto.png`,
    x: 0.5, y: 3.55, w: 7.0, h: 3.3,
    sizing: { type: "contain", w: 7.0, h: 3.3 },
  });

  // Right: bullets
  s.addText("관찰", {
    x: 7.7, y: 3.55, w: 5.2, h: 0.35,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.primary, margin: 0,
  });
  s.addText([
    { text: "• ", options: { color: C.green, bold: true } },
    { text: "두 dominant framework 비교: HAL Generalist Agent (leaner) vs HF Open Deep Research (iteration-heavy)", options: { breakLine: true } },
    { text: "• ", options: { color: C.green, bold: true } },
    { text: "15 LLM backbone (Claude · GPT · Gemini · DeepSeek · o4-mini)을 두 framework에서 모두 실행", options: { breakLine: true } },
    { text: "• ", options: { color: C.green, bold: true } },
    { text: "Cross-benchmark replication: WebShop (controlled) + GAIA (observational)이 같은 Pareto 모양", options: { breakLine: true } },
    { text: " ", options: { fontSize: 4, breakLine: true } },
    { text: "Caveat  ", options: { bold: true, color: C.ink } },
    { text: "관찰적 — 같은 agent의 budget sweep 아님. Phase 4A (causal sweep) 추후 옵션", options: { italic: true, color: C.ink } },
  ], {
    x: 7.7, y: 3.95, w: 5.2, h: 2.7,
    fontFace: KFONT, fontSize: 11.5, color: C.ink, paraSpaceAfter: 4, margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 14 — Heritage Verdict + Cumulative
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 14, "Heritage 가설 종합 + 누적 결론", "직전 프로젝트의 4개 예측 — 3개 corroborate (sharper form), 1개 refute");

  // Verdict table
  const vtbl = [
    [{ text: "Heritage", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } },
     { text: "예측 (single-image MCQ)", options: { bold: true, fill: { color: C.primary }, color: C.white } },
     { text: "Agent loop 검증", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } },
     { text: "Verdict", options: { bold: true, fill: { color: C.primary }, color: C.white, align: "center" } }],
    [{ text: "⑧", options: { align: "center", bold: true, color: C.primary } },
     { text: "model fails to recognize ‘I already know’", options: {} },
     { text: "㉓ ㉔ ㉘ ㉚ ㉛ ㉜ ㉝ ㉞", options: { align: "center", fontSize: 10 } },
     { text: "✅ 강력 corroborate", options: { align: "center", bold: true, color: C.green } }],
    [{ text: "⑪", options: { align: "center", bold: true, color: C.primary } },
     { text: "budget hurts easy / saves hard", options: {} },
     { text: "㉕ (prompt level), ㉞ (iteration level)", options: { align: "center", fontSize: 10 } },
     { text: "🟡 prompt confirm, iteration refute", options: { align: "center", bold: true, color: C.accent, fontSize: 10 } }],
    [{ text: "⑮", options: { align: "center", bold: true, color: C.primary } },
     { text: "anti-calibration flip at b=3", options: {} },
     { text: "㉕ (B=3 cell 직접 실행)", options: { align: "center", fontSize: 10 } },
     { text: "❌ 직접 refute", options: { align: "center", bold: true, color: C.cherry } }],
    [{ text: "㉒", options: { align: "center", bold: true, color: C.primary } },
     { text: "vanilla abstention is image-blind", options: {} },
     { text: "㉖ (paired Δ ≈ 0)", options: { align: "center", fontSize: 10 } },
     { text: "✅ 강력 confirm", options: { align: "center", bold: true, color: C.green } }],
  ];
  s.addTable(vtbl, {
    x: 0.5, y: 2.0, w: 12.3, colW: [1.0, 5.3, 3.0, 3.0],
    fontFace: KFONT, fontSize: 11.5, color: C.ink,
    border: { type: "solid", pt: 0.5, color: C.rule }, valign: "middle",
  });

  // Operational rule
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 4.7, w: 12.3, h: 1.5,
    fill: { color: C.midnight }, line: { type: "none" },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 4.7, w: 0.15, h: 1.5,
    fill: { color: C.accent }, line: { type: "none" },
  });
  s.addText("📋  운영 규칙 (이 프로젝트가 ship하는 한 문장)", {
    x: 0.85, y: 4.75, w: 12, h: 0.35,
    fontFace: HFONT, fontSize: 13, bold: true, color: C.accent, margin: 0,
  });
  s.addText([
    { text: "“LLM이 retrieval call을 재발행하지 못하게 하라.”", options: { fontSize: 22, bold: true, color: C.white, breakLine: true } },
    { text: "한 번의 LLM-generated search query가 retrieval-shaped 벤치마크에서 LLM이 가치 더하는 유일한 step. ", options: { fontSize: 12, color: "C9D5DD" } },
    { text: "이후 모든 step (옵션 선택, attribute 매칭, stopping)은 결정론적 정책이 더 잘 다룸.", options: { fontSize: 12, color: "C9D5DD" } },
  ], {
    x: 0.85, y: 5.1, w: 12, h: 1.0,
    fontFace: KFONT, margin: 0,
  });

  // Bottom: cumulative numbers
  s.addText([
    { text: "B=1 + option-aware fallback  ", options: { bold: true, color: C.primary, fontSize: 14 } },
    { text: "→  cost-of-pass(strict) ", options: { color: C.ink, fontSize: 13 } },
    { text: "647 토큰", options: { bold: true, color: C.accent, fontSize: 16 } },
    { text: " / strict success.  Phase 0e baseline 대비 ", options: { color: C.ink, fontSize: 13 } },
    { text: "1,821×", options: { bold: true, color: C.green, fontSize: 16 } },
    { text: " 절감.", options: { color: C.ink, fontSize: 13 } },
  ], { x: 0.5, y: 6.4, w: 12.3, h: 0.55, fontFace: KFONT, valign: "middle", margin: 0 });

  footer(s);
}

// =========================================================
// SLIDE 15 — Novelty / Weakness
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 15, "Novelty Assessment + Weakness", "이 작업의 강한 부분과 약한 부분 — 정직한 self-review");

  // Left: novelty
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.1, h: 4.95,
    fill: { color: "F0FDF4" }, line: { color: C.green, width: 0.8 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 2.0, w: 6.1, h: 0.55,
    fill: { color: C.green }, line: { type: "none" },
  });
  s.addText("✅  강한 부분 (Novelty)", {
    x: 0.65, y: 2.0, w: 5.95, h: 0.55,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText([
    { text: "1.  cost-of-pass for VLM agents", options: { bold: true, color: C.primary, breakLine: true } },
    { text: "       Wang et al. (2508.02694)의 metric을 multi-step + multi-modal로 확장. Single operating point가 아닌 budget sweep으로 Pareto curve를 처음 산출.", options: { color: C.ink, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "2.  Sufficiency-point oracle", options: { bold: true, color: C.primary, breakLine: true } },
    { text: "       Replayable env에서 ‘에이전트가 답을 일찍 알고 있었나’를 정량화하는 새 도구. Heritage ⑧을 multi-step에서 직접 검증 가능하게 함.", options: { color: C.ink, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "3.  Cross-domain validation (controlled + observational)", options: { bold: true, color: C.primary, breakLine: true } },
    { text: "       WebShop budget sweep과 GAIA 리더보드에서 같은 Pareto 모양. Cross-benchmark replication이 portability signal.", options: { color: C.ink, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "4.  Iteration mechanism 분석 (㉜)", options: { bold: true, color: C.primary, breakLine: true } },
    { text: "       ‘Iteration is noise’를 ‘re-search가 query 정보를 떨어뜨림’으로 mechanism 까지 환원. p≈0.007.", options: { color: C.ink, fontSize: 11 } },
  ], {
    x: 0.7, y: 2.65, w: 5.7, h: 4.2,
    fontFace: KFONT, fontSize: 12, paraSpaceAfter: 2, margin: 0,
  });

  // Right: weakness
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.7, y: 2.0, w: 6.1, h: 4.95,
    fill: { color: "FEF2F2" }, line: { color: C.cherry, width: 0.8 },
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 6.7, y: 2.0, w: 6.1, h: 0.55,
    fill: { color: C.cherry }, line: { type: "none" },
  });
  s.addText("⚠️  약한 부분 (Weakness)", {
    x: 6.85, y: 2.0, w: 5.95, h: 0.55,
    fontFace: HFONT, fontSize: 14, bold: true, color: C.white, valign: "middle", margin: 0,
  });
  s.addText([
    { text: "1.  단일 controlled benchmark (WebShop)", options: { bold: true, color: C.cherry, breakLine: true } },
    { text: "       GAIA에서는 leaderboard 점들의 Pareto 분석만; 같은 agent의 budget sweep은 없음 (Phase 4A, ~8h, 미실행).", options: { color: C.ink, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "2.  단일 VLM (Qwen2.5-VL-7B-Instruct)", options: { bold: true, color: C.cherry, breakLine: true } },
    { text: "       Pixtral·LLaVA·Gemini family에서 ㉚ 같은 결과가 동일하게 나올지 미검증. ㉝ HAL은 일부 cross-model coverage 제공.", options: { color: C.ink, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "3.  WebShop의 BM25 dominance가 env-specific 가능성", options: { bold: true, color: C.cherry, breakLine: true } },
    { text: "       Goal text가 BM25에 잘 tuned되어 있어 “BM25 이김” 결과가 다른 retrieval substrate에서 shift할 수 있음.", options: { color: C.ink, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "4.  Temperature=0.0 (결정론적 sampling)", options: { bold: true, color: C.cherry, breakLine: true } },
    { text: "       Stochastic sampling으로 일부 iteration 회복 가능성 — 미검증.", options: { color: C.ink, fontSize: 11, breakLine: true } },
    { text: " ", options: { fontSize: 3, breakLine: true } },
    { text: "5.  HAL leaderboard는 observational", options: { bold: true, color: C.cherry, breakLine: true } },
    { text: "       Different agents, not same agent at varying B.  Causal claim은 WebShop에 의존.", options: { color: C.ink, fontSize: 11 } },
  ], {
    x: 6.9, y: 2.65, w: 5.7, h: 4.2,
    fontFace: KFONT, fontSize: 12, paraSpaceAfter: 2, margin: 0,
  });

  footer(s);
}

// =========================================================
// SLIDE 16 — Next Steps + Q&A
// =========================================================
{
  const s = pres.addSlide();
  s.background = { color: C.white };
  header(s, 16, "Next Steps", "남은 두 가지 옵션 — 그리고 thank you / Q&A");

  // Two cards
  const opts = [
    {
      title: "Phase 4A — GAIA controlled budget sweep",
      cost: "~8h GPU wall",
      pros: [
        "HAL의 observational caveat 해소",
        "동일 agent × 다양한 B의 causal evidence",
        "Reviewer 요구 가능성 대응",
      ],
      cons: [
        "Qwen2.5-VL-7B가 GAIA에 약할 가능성 (floor effect)",
        "추가 8h 소요",
      ],
      verdict: "Optional — Scope B가 이미 cross-benchmark validation 제공",
      col: C.secondary,
    },
    {
      title: "Phase 5 — Paper draft (EMNLP 2026)",
      cost: "outline 완료, prose 작성 잔여",
      pros: [
        "12 finding × 18 heritage finding을 단일 paper로",
        "Section 1–7 outline 완료 (phase5_paper_outline_ko.md)",
        "Headline figures 모두 준비",
      ],
      cons: [
        "Section 3 (heritage 18→1page)이 tight",
        "Title 3개 후보 중 미선택",
      ],
      verdict: "권장 — 다음 세션 우선순위",
      col: C.primary,
    },
  ];
  opts.forEach((o, i) => {
    const x = 0.5 + i * 6.4;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 6.3, h: 4.0,
      fill: { color: C.light }, line: { color: o.col, width: 1.0 },
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 2.0, w: 6.3, h: 0.55,
      fill: { color: o.col }, line: { type: "none" },
    });
    s.addText(o.title, {
      x: x + 0.2, y: 2.0, w: 6.0, h: 0.55,
      fontFace: HFONT, fontSize: 13, bold: true, color: C.white, valign: "middle", margin: 0,
    });
    s.addText("• 비용: " + o.cost, {
      x: x + 0.2, y: 2.65, w: 6.0, h: 0.3,
      fontFace: KFONT, fontSize: 11, italic: true, color: C.muted, margin: 0,
    });
    const lines = [];
    lines.push({ text: "Pros", options: { bold: true, color: C.green, breakLine: true, fontSize: 11.5 } });
    o.pros.forEach((p) => lines.push({ text: "  • " + p, options: { breakLine: true, fontSize: 11 } }));
    lines.push({ text: " ", options: { fontSize: 4, breakLine: true } });
    lines.push({ text: "Cons", options: { bold: true, color: C.cherry, breakLine: true, fontSize: 11.5 } });
    o.cons.forEach((p, idx) => lines.push({ text: "  • " + p, options: { breakLine: idx < o.cons.length - 1, fontSize: 11 } }));
    s.addText(lines, {
      x: x + 0.2, y: 3.0, w: 6.0, h: 2.2,
      fontFace: KFONT, color: C.ink, paraSpaceAfter: 2, margin: 0,
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 5.4, w: 6.3, h: 0.6,
      fill: { color: C.midnight }, line: { type: "none" },
    });
    s.addText(o.verdict, {
      x: x + 0.2, y: 5.4, w: 6.0, h: 0.6,
      fontFace: KFONT, fontSize: 11.5, bold: true, italic: true, color: C.accent, valign: "middle", margin: 0,
    });
  });

  // Thank you
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.5, y: 6.2, w: 12.3, h: 0.75,
    fill: { color: C.midnight }, line: { type: "none" },
  });
  s.addText("Thank you  ·  Questions?", {
    x: 0.5, y: 6.2, w: 12.3, h: 0.75,
    fontFace: HFONT, fontSize: 22, bold: true, color: C.white, align: "center", valign: "middle", margin: 0,
  });

  footer(s);
}

// Save
pres.writeFile({ fileName: "/mnt/ddn/prod-runs/thyun.park/src/agent_budget_eval/docs/presentations/01_progress_report.pptx" })
  .then((f) => console.log("PPT 1 saved:", f));
