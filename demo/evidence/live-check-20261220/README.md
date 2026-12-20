# Fresh live-demo validation

This profile ran the reference case, the 50 ms delay case and the 50 ms / 1% loss case with one HTTP/2 and one HTTP/3 attempt each. All six completed. `validation.json` records seven passing gates. `network/interruption-check.json` records the interrupted netem cleanup, and `analysis/handoff.json` records the automated browser replay against the extracted original full experiment. Its elapsed time covers that replay.

Open `index.html` for the local evidence player. The archive includes the packet captures and decoded event files. A fresh key log is needed for interactive decryption of a new capture. Reproduction prerequisites and the five-minute walkthrough are in `demo/README.md`.
