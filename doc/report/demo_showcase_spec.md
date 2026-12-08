# High-Impact Network Project Showcase Specification

<p><strong>Status:</strong> mandatory specification for the final demonstration and evaluation.</p>

<p style="color:#c00000"><strong>PROJECT-SPECIFIC FIELDS MUST BE FILLED BEFORE ANY LIVE DEMO:</strong> project name, B0 baseline, P1 proposed system, topology, workload, fault model, numeric acceptance thresholds, and the one signature capability. A placeholder is not an implemented capability.</p>

---

## 1. Purpose and non-negotiable standard

The showcase must establish a defensible causal claim:

> Under the same controlled conditions, the proposed system **P1** produces a measurable benefit over the credible baseline **B0**, while exposing its cost, boundary, and limitation.

It is not a UI tour. It is not a sequence of unrelated features. It is not valid evidence to show an animation, a single successful request, or a chart without raw data.

The demo earns its “wow” moment only when the audience can see all four links in this chain:

```text
Controlled condition → observable weakness of B0 → P1 decision/action → measured improvement and trade-off
```

### 1.1 Required project declaration

Fill and freeze this declaration before producing any result.

| Field | Required declaration |
|---|---|
| Project name | <span style="color:#c00000">[REPLACE]</span> |
| One-sentence problem | <span style="color:#c00000">[WHO loses WHAT service/property under WHICH network condition?]</span> |
| B0: old/baseline approach | <span style="color:#c00000">[REPLACE: a real static/default/manual/previous implementation]</span> |
| P1: proposed approach | <span style="color:#c00000">[REPLACE: the single new mechanism enabled only in P1]</span> |
| Signature capability | <span style="color:#c00000">[REPLACE: one visible decision/action, e.g. reroute, admission control, anomaly containment, QoS adaptation]</span> |
| Primary service-level objective | <span style="color:#c00000">[REPLACE: metric + target + workload, e.g. p95 latency ≤ X ms at Y flows]</span> |
| Explicit non-goal | <span style="color:#c00000">[REPLACE]</span> |

**Rejection rule:** Do not describe B0 as “old system” or P1 as “our system.” Name the algorithm, policy, route selection, control loop, or implementation state that differs. If more than one material factor differs between B0 and P1, the comparison is invalid.

---

## 2. Demo concept: the Network Resilience Mission

The live demonstration should feel like an operations mission rather than a slide deck. It must display one service objective throughout the run, for example:

> Keep the priority service available while the network is stressed or damaged.

The screen has three synchronized panels:

1. **Network canvas** — topology, link/node health, current flow paths, fault location, and service status.
2. **Decision timeline** — timestamped workload/fault, signal detection, decision, action, recovery, and audit events.
3. **Evidence panel** — live and final B0/P1 metrics: latency, goodput, loss, recovery time, resource/control overhead, and the stated target.

Every visual event must be traceable to an event ID, timestamp, and raw artifact. A dashboard value with no source is decorative, not evidence.

### 2.1 The 7-scene narrative

| Scene | Live action | Required message | Required evidence |
|---|---|---|---|
| 0. Mission briefing | Freeze manifest; show topology, service objective, B0 and P1 definitions. | The comparison is fair before it starts. | Manifest checksum; commit/image; topology/config snapshot. |
| 1. Normal state | Run representative traffic without fault. | Both systems begin from the same viable state. | Baseline health metrics and warm-up completion marker. |
| 2. Baseline failure | Execute B0 under one controlled load/fault. | The old approach has a specific, visible weakness. | Degradation timeline, affected service, numerical loss/cost. |
| 3. Proposed decision | Replay exactly the same conditions with P1. | P1 reacts through a named mechanism, not magic. | Signal → decision → action log; selected path/policy/rate. |
| 4. Recovery and trade-off | Show P1 return to safe state and its cost. | The benefit is measurable and not free. | Recovery time, post-recovery p95, CPU/memory/control overhead. |
| 5. Robustness check | Repeat or ramp one dimension. | This is not a lucky one-off run. | Repetitions, spread/percentile, scale curve, failure boundary. |
| 6. Verdict | Display B0/P1 scorecard with limitations. | The conclusion is bounded by evidence. | Final table, Pass/Fail per target, raw-artifact link. |

