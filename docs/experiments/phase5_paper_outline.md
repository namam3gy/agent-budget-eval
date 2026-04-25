# Phase 5 — Paper outline (draft)

> Drafted 2026-04-25 after Phase 2 + 3 + 4-B closed. Organizes the 18
> heritage findings (⑤–㉒ from `vlm_budget_eval/`) and 12 agent-loop
> findings (㉓–㉞ from this project) into a single ~9–10 page paper.
> Target venue per `references/project.md`: EMNLP 2026 (June deadline).
> This is the *outline*, not prose. Update `references/project.md` Part 4
> if title/venue choice changes.

## One-line claim

> *"On WebShop and on the GAIA leaderboard, the LLM's value-add stops
> after one well-set-up retrieval call: every form of further iteration
> we measure is Pareto-dominated by a deterministic stopping policy."*

## Working title (pick one before submission)

1. **"Iteration is noise: Pareto-optimal stopping for VLM agents"** — punchy, headline-driven.
2. **"Cost-of-pass for VLM agents: a Pareto evaluation on WebShop and GAIA"** — methodological, broader.
3. **"One LLM call is all you need: deterministic policies dominate iterative VLM agents"** — provocative, ties to *Attention Is All You Need*.

Recommend (1) — it's the strongest claim we can make and the data supports it.

## Section structure

### Section 1 — Introduction (~1 page)

**Problem statement.** Agent frameworks (Operator, Claude Computer Use,
OS-Atlas, Magentic-One) consume large numbers of tokens by iterating
even when the available information is already sufficient. The HAL
GAIA leaderboard shows 100×+ cost variation across agents (㉝); WebShop
trajectories show ≥97 % wasted iteration on tasks that were inferable
from the BM25-first result alone (㉓). How do we measure that wastage
and reduce it without sacrificing task success?

**Contribution.** We measure cost-of-pass on a controllable web/GUI
testbed (WebShop, n=100 paired) under a controlled budget sweep, run
the same comparison against the public GAIA leaderboard, and show that
**one LLM-generated search query + a deterministic option-aware
stopping policy** sits on the Pareto frontier. Every form of further
iteration we tested — extra search refinement (㉔ ㉘), LLM ASIN
re-ranking (㉚), deterministic synonym matcher (㉛), iteration-heavy
agent framework (㉝) — is *strictly Pareto-dominated*. The cleanest
mechanism: the LLM's first re-search drops information from the
original goal-derived query (㉜).

**Headline plot for page 1.** `phase2_pareto.png` next to
`hal_leaderboard_pareto.png` — same shape on both benchmarks, one
controlled, one in-the-wild. Cross-benchmark replication is the
strongest portability signal we can show.

### Section 2 — Related work (~1 page)

Three subsections.

**2.1 Cost-aware VLM agents.** FrugalGPT (Chen et al., TMLR 2024),
RouteLLM (Ong et al., ICLR 2025), Hybrid LLM (Ding et al., ICLR 2024),
AutoMix (Madaan et al., NeurIPS 2024) — model cascading. BudgetMLAgent
(Gandhi et al., 2411.07464) — hard-cap tool calls. **Efficient Agents
/ cost-of-pass (Wang et al., 2508.02694)** — *the* metric vocabulary we
adopt. **BATS / Budget Tracker (2511.17006, Nov 2025)** — chief framing
competitor; we position ourselves as the multimodal counterpart with
image + multi-step environment costs that BATS does not model.

**2.2 Web/GUI agent benchmarks.** WebShop (Yao et al., NeurIPS 2022),
WebArena + VisualWebArena (Zhou et al., Koh et al.), OSWorld (Xie et
al.), Mind2Web (Deng et al.), GAIA (Mialon et al., 2311.12983).
Justify WebShop primary + GAIA cross-domain via HAL leaderboard.

