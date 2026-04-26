# B-as-env-step Methodology Rework — 실행 plan

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` (권장) 또는 `superpowers:executing-plans` 로 본 plan 을 task-by-task 로 실행. Step 들이 checkbox (`- [ ]`) 형식.
>
> **Branch**: `feat/env-step-budget` (이미 checkout 됨). 작업은 main repo 디렉토리 (`/mnt/ddn/prod-runs/thyun.park/src/agent_budget_eval`) 안에서 진행.
>
> **작성 일자**: 2026-04-26.

---

## Goal

기존 framework 의 핵심 가정 ("B = LLM 호출 횟수 + budget 소진 시 결정론적 fallback") 을 폐기하고, **B = env step 수, fallback 폐지** framework 으로 전환. 영향받는 모든 실험 결과·분석·문서·notebook·figure·plan 을 *전부* 삭제하고 새 framework 안에서 처음부터 실험.

## Architecture (새 framework)

- **B (budget)**: 단일 task 안에서 agent 가 사용할 수 있는 *env step 의 최대 횟수*. LLM 호출이든 어떤 형태든 env action 1 회 = budget 1 차감.
- **Fallback 폐지**: B 소진까지 agent 가 buy_now action 을 못 했으면 task 실패 (reward 0). 자동 commit 정책 없음.
- **Invalid action no-op**: model 이 현재 state 에서 불가능한 action 을 요청하면 env state 변하지 않음, 단 *budget 은 1 차감* (action attempt 가 일어남).
- **Forced-commit oracle 폐지**: sufficiency oracle 의 fork-and-commit 메커니즘 자체 제거. 새 framework 에 sufficiency 라는 metric 의 위치는 *Phase G* 에서 결정.
- **Infeasible cell 제외**: B = 1, 2 는 어떤 agent 든 buy_now 도달 불가 (최소 search → click → buy 의 3 step 필요). Sweep grid 에서 제외.

## Tech Stack

- Python 3.11 (uv venv) — main project
- Python 3.9 (별도 venv) — WebShop env, FastAPI bridge `:8765`
- vllm + Qwen2.5-VL-7B-Instruct on GPU 1, OpenAI-compat API `:8001`
- pytest (tests), matplotlib (plots), pandas (analysis), jupyter (notebook)

## 확정된 결정 사항

User 와 합의 (2026-04-26):

1. ✅ Fallback 자체가 없어짐. budget 안에 buy_now 못하면 reward 0.
2. ✅ Invalid action 요청 시 env no-op + budget −1.
3. ✅ Forced commit oracle 폐지.
4. ✅ Infeasible cell (B = 1, 2) sweep grid 에서 제외.
5. ✅ 영향받는 결과·문서·notebook·figure·plan 모두 *삭제*. 잔존 파일이 새 실험에 혼동 주지 않도록.

---

# Phase 구조 한눈에

| Phase | 무엇을 | 의존성 |
|---|---|---|
| **A. Cleanup** | 영향받는 runs/, figures/, insights, designs, notebooks, presentations 모두 삭제 + commit | — |
| **B. Code refactor** | env (no-op), agents (env-step budget), oracle 제거, scripts 정리. 모든 변경에 unit test. | A |
| **C. New baseline + sweep** | Vanilla LLM agent 의 budget sweep (env-step 단위) | B |
| **D. Architecture comparison** | RuleBasedAgent · HybridAgent · HybridOptionAware 3 종 비교 | B |
| **E. Ablations** | image-blind paired · re-search mechanism · cohort | C |
| **F. HAL leaderboard** | 변경 없음 — 분석 결과 보존 | — |
| **G. Docs rebuild** | insights · roadmap · project · paper outline 재작성 | C–F |
| **H. Final verify** | tests, cross-reference, PR 준비 | G |

---

# Phase A — Cleanup

영향받는 모든 *과거 실험 결과·분석·문서·notebook·plan·figure* 를 삭제. 잔존 파일이 새 실험에서 의도치 않게 참조되어 혼동 주는 것을 방지.

**중요한 보존 결정**:
- `runs/phase0e_baseline/`: max_steps=15, no fallback 으로 이미 새 framework 와 *동일*. 보존하되 *re-interpret* 함.
- `runs/hal_leaderboard/`: 외부 데이터, framework-independent. 보존.
- `docs/figures/phase0e_*.png`, `hal_leaderboard_*.png`: 보존.
- `docs/insights/insights*.md`: ㉓–㉞ *전부* 삭제 (user 결정 2026-04-26). 새 framework 하 finding numbering 은 ① 부터 reset. HAL leaderboard 의 분석 결과 (`runs/hal_leaderboard/`, figures) 는 disk 에 보존되되 ㉝ entry 자체는 삭제 — Phase G 에서 새 numbering 으로 reintroduce.
- `references/project*.md`: 보존하되 Part 3 (experiment plan) 만 wholesale 재작성.
- `references/roadmap*.md`: Section 3 (phase roadmap), Section 4 (insight backlog), Section 7 (history) 의 영향받는 부분 정리.
- `docs/experiments/phase4_gaia_design*.md`: 보존 (Scope B 가 ㉝ 이고 framework-independent).

---

### Task A1: 영향받는 `runs/` 디렉토리 삭제

**Files (삭제)**:
- `runs/phase0b_smoke/`
- `runs/phase0d_smoke/`
- `runs/phase1_pilot_baseline/`
- `runs/phase2_budget_prompt/`
- `runs/phase2_consolidated.json`
- `runs/phase2_consolidated.md`
- `runs/phase2_hard_truncation/`
- `runs/phase2_image_blind/`
- `runs/phase2_image_blind_comparison_fallback_b8.json`
- `runs/phase2_image_blind_comparison.json`
- `runs/phase2_image_blind_fallback/`
- `runs/phase2_summary.json`
- `runs/phase2_cohort_summary.json`
- `runs/phase3b_b2_action_breakdown.json`
- `runs/phase3b_b2_action_breakdown.txt`
- `runs/phase3b_iteration_harm_by_cohort.json`
- `runs/phase3b_iteration_harm_by_cohort.txt`
- `runs/phase3b_miss_decomposition.json`
- `runs/phase3b_miss_decomposition_summary.txt`
- `runs/phase3b_option_aware/`
- `runs/phase3b_paired.json`
- `runs/phase3b_summary.json`
- `runs/phase3d_asin_disambig/`
- `runs/phase3d_prompt_inspection/`
- `runs/phase3di_synonym_matcher/`
- `runs/phase3_goal_options.json`
- `runs/phase3_goal_options_summary.txt`
- `runs/phase3_strict_gap.json`

**Files (보존)**:
- `runs/hal_leaderboard/` — 외부 데이터
- `runs/phase0e_baseline/` — 기존 max=15 / no-fallback 데이터 (새 framework 의 B=15 vanilla cell 로 재해석. 단 *re-numbering* 시 Phase 명 변경 가능)

- [ ] **Step 1**: 삭제 명령 실행

```bash
cd /mnt/ddn/prod-runs/thyun.park/src/agent_budget_eval
rm -rf runs/phase0b_smoke runs/phase0d_smoke runs/phase1_pilot_baseline
rm -rf runs/phase2_budget_prompt runs/phase2_hard_truncation runs/phase2_image_blind runs/phase2_image_blind_fallback
rm -f runs/phase2_consolidated.json runs/phase2_consolidated.md runs/phase2_image_blind_comparison*.json
rm -f runs/phase2_summary.json runs/phase2_cohort_summary.json
rm -rf runs/phase3b_option_aware runs/phase3d_asin_disambig runs/phase3d_prompt_inspection runs/phase3di_synonym_matcher
rm -f runs/phase3b_*.json runs/phase3b_*.txt runs/phase3_*.json runs/phase3_*.txt
ls runs/
```

- [ ] **Step 2**: `runs/` 에 남은 항목 확인 — `hal_leaderboard/` 와 `phase0e_baseline/` 만 있어야 함
- [ ] **Step 3**: stage + commit

```bash
git add -A runs/
git commit -m "chore(cleanup): remove phase 1/2/3/3b/3d run artifacts (B-as-env-step rework)"
```

---

### Task A2: 영향받는 `docs/figures/` 삭제

**Files (삭제)**:
- `docs/figures/phase1_*.png` (3 files: sufficiency_hist, wasted_rate_hist, oracle_vs_agent_reward)
- `docs/figures/phase2_*.png` (10 files)
- `docs/figures/phase3b_*.png` (3 files)

**Files (보존)**:
- `docs/figures/phase0e_*.png` (3 files: reward_hist, steps_hist, tokens_vs_reward)
- `docs/figures/hal_leaderboard_*.png` (2 files)

- [ ] **Step 1**: 삭제

```bash
rm -f docs/figures/phase1_*.png docs/figures/phase2_*.png docs/figures/phase3b_*.png
ls docs/figures/
```

- [ ] **Step 2**: 5 개 파일만 남았는지 확인 (3 phase0e + 2 hal_leaderboard)
- [ ] **Step 3**: commit

```bash
git add -A docs/figures/
git commit -m "chore(cleanup): remove phase 1/2/3b figures (B-as-env-step rework)"
```

---

### Task A3: `docs/insights/insights{,_ko}.md` 영향받는 entry 삭제

**Files (수정)**:
- `docs/insights/insights.md`
- `docs/insights/insights_ko.md`

**삭제 entry**: ㉓, ㉔, ㉕, ㉖, ㉗, ㉘, ㉙, ㉚, ㉛, ㉜, ㉝, ㉞ — *전부* 삭제. 본 프로젝트의 새 framework 하 finding numbering 은 **① 부터 reset** (user 결정 2026-04-26). ㉝ (HAL leaderboard) 의 분석 *결과* 는 보존 — Phase G 에서 새 numbering 으로 reintroduce.

**보존**: 파일 상단의 vlm_budget_eval heritage 섹션 (⑤–㉒ 인용) 은 그대로 유지.

- [ ] **Step 1**: 두 파일을 열고 ㉓ ~ ㉞ 의 *모든* finding entry 섹션 삭제. 파일 시작부의 "마지막 업데이트" 라인을 새 framework 시작일 (2026-04-26) 로 갱신.

- [ ] **Step 2**: 두 파일 양쪽 모두 일관되게 처리됐는지 diff 로 확인

```bash
diff <(grep '^### ' docs/insights/insights.md) <(grep '^### ' docs/insights/insights_ko.md)
# 양쪽 모두 ㉓-㉞ entry 가 사라졌는지 확인 (heritage 인용 제외)
```

- [ ] **Step 3**: 파일 상단의 "이 프로젝트의 발견은 ㉓부터 시작" 표현을 다음으로 *교체*:

```markdown
> **2026-04-26 reset**: framework 변경 (B = env step). 이전 finding ㉓–㉞ 는 모두 invalidated. 새 framework 하 finding numbering 은 **① 부터 시작**. (vlm_budget_eval heritage ⑤–㉒ 는 그대로 인용.)
```

- [ ] **Step 3b**: 본 프로젝트의 ① ② ... 와 vlm_budget_eval heritage ⑤–㉒ 의 numbering 충돌 가능성 메모. 본 paper 안에서 "이 프로젝트의 ①" / "vlm_budget_eval 의 ⑤" 같이 source 명시 권장.

- [ ] **Step 4**: commit

```bash
git add docs/insights/
git commit -m "docs(cleanup): remove all findings ㉓-㉞; reset numbering to ① for new framework"
```

---

### Task A4: `docs/experiments/` 의 영향받는 design 문서 삭제

**Files (삭제)**:
- `docs/experiments/phase1_sufficiency_oracle_design.md`
- `docs/experiments/phase1_sufficiency_oracle_design_ko.md`
- `docs/experiments/phase5_paper_outline.md`
- `docs/experiments/phase5_paper_outline_ko.md`

**Files (보존)**:
- `docs/experiments/phase4_gaia_design.md` — Scope B 가 framework-independent
- `docs/experiments/phase4_gaia_design_ko.md`

(Phase 5 paper outline 도 *삭제* — 영향받는 finding 7 개 위에 만들어진 outline 이라 invalidate. Phase G 에서 새 framework 안에서 다시 작성.)

- [ ] **Step 1**: 삭제

```bash
rm -f docs/experiments/phase1_sufficiency_oracle_design*.md
rm -f docs/experiments/phase5_paper_outline*.md
ls docs/experiments/
```

- [ ] **Step 2**: 본 plan 파일 (`2026_04_26_env_step_rework_plan_ko.md`) 와 `phase4_gaia_design{,_ko}.md` 만 남았는지 확인
- [ ] **Step 3**: commit

```bash
git add docs/experiments/
git commit -m "docs(cleanup): remove phase 1 oracle design + phase 5 paper outline (invalidated)"
```

---

### Task A5: `references/project{,_ko}.md` 의 Part 3 (experiment plan) 비우기

**Files (수정)**:
- `references/project.md`
- `references/project_ko.md`

Part 1 (Literature), Part 2 (Gap Analysis), Part 4 (Paper framing) 보존. Part 3 (Concrete Experiment Plan) 의 모든 phase 0–5 detail 을 삭제하고 다음으로 대체:

```markdown
## Part 3 — Concrete Experiment Plan

