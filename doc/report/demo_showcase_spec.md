# QUIC / HTTP/3 Demonstration and Evaluation Specification

**Status: implemented.** See the [Linux runbook and measured artifact index](../../demo/README.md) and report sections 5–7. This document records the original design, pilot candidates and acceptance criteria. The runbook and experiment manifest record the realized testbed, the final schedule and the observed results.

The demonstration compares HTTP/2 over TCP + TLS with HTTP/3 over QUIC, using the same web content and controlled network conditions. It follows the theory and practical tasks in [the assignment](../đề.md) and the experiment structure in the report. The presentation has **five minutes for the live demonstration**; repeatable experiments and analysis are prepared beforehand.

## 1. The central question

> When the same multi-resource page is delivered over HTTP/2 and HTTP/3, what changes in connection setup and page delivery as network delay and loss increase, and what can the packet traces actually explain?

The showcase should connect four visible layers of evidence:

**same workload and network setting → observed timings → packet/stream evidence → bounded comparison**

| Item | Definition |
|---|---|
| B0 | HTTP/2 over TCP and TLS, using the selected server and client implementations. |
| P1 | HTTP/3 over QUIC/UDP with TLS integrated, using the same origin and resources. |
| Main visual | Side-by-side waterfall of the same page's resources, with the measured scenario and protocol clearly labeled. |
| Core measurements | Fresh-connection timing, time to first byte (TTFB), multi-resource completion time, and failures. |
| Mechanism evidence | TCP/QUIC packet trace and a required decrypted 1-RTT STREAM frame with a stream identifier. |
| Result | Measured B0/P1 values and their variation; an improvement, tie, regression, or failed run are all valid observations. |

**Interpretation boundary:** B0 and P1 are complete stacks. Their transport, HTTP framing, recovery, compression, and implementations can differ. A fair stack comparison holds the workload and conditions constant, but its measured difference cannot be attributed solely to one mechanism without further isolation.

## 2. “Wow” moment: one page, two transport stories

The screen shows the same page on two synchronized comparison panels. Each resource has a row whose bar begins at the recorded request start and ends at completion; incomplete or failed requests have a distinct status. The audience sees the selected scenario, impairment settings, run IDs, negotiated protocol, and connection/page metrics alongside the resource timelines.

1. **Establish the reference:** show successful HTTP/2 and HTTP/3 delivery with no added impairment.
2. **Reveal the cost of a fresh connection:** show a measured client-side setup/TTFB comparison and the corresponding TCP/TLS and QUIC handshake traces.
3. **Stress the page:** run both protocols under the same configured loss and display the resulting resource waterfalls and completion/failure counts.
4. **Explain the trace:** highlight a real event in the retained capture; show the associated stream/packet evidence where visibility permits.
5. **Deliver the verdict:** show the medians, range, number of runs, failure counts, scenario, and raw-artifact link.

The panels may display **sequential runs aligned at each run's own start**. They must be labeled as sequential, with independent run IDs and actual settings. A simultaneous race is optional and requires an isolated, separately validated setup; competing live transfers on a shared bottleneck are not equivalent to independent trials.

### 2.1 Visual contract and data pipeline

The proposed presentation interface is an **evidence player** backed by recorded runs. It has four coordinated areas:

| Area | Visible content | Data source and interaction |
|---|---|---|
| Scenario strip | Scenario, added delay/loss and direction, protocol, run IDs, live/recorded status. | Immutable manifest plus actual negotiated protocol and run status. |
| Two waterfalls | Identical resource rows and time axis; request start, response headers, finish/failure. | Browser or workload-client timing records. A first-byte marker is shown only when independently validated. Select a row to reveal URL/resource ID, timestamps, status and source run. |
| Event timeline | TCP handshake/recovery events or QUIC handshake/stream events. | Packet capture or endpoint logs; select an event to open its timestamp and packet/log reference. |
| Scorecard | TTFB, page time, median/range and completed/attempted count. | Analysis output generated from the run ledger; select a value to reveal included run IDs and raw files. |

Data flows through **manifest → runner → per-run timing and packet capture → normalized event records → evidence player and scorecard**. A normalized record includes `experiment_id`, `run_id`, `protocol`, `event_type`, `timestamp`, `clock_id`, source artifact and status; resource or stream identifiers are present only when actually observed. The visualizer joins request and packet data only when a validated mapping exists. Record clock offset and uncertainty when aligning distinct clocks; otherwise use independent axes and show the limitation.

The visual language reserves blue for HTTP/2 and teal for HTTP/3, with text labels as a redundant cue. Loss and incomplete transfers use a distinct marker plus a textual status. Playback can pause and inspect a real event, and must label whether it is live, replayed from recorded data, or conceptual. Set and measure the actual refresh interval and display lag during implementation. When the evidence player is unavailable, use browser waterfalls, logs and Wireshark with the same run IDs.

**Signature reveal:** after S2 finishes, select a real event on the timeline and highlight only the request or stream that can be linked to it. If QUIC keys or the mapping are unavailable, present the comparative waterfall with a separate, explicitly conceptual stream diagram. The verdict remains the measured stack-level outcome in either case.

### 2.2 Screen layout: the page journey