**Presentation rule:** A live run is allowed to fail. If it fails, keep the failure visible, diagnose it from the retained artifacts, and show the pre-recorded clean run only as a labeled fallback. Never replace a failed live run with an unlabeled recording.

---

## 3. Fair-comparison contract: B0 versus P1

### 3.1 Immutable conditions

The following values must be byte-for-byte or semantically identical for B0 and P1:

- topology, node roles, links, addresses, ports, bandwidth, propagation delay, queue configuration, and routing/policy inputs;
- host/VM/container resources, OS/kernel, dependency/tool version, clock source, and collector configuration;
- traffic generator, source/destination pairs, protocol, payload distribution, rate/concurrency profile, duration, warm-up, and random seed;
- fault type, injection command, start time, duration, and reset procedure;
- metric definitions, collection point, sampling interval, aggregation, and analysis script.

Only the treatment may differ:

```text
B0: <red>REPLACE: exact baseline mechanism</red>
P1: <red>REPLACE: exact proposed mechanism</red>
```

### 3.2 Baseline credibility test

B0 must be one of the following:

- a production/default/static configuration that a reasonable user would otherwise deploy;
- the previous system revision with the new mechanism disabled;
- a published/simple method that solves the same problem under the same assumptions.

B0 must **not** be an intentionally broken route, a hand-delayed operator, an undersized topology, or a configuration not representative of the old approach. If B0 is limited, state its limitation before the run.

### 3.3 Required comparison table

Every claimed advantage must have one row in this table.

| Claim ID | Same condition | B0 result | P1 result | Absolute/relative delta | P1 cost/trade-off | Acceptance target | Verdict |
|---|---|---:|---:|---:|---|---|---|
| C-01 | <span style="color:#c00000">[REPLACE]</span> |  |  |  |  |  | Pass / Fail |
| C-02 | <span style="color:#c00000">[REPLACE]</span> |  |  |  |  |  | Pass / Fail |
| C-03 | <span style="color:#c00000">[REPLACE]</span> |  |  |  |  |  | Pass / Fail |

**Rejection rule:** “P1 works and B0 does not” is insufficient. Report values with units, run count, and variability. If P1 improves latency but harms throughput, loss, CPU, fairness, or control traffic, report it in the same row.

---

## 4. Mandatory scenario suite

Run S0, S1, and S2. Run S3 if the project claims policy, access-control, anomaly-detection, or security functionality. Each scenario has exactly one injected variable. Use at least <span style="color:#c00000">[REPLACE: N, minimum 5]</span> independent repetitions after one warm-up run.

### S0 — Steady-state service quality

**Question:** Does P1 preserve normal service when no fault is injected?

| Fixed input | Required outputs | Pass condition |
|---|---|---|
| Declared topology; representative workload; no fault; fixed duration. | p50 and p95 latency; throughput/goodput; loss; jitter where relevant; request/flow success rate; CPU/memory; control-plane overhead. | P1 must not regress any declared critical metric by more than <span style="color:#c00000">[REPLACE: X%]</span> relative to B0. |

**Mandatory chart:** Time series of service quality with B0 and P1 on the same axis, plus a compact percentile summary.

### S1 — Load-ramp and capacity boundary

**Question:** At what load does B0 degrade, and does P1 move that boundary or degrade more gracefully?

| Fixed input | Single variable | Required outputs | Pass condition |
|---|---|---|---|
| Same topology, traffic mix, duration, and collector. | Increase only one of: offered load, concurrent flows, client count, or node count; use at least <span style="color:#c00000">[REPLACE: 4]</span> levels. | Quality-versus-load curves; saturation point; p95; loss/jitter; CPU/memory; control overhead; fairness if multiple classes exist. | P1 meets the stated SLO at <span style="color:#c00000">[REPLACE: target load]</span>, or improves B0 capacity by <span style="color:#c00000">[REPLACE: X%]</span> with stated cost. |

