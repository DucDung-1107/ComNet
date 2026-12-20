# Curl and Caddy CPU: ten pairs

This follow-up used WSL2 kernel 6.6.87.1, curl 8.14.1 and Caddy 2.6.2. Ten alternating-order pairs transferred the same synthetic 16 MiB file over the isolated veth path. Every transfer passed HTTP version, status, TLS verification and SHA-256 checks. Curl CPU is GNU time user plus system CPU, including process startup and file output. Caddy CPU is the difference in process user plus system ticks over each curl invocation. See environment.json and results.json for the original values. The large observations in pairs 9 and 10 are retained.

Reproduce from the repository root on Linux after demo/README.md setup:

```bash
sudo python3 demo/cpu_server_experiment.py --output /tmp/comnet-cpu-new --curl /opt/comnet-lab/curl-h3 --pairs 10
```
