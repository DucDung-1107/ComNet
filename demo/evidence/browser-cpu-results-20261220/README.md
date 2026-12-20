# Browser and server CPU on page retrieval

Five alternating pairs load the same 11-resource page using fresh Chromium instances, once via HTTP/2 and once via HTTP/3, on the isolated WSL2 lab path without netem. All ten runs passed collector checks for protocol, status, body hashes, and deadline; individual resources.json files contain evidence.

For each collector invocation the script samples /proc descendants whose process name contains chrome or headless, adds the maximum observed user+system CPU ticks for each PID, and measures Caddy process CPU ticks before and after the invocation. The 2ms sleep is the minimum between scans; actual scanning time varies. Short-lived children or ticks after a final sample may be missed; these are approximate process CPU totals, including browser startup and teardown, and Caddy may perform background work. Measurements do not isolate CPU spent only during navigation. Both endpoints ran on the same WSL2 host; samples are coarse (clock ticks) and only five pairs.

Chromium sampled CPU: HTTP/2 median 0.59 s [0.45, 1.06]; HTTP/3 median 0.59 s [0.51, 0.64]. Caddy process CPU: HTTP/2 median 0.02 s [0.02, 0.05]; HTTP/3 median 0.05 s [0.04, 0.08]. Page time CDP median 43.06 ms [31.98, 74.72] and 55.11 ms [46.93, 69.77], respectively.

Reproduce on Linux with the setup in demo/README.md, Playwright Chromium installation, and curl HTTP/3 support: `sudo PLAYWRIGHT_BROWSERS_PATH=/root/.cache/ms-playwright /opt/comnet-lab/browser-alt/bin/python demo/browser_cpu_experiment.py --output /tmp/browser-cpu-new --curl /opt/comnet-lab/curl-h3`. The browser path and venv must match the installation.
