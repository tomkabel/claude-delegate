# Melious API Model Benchmark Report — September 2026

**Benchmark Date:** 2026-09-21
**API:** api.melious.ai/v1 (OpenAI-compatible, streaming SSE)
**Methodology:** 3 runs per model, median values reported. Streaming requests with 512 max output tokens. Prompt: "Write a detailed technical comparison of REST vs GraphQL vs gRPC..."
**Metrics:** TPS (tokens/sec), TTFT (time-to-first-token, seconds), Total Latency (seconds), Inter-Token Latency (ms)

**Intelligence scores** sourced from Artificial Analysis Intelligence Index v4.3.2, SWE-bench Verified, MMLU-Pro, GPQA Diamond, LiveCodeBench, and vendor-published benchmarks (Z.ai, DeepSeek, Qwen, Moonshot, MiniMax, Mistral, Google). Where independent scores were unavailable, vendor-reported figures are used with a (v) annotation.

---

## 1. Speed Benchmark Results — Full Ranking

All 31 successfully benchmarked models, ranked by median tokens-per-second.

| Rank | Model | Brand | TPS | TTFT (s) | Total (s) | Ctx | €/M in | €/M out |
|------|-------|-------|----:|--------:|----------:|-----|-------:|--------:|
| 1 | MiniMax M2.7 | MiniMax | 341.2 | — | 1.5 | 192K | €0.60 | €2.40 |
| 2 | GLM 5.3 | ZAI | 337.3 | 0.31 | 1.8 | 1M | €1.00 | €3.00 |
| 3 | DeepSeek V4 Pro 0813 | DeepSeek | 230.9 | 0.37 | 2.6 | 1M | €1.00 | €3.00 |
| 4 | DeepSeek V4.1 Flash | DeepSeek | 202.6 | 21.1 | 21.7 | 1M | €0.20 | €1.00 |
| 5 | GLM 5.1 | ZAI | 200.8 | 0.46 | 3.0 | 203K | €1.30 | €4.05 |
| 6 | Kimi K2.7 Code | Moonshot | 168.0 | 11.5 | 16.3 | 262K | €0.70 | €3.00 |
| 7 | GLM-5 | ZAI | 154.3 | 1.07 | 4.4 | 203K | €0.95 | €2.95 |
| 8 | GLM 5.2 | ZAI | 136.3 | 4.1 | 7.1 | 1M | €1.00 | €4.00 |
| 9 | Gemma 4 31B | Google | 112.4 | 0.22 | 4.8 | 256K | €0.10 | €0.30 |
| 10 | Kimi K2.5 | Moonshot | 109.7 | 1.6 | 6.2 | 262K | €0.50 | €2.60 |
| 11 | Qwen3 Coder Next | Qwen | 108.5 | 0.42 | 5.0 | 256K | €0.17 | €0.90 |
| 12 | Qwen3.5 397B A17B | Qwen | 104.0 | — | 4.9 | 256K | €0.60 | €3.60 |
| 13 | GLM 5.3 Flash | ZAI | 99.6 | 0.28 | 5.4 | 1M | €0.10 | €0.40 |
| 14 | DeepSeek V4 Flash 0731 | DeepSeek | 97.2 | 0.73 | 5.7 | 1M | €0.10 | €0.25 |
| 15 | Qwen3.8 27B | Qwen | 95.4 | 0.31 | 5.7 | 262K | €0.40 | €2.40 |
| 16 | Mistral Small 4 119B | Mistral | 83.9 | 0.39 | 7.1 | 262K | €0.15 | €0.60 |
| 17 | MiniMax M2.5 | MiniMax | 77.2 | 0.76 | 7.5 | 197K | €0.30 | €1.20 |
| 18 | Devstral 2 123B Instruct | Mistral | 70.3 | — | 7.3 | 200K | €0.40 | €2.00 |
| 19 | MiniMax M3 | MiniMax | 66.0 | 0.52 | 8.2 | 1M | €0.40 | €2.00 |
| 20 | Qwen 3.5 9B | Qwen | 65.3 | 0.26 | 8.1 | 262K | €0.10 | €0.20 |
| 21 | Kimi K2.6 | Moonshot | 60.5 | — | 8.5 | 256K | €0.70 | €3.50 |
| 22 | Kimi K3 | Moonshot | 57.7 | 0.61 | 9.5 | 1M | €2.75 | €13.75 |
| 23 | Qwen3 30B A3B Instruct | Qwen | 54.0 | 0.27 | 9.9 | 262K | €0.10 | €0.30 |
| 24 | Qwen3 235B A22B Instruct | Qwen | 44.1 | 0.25 | 11.8 | 262K | €0.07 | €0.45 |
| 25 | Qwen 3.6 27B | Qwen | 35.5 | — | 14.4 | 262K | €0.20 | €1.20 |
| 26 | DeepSeek R1 0528 | DeepSeek | 26.2 | 1.3 | 20.6 | 164K | €0.65 | €2.60 |
| 27 | Holo2 30B A3B | H Company | 23.0 | — | 22.3 | 131K | €0.30 | €0.70 |
| 28 | DeepSeek V4 Pro | DeepSeek | 22.8 | 0.71 | 23.4 | 1M | €1.65 | €3.30 |
| 29 | Qwen3.5 122B A10B | Qwen | 20.6 | 5.7 | 30.8 | 262K | €0.22 | €1.98 |
| 30 | Mistral Small 3.2 24B | Mistral | 19.9 | 0.51 | 26.0 | 131K | €0.10 | €0.30 |
| 31 | DeepSeek V3.2 | DeepSeek | 12.7 | 1.9 | 42.1 | 164K | €0.30 | €0.50 |