> **2026-04-26 reset**: 본 섹션은 B-as-env-step rework 로 인해 wholesale 재작성 대기. 새 framework 의 experiment plan 은 `docs/experiments/2026_04_26_env_step_rework_plan_ko.md` 참조. Phase G 에서 본 섹션이 새 plan 의 outcome 에 맞춰 다시 채워짐.
```

Part 2 의 contributions 와 Part 4 의 paper framing 도 약화 필요:

- Part 2 contribution #1 ("cost-of-pass evaluation protocol"): 그대로 유지 (metric definition 자체는 valid)
- Part 2 contribution #2 ("sufficiency-point oracle"): **삭제** (forced-commit 폐지로 인해 invalidate). 대체 contribution 은 Phase G 에서 결정.
- Part 2 contribution #3 ("budget-conditional policy"): **약화** — "fallback architecture" 가 별개 agent 가 됐으니 단순 budget conditioning 의 의미 변경
- Part 4 의 후보 title 3 개: 모두 invalid 한 reading 을 가정. **삭제** + "TBD: Phase G 에서 새 framework 의 결과 보고 결정" 표시.

- [ ] **Step 1**: 두 파일에서 Part 3 wholesale 교체 + Part 2 #2 #3 약화 + Part 4 title 후보 삭제. EN/KO 일관되게.

- [ ] **Step 2**: commit

```bash
git add references/project*.md
git commit -m "docs(cleanup): defer project.md Part 3 + weaken Part 2/4 (B-as-env-step rework)"
```

---

### Task A6: `references/roadmap{,_ko}.md` 정리

**Files (수정)**:
- `references/roadmap.md`
- `references/roadmap_ko.md`

- Section 1 (current state): 모든 phase 1–4B status 를 ❌ "invalidated by 2026-04-26 rework" 로 변경
- Section 2 (heritage predictions to test): 보존하되 "verification under new framework" 로 status 변경
- Section 3 (detailed phase roadmap): 모든 phase 1–5 entry 삭제. 새 phase A–H 구조로 대체 (본 plan 참조)
- Section 4 (insight-mining backlog): 영향받는 entry 모두 삭제
- Section 5 (open questions): 일부 보존 (BM25 dominance 등 framework-independent), 일부 삭제
- Section 6 (next unit of work): "execute `docs/experiments/2026_04_26_env_step_rework_plan_ko.md` Phase A–H sequentially" 로 단순화
- Section 7 (change history): 새 entry 추가 — "2026-04-26: B-as-env-step rework — phases 1/2/3/3b/3d invalidated, started fresh"

- [ ] **Step 1**: 두 파일에 일관되게 적용
- [ ] **Step 2**: commit

```bash
git add references/roadmap*.md
git commit -m "docs(cleanup): roadmap reset for B-as-env-step rework"
```

---

### Task A7: notebook + presentations 삭제

**Files (삭제)**:
- `notebooks/findings_overview.ipynb`
- `notebooks/phase2_3_demo.ipynb`
- `notebooks/build_findings_overview.py`
- `notebooks/build_phase2_3_demo.py`
- `docs/presentations/` (untracked dir, 통째로 삭제)
- `docs/research_summary_ko.md` (현재 framework 의 narrative)

(Notebook 은 Phase G 에서 새 framework 의 finding 위에 새로 작성)

- [ ] **Step 1**: 삭제

```bash
rm -rf notebooks/findings_overview.ipynb notebooks/phase2_3_demo.ipynb
rm -f notebooks/build_findings_overview.py notebooks/build_phase2_3_demo.py
rm -rf docs/presentations/
rm -f docs/research_summary_ko.md
ls notebooks/ docs/
```

- [ ] **Step 2**: commit

```bash
git add -A notebooks/ docs/
git commit -m "chore(cleanup): remove notebooks, presentations, research_summary (invalidated)"
```

---

### Task A8: cleanup 완료 sanity check

- [ ] **Step 1**: 트리 스냅샷 확보

```bash
git status
ls runs/ docs/figures/ docs/insights/ docs/experiments/ notebooks/ references/
```

- [ ] **Step 2**: 다음 항목들이 *지워졌는지* 확인:
  - `runs/`: `hal_leaderboard/`, `phase0e_baseline/` 만 남음
  - `docs/figures/`: 5 파일만 남음
  - `docs/insights/insights*.md`: 모든 ㉓-㉞ entry 삭제됨 (heritage section + reset notice 만 남음)
  - `docs/experiments/`: `phase4_gaia_design*.md`, 본 plan 파일 만 남음
  - `notebooks/`: 비어있음
  - `docs/presentations/`: 사라짐
  - `docs/research_summary_ko.md`: 사라짐
  - `references/project{,_ko}.md` Part 3: defer placeholder
  - `references/roadmap{,_ko}.md`: phase 1–5 status 모두 reset

- [ ] **Step 3**: log 확인

```bash
git log --oneline -10
# Phase A 의 ~7 개 cleanup commit 이 보여야 함
```

---

# Phase B — Code Refactor

영향받는 코드 (agents, env, oracle, scripts) 를 새 framework 에 맞춰 변경. 모든 변경은 TDD: 먼저 테스트 작성 → 실패 확인 → 구현 → 통과 확인 → commit.

**원칙**:
- `oracle.py` 는 *완전 삭제*.
- `agents/*.py` 의 `commit_on_exhaust` 옵션 은 *완전 삭제* (default 도, alternative 도 없음).
- `option_aware.py` 의 `OptionAwareCommitter` 는 *별개 agent* 로 옮기기 위해 옵션 보존하되 fallback 로 호출되지 않게 함. Phase D 에서 `RuleBasedAgent` 또는 `HybridAgent` 의 일부로 통합.
- `env.py` 의 step 함수는 invalid action 도 *no-op* 으로 처리 + budget 차감.
- `agents/*.py` 의 max_steps 인자명을 `env_step_budget` 으로 *명시적 rename*.

---

### Task B1: WebShopEnv 의 invalid action 처리 변경 (no-op + budget tick)

**Files**:
- 수정: `src/agent_budget_eval/env.py` (또는 `env_client.py`)
- 수정: `tests/test_env.py`

**현재 동작**: invalid action (현재 state 에서 clickable 아님 등) 시 어떻게 처리되는지 확인 필요. 현 코드 inspect 해서 결정.

**새 동작**: invalid action 받으면:
- env state 변하지 않음
- step counter 는 1 증가
- step 반환값: `(unchanged_obs, reward=0, done=False, info={"invalid": True})`

- [ ] **Step 1**: `src/agent_budget_eval/env.py` 의 step / reset 함수 read

```bash
sed -n '1,50p' src/agent_budget_eval/env.py
```

- [ ] **Step 2**: `tests/test_env.py` 에 새 테스트 추가

```python
def test_invalid_action_is_noop_but_consumes_step():
    """Model 이 home state 에서 click[B07XYZ] 같은 invalid action 을 요청하면
    state 변하지 않지만 step counter 는 1 증가."""
    env = WebShopEnv(session_idx=0, mode="text")
    obs0 = env.reset()
    obs1, reward, done, info = env.step("click[B07XYZ_NOT_PRESENT]")
    
    assert obs1 == obs0, "invalid action 후 obs 변화 없어야 함"
    assert reward == 0, "invalid action 은 reward 0"
    assert done is False, "invalid action 으로 episode 안 끝남"
    assert info.get("invalid") is True, "invalid 표시"
```

- [ ] **Step 3**: 테스트 실패 확인

```bash
uv run pytest tests/test_env.py::test_invalid_action_is_noop_but_consumes_step -v
# 예상: FAIL (현재 구현이 다를 가능성 높음)
```

- [ ] **Step 4**: `src/agent_budget_eval/env.py` 수정. 핵심 변경:

```python
# step() 안에서 action validation 후
if not self._is_valid_action(action):
    info = self._info_dict()
    info["invalid"] = True
    return self._current_obs, 0.0, False, info
```

- [ ] **Step 5**: 테스트 통과 확인

```bash
uv run pytest tests/test_env.py -v
```

- [ ] **Step 6**: commit

```bash
git add src/agent_budget_eval/env.py tests/test_env.py
git commit -m "feat(env): invalid action becomes no-op (state unchanged, step counted)"
```

---

### Task B2: `oracle.py` + 관련 script 삭제

**Files (삭제)**:
- `src/agent_budget_eval/oracle.py`
- `scripts/run_sufficiency_oracle.py`
- `scripts/analyze_phase1_oracle.py`
- 관련 test 파일이 있다면 삭제

- [ ] **Step 1**: oracle 모듈 / script 가 다른 코드에서 import 되고 있는지 grep

```bash
grep -rn "from.*oracle" src/ scripts/ tests/
grep -rn "import oracle" src/ scripts/ tests/
grep -rn "forced_commit\|sufficiency" src/ scripts/ tests/
```

- [ ] **Step 2**: 발견된 import / 호출 처 모두 제거 (특히 agents/*.py 의 `commit_on_exhaust` argument 가 oracle 의 forced_commit 을 호출했을 가능성 — Task B3-B6 에서 처리)

- [ ] **Step 3**: 파일 삭제

```bash
rm -f src/agent_budget_eval/oracle.py
rm -f scripts/run_sufficiency_oracle.py scripts/analyze_phase1_oracle.py
```

- [ ] **Step 4**: pytest collect 으로 import error 없는지 확인

```bash
uv run pytest --collect-only 2>&1 | tail -5
```

- [ ] **Step 5**: commit

```bash
git add -A
git commit -m "refactor: remove sufficiency oracle module and scripts"
```

---

### Task B3: `VanillaAgent` 의 budget enforcement 변경

**Files**:
- 수정: `src/agent_budget_eval/agents/vanilla.py`
- 수정: `tests/test_vanilla_agent.py`

**현재 동작**: `max_steps` 인자가 LLM call 수와 동치 (1:1 coupling). `commit_on_exhaust=True` 옵션이 forced_commit 호출.

**새 동작**:
- 인자명 변경: `max_steps` → `env_step_budget`
- 1 LLM call = 1 env step (정상 case)
- env step 마다 budget −= 1
- budget == 0 시: episode 종료 (reward = current env reward, 통상 0)
- `commit_on_exhaust` 옵션 *완전 삭제*
- invalid action 받았을 때 (env 가 no-op 반환): retry 안 하고 다음 LLM 호출로 진행. budget 은 이미 차감된 상태.

- [ ] **Step 1**: 현재 `vanilla.py` 의 main loop 와 `tests/test_vanilla_agent.py` 의 기존 케이스 read

```bash
sed -n '1,80p' src/agent_budget_eval/agents/vanilla.py
sed -n '1,60p' tests/test_vanilla_agent.py
```

- [ ] **Step 2**: 새 테스트 추가

```python
def test_vanilla_agent_terminates_at_env_step_budget():
    """env_step_budget 안에 buy_now 못하면 episode 종료, reward 0."""
    env = WebShopEnv(session_idx=0)
    agent = VanillaAgent(model_client=DummyClient(action="search[junk]"),
                        env_step_budget=3)
    result = agent.run(env)
    assert result["env_step_count"] == 3
    assert result["final_reward"] == 0.0
    assert result["terminated_by"] == "budget_exhausted"

def test_vanilla_agent_invalid_action_consumes_budget():
    """Invalid action 도 budget 1 차감."""
    env = WebShopEnv(session_idx=0)
    agent = VanillaAgent(model_client=DummyClient(action="click[NOT_HERE]"),
                        env_step_budget=5)
    result = agent.run(env)
    assert result["env_step_count"] == 5
    assert result["invalid_action_count"] == 5

def test_vanilla_agent_no_commit_on_exhaust_option():
    """`commit_on_exhaust` argument 가 더 이상 존재하지 않음."""
    with pytest.raises(TypeError):
        VanillaAgent(model_client=DummyClient(action="search[x]"),
                     env_step_budget=3, commit_on_exhaust=True)
```

- [ ] **Step 3**: 테스트 실패 확인

```bash
uv run pytest tests/test_vanilla_agent.py -v
```

- [ ] **Step 4**: `vanilla.py` 수정 — 다음 변경 포인트:

```python
class VanillaAgent:
    def __init__(self, model_client, env_step_budget: int, prompt_template=None, ...):
        # commit_on_exhaust 삭제
        self.budget = env_step_budget
        ...
    
    def run(self, env):
        obs = env.reset()
        budget_remaining = self.budget
        history = []
        
        while budget_remaining > 0:
            action_str = self.model_client.decide(obs, history)
            obs_next, reward, done, info = env.step(action_str)
            budget_remaining -= 1
            history.append({"action": action_str, "reward": reward, "info": info})
            obs = obs_next
            if done:
                return self._make_result("done", history, reward, ...)
        
        # budget exhausted
        return self._make_result("budget_exhausted", history, 0.0, ...)
```

- [ ] **Step 5**: 테스트 통과 확인

```bash
uv run pytest tests/test_vanilla_agent.py -v
```

- [ ] **Step 6**: commit

```bash
git add src/agent_budget_eval/agents/vanilla.py tests/test_vanilla_agent.py
git commit -m "refactor(vanilla): env-step budget, no fallback, invalid=consumes-step"
```

---

### Task B4: `BudgetConditionedAgent` 의 budget enforcement 변경

**Files**:
- 수정: `src/agent_budget_eval/agents/budget_conditioned.py`
- 수정: `tests/test_budget_conditioned_agent.py`

VanillaAgent 와 동일 변경. 추가로 prompt 의 "[Remaining: K of N]" 표시도 *env step 단위* 로 변경.

- [ ] **Step 1**: 새 테스트

```python
def test_budget_conditioned_agent_prompt_shows_env_step_budget():
    """Prompt 의 budget 표시가 env step 단위 (LLM call 단위 아님)."""
    env = WebShopEnv(session_idx=0)
    client = RecordingClient(action="search[x]")
    agent = BudgetConditionedAgent(model_client=client, env_step_budget=5)
    agent.run(env)
    first_prompt = client.recorded_prompts[0]
    assert "[Remaining steps: 5 of 5]" in first_prompt or "Remaining: 5" in first_prompt

def test_budget_conditioned_agent_terminates_at_budget():
    # vanilla 와 동일
    ...

def test_budget_conditioned_agent_no_commit_on_exhaust():
    with pytest.raises(TypeError):
        BudgetConditionedAgent(model_client=DummyClient(...),
                               env_step_budget=3, commit_on_exhaust=True)
```

- [ ] **Step 2-6**: vanilla 와 동일 패턴 — 실패 확인 → 구현 → 통과 → commit

```bash
git add src/agent_budget_eval/agents/budget_conditioned.py tests/test_budget_conditioned_agent.py
git commit -m "refactor(budget_conditioned): env-step budget + prompt unit alignment"
```

---

### Task B5: `ImageBlindAgent` 의 budget enforcement 변경

**Files**:
- 수정: `src/agent_budget_eval/agents/image_blind.py`

VanillaAgent 와 동일. `commit_on_exhaust` 옵션 삭제, `env_step_budget` 으로 rename.

- [ ] **Step 1**: 기존 코드 inspect — VanillaAgent 의 subclass 일 가능성 (subclass 면 B3 의 변경이 자동 propagate)
- [ ] **Step 2**: 테스트 (이미 image_blind 전용 테스트 없으면 추가)

```python
def test_image_blind_strips_image_blocks_from_prompt():
    # 기존 test 가 있으면 그대로 통과해야 함 (image strip 자체 변경 없음)
    ...

def test_image_blind_uses_env_step_budget():
    env = WebShopEnv(session_idx=0)
    agent = ImageBlindAgent(model_client=DummyClient(action="search[x]"),
                            env_step_budget=3)
    result = agent.run(env)
    assert result["env_step_count"] == 3
```

- [ ] **Step 3-5**: 변경 후 통과 확인
- [ ] **Step 6**: commit

```bash
git add src/agent_budget_eval/agents/image_blind.py tests/test_image_blind*.py
git commit -m "refactor(image_blind): env-step budget alignment"
```

---

### Task B6: `AsinDisambigAgent` 의 위치 결정

**Files**:
- 검토: `src/agent_budget_eval/agents/asin_disambig.py`

이 agent 는 *추가 LLM 호출* 을 한 번 더 하는 variant. 새 framework 에서 의미:
- 같은 env step budget 안에서 LLM 호출 빈도가 더 높음 (한 step 안에 외부 evaluation LLM call)
- *별개 agent* 로 보존하되 새 framework 안에서 fairly 비교

→ 결정: **삭제**. ㉚ negative 결과의 경우 새 framework 안에서 *Phase E* 의 ablation 으로 다시 정의하는 것이 맞음. 지금 단순 보존하면 framework 충돌.

- [ ] **Step 1**: 삭제

```bash
rm -f src/agent_budget_eval/agents/asin_disambig.py
rm -f scripts/run_phase3d_asin_disambig.py scripts/inspect_3dii_lost_strict_prompts.py
```

- [ ] **Step 2**: import 처 정리

```bash
grep -rn "asin_disambig\|AsinDisambigAgent" src/ scripts/ tests/
# 발견된 곳 모두 정리 (대부분 이미 Phase A 에서 삭제됐을 것)
```

- [ ] **Step 3**: agents/__init__.py 에서 export 제거 (있다면)
- [ ] **Step 4**: commit

```bash
git add -A
git commit -m "refactor: remove asin_disambig agent (re-introduce later if needed)"
```

---

### Task B7: `option_aware.py` (`OptionAwareCommitter`) 의 위치 결정

**Files**:
- 보존하되 변경: `src/agent_budget_eval/option_aware.py`
- 새로: `src/agent_budget_eval/agents/rule_based.py` (Phase D 에서 사용)
- 새로: `src/agent_budget_eval/agents/hybrid.py` (Phase D 에서 사용)
- 검토: `tests/test_option_aware.py`

`OptionAwareCommitter` 자체는 useful primitive (goal text → option specs 추출, product page → matching click). 이걸 별개 agent 의 component 로 노출. fallback 으로 호출되지 않게.

- [ ] **Step 1**: `option_aware.py` 의 외부 callsite 정리

```bash
grep -rn "OptionAwareCommitter\|option_aware" src/ scripts/ tests/
```

- [ ] **Step 2**: 모든 fallback 관련 callsite 제거. `OptionAwareCommitter` class 자체는 method API (`extract_specs`, `match_and_click`) 로 보존.
- [ ] **Step 3**: 기존 `tests/test_option_aware.py` 가 fallback context 의 테스트라면 단위 테스트 (spec 추출, option match) 만 남기고 나머지 삭제.
- [ ] **Step 4**: commit

```bash
git add src/agent_budget_eval/option_aware.py tests/test_option_aware.py
git commit -m "refactor(option_aware): keep as primitive, remove fallback usage"
```

(Phase D 에서 RuleBasedAgent / HybridAgent 가 이걸 import 해서 자기 main loop 안에서 사용)

---

### Task B8: scripts 정리 — 영향받는 driver 삭제 + 새 driver placeholder

**Files (삭제)**:
- `scripts/run_phase2_addendum.sh`
- `scripts/run_phase2_all.sh`
- `scripts/run_phase2_finalize.sh`
- `scripts/run_phase2_recovery.sh`
- `scripts/run_phase2_sweep.py`
- `scripts/run_phase3b.py`
- `scripts/run_phase3b_sweep.sh`
- `scripts/run_phase3d_asin_disambig.py`
- `scripts/run_image_blind_ablation.py`
- `scripts/analyze_phase2.py`
- `scripts/analyze_phase2_cohorts.py`
- `scripts/analyze_phase3b.py`
- `scripts/analyze_phase3b_paired.py`
- `scripts/analyze_b2_action_breakdown.py`
- `scripts/analyze_iteration_harm_by_cohort.py`
- `scripts/analyze_image_blind.py`
- `scripts/analyze_strict_gap.py`
- `scripts/decompose_strict_misses.py`
- `scripts/inspect_3dii_lost_strict_prompts.py`
- `scripts/phase2_consolidate.py`
- `scripts/plot_b2_action_breakdown.py`
- `scripts/quick_summary.py`

**Files (보존)**:
- `scripts/setup_webshop.sh`
- `scripts/start_vllm.sh`, `stop_vllm.sh`
- `scripts/start_webshop_server.sh`, `webshop_server.py`, `webshop_requirements.txt`
- `scripts/run_vanilla_smoke.py`, `run_scripted_smoke.py` (smoke test 용, 새 budget API 로 *update* 필요 — 이번 task 에서 변경)
- `scripts/run_vanilla_baseline.py` (보존하되 새 budget 인자로 *rename + update*)
- `scripts/analyze_phase0e.py` (보존하되 새 framework 에 맞게 update — phase 명 새 numbering 으로)
- `scripts/analyze_hal_leaderboard.py`
- `scripts/analyze_goal_options.py` (Phase G 에서 새 framework 안의 정적 분석으로 재사용)

- [ ] **Step 1**: 삭제

```bash
cd /mnt/ddn/prod-runs/thyun.park/src/agent_budget_eval
rm -f scripts/run_phase2_*.sh scripts/run_phase2_sweep.py scripts/run_phase3b*.py scripts/run_phase3b_sweep.sh
rm -f scripts/run_phase3d_asin_disambig.py scripts/run_image_blind_ablation.py
rm -f scripts/analyze_phase2*.py scripts/analyze_phase3b*.py scripts/analyze_b2_action_breakdown.py
rm -f scripts/analyze_iteration_harm_by_cohort.py scripts/analyze_image_blind.py scripts/analyze_strict_gap.py
rm -f scripts/decompose_strict_misses.py scripts/inspect_3dii_lost_strict_prompts.py
rm -f scripts/phase2_consolidate.py scripts/plot_b2_action_breakdown.py scripts/quick_summary.py
```

- [ ] **Step 2**: smoke test scripts 새 API 로 update

```python
# scripts/run_vanilla_smoke.py
# Old: agent = VanillaAgent(client, max_steps=5, commit_on_exhaust=True)
# New: agent = VanillaAgent(client, env_step_budget=5)
```

- [ ] **Step 3**: `run_vanilla_baseline.py` 새 API + phase 명 (`runs/baseline_<UTC>/` 같이 phase 번호 중립)

- [ ] **Step 4**: smoke test 실행으로 sanity check

```bash
CUDA_VISIBLE_DEVICES=1 uv run python scripts/run_vanilla_smoke.py --n-tasks 2
```

- [ ] **Step 5**: commit

```bash
git add scripts/
git commit -m "chore(scripts): remove phase 2/3/3b/3d scripts, update smoke + baseline to env-step budget API"
```

---

### Task B9: 테스트 suite 전체 통과 확인

- [ ] **Step 1**: 전체 pytest 실행

```bash
uv run pytest tests/ -v
```

- [ ] **Step 2**: 실패한 테스트 모두 수정 또는 삭제 (영향받는 fallback 관련 테스트 케이스 삭제)
- [ ] **Step 3**: collect-only 로 import error 없는지 최종 확인

```bash
uv run pytest --collect-only 2>&1 | tail -5
```

- [ ] **Step 4**: commit (필요시)

```bash
git add tests/
git commit -m "test: clean up obsolete fallback tests, all suite green"
```

---

# Phase C — 새 baseline + Vanilla budget sweep

새 framework 의 첫 실험. *vanilla LLM agent* (LLM 이 매 env step 의 action 결정) 를 budget B 별로 sweep.

**B grid**: `{3, 4, 6, 8, 10, 15}`. (B = 1, 2 는 infeasible 로 제외; B ≥ 16 은 Phase 0e 에서 max_steps=15 의 데이터로 충분)

**Conditions**:
- `vanilla`: vanilla LLM agent
- `budget_prompt`: prompt 에 budget 명시 (env step 단위)
- `image_blind`: image input 제거 vanilla

**Sample size**: 각 cell 에 n=100 sessions (session 0–99, 결정론적, 비교가능).

**Reproducibility**: `temperature=0.0`, fixed session order, shared vllm 서버.

---

### Task C1: B grid feasibility smoke (n=5)

목적: B = 3 (최소 가능 budget) 에서 vanilla agent 가 *어느 정도* 의 success rate 보이는지 확인. infeasibility 미리 catch.

- [ ] **Step 1**: smoke run 

```bash
CUDA_VISIBLE_DEVICES=1 uv run python scripts/run_vanilla_smoke.py \
    --n-tasks 5 --env-step-budget 3 --out runs/smoke_b3
cat runs/smoke_b3/summary.json
```

- [ ] **Step 2**: success / failure rate, 평균 토큰 확인. B=3 이 어느 정도라도 success 하면 grid 유지. 0 이면 grid 의 최저값을 4 로 조정.

- [ ] **Step 3**: 결과 한 줄 메모 (추후 design doc 의 input)

---

### Task C2: 새 baseline (B=15) 실행 — Phase 0e 의 새 framework 안 재해석

기존 `runs/phase0e_baseline/20260425T141316Z/` 가 이미 max_steps=15, no fallback 데이터. 새 framework 의 B=15 vanilla cell 으로 재해석. 단 *re-validation* 위해 새 코드 (Task B3 이후) 로 한 번 다시 실행.

- [ ] **Step 1**: 신규 실행

```bash
CUDA_VISIBLE_DEVICES=1 uv run python scripts/run_vanilla_baseline.py \
    --n-tasks 100 --env-step-budget 15 --out runs/vanilla_b15
```

- [ ] **Step 2**: `runs/vanilla_b15/<UTC>/` 결과 vs `runs/phase0e_baseline/20260425T141316Z/` 의 stat 비교 (mean reward, success rate, mean tokens). 기대: 거의 동일 (코드 path 동일).
- [ ] **Step 3**: 차이가 크면 (>5% ) Task B3-B5 의 회귀 의심, 디버그.
- [ ] **Step 4**: commit

```bash
git add runs/vanilla_b15/
git commit -m "exp: vanilla B=15 re-baseline (replicates Phase 0e under new framework)"
```

---

### Task C3: Vanilla budget sweep

- [ ] **Step 1**: 새 sweep driver `scripts/run_budget_sweep.py` 작성 (`run_phase2_sweep.py` 의 영향받는 부분 정리해 다시 만들기)

Spec:
- 인자: `--condition {vanilla, budget_prompt, image_blind}`, `--budget B`, `--n-tasks N`, `--out OUT_DIR`
- 동작: condition 에 맞는 agent class instance 생성 → n=N sessions 실행 → trajectories.jsonl + summary.json 저장
- vllm 의 health check + auto-restart (기존 `run_phase2_sweep.py` 에서 재활용)

- [ ] **Step 2**: orchestration shell `scripts/run_budget_sweep.sh`

```bash
#!/bin/bash
set -e
for B in 3 4 6 8 10 15; do
    for COND in vanilla budget_prompt image_blind; do
        echo "=== ${COND} B=${B} ==="
        CUDA_VISIBLE_DEVICES=1 uv run python scripts/run_budget_sweep.py \
            --condition "${COND}" --budget "${B}" --n-tasks 100 \
            --out "runs/sweep_${COND}/b${B}"
    done
done
```

- [ ] **Step 3**: dry-run (n=2) 으로 sanity

```bash
CUDA_VISIBLE_DEVICES=1 uv run python scripts/run_budget_sweep.py \
    --condition vanilla --budget 4 --n-tasks 2 --out runs/sweep_dryrun
```

- [ ] **Step 4**: 본 sweep 실행 (~ 90 분 wall clock 예상)

```bash
bash scripts/run_budget_sweep.sh 2>&1 | tee runs/sweep_log.txt
```

- [ ] **Step 5**: commit

```bash
git add runs/sweep_*/
git commit -m "exp: vanilla/budget_prompt/image_blind sweep (B in {3,4,6,8,10,15} x n=100)"
```

---

### Task C4: Sweep 결과 분석 + Pareto curve

**Files**:
- 새로: `scripts/analyze_budget_sweep.py`

Spec:
- 모든 sweep cell 의 trajectories 읽음
- per-cell stat: mean tokens, success rate (loose / medium / strict), mean env steps
- cost-of-pass 계산 + Pareto 산출
- figure 출력: `docs/figures/budget_sweep_pareto.png`, `_tokens_vs_budget.png`, `_success_vs_budget.png`

- [ ] **Step 1**: 분석 스크립트 작성 + 단위 테스트
- [ ] **Step 2**: 실행

```bash
uv run python scripts/analyze_budget_sweep.py --runs-dir runs/sweep_*/ \
    --out docs/figures/