The proposed full-screen view keeps the comparison and its evidence together:

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ PAGE JOURNEY     Scenario: S2     Loss: <level + direction>     RECORDED │
│ Same workload: <manifest ID>     B0: <run ID>             P1: <run ID>   │
├────────────────────────────────────┬───────────────────────────────────────┤
│ HTTP/2  · actual version + status │ HTTP/3  · actual version + status    │
│ page preview / completed / failed│ page preview / completed / failed    │
│ resource waterfall                │ resource waterfall                   │
│ <common resource rows + scale>    │ <common resource rows + scale>      │
├────────────────────────────────────┴───────────────────────────────────────┤
│ EVENT LENS   <selected run, timestamp, source and observed event>         │
│ [handshake] [packet/ACK or frame] [request/stream if mapped] [open trace]   │
├────────────────────────────────────────────────────────────────────────────┤
│ VERDICT    TTFB / PAGE: B0 vs P1 · median + range · complete / attempted │
│ Artifact: <experiment ID>   |  Visibility: <decrypted / limited>          │
└────────────────────────────────────────────────────────────────────────────┘
```

This is a design wireframe: every bracketed value comes from a real run or is displayed as **Not measured**. The page previews, when implemented, reflect the actual resource results and use the same resource IDs as the waterfall. The event lens expands a selected observation into its source timestamp, protocol, frame or packet identifier, and artifact reference. A visual connector to an HTTP request appears only after the mapping is validated. The scorecard always separates a single illustrative run from the precomputed multi-run summary.

**Interaction sequence:**

1. The presenter selects **Reference** and shows the page and verified HTTP versions on both sides.
2. The presenter selects **Connection**, then exposes the measured timing boundary and the handshake trace. The viewer can distinguish TCP connect, secure readiness where measurable, and TTFB.
3. The presenter selects **Loss**, starts or replays the declared sequential comparison, and watches real resource rows transition through pending, completed, failed or timed out.
4. Selecting a row or event opens the **event lens**. The view highlights linked evidence and displays the capture/log source; a conceptual illustration is visibly labeled when the mapping is unavailable.
5. The presenter switches to **Verdict**: the scorecard displays the full set of recorded runs, the difference of medians, failed attempts, and a link to raw files.

For readability, show a small set of selected resources by default, sorted identically by manifest ID; offer an expandable full list so the selected rows cannot hide failures. The page completion metric covers the entire declared resource set, even when only a subset fits on screen. Use synchronized relative axes and retain the original timestamps and alignment metadata in the details. Never imply that the two sequential runs occurred simultaneously.

### 2.3 Controls and state transitions

| Control | Action | Visible state and evidence |
|---|---|---|
| Select scenario | Load a validated manifest and its workload. | Scenario, fixed values, varied factor, manifest ID and readiness checks. |
| Run comparison | Execute the declared protocol order sequentially with a reset between runs. | Queued → running B0/P1 → complete, failed or timed out; each transition carries a run ID. |
| Inspect resource | Select a resource row. | URL/ID, protocol, request timestamps, completion status and originating timing record. |
| Inspect event | Select a measured packet, ACK or decrypted frame. | Capture timestamp, packet/frame reference and mapping confidence; unmapped resources stay unlinked. |
| Open verdict | Aggregate the declared recorded runs. | Median, range, attempts, failures and selected artifact paths for each stack. |
| Open fallback | Load a previously retained recording and its manifest. | Persistent **Recorded** label, original run ID, date and source path. |

Control implementation must reject an incomplete manifest or unavailable collector with a visible reason. A started run is immutable: configuration changes require stopping it, recording its status, and creating a new run ID. The UI may animate measured events in replay, using recorded timestamps; animated packets or recovery events without evidence must be labeled **Conceptual**.

### 2.4 What the visual can legitimately show

- Every displayed bar comes from the browser or multi-resource client's actual request timing record; a static mockup is labeled as a mockup.
- A highlighted TCP loss requires trace evidence and the relevant sequence/ACK or recovery context. A QUIC stream illustration requires decrypted frames or endpoint logs that identify stream data and timing.
- Loss injected by `tc netem` may affect different packets and resources across B0/P1. Equal configured loss is a shared condition, not a replay of the same lost packet.
- Page timing and waterfalls show user-facing outcomes. They do not, by themselves, prove that a particular stall was caused by transport head-of-line blocking.
- If frame decryption or the relevant recovery event is unavailable, show the observable measurements and describe the mechanism as a protocol explanation rather than a demonstrated trace fact.
- Preserve regressions and failures on screen. No generated numbers, staged loss markers, or invisible replacement of a failed run.

## 3. Five-minute live script

| Time | Scene | Presenter action | Visible evidence |
|---|---|---|---|
| 0:00–0:35 | Mission | Identify the page, B0/P1, topology, and configured scenario. | Resource count, run IDs, selected impairment and actual negotiated versions. |
| 0:35–1:20 | Connection | Run a fresh single-resource request for each stack. | `curl` HTTP version, client timing fields and their definitions; secure-ready time only if validated. |
| 1:20–2:35 | Page under loss | Apply the declared loss configuration; retrieve the same page for B0 and P1. | Real per-resource waterfalls, page completion, failed resources and run labels. |
| 2:35–3:40 | Inside QUIC | Open the capture and matching private key log. | UDP/QUIC packet and decrypted 1-RTT STREAM frame with stream ID, timestamp and capture point. |
| 3:40–4:35 | Repeated evidence | Open the prepared scorecard for S0–S2. | Median, range, completed/failed runs, metric units and experiment IDs. |
| 4:35–5:00 | Verdict | State the direction, conditions and a trade-off or limitation. | B0/P1 values, difference and a link to the underlying artifacts. |

S3 load-ramp results belong in the prepared scorecard or appendix and can be shown during Q&A. A pre-recorded fallback must carry its own experiment ID and be visibly labeled **recorded**.

### 3.1 Narration and audience question

The presenter opens with: **“One page, two secure transports: what changes when the network introduces delay and loss?”** The reference scene establishes the page and both negotiated versions. The connection scene asks the audience to predict which observed stage changes as delay is added; the answer is then read from the measured timings and trace. In the loss scene, the audience follows one named resource across both waterfalls, then examines a real trace event. The final scorecard resolves the question with the recorded result, even when the two protocols tie or HTTP/3 is slower.

Prepare the repeated-run scorecard before the presentation. Live single runs illustrate behavior; they are labeled separately from the repeated experiment. The runbook specifies which scenario, impairment level and capture will be shown, and identifies the fallback evidence player or browser/Wireshark view. A pilot is used to select a legible example with complete evidence; the scorecard retains the entire declared run set.

## 4. Topology and components

```text
 HTTP client / browser          Linux impairment point            HTTPS server
 ┌─────────────────────┐     ┌──────────────────────────┐      ┌──────────────────────┐
 │ curl: single request│     │ tc netem: delay / loss  │      │ Same host + origin   │
 │ page workload client│ <─> │ interface and direction│ <──> │ HTTP/2 over TCP/TLS  │
 │ request timing logs │     │ explicitly recorded     │      │ HTTP/3 over QUIC/UDP │
 └──────────┬──────────┘     └──────────────────────────┘      └──────────────────────┘
            │
            └── capture point + packet capture + private TLS key log
```

- Use the Caddy reference configuration in Section 4.1 and record its version, configuration and actual HTTP/3 support.
- Use an HTTP/2- and HTTP/3-capable client. Verify the requested and negotiated protocol, including behavior on HTTP/3 failure; a successful fallback must be identified as its actual protocol. In curl, `--http3` permits fallback and `--http3-only` requests HTTP/3 without fallback; check installed support and the [curl manual](https://curl.se/docs/manpage.html) before the run.
- Use a certificate trusted by the client, and record the validation method and server name. Use the same server identity and page content for both stacks.
- Define the actual host/VM/container roles, paths, IPs, ports, CPU/memory limits, clock sources, bandwidth and impairment interface before collecting data. The diagram is a design; the realized topology must be documented.
- Use Chromium controlled by Playwright with CDP network events, as specified in Section 5, for the multi-resource workload. A single `curl` request does not retrieve a complete page's resources automatically.
- A custom dashboard is optional. A browser waterfall, terminal output and Wireshark can form the evidence view if the transitions, labels, and timing sources remain clear.

### 4.1 Reference implementation selected for the design

The reference design uses **Caddy on an isolated Linux testbed**, one static site, and the HTTPS origin `https://h3.lab.test:8443`. The client resolves `h3.lab.test` to the test server, trusts the laboratory CA and validates the certificate name. TCP and UDP port 8443 are reachable on the test path. Record the exact Caddy build, Linux kernel, curl/HTTP/3 backend, browser or multi-resource client, Wireshark and capture-tool versions in the manifest. Caddy's documented server protocols support h2 and h3; h3 uses UDP. [Caddy protocol documentation](https://caddyserver.com/docs/json/apps/http/servers/protocols/)

The reference topology is three isolated Linux network namespaces linked by two veth pairs: `client` (`10.77.0.2/24`) ↔ `emulator` (`10.77.0.1/24`, `10.77.1.1/24`) ↔ `server` (`10.77.1.2/24`). The emulator forwards IPv4 between its two links; the client and server have routes through their respective emulator addresses. Configure name resolution in the isolated client so `h3.lab.test` resolves to `10.77.1.2`; keep the hostname in the URL and certificate. Place netem on the emulator's dedicated **client-facing egress** `emu-client`, so only server-to-client traffic is impaired. Capture at the client interface and record the actual namespace/interface and routing output. These names and addresses are the planned reference topology, not evidence that namespaces or routes have been created. Check they do not conflict with the host environment before building the isolated lab.