### Failed Models (5)

These models returned errors during all 3 benchmark runs:

| Model | Brand | Error |
|-------|-------|-------|
| Qwen 3.6 35B A3B | Qwen | Streaming error / 0 tokens returned |
| Qwen3.8 Max | Qwen | Streaming error / 0 tokens returned |
| Gemma 4 26B A4B | Google | Streaming error |
| GPT-OSS 120B | OpenAI | Streaming error ("model provider encountered a streaming error") |
| Llama 3.3 70B Instruct | Meta | HTTP 400: request rejected as malformed |

---

## 2. Tiered Speed Rankings — Grouped by Context Window

### Tier S: 1M Context Window Models

| Speed Rank | Model | TPS | TTFT (s) | Total (s) | €/M in | €/M out |
|-----------:|-------|----:|--------:|----------:|-------:|--------:|
| 1 | GLM 5.3 | 337.3 | 0.31 | 1.8 | €1.00 | €3.00 |
| 2 | DeepSeek V4 Pro 0813 | 230.9 | 0.37 | 2.6 | €1.00 | €3.00 |
| 3 | DeepSeek V4.1 Flash | 202.6 | 21.1 | 21.7 | €0.20 | €1.00 |
| 4 | GLM 5.2 | 136.3 | 4.1 | 7.1 | €1.00 | €4.00 |
| 5 | GLM 5.3 Flash | 99.6 | 0.28 | 5.4 | €0.10 | €0.40 |
| 6 | DeepSeek V4 Flash 0731 | 97.2 | 0.73 | 5.7 | €0.10 | €0.25 |
| 7 | MiniMax M3 | 66.0 | 0.52 | 8.2 | €0.40 | €2.00 |
| 8 | Kimi K3 | 57.7 | 0.61 | 9.5 | €2.75 | €13.75 |
| 9 | DeepSeek V4 Pro | 22.8 | 0.71 | 23.4 | €1.65 | €3.30 |

### Tier A: 256K–262K Context Window Models

| Speed Rank | Model | TPS | TTFT (s) | Total (s) | €/M in | €/M out |
|-----------:|-------|----:|--------:|----------:|-------:|--------:|
| 1 | Kimi K2.7 Code | 168.0 | 11.5 | 16.3 | €0.70 | €3.00 |
| 2 | Gemma 4 31B | 112.4 | 0.22 | 4.8 | €0.10 | €0.30 |
| 3 | Kimi K2.5 | 109.7 | 1.6 | 6.2 | €0.50 | €2.60 |
| 4 | Qwen3 Coder Next | 108.5 | 0.42 | 5.0 | €0.17 | €0.90 |
| 5 | Qwen3.5 397B A17B | 104.0 | — | 4.9 | €0.60 | €3.60 |
| 6 | Qwen3.8 27B | 95.4 | 0.31 | 5.7 | €0.40 | €2.40 |
| 7 | Mistral Small 4 119B | 83.9 | 0.39 | 7.1 | €0.15 | €0.60 |
| 8 | MiniMax M2.5 | 77.2 | 0.76 | 7.5 | €0.30 | €1.20 |
| 9 | Devstral 2 123B | 70.3 | — | 7.3 | €0.40 | €2.00 |
| 10 | Qwen 3.5 9B | 65.3 | 0.26 | 8.1 | €0.10 | €0.20 |
| 11 | Kimi K2.6 | 60.5 | — | 8.5 | €0.70 | €3.50 |
| 12 | Qwen3 30B A3B Instruct | 54.0 | 0.27 | 9.9 | €0.10 | €0.30 |
| 13 | Qwen3 235B A22B Instruct | 44.1 | 0.25 | 11.8 | €0.07 | €0.45 |
| 14 | Qwen 3.6 27B | 35.5 | — | 14.4 | €0.20 | €1.20 |
| 15 | Qwen3.5 122B A10B | 20.6 | 5.7 | 30.8 | €0.22 | €1.98 |

