# Loop Run: 2026-08-15 — Stage 8

## Goal

Compare the four locally installed Ollama models on the same complete gateway workflow before
changing the project default.

## Method

`tools/benchmark_local_models.py` reused the real `ReviewService` and the rebuilt demo runtime for
every model. Each model received the same two requests:

1. a supported personal-data protection requirement;
2. an incomplete lunar-sample requirement.

Each case measured end-to-end review latency and checked the expected status, contract citation
validity, non-empty explanation, and `not_legal_advice` marker. A failure was recorded instead of
being converted into a pass.

## Results

| Model | Supported case | Incomplete case | Result |
|---|---:|---:|---|
| `qwen2.5:3b` | 24.7 s, passed | 19.1 s, passed | current default |
| `qwen3:1.7b` | 49.9 s, passed | 19.1 s, passed | compatible, slower on supported case |
| `qwen3:4b` | 64.1 s, empty content | 22.1 s, empty content | adapter contract failure |
| `phi4-mini:latest` | 36.5 s, invalid JSON | 3.8 s, invalid JSON | typed-output failure |

## Decision

Keep `qwen2.5:3b` as the demo default. It is the only model that passed the current end-to-end
benchmark consistently with acceptable local latency. Do not claim it is the most capable model:
this is a two-case compatibility and latency check, not a legal-quality evaluation.

## Important limitation

The `qwen3:4b` and `phi4-mini` results identify adapter/model compatibility problems, not proof that
the models are unusable. A future model loop may add provider-specific controls or a larger output
format evaluation, but that should be a separate measured change.

## Verification

- Benchmark command completed against all four installed models.
- Ruff passed for the new benchmark tool before documentation changes.
- No model, provider credential, or generated benchmark artifact was added to Git.
