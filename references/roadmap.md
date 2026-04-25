# ROADMAP — Cost-aware sequential decision-making for VLM agents

> Living progress-tracking document. **The paper-scope plan lives in [`project.md`](./project.md)** (near-immutable reference); this document tracks how far we've come relative to that plan + next unit of work + insight-mining actions. Updated whenever there is a meaningful change.

Last updated: 2026-04-25 (project initialized; Phase 0 not yet started)

---

## 0. One-line summary

Project initialized after pivoting from `vlm_budget_eval/` (single-image MCQ, 18 findings ⑤–㉒). The pivot moves the experimental surface to multi-step agent loops on WebShop, where inference cost actually lives. Nothing is implemented yet — Phase 0 lays down the env wrapper and the first baseline.

---

## 1. Current state

| Item | Status | Notes |
|---|---|---|
| Repo skeleton | ✅ | `uv init` complete; folder layout matches `vlm_budget_eval/` conventions |
| `references/project.md` (frozen plan) | ✅ | Cost-of-pass framing, WebShop primary, GAIA cross-domain |
| `references/project_ko.md` | ✅ | Korean twin (Rule 7) |
| `references/roadmap.md` (this doc) | ✅ | living tracker |
| `references/roadmap_ko.md` | ✅ | Korean twin |
| `CLAUDE.md` | ✅ | Project-specific rules + heritage from `vlm_budget_eval/` |
| Memory rules | ⚠️ | TBD this session |
| WebShop env install | ❌ | Phase 0 |
| Vanilla baseline | ❌ | Phase 0 |
| Sufficiency-point oracle | ❌ | Phase 1 |
| Budget-conditional policy | ❌ | Phase 2 |
| Pareto curve on WebShop | ❌ | Phase 2 |
| GAIA cross-domain | ❌ | Phase 4 |

---

## 2. Heritage from `vlm_budget_eval/` — predictions to test

The 18 findings ⑤–㉒ from the prior project predict — but do not test — the same wasteful behavior in agent loops. The most directly transferable predictions:

- **⑧ "the model fails to recognize 'I already know'"** → predicts that on tasks where the goal was inferable from the first observation (e.g. a goal that exactly matches a returned product title), the agent will keep iterating instead of committing. **Falsifiable on Phase 1 sufficiency-point analysis**.
- **⑪ "budget hurts easy / saves hard"** → predicts that adding budget to easy-goal tasks lowers reward (model commits to a worse product after revisiting), while adding budget to hard-goal tasks raises reward. **Falsifiable on Phase 2 Pareto by goal difficulty**.
- **⑮ "anti-calibration flip at b=3"** → predicts a regime change in agent behavior at some intermediate budget where it stops being prudent and starts wasting. **Falsifiable on Phase 2 budget sweep**.
- **㉒ "vanilla abstention is image-content blind"** → predicts that obscuring product images won't increase the agent's "I'd rather not commit" rate. **Falsifiable on Phase 3 ablation**.

All four predictions are concrete enough that the first-pass results in Phase 1–2 will already provide directional answers.

---

## 3. Phase roadmap

Each phase is an independent deliverable. Phase 0–1 require no training; Phase 3 may.

### Phase 0 — Setup + first vanilla baseline (target: 3 days)

Goal: install WebShop, wrap it in our action/observation interface, run one vanilla Qwen2.5-VL-7B agent on 100 tasks. Confirm we can record per-step input/output token counts and per-task final reward.

- [ ] **0a. Install WebShop env** — `pip install -e <princeton-nlp/WebShop>`. Verify product index loads.
- [ ] **0b. Smoke test** — 5-task scripted-policy run that exercises every action type (search, click, buy).
- [ ] **0c. Env wrapper** — `src/agent_budget_eval/env.py` — wraps WebShop's step API, exposes (text observation, image observation, action space, reward, done).
- [ ] **0d. Vanilla agent** — `src/agent_budget_eval/agents/react.py` — simple ReAct-style Qwen2.5-VL-7B agent. Counts in/out tokens per step.
- [ ] **0e. Baseline run** — `scripts/run_baseline_react.py` — 100-task evaluation. Record per-step trace + final reward.

**Exit criterion**: baseline JSONL on disk with per-step (input_text, output_text, input_tokens, output_tokens, action, reward) for ≥100 tasks.

### Phase 1 — Wastefulness measurement (target: 4 days)

Goal: define and measure `wasted_iteration_rate` and `cost-of-pass` on the Phase-0 baseline.