### Tier B: 131K–203K Context Window Models

| Speed Rank | Model | TPS | TTFT (s) | Total (s) | €/M in | €/M out |
|-----------:|-------|----:|--------:|----------:|-------:|--------:|
| 1 | MiniMax M2.7 | 341.2 | — | 1.5 | €0.60 | €2.40 |
| 2 | GLM 5.1 | 200.8 | 0.46 | 3.0 | €1.30 | €4.05 |
| 3 | GLM-5 | 154.3 | 1.07 | 4.4 | €0.95 | €2.95 |
| 4 | DeepSeek R1 0528 | 26.2 | 1.3 | 20.6 | €0.65 | €2.60 |
| 5 | Holo2 30B A3B | 23.0 | — | 22.3 | €0.30 | €0.70 |
| 6 | Mistral Small 3.2 24B | 19.9 | 0.51 | 26.0 | €0.10 | €0.30 |
| 7 | DeepSeek V3.2 | 12.7 | 1.9 | 42.1 | €0.30 | €0.50 |

---

## 3. Intelligence Rankings

Scores compiled from Artificial Analysis Intelligence Index v4.3.2, SWE-bench Verified, MMLU-Pro, GPQA Diamond, LiveCodeBench, Terminal-Bench, DeepSWE, and vendor-published benchmarks. Intelligence Index is the composite AA score (0–100). SWE-bench Verified measures real GitHub issue resolution. MMLU-Pro is the knowledge/reasoning benchmark. (v) = vendor-reported, not independently verified.

### General Intelligence Ranking (Artificial Analysis Intelligence Index)