The following is a **proposed Caddyfile**, to be validated against the installed Caddy version and the actual test filesystem. It describes the server rather than claiming it has been deployed:

```caddyfile
{
    servers :8443 {
        protocols h1 h2 h3
    }
}

h3.lab.test:8443 {
    tls internal
    root * /srv/quic-demo/site
    file_server
}
```

Provision the site's files and local CA trust as an explicit testbed step. Make the laboratory CA certificate available to the client through its supported trust mechanism; protect the CA private key. Confirm name resolution, certificate validation, listener addresses, both transport ports, and actual protocol versions. Validate the configuration with the installed version's Caddy tooling before launch. The curl templates in Section 9.1 are the required acceptance checks; retain the response bodies and compare their SHA-256 hashes against the site manifest in addition to checking the reported version and certificate status. The selected reference implementation is Caddy; a different server requires an explicitly documented design change and equivalent validation.

## 5. Workload and fair comparison

Use one versioned, locally served HTML page with a manifest of resource URLs, sizes and expected hashes. Include multiple independent resources such as images, stylesheets and JavaScript. Record resource count, content hashes, request dependencies, client concurrency, cache policy, DNS resolution, connection reuse and timeout policy.

Declare a page run complete only when every required resource passes its specified HTTP status and content-integrity checks before timeout. A failed resource makes the page run incomplete; include it in the failure-rate denominator and retain the resource-level record. Record requested and actual HTTP version for every resource, including redirects or external origins, so a mixed-protocol page is visible in the analysis.

**Proposed demonstration page:** a compact media-style page with one HTML document, one stylesheet, one script, and eight individually identifiable images. Give each resource a stable ID and retain its uncompressed and transferred size, URL, expected status and hash in the manifest. The grid makes completed and failed resources visible while the waterfall explains their request timings. The exact content and sizes are chosen and frozen after a pilot; the page should load within the presentation time under every selected condition, including timeout handling. Verify that the client actually issues concurrent requests and record any dependencies, priorities, caching and negotiated connection count.

**Reference page and collector contract:** implement `/index.html`, `/assets/site.css`, `/assets/site.js`, and `/assets/image-01.png` through `/assets/image-08.png`, all same-origin, with no external requests, redirects, service worker or lazy loading. HTML references the stylesheet, script and eight images; record the actual dependency order. Generate the files and a versioned manifest with each path, status 200, byte count and SHA-256 of the identity-encoded body; disable server compression for this workload or document the exact decoded-body hashing procedure. Pin the final files and hashes before recorded runs. The manifest lists exactly 11 expected responses; unknown or duplicate resource requests are recorded and investigated.

**Workload delivery requirement:** the implementer supplies the 11 files, a deterministic manifest generator and a verifier. Deploy the exact frozen files as `/srv/quic-demo/site` and preserve the manifest with the experiment. The verifier checks the local resource set, lengths and SHA-256 hashes; server responses and browser collection also need the gates in Section 6.3.

Use a pinned Linux Chromium build driven by Playwright and collect Chrome DevTools Protocol `Network` events: request ID, URL, start, response and completion/failure timestamps, status, `response.protocol`, encoded size and body hash. Capture `Network.loadingFailed` and the reason. Label the CDP response event as response-headers observed, rather than first byte, unless an independently validated timing field supports that interpretation. Configure disabled cache and blocked service workers, a new browser process and profile per attempt, and a fresh full connection without resumption/0-RTT for S1; verify those handshake properties in the trace rather than inferring them from a new process. Use a 30 s provisional per-page timeout, frozen after the pilot. In each HTTP/2 run launch with `--disable-quic` and verify `h2` for every manifest response; in each HTTP/3 run use `--origin-to-force-quic-on=h3.lab.test:8443` and verify `h3` for every manifest response. Treat fallback, missing protocol evidence, cached response, mismatched hash or non-200 status as a failed page attempt. Confirm these browser flags, CA trust, CDP fields and body collection on the pinned build before measurement; a flag alone is not evidence of the protocol.

Set page start to the CDP `Network.requestWillBeSent` timestamp for the main-document navigation and end to the last CDP `Network.loadingFinished` timestamp for the 11 required responses, after status, protocol and body integrity have been checked. This excludes time before the browser issues its navigation request and excludes later hash-check computation. Both endpoints use the same CDP monotonic clock; fail the metric if event collection starts late or the main-document event is missing. Retain the timeout and failed resource if completion is not reached. Generate each waterfall from the matching request IDs and timestamps. Record actual connection IDs and overlapping request intervals; do not assume equal browser concurrency or that the `load` event proves all manifest resources were received. The Playwright/CDP collector is an implementation deliverable, not an existing tool claimed by this specification.

For B0 and P1, hold fixed the resource set, server and client resource limits, topology, workload definition, capture location, configured impairment, metric definitions and analysis. Record stack-specific differences, including TLS version, congestion control, client/server implementation and version.

For fresh-connection tests, reset the client and ensure a new connection. Document whether DNS is cached or measured, whether HTTP/3 endpoint discovery occurs before the timed run, whether resumption and 0-RTT are enabled, and whether certificate validation succeeds. Compare equivalent event boundaries; TCP connection completion alone excludes TLS and must not be labeled equivalent to a completed secure QUIC connection.

Plan **one warm-up per protocol and condition, followed by a predeclared fixed number of at least five recorded attempts per protocol and condition**, as a demonstration minimum. Five is not a statistical power guarantee. Use adjacent B0/P1 pairs with seeded randomized order and a documented reset between runs. Keep every failed attempt and timeout in the ledger and the failure-rate denominator. Report a shortfall of completed observations as incomplete; disclose any additional batch with new run IDs instead of stopping only when a desired number of successes has been reached. Same `netem` setting does not guarantee the same loss pattern or equal observed RTT.

## 6. Experiment scenarios

All values below are design fields to freeze in the manifest before collection. A configured level of zero means no added impairment; the underlying path can still have latency or loss.

| ID | Question and changed variable | Fixed conditions | Required measurements and evidence |
|---|---|---|---|
| **S0 — Reference** | How do the stacks behave with no added impairment? | Same page, clients, server resources and path. | Negotiated version, certificate status, setup/TTFB, page completion, per-resource outcomes and raw logs. |
| **S1 — Fresh connection + delay** | How does added delay affect fresh connection and first response? Vary delay only. | Fixed loss, page, cache/DNS policy and handshake mode. | Applied delay and direction, observed RTT, documented setup event, TTFB and trace. |
| **S2 — Loss + concurrent resources** | How do page completion and stream events change under loss? Vary configured loss only. | Fixed delay, page, concurrency and collection settings. | Configured and observed loss where available, waterfalls, completion, failed resources, TCP/QUIC traces and QUIC stream records when decryptable. |
| **S3 — Load ramp** | Where do the selected implementations begin to degrade? Vary one declared dimension over at least four levels. | Same network conditions, resource set and server resource limits. | Latency, success/failure counts, completion rate and CPU/memory if measured. |
| **S4 — UDP unavailable (optional)** | How does the client behave when UDP is blocked? Restrict UDP only on an isolated test path. | Same origin and resource set; TCP path remains available. | Attempted and negotiated protocol, client error or fallback, duration, and evidence that the isolated rule was removed. |