**Mandatory chart:** One x-axis for load and separate panels for p95 latency, goodput, loss, and resource/control cost. Do not compress all metrics into an unreadable single chart.

### S2 — Fault detection, decision, and recovery

**Question:** After a controlled network fault, does P1 reach a safe service state faster or more reliably than B0?

| Fixed input | Single injected fault | Required outputs | Pass condition |
|---|---|---|---|
| S0 workload at steady state; fixed fault time and duration. | Exactly one: link outage/degradation, node outage, delay, loss, congestion, or route withdrawal. | Fault timestamp; detection delay; decision time; action timestamp; convergence/recovery time; impact window; affected packets/requests; post-recovery p95; false recovery count. | P1 reaches <span style="color:#c00000">[REPLACE: safe state]</span> within <span style="color:#c00000">[REPLACE: Y ms/s]</span> and retains <span style="color:#c00000">[REPLACE: priority-service target]</span>. |

**Mandatory visualization:** A single synchronized timeline showing fault, metric degradation, detection, P1 decision, mitigation action, and recovery. The same event must appear in raw logs.

### S3 — Policy/security containment (conditional)

**Question:** Can P1 identify and contain one invalid or anomalous event without disrupting legitimate service?

| Fixed input | Single injected event | Required outputs | Pass condition |
|---|---|---|---|
| Legitimate S0 traffic plus declared policy. | One unauthorized flow, policy violation, malformed request, or defined anomaly. | Detection/block rate; decision latency; false positives; legitimate-flow p95/goodput; audit completeness. | P1 handles the event within <span style="color:#c00000">[REPLACE: Y ms/s]</span> while legitimate service stays above <span style="color:#c00000">[REPLACE: target]</span>. |

**Rejection rule:** Do not call ordinary authentication failure, a hard-coded IP block, or a fabricated attack log “security evaluation” unless it tests the project’s actual security/policy mechanism.

---

## 5. Numerical measurement contract

### 5.1 Metric dictionary

Define every reported metric before collecting results.

| Metric | Definition/unit | Collection point | Aggregation | Required for |
|---|---|---|---|---|
| Latency | <span style="color:#c00000">[REPLACE: end-to-end/one-way/RTT; ms]</span> | <span style="color:#c00000">[REPLACE]</span> | median, p95, max | S0, S1, S2 |
| Goodput/throughput | <span style="color:#c00000">[REPLACE: application payload or wire rate; Mb/s]</span> | <span style="color:#c00000">[REPLACE]</span> | mean + time series | S0, S1, S2 |
| Loss/jitter | <span style="color:#c00000">[REPLACE]</span> | <span style="color:#c00000">[REPLACE]</span> | mean, p95/range | S0, S1, S2 |
| Detection delay | Fault/event time to first valid detection; ms/s. | Collector/controller clock. | median, p95 | S2, S3 |
| Decision/recovery time | Detection to action; fault to restored safe state; ms/s. | Synchronized event log. | median, p95 | S2, S3 |
| Resource cost | CPU %, memory MiB, control messages/bytes, storage if relevant. | Host/container/controller. | mean, peak | S0--S3 |
| Correctness/security | Success rate, false positive/negative, policy coverage, audit completeness. | Application/controller audit. | count/rate | S3 |

### 5.2 Measurement rules

1. Declare clock synchronization or the reason timestamps are comparable.
2. Start collectors before the workload; stop them after the cooldown period.
3. Mark warm-up samples and exclude them only by a pre-declared rule.
4. Retain all completed runs; failed runs need a failure record, not deletion.
5. Report run count and a spread statistic for every aggregate.
6. Generate figures/tables from raw data by script. Never hand-enter final numbers.
7. State whether a result is measured, simulated, estimated, or inferred; never merge categories.