```

- [ ] **Step 3**: figure 시각 확인 — Pareto 가 monotonic 또는 어떤 모양인지 sanity check
- [ ] **Step 4**: commit

```bash
git add scripts/analyze_budget_sweep.py docs/figures/budget_sweep_*.png
git commit -m "analysis: budget sweep Pareto + per-cell stats"
```

---

### Task C5: Paired sign-test (vanilla vs budget_prompt; image_blind vs vanilla)

**Files**:
- 새로: `scripts/analyze_paired_comparisons.py`

각 (B, B') paired 비교:
- vanilla vs budget_prompt at same B → "prompt-level conditioning" 의 효과
- image_blind vs vanilla at same B → image modality 의 reward 기여

Output: paired sign-test p-values + figure (`docs/figures/paired_*.png`)

- [ ] **Step 1-4**: analyze 스크립트, 실행, figure 검증, commit

```bash
git add scripts/analyze_paired_comparisons.py docs/figures/paired_*.png
git commit -m "analysis: paired sign-tests for prompt-conditioning and image-blind"
```

---

# Phase D — Architecture comparison

새 framework 안에서 *agent architecture* 의 차이를 honest 하게 비교. vanilla LLM-driven 외에 hybrid (LLM + rule) architecture 들도 측정.

**Conditions**:
- **RuleBasedAgent**: 0 LLM 호출. goal text → rule 기반 query → search → first ASIN → buy_now. ~3 env steps. 이게 baseline floor.
- **HybridAgent**: LLM 1 회 호출 (search query 생성), 나머지는 rule. ~3 env steps.
- **HybridOptionAwareAgent**: HybridAgent + `OptionAwareCommitter` (option click + buy_now). ~4-6 env steps.
- **VanillaB=15** (Phase C2 의 결과 재활용)

같은 budget (예: B=15, 충분히 큰 값) 에서 4 개 architecture 의 cost-of-pass 비교.

---

### Task D1: `RuleBasedAgent` 구현

**Files**:
- 새로: `src/agent_budget_eval/agents/rule_based.py`
- 새로: `tests/test_rule_based_agent.py`

```python
class RuleBasedAgent:
    """0 LLM 호출. goal text 에서 rule 기반 query 추출 → search → first ASIN → buy_now."""
    def __init__(self, env_step_budget: int = 15):
        self.budget = env_step_budget
    
    def run(self, env):
        obs = env.reset()
        budget_remaining = self.budget
        history = []
        # rule-based loop:
        # 1. extract_query_from_goal(goal_text)
        # 2. search(query)
        # 3. click first ASIN
        # 4. buy_now
        ...
