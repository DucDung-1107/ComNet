# Client and server CPU on a synthetic transfer

Separate WSL2 run using `cpu_server_experiment.py`, Caddy 2.6.2 and curl 8.14.1. Five alternating pairs transfer the same 16 MiB synthetic file on an isolated veth path. Every transfer passes HTTP version, HTTP 200, TLS verification and SHA-256 checks. GNU time records curl process user plus system CPU. Server CPU is the delta of Caddy process `/proc/<pid>/stat` user plus system ticks, sampled immediately before and after each curl invocation; this process-wide interval can include unrelated background work. Both methods have coarse tick/0.01 s resolution.

HTTP/2 curl median 0.08 s (0.06–0.09); HTTP/3 curl median 0.13 s (0.11–0.19). Caddy HTTP/2 median 0.11 s (0.08–0.12); Caddy HTTP/3 median 0.28 s (0.24–0.42). Five runs per protocol; local file output, host scheduling and test path affect measurements. Chromium was unavailable in this environment and is not included.

Reproduce on Linux with prerequisites from demo/README.md: `sudo python3 demo/cpu_server_experiment.py --output /tmp/comnet-cpu-server-new --curl /opt/comnet-lab/curl-h3`. Results and environment are in adjacent JSON files.
