# agent-budget-eval

Cost-aware sequential decision-making for VLM agents on web/GUI tasks.

**연구 질문**: 에이전트 프레임워크가 task 하나에 토큰을 무지막지하게 소비하는데, 정보가 충분한데도 iterate하면서 낭비한다. **task 성공률을 잃지 않으면서 그 낭비를 측정하고 줄이는 방법은?**

## 한 줄 요약

- **주된 testbed**: [WebShop](https://github.com/princeton-nlp/WebShop) (Yao et al., NeurIPS 2022) — 12k goal × 1.18M product, multi-modal page (텍스트 + 이미지), 연속 reward (0–1).
- **모델**: Qwen2.5-VL-7B-Instruct (open).
- **헤드라인 metric**: `cost-of-pass = total_tokens / n_successful_tasks` (Wang et al., 2508.02694) — budget sweep 전반의 Pareto curve.
- **전제 진단**: [`vlm_budget_eval/`](https://github.com/namam3gy/vlm-budget-eval) 에서 single-image MCQ로 18개 발견 (⑤–㉒)을 정량화. agent loop는 그 motivation의 자연스러운 후속.

자세한 paper plan: [`references/project_ko.md`](./references/project_ko.md) / [`project.md`](./references/project.md).
진행 추적: [`references/roadmap_ko.md`](./references/roadmap_ko.md) / [`roadmap.md`](./references/roadmap.md).
발견: [`docs/insights/insights_ko.md`](./docs/insights/insights_ko.md) / [`insights.md`](./docs/insights/insights.md).

## Quick start

```bash
uv sync --extra model --extra webshop --extra dev
# Phase 0 commands will be filled in here as scripts/ accrues content.
```

GPU: `CUDA_VISIBLE_DEVICES=1` 사용 (호스트의 GPU 0은 다른 프로젝트가 점유).

## Repo structure

```
src/agent_budget_eval/        # core engine (env wrapper + policy interface)
scripts/                      # executable drivers
notebooks/                    # demo / exploration notebooks
docs/figures/                 # tracked headline figures
docs/insights/                # insights.md (EN) + insights_ko.md (KO)
docs/experiments/             # per-experiment write-ups
references/project{,_ko}.md   # paper-scope plan (frozen reference)
references/roadmap{,_ko}.md   # living progress tracker
configs/                      # YAML run configs
tests/                        # tests
CLAUDE.md                     # project rules for Claude Code
```

대형 산출물 (`data/`, `preproc/`, `output/`, `checkpoints/`, `runs/`)은 `.gitignore` 처리.

## Citation / references

- WebShop: Yao et al., "WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents", NeurIPS 2022, [arXiv:2207.01206](https://arxiv.org/abs/2207.01206).
- Cost-of-pass: Wang et al., "Efficient Agents", [arXiv:2508.02694](https://arxiv.org/abs/2508.02694).
- BATS / Budget Tracker: [arXiv:2511.17006](https://arxiv.org/abs/2511.17006).
- Model: [`Qwen/Qwen2.5-VL-7B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct).
- 본 프로젝트는 [`namam3gy/vlm-budget-eval`](https://github.com/namam3gy/vlm-budget-eval)의 후속.
