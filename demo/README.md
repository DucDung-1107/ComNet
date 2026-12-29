# QUIC / HTTP/3 lab

The lab serves one HTTPS page through HTTP/2 over TCP and HTTP/3 over QUIC. It measures fresh connections with curl, page delivery with Chromium, and the effects of server-to-client delay and packet loss with Linux `tc netem`. Open the generated `index.html` to replay the run pairs, inspect captured events and trace each scorecard number to the attempt ledger.

The implementation follows [the assignment](../doc/đề.md) and [the demo specification](../doc/report/demo_showcase_spec.md). [Recorded evidence](evidence/) accompanies report section 5.

## Open the recorded presentation

From the repository root on Windows or Linux, run:

```bash
python demo/launch_showcase.py
```

The launcher extracts the bundled experiment into a new `demo/artifacts/showcase-*` directory, rebuilds the player with the current interface, and opens it in the default browser. Run with `--no-open` to print the generated page path without opening the browser. The page works offline.

HTTP/2 is above the line and HTTP/3 below it, except in 5 Packets, where both halves show the same HTTP/3 run. After the opening there are six scenes:

| Scene | What it shows |
| --- | --- |
| 1 Reference | One page load per protocol on a clean link, file by file. The runs with 1, 4, 8 and 16 clients are here too. |
| 2 Delay | The round trips before the first byte, with 0, 50 or 100 ms of added delay. |
| 3 Loss | Page loads at 50 ms of delay with 0, 1 or 3% configured loss. |
| 4 Recovery | The separate pilot, captured on both sides of the link: which images wait when packets get lost. |
| 5 Packets | One HTTP/3 capture, read without and with the session keys. |
| 6 Verdict | Every pair on one scale, and all medians. |

Select a setting and a pair under the picture, then play the replay. The two runs of a pair were recorded one after the other. The player says so, draws each run from its own start, and shows how much the replay is slowed down. **Evidence** opens the records behind a scene with links to the retained files. Select a file, a client, a packet or a median to inspect that one.

| Key | Action |
| --- | --- |
| Page Down | Play, jump to the end, then open the next scene. In 6 Verdict: the next group of settings. While **Evidence** is open: read on, then close it. |
| Page Up | Go back to the start of the replay, then to the previous scene with its result, and finally to the opening. In 6 Verdict: the group before. While **Evidence** is open: read back. |
| 1–6, 0 | Open a scene, or the opening |
| Space | Play or pause. In 6 Verdict: the next group of settings. |
| ←, →, Home, End | Move in time, to the start or to the end. In 5 Packets the arrows go packet by packet, in 6 Verdict group by group. |
| P | Next pair |
| E | Open and close **Evidence**. Esc closes it too. In Firefox and Safari, the first Esc in full screen only leaves full screen. |
| F | Full screen |

A presentation remote sends Page Down and Page Up, so it can run the whole talk. The replay after **Start** begins by itself, and so does one that you open with a bar in **6 Verdict**. If the system has animations switched off, both wait for Page Down or **Play** like the others.

## Implementation and verification plan

| Stage | Work and acceptance evidence |
| --- | --- |
| 1. Align scope | Use the numbered LaTeX contents for Results, Discussion and Conclusion. Map the four assignment tasks to the testbed gates. |
| 2. Freeze the lab | Serve one 11-file workload via TLS 1.3 on both transports. Verify the root CA, URL, listeners, file manifest, exact HTTP versions, and an actual decrypted QUIC frame. |
| 3. Pilot and measure | Pilot the reference case and highest concurrency. Freeze S0–S3, the paired schedule and deadline. Keep warm-ups separate and retain every recorded outcome. Verify the isolated qdisc restores after an interrupted attempt. |
| 4. Rebuild and present | Recompute medians and ranges from `ledger.csv`. Verify CDP collection against rejection fixtures and replay a clean live batch, with packet and timing sources available from the player. |
| 5. Deliver | Apply measured results to sections 5–7, rebuild the PDF and check layout and cross-references. Push the branch to the fork and submit a draft PR against the upstream default branch. |

## Linux setup

Use a Linux VM with root access and working network namespaces, veth and `sch_netem`. Ubuntu 24.04 on WSL2 was used for the recorded experiment. The current shell must have access to the Playwright installation and its browser cache. Installing these packages and browsers requires internet access. The benchmark traffic itself stays in the three isolated namespaces.

```bash
sudo apt-get update
sudo apt-get install caddy python3-venv iproute2 iputils-ping ethtool \
  libnss3-tools openssl tcpdump tshark
python3 -m venv demo/.venv
demo/.venv/bin/pip install -r demo/requirements.txt
sudo demo/.venv/bin/playwright install-deps chromium
export PLAYWRIGHT_BROWSERS_PATH="$PWD/demo/.venv/browsers"
demo/.venv/bin/playwright install chromium --only-shell
```

