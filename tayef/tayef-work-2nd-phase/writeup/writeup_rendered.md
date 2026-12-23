<!--
Tayef's sections of the PLE Vanguard Kaggle Writeup (rubric criteria 1, 3 and 4,
plus evaluation setup and limitations). Yousuf merges these into the team's
Writeup.

RULES FOR THIS FILE
- Never type a result. Every number is a {{placeholder}} filled from the ledger by
  `uv run writeup/render_writeup.py`. Edit this draft, not writeup_rendered.md.
- Text inside these comments does not count toward the word limit and does not
  appear in the rendered Writeup's word count.
- TODO(after runs) marks prose that depends on what the data shows. Rewrite it
  to match the data; never keep a claim the table does not support.
- Budget: these sections should stay near 900 words, because the whole Writeup
  has a 2,000-word limit.
-->

## Evaluation setup

All numbers come from the 29 public dev tasks, run with the official `eval/run.py` and graded by the benchmark's own checks and LLM rubric. The judge model was ****[NO DATA: judge]****. <!-- TODO(after runs): if the judge is not claude-opus-5-5, add: "The leaderboard uses Claude Opus 5.5; our dev scores are an approximation and organizers re-score our artifacts/ with the official judge." --> Each experiment changes exactly one component of our harness relative to its parent configuration, and is selected by an environment switch in `submission.yaml`, so the code is identical across runs. Every run is logged task by task (score, tokens, runtime) in a ledger committed with the repository; every number below is generated from that ledger by script.

## Insight and failure analysis

**Ablations.** Starting from the official minimal tool-calling loop (E0), we added one component at a time on **[NO DATA: tasks E0-baseline primary]** tasks with the primary model:

**[NO DATA: table ablations E0-baseline primary]**

<!-- TODO(after runs): one sentence per component, in the rubric's pattern, e.g.
"Adding a deliverable check and one review round (E4) moved the dev score from {{from E4-verify E0-baseline primary}} to {{to E4-verify E0-baseline primary}} ({{up E4-verify E0-baseline primary}} tasks up, {{down E4-verify E0-baseline primary}} down)."
Keep the components that did not help: "ideas that failed" is explicitly rewarded. -->

**Where the baseline fails.** We labelled every baseline task that scored below 1.0 with one primary failure cause, by reading its trajectory and deliverables:

**[NO DATA: table failures E0-baseline primary]**

<!-- TODO(after labelling): 2-3 sentences on what dominates. Name concrete examples
by task id (e.g. "in roof-deck-design the agent read the 20 psf roof live load as
20 kPa"). Link each dominant failure to the component that targets it, and say
whether that component's ablation actually fixed it. -->

## Cross-model generalizability

We ran the baseline and our combined harness on two model families:

**[NO DATA: table crossmodel E0-baseline,E5-combined]**

<!-- TODO(after runs): answer the rubric's three questions with the numbers:
1. Which components help every model? (compare ablation deltas across models;
   run the main ablations on `second` as well, at least on the quick set)
2. Which help only one model? (e.g. a prompt checklist that helps a weaker model
   but not a stronger one)
3. How does model choice shift accuracy and token cost? Use {{score E5-combined primary}}
   vs {{score E5-combined second}} and {{mtok E5-combined primary}} vs
   {{mtok E5-combined second}} M tokens per task.
End with the submission choice: "We submit google-cloud/<id> because ..." -->

## Efficiency and scaling

Stage 2 ranks entries on a score-cost Pareto frontier, so we measured how the dev score responds to compute. We varied two budgets on the combined harness: the number of tool calls per task, and the model's reasoning effort.

**[NO DATA: table budget primary]**

<!-- TODO(after runs): describe Figure 2 (score vs tokens or USD per task).
- Mark the plateau: the smallest budget within ~0.02 of the best score.
- Estimate headroom honestly: e.g. the share of failures that are not budget-bound
  (F02 misread, F05 wrong clause) cannot be fixed by more compute.
- State the cost of the submitted configuration: {{cost E5-combined primary}} per task
  ({{mtok E5-combined primary}} M tokens, {{minutes E5-combined primary}} min). -->

*Figure 2: dev-set score against tokens per task (cost once model prices are set). Figure 3: primary failure cause of each baseline task scoring below 1.0.*

## Limitations

- 29 dev tasks are a small sample: a difference of a few hundredths between two configurations can be noise. We report paired task-level changes (tasks up and down), not only means. <!-- TODO(after runs): if any configuration was run more than once, report its run-to-run spread here. -->
- The rubric-graded tasks depend on an LLM judge, which adds its own variance.
- We tuned on the dev tasks, so dev scores overstate what to expect on the 56 hidden tasks, whose mix of disciplines (23 of 56 mechanical, 18 electrical) also differs from the dev set (7 mechanical, 9 electrical of 29).
- Dev results say nothing certain about hidden-task performance; we make no claim about it.