```

- [ ] **Step 1-5**: TDD 사이클 + commit

```bash
git add src/agent_budget_eval/agents/rule_based.py tests/test_rule_based_agent.py
git commit -m "feat: RuleBasedAgent (0 LLM calls, rule-only baseline)"
```

---

### Task D2: `HybridAgent` 구현

LLM 1 회 호출 (search query 만), 나머지는 rule.

**Files**:
- 새로: `src/agent_budget_eval/agents/hybrid.py`
- 새로: `tests/test_hybrid_agent.py`

- [ ] **Step 1-5**: TDD 사이클 + commit

```bash
git add src/agent_budget_eval/agents/hybrid.py tests/test_hybrid_agent.py
git commit -m "feat: HybridAgent (1 LLM call for query, rule for navigation)"
```

---

### Task D3: `HybridOptionAwareAgent` 구현

HybridAgent + `OptionAwareCommitter` 통합.

**Files**:
- 새로: `src/agent_budget_eval/agents/hybrid_option_aware.py`
- 새로: `tests/test_hybrid_option_aware_agent.py`

- [ ] **Step 1-5**: TDD 사이클 + commit

```bash
git add src/agent_budget_eval/agents/hybrid_option_aware.py tests/
git commit -m "feat: HybridOptionAwareAgent (hybrid + deterministic option matching)"
```

---

### Task D4: 4-architecture comparison run

**Files**:
- 새로: `scripts/run_architecture_comparison.py`
- 새로: `scripts/run_architecture_comparison.sh`

- [ ] **Step 1**: driver 작성

각 architecture × 100 sessions × budget=15 실행

- [ ] **Step 2**: 실행

```bash
bash scripts/run_architecture_comparison.sh
```

- [ ] **Step 3**: commit

```bash
git add runs/arch_comparison/
git commit -m "exp: 4-architecture comparison (rule, hybrid, hybrid_oa, vanilla) at B=15"
```

---

### Task D5: Architecture cost-of-pass + Pareto 분석

**Files**:
- 새로: `scripts/analyze_architecture_comparison.py`

- [ ] **Step 1**: 분석 + figure (`docs/figures/architecture_comparison.png`)
- [ ] **Step 2**: paired sign-test (rule vs hybrid; hybrid vs hybrid_oa; hybrid_oa vs vanilla)
- [ ] **Step 3**: commit

```bash
git add scripts/analyze_architecture_comparison.py docs/figures/architecture_*.png
git commit -m "analysis: architecture cost-of-pass + paired sign-tests"
```

---

# Phase E — Ablations

(Phase C 의 vanilla sweep 결과 보고 어느 ablation 이 의미 있는지 결정)

### Task E1: Image-blind paired comparison 재실행

이미 Phase C3 에서 vanilla 와 image_blind 둘 다 같은 B grid 위에서 실행. 그래서 paired comparison 은 Phase C5 에서 이미 처리.

추가 분석:
- image-blind 의 token 절감 비율 확인 (~50% 예상)
- mean tokens / cost-of-pass 비교 figure (`docs/figures/image_blind_cost_comparison.png`)

- [ ] **Step 1**: analyze 스크립트 확장
- [ ] **Step 2**: figure 산출
- [ ] **Step 3**: commit

---

### Task E2: Re-search mechanism 분석 (㉜ 의 새 framework 버전)

새 framework 안에서 "추가 LLM step 이 어떤 action 을 선택하는가" 를 어떻게 정의할지 결정 필요. Phase C 결과 보고 결정 — 가능한 접근:

- Vanilla B=k 와 B=k+1 의 paired session 비교. step k+1 의 action 을 종류로 stratify (re-search vs click vs option vs buy).

**Files**:
- 새로: `scripts/analyze_step_action_breakdown.py`

- [ ] **Step 1-3**: 구현, 실행, commit

(Phase C5 의 결과 본 후 detail 결정)

---

### Task E3: Cohort split 재정의

기존 sufficiency-based cohort (zi-known/unknown) 가 forced_commit 의존이라 무효. 새 cohort 정의 필요:

- **Goal complexity**: option spec count (㉗ static analysis 의 spec 수). 0–1 개 = easy, 2+ 개 = hard.
- **Vanilla B=15 success / failure**: vanilla 가 B=15 에서 success 한 task vs 실패 task. (post-hoc cohort)

새 cohort 위에서 "iteration 이 어떤 cohort 에 더 도움/해 되나" 측정.

**Files**:
- 새로: `scripts/analyze_cohort_iteration_effect.py`

- [ ] **Step 1-3**: 구현, 실행, commit

---

# Phase F — HAL leaderboard (변경 없음)

기존 분석 보존. 필요시 figure 한 번 더 regenerate (코드는 stable).

### Task F1: HAL leaderboard 분석 sanity check

- [ ] **Step 1**: 기존 figure 가 보존되어 있고 readable 한지 확인
- [ ] **Step 2**: 필요시 `scripts/analyze_hal_leaderboard.py` 한 번 더 실행해 동일 결과 나오는지 확인
- [ ] **Step 3**: 새 framework 의 docs 에서 HAL leaderboard 분석이 새 numbering (예: ④) 으로 valid 하게 인용되는지 cross-reference 확인

(commit 없을 가능성 — 이미 보존된 자료)

---

# Phase G — Docs rebuild

Phase C–F 의 결과 위에서 doc 재작성.

### Task G1: 새 finding entry 작성 (insights{,_ko}.md)

새 framework 의 finding numbering: **① 부터 시작** (user 결정).

**Files (수정)**:
- `docs/insights/insights.md`
- `docs/insights/insights_ko.md`

각 finding 은 다음 구조:
- title
- setup
- 수치 (table)
- 그림 (path)
- 해석
- caveat
- 데이터 위치

새 finding 후보 (Phase C-E 결과 반영):
- ①: "Vanilla LLM-driven agent 의 budget B sweep 결과" (Pareto 모양 보고)
- ②: "image-blind paired ablation 결과" (paired Δreward, token 절감)
- ③: "RuleBased / Hybrid / HybridOptionAware / Vanilla 4-architecture cost-of-pass 비교"
- ④: HAL leaderboard cross-domain validation (이전 ㉝ 의 분석 결과 reintroduce)
- ⑤+: 추가 finding (Phase E 결과 보고 결정)

- [ ] **Step 1**: EN/KO 두 파일 모두 동일하게 새 entry 추가
- [ ] **Step 2**: 두 파일 일관성 diff 검증
- [ ] **Step 3**: commit

```bash
git add docs/insights/
git commit -m "docs(insights): add findings ①+ from new framework (B-as-env-step)"
```

---

### Task G2: roadmap update

**Files (수정)**:
- `references/roadmap.md`
- `references/roadmap_ko.md`

- Section 1 (current state): Phase A–H 의 status 업데이트
- Section 3: 새 phase 구조 명시
- Section 4 (insight backlog): 새 finding 으로 채움
- Section 6 (next): 다음 unit 명시
- Section 7 (history): 본 rework 의 일자별 entry

- [ ] **Step 1-3**: EN/KO 일관 업데이트, commit

```bash
git add references/roadmap*.md
git commit -m "docs(roadmap): update with B-as-env-step rework progress"
```

---

### Task G3: project.md 의 contribution 정직하게 reframe

**Files (수정)**:
- `references/project.md`
- `references/project_ko.md`

Part 2 (Gap Analysis) 의 contributions:

- C1 (cost-of-pass evaluation): 그대로 유지 — metric 자체는 valid. Multi-step + multi-modal 일반화 보존.
- C2 (sufficiency-point oracle): **삭제**. 대체:
  > "**Architecture-aware comparison**: vanilla LLM-driven vs hybrid (LLM + rule) 의 cost-of-pass 비교 protocol. Standard agent loop 의 1:1 LLM-call ↔ env-action coupling 을 그대로 유지하되, agent architecture 의 차이를 *cost-of-pass Pareto curve* 위에 plot."
- C3 (budget-conditional policy): **약화**. 새 framework 안에서 budget conditioning 은 prompt level 만 (not architecture level).
- C4 (cross-benchmark replication): 보존 — HAL leaderboard 는 framework-independent.

Part 3 (experiment plan): Phase G 시점에 이르면 새 framework 결과 다 있으니, Part 3 를 새 plan 의 outcome 에 맞춰 *완전 재작성*.

Part 4 (paper framing): 새 title 후보 결정 (Phase C-E 결과 보고). 가능한 framing:
- "Cost-of-pass for VLM agents: a Pareto evaluation of architecture choices on WebShop"
- "When iteration helps and when it doesn't: Pareto curves for VLM web agents"

- [ ] **Step 1**: EN/KO 일관 업데이트
- [ ] **Step 2**: commit

```bash
git add references/project*.md
git commit -m "docs(project): reframe contributions for B-as-env-step framework"
```

---

### Task G4: 새 paper outline 작성

**Files (새로)**:
- `docs/experiments/paper_outline.md`
- `docs/experiments/paper_outline_ko.md`

(이전 phase5_paper_outline 은 invalidate 되어 Phase A 에서 삭제. 새 outline 으로 다시 시작)

Section 구조 (~9-10 페이지 EMNLP):
1. Introduction (1pg) — Problem · Contribution · Headline figures (Pareto + architecture comparison)
2. Related Work (1pg) — Cost-aware VLM agents, Web/GUI benchmarks, Heritage
3. Motivation (1pg) — Heritage 18 finding (⑤–㉒)
4. Method (1.5pg) — Testbed, cost-of-pass, conditions (no fallback in def!)
5. WebShop Results (2pg) — Vanilla budget sweep, image-blind, architecture comparison, mechanism, cohort
6. Cross-domain validation (0.7pg) — HAL leaderboard
7. Discussion (1pg) — Why architecture matters more than budget; limitations

핵심 변경 vs 이전 outline:
- "B=1 frontier" 같은 표현 *전부 제거*
- "Iteration is noise" 표현 *약화* — "1:1 coupled iteration is noise" 또는 "LLM-driven control flow is dominated by hybrid in retrieval-shaped envs"
- Method 의 forced_commit fallback 섹션 *전부 삭제*
- Architecture comparison 이 main result 의 일부

- [ ] **Step 1-3**: outline 작성 (EN/KO), commit

```bash
git add docs/experiments/paper_outline*.md
git commit -m "docs(paper): new outline for B-as-env-step framework"
```

---

### Task G5: 입문자용 한글 가이드 다시 작성 (선택)

**Files (새로)**:
- `docs/research_summary_ko.md`

Phase A 에서 삭제됐던 입문자용 한글 가이드를 새 framework 위에서 다시 작성. Optional — 필요시.

- [ ] **Step 1-2**: 작성, commit

---

### Task G6: 새 notebook 작성 (`findings_overview.ipynb`)

**Files (새로)**:
- `notebooks/findings_overview.ipynb`
- `notebooks/build_findings_overview.py`

새 framework 의 finding 들을 cell-by-cell walkthrough.

- [ ] **Step 1**: build script 작성
- [ ] **Step 2**: notebook 생성 + 실행
- [ ] **Step 3**: commit

```bash
git add notebooks/
git commit -m "docs(notebook): findings_overview rebuilt for new framework"
```

---

# Phase H — Final verification + handoff

### Task H1: 전체 test suite + integration sanity

- [ ] **Step 1**: 

```bash
uv run pytest tests/ -v
```

- [ ] **Step 2**: 새 baseline + sweep 결과 sanity (cost-of-pass 가 Phase C 의 발견과 일치하나)
- [ ] **Step 3**: figure 모두 readable 한가

---

### Task H2: 문서 cross-reference 검증

- [ ] **Step 1**: 

```bash
# 모든 .md 안에서 invalidated finding 번호 (㉓-㉞) 가 더 이상 인용되지 않는지 grep
grep -rn "㉓\|㉔\|㉕\|㉖\|㉗\|㉘\|㉙\|㉚\|㉛\|㉜\|㉝\|㉞" docs/ references/
# 결과는 비어 있어야 함 (⑤-㉒ heritage 만 보존)

