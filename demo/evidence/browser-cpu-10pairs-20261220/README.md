# Browser and server CPU: 10 pairs

A separate WSL2 run with ten alternating-order pairs retrieves the same 11-resource page using fresh Chromium instances on an isolated veth path without netem. All 20 attempts passed the collector's protocol, status, hash and deadline checks; the per-run resources.json files preserve the evidence.

The script scans /proc for Chromium descendants and sums the maximum observed user+system CPU ticks per PID. Sampling uses a minimum 2 ms sleep plus variable scan time, so short-lived processes and final ticks can be missed. Browser totals include startup and teardown. Caddy CPU is the change in process user+system ticks over the collector invocation and can include background work. Both use coarse clock ticks; both endpoints share one WSL2 host. These CPU measurements cover the collector interval, while page time is the CDP request-to-completion interval.

Chromium CPU median [range]: HTTP/2 0.475 [0.25, 0.72] s, HTTP/3 0.43 [0.30, 0.66] s. Caddy CPU: 0.02 [0.01, 0.04] s and 0.03 [0.02, 0.08] s. CDP page time: 36.0065 [23.768, 65.422] ms and 44.8375 [31.235, 71.183] ms.

Reproduce after the setup in demo/README.md: `sudo PLAYWRIGHT_BROWSERS_PATH=/root/.cache/ms-playwright /opt/comnet-lab/browser-alt/bin/python demo/browser_cpu_experiment.py --output /tmp/browser-cpu-new --curl /opt/comnet-lab/curl-h3 --pairs 10`. Use the appropriate browser cache and venv paths for the local installation.
