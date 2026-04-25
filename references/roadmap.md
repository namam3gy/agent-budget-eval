# ROADMAP — Cost-aware sequential decision-making for VLM agents

> Living progress-tracking document. **The paper-scope plan lives in [`project.md`](./project.md)** (near-immutable reference); this document tracks how far we've come relative to that plan + next unit of work + insight-mining actions. Updated whenever there is a meaningful change.

Last updated: 2026-04-25 (Phase 2 + 3 fully closed; ㉘–㉛ landed; cumulative conclusion: agent loop is wrong abstraction on WebShop)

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
| WebShop env install | ✅ | Phase 0 |
| Vanilla baseline | ✅ | Phase 0e |
| Sufficiency-point oracle | ✅ | Phase 1 (㉓) |
| Budget-conditional policy | ✅ | Phase 2 (㉔, ㉕) |
| Pareto curve on WebShop | ✅ | Phase 2 (㉔) |
| Image-blind ablation | ✅ | Phase 2d (㉖) |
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

**Architectural note (2026-04-25)**: WebShop's pinned 2022-era deps (`torch==1.11.0`, `transformers==4.19.2`, `spacy==3.3.0` w/ Cython subdeps that dropped cp38 wheels) cannot share a venv with our Qwen2.5-VL stack (`torch>=2.6`, `transformers>=4.46`). Therefore: WebShop runs in its own uv-managed Python 3.9.x venv at `/mnt/ddn/prod-runs/thyun.park/src/WebShop/.venv/` with a portable Adoptium Temurin JDK 11 (no sudo, no conda). Our project venv talks to it via a thin HTTP bridge server. See open question Q5 below.

- [x] **0a. Install WebShop env** — done 2026-04-25:
  - [x] 0a-i. Cloned `princeton-nlp/WebShop` to `/mnt/ddn/prod-runs/thyun.park/src/WebShop/`.
  - [x] 0a-ii. Adoptium Temurin JDK 11 (portable tarball) at `WebShop/jdk-11/` + `uv venv --python 3.9.25 .venv` inside `WebShop/`.
  - [x] 0a-iii. Installed `agent_budget_eval/scripts/webshop_requirements.txt` (drops PyPI placeholders `env`/`train`; pins `Werkzeug<3`, `pydantic>=1.10,<1.11`, `setuptools<81`, `pip`, `faiss-cpu==1.7.4`; bumps `spacy 3.3.0 → 3.4.4` for Py3.9 typing compat).
  - [x] 0a-iv. Manually ran upstream `setup.sh` body (skipped conda): downloaded small dataset (`items_shuffle_1000.json`, `items_ins_v2_1000.json`, `items_human_ins.json`), spaCy `en_core_web_sm` (NOT `_lg` — only `_sm` is `spacy.load`-ed in `goal.py`), BM25 indexes via pyserini (all 4: `indexes/`, `indexes_100/`, `indexes_1k/`, `indexes_100k/`).
  - [x] 0a-v. FastAPI bridge `scripts/webshop_server.py` (runs in WebShop venv) — `/info`, `/reset`, `/step`, `/close`. Image endpoint deferred to 0c (need `WebAgentSiteEnv` Selenium or product `image_url` extraction).
  - [x] 0a-vi. `requests`-based client `src/agent_budget_eval/env_client.py` — smoke confirms `/reset` returns goal observation, `/step('search[shoes]')` returns 39-result page in the 1k subset.
- [x] **0b. Smoke test** — done 2026-04-25. `scripts/run_scripted_smoke.py` runs a buy_now > search > first-non-nav-clickable policy through the bridge. 5/5 episodes reached `done`, mean steps=3.0, mean reward=0.264, trajectories at `runs/phase0b_smoke/<UTC>/trajectories.jsonl`. Confirms the bridge round-trips both action types (search[query], click[token]) and emits a non-zero reward signal. Convenience wrapper: `scripts/start_webshop_server.sh`.
- [x] **0c. Env wrapper** — done 2026-04-25. `src/agent_budget_eval/env.py` (`WebShopEnv` + `Observation` + `StepInfo`) wraps the bridge client + the items catalog. Image URLs surface via two paths: (i) parse all ASINs out of the observation text and look them up in `items_shuffle_1000.json` (covers the multi-result search page); (ii) when no ASIN appears (product page only echoes the product name), fall back to the most recent `click[bxxx]` ASIN — env wrapper tracks `_focused_asin`. `tests/test_env.py` covers pure helpers + two bridge-required integration tests; all 6 pass. Q6 resolved with option (a) (catalog `image_url`, no Selenium).
- [x] **0d. Vanilla agent** — done 2026-04-25. **Action-only** prompt (no ReAct CoT) at `src/agent_budget_eval/agents/vanilla.py`. Backend: vllm 0.19.1 OpenAI-compatible server on GPU 1 port **8001** (NOT 8000 — that's `evo_agents`' Qwen2.5-32B), launched via `scripts/start_vllm.sh`. All `Observation.image_urls` passed as image_url blocks (N thumbnails on search results, 1 on product page). Token counts read from `response.usage.{prompt_tokens,completion_tokens}` (image tokens included). 12 pure tests + 2-task end-to-end smoke (`scripts/run_vanilla_smoke.py`) ~ 12k prompt / 130 completion tokens per episode. The model gets stuck looping on option-click after picking the right product — direct manifestation of heritage finding ⑧ — and is preserved as baseline data for Phase 1, not "fixed".
- [x] **0e. Baseline run** — done 2026-04-25. `scripts/run_vanilla_baseline.py` ran 100 tasks in 7.4 min on the vllm + WebShop infra. Aggregated by `scripts/analyze_phase0e.py`. **Headline (`runs/phase0e_baseline/20260425T132434Z/summary.json`)**: done rate **8%**, success rate **8% / 4% / 2%** at reward thresholds **{>0, ≥0.5, =1.0}**, **cost-of-pass = 295k / 591k / 1181k tokens per success** (Wang et al. 2508.02694). Mean reward 0.046, mean 14.04 steps/episode (most tasks max out at 15), mean 23 k prompt + 184 completion tokens/episode, parse-failure rate **0%**. The 92% failure mode is dominated by the option-click loop preserved from Phase 0d smoke — the Phase 1 sufficiency oracle (design at `docs/experiments/phase1_sufficiency_oracle_design.md`) will quantify what fraction of those 14 steps were wasted.