grep -rn "fallback\|forced_commit\|commit_on_exhaust" docs/ references/ src/ scripts/
# fallback / forced_commit / commit_on_exhaust 잔존 없어야 함
```

- [ ] **Step 2**: 발견되면 정리 + commit

---

### Task H3: README + CLAUDE.md update

- [ ] **Step 1**: `README.md` 의 quick-start 섹션을 새 framework 의 entry point 로 업데이트
- [ ] **Step 2**: `CLAUDE.md` 의 phase 표를 새 framework 명시
- [ ] **Step 3**: commit

```bash
git add README.md CLAUDE.md
git commit -m "docs: update README + CLAUDE.md for B-as-env-step framework"
```

---

### Task H4: branch 정리 + (optional) merge 준비

- [ ] **Step 1**: `git log --oneline main..feat/env-step-budget` 으로 commit 목록 확인
- [ ] **Step 2**: User 와 merge 전략 협의 (squash vs rebase vs straight merge)
- [ ] **Step 3**: User 가 OK 하면 main 으로 merge

---

# Self-review checklist

본 plan 을 user 의 spec 에 비추어 자기 검토:

- [x] **확정 사항 1 (fallback 폐지)**: Phase B (Task B3-B7) 가 모든 agent 에서 `commit_on_exhaust` 옵션 삭제. Task B2 가 `oracle.py` 와 forced_commit 모듈 전체 삭제.
- [x] **확정 사항 2 (forced_commit 폐지)**: Task B2 + B7 이 oracle 과 option_aware fallback usage 삭제.
- [x] **확정 사항 3 (infeasible cell 제외)**: Phase C 의 B grid `{3, 4, 6, 8, 10, 15}` 가 B=1, 2 제외.
- [x] **확정 사항 4 (invalid action no-op)**: Task B1 이 env step 함수 변경.
- [x] **확정 사항 5 (영향받는 결과·문서 wholesale 삭제)**: Phase A 의 8 task 가 runs/, figures/, insights, designs, project Part 3, roadmap, notebooks, presentations 모두 정리.
- [x] **잔존 파일이 새 실험에 혼동 주는 것 방지**: Task H2 의 grep 검증으로 ㉓-㉜, ㉞ 의 잔존 인용 0 보장. fallback / forced_commit / commit_on_exhaust 잔존 0 보장.
- [x] **계획 placeholder 없음**: 모든 Phase 가 구체적 file path, command, test code 포함.
- [x] **의존성 명시**: Phase 표에 의존성 column.
- [x] **TDD 적용**: Phase B 의 모든 Task 가 test-first 사이클.
- [x] **Frequent commit**: 각 task 끝에 commit.

---

# Time estimate (대략)

| Phase | wall clock |
|---|---|
| A. Cleanup | 1–2 시간 |
| B. Code refactor | 4–8 시간 (TDD 포함) |
| C. New baseline + sweep | 2–3 시간 (sweep run ~90 분 + 분석) |
| D. Architecture comparison | 2 시간 (run 30 분 + 분석) |
| E. Ablations | 2 시간 |
| F. HAL leaderboard | 30 분 (sanity) |
| G. Docs rebuild | 4–6 시간 |
| H. Final verify | 1–2 시간 |
| **Total** | **17–25 시간 (=2–3 일)** |

---

# Open questions (실행 전 user confirmation 권장)

다음 결정들은 *실행 시작 전* user 와 확인하면 헷갈림 줄어듦. 답이 명확하면 그대로 진행, 불명확하면 brainstorming 필요:

1. **`runs/phase0e_baseline/20260425T141316Z/` 보존 여부**: 코드 재실행 후 결과가 거의 동일하면 그냥 *재해석* 으로 보존. 차이가 5% 넘으면 폐기 + 재실행. → **Task C2 에서 결정**.

2. ✅ **새 finding numbering**: user 결정 (2026-04-26) — **① 부터 reset**. ㉓-㉞ 모두 삭제, HAL 분석 결과는 새 numbering 으로 reintroduce.

3. ✅ **㉗ static option-prevalence 와 ㉙ miss decomposition**: user 결정 — *둘 다 삭제*.

4. **Paper title commitment**: Phase G 의 새 outline 에서 결정 — 본 plan 은 두 후보 제시.

5. **Multi-VLM extension**: 본 plan 은 Qwen 단일 모델 유지. Phase 4A (multi-VLM) 는 future work. 

---

*Plan 끝.*