**Before running, fill in:** delay levels and direction; loss model, levels and direction; load variable and four levels; page manifest; exact client and server versions; warm-up/reset; timeouts; and the sampling/aggregation method. Values should be selected through pilot checks and then frozen before comparison. Keep the pilot runs separate from the declared measured runs.

**Proposed pilot values, consistent with the report:** apply impairment on an isolated emulator egress directed **from server to client**. S1 uses added egress delay of 0, 50 and 100 ms with no added loss; S2 uses independent configured loss of 0%, 1% and 3% with 50 ms added egress delay; S3 uses 1, 4, 8 and 16 concurrent clients at the reference network profile. These are proposed inputs, not measured RTTs or performance results. Verify that both TCP and UDP traverse the selected interface, measure the realized path, and freeze the final levels after the pilot. Record how load clients are started and when the test ends.

S1's primary outcome is TTFB, with secure-ready time when its event boundaries are available for both stacks. S2's primary outcome is page completion among successful runs, accompanied by failures and timeouts. S3 reports completion/failure rate and latency at each load. Compare each level against the same level of the other stack; preserve reference measurements and all attempted runs. Randomize B0/P1 order within each adjacent pair, and record the seed and execution order.

### 6.1 Hypotheses and falsifiable observations

- **H1, S1:** greater RTT can increase the absolute fresh-setup difference because the ordinary full handshakes use different exchanges. Measure comparable client-ready events; show TTFB separately.
- **H2, S2:** independent QUIC streams can reduce cross-stream delivery blocking for a suitable loss pattern. The page completion result is a stack-level observation; trace evidence is needed for a specific blocking claim.
- **H3, S3:** increasing load can expose an implementation or resource boundary. Its direction and threshold are empirical questions.
- **H4, S4:** HTTP/3 establishment is affected when the test path blocks UDP; an application may fall back to HTTP/2 if its configured client policy supports fallback. Record the actual behavior.

Performance targets are optional for a comparative study; if a pass/fail performance target is desired, predeclare its value, metric, workload, and justification. Otherwise mark the outcome **observed**, with no invented success threshold.

### 6.2 Scenario cards: what the implementer builds and shows

#### S0 — Happy path: prove that the comparison works

- **Prepare:** run the same versioned page through both configured stacks, with no added impairment. Verify trusted certificates, actual negotiated versions, resource hashes and the resource completion rule.
- **Hypothesis:** both stacks can serve the full workload in the selected reference environment.
- **Show:** the same page and resource list on both sides, actual protocol badges, successful/failed resource counts, page completion and a reference waterfall. Label each sequential run with its own ID.
- **Retain:** manifest, response status/version, resource records, certificate-validation output, timings and run status. A mismatch or fallback is shown as a setup failure and investigated before performance comparisons.

#### S1 — Delay: expose the handshake cost

- **Prepare:** use fresh full connections and the same DNS/cache policy. Apply one declared added egress delay at a time, with no added loss; measure the actual RTT. Start capture before each run.
- **Hypothesis:** integrated QUIC/TLS setup can reduce secure-ready time relative to sequential TCP + TLS; the absolute gap can grow as RTT increases. TTFB also reflects the response path and server processing.
- **Show:** the TCP/TLS and QUIC handshake sequences with the selected real run IDs; display observed protocol, native `curl` timing fields, their boundaries, TTFB and secure-ready time only when independently validated. Plot the repeated-run comparison against observed RTT.
- **Retain:** client timing output, capture, delay configuration and direction, RTT source, event mapping, run ledger and generated summary. If a comparable readiness event is unavailable, mark it unavailable and keep the native fields clearly named.

#### S2 — Chaos: packet loss and parallel resources

- **Prepare:** keep the page, concurrency and fixed delay constant; vary the configured independent loss probability at the isolated impairment point. Run B0 and P1 sequentially in the recorded paired order.
- **Hypothesis:** for suitable loss patterns, QUIC's per-stream ordering can permit available data from one stream to progress while another stream recovers. The observed page-time difference also depends on congestion control, retransmissions, scheduling and implementation.
- **Show:** side-by-side measured waterfalls on one time scale, loss configuration and direction, page completion and failed resources. In the event lens, select a captured TCP recovery event or decrypted QUIC frame; highlight a request/stream only when a validated mapping exists. Present the measured direction even when the expected advantage does not appear.
- **Retain:** per-resource timing/status records, capture and decryption status, run IDs, impairment and reset evidence, completed/attempted counts and analysis output. Equal configured loss is a shared condition, not identical loss events.

#### S3 — Chaos: load and operating boundary

- **Prepare:** choose concurrent clients as the load variable, fix the page and network profile, and test the four declared pilot levels after finalizing them. Define start synchronization and timeouts.
- **Hypothesis:** increasing load can reveal degradation or resource costs for either implementation; the boundary and direction require measurement.
- **Show:** a load-versus-latency curve and completion/failure counts for both stacks. If process-level CPU/memory is instrumented, show its collection point and interval next to the result.
- **Retain:** actual concurrency/start records, latency and failure logs, resource measurements when available, server configuration and generated charts. Use a prepared result during the five-minute presentation and expand it during Q&A.
- **Counting rule:** one S3 run is the declared batch of concurrent clients. Report completed/attempted batches and per-client request outcomes separately; define whether the latency summary aggregates per-client values or per-batch summaries before collection.

#### S4 — Chaos: UDP unavailable (optional)

- **Prepare:** use an isolated test path with an explicitly resolved UDP rule and a tested rollback; keep TCP reachable. Perform this case separately from the performance comparison.
- **Hypothesis:** HTTP/3 establishment is affected. A client configured for fallback may subsequently serve the page over HTTP/2; the negotiated version and client policy determine what actually occurred.
- **Show:** the attempted protocol, explicit error or verified fallback, page status and time, followed by confirmation that normal connectivity is restored. A strict HTTP/3 failure and an automatic-fallback run are labeled as separate client configurations.
- **Retain:** scoped rule and reset evidence, client configuration, logs, protocol versions, run IDs and capture. Stop the case if the isolated target or rollback cannot be verified.

#### Signature trace — observe QUIC directly

- **Prepare:** start capture before the request; use an authorized client/TLS backend with verified key-log support and a private key-log file. Check that the exact capture and key log belong to the same run.
- **Show:** a QUIC packet on UDP, then its decrypted frame type and stream identifier in Wireshark where available. Connect it to a waterfall row only if endpoint instrumentation validates the mapping.
- **Retain:** capture metadata, client/backend versions, run ID, decode status and a non-secret trace reference. Keep the key log outside shared artifacts. If decryption fails, demonstrate the observable packet and label the internal diagram conceptual.

**Five-minute selection:** show S0 briefly, S1's fresh connection comparison, the S2 loss waterfall and signature trace, then the repeated-run verdict. Keep S3 and optional S4 ready as precomputed or separately recorded Q&A material. A single live pair illustrates the behavior; the scorecard summarizes all recorded runs.

### 6.3 Required acceptance gates for the four assignment tasks

Each item below is **Pending** until its listed evidence is captured:

