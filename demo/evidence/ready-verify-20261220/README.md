# Client handshake and request trace

A fresh pair of curl requests ran with 50 ms added server-to-client delay using the lab topology. Both retrieved the same HTML with HTTP 200, verified TLS, matching SHA-256 and the requested HTTP version. The script retains curl JSON and trace, packet capture and decoded fields. Temporary key logs were removed by lab cleanup.

HTTP/2: client SYN frame 1; client TLS Finished frame 10; outgoing HTTP/2 GET on stream 1 frame 11. Curl time_appconnect 128.667 ms; Finished-to-GET capture interval 1.568 ms.

HTTP/3: client Initial/ClientHello frame 2; client TLS Finished frame 7; outgoing HTTP/3 GET on stream 0 frame 11. Curl time_appconnect 54.513 ms; Finished-to-GET capture interval 0.337 ms.

The capture and curl fields use distinct timing origins. This single pair verifies observed event order. Repeat with a fresh Linux output directory using `sudo python3 demo/ready_verify.py --output /tmp/ready-new --curl /opt/comnet-lab/curl-h3` after setup in demo/README.md.
