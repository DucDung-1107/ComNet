# UDP-blocking experiment

Run separately from the 2026-12-15 measurement: Ubuntu WSL2 kernel 6.6.87.1 (the earlier run used 6.6.87.2). `environment.json` records curl and Caddy versions and the impairment. The rule drops UDP destination port 8443 only in the isolated emulator namespace; TCP is unaffected. Each condition uses three requests with an eight-second deadline and certificate verification enabled.

With UDP available, both curl modes returned HTTP/3 and status 200 in 3/3 trials. With UDP blocked, `--http3-only` timed out in 3/3 (exit 28, median 8.003543 s); `--http3` returned HTTP/2 and status 200 in 3/3, with median total transfer time 55.285 ms. This is total transfer time, not an isolated fallback delay. The sample is small and on a virtual lab path. No packet trace or body hash was collected for this additional test.

Reproduce from the repository root on Linux with the lab prerequisites in `demo/README.md`, root privileges and curl advertising HTTP2 and HTTP3:

```bash
sudo python3 demo/udp_block_experiment.py --output /tmp/comnet-udp-new --curl /opt/comnet-lab/curl-h3
```

The output directory must not already exist. `results.json` records native curl outputs, command arguments and failure messages. The temporary CA path in recorded commands is generated per run and removed during cleanup.
