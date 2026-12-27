# Local performance measurements

The figures below were measured on 0.1.0. For 0.1.1 the same benchmark was run alternately on both versions on another host, and the differences were within the variation between runs. Output is in `evidence/0.1.1/benchmark-run.txt`.

One Linux x86-64 host ran the origin, client, both Rust processes and Python gateway. The client downloaded a random 4 MiB response through an authenticated HTTP proxy and directly from the same local HTTP origin. SHA-256 verification followed each timed download. Each path had one warm-up, followed by seven samples. The proxy used a fresh SOCKS connection, Proteus transport and inner TLS handshake for each sample. The local default authenticated SOCKS path was used. The direct benchmark used numeric loopback. The proxied benchmark supplied the name localhost so it includes server-side resolution.

| Median over seven downloads | Direct to origin | Through relay |
|---|---:|---:|
| Connection establishment | 1.16 ms | 7.54 ms |
| Time to first complete HTTP response header | 3.10 ms | 12.32 ms |
| Body throughput | 707.2 MiB/s | 178.1 MiB/s |

In an additional 12-download measurement, CPU time divided by wall time was 72.0% of one core for the gateway Python process and two Rust sidecars combined. Their combined RSS measured 67.6 MiB when idle after warm-up and 69.2 MiB with eight held echo sessions, a difference of about 205 KiB per held session. RSS sums include shared pages more than once and the client Python driver and HTTP origin are excluded. Requests above the eight-session per-account limit were refused in the separate security test. Eight is an enforced policy limit, not a measured hardware saturation point.

After a deliberate stop, restarting the service and completing a fresh 4 MiB download took 437 ms in one observation. Absolute measurements on TCP loopback depend on host load, buffering and the chosen PSF. The benchmark's latency field named `ttfb_ms` stops at the first complete HTTP header. It includes the handshake and a small header read. It is an upper bound on first-byte latency.

The initial run showed unexpectedly high setup time. Enabling TCP_NODELAY in the fixed-peer Rust adapter reduced the median setup time from 273.66 ms in the earlier run to 7.54 ms in the final run. These runs occurred at different times on a shared host. They are diagnostic measurements, not a controlled claim about WAN performance. The later boxed-error DER reader change passed the byte-for-byte tests; these reported timings were taken before that reader-only change. Exact per-sample values are in `evidence/benchmark.json` and `evidence/benchmark-before-nodelay.json`. Reproduce with `scripts/benchmark.py`. Long-duration sustained throughput, packet loss, WAN latency, multi-host capacity and multi-hour stability require further measurement.
