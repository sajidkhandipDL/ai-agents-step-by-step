# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""How much memory does a context window take? The model keeps a key and a
value vector for every token in the window, in every layer: the KV cache.

Numbers for Qwen3-4B (qwen3:4b-instruct), from its config.json:
36 layers, 8 key-value heads, 128 numbers per head.
The other numbers come from Ollama's own log on this laptop (October 27, 2026).
"""
LAYERS, KV_HEADS, HEAD_DIM = 36, 8, 128
WEIGHTS_MIB = 2375        # model weights on the GPU, from Ollama's memory breakdown
GPU_FREE_MIB = 3299       # free GPU memory Ollama found
KEEP_FREE_MIB = 1024      # Ollama's "free memory target", left unused on purpose
BYTES = {"f16": 2, "q8_0": 34 / 32}   # q8_0: 32 numbers in 32 bytes plus a 2-byte scale

per_token = 2 * LAYERS * KV_HEADS * HEAD_DIM          # one key + one value, every layer
usable = GPU_FREE_MIB - KEEP_FREE_MIB
print(f"Numbers stored per token: {per_token:,} (f16: {per_token * 2 / 1024:.0f} KiB a token)")
print(f"GPU memory Ollama will use: {GPU_FREE_MIB} - {KEEP_FREE_MIB} = {usable} MiB")
print(f"{'window':>7} {'f16 cache':>10} {'q8_0 cache':>11} {'weights + f16':>14}  on the GPU?")
for window in (4096, 16384, 22528, 32768, 65536):
    f16 = per_token * BYTES["f16"] * window / 2**20
    q8 = per_token * BYTES["q8_0"] * window / 2**20
    total = WEIGHTS_MIB + f16
    print(f"{window:>7} {f16:>6,.0f} MiB {q8:>7,.0f} MiB {total:>10,.0f} MiB  "
          f"{'all' if total <= usable else 'partly, rest on CPU'}")
