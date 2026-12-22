# Hardware report

Measured on 2026-12-22 on the development PC.

| Item | Value |
| --- | --- |
| OS | Windows 11 Pro 10.0.22000 |
| CPU | AMD Ryzen 5 3400G, 4 cores / 8 threads |
| RAM | 15.9 GB (only 1.6 to 4.0 GB free during this work) |
| GPU | NVIDIA GeForce GTX 1660 SUPER, 6 GB VRAM, driver 610.88 |
| Integrated GPU | Radeon Vega (not used) |
| Disk | E: 30.4 GB free, C: 44.4 GB free at first check |
| Tools | Ollama 0.40.25, Python 3.12.10 (also 3.14, 3.15), Node 26.14.0, Git 2.56.1, Docker 29.10.1, uv |

## What this means

- A 3 to 4 GB LLM fits entirely in VRAM. Models above about 5 GB will spill to system RAM.
- The LLM should keep the GPU; the small speech models run on the CPU.
- Free RAM is the tightest resource. Close other applications before benchmarking.