**Exit criterion**: baseline JSONL on disk with per-step (input_text, output_text, input_tokens, output_tokens, action, reward) for ≥100 tasks. ✅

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

- [x] **2a. Budget-prompt agent** — `src/agent_budget_eval/agents/budget_conditioned.py` (action-only, `STEP BUDGET` system prompt + per-turn `[Remaining steps: K of N]` user header). Sweep N ∈ {1, 2, 4, 8, 16, 32}.
- [x] **2b. Hard-truncation baseline** — same `VanillaAgent` with `max_steps=B`. Both conditions wrap the same forced-commit fallback (`commit_on_exhaust=True`) so low-B cells aren't structurally 0-success.
- [x] **2c. Pareto plot** — `docs/figures/phase2_pareto.png`, `phase2_tokens_vs_budget.png`, etc. Cost-of-pass scales near-exponentially with B; B=1 is Pareto-optimal at ~300–400 tokens / loose-success.
- [x] **2d. Test predictions ⑮ and ㉒** — ⑮ refuted (no regime change in cost-of-pass); ㉒ strongly corroborated (image-blind ablation: 95/100 same reward, mean delta +0.009, half the tokens).

**Exit criterion**: Pareto curve figure. INSIGHTS entries ㉔ ㉕ ㉖. ✅ All landed 2026-04-25.

**Headline**: forced-commit fallback alone collapses cost-of-pass by ~1000× (323 k → 323 tokens at B=1 hard_truncation); budget hurts uniformly across B; the LLM's value-add is the search-query generation, not iterative decision-making. See ㉔ for the full table.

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
- **Q5**: WebShop install path — share venv with project, or separate? → **separate**, decided 2026-04-25 — dep conflict is unavoidable (WebShop wants `torch==1.11.0` / `transformers==4.19.2` / Python 3.8.13, our stack needs `torch>=2.6` / `transformers>=4.46` for Qwen2.5-VL). WebShop runs in its own uv venv (Python 3.9.x — upstream said 3.8.13 but spaCy 3.3.0's transitive Cython deps dropped cp38 x86_64 wheels post-2024) with portable Adoptium JDK 11. Project venv connects via thin HTTP bridge.
- **Q6** (open): Image observation strategy — (a) fetch product `image_url` from the JSON catalog at observation time (lightweight, may have stale Amazon links), (b) `html` mode + Selenium to render real pages (heavy, requires Chrome), or (c) WebShop's optional pre-extracted ResNet feature files (no raw image, breaks VLM input). → tentative: (a) first, fall back to (b) if links are too dead. Decide during Phase 0c.

---

## 6. Next unit of work (now-doing)

→ **Phase 4 / Paper draft (next-up)**: Phase 2 + 3 are now fully complete. ㉛ closed the synonym-matcher question — even free deterministic upgrades don't lift strict above 47 because WebShop's reward function requires exact attribute matches, not approximate ones. The B=1 + OptionAwareCommitter cell is the achievable Pareto-optimal point on this benchmark.

- [x] **3a. Strict-threshold diagnosis** — ㉗.
- [x] **3b. Option-aware policy variant** — ㉘ (B=1 best). ㉙ decomposition. ㉚ ASIN-disambig negative result.
- [x] **3d-i. Synonym / prefix-strip matcher** — ㉛. Strict success unchanged at 47; matcher fires more clicks but WebShop's exact-match reward doesn't credit them.
- [ ] ~~3c. Cross-VLM check~~ — *deprioritised* per ㉚.
- [ ] **4a. GAIA token-cost runs** *(stretch)* — minimal agent on a GAIA subset to test whether "iteration is noise" generalises off-WebShop.
- [ ] **5. Paper draft** — ㉔ ㉕ ㉖ ㉘ ㉚ ㉛ are the headline results. Section 3 = Phase 1 ㉓; Section 4 = Phase 2 budget sweep + cohort split + image-blind; Section 5 = Phase 3 option-aware + ASIN-disambig negative + matcher-doesn't-help; Section 6 = related work + limitations (especially: the BM25 retrieval set is the latent bound; the WebShop reward is exact-match).

**The cumulative Phase 2 + 3 finding** (final, after 9 cells of experiments and 100 sessions per cell): **on WebShop, the agent loop is the wrong abstraction. One LLM-generated search query plus a deterministic option-aware stopper sits on the cost-of-pass(strict) Pareto frontier at 647 tokens per strict-success — every extra LLM step tested has been net-negative on every metric.**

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
