# Curl client CPU experiment

This separate experiment ran on Ubuntu WSL2 kernel 6.6.87.1; the original page experiment used kernel 6.6.87.2. `environment.json` records curl and Caddy versions. Five alternating-order pairs download a synthetic 16 MiB file over an isolated, unimpaired veth network. GNU time records user and system CPU for the single curl process, including startup, TLS, protocol handling and local file output. The downloaded file is validated by SHA-256, HTTP version, status and certificate result.

All ten transfers completed and passed these checks. Total curl CPU (user + system) was 0.03–0.05 s (median 0.04 s) for HTTP/2 and 0.07–0.11 s (median 0.09 s) for HTTP/3. GNU time reports each CPU component to 0.01 s. Five observations, a synthetic file, local virtual links, file I/O and a single implementation limit the conclusion. This does not measure server CPU, browser page-load CPU, or isolate protocol cost.

Reproduce on Linux after the prerequisites in `demo/README.md`:

```bash
sudo python3 demo/cpu_experiment.py --output /tmp/comnet-cpu-new --curl /opt/comnet-lab/curl-h3
```

The output directory must not exist. `results.json` holds each measurement and correctness checks; no session keys are retained.