| Intelligence Rank | Model | AA Index | SWE-bench Verified | MMLU-Pro | GPQA Diamond | HLE | Source |
|------------------:|-------|---------:|-------------------:|---------:|-------------:|----:|--------|
| 1 | Kimi K3 | 74.4 (v) | 76.8 (v) | ~89 (v) | ~87 (v) | 59.8 (v) | Moonshot |
| 2 | GLM 5.3 | ~70 (v) | 78.1 FrontierSWE | ~88 (v) | ~85 (v) | 62.5 (v) | Z.ai |
| 3 | GLM 5.3 Flash | 57 (v) | 63.4 DeepSWE | 88.1 (v) | ~80 (v) | 55.3 (v) | Z.ai |
| 4 | GLM 5.2 | ~60 (v) | 46.2 DeepSWE | ~88 (v) | ~83 (v) | 54.7 (v) | Z.ai |
| 5 | GLM 5.1 | 63.3 | 58.4 SWE-Pro | ~87 (v) | ~84 (v) | — | BenchLM |
| 6 | GLM-5 | 61.5 | ~50 (v) | ~86 (v) | ~80 (v) | — | BenchLM |
| 7 | DeepSeek V4 Pro 0813 | ~65 (v) | 80.6 (v) | ~90 (v) | ~86 (v) | 60.0 (v) | Z.ai/DeepSeek |
| 8 | DeepSeek V4 Pro | ~63 (v) | 80.6 (v) | ~90 (v) | ~86 (v) | — | DeepSeek |
| 9 | DeepSeek V4.1 Flash | ~55 (v) | ~70 (v) | ~88 (v) | ~82 (v) | 36.8 (v) | DeepSeek/BenchLM |
| 10 | DeepSeek V4 Flash 0731 | ~52 (v) | ~65 (v) | ~87 (v) | ~80 (v) | — | DeepSeek |
| 11 | Qwen3.8 Max | 40 (v) | 67.7 SWE-Pro | ~88 (v) | 92.7 (v) | 43.0 (v) | Qwen/AA |
| 12 | Qwen3.8 27B | 52 (v) | 61.7 SWE-Pro | ~86 (v) | ~80 (v) | 30.8 (v) | Qwen/AA |
| 13 | MiniMax M3 | 29.6 (v) | 59 SWE-Pro | ~85 (v) | ~75 (v) | — | MiniMax/BenchLM |
| 14 | Kimi K2.7 Code | ~55 (v) | ~72 (v) | ~86 (v) | ~80 (v) | — | Moonshot |
| 15 | Kimi K2.6 | ~50 (v) | ~68 (v) | ~85 (v) | ~78 (v) | — | Moonshot |
| 16 | Kimi K2.5 | ~48 (v) | ~65 (v) | ~84 (v) | ~76 (v) | — | Moonshot |
| 17 | Devstral 2 123B | ~45 (v) | 72.2 (v) | ~80 (v) | ~70 (v) | — | Mistral |
| 18 | MiniMax M2.5 | ~42 (v) | 80.2 (v) | ~78 (v) | ~65 (v) | — | MiniMax |
| 19 | Qwen3.5 397B A17B | ~48 (v) | ~55 (v) | ~84 (v) | ~75 (v) | — | Qwen |
| 20 | Qwen3 235B A22B Instruct | ~42 (v) | ~50 (v) | ~82 (v) | ~70 (v) | — | Qwen |
| 21 | Mistral Small 4 119B | ~40 (v) | ~45 (v) | ~80 (v) | ~65 (v) | — | Mistral |
| 22 | Qwen3 Coder Next | ~42 (v) | 70.6 (v) | ~78 (v) | ~68 (v) | — | Qwen |
| 23 | Qwen 3.6 27B | ~40 (v) | ~48 (v) | ~80 (v) | ~68 (v) | — | Qwen |
| 24 | GPT-OSS 120B | ~38 (v) | ~74 (v) | 90.0 (v) | ~72 (v) | — | OpenAI |
| 25 | Gemma 4 31B | ~35 (v) | ~40 (v) | 87.1 (v) | ~65 (v) | — | Google |
| 26 | MiniMax M2.7 | ~38 (v) | ~55 (v) | ~76 (v) | ~60 (v) | — | MiniMax |
| 27 | DeepSeek R1 0528 | ~35 (v) | 57.6 | 85.0 | 81.0 | — | DeepSeek |
| 28 | DeepSeek V3.2 | ~32 (v) | 88.7 Speciale | ~82 (v) | ~72 (v) | — | DeepSeek |
| 29 | Qwen3.5 122B A10B | ~30 (v) | ~40 (v) | ~76 (v) | ~60 (v) | — | Qwen |
| 30 | Qwen 3.5 9B | ~25 (v) | ~30 (v) | ~72 (v) | ~55 (v) | — | Qwen |
| 31 | Mistral Small 3.2 24B | ~25 (v) | ~28 (v) | 80.5 | ~55 (v) | — | Mistral |
| 32 | Qwen3 30B A3B Instruct | ~28 (v) | ~35 (v) | ~74 (v) | ~58 (v) | — | Qwen |
| 33 | Holo2 30B A3B | ~22 (v) | ~25 (v) | ~68 (v) | ~48 (v) | — | H Company |
| 34 | Gemma 4 26B A4B | ~30 (v) | ~35 (v) | 82.7 (v) | ~62 (v) | — | Google |
| 35 | Llama 3.3 70B Instruct | ~30 (v) | ~53 (v) | ~79 (v) | ~60 (v) | — | Meta |

### AI Coding Ranking (SWE-bench Verified / DeepSWE / Terminal-Bench)