| Assignment task | Pass condition | Evidence |
|---|---|---|
| HTTP/2 + HTTP/3 server | The same origin returns the declared content with successful certificate validation; an HTTP/2 request reports version 2 and a strict HTTP/3 request reports version 3. | Server configuration and version, listener checks, client output, status and resource hashes. |
| `curl` connection time + TTFB | Both protocol cases report actual version, response status, certificate result and the declared timing fields in seconds for a fresh request. | Per-run output and event-boundary definitions. Mark a field unavailable if the chosen backend cannot provide it. |
| `tc netem` + many-resource page | The isolated impairment is applied to the documented server-to-client egress; the full manifest is retrieved under the same declared settings for both stacks, with completion and failures recorded. | Qdisc state and counters, actual interface/direction, per-resource timing/status, run ledger and restoration check. |
| `SSLKEYLOGFILE` + QUIC frames | The capture and key log belong to one identified run and Wireshark displays a decrypted 1-RTT STREAM frame. | Run ID, capture and decode metadata, packet reference, timestamp, stream ID and a non-secret screenshot or trace record. |

The fourth gate requires successful inspection of a decrypted 1-RTT STREAM frame. If decryption is unavailable during the presentation, use the labeled fallback to explain the protocol and report this gate as **Incomplete**. A conceptual graphic or encrypted packet alone provides useful context but does not complete the assignment's frame-inspection requirement.

**Preflight and failure rules:** before timed trials, (1) validate Caddy configuration and TCP/UDP listeners, (2) execute both strict curl requests with certificate checks and matching body hashes, (3) run the 11-resource browser workload once for each requested protocol, (4) apply a nonzero loss level on the isolated path and verify qdisc counters and restoration, and (5) prove 1-RTT decryption. Save the outputs with a preflight ID. A failed gate blocks claims that the corresponding assignment task is complete; diagnose and rerun the preflight before formal collection. A failure during an already scheduled measurement remains a counted attempt, not a deleted or silently repeated sample.

For a page attempt, classify `success` only if all 11 responses are observed once, version matches the assigned stack for every required response, certificate errors are absent, each status is 200, each decoded body hash matches the frozen manifest and all required completion timestamps exist before the deadline. Classify timeout, resource/network failure, wrong protocol, certificate failure, content mismatch and collector failure separately. If a failure means the assigned protocol was never established, retain it as an attempt but do not enter it into completed-page timing summaries. The failure denominator includes every scheduled attempt.

## 7. Metric dictionary

| Metric | Start and end | Unit | Source and cautions |
|---|---|---|---|
| RTT | A packet/probe and its corresponding response/ACK, as defined by the collector. | ms | Record collector, path, direction and sampling; emulated delay is not RTT. |
| Client secure-ready time | Start of transport establishment to client readiness to send an ordinary encrypted HTTP request. | ms or s | Validate event mapping for each implementation. Mark unavailable if the event cannot be measured. |
| TCP connect time | Client timing start to TCP connect completion, per client definition. | s | A transport-only component; report alongside a separately defined TLS event where available. |
| TTFB | Declared client timing start to first response byte for a named request. | s | Record DNS, connection reuse, redirects, protocol and client timing definition. |
| Page/resource completion | Workload start to the completion of the specified resources. | s | Define concurrency, cache, completion event and handling of failures. |
| Failure / timeout count | Unsuccessful or incomplete attempts / total attempts. | count and rate | Keep failed runs and resource-level failures separately. |
| Resource cost | Declared process/container CPU and memory over a defined interval. | CPU time or %, MiB | Optional until collection point and normalization are fixed. |

