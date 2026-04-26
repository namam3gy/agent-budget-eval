# ROADMAP — Cost-aware sequential decision-making for VLM agents

> Living progress-tracking document. **The paper-scope plan lives in [`project.md`](./project.md)** (near-immutable reference); this document tracks how far we've come relative to that plan + next unit of work + insight-mining actions. Updated whenever there is a meaningful change.

Last updated: 2026-04-26 (B-as-env-step rework reset)

---

## 0. One-line summary

Project initialized after pivoting from `vlm_budget_eval/` (single-image MCQ, 18 findings ⑤–㉒). The pivot moves the experimental surface to multi-step agent loops on WebShop, where inference cost actually lives. Nothing is implemented yet — Phase 0 lays down the env wrapper and the first baseline.

---

## 1. Current state

| Item | Status | Notes |
|---|---|---|
| Repo skeleton | ✅ | `uv init` complete; folder layout matches `vlm_budget_eval/` conventions |
| `references/project.md` (frozen plan) | ⚠️ | Part 3 invalidated by 2026-04-26 rework; Parts 1/2/4 partially weakened |
| `references/project_ko.md` | ⚠️ | Korean twin (Rule 7) — same status |
| `references/roadmap.md` (this doc) | ✅ | living tracker (resetting under rework) |
| `references/roadmap_ko.md` | ✅ | Korean twin |
| `CLAUDE.md` | ✅ | Project-specific rules + heritage from `vlm_budget_eval/` |
| Memory rules | ✅ | Carried over from `vlm_budget_eval/` |
| WebShop env install | ✅ | Phase 0 (preserved — framework-independent) |
| Vanilla baseline (Phase 0e, max_steps=15, no fallback) | ✅ | Already consistent with new framework — preserved |
| Sufficiency-point oracle | ❌ invalidated by 2026-04-26 rework | Forced-commit fallback no longer exists |
| Budget-conditional policy (old framework) | ❌ invalidated by 2026-04-26 rework | Phase 2 — to be redefined |
| Pareto curve on WebShop (old framework) | ❌ invalidated by 2026-04-26 rework | Phase 2 — to be regenerated |
| Image-blind ablation (old framework) | ❌ invalidated by 2026-04-26 rework | Phase 2d — to be redone under new framework |
| Phase 3 / 3b / 3d strict-threshold + option-aware results | ❌ invalidated by 2026-04-26 rework | All built on forced-commit fallback |
| Phase 4 Scope B HAL leaderboard analysis | ✅ | Disk artifacts preserved (`runs/hal_leaderboard/`, figures); finding ㉝ entry removed and will be reintroduced under new numbering in Phase G |
| Phase 5 paper outline | ❌ invalidated by 2026-04-26 rework | Removed; new outline in Phase G |
| GAIA cross-domain (Scope A) | ❌ | Phase 4 (still pending) |

---

## 2. Heritage from `vlm_budget_eval/` — predictions to test

> **2026-04-26 reset**: verification pending under the new B-as-env-step framework. The 12 prior findings ㉓–㉞ that touched these predictions were invalidated. The four predictions below remain the heritage we want to test, but with no fallback policy and B = env step.

The 18 findings ⑤–㉒ from the prior project predict — but do not test — the same wasteful behavior in agent loops. The most directly transferable predictions:

- **⑧ "the model fails to recognize 'I already know'"** → predicts that on tasks where the goal was inferable from the first observation (e.g. a goal that exactly matches a returned product title), the agent will keep iterating instead of committing. **Falsifiable in the new framework's mechanism diagnostic (rework plan Phase E)**.
- **⑪ "budget hurts easy / saves hard"** → predicts that adding budget to easy-goal tasks lowers reward (model commits to a worse product after revisiting), while adding budget to hard-goal tasks raises reward. **Falsifiable in the new framework's cohort-stratified analysis (rework plan Phase E)**.
- **⑮ "anti-calibration flip at b=3"** → predicts a regime change in agent behavior at some intermediate budget where it stops being prudent and starts wasting. **Falsifiable in the new framework's budget sweep (rework plan Phase C)**.
- **㉒ "vanilla abstention is image-content blind"** → predicts that obscuring product images won't increase the agent's "I'd rather not commit" rate. **Falsifiable in the new framework's image-blind ablation (rework plan Phase E)**.