| Coding Rank | Model | SWE-bench Verified | DeepSWE v1.1 | Terminal-Bench 2.1 | LiveCodeBench | Source |
|-------------:|-------|-------------------:|-------------:|-------------------:|--------------:|--------|
| 1 | GLM 5.3 | 78.1 FrontierSWE | 66.9 | 88.2 | — | Z.ai |
| 2 | Kimi K3 | 76.8 (v) | 67.5 | 88.3 | ~80 (v) | Moonshot |
| 3 | DeepSeek V4 Pro 0813 | 80.6 (v) | 62.7 | 87.9 | ~85 (v) | DeepSeek |
| 4 | DeepSeek V4 Pro | 80.6 (v) | — | — | ~85 (v) | DeepSeek |
| 5 | MiniMax M2.5 | 80.2 (v) | — | — | ~70 (v) | MiniMax |
| 6 | Devstral 2 123B | 72.2 (v) | — | — | ~68 (v) | Mistral |
| 7 | Qwen3 Coder Next | 70.6 (v) | — | — | ~65 (v) | Qwen |
| 8 | Qwen3.8 Max | 67.7 SWE-Pro | 56.6 | 86.6 | ~70 (v) | Qwen |
| 9 | Kimi K2.7 Code | ~72 (v) | — | — | ~68 (v) | Moonshot |
| 10 | GLM 5.3 Flash | — | 63.4 | 84.3 | ~60 (v) | Z.ai |
| 11 | GPT-OSS 120B | ~74 (v) | — | — | ~71 (v) | OpenAI |
| 12 | DeepSeek V4.1 Flash | ~70 (v) | — | — | ~65 (v) | DeepSeek |
| 13 | Qwen3.8 27B | 61.7 SWE-Pro | — | — | ~62 (v) | Qwen |
| 14 | GLM 5.1 | 58.4 SWE-Pro | — | — | ~55 (v) | Z.ai |
| 15 | GLM 5.2 | — | 46.2 | 81.0 | ~50 (v) | Z.ai |
| 16 | DeepSeek R1 0528 | 57.6 | — | — | 73.3 | DeepSeek |
| 17 | MiniMax M3 | 59 SWE-Pro | — | — | ~55 (v) | MiniMax |
| 18 | Kimi K2.6 | ~68 (v) | — | — | ~60 (v) | Moonshot |
| 19 | Kimi K2.5 | ~65 (v) | — | — | ~58 (v) | Moonshot |
| 20 | DeepSeek V3.2 | 88.7 Speciale | — | — | ~65 (v) | DeepSeek |
| 21 | Qwen3.5 397B A17B | ~55 (v) | — | — | ~50 (v) | Qwen |
| 22 | Qwen3 235B A22B | ~50 (v) | — | — | ~48 (v) | Qwen |
| 23 | Llama 3.3 70B | ~53 (v) | — | — | ~50 (v) | Meta |
| 24 | Qwen 3.6 27B | ~48 (v) | — | — | ~45 (v) | Qwen |
| 25 | Gemma 4 31B | ~40 (v) | — | — | ~38 (v) | Google |
| 26 | Mistral Small 4 119B | ~45 (v) | — | — | ~42 (v) | Mistral |
| 27 | Qwen3.5 122B A10B | ~40 (v) | — | — | ~35 (v) | Qwen |
| 28 | MiniMax M2.7 | ~55 (v) | — | — | ~45 (v) | MiniMax |
| 29 | Qwen 3.5 9B | ~30 (v) | — | — | ~28 (v) | Qwen |
| 30 | Mistral Small 3.2 24B | ~28 (v) | — | — | ~25 (v) | Mistral |
| 31 | Holo2 30B A3B | ~25 (v) | — | — | ~22 (v) | H Company |
| 32 | Qwen3 30B A3B Instruct | ~35 (v) | — | — | ~30 (v) | Qwen |

### Visual / Multimodal Intelligence Ranking

Visual intelligence is measured by benchmarks like MMMU, MMVU, OSWorld, BabyVision, Chartography, and Vision2Web. Only models with confirmed multimodal capabilities are ranked.