- [ ] **1a. Sufficiency-point oracle** — `scripts/run_sufficiency_oracle.py` — for each baseline trajectory, fork at every step *k*, force the agent to commit, record the resulting reward. Earliest *k* with reward ≥ θ = sufficiency point.
- [ ] **1b. Wastefulness metric** — `wasted_iteration_rate = (total_steps − sufficiency_step) / total_steps`. Compute distribution.
- [ ] **1c. Cost-of-pass** — `cost_of_pass = total_tokens / max(1, n_successful_tasks)` at each budget setting. Adopt Wang et al. (2508.02694) definition.
- [ ] **1d. Headline plot** — `docs/figures/phase1_wastefulness.png` — distribution of `wasted_iteration_rate` + cost-of-pass on the baseline.
- [ ] **1e. Test the four heritage predictions** — split tasks by zero-info-correct cohort (analog of `vlm_budget_eval` zi_correct/zi_wrong). Confirm or refute ⑧, ⑪.

**Exit criterion**: paper-grade Section 3.1 numbers on baseline wastefulness. INSIGHTS first 2–3 entries.

### Phase 2 — Budget-conditional policy + Pareto (target: 4 days)

Goal: produce the headline Pareto curve. Show whether prompt-only budget conditioning moves cost-of-pass.

- [ ] **2a. Budget-prompt agent** — `src/agent_budget_eval/agents/budget_react.py` — same as ReAct but the system prompt carries `Remaining budget: N`. Sweep N ∈ {1, 2, 4, 8, 16, 32} steps.
- [ ] **2b. Hard-truncation baseline** — for comparison; just cap step count.
- [ ] **2c. Pareto plot** — `docs/figures/phase2_pareto.png` — cost vs reward curve.
- [ ] **2d. Test predictions ⑮ and ㉒** — does the budget sweep show a regime change? Does an image-degradation ablation move abstention?

**Exit criterion**: Pareto curve figure. INSIGHTS entries 4–6.

### Phase 3 — Policy improvement (target: 1 week)

Goal: improve cost-of-pass via a stopping classifier or a novelty-aware policy. Choose direction based on Phase 2 bottleneck.

- [ ] **3a. Bottleneck diagnosis** — Phase 2 should reveal whether the dominant failure is stopping (revisits) or exploration (skips).
- [ ] **3b. Targeted policy variant** — SFT or DPO; full RL only if the simpler approaches fail.
- [ ] **3c. Re-run Pareto** — confirm cost-of-pass improvement at every budget level.

### Phase 4 — Cross-domain validation (target: 4 days)

- [ ] **4a. GAIA token-cost runs** — minimal agent on a GAIA subset; compare to HAL leaderboard.
- [ ] **4b. (Optional) VisualWebArena** — set up Docker, run baseline + budget-conditional.

### Phase 5 — Paper draft (target: 5 days)

- [ ] Sections 1–6, figures, related work, ablations, limitations.

---

## 4. Insight-mining backlog

| # | Action | Output | Phase |
|---|---|---|---|
| I1 | Distribution of `wasted_iteration_rate` per task difficulty | plot | Phase 1 |
| I2 | Did the agent revisit the same product page across steps? | step-similarity histogram | Phase 1 |
| I3 | Does the agent ever request the *same* search twice? | search-query duplication rate | Phase 1 |
| I4 | Where does the model lose reward when forced to early-commit? | per-attribute breakdown | Phase 1 |
| I5 | Does ⑧ generalize? (zi-known cohort wastes more on WebShop too?) | cohort × wastefulness plot | Phase 1 |
| I6 | Does ⑪ b=1 cross-over generalize? (low-budget hurts easy goals?) | per-cohort budget sweep | Phase 2 |
| I7 | Does ⑮ flip generalize? (regime change at some budget?) | cohort × budget sweep | Phase 2 |
| I8 | Does ㉒ image-blindness generalize? (masking product images doesn't move abstain rate?) | masked vs unmasked rates | Phase 2 |
| I9 | Cross-VLM check: same patterns on LLaVA-OneVision-7B? | comparison table | Phase 4 |

---

## 5. Recent decisions / open questions

- **Q1**: WebShop primary or VWA primary? → **WebShop**, decided 2026-04-25 — operationally cheapest, multi-modal each step, continuous reward.
- **Q2**: Open vs API model? → **Open (Qwen2.5-VL-7B)**, decided 2026-04-25 — full control, matches `vlm_budget_eval/` heritage.
- **Q3**: Sufficiency oracle cost — forking trajectories at every step is O(n²). Acceptable scope? → tentative answer: cap at every-other-step or every-third-step on long trajectories.
- **Q4**: Cost unit — token count, step count, or wall-clock? → start with token count (matches Wang et al. cost-of-pass), report step count alongside.

---

## 6. Next unit of work (now-doing)

→ **Phase 0a**: WebShop env install. Verify the upstream package (princeton-nlp/WebShop) installs cleanly inside the project venv on this host. If it fails, fall back to a manual setup from the GitHub clone.

---

## 7. Change history

| Date | Change |
|---|---|
| 2026-04-25 | Initial draft. Project skeleton (uv init), CLAUDE.md, project.md/_ko.md, roadmap.md/_ko.md, memory rules. Phase 0 not yet started. |