All four predictions are concrete enough that the first-pass results in the new framework's Phase C–E experiments will already provide directional answers.

---

## 3. Phase roadmap

> **2026-04-26 reset**: The detailed phase roadmap was wholesale invalidated by the B-as-env-step rework.
> The new framework's phase plan lives in `docs/experiments/2026_04_26_env_step_rework_plan_ko.md` (Phases A–H).
> This section will be repopulated in Phase G with the new framework's phase summaries.

---

## 4. Insight-mining backlog

> **2026-04-26 reset**: Insight-mining backlog cleared. New entries will accrue in Phase G under the new B-as-env-step framework.

| # | Action | Output | Phase |
|---|---|---|---|
| _empty_ | _to be repopulated in Phase G_ | | |

---

## 5. Recent decisions / open questions

- **Q1**: WebShop primary or VWA primary? → **WebShop**, decided 2026-04-25 — operationally cheapest, multi-modal each step, continuous reward.
- **Q2**: Open vs API model? → **Open (Qwen2.5-VL-7B)**, decided 2026-04-25 — full control, matches `vlm_budget_eval/` heritage.
- **Q3**: Sufficiency oracle cost — ~~forking trajectories at every step is O(n²). Acceptable scope?~~ → **resolved by 2026-04-26 rework**: forced-commit fallback removed; sufficiency oracle no longer in scope.
- **Q4**: Cost unit — token count, step count, or wall-clock? → ~~start with token count~~ → **2026-04-26 rework**: B = env step count (Wang et al. cost-of-pass still reported as a downstream metric, but the budget knob itself is steps).
- **Q5**: WebShop install path — share venv with project, or separate? → **separate**, decided 2026-04-25 — dep conflict is unavoidable (WebShop wants `torch==1.11.0` / `transformers==4.19.2` / Python 3.8.13, our stack needs `torch>=2.6` / `transformers>=4.46` for Qwen2.5-VL). WebShop runs in its own uv venv (Python 3.9.x — upstream said 3.8.13 but spaCy 3.3.0's transitive Cython deps dropped cp38 x86_64 wheels post-2024) with portable Adoptium JDK 11. Project venv connects via thin HTTP bridge.
- **Q6** (open): Image observation strategy — (a) fetch product `image_url` from the JSON catalog at observation time (lightweight, may have stale Amazon links), (b) `html` mode + Selenium to render real pages (heavy, requires Chrome), or (c) WebShop's optional pre-extracted ResNet feature files (no raw image, breaks VLM input). → resolved with (a) during Phase 0c (catalog `image_url`).
- **Q7** (open, framework-independent): BM25 dominance on WebShop — invalidated findings ㉚/㉛ both pointed at BM25's first-ranked result outperforming any LLM re-ranking on attribute matching. The mechanism (WebShop reward function = exact attribute match; BM25 retrieval is the latent bound) is independent of the budget framework. To be re-examined in the new framework's Phase E (mechanism diagnostic).

---

## 6. Next unit of work (now-doing)

Execute `docs/experiments/2026_04_26_env_step_rework_plan_ko.md` Phases A–H sequentially.

---

## 7. Change history

| Date | Change |
|---|---|
| 2026-04-25 | Initial draft. Project skeleton (uv init), CLAUDE.md, project.md/_ko.md, roadmap.md/_ko.md, memory rules. Phase 0 not yet started. |
| 2026-04-25 | Phase 0a started. Decided two-env + HTTP bridge architecture (Q5). Cloned WebShop to sibling dir; set up Python 3.9.25 uv venv with Adoptium Temurin JDK 11. Phase 0a expanded into sub-steps i–vi. Image observation strategy added as open Q6. |
| 2026-04-25 | Phase 0a complete. Resolved 7 dep-pin patches beyond upstream requirements.txt (Werkzeug<3, pydantic 1.10, setuptools<81, pip, faiss-cpu 1.7.4, spacy 3.4.4, en_core_web_sm vs lg) — captured in `webshop_install_notes.md`. Bridge `scripts/webshop_server.py` (FastAPI) + client `src/agent_budget_eval/env_client.py` (requests) round-trip verified. Next: Phase 0b. |
| 2026-04-25 | Phase 0a setup hardened into an idempotent reproducer at `scripts/setup_webshop.sh` (re-run is no-op). Phase 0b done: scripted-policy `scripts/run_scripted_smoke.py`, 5/5 episodes done, mean reward 0.264. Convenience: `scripts/start_webshop_server.sh`. Next: Phase 0c (env wrapper + image observation). |
| 2026-04-25 | Phase 0c done: `src/agent_budget_eval/env.py` (`WebShopEnv`/`Observation`/`StepInfo`), image URL surfacing via text-ASIN parsing with `_focused_asin` fallback for product pages. 6/6 tests pass (4 pure + 2 bridge-required). Q6 resolved (option a). Next: Phase 0d (vanilla VLM agent). |
| 2026-04-25 | Phase 0d done: vllm 0.19.1 + Qwen2.5-VL-7B-Instruct on GPU 1 port 8001 (8000 is evo_agents'). Vanilla action-only agent (`src/agent_budget_eval/agents/vanilla.py`) + `scripts/run_vanilla_smoke.py`. 12 pure tests + 2-task end-to-end smoke pass; 0/2 reach `done` because the model loops on option-click after picking the right product (heritage ⑧, preserved as baseline data). ~12k prompt / 130 completion tokens per episode. Next: Phase 0e (100-task baseline). |
| 2026-04-25 | Phase 0 complete. 0e baseline: 100 tasks in 7.4 min via the live vllm + bridge stack. Done rate 8 %, cost-of-pass 295 k tokens (loose) / 591 k (medium) / 1181 k (strict, perfect-match). 92 % of failures are option-click loops. vllm tuning during 0e: `--mm-processor-cache-gb 0` (works around vllm 0.19.1 mm-cache `AssertionError`) + `--mm-processor-kwargs '{"max_pixels": 200704}'` to keep image tokens inside 32 K context. Phase 1 sufficiency-oracle design landed at `docs/experiments/phase1_sufficiency_oracle_design{,_ko}.md`. Next: implement the oracle and produce the wasted-iteration-rate distribution. |
| 2026-04-25 | Phase 1 done (full, n=100). Pilot (n=10) corroborated heritage ⑧ in dramatic form; full run firmed up: **70 / 100 zi-known**, mean wasted_iteration_rate **0.971** at the loose threshold; oracle gets 22 × the reward at ~3 orders of magnitude lower step cost on the zi-known cohort. Cost-of-pass theoretical floor ≈ 9 k tokens / loose-success (34 × the vanilla baseline). Re-ran 0e baseline with deterministic sessions so the oracle can replay; refreshed `docs/figures/phase0e_*.png`. New `docs/figures/phase1_*.png` (3) are the headline Section 3 plots. Pre-executed notebook updated. Finding ㉓ in `docs/insights/insights{,_ko}.md` is now firm. Next: Phase 2 budget conditioning. |
| 2026-04-25 | Phase 2 sweep + image-blind complete (12 sweep cells × n=100 + 1 ablation × n=100). New scripts: `run_phase2_sweep.py`, `run_phase2_all.sh` (vllm-resilient), `run_phase2_recovery.sh` (re-runs failed cells), `run_phase2_finalize.sh` (image-blind + analyses + cleanup), `analyze_phase2.py`, `analyze_phase2_cohorts.py`, `analyze_image_blind.py`, `phase2_consolidate.py`, `quick_summary.py`. Both conditions wrap a forced-commit fallback (`commit_on_exhaust=True`) so low-B cells aren't structurally 0-success. Mid-sweep, the shared vllm was killed by a neighbour's launch and recovery driver picked up B=2 ht through B=32 ht with VLLM_GPU_UTIL=0.35. `docs/figures/phase2_*.png` (9) are the Section 4–5 headline plots. Findings ㉔, ㉕, ㉖ in `docs/insights/insights{,_ko}.md`. Heritage tally: ⑧ corroborated, ⑪ partially corroborated (cohort × prompt level), ⑮ refuted on this testbed, ㉒ strongly corroborated. **Headline: B=1 + fallback hits cost-of-pass = 323 tokens / loose-success — 1000 × below Phase 0e baseline; budget *hurts* near-monotonically across B.** Next: Phase 3 retargeted at strict-threshold attribute matching (stopping is no longer the bottleneck). |
| 2026-04-25 | Phase 2 advisor revisions + Phase 3a diagnostic. (1) B=3 sweep cell directly tests heritage ⑮ "anti-calibration flip at b=3" at the predicted point — interpolates trend cleanly, ⑮ refute is now firm. (2) `image_blind_fallback` at B=8 (paired with `hard_truncation` B=8) tightens ㉖ — paired reward delta indistinguishable from 0 (mean -0.026, sign test p≈0.6 on 27/23 split among differing pairs), token cost halved → image-blind is Pareto-better on cost-of-pass. (3) ㉔ headline reframed from "1000× cheaper" to "iteration adds nothing — one LLM call (search-query) + deterministic stopping is on the Pareto frontier"; LLM marginal contribution is ~24 successes / ~30k tokens above the Phase 1 oracle k=0 floor. (4) Phase 3a static-+-paired analysis (`scripts/analyze_goal_options.py` + `analyze_strict_gap.py`): 96 / 100 goals require options, strict ceiling under skip-options fallback is ~4 / 100, achieved 0-3. Finding ㉗. **Phase 3b headroom up to 50 ×** for strict success if option-aware policy works. |
| 2026-04-25 | Phase 3b complete. `OptionAwareCommitter` (`src/agent_budget_eval/option_aware.py`) is a stateful policy that pulls option specs from the goal text and clicks matching size/color/fit options on the product page before Buy Now. Plumbed through `VanillaAgent.run_episode(option_aware_commit=True)`. Sweep B ∈ {1, 2, 4, 8}, n=100: strict success **47 / 40 / 44 / 44** vs Phase 2 hard_truncation's **0 / 0 / 1 / 2** (Δ +40 to +47 every cell). **B=1 best on every metric** — strict 47, medium 77, mean reward 0.713, 304 tokens/ep, cost-of-pass(strict) 647. Iteration-is-noise pattern from ㉔ holds even with the option-aware fallback. New plots: `docs/figures/phase3b_pareto_strict.png`, `phase3b_strict_vs_budget.png`. Finding ㉘ in `docs/insights/insights{,_ko}.md`. **Half of the ㉗ structural ceiling captured by a rule-based, zero-extra-LLM policy**. Next: Phase 3c cross-VLM check + Phase 3d disambiguation experiments to chase the remaining ~50 strict misses. |
| 2026-04-25 | Phase 3b paired tightening (㉘) + decomposition (㉙) + Phase 3d-ii (㉚). (1) `analyze_phase3b_paired.py` shows B=2 vs B=1 has 21 better, 42 same, 37 worse on the same 100 sessions (sign-test asymmetric, p ≈ 0.04); strict-specific 13 gained / 20 lost — net −7. **Iteration *harms*, not just adds noise**. ㉘ updated. (2) `decompose_strict_misses.py` at Phase 3b B=1: 27 / 53 misses bounded by ASIN choice, 3 / 53 structural, 20 / 53 partial match (~5–8 of which are "weird color name" cases a synonym matcher could close). ㉙ landed. (3) `AsinDisambigAgent` + `scripts/run_phase3d_asin_disambig.py`: search + 1 LLM ASIN-pick + option-aware fallback. Predicted to lift strict toward ~85 by ㉙'s decomposition; **actually lands at strict 38 (vs Phase 3b's 47, −9)**. The LLM's ASIN re-ranking is *worse* than BM25's first result. ㉚ landed. **Strongest "iteration is noise" finding yet — even constrained-to-retrieval LLM use is net-negative.** Phase 3c (cross-VLM) deprioritised since the LLM's marginal contribution is negative regardless of model. Next: Phase 3d-i (deterministic synonym matcher) — the only remaining lever for closing the strict gap. |
| 2026-04-25 | Phase 3d-i (㉛) — synonym + prefix-strip matcher. Extended `_match_option_clickable` with prefix-strip (`xnj-`, `e-`, `z-`, `a3-`, `c2-` — guarded by `\d+-` or single-letter pattern so `xx-large` isn't affected), `grey ↔ gray`, and `heather <color>` → `<color>` rewriting. 6 new tests, 18 total green. **Re-running B=1 with the upgraded matcher gives identical headline numbers**: strict 47, mean reward 0.713, 304 tokens/ep. The matcher fires more clicks (`commit_steps_mean` 3.52 → 3.55) but on the 3 sessions where the click sequence differs the reward is unchanged because **WebShop's reward function requires exact attribute matches** — `gray` doesn't credit `heather grey`. **The practical ceiling is ≈ 47 / 100 strict, not the ㉗ static 96**. Phase 2 + 3 fully closed. Heritage tally final: ⑧ corroborated (㉔ ㉘ ㉚ ㉛), ⑪ partially corroborated (㉕), ⑮ refuted at predicted budget (㉕), ㉒ strongly corroborated (㉖). Next: Phase 4 stretch (GAIA generalisation) or Phase 5 paper draft. |
| 2026-04-25 | Advisor-driven verification + checkpoint. (1) ㉚ framing audit: `scripts/inspect_3dii_lost_strict_prompts.py` reconstructs the exact ASIN-pick prompt body for all 28 lost-strict sessions (3b strict-pass → 3d-ii strict-fail). All 28 / 28 prompts contained the full goal with attribute specs (`color: …, size: …`), 10.0 ASINs in clickables on average, 10.0 search results with title+price on average, ~3 330 prompt tokens. **Prompt is not the bottleneck**; the issue is structural — option attributes are not in titles, so title-based reranking is fundamentally a downstream-prediction problem and BM25 dominates. ㉚ stands as written; verification note added to `insights{,_ko}.md`. Artifact: `runs/phase3d_prompt_inspection/`. (2) Pre-executed reproducer extended: renamed `notebooks/phase2_demo.ipynb` → `notebooks/phase2_3_demo.ipynb` + `build_*.py`. Added cells for ㉗ option-prevalence ceiling, ㉘ paired sign-test (recomputes 21/42/37 split + two-sided p≈0.05 from raw trajectories), ㉛ matcher null result (identical aggregates, 0 / 100 sessions differ in reward). Notebook is now a single-pass walkthrough of Phase 2 + Phase 3 findings. (3) Final checkpoint. |
| 2026-04-25 | Phase 4 design doc (`docs/experiments/phase4_gaia_design{,_ko}.md`). Captures the "designed scope" the advisor flagged as missing before any Phase 4 code lands. Three feasibility scopes (A: full GAIA Level 1 sweep n=50; B: HAL leaderboard re-analysis; C: synthetic). Recommended ordering: B first (~2–3 h, may already give clean external validation), then A only if B inconclusive, C only if reviewers demand. Acceptance criteria specified for each — falsifies vs corroborates ㉔ ㉘ ㉒. No code; no env wrappers; no agents. Phase 4 is now ready to start in a future session. |
| 2026-04-25 | ㉜ B=2 step-1 action stratification + comprehensive findings notebook. (1) `scripts/analyze_b2_action_breakdown.py` stratifies the 100 paired Phase 3b B=1 vs B=2 sessions by the LLM's step-1 action kind. **Re-search**: 35 sessions, 2 better / 13 worse, sign-test p≈0.007. **Click ASIN**: 65 sessions, 19 better / 24 worse, p≈0.54 (NS). 66 % of re-searches produce a *shorter* query than the original (catastrophic example: session 7 drops 101 chars, reward 1.00 → 0.04). The "iteration harms" effect from ㉘ is concentrated in re-search; ASIN re-selection is even (matches ㉚'s null-result). The paper's operational rule: **don't let the LLM reissue the search query**. ㉜ landed in `insights{,_ko}.md`. (2) `notebooks/findings_overview.ipynb` (+ builder): 27-cell pre-executed walkthrough of all findings ㉓–㉜ with key tables + figures + one-line headlines. README updated to point at the new top-level overview notebook. |
| 2026-04-25 | ㉝ Phase 4 Scope B (HAL leaderboard external validation). Pulled GAIA leaderboard from `https://hal.cs.princeton.edu/gaia` (snapshot 2026-04-25, 32 agent runs). `scripts/analyze_hal_leaderboard.py` computes Pareto frontier and same-model paired comparisons. **Headline: 26/32 (81 %) Pareto-dominated; the entire 6-point Pareto frontier is the leaner framework (HAL Generalist Agent), 0 points from HF Open Deep Research. Same-model paired (15 LLMs): leaner wins cost-of-pass on 14/15 (median 3.3× advantage)**. The "iteration is noise" pattern replicates *across benchmark structure* (WebShop retrieval-shopping → GAIA multi-tool research). External validation of ㉔ achieved without running any model — pure analysis on public leaderboard data, ~3 s wall. New plots: `docs/figures/hal_leaderboard_{pareto,paired_models}.png`. ㉝ landed in `insights{,_ko}.md`; findings overview notebook + README updated. Phase 4 Scope A (full GAIA Level 1 sweep) is now optional — Scope B alone gives the paper its cross-domain validation paragraph. Heritage tally: ⑧ now strongly corroborated *across benchmark structure*. |
| 2026-04-25 | ㉞ Cohort-stratified ㉘ analysis. `scripts/analyze_iteration_harm_by_cohort.py` splits the Phase 3b paired comparison by Phase 1's zi-known/zi-unknown cohort. **Worse-rate is roughly cohort-invariant** (zi-known 22/35 = 63%, zi-unknown 15/23 = 65%) — iteration's *direction* of harm is uniform. **But harm magnitude is ~2× larger on zi-unknown** (mean reward drop −0.13 vs −0.07 on zi-known, persistent across B=2/4/8). Heritage ⑪ ("iteration saves hard goals") is *direction-refuted*: iteration hurts hard goals too, just with smaller statistical resolution due to n=30 cohort. Per-cohort sign tests are NS individually (p≈0.18); the aggregate ㉘ result is significant (p≈0.05). ㉞ landed in `insights{,_ko}.md`; findings overview notebook extended; README updated with ㉓–㉞. |
| 2026-04-25 | Phase 5 paper outline draft (`docs/experiments/phase5_paper_outline{,_ko}.md`). Organizes 18 heritage findings + 12 agent-loop findings into a 9-10 page Section 1-7 structure for EMNLP 2026. Working title (recommended): "Iteration is noise: Pareto-optimal stopping for VLM agents". Page-one figure: `phase2_pareto.png` side-by-side with `hal_leaderboard_pareto.png` (controlled WebShop + in-the-wild GAIA cross-benchmark replication). Identifies 5 open questions before prose drafting (title commitment, Section 3 length, ⑮ refutation framing, ㉛ null result framing, Phase 4 Scope A urgency). No prose; outline only — paper writing itself is deferred to a future session. |
| 2026-04-26 | **B-as-env-step rework — phases 1/2/3/3b/3d invalidated, branch `feat/env-step-budget` created, fresh start.** The user rejected the prior `B = max LLM call count` + deterministic forced-commit fallback methodology; B is now `env step count` with no fallback. Phase A executed: invalidated `runs/` artifacts deleted (preserved: `runs/phase0e_baseline/` and `runs/hal_leaderboard/`), invalidated figures deleted (preserved: 3 phase0e + 2 hal_leaderboard), 12 findings ㉓–㉞ removed from `docs/insights/insights{,_ko}.md` with reset notice, phase 1 sufficiency-oracle design + phase 2 budget-conditioning design + phase 5 paper outline removed (preserved: phase 4 GAIA design + the rework plan), `references/project{,_ko}.md` Part 3 wholesale replaced + Part 2 contribution #2 deleted + Part 2 contribution #3 weakened + Part 4 title candidates removed, `references/roadmap{,_ko}.md` reset. New framework's findings start at ① in Phase G. |