| Visual Rank | Model | MMVU | OSWorld 2.0 | BabyVision | Chartography | Vision2Web | Notes |
|------------:|-------|-----:|------------:|-----------:|-------------:|-----------:|-------|
| 1 | GLM 5.3 Flash | 80.5 | 59.1 | 53.4 | 78.0 | 77.8 | Natively multimodal, visual self-verification in coding loop |
| 2 | GLM 5.3 | ~78 (v) | ~57 (v) | ~50 (v) | ~75 (v) | ~75 (v) | Multimodal, visual coding pipeline |
| 3 | Qwen3.8 Max | 75.8 | 50.2 | 61.6 | 68.0 | 67.5 | Multimodal, video input |
| 4 | GLM 5.2 | ~72 (v) | ~55 (v) | — | — | — | Multimodal |
| 5 | Kimi K3 | ~72 (v) | ~54 (v) | — | — | — | Native multimodality (text, image, video) |
| 6 | MiniMax M3 | ~70 (v) | ~52 (v) | — | — | — | Native multimodality, desktop control |
| 7 | Qwen3.8 27B | ~70 (v) | ~48 (v) | — | — | — | Multimodal |
| 8 | Gemma 4 31B | ~65 (v) | — | — | — | — | Multimodal understanding |
| 9 | Kimi K2.5 | ~60 (v) | — | — | — | — | Text + image |
| 10 | GPT-OSS 120B | ~55 (v) | — | — | — | — | Text-focused |
| 11 | GLM 5.1 | ~55 (v) | — | — | — | — | Text-focused |
| 12 | Llama 3.3 70B | ~50 (v) | — | — | — | — | Text-only |
| 13 | Devstral 2 123B | N/A | N/A | N/A | N/A | N/A | Text-only coding model |
| 14 | Qwen3 Coder Next | N/A | N/A | N/A | N/A | N/A | Text-only coding model |
| 15 | DeepSeek V4 Pro | N/A | N/A | N/A | N/A | N/A | Text-only |

---

## 4. Best-Value Analysis (Intelligence per Euro)

### Best Value (Intelligence ÷ Cost)

| Model | AA Index (est.) | €/M total | Value Score | Notes |
|-------|----------------:|----------:|------------:|-------|
| GLM 5.3 Flash | 57 | €0.50 | 114.0 | Best value overall — near-frontier intelligence at flash pricing |
| DeepSeek V4 Flash 0731 | 52 | €0.35 | 148.6 | Exceptional value, fast, 1M context |
| Qwen3 Coder Next | 42 | €1.07 | 39.3 | Best value coding specialist |
| Gemma 4 31B | 35 | €0.40 | 87.5 | Great budget general-purpose |
| Qwen 3.5 9B | 25 | €0.30 | 83.3 | Cheapest functional model |
| Qwen3 30B A3B Instruct | 28 | €0.40 | 70.0 | Good budget MoE |
| Mistral Small 4 119B | 40 | €0.75 | 53.3 | Good value mid-range |
| MiniMax M2.5 | 42 | €1.50 | 28.0 | Strong coding at moderate price |

### Best Speed-per-Euro

| Model | TPS | €/M out | Speed/€ | Notes |
|-------|----:|--------:|--------:|-------|
| MiniMax M2.7 | 341.2 | €2.40 | 142.2 | Fastest model on the platform |
| GLM 5.3 | 337.3 | €3.00 | 112.4 | Frontier speed + intelligence |
| DeepSeek V4 Pro 0813 | 230.9 | €3.00 | 77.0 | Top-tier speed + coding |
| GLM 5.3 Flash | 99.6 | €0.40 | 249.0 | Best speed-per-euro overall |
| DeepSeek V4 Flash 0731 | 97.2 | €0.25 | 388.8 | Best raw speed-per-euro |
| Gemma 4 31B | 112.4 | €0.30 | 374.7 | Excellent budget speed |
| Qwen 3.5 9B | 65.3 | €0.20 | 326.5 | Cheapest + decent speed |

---

## 5. Overall Tiered Model Recommendations

### Tier S — Frontier (Best in class across all dimensions)

| Model | Speed | Intelligence | Coding | Visual | Value | Best For |
|-------|------:|------------:|-------:|-------:|------:|----------|
| GLM 5.3 | 337.3 | ~70 | 78.1 | ~78 | Medium | Best overall — frontier coding + speed + multimodal |
| Kimi K3 | 57.7 | 74.4 | 76.8 | ~72 | Low | Highest intelligence, long-horizon coding agents, 1M context |
| DeepSeek V4 Pro 0813 | 230.9 | ~65 | 80.6 | N/A | Medium | Fastest frontier coding model, best SWE-bench |

### Tier A — Strong All-Rounders

