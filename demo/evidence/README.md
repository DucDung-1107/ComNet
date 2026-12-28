# Recorded experiments

Run `python demo/launch_showcase.py` from the repository root to open the main experiment in the current player, or extract [wsl2-20261215.zip](wsl2-20261215.zip) and open `wsl2-20261215/index.html` as it was recorded. The archive also includes `handoff-wsl2-20261215/index.html`, a six-attempt replay from a clean checkout of the demo on the same WSL2 host. The [runbook](../README.md) has setup, reproduction and Wireshark steps.

The main experiment recorded 110 attempts and 22 excluded warm-ups. All 110 recorded attempts completed. Within each condition and stack, the five attempts contribute medians and observed ranges. The sign of the difference is HTTP/3 minus HTTP/2.

| Condition and metric | HTTP/2 median | HTTP/3 median | Difference |
| --- | ---: | ---: | ---: |
| S1 +50 ms, TTFB | 183.27 ms | 123.72 ms | −59.55 ms |
| S1 +100 ms, TTFB | 322.09 ms | 220.41 ms | −101.68 ms |
| S2 +50 ms, 0% loss, page | 513.92 ms | 423.96 ms | −89.96 ms |
| S2 +50 ms, 1% loss, page | 591.42 ms | 643.21 ms | +51.79 ms |
| S2 +50 ms, 3% loss, page | 2237.01 ms | 2812.31 ms | +575.30 ms |

Both outputs include the workload manifest, software versions, schedule, raw timings, resource outcomes, per-attempt qdisc configuration and decoded trace fields. To rebuild the summary after extraction, use `python demo/analyze.py /path/to/wsl2-20261215` from the checkout. `analysis/summary.json` identifies the runs included in every timing value. `validation.json` records seven acceptance gates. The handoff and SIGTERM drill results are in `analysis/handoff.json` and `network/interruption-check.json`.

The archive includes selected full pcaps for S0 curl, the S1 +50 ms curl pair, the S2 1% loss page pair and the fallback-capable curl check. The Windows workspace's full run under `demo/artifacts/wsl2-20261215/` retains every pcap and associated capture log. The archive excludes session keys and private CA material. For interactive decryption, obtain a new capture and matching private key log with the runbook. The archived S0 P1 example already contains a Wireshark/TShark export of a decrypted 1-RTT STREAM frame.

## Fresh live-demo check

Extract [live-check-20261220.zip](live-check-20261220.zip) to inspect six completed live attempts, seven passing validation gates, the interruption drill and the automated player replay. The archive includes the corresponding captures.