---

## 6. Runbook: another person must be able to operate it

Provide a command-level runbook in `doc/report/` or `experiments/`. It must have this exact sequence.

```text
1. reset_environment
   Expected: no stale containers/processes/routes/flows; clean output directory.

2. validate_manifest EXPERIMENT_ID
   Expected: printed checksum, topology hash, B0/P1 treatment, seed, tool versions.

3. start_collectors EXPERIMENT_ID
   Expected: collector health and synchronized timestamp marker.

4. run_case B0 EXPERIMENT_ID SCENARIO_ID
   Expected: raw B0 telemetry, traffic log, decision/audit log, exit status.

5. reset_environment
   Expected: same clean state as Step 1.

6. run_case P1 EXPERIMENT_ID SCENARIO_ID
   Expected: raw P1 telemetry under identical manifest.

7. analyze EXPERIMENT_ID
   Expected: B0/P1 scorecard, figures, run-count report, failure report.

8. verify_artifacts EXPERIMENT_ID
   Expected: every displayed value links to a raw source and analysis output.
```

<p style="color:#c00000"><strong>REPLACE:</strong> provide the real commands, expected exit code, expected output file, timeout, and rollback command for every step above.</p>

**Live-demo prohibition:** No source code edit, manual route edit, dashboard refresh by hand, or hidden restart is permitted after `validate_manifest`. If intervention is necessary, stop the run, record the reason, reset, and label the next run.

---

## 7. Required artifact package

For every `<experiment-id>`, retain this package:

```text
artifacts/<experiment-id>/
  manifest.yaml                 # immutable conditions and treatment
  environment.txt               # host/VM/container/tool versions
  topology.{yaml,json,graphml}  # runnable topology/configuration
  b0/                           # raw telemetry, traffic, events, logs
  p1/                           # raw telemetry, traffic, events, logs
  fault/                        # injection command, timestamps, reset evidence
  analysis/                     # scripts, generated CSV/figures/tables
  scorecard.md                  # Pass/Fail, values, deltas, limitations
  failures.md                   # failed/incomplete runs and diagnosis
  README.md                     # reproduce in order; artifact index
```

The scorecard must contain the following fields for every scenario:

| Scenario | Hypothesis | Run count | B0 value | P1 value | Delta | Target | Pass/Fail | Limitation | Artifact link |
|---|---|---:|---:|---:|---:|---|---|---|---|
| S0 |  |  |  |  |  |  |  |  |  |
| S1 |  |  |  |  |  |  |  |  |  |
| S2 |  |  |  |  |  |  |  |  |  |
| S3 |  |  |  |  |  |  |  |  |  |

**Artifact acceptance test:** A teammate who did not create the original run must be able to regenerate the scorecard from the artifact directory. If this cannot be done, the scenario is “demonstrated,” not “reproducibly evaluated.”

---

## 8. Showcase quality rubric

| Dimension | 0 — reject | 1 — weak | 2 — acceptable | 3 — high-quality |
|---|---|---|---|---|
| Causality | No baseline or conditions differ. | Baseline exists but is unfair/unclear. | B0/P1 controlled comparison. | Controlled comparison plus explicit trade-off and failure boundary. |
| Technical depth | UI tour or single success case. | One basic functionality shown. | Normal, load, and fault scenario. | Explainable decision path, repeated runs, and counterfactual comparison. |
| Evidence | Screenshots only. | One chart without provenance. | Raw metrics and scripted analysis. | Full artifact package, traceable values, and independent rerun possible. |
| Visual communication | Decorative dashboard. | Metrics hard to interpret. | Topology, timeline, and scorecard readable. | Synchronized visual narrative: fault → decision → recovery → verdict. |
| Honesty | Unsupported superlatives. | Limitations omitted. | Known limitation stated. | Benefits, costs, failed runs, and operating boundary all visible. |