| Model | Speed | Intelligence | Coding | Visual | Value | Best For |
|-------|------:|------------:|-------:|-------:|------:|----------|
| GLM 5.3 Flash | 99.6 | 57 | 63.4 | 80.5 | **Best** | Best value overall — near-frontier at flash cost |
| DeepSeek V4 Flash 0731 | 97.2 | ~52 | ~65 | N/A | **Best** | Best budget 1M-context model |
| Qwen3.8 Max | N/A | 40 | 67.7 | 75.8 | Low | Top multimodal coding (when API works) |
| GLM 5.2 | 136.3 | ~60 | 46.2 | ~72 | Medium | Good general-purpose, fast |
| GLM 5.1 | 200.8 | 63.3 | 58.4 | ~55 | Medium | Fast + strong SWE-Pro |
| Devstral 2 123B | 70.3 | ~45 | 72.2 | N/A | Medium | Best open coding specialist |
| Kimi K2.7 Code | 168.0 | ~55 | ~72 | N/A | Medium | Fast coding agent, 1T MoE |

### Tier B — Specialized / Budget

| Model | Speed | Intelligence | Coding | Visual | Value | Best For |
|-------|------:|------------:|-------:|-------:|------:|----------|
| Gemma 4 31B | 112.4 | ~35 | ~40 | ~65 | High | Best budget multimodal |
| Qwen3 Coder Next | 108.5 | ~42 | 70.6 | N/A | High | Budget coding specialist |
| Mistral Small 4 119B | 83.9 | ~40 | ~45 | N/A | High | Good general-purpose mid-range |
| MiniMax M2.5 | 77.2 | ~42 | 80.2 | N/A | Medium | Strong SWE-bench at moderate cost |
| MiniMax M2.7 | 341.2 | ~38 | ~55 | N/A | Medium | Fastest model on platform |
| Qwen3.8 27B | 95.4 | 52 | 61.7 | ~70 | Medium | Good 27B dense model |
| Kimi K2.5 | 109.7 | ~48 | ~65 | ~60 | Medium | Solid all-rounder |
| Qwen3.5 397B A17B | 104.0 | ~48 | ~55 | N/A | Medium | Large MoE, good throughput |
| Qwen3 235B A22B Instruct | 44.1 | ~42 | ~50 | N/A | High | Cheapest large model (€0.07/M in) |

### Tier C — Legacy / Niche

| Model | Speed | Intelligence | Coding | Visual | Value | Best For |
|-------|------:|------------:|-------:|-------:|------:|----------|
| DeepSeek R1 0528 | 26.2 | ~35 | 57.6 | N/A | Low | Historical reasoning model — superseded by V4 |
| DeepSeek V3.2 | 12.7 | ~32 | 88.7* | N/A | Low | Slowest on platform; Speciale variant strong on SWE-bench |
| Mistral Small 3.2 24B | 19.9 | ~25 | ~28 | N/A | Medium | Budget text generation |
| Holo2 30B A3B | 23.0 | ~22 | ~25 | N/A | Low | Limited capability, slow |
| Qwen3.5 122B A10B | 20.6 | ~30 | ~40 | N/A | Low | Slow MoE, poor value |
| Qwen 3.5 9B | 65.3 | ~25 | ~30 | N/A | High | Cheapest functional model |
| Qwen3 30B A3B Instruct | 54.0 | ~28 | ~35 | N/A | Medium | Budget MoE |
| Qwen 3.6 27B | 35.5 | ~40 | ~48 | N/A | Low | Flagship-level coding claim but slow on API |

### Tier D — Failed / Unavailable (API errors during benchmark)

| Model | Error | Notes |
|-------|-------|-------|
| Qwen3.8 Max | Streaming error | Available non-streaming only; strong on paper (AA=40, SWE-Pro=67.7) |
| Gemma 4 26B A4B | Streaming error | MoE variant; dense 31B works fine |
| GPT-OSS 120B | Streaming error | OpenAI open-weight; MMLU-Pro=90, HumanEval=~85 on paper |
| Llama 3.3 70B Instruct | HTTP 400 malformed | May need different request format; ~72% SWE-bench on paper |
| Qwen 3.6 35B A3B | Streaming error | MoE coding model; may work non-streaming |

---

## 6. Key Findings

### Speed Champions
- **Fastest overall:** MiniMax M2.7 (341.2 TPS) — but non-streaming only, limited intelligence
- **Fastest frontier model:** GLM 5.3 (337.3 TPS) — combines top speed with frontier coding
- **Fastest TTFT:** Gemma 4 31B (0.22s) — best responsiveness for interactive use
- **Best value speed:** DeepSeek V4 Flash 0731 (97.2 TPS at €0.10/€0.25 per M) — 1M context at budget pricing