Check that `curl -V` lists **HTTP2 and HTTP3**. The preflight also requires a usable QUIC key log. Debian 13 includes an HTTP/3 build. Ubuntu 24.04's stock curl was missing HTTP/3, so this run used Debian 13's `curl` and libraries via their own dynamic loader on Ubuntu, keeping Ubuntu host libraries intact. These are the Ubuntu x86-64 setup commands for that option. [Debian 13 release notes](https://www.debian.org/releases/trixie/release-notes/whats-new.en.html#_wcurl_and_http3_support_in_curl)

```bash
sudo apt-get install debootstrap
sudo install -d -m 700 /opt/comnet-lab
sudo debootstrap --variant=minbase --include=curl trixie \
  /opt/comnet-lab/debian https://deb.debian.org/debian
sudo tee /opt/comnet-lab/curl-h3 >/dev/null <<'SH'
#!/bin/sh
root=/opt/comnet-lab/debian
exec "$root/lib64/ld-linux-x86-64.so.2" --library-path "$root/usr/lib/x86_64-linux-gnu" "$root/usr/bin/curl" "$@"
SH
sudo chmod 755 /opt/comnet-lab/curl-h3
sudo /opt/comnet-lab/curl-h3 -V
```

For a native HTTP/3 curl, replace `/opt/comnet-lab/curl-h3` below with the absolute path to that executable. The tested versions and operating-system, CPU and memory details are in each experiment's `environment.txt`. Browser flags select the intended stack and the collector verifies what each response negotiated. [Caddy protocol settings](https://caddyserver.com/docs/json/apps/http/servers/protocols/) · [curl options](https://curl.se/docs/manpage.html) · [CDP network events](https://chromedevtools.github.io/devtools-protocol/tot/Network/)

## Run and reproduce

Run from the repo root. Each run needs a new output directory. A bad precondition exits before a trial. A failed recorded trial stays in the ledger and the runner returns 2 after generating evidence. The workload response hashes cover the uncompressed response contents.

```bash
demo/.venv/bin/python demo/workload.py verify
demo/.venv/bin/python demo/validate.py --fixtures-only
sudo --preserve-env=PLAYWRIGHT_BROWSERS_PATH demo/.venv/bin/python demo/run.py pilot \
  --curl /opt/comnet-lab/curl-h3 --output demo/artifacts/pilot
sudo --preserve-env=PLAYWRIGHT_BROWSERS_PATH demo/.venv/bin/python demo/run.py full \
  --curl /opt/comnet-lab/curl-h3 --output demo/artifacts/full
sudo demo/.venv/bin/python demo/validate.py demo/artifacts/full \
  --check-interrupt /opt/comnet-lab/curl-h3
```

`demo/workload.py generate` rebuilds all eight PNGs and the checksum manifest from the versioned site files. A normal reproduction starts from the existing manifest and only verifies it. The full profile predeclares 110 recorded attempts across 11 conditions, plus two warm-ups per condition. S0 runs curl and the browser. S1 measures curl at +0/50/100 ms, S2 measures pages at 0/1/3% configured loss with +50 ms one-way delay, and S3 runs 1/4/8/16 simultaneous fresh browser instances per stack without netem. S3 starts navigation only after all browser instances have been prepared. Its latency observation is the median page time within a complete batch. B0 is HTTP/2 over TCP and P1 is HTTP/3 over QUIC. A run name such as `S2-d50-l1-c1-p01-p1` gives the scenario, the delay in ms, the loss in percent, the number of clients, the pair and the stack. The release timestamps, per-client outcomes, connection IDs and raw event times are available in `resources.json`.

The full profile now checks the strict curl and browser paths, a nonzero loss profile, and QUIC decryption before timing recorded trials. This is written separately under `preflight/`. The published experiment was preceded by separate pilot runs and uses the same timing and page-completion rules.

The emulator creates `emu-client` on its own veth and adds a 5,000-packet netem queue only during impaired attempts. The playbook has no dependency on a host-facing network interface. The runner logs three ICMP probes before each measurement window and saves `qdisc.json` with the applied command, counters and restoration. A positive drop delta is scoped to that measurement window and shows qdisc drops. Its `counter_delta` also counts the packets that passed, so 561 passed and 6 dropped mean 6 lost out of 567. The player shows both numbers. The fixed seed controls comparison order. The loss process itself is stochastic. [tc-netem manual](https://man7.org/linux/man-pages/man8/tc-netem.8.html)

The output contains `manifest.yaml` (JSON-formatted YAML), `schedule.json`, `ledger.csv`, `network/`, `workload/`, `b0/`, `p1/`, `warmup/`, `analysis/`, `hol-case/` (the pilot files behind 4 Recovery), `scorecard.md`, `index.html`, and `validation.json`. In recorded run directories, open `curl/curl.json` for client timing and `page/resources.json` for request timing and body integrity. CDP response-event timestamps may follow the recorded network finish on short transfers and are displayed in the evidence panel. Waterfall widths use only the network request and terminal times. Packet capture timestamps and CDP clocks remain on independent axes. 2 Delay fits the captured trips to curl's clock at moments that both recorded, because the two clocks can run at different speeds. **Evidence** lists the scale. No source in the main experiment maps a QUIC stream ID to a specific browser resource. The pilot behind 4 Recovery maps them from the decoded request headers.

To rebuild the scorecard and viewer in place, run `python demo/analyze.py <experiment>`. On the local full output, every capture link resolves to a pcap. See [the bundled export](evidence/) for the capture selection shipped with the report. It includes all recorded timing and integrity data for the scorecard.

## Five-minute walkthrough

Prepare the full scorecard and run the short live profile before presenting if a timed recording is needed. Use a new private **Linux** directory for the optional key log export. On WSL, use a path such as `/opt/comnet-lab/presentation-keys` for the key directory, and choose a Windows-mounted repo path for the evidence output so desktop Wireshark can open the capture. The TLS key log must be read from the Linux directory using operator access. The runner creates that directory with mode 0700 and its logs with mode 0600. A key logged by another run cannot decode this capture.

```bash
sudo --preserve-env=PLAYWRIGHT_BROWSERS_PATH demo/.venv/bin/python demo/run.py live \
  --curl /opt/comnet-lab/curl-h3 --output demo/artifacts/live \
  --keep-keys /opt/comnet-lab/presentation-keys
```

| Time | Action and evidence |
| --- | --- |
| 0:00–0:35 | Open the live `index.html` and press **Start**. **1 Reference** plays the S0 pair. Show the same page and its 11 files on both sides, and check the observed versions next to the run names. |
| 0:35–1:20 | **2 Delay**: play the S1 pair at 50 ms and count three trips before the first byte against two. Open **Evidence** for the curl-reported time of the secure connection and the trace events, and close it with E or Page Down. The report also gives the capture-to-GET measurements. |
| 1:20–2:35 | **3 Loss**: play the two sequential page loads at 50 ms and 1% loss, then select a file to see its record. Packets are lost by chance, so the two runs lose different ones. **4 Recovery**: play the separate two-sided capture pilot. Over TCP, images 2 and 8 wait for two lost segments of image 4. Image 2 is the clear case: it was complete and still waited 51.5 ms. Most of image 8 came later anyway, so the loss delayed it by only 1.4 ms. Over QUIC, an image waits only for its own packets. **Evidence** lists these segments (server frames 395 and 397) and the later gap that the report describes (frame 699). To collect the loss pair alone, use `live --scenario S2` with a fresh output ID. |
| 2:35–3:40 | **5 Packets**: compare the capture without and with the session keys. Then open S0 P1 `curl/traffic.pcap` in Wireshark with the matching secret log. Select a decrypted short-header STREAM frame and show the packet number, epoch timestamp and stream ID. The player shows the frame number, epoch time and stream ID of the same packets under **Evidence**. The packet number in the sentence under the picture is the **No.** column in Wireshark, not the number inside QUIC. The large numbers under the columns are stream numbers. |
| 3:40–5:00 | Open the full profile's player at **6 Verdict**. Press Space to go through the settings where HTTP/2 was faster in every pair, those where HTTP/3 was, and those where the pairs disagree. Use **Evidence** for the medians, ranges, differences and attempt counts. Discuss variation and limits using report sections 5–6. Use the runs with several clients in **1 Reference** for Q&A. |

In Wireshark, set **Preferences → Protocols → TLS → (Pre)-Master-Secret log filename** to the matching S0 P1 curl `.keys` file. If needed, use **Analyze → Decode As** to assign UDP 8443 to QUIC. Apply `quic.header_form == 0 && quic.stream.stream_id`. The pcap has no embedded secrets. The saved `trace.json` contains the decoded identifiers and timestamps for the same run. [Wireshark QUIC field reference](https://www.wireshark.org/docs/dfref/q/quic.html)

TShark in the lab shows the same frames in a terminal, so the step also works on a computer without Wireshark:

```bash
RUN=S0-d0-l0-c1-p01-p1
sudo tshark -n -r demo/artifacts/live/p1/$RUN/curl/traffic.pcap -d udp.port==8443,quic \
  -o tls.keylog_file:/opt/comnet-lab/presentation-keys/$RUN-curl.keys \
  -Y 'quic.header_form == 0 && quic.stream.stream_id'
```

Run `python demo/handoff.py demo/artifacts/full demo/artifacts/live` with the Playwright environment to exercise the story against both artifact sets. Then rerun `python demo/validate.py demo/artifacts/full` to update the handoff gate. The load and timing fixtures ship with `validate.py`.

If the live run fails, its player marks the failed run and lists the reason under **Evidence**. Open the full run's player as a recorded fallback. With limited trace visibility, show the captured metadata and explain the mechanism using the report diagram. The optional UDP-blocking S4 scenario is outside the recorded matrix. The separate `--http3` check records negotiation with UDP available.
