# Qualification of the local models (fixed before any local run, 2026-12-20)

Local models (served by Ollama) enter the evaluation only if they pass this screening.

**Set.** The vulnerable versions of 10 pairs, one or two per family:
B11_02 (mint), B12_05 (pay), B21_01 (withdraw), B22_01 (transfer), B32_01 (_mint), B41_01 (initialize),
B44_01 (Walet), B5_01 (cash), B62_01 (runModule), B63_01 (swap).

**Hit.** At least one finding marked `access_control: true` whose `function` is the vulnerable function of the case.

**Threshold.** The model passes with at least 5 hits out of 10 (first repetition).

**Format.** Each request is retried up to 10 times while the response is not valid JSON. A model is excluded for format only if an input still has no valid JSON after 10 attempts.

**Same procedure for every model**, with the same prompt and settings as the main runs (`run_ollama.py`: temperature 1.0, context 16384 tokens, at most 6000 output tokens). The responses of a qualified model count as its first repetition on these 10 inputs.

Reference, measured on the same set with the same hit rule (first repetition, Groq):
gpt-oss-120b 9/10; qwen3.8-27b 8/10.

**Outcome.** Gemma 4 26B 9/10, Nemotron 3 Nano 30B 6/10, GLM-4.7-Flash (q4_K_M) 6/10, Mistral Small 3.2
24B 5/10: all qualified. Mistral, at the threshold, was not run further (authors' decision); the other
three run with k = 3. Gemma 4 26B sometimes reasons until the 6000-token cap without answering (on
safe versions); to keep the token cap equal to the other models, its attempts per input are limited
to 3, and inputs with no valid answer after 3 attempts are reported as such.