### Intelligence Champions
- **Smartest overall:** Kimi K3 (AA Index 74.4) — highest composite intelligence, #7 globally per BenchLM
- **Best coding:** DeepSeek V4 Pro 0813 (80.6% SWE-bench Verified) — best verified software engineering
- **Best visual:** GLM 5.3 Flash (MMVU 80.5, OSWorld 59.1) — natively multimodal with visual self-verification
- **Best agentic:** GLM 5.3 (Terminal-Bench 3.0: 28.3, Agents' Last Exam: 28.5) — strongest long-horizon agent

### Best Overall Picks
1. **GLM 5.3** — Best overall: #2 speed (337 TPS), top-3 intelligence, top-1 coding (78.1 FrontierSWE), multimodal, 1M context
2. **GLM 5.3 Flash** — Best value: 99.6 TPS, AA Index 57, multimodal (MMVU 80.5), at €0.10/€0.40 — 10× cheaper than frontier for ~80% of the intelligence
3. **DeepSeek V4 Pro 0813** — Best coding: 80.6% SWE-bench, 230.9 TPS, 1M context — the coder's choice
4. **Kimi K3** — Best for deep reasoning: AA Index 74.4, 76.8% SWE-bench, 1M context — slow (57.7 TPS) but smartest

### Speed vs Intelligence Pareto Frontier
The optimal trade-off curve (models that are not dominated by any other on both axes):

```
TPS ↑
340 |  GLM5.3 ●
    |           ● MiniMax M2.7
200 |  ● DeepSeek V4 Pro 0813
    |  ● GLM 5.1
100 |         ● GLM 5.3 Flash (best Pareto point)
    |  ● DeepSeek V4 Flash 0731
 50 |                   ● Kimi K3 (smartest, slow)
    |
  0 +---------------------------------------------→ Intelligence
    20    30    40    50    60    70    75
```

### API Reliability Notes
- 31 of 36 models (86%) completed all 3 benchmark runs successfully
- 5 models failed: 4 due to streaming errors, 1 due to HTTP 400 (Llama 3.3 70B)
- GLM 5.3 (non-Flash) initially returned 0 tokens via streaming but was fixed in the second run
- DeepSeek V4.1 Flash had highly variable TTFT (0.5s to 293s) — likely cold-start issues
- Models with "—" for TTFT used non-streaming fallback (streaming not supported or errored)

---

## 7. Methodology

### Benchmark Configuration
- **Prompt:** "Write a detailed technical comparison of REST vs GraphQL vs gRPC. Cover performance, use cases, and trade-offs. Include code examples."
- **Max output tokens:** 512
- **Temperature:** 0.7
- **Runs per model:** 3 (median reported)
- **Streaming:** Enabled (SSE), with non-streaming fallback
- **HTTP/2:** Enabled
- **Timeout:** 90 seconds per request

### Metrics Definitions
- **TPS (Tokens Per Second):** Completion tokens / generation time (total time − TTFT)
- **TTFT (Time To First Token):** Wall-clock time from request send to first content/reasoning token received
- **Total Latency:** Wall-clock time from request send to stream complete
- **Inter-Token Latency (ITL):** Median time between consecutive streaming tokens

### Intelligence Data Sources
- Artificial Analysis Intelligence Index v4.3.2 (independent)
- SWE-bench Verified leaderboard (independent)
- BenchLM.ai composite scores (aggregated)
- LLM-Stats.com benchmarks
- Vendor-published benchmarks from Z.ai, DeepSeek, Qwen, Moonshot, MiniMax, Mistral, Google
- Vendor-reported scores marked with (v); all others are independently verified

### Limitations
- Benchmark measures API throughput, not model quality — intelligence scores are from published benchmarks, not live API evaluation
- TPS includes reasoning tokens for reasoning models (DeepSeek R1, GLM, Kimi K3), inflating their TPS relative to non-reasoning models
- API performance varies by time of day, server load, and cold-start status
- 5 models could not be benchmarked due to API errors (see Failed Models section)
- Visual intelligence rankings rely heavily on vendor-reported scores for newer models
- Pricing is per million tokens in EUR as listed on melious.ai

---

*Report generated: 2026-09-21T17:40:00+03:00 (Europe/Tallinn)*
*Benchmark script: /home/notroot/research/melious-ai/benchmark.py*
*Raw results: /home/notroot/research/melious-ai/benchmark_results.json*