**Minimum submission threshold:** score at least 2 in every dimension and at least 12/15 overall. A score of 0 in causality or evidence is an automatic fail, regardless of visual quality.

---

## 9. Final pre-flight checklist

- [ ] B0 and P1 are defined precisely and differ only in the proposed treatment.
- [ ] Every scenario has an experiment ID, immutable manifest, hypothesis, numeric target, and a single injected variable.
- [ ] S0, S1, and S2 have been repeated at least the declared number of times.
- [ ] Every chart has units, sample size/run count, baseline label, and raw-data provenance.
- [ ] Every live visualization can be traced to a timestamped log/event/metric source.
- [ ] The final scorecard includes adverse trade-offs and failed/incomplete runs.
- [ ] A teammate can execute the runbook and regenerate the scorecard.
- [ ] The presentation ends with a bounded verdict, not an unsupported claim of “better performance.”

## 10. Mandatory final verdict template

> Under <span style="color:#c00000">[CONDITION]</span>, P1 <span style="color:#c00000">[ACTION/MECHANISM]</span> changed <span style="color:#c00000">[METRIC]</span> from <span style="color:#c00000">[B0 VALUE]</span> to <span style="color:#c00000">[P1 VALUE]</span> across <span style="color:#c00000">[N]</span> runs. The result meets/fails the target <span style="color:#c00000">[TARGET]</span>. The observed cost/limitation is <span style="color:#c00000">[TRADE-OFF OR BOUNDARY]</span>. Evidence: <span style="color:#c00000">[EXPERIMENT ID + ARTIFACT PATH]</span>.

---

## 11. Showcase interface and visual-evidence specification

The demo interface must make the causal story legible at a glance. Build or configure one **command-center view**; do not switch among unrelated terminals, browser tabs, and screenshots unless the transition itself is explained.

### 11.1 Fixed visual grammar

| Visual object | Mandatory semantics | Prohibited use |
|---|---|---|
| Node/link colour | One documented health state only: healthy, degraded, failed, quarantined, or recovering. | Changing colour without a timestamped state/event source. |
| Flow/path line | Direction, class/priority, current path, and whether it is protected/affected. | Animated packets with no associated flow ID or counter. |
| Fault marker | Exact injection type, timestamp and duration. | A generic red icon not tied to a real injected fault. |
| Decision marker | Detector signal, decision ID, selected action, and actor/controller. | “AI decided” or “system optimized” without input and output. |
| Metric card | Value, unit, window, B0/P1 identity, and target. | A number with missing unit, aggregation window, or source. |
| Score state | Pass, Fail, Running, or Not measured. | Green success badges before the metric reaches its stated target. |

