# Technical Risks and Open Decisions

**Status:** Initial risk register based on the audited repository state. Reassess as source code and official requirements become available.

| Risk | Evidence / uncertainty | Impact | Mitigation / decision needed | Owner(s) |
|---|---|---|---|---|
| No integrated harness on `develop` base | The branch base contains only `README.md`; runtime and related local feature branches also point to the initial commit in the audited clone. | Architecture may target modules or APIs that do not yet exist. | Treat all boundaries as proposals; reconcile against each workstream's actual source before integration. | Yousuf with all leads. |
| Official competition rules unavailable | No organizer requirements or evaluator code was present in the checkout. | Wrong assumptions about task scope, scoring, deliverables, or restrictions. | Obtain and version the official source; cite exact sections in implementation and benchmark docs. | Yousuf, Abid. |
| Planner contract not approved or integrated | Rini's remote branch labels the data model/runtime contract proposed; actual runtime/verifier are absent. | Identifier, criteria, and state mismatch; integration rework. | Review schemas with Rafi and Rihana; record version and decision before adoption. | Rini, Rafi, Rihana. |
| Evidence quality and verification independence | No verifier source is available on this base. | Incorrect engineering output could be marked complete based on model self-assessment. | Define criterion/evidence semantics; use deterministic/domain checks where possible and independent review for other criteria. | Rihana, relevant engineering owners. |
| Evaluation provenance and comparability | Tayef's toolkit is on another branch and expects a neighboring `ple` repository; current checkout lacks it. | Unreproducible or incomparable results, mistaken attribution. | Pin task/evaluator/harness revisions and model/judge configs; preserve raw records and metadata. | Tayef, Abid. |
| Synthetic results confused with measured results | Tayef's demo artifacts contain generated fake values and are labeled synthetic. | Misleading competition claims. | Keep synthetic output in isolated paths; enforce visible labels and exclusion from measured reports. | Tayef, Mahbuba Miss. |
| Cost figures are incomplete | Tayef's price entries are null pending organizer pricing guidance. | Invalid cost comparisons and optimization conclusions. | Verify authoritative pricing and token accounting rules before computing cost. | Tayef. |
| Repository layout inconsistency | Tayef files are stored under timestamped directories while README commands reference generic paths. | Commands/docs may not run from the committed tree; duplicate canonical files may emerge. | Agree on canonical layout and migrate/alias only with contributor approval. | Tayef, Abid. |
| Retry/replan loops and hidden side effects | Rini's prototype contains bounded replanning, but no production runtime integration exists. | Repeated actions, duplicate side effects, budget exhaustion, or unsafe continuation. | Runtime-owned idempotency/state rules, explicit side-effect records, hard budgets, terminal stop states. | Rafi, Rini. |
| Engineering units and assumptions lost across boundaries | No shared engineering-computation schema exists in this base. | Plausible but dimensionally invalid calculations or unverifiable outputs. | Require units, assumptions, input references, method/version, and independent checks in computation records. | Bisal and domain owners; Rihana. |
| Artifact success judged by existence only | No deliverable generation/validation implementation is present. | Empty, malformed, or wrong-path files reported as success. | Validate required path, type, schema/content, and acceptance criteria before completion. | Rafi, Rihana. |
| Secret or restricted data leakage in prompts/logs | No redaction or data-handling policy is present in the audited code. | Exposure of credentials or restricted competition inputs. | Define allowed data scopes, secret redaction, log references, and retention before external model/tool use. | Rafi, security/operations owner to confirm. |

## Decisions needed before integration

1. What organizer document and evaluator revision define the official requirements?
2. Which branch/repository contains the current runtime, verifier, optimizer, and frontend implementations?
3. Is Rini's plan/request schema adopted, and who owns version changes?
4. Which component owns canonical run state, resume snapshots, and artifact manifests?
5. What exactly constitutes a verified engineering deliverable for each grading mode?
6. What model and judge choices are permitted, and what pricing/token accounting is authoritative?
7. Which repository layout is canonical for Tayef's ledger, reports, and configuration?
8. What data retention and redaction rules apply to prompts, files, tool outputs, and logs?