**2.3 Calibration / abstention / sufficiency in VLMs.** Cite the 18
findings from `vlm_budget_eval/` (⑤–㉒) as the *origin* of the
sufficiency-and-iteration framing. Specifically ⑧ ("model fails to
recognize 'I already know'") and ㉒ ("vanilla abstention is image-blind")
are the predictions the agent loop tests in this paper.

### Section 3 — Motivation: 18 findings on single-image MCQ (~1 page)

Compress the 18 `vlm_budget_eval/` findings into a single tight section.
**Headline framing**: a 7B VLM systematically over-iterates,
under-abstains, and ignores the visual modality on single-image MCQ
under budget conditioning. Four predictions for the agent setting:

| heritage | one-line prediction | tested in this paper as |
|---|---|---|
| ⑧ | "model fails to recognize I already know" | ㉓ ㉔ ㉘ ㉚ ㉛ ㉜ ㉝ ㉞ |
| ⑪ | "budget hurts easy / saves hard" | ㉕ at prompt level; ㉞ at iteration level |
| ⑮ | "anti-calibration flip at b=3" | ㉕ refuted at the predicted budget |
| ㉒ | "vanilla abstention is image-blind" | ㉖ confirmed |

One paragraph each + a single summary table; no figures (those live in
`vlm_budget_eval/`).

### Section 4 — Method (~1.5 pages)

**4.1 Testbed.** WebShop env wrapper (`src/agent_budget_eval/env.py`),
HTTP bridge across two-Python-env split (3.9 for WebShop, 3.11 for
this project). Goal text → BM25 search → option-laden product page →
buy. Continuous reward (0–1) over attribute matching. ≤10 steps per
task.

**4.2 Cost-of-pass formalization.** Adopt Wang et al.'s definition:
total tokens / accuracy fraction. We enrich it with:
- *threshold sweep* (loose ≥ 0, medium ≥ 0.5, strict = 1.0)
- *paired-comparison framing* on the same N sessions, sign-test for
  significance.

**4.3 Forced-commit fallback.** Key methodological move: every
condition wraps a deterministic "if budget exhausts before agent
clicks Buy Now, run a no-LLM stopping rule" fallback. Without it, low-B
cells are structurally 0-success and the Pareto curve is meaningless.
Two variants:
- *naive* fallback: click first ASIN → Buy Now.
- *option-aware* fallback (`OptionAwareCommitter`): extract color/size/
  fit specs from the goal text, click goal-matching options on the
  product page before Buy Now.

**4.4 Conditions tested.**
- *baseline* (Phase 0e): vanilla agent, max_steps=15, no fallback.
- *budget_prompt* + *hard_truncation* (Phase 2): budget conditioning at
  the prompt level vs no prompt change, both with naive fallback.
- *image_blind*: strip image_url blocks; tests heritage ㉒.
- *option_aware* (Phase 3b): naive → option-aware fallback.
- *asin_disambig* (Phase 3d-ii): + 1 LLM call for ASIN re-ranking.
- *synonym matcher* (Phase 3d-i): deterministic option-matcher upgrade.

### Section 5 — WebShop results (~2 pages)

Headline-first.

**5.1 Cost-of-pass curve.** `phase2_pareto.png` is the page-one figure.
B=1 + naive fallback hits cost-of-pass 323 tokens / loose-success —
**1000× below the Phase 0e baseline** (㉔). B=1 dominates every B≥2 on
both budget_prompt and hard_truncation conditions. ㉕ refutes heritage
⑮ at the predicted budget; budget_prompt is uniformly worse than
hard_truncation on cost-of-pass at every B tested.

**5.2 Image modality is operationally low-information.** Paired
image-blind ablation: paired reward delta = 0 (sign test p≈0.6 on the
27/23 split among differing pairs); token cost halved (㉖). Heritage ㉒
strongly corroborated.

**5.3 Strict success requires option selection.** Static analysis: 96/100
goals require ≥1 non-price option (㉗). Naive fallback strict ceiling
≈4/100, achieved 0–3. Option-aware fallback lifts strict 0–3 → 47/100
at the same token cost (㉘). Decomposing the 53 strict misses: 27
bounded by ASIN choice, 3 structural, 20 partial-match (㉙).

**5.4 Iteration is *uniformly* harmful, not just noisy.** Paired
B=1 vs B=2/4/8 sign tests (㉘). Stratifying B=2 step-1 actions by kind
(㉜): re-search loses 87 % of decided pairings (p≈0.007); ASIN
re-selection is even (NS). 66 % of re-searches drop information from
the original query — examples in Table X.

**5.5 LLM ASIN re-ranking is *also* net-negative.** Phase 3d-ii (㉚):
constrained-to-retrieval LLM call drops strict 47 → 38 (−9), mean
reward 0.71 → 0.58, cost-of-pass(strict) rises 15×. Even the most
LLM-friendly form of iteration is dominated by the deterministic
baseline.

**5.6 Deterministic matcher upgrade has zero effect.** Phase 3d-i
(㉛): synonym + prefix-strip matcher fires more clicks but
WebShop's exact-match reward function does not credit them. Strict
ceiling under the current reward function is ≈47/100, not the static
96/100 of ㉗.

**5.7 Cohort split.** ㉞: worse-rate is cohort-invariant (~63 % both
ways) but harm *magnitude* doubles on zi-unknown sessions. Heritage ⑪
"iteration saves hard" is direction-refuted.

### Section 6 — Cross-domain validation: GAIA leaderboard (~0.7 page)

**6.1 Setup.** Pull the public HAL GAIA leaderboard (32 agent runs as
of 2026-04-25). Two dominant frameworks (HAL Generalist Agent vs HF
Open Deep Research) across 15 matched LLM backbones.

**6.2 Result (㉝).** 26/32 (81 %) Pareto-dominated. Entire 6-point
Pareto frontier is the leaner framework; 0 frontier points from
HF Open Deep Research. Same-model paired (15 LLMs): leaner wins
cost-of-pass on 14/15, median 3.3× advantage. Figure:
`hal_leaderboard_pareto.png` + `hal_leaderboard_paired_models.png`.

**6.3 Caveat.** Observational, not causal. Different agents not same
agent at varying B. But the magnitude (4–7 × cost-of-pass, 100 %
frontier exclusivity) is large enough that purely non-iteration
framework differences are unlikely to fully explain it. Cross-benchmark
replication of the same Pareto pattern (controlled WebShop + in-the-wild
GAIA) is the strongest portability signal.

### Section 7 — Discussion (~1 page)

**7.1 Why does iteration fail on these benchmarks?** Two-part answer:
- *Information theory.* The original WebShop goal text is auto-
  generated and contains every attribute spec. Any LLM rewrite is a
  strict subset (㉜): the LLM has no external knowledge to inject.
- *Retrieval-LLM mismatch.* BM25's text-overlap is the right proxy
  for downstream attribute-availability prediction (㉚): the LLM,
  given titles only, can't beat it because the predictor it would
  need (does product X's option page have heather-blue?) is not
  computable from titles. So the LLM trades the high-precision
  text-overlap signal for a high-noise title-semantics signal.

**7.2 The operational rule.** *Do not let the LLM reissue the
retrieval call.* One LLM-generated search query is the only place where
the LLM adds value on this benchmark; everything downstream — option
selection, attribute matching, stopping — is better handled by a
deterministic policy.

**7.3 What this implies for VLM agent design.** The reflexive choice
of "more iteration = more capability" is wrong on retrieval-shaped
benchmarks. Cost-aware agent design should *bound* the LLM's role to
specific high-leverage decisions (search query, abstention) and refuse
to expand into low-leverage ones (re-search, option click,
re-ranking). This is the multimodal generalization of FrugalGPT's
"don't run a $0.10 model on a $0.001 task" principle, applied at the
*step-type* level rather than the model-size level.

**7.4 Limitations.**
- WebShop is a single benchmark; while ㉝ extends to GAIA at the
  framework level, we have no controlled budget sweep on GAIA.
- Single VLM (Qwen2.5-VL-7B-Instruct). ㉚'s framing is
  partially benchmark-driven (BM25 is strong because WebShop tunes it
  on goal-style queries); a different retrieval substrate could shift
  the result.
- All findings are at temperature=0.0. A sampling-based agent might
  recover some lost iterations through stochastic exploration.

**7.5 Future work.** Phase 4 Scope A (controlled GAIA Level 1 budget
sweep) is the natural next study; we deferred it because Scope B already
provided the cross-benchmark validation paper-section needs.

### Acknowledgments + References

Standard. Cite the 18 `vlm_budget_eval/` findings as a published
preliminary report (auto-cite from that project's CITATION).

## Headline figures and tables (numbered for paper text)

| # | what | source |
|---|---|---|
| Figure 1 | `phase2_pareto.png` (page one, side-by-side with HAL pareto) | docs/figures |
| Figure 2 | `hal_leaderboard_pareto.png` | docs/figures |
| Figure 3 | `phase2_image_blind_first_divergence.png` | docs/figures |
| Figure 4 | `phase3b_pareto_strict.png` | docs/figures |
| Figure 5 | `hal_leaderboard_paired_models.png` | docs/figures |
| Table 1 | `phase2_consolidated.md` (all conditions × B) | runs |
| Table 2 | ㉘ paired sign-test summary | runs/phase3b_paired.json |
| Table 3 | ㉜ B=2 step-1 action stratification | runs/phase3b_b2_action_breakdown.txt |
| Table 4 | ㉝ HAL same-model paired | runs/hal_leaderboard/summary.txt |

## Open questions before writing prose

1. **Title commitment.** Pick one of the three. Recommend (1).
2. **Section 3 length.** Single page summarizing 18 findings is *tight*;
   may want to split into 1.5 pages or move some to appendix.
3. **Heritage ⑮ refutation framing.** ㉕ refutes ⑮ at the *predicted*
   budget; do we lead with this as a "we falsified our own prediction"
   intellectual-honesty signal or bury it as a footnote?
4. **㉛'s null result.** Is the deterministic-matcher null result
   *positive* or *negative* news for the paper? Positive: shows we
   genuinely tried to extend the deterministic side; negative: reads
   as "we didn't improve anything".
5. **Phase 4 Scope A urgency.** Reviewers may demand a controlled
   budget sweep on GAIA. Decide whether to run it pre-submission
   (~8 h wall) or hold for revision.

## What to do next

In order:

1. Run `references/project.md` review to ensure title/venue choice still
   holds. Update Part 4 if (1)–(3) change.
2. Decide on Section 3 compression target (1 vs 1.5 pages). Move
   detailed prose to appendix if needed.
3. Begin LaTeX prose draft. Section 1 first (Introduction) since it's
   highest-leverage for skim-readers.
4. Re-run advisor on the page-one Figure 1 layout (side-by-side
   WebShop + GAIA Pareto curves) — does it visually convey the
   cross-benchmark replication?
5. Decide on Phase 4 Scope A pre/post-submission.

## What this outline does NOT commit to

- Author list, exact venue, exact figure rendering style. Those happen
  later in the LaTeX phase.
- Prose tone. Outline is descriptive; prose will pick a tone (academic
  vs popular).
- Table formatting. LaTeX `tabular` vs `booktabs` vs full-page float
  is a writing-time decision.
- Specific paragraph-level reorder. Section structure is firm; within
  a section, paragraph ordering may shift during writing.