For the single-resource `curl` comparison, record at minimum `http_version`, `response_code`, `ssl_verify_result`, `time_namelookup`, `time_connect`, `time_appconnect`, `time_starttransfer`, and `time_total`. These are cumulative client-reported fields in seconds where applicable. `time_starttransfer` is the client-reported first-byte timing; the curl manual describes `time_connect` as TCP connection completion, so do not treat it as a validated QUIC handshake duration. Record the installed backend and verify the meaning and availability of `time_appconnect` for that build before equating it to the common secure-ready metric. [curl write-out documentation](https://curl.se/docs/manpage.html#-w)

For a single request without redirects, all timing fields start at curl's transfer start: `time_namelookup` ends at name-resolution completion; `time_connect` at TCP connection completion as defined by curl; `time_appconnect` at the client-reported secure handshake completion; `time_starttransfer` at the first received response byte; and `time_total` at transfer completion. These are cumulative seconds, not independent phase durations. `--resolve` supplies the destination address, so the DNS field is not a measurement of an external DNS lookup. `ssl_verify_result=0` is accepted only when verification was enabled and curl exits successfully; never use `-k`.

Illustrative output schema below uses placeholders, not observations. The runner adds the URL, run ID, exit status and requested mode to each row:

```text
run_id=<id> url=https://h3.lab.test:8443/ requested=http2 version=2 status=200 verify=0 dns=<s> connect=<s> secure=<s> ttfb=<s> total=<s> exit=<code>
run_id=<id> url=https://h3.lab.test:8443/ requested=http3-only version=3 status=200 verify=0 dns=<s> connect=<backend-field> secure=<backend-field> ttfb=<s> total=<s> exit=<code>
```

If a fallback-capable `--http3` request reports `version=2`, label it HTTP/2 fallback and exclude it from the strict HTTP/3 timing group. Never interpret a zero or unavailable timing as a measured zero-duration QUIC handshake.

Report median and range for completed runs, plus completed/attempted counts and failure counts. For each metric and condition, show **P1 median − B0 median** with units; optional relative difference uses the nonzero B0 median as denominator. With five repetitions, avoid presenting a precise p95 or a strong tail-performance claim.

## 8. Packet capture and decryption

1. Start capture at the documented interface before each workload. Record capture point, filter, clock source, run ID, protocol, capture start/end, and packet drops reported by the capture tool.
2. Enable `SSLKEYLOGFILE` only in a client and TLS backend known to support it; verify that relevant secrets are actually written. Configure Wireshark with the matching key log for that run.
3. Identify the UDP/QUIC connection and relevant packets. When decryption succeeds, show the encryption level, frame types, stream identifiers and timestamps that support the explanation.
4. Identify TCP traffic and recovery evidence where observable. Explain that a packet trace alone may not expose when an application consumed buffered bytes.
5. Record what is visible and what remains unavailable. If key logging, decryption or stream identification fails, show the capture outcome, label the mechanism visualization as conceptual and mark the required frame-inspection gate incomplete.

Session secrets are sensitive. Keep key logs outside the repository and any shared artifact bundle, use restricted access, and remove them according to the project's agreed retention policy. Retain sanitized captures and non-secret analysis outputs where appropriate.

## 9. Implementation and reproducibility runbook

### 9.0 Deliverables and build sequence

The following is a binding handoff checklist; status describes the repository at specification revision time, not a successful deployment.

| Deliverable | Required operation and proof | State |
|---|---|---|
| Fixed workload | Generate and verify the 11 local resources and hashes; deploy exact bytes to Caddy. | To be delivered and validated by implementer. |
| Environment lock | Record OS/kernel, image digests, tool versions and curl HTTP/3/TLS backends; provide installation commands and an offline or pinned dependency manifest. Test restore on clean Linux. | Pending. |
| Isolated network | Create named namespaces/veths and addresses from Section 4.1, enable emulator forwarding, install scoped routes; verify both TCP/UDP routes and teardown. Provide idempotent startup and cleanup with ownership checks. | Pending. |
| Caddy + trust | Save and validate Caddyfile, start server, export public lab root CA, install trust in curl and Chromium, validate name and fingerprint, and verify both listeners. Never distribute the CA private key. | Pending. |
| Page collector | Implement the Playwright/CDP contract below, per-run error handling, page deadline, resource/body records and static waterfall generation. | Pending. |
| Runner + scheduler | Implement preflight, seeded paired run schedule, impairment application/reset, run IDs, timeouts, retained logs and safe cleanup on interruption. | Pending. |
| Trace workflow | Pin a curl build whose actual backend passes key-log test; retain pcap metadata and a Wireshark decode record for a 1-RTT STREAM frame. | Pending. |
| Analyzer + acceptance checks | Read raw artifacts, check all gate assertions, compute summaries and regenerate the report plots; test against synthetic pass and failure fixtures. | Pending. |
| Reproduction | Give a clean-machine sequence, outputs, exit codes and troubleshooting; verify a second operator can reproduce a nonzero-loss paired comparison and QUIC decode. | Pending. |

Implement in order: workload → isolated network and server → CA and protocol preflight → curl capture/decode → browser collector and page validation → netem pilot → frozen paired schedule → analyzer and presentation. Stop a downstream stage if its preflight fails. This document is the implementation specification; the demo and its validation are deliverables to be produced by the implementer.

**Collector interface to implement:** accept `--run-id`, `--url`, `--protocol h2|h3`, `--manifest`, `--timeout-ms`, and `--out-dir`. Exit 0 only for a complete valid page; return a documented nonzero code otherwise and always emit `result.json`. Emit `requests.jsonl` with `run_id`, `request_id`, `url`, `protocol`, `status`, `request_ts`, `headers_ts`, `finish_ts`, `bytes`, `body_sha256`, `failure_reason` and `clock_id`; missing values are JSON null, not zero. `result.json` records start/end timestamps, completion seconds only for valid complete pages, expected/observed resource counts, outcome and failed checks. Preserve raw CDP events; a verifier checks per-request timestamp ordering, all manifest URLs are unique, body hashes/status/protocols match, no required resource timed out and completion uses the declared CDP boundaries. Store the browser version, flags and trust validation with each run. This interface is a requirement, not an existing executable.

**Required handoff structure.** The implementer may choose a language and internal layout, but the delivered repository must provide these entry points and their documented equivalents:

| Entry point | Input | Required output or behavior |
|---|---|---|
| `setup` | Version lock, isolated host prerequisites, namespace names. | Creates only project-owned resources; writes an ownership/state record and exits nonzero on collision or unavailable dependency. |
| `preflight` | Server URL, CA, manifest and topology state. | Runs the protocol, workload, qdisc and decryption gates; emits `acceptance.json` and actionable failure reasons. |
| `run` | Frozen scenario schedule, stack, run ID and output directory. | Produces one immutable run directory, even for timeout or failure, and resets only resources it owns. |
| `analyze` | Frozen manifest, schedule and run ledger. | Produces waterfall, summary tables and scorecard linked to source run IDs; excludes warm-ups from reported summaries. |
| `cleanup` | The ownership/state record. | Stops owned processes and restores or removes owned lab resources; repeated cleanup is safe and must not touch unowned interfaces, processes or namespaces. |

The handoff README must list exact commands to install dependencies, launch each entry point, inspect outputs and stop the lab. It must distinguish commands requiring privileges from unprivileged commands. Do not silently install CA trust system-wide: document the isolated client trust store, how its public root is provisioned and how it is removed. If setup cannot guarantee scoped cleanup, fail before changing host networking. The implementer selects compatible versions during a pilot, then supplies an immutable version lock and evidence of a clean-environment install; the specification does not claim a particular version combination has already passed.

**Recorded-data contracts.** Save `schedule.json` before collection with experiment ID, frozen manifest hash, seed and an ordered list of scenario, impairment, stack, repetition and warm-up/recorded status. Each `run_id` is unique, and each scheduled recorded run produces exactly one ledger row, including timeout, setup failure, interruption or wrong protocol. A ledger row contains `experiment_id`, `run_id`, `pair_id`, `order`, `scenario`, `stack`, configured delay and loss with direction, attempted/actual protocol, start/end with clock identity, outcome, failure reason, and paths to raw measurements. Keep each warm-up distinguishable from a recorded attempt. Represent missing measurements as null; report raw units and do not replace a failed run with a subsequent successful run under the same ID.

For S3, freeze the protocol and load per batch, create a separate isolated browser context/process per client according to the validated runner policy, record release and per-client start timestamps, and record launch skew. A batch completes only when all planned clients complete the workload before the deadline; otherwise retain individual outcomes and mark the batch incomplete. Report client-level counts separately from batch-level completion, and predeclare whether latency summarizes completed clients or batch completion. Do not treat the 11 resources within a page as independent repetitions.

**Result and acceptance schemas.** Each gate result in `acceptance.json` includes `gate_id`, `status` (`PASS`, `FAIL`, or `INCOMPLETE`), `run_id` where applicable, `checks`, `artifact_paths`, `tool_versions`, and `reason`. `INCOMPLETE` means evidence or a required implementation is unavailable; `FAIL` means a completed check violated its acceptance condition. The overall status is `PASS` only when every required gate is `PASS`. The scorecard states for each stack and condition: attempts, completions, failures, median and range of valid completion times, P1 median minus B0 median, units and included run IDs. Leave a contrast unavailable if either stack lacks a valid median; never replace unavailable data with zero.

**Implementation-level acceptance examples:** a run requested as `h3` that reports `h2` fails the protocol check even if the page displays correctly. A page with 10 matching resources and one timeout is an incomplete attempt even if a browser load event fires. A capture showing only QUIC Initial packets, or a key log from a different run, fails the frame-inspection gate. A display with a pre-recorded run must show its original run ID and `RECORDED` status. Each example must be covered by a negative test and retain a traceable reason.

**Evidence required for each gate:**

| Gate | Required artifact | Pass rule |
|---|---|---|
| Server and trust | Validated Caddyfile, version, listener evidence, public CA fingerprint, and one H2/H3 response record each. | Same named HTTPS URL and body hash; both status 200, expected negotiated version, successful certificate verification and exit 0. |
| Curl comparison | Raw stdout/stderr, exit status, run ID, URL, requested and actual version, all Section 7 fields, and connection-state evidence. | Both strict modes complete against the same resource; timings have documented units/boundaries, and any unsupported common secure-ready measure is labeled unavailable. |
| Loss and page | Frozen workload and hashes, scenario, qdisc snapshots, per-resource records and generated waterfalls for a B0/P1 pair. | Both stacks traverse the declared impaired path; the selected nonzero impairment is visible in applied configuration; outcomes, failures and teardown are recorded. No fixed win percentage is required. |
| QUIC frames | Capture metadata, private key-log verification and sanitized Wireshark screenshot or exported frame details for the matching run. | A decrypted 1-RTT STREAM frame, packet number, timestamp and stream ID are visible; the request's HTTP version is 3. The private key log stays outside the shared package. |
| Reproducibility | Frozen schedule, environment lock, append-only ledger, analysis script, generated figures and an operator runbook. | A second operator can rebuild a scorecard from retained data and repeat the required gates on the documented Linux environment. |

For the loss gate, a nonzero qdisc drop delta is evidence of qdisc drops during the test interval, not proof of a particular lost stream or exact realized loss percentage. Capture and timestamp any additional evidence needed for a mechanism claim. If no loss occurs during a short random-loss sample, retain the result and, in a separate preflight check, send sufficient test traffic to establish that the configured impairment can drop packets; do not silently replace recorded trials.

**Default schedule to implement:** for each frozen condition use one unrecorded warm-up per stack, then five recorded B0/P1 pairs. Choose a fixed seed (for the initial implementation `20261210`), randomize order within each pair, and save the generated schedule before starting. Use S1 delays 0/50/100 ms, S2 loss 0/1/3% at 50 ms egress delay, and S3 loads 1/4/8/16 clients at the reference profile as the initial pilot. Freeze the final schedule after the pilot; predeclare any deviations before recorded attempts. Use a provisional 30 s page deadline and freeze the final value before recording. S3 starts a batch with a documented barrier and stores each client's outcome; the batch, not each embedded request, is the experimental unit. Five pairs support descriptive medians and ranges only.

**Automated acceptance suite to implement:**

1. `workload`: check exactly 11 manifest entries, paths, byte counts and hashes, and reject a deliberately changed file.
2. `network`: verify namespace names, routes and both transport listeners, snapshot the dedicated qdisc, apply and inspect a nonzero impairment, restore it, and confirm restoration even on interruption.
3. `protocol`: request the same path with `--http2` and `--http3-only`, requiring exit 0, status 200, enabled certificate validation, reported versions 2 and 3 and manifest-matching bodies. Test `--http3` separately and classify fallback.
4. `collector`: verify all 11 outcomes in both modes and use fixtures to reject missing resources, wrong protocol, cache hits, wrong hashes, timeouts and missing timestamps.
5. `trace`: require a nonempty per-run key log, matching capture, verified HTTP/3 request and decoded 1-RTT STREAM frame with stream ID and packet reference. Never export the secret in the artifact bundle.
6. `analysis`: recompute medians, ranges, P1-minus-B0 and completion/attempt counts from a fixture containing successes and failures; check that all displayed values map to run IDs.
7. `handoff`: execute the five-minute storyboard from saved evidence and demonstrate cleanup plus reproduction on a clean Linux environment. No performance direction is a pass condition.

The suite must output one machine-readable `PASS`, `FAIL`, or `INCOMPLETE` result per gate, with command, software versions, artifact path and reason. The overall demo is ready only when every required gate passes against the real testbed; a local workload verifier proves only gate 1's local-file checks.

The project currently defines the following sequence; replace each operation with the **actual tested commands**, expected output, timeout and rollback after the environment is built.

1. **Reset:** restore the declared network configuration, client cache/connection state and server state; record the reset outcome.
2. **Validate:** load the scenario manifest; verify server health, trusted certificate, HTTP/2 and HTTP/3 support, selected interface, workload hashes and output directory.
3. **Start collection:** start capture and timing/resource logs, label the experiment and run, and verify collector health.
4. **Run first stack:** execute the scheduled B0 or P1 case, recording negotiated protocol, timings, resource outcomes and exit status.
5. **Reset and run second stack:** restore the same declared state and execute the paired case in the randomized order.
6. **Analyze:** compute statistics and charts from retained raw outputs; include failures and completed/attempted counts.
7. **Verify:** trace every visible value to a raw record, verify manifest and run IDs, and record any incomplete scenario.

Actual versions, setup commands, interface-specific `tc` commands, rollback, permissions, output paths and expected exit codes are **pending implementation**. Avoid modifying a shared or unknown network interface; resolve and document the test interface before applying an impairment.

### 9.1 Command templates for implementation and validation

The following examples are **unexecuted templates**, not verified results. Replace the angle-bracket fields with the isolated testbed's actual values. A fresh process and declared cache/session policy are required for each recorded attempt. Save stdout, stderr, exit code and run ID separately. Consult the installed tool's help and pin its version before finalizing the runbook.

Run the client inside the isolated topology with proxies disabled for `h3.lab.test`; record proxy settings, name resolution and routes. A fresh curl process with no saved session file or shared session cache supplies the proposed cold-start policy; confirm a full handshake from trace or endpoint logs for each measured S1 request. The page collector must capture all required bodies before they are evicted and fail explicitly if a body, timestamp or protocol cannot be retrieved. Use local monotonic CDP timestamps for the waterfall and a validated clock mapping before linking them to packet timestamps.

```bash
# Read-only capability/configuration checks
caddy version
curl -V
caddy validate --config <path-to-Caddyfile>
tc -s qdisc show dev <isolated-server-to-client-egress>
```

```bash
# Single-resource comparison; <lab-ca.pem> is the trusted laboratory CA certificate.
# The --resolve mapping keeps the TLS name while targeting the test server address.
curl --http2 --cacert <lab-ca.pem> --resolve h3.lab.test:8443:<server-ip> \
  -o /dev/null -sS -w 'version=%{http_version} status=%{response_code} verify=%{ssl_verify_result} dns=%{time_namelookup} connect=%{time_connect} secure=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n' \
  https://h3.lab.test:8443/

curl --http3-only --cacert <lab-ca.pem> --resolve h3.lab.test:8443:<server-ip> \
  -o /dev/null -sS -w 'version=%{http_version} status=%{response_code} verify=%{ssl_verify_result} dns=%{time_namelookup} connect=%{time_connect} secure=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n' \
  https://h3.lab.test:8443/
```

The strict HTTP/3 command is the measurement gate. A separate `--http3` run may demonstrate the assignment's fallback-capable option, but its actual `http_version` determines how the result is classified. HTTP/2 negotiation also requires checking the output. The timing commands measure the named HTML request; the page workload uses the selected browser or multi-resource client separately.

For the assignment's explicit `--http3` option and a body-integrity check, use a separate fresh request for each protocol; these example paths must be replaced with run-specific paths. Save stdout, stderr and exit codes with the corresponding run IDs. Compare each resulting hash to the frozen `/index.html` manifest entry, and compare the two bodies. A successful hash comparison does not substitute for certificate and HTTP-version checks.

```bash
curl --http2 --cacert <lab-ca.pem> --resolve h3.lab.test:8443:<server-ip> \
  -o <h2-body> -sS -w 'version=%{http_version} status=%{response_code} verify=%{ssl_verify_result} connect=%{time_connect} ttfb=%{time_starttransfer}\n' \
  https://h3.lab.test:8443/index.html
curl --http3 --cacert <lab-ca.pem> --resolve h3.lab.test:8443:<server-ip> \
  -o <h3-body> -sS -w 'version=%{http_version} status=%{response_code} verify=%{ssl_verify_result} connect=%{time_connect} ttfb=%{time_starttransfer}\n' \
  https://h3.lab.test:8443/index.html
sha256sum <h2-body> <h3-body>
```

The second command meets the HTTP/3 verification gate only if it reports version 3 and all other checks succeed. Use the earlier `--http3-only` command for strict repeated measurements; a fallback result remains a separately labeled observation.

For S2, first inspect and record the qdisc on the **dedicated test interface**. The operator installs the validated `netem` configuration for the frozen delay and random-loss level, checks it with `tc -s qdisc show`, runs both stacks, then restores the recorded original state and verifies restoration. Since root-qdisc changes can replace existing policy, the final runbook must include commands and rollback validated for the exact isolated topology; do not apply a generic replacement command to an unknown or shared interface. Netem's documented `loss random` model applies an independent loss probability to outgoing packets. [tc-netem manual](https://man.archlinux.org/man/tc-netem.8.en)

Snapshot qdisc counters immediately before and after each run; save the difference in packets and drops together with the interface name and qdisc configuration. A positive drop delta shows qdisc drops during the interval but can include causes other than the configured random-loss model, including queue overflow. It does not identify which protocol packet was dropped. For a defensible observed loss fraction, instrument ingress and egress at that same impairment point with validated packet matching and capture-drop accounting; declare it unavailable if the denominator or matching is unreliable. Do not equate the configured 1% with an observed 1% in a short run.

For a disposable network namespace whose dedicated egress has been verified to have no configured root policy requiring restoration, the following illustrates the S2 50 ms / 1% candidate. Run on the emulator in that namespace; confirm direction and pre-state first. If `add` fails, stop and inspect the existing qdisc. Record commands, counters and exit status; compare the post-delete state with the saved pre-state.

```bash
tc -s qdisc show dev <isolated-egress>
sudo tc qdisc add dev <isolated-egress> root netem delay 50ms loss random 1%
tc -s qdisc show dev <isolated-egress>
# Run and retain the paired page workloads here.
sudo tc qdisc del dev <isolated-egress> root
tc -s qdisc show dev <isolated-egress>
```

For the trace gate, start a capture on the validated interface before the request; set `SSLKEYLOGFILE` for a verified supporting client/backend, then configure Wireshark's TLS key-log preference with that run's private file. Validate capture/decryption by recording one packet reference, timestamp and decoded QUIC frame type. Document exact capture and Wireshark steps, paths and expected outputs after testing the chosen client. Never include the secret key-log file in the shared artifact package.

The reference trace client is the same Linux `curl --http3-only` build used above, compiled with an HTTP/3 backend and TLS library that actually write usable secrets. Record `curl -V` and the backend versions. Its acceptance test is empirical: verify a new nonempty key file, successful version 3 request and a decrypted 1-RTT STREAM frame from the matching capture. If the selected build fails any check, select and document a key-log-capable build and rerun the gate; an environment variable by itself is not proof of support.

For example, run the capture in one terminal on the validated client-facing interface, and stop it after the request has completed. In another terminal use a fresh private key-log path for this run:

```bash
sudo tcpdump -i <capture-interface> -s 0 -w <run.pcap> 'udp port 8443'
```

```bash
umask 077
SSLKEYLOGFILE=<private-run.keys> curl --http3-only --cacert <lab-ca.pem> \
  --resolve h3.lab.test:8443:<server-ip> -o /dev/null -sS -w 'version=%{http_version} status=%{response_code}\n' \
  https://h3.lab.test:8443/
```

In Wireshark, open the capture and select the matching file under **Preferences → Protocols → TLS → (Pre)-Master-Secret log filename**. Confirm that the key file is nonempty and the request reports HTTP/3, then locate a decrypted 1-RTT STREAM frame and record packet number, timestamp and stream ID. Initial packets alone do not establish that the session key log successfully decrypted application traffic. Backend key-log support and UDP-port dissection must be verified on the selected versions; document any necessary QUIC decode-as setting.

## 10. Artifact package and scorecard

```text
artifacts/<experiment-id>/
  manifest.yaml           # settings, software, workload, seed, metric boundaries
  environment.txt          # environment and tool versions
  workload/manifest.*      # resource URLs, sizes, hashes
  ledger.csv               # one row per attempted run
  b0/<run-id>/             # HTTP/2 timings, outcome, logs, capture
  p1/<run-id>/             # HTTP/3 timings, outcome, logs, capture
  network/                 # applied settings, direction, validation and reset evidence
  analysis/                # analysis code, generated figures and tables
  scorecard.md             # measured comparison, failures and limitations
  README.md                # exact reproduction steps and artifact index
```

Keep session secrets outside this package. The ledger is append-only: a rerun receives a new ID, and failed/invalid runs retain their reason.

| Scenario | Metric + unit | B0 median / range | P1 median / range | Δ | Complete / attempted | Condition + artifact | Interpretation |
|---|---|---|---|---|---|---|---|
| S0 | Pending measurement | — | — | — | — | — | — |
| S1 | Pending measurement | — | — | — | — | — | — |
| S2 | Pending measurement | — | — | — | — | — | — |
| S3 | Pending measurement | — | — | — | — | — | — |
| S4 (optional) | Pending measurement | — | — | — | — | — | — |

Each plotted or displayed value must identify its metric definition, protocol, scenario, run count and raw source. A peer should be able to regenerate at least one comparison from the package; document any replay failure.

## 11. Presentation safeguards and readiness

| Situation | Response |
|---|---|
| HTTP/3 fails or falls back | Show negotiated protocol and error; record the failed run and explain the path or configuration condition. |
| Key logging or decryption unavailable | Show the packet capture and its visibility limits; use a clearly labeled conceptual diagram for encrypted internals. |
| The live run is slower or fails | Keep the result and logs; explain the observed outcome and use a labeled recording only as a fallback. |
| HTTP/3 is slower under a scenario | Present the actual difference and resource/failure context; discuss plausible causes as hypotheses. |
| Results are incomplete | Mark them pending; show only validated functionality and artifacts. |

Before presenting, verify the resource manifest and server certificate, both actual protocol versions, the selected impairment interface and reset procedure, client timing definitions, browser/resource logging, packet capture, permissions, the manifest and run ledger, and the fallback recording. Confirm that the five-minute sequence fits after precomputation. A result is ready to present when its conditions, measurements and evidence can be inspected and its outcome is stated accurately.

### 11.1 Demonstration acceptance matrix

| Check | Observable acceptance evidence | Status before implementation |
|---|---|---|
| Same page and stacks | Matching resource manifest/hashes; certificate validation; actual HTTP/2 and HTTP/3 negotiated versions. | Pending |
| Comparable connection timing | Fresh-connection policy, metric start/end, client field mapping and a capture linked to each run. | Pending |
| Controlled loss | Recorded `tc` configuration, interface and direction; S2 outcomes and per-resource records for both stacks. | Pending |
| Interpretable visual | Each waterfall row and event points to a real artifact; replay and conceptual states are labeled. | Pending |
| QUIC inspection | Capture plus verified key-log support and a decrypted 1-RTT STREAM frame linked to its run and packet; visibility limitation alone means incomplete. | Pending |
| Repeatability | Warm-up, paired randomized order, a fixed schedule of at least five recorded attempts per protocol/condition, median/range and all attempts and failures. Incomplete summaries and additional batches remain visible. | Pending |
| Fair verdict | Reported metric, units, workload, complete/attempted counts, observed difference and limitations. | Pending |

These checks assess readiness and evidence quality; they do not set an expected winner. Set any numerical performance target before the recorded experiment, with a rationale and a documented metric. The single live run is evaluated as a demonstration of the procedure, while the separately prepared scorecard summarizes the repeated runs.

## 12. Closing statement template

> For **[scenario and workload]**, across **[completed/attempted runs]**, the median **[metric, unit]** was **[B0 value]** for HTTP/2 and **[P1 value]** for HTTP/3, a difference of **[P1 − B0]**. The trace shows **[directly observed event]**. The comparison applies to **[testbed and implementation]**; the principal observed limitation or trade-off was **[measured or documented limitation]**. Evidence: **[experiment ID and artifact path]**.