### 11.2 Required command-center layout

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ Mission: <service objective>      Scenario: Sx      Run: B0 / P1           │
│ Manifest: <id + hash>             Target: <metric and threshold>           │
├───────────────────────────┬───────────────────────┬────────────────────────┤
│ NETWORK CANVAS            │ DECISION TIMELINE     │ EVIDENCE PANEL         │
│ topology + flows          │ t0 workload starts    │ B0/P1 p95 latency      │
│ link/node state           │ t1 fault injected     │ goodput / loss / jitter│
│ path before/after         │ t2 detected            │ recovery timer          │
│ service state             │ t3 action applied      │ CPU / memory / overhead │
│                            │ t4 safe state          │ target: Pass / Fail     │
├───────────────────────────┴───────────────────────┴────────────────────────┤
│ Artifact: <experiment-id/path>  |  Raw data: available / missing           │
└────────────────────────────────────────────────────────────────────────────┘
```

<p style="color:#c00000"><strong>REPLACE:</strong> state the exact source/API/log field behind every panel value, the refresh period, and the maximum dashboard delay tolerated during live use.</p>

### 11.3 Baseline diagnostic screen

Before P1 is shown, B0 must receive a dedicated diagnosis screen, not just a poor score.

It must answer:

1. What precise condition triggered B0's degradation?
2. Which service/flow/user-visible operation was affected?
3. What did B0 observe, and what could it not observe or act on?
4. What measurable consequence followed?
5. Which exact missing/limited mechanism in B0 is introduced by P1?

This is the proof that P1 solves a meaningful weakness rather than an invented benchmark.

---

## 12. Requirement-to-showcase traceability matrix

No functional or quality claim may be shown in the showcase unless it appears in this matrix. This matrix becomes the contract between report, implementation, demo, and results.

| Requirement ID | User/system value | Implementing component/path | Demo scene + scenario | Observable event | Metric / pass criterion | Raw artifact | Status |
|---|---|---|---|---|---|---|---|
| FR-01 | <span style="color:#c00000">[REPLACE]</span> | <span style="color:#c00000">[REPLACE]</span> | <span style="color:#c00000">[REPLACE]</span> | <span style="color:#c00000">[REPLACE]</span> | <span style="color:#c00000">[REPLACE]</span> | <span style="color:#c00000">[REPLACE]</span> | Planned / Pass / Fail |
| FR-02 |  |  |  |  |  |  |  |
| NFR-01 |  |  |  |  |  |  |  |
| NFR-02 |  |  |  |  |  |  |  |

### 12.1 Traceability hard rules

- Every `Pass` status needs an artifact link that a reviewer can open.
- Every `Fail` status remains visible; it may not be silently removed from the demo or report.
- A feature without a scenario is **implemented but not demonstrated**.
- A scenario without a requirement is **decorative** and must be removed or justified.
- A requirement with no measurable verdict is **not acceptance-ready**.
- One screenshot may support a functional interaction, but cannot alone support performance, reliability, or security claims.

---

## 13. Decision explainability contract

If P1 claims to adapt, optimize, route, schedule, detect, classify, prioritize, block, or recover, every live decision must be reconstructable.

### 13.1 Mandatory decision record

For every material P1 action, emit this structured record:

```json
{
  "decision_id": "<unique-id>",
  "experiment_id": "<experiment-id>",
  "timestamp": "<UTC-or-monotonic-time>",
  "trigger": "<signal and measured value>",
  "threshold_or_rule": "<declared condition>",
  "candidate_actions": ["<candidate-1>", "<candidate-2>"],
  "selected_action": "<action>",
  "reason": "<why this action was selected>",
  "expected_effect": "<target service effect>",
  "actual_effect_ref": "<metric/artifact path>",
  "outcome": "success | rejected | failed | rolled_back"
}
```

<p style="color:#c00000"><strong>REPLACE:</strong> map the JSON fields to the actual event/log schema. If the project does not make dynamic decisions, explicitly mark this section Not Applicable and instead log the relevant deterministic state transition.</p>

### 13.2 Decision failure is a first-class scenario

At least one negative branch must be demonstrated when applicable:

- detector signal is below threshold and no action should occur;
- proposed action is invalid/unavailable and must be rejected safely;
- action is attempted but does not restore service, causing rollback/escalation;
- competing flows/policies create a conflict and priority/fairness rule decides;
- duplicate/retried control request must not apply the action twice.

**Rejection rule:** P1 may not be called autonomous/intelligent/resilient if it only demonstrates its successful action path.

---

## 14. Data integrity, anti-cherry-picking, and reproducibility audit

### 14.1 Immutable experiment ledger

Maintain one append-only ledger row per attempted run:

| Run ID | Experiment ID | B0/P1 | Scenario | Start/end | Manifest hash | Result | Reason if invalid | Artifact path |
|---|---|---|---|---|---|---|---|---|
|  |  |  |  |  |  | Complete / Failed / Invalid |  |  |

**Rules:**

- Do not delete a row after the experiment starts.
- Failed and invalid runs stay in the ledger with a diagnosis.
- Re-running is allowed only with a new Run ID; do not overwrite artifacts.
- Analysis must state whether it includes all complete runs or define an exclusion rule before collection.
- The manifest hash in the ledger must match the manifest stored with the artifacts.

### 14.2 Minimum analysis disclosure

Every result figure/table must state in its caption or adjacent text:

1. scenario and experiment ID;
2. B0/P1 treatment and number of complete runs;
3. workload, topology scale, and injected variable;
4. metric definition/unit and aggregation;
5. whether error bars/range/p95 are shown;
6. whether a failure/invalid run occurred and where it is recorded.

### 14.3 Independent replay audit

Before final submission, a teammate who did not author the experiment must:

1. clone/open the repository and follow the runbook without verbal guidance;
2. recreate one B0/P1 scenario from a clean environment;
3. regenerate its scorecard and compare it with the submitted one;
4. log any mismatch as a reproducibility defect.

The report may claim reproducibility only if this audit succeeds or clearly describes the remaining failure.

---

## 15. Live-demo reliability and fallback protocol

The demo itself is a system. Plan for the presentation environment to fail without concealing evidence.

| Risk | Required prevention | Permitted fallback | Forbidden response |
|---|---|---|---|
| Network/VM fails before run | Local snapshot; preflight health check; known reset command. | Reset once, announce it, then restart from Scene 0. | Editing topology silently or skipping the baseline. |
| Live run fails unexpectedly | Record screen, logs and ledger row; time-box diagnosis. | Show a labeled pre-recorded run with the same experiment ID and open raw artifacts. | Passing recording off as a live result. |
| Dashboard unavailable | Export static chart/scorecard from the same artifacts. | Show artifact browser plus timeline/log. | Replacing evidence with verbal assertion. |
| Time is short | Keep S0, S2, and final scorecard; move S1 detail to appendix. | Use a pre-computed scale figure with run IDs. | Dropping all comparison or trade-off evidence. |
| Project capability incomplete | Declare feature as planned/not measured. | Demonstrate implemented subset and negative boundary. | Simulating/claiming an unimplemented feature. |

### 15.1 Presentation time budget

| Segment | Maximum time | Must show |
|---|---:|---|
| Mission + fairness declaration | 45 sec | B0/P1 difference, SLO, manifest ID. |
| Baseline diagnostic | 60 sec | Specific weakness with a numeric effect. |
| P1 response | 90 sec | Signal, decision, action, recovery. |
| Counterfactual verdict | 60 sec | Same-condition B0/P1 comparison plus trade-off. |
| Scale/robustness | 60 sec | Repeated/ramped evidence and boundary. |
| Final scorecard | 45 sec | Pass/Fail, limitation, artifact link. |

---

## 16. Release gates for a high-quality project showcase

The showcase cannot be called final until every gate passes.

| Gate | Pass condition | Automatic fail |
|---|---|---|
| G1 — Problem validity | One explicit problem, stakeholder, baseline weakness, and measurable SLO. | No meaningful B0 weakness or no measurable objective. |
| G2 — Fairness | Immutable B0/P1 manifest and credible baseline. | More than one treatment difference or straw-man B0. |
| G3 — Functional coverage | All claimed FRs mapped to a scenario and artifact. | Any claimed feature lacks an observable result. |
| G4 — Stress/failure depth | S1 and S2 completed, or an explicit justified exclusion. | Happy-path-only showcase. |
| G5 — Numerical evidence | Required metrics, units, run count, variability, and raw data present. | Screenshot-only or single-run conclusion. |
| G6 — Explainability | Material P1 decisions have trigger, action, and outcome records. | Unexplained “optimization” or invisible logic. |
| G7 — Reproducibility | Independent replay completed or limitation disclosed. | Results cannot be regenerated. |
| G8 — Presentation integrity | Live/fallback state and all limitations are labeled. | Hidden restart, edited result, or unlabeled recording. |

**Final quality bar:** A visually impressive dashboard cannot compensate for failing G2, G5, G6, or G7. Those are evidence gates, not aesthetic preferences.

