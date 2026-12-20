# UDP blocking: ten trials per condition

The follow-up ran on WSL2 kernel 6.6.87.1, with curl 8.14.1 and Caddy 2.6.2, using `python3 demo/udp_evidence_experiment.py --output <new-dir> --curl /opt/comnet-lab/curl-h3 --repeats 10` as root. Each trial stores response checks, iptables counters and tshark-extracted packet events. Strict blocked trials have no response body. The UDP-first-to-TCP-SYN interval denotes the start of the TCP branch at the client capture.

Part of this batch overlapped with other measurements on the same host; host scheduling and resource contention may affect timing. Conditions ran in a fixed order. See results.json and each trial folder for raw evidence. captures.zip preserves all per-trial captures.
