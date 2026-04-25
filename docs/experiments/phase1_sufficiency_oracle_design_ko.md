# Phase 1 — Sufficiency-point oracle: 설계 노트

> Draft 2026-04-25, Phase 0e baseline 실행 중에 작성.
> 최종 설계는 Phase 0e 수치가 나온 후 확정.

## 측정 대상

각 Phase 0e baseline trajectory의 `wasted_iteration_rate` — 에이전트가 **이미** 충분한 정보로 답을 commit할 수 있었던 step 이후의 step 비율. Heritage finding ⑧ ("the model fails to recognize 'I already know'")를 multi-step 에이전트 루프에서 operationalize한 것이고, Phase 2에서의 cost-of-pass headline (Pareto)의 분모를 제공한다.

## 정의

vanilla agent가 goal `g`로 생성한 baseline trajectory `T = [a_0, a_1, …, a_{n-1}]`, 최종 reward `r_n`에 대해:

- `sufficiency_point(T) := min { k ∈ [0, n] : forced_commit(state_after(T[:k+1])) reward ≥ θ }`
- `wasted_iteration_rate(T) := max(0, n − sufficiency_point) / n`
- 그런 `k`가 없으면 (forced commit이 한 번도 성공하지 않음) trajectory를 `not_sufficient`로 분류, rate에서 제외.

`θ`는 `analyze_phase0e.py`의 success threshold (`{0.0+, 0.5+, 1.0}`)와 일치 — 여러 strictness level에서 rate 보고.

## "Forced commit" — 오라클이 실제로 하는 일

오라클은 trajectory의 *나머지*를 에이전트로 진행하되, 가능한 빨리 종료시키는 고정된 near-greedy policy로 진행. state `s`의 페이지 종류에 따라 다름:

| 페이지 상태 | Forced-commit sequence |
|---|---|
| **Home** (search bar) | search(goal에서 keyword 추출) → 첫 ASIN click → buy now click |
| **Search results** (no search bar, ASIN clickables) | 첫 ASIN click → buy now click |
| **Product page** (buy now visible) | buy now click |
| **Product page with options** | buy now click (option 선택 안 함 — default reward 측정) |
| **Done** | (no-op, 이미 종료) |

여기 두 가지 설계 결정이 들어 있음:

1. **Forced commit 동안 옵션 선택 안 함.** 핵심 선택. `sufficiency_point(T)`가 "state s에서 가장 싼 commit이 reward ≥ θ를 내는가"를 의미하길 원함. 오라클이 옵션을 선택하면 live agent가 안 한 추가 작업을 하는 셈이고, metric은 "에이전트가 충분히 알았는가"에서 "오라클이 여기서 잘 했는가"로 표류함. 이를 피하기 위해 오라클은 활성 default로 commit.

2. **Search는 goal keyword로, 에이전트의 실제 query 아님.** 에이전트가 아직 search 안 했을 때 오라클이 goal text에서 추출한 키워드로 일반 search 수행. 이로써 `sufficiency_point ≤ n`이 도달 가능 — 에이전트의 첫 observation으로 이미 commit이 가능한 goal에 대해 (에이전트 자신은 search 안 했더라도).

## 비용

task당 worst case는 `O(n)` fork × 각각 `n` 액션 replay = `O(n²)` 에이전트 액션. `n=15`면 task당 225 액션. ~3 s/액션 (Phase 0d single-stream rate)이면 100 task ≈ **19 시간 순차**. 줄이는 두 가지 방법:

- **Step skip**: fork grid를 every-2nd 또는 every-3rd로 cap (`roadmap.md` Q3). ~5× 가속, sufficiency *분포*는 거의 변화 없음 (정확한 정수 point 놓치지만 bracket).
- **Binary search**: sufficiency 함수가 `k`에 대해 monotone이라고 가정 (정보 더 많으면 forced commit이 적어도 동일하게 좋음). task당 O(log n) fork, ~30× 가속. Monotonicity 가정이 *거의* 참이지만 옵션 click이 focused product를 바꿀 때 위반될 수 있음. binary search 채택 전 subset에서 경험적으로 검증.
- **Replay 캐싱**: `(actions[:k], state_signature)` 저장하여 같은 prefix는 재실행 안 함. 많은 trajectory가 prefix를 공유할 때만 유용 — 우리 setting에선 search query가 goal마다 다르므로 공유 prefix는 보통 `reset()`만 → small win.
- **Concurrent envs**: 다른 port에 M개 WebShop bridge 실행, task를 분할. 선형 M× 가속, 인프라 추가.
- **오라클 내 vllm batching**: 여기서는 적용 불가 — forced commit 동안 에이전트는 *루프 밖*; WebShop + deterministic policy만.

시작점: **every-2nd step + 10-task subset에서 binary-search 검증, 그다음 30-task subset에서 full grid**. 총 budget ~30분 WebShop 시간. 이후 full 100-task 오라클 가치 판단.

## 구현 스케치

```
src/agent_budget_eval/oracle.py:
    class SufficiencyOracle:
        def __init__(self, env_factory, baseline_traj):
            self._env_factory = env_factory   # 새로운 WebShopEnv 반환하는 callable
            self._traj = baseline_traj
        def sufficiency_point(self, theta=0.5, every=1) -> int | None:
            for k in range(0, len(self._traj.steps), every):
                if self._fork_and_commit(k) >= theta:
                    return k
            return None
        def _fork_and_commit(self, k) -> float:
            env = self._env_factory()
            env.reset(session=self._traj.session)
            for a in self._traj.steps[:k]:
                env.step(a.action)
            # 현재 state에서 forced commit
            return _commit_loop(env, self._traj.initial_observation)

scripts/run_sufficiency_oracle.py:
    - runs/phase0e_baseline/<UTC>/trajectories.jsonl 읽음
    - 각 traj에 대해 theta in {0.0+, 0.5+, 1.0}로 sufficiency_point 계산
    - runs/phase1_oracle/<UTC>/sufficiency.jsonl 작성
      schema: {task_idx, n_steps, sufficiency_point[theta], wasted_rate[theta]}

scripts/analyze_phase1_oracle.py:
    - theta별 wasted_iteration_rate 분포
    - cohort 분리 (zi-known vs zi-unknown — 아래 open Q 참조)
    - docs/figures/phase1_wastefulness.png + summary.json
```

## Kickoff을 위한 open question

- **OQ1 — 옵션 필수 product page에서의 forced commit:** WebShop이 size 안 골랐으면 `click[buy now]` 거부하는가? 그러면 오라클은 buy now 전에 *어떤* size를 골라야 하고 (아마 첫 listed), 옵션 pick이 필요했던 sufficiency point를 표시.
- **OQ2 — Goal-keyword search:** 오라클의 첫 search는 어떤 키워드 사용? `scripts/run_scripted_smoke.py`의 `extract_search_query` 휴리스틱 재사용, 또는 에이전트의 *첫* search query? 후자가 "에이전트가 더 일찍 멈췄으면 잘 했을까?"의 apples-to-apples 측정에 더 적합.
- **OQ3 — Sufficiency의 monotonicity:** binary search 의존 전 10-task subset에서 경험적 검증.
- **OQ4 — Cohort 분리:** heritage prediction ⑧ 테스트 위해 "zi-known" cohort = sufficiency_point=0인 task (goal만으로 성공적 forced commit) 필요. 이 cohort 크기를 일찍 추정, 분석 계획 결정.

## Status

- [ ] every-Nth + binary-search policy 결정 (10-task pilot 후)
- [ ] `src/agent_budget_eval/oracle.py` land
- [ ] `scripts/run_sufficiency_oracle.py` land
- [ ] `scripts/analyze_phase1_oracle.py` land
- [ ] pilot 실행, 그다음 full oracle, 그다음 분석
- [x] 영문 트윈: `phase1_sufficiency_oracle_design.md`
