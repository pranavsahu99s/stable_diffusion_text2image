GPU: NVIDIA GeForce RTX 3050 6GB Laptop GPU | PyTorch 2.13.0+cu130 | 512x512 | 4 timed runs per config after 1 warm-up

| Configuration | Steps | Mean (s) | Min-Max (s) | Peak VRAM (GB) | Latency cut vs baseline |
|---|---|---|---|---|---|
| A. baseline (PNDM, 50 steps) | 50 | 11.41 | 11.2-11.65 | 3.16 | 0.0% |
| B. served (DPM-Solver++, 30 steps) | 30 | 7.1 | 7.04-7.15 | 5.11 | 37.8% |
| C. fast (DPM-Solver++, 20 steps) | 20 | 4.93 | 4.88-4.98 | 5.11 | 56.8% |
