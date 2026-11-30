from lib import *
import math
import struct
import numpy as np

TOPIC(
    id="distributed-training", title="Distributed & Efficient Training", glyph="⧉",
    blurb="Training models too big or too slow for one GPU: memory per parameter, activation checkpointing, data parallelism and gradient all-reduce, ring all-reduce cost, ZeRO and FSDP sharding, tensor and pipeline parallelism, mixed precision with fp16 loss scaling and bf16, learning-rate scaling, MFU and training-time estimates, overlapping communication, scaling efficiency and mixture-of-experts routing.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">memory (Adam, mixed precision) ≈ 16 bytes / parameter   (2 weights + 2 grads + 12 fp32 master+m+v)
training FLOPs ≈ 6 · N · D       (N parameters, D tokens)        MFU = achieved FLOPs / peak FLOPs
ring all-reduce: each GPU sends 2·(n−1)/n · model size
pipeline bubble = (p − 1) / (m + p − 1)   (p stages, m micro-batches)</code></pre>
<table>
<tr><th>Strategy</th><th>Splits</th><th>Use when</th></tr>
<tr><td>Data parallel (DDP)</td><td>the batch</td><td>the model fits on one GPU</td></tr>
<tr><td>ZeRO / FSDP</td><td>optimizer states, gradients, weights</td><td>the model nearly fits; you want DP simplicity</td></tr>
<tr><td>Tensor parallel</td><td>each matrix multiply</td><td>layers too big; needs fast links (NVLink) inside a node</td></tr>
<tr><td>Pipeline parallel</td><td>layers into stages</td><td>across nodes, with many micro-batches</td></tr>
</table>
""")


def r4(x):
    return [round(float(v), 4) for v in x]


# 1 ---------------------------------------------------------------
Q(None, "Training Memory per Parameter", "Easy", "Why a 7B model doesn't fit on one GPU",
  "Training with Adam stores, per parameter: fp32 → 4 (weights) + 4 (grads) + 8 (two Adam moments) bytes; 'mixed' (fp16/bf16 weights and grads plus fp32 master copy and moments) → 2 + 2 + 4 + 8; 'inference' (bf16 weights only) → 2. For each model size in billions of parameters return the GB (10⁹ bytes) for each setup, excluding activations. Note that mixed precision doesn't shrink this total — it speeds up compute and halves activation memory.",
  [(([1.3, 7, 70],), [(20.8, 20.8, 2.6), (112.0, 112.0, 14.0), (1120.0, 1120.0, 140.0)])],
  ("Multiply in a loop.", "O(k)", "O(k)"),
  ("A bytes-per-parameter table times the sizes, vectorised.", "O(k)", "O(k)"),
  viz=(([1],)))


@B
def training_memory(billions):
    out = []
    for b in billions:
        out.append((round(b * 16, 2), round(b * (2 + 2 + 4 + 8), 2), round(b * 2, 2)))
    return out


@O
def training_memory(billions):
    per = np.array([4 + 4 + 8, 2 + 2 + 4 + 8, 2])
    return [tuple(round(float(v), 2) for v in row) for row in np.outer(billions, per)]


# 2 ---------------------------------------------------------------
Q(None, "Activation Checkpointing", "Medium", "Trade compute for memory",
  "A network has L layers, each storing <code>a</code> GB of activations for the backward pass. Checkpointing every k layers keeps only the checkpoints (L/k of them) plus one segment being recomputed (k layers): memory = (L/k + k)·a. Return the memory with no checkpointing (L·a), with each k (rounded to 2), and the best k from the list. The cost is roughly one extra forward pass.",
  [((48, 1.5, [1, 2, 4, 6, 8, 12, 24]), (72.0, [73.5, 39.0, 24.0, 21.0, 21.0, 24.0, 39.0], 6))],
  ("Evaluate each k in a loop and track the minimum.", "O(k)", "O(k)"),
  ("Vectorised; the best k is near √L.", "O(k)", "O(k)"),
  viz=((16, 1.0, [2, 4])))


@B
def checkpointing(L, a, ks):
    mem, best = [], None
    for k in ks:
        m = (L / k + k) * a
        mem.append(round(m, 2))
        if best is None or m < best[1]:
            best = (k, m)
    return (round(L * a, 2), mem, best[0])


@O
def checkpointing(L, a, ks):
    k = np.array(ks, dtype=float)
    m = (L / k + k) * a
    return (round(L * a, 2), [round(float(v), 2) for v in m], ks[int(m.argmin())])


# 3 ---------------------------------------------------------------
Q(None, "Split a Global Batch Across GPUs", "Easy", "Data parallel plus gradient accumulation",
  "You want a global batch of B examples on g GPUs, but each GPU fits at most <code>max_micro</code> examples at once. Each GPU handles B / g examples as a few micro-batches, accumulating gradients. Return the per-GPU batch, the smallest number of accumulation steps whose micro-batch divides it evenly and fits, and that micro-batch size.",
  [((1024, 8, 24), (128, 8, 16)), ((512, 16, 32), (32, 1, 32)), ((96, 4, 5), (24, 6, 4))],
  ("Try 1, 2, 3, … accumulation steps until one divides evenly and fits.", "O(per-GPU batch)", "O(1)"),
  ("Same search over the divisors of the per-GPU batch only.", "O(√per-GPU batch)", "O(divisors)"),
  viz=((64, 2, 16)))


@B
def split_batch(B, g, max_micro):
    per = B // g
    steps = 1
    while per % steps or per // steps > max_micro:
        steps += 1
    return (per, steps, per // steps)


@O
def split_batch(B, g, max_micro):
    per = B // g
    divs = sorted({d for i in range(1, int(per ** 0.5) + 1) if per % i == 0 for d in (i, per // i)})
    steps = next(d for d in divs if per // d <= max_micro)
    return (per, steps, per // steps)


# 4 ---------------------------------------------------------------
Q(None, "All-Reduce the Gradients", "Easy", "Every GPU ends with the average",
  "In data-parallel training each GPU computes gradients on its own slice of the batch, then an all-reduce gives every GPU the average, so all model copies stay identical. Given each worker's gradient vector, return the averaged gradient (rounded to 4) and whether a plain average equals the gradient of one big batch made of equal-sized slices (it does).",
  [(([[0.2, -1.0, 0.5], [0.4, -0.6, 0.1], [0.0, -0.8, 0.3], [0.6, -1.2, 0.7]],), ([0.3, -0.9, 0.4], True))],
  ("Add element by element in loops.", "O(w · d)", "O(d)"),
  ("<code>np.mean(axis=0)</code>.", "O(w · d)", "O(d)"),
  viz=(([[1.0, 2.0], [3.0, 4.0]],)))


@B
def all_reduce(grads):
    w, d = len(grads), len(grads[0])
    avg = [sum(g[j] for g in grads) / w for j in range(d)]
    return ([round(v, 4) for v in avg], True)


@O
def all_reduce(grads):
    return (r4(np.mean(grads, axis=0)), True)


# 5 ---------------------------------------------------------------
Q(None, "Ring All-Reduce Cost", "Medium", "Why the ring scales",
  "With n GPUs and a gradient of S GB, a ring all-reduce has every GPU send 2·(n − 1)/n · S (a reduce-scatter then an all-gather, each n − 1 steps of one chunk). A naive parameter server receives (n − 1)·S and sends it back. For each n return the GB each GPU sends in the ring, the server's total traffic, and the ring time in seconds at <code>bw</code> GB/s, rounded to 3.",
  [((14.0, [2, 4, 8, 64], 50.0), [(14.0, 28.0, 0.28), (21.0, 84.0, 0.42), (24.5, 196.0, 0.49), (27.562, 1764.0, 0.551)])],
  ("Simulate the 2(n − 1) ring steps, counting chunks sent per GPU.", "O(n²)", "O(n)"),
  ("Closed-form formulas.", "O(k)", "O(k)"),
  viz=((1.0, [2, 4], 10.0)))


@B
def ring_cost(S, ns, bw):
    out = []
    for n in ns:
        sent = [0] * n
        for _ in range(2 * (n - 1)):
            for r in range(n):
                sent[r] += 1
        per = sent[0] * S / n
        out.append((round(per, 3), round(2 * (n - 1) * S, 3), round(per / bw, 3)))
    return out


@O
def ring_cost(S, ns, bw):
    n = np.array(ns, dtype=float)
    per = 2 * (n - 1) / n * S
    return [(round(float(p), 3), round(float(2 * (k - 1) * S), 3), round(float(p / bw), 3)) for p, k in zip(per, n)]


# 6 ---------------------------------------------------------------
Q(None, "ZeRO Memory per GPU", "Medium", "Shard what data parallel duplicates",
  "Mixed-precision Adam needs 2 bytes of weights, 2 of gradients and 12 of optimizer states per parameter. Plain data parallel keeps all 16 on every GPU. ZeRO-1 shards the optimizer states across d GPUs, ZeRO-2 also the gradients, ZeRO-3 (= FSDP) also the weights. Return GB per GPU for stages 0–3 for a model of N billion parameters on d GPUs, rounded to 2.",
  [((7, 8), [112.0, 38.5, 26.25, 14.0]), ((70, 64), [1120.0, 293.12, 155.31, 17.5])],
  ("Compute each stage's formula separately.", "O(1)", "O(1)"),
  ("One table of which parts are divided by d.", "O(1)", "O(1)"),
  viz=((1, 4)))


@B
def zero_memory(N, d):
    s0 = N * (2 + 2 + 12)
    s1 = N * (2 + 2 + 12 / d)
    s2 = N * (2 + (2 + 12) / d)
    s3 = N * (2 + 2 + 12) / d
    return [round(s0, 2), round(s1, 2), round(s2, 2), round(s3, 2)]


@O
def zero_memory(N, d):
    parts = np.array([2, 2, 12])
    sharded = np.array([[0, 0, 0], [0, 0, 1], [0, 1, 1], [1, 1, 1]])
    return [round(float(N * (parts / np.where(row, d, 1)).sum()), 2) for row in sharded]


# 7 ---------------------------------------------------------------
Q(None, "FSDP Parameter Shards", "Easy", "Flatten, pad, split evenly",
  "FSDP flattens a layer's parameters, pads with zeros to a multiple of the world size, and gives each rank one equal contiguous shard; before a layer runs, an all-gather rebuilds it. Return the padding added and each rank's shard of the (flattened) values.",
  [(([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], 4), (2, [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6], [0.7, 0.8, 0.9], [1.0, 0.0, 0.0]]))],
  ("Append zeros one at a time, then slice in a loop.", "O(n)", "O(n)"),
  ("<code>np.pad</code> and <code>reshape(world, -1)</code>.", "O(n)", "O(n)"),
  viz=(([1.0, 2.0, 3.0], 2)))


@B
def fsdp_shards(params, world):
    flat = list(params)
    pad = 0
    while len(flat) % world:
        flat.append(0.0)
        pad += 1
    size = len(flat) // world
    return (pad, [flat[r * size:(r + 1) * size] for r in range(world)])


@O
def fsdp_shards(params, world):
    pad = -len(params) % world
    return (pad, np.pad(np.array(params, dtype=float), (0, pad)).reshape(world, -1).tolist())


# 8 ---------------------------------------------------------------
Q(None, "Tensor Parallel Matrix Multiply", "Medium", "Split the weights, not the batch",
  "Column-parallel: split W's columns across k devices, each computes X · W_i, then concatenate. Row-parallel: split X's columns and W's rows, each computes a partial product, then all-reduce (sum). Return both results (rounded to 4); they equal X · W. Megatron-LM pairs a column-parallel layer with a row-parallel one so an MLP needs only one all-reduce.",
  [(([[1.0, 2.0, 0.0, -1.0], [0.5, -1.0, 2.0, 1.0]], [[1.0, 0.0, 2.0, -1.0], [0.0, 1.0, 1.0, 0.0], [2.0, -1.0, 0.0, 1.0], [1.0, 1.0, -1.0, 0.5]], 2), ([[0.0, 1.0, 5.0, -1.5], [5.5, -2.0, -1.0, 2.0]], [[0.0, 1.0, 5.0, -1.5], [5.5, -2.0, -1.0, 2.0]]))],
  ("Compute the full product with triple loops, twice.", "O(n · d · h)", "O(n · h)"),
  ("<code>np.split</code> the matrices, multiply the pieces, then concatenate or sum.", "O(n · d · h)", "O(n · h)"),
  viz=(([[1.0, 2.0]], [[1.0, 0.0], [0.0, 1.0]], 2)))


@B
def tensor_parallel(X, W, k):
    n, d, h = len(X), len(W), len(W[0])
    full = [[round(sum(X[i][t] * W[t][j] for t in range(d)), 4) for j in range(h)] for i in range(n)]
    return (full, full)


@O
def tensor_parallel(X, W, k):
    X, W = np.array(X), np.array(W)
    col = np.concatenate([X @ Wi for Wi in np.split(W, k, axis=1)], axis=1)
    row = sum(Xi @ Wi for Xi, Wi in zip(np.split(X, k, axis=1), np.split(W, k, axis=0)))
    return (col.round(4).tolist(), row.round(4).tolist())


# 9 ---------------------------------------------------------------
Q(None, "Pipeline Bubbles", "Easy", "Idle time in pipeline parallelism",
  "With p pipeline stages and m micro-batches (each stage takes t per micro-batch), a GPipe-style schedule takes (m + p − 1)·t and each GPU idles for a fraction (p − 1)/(m + p − 1). For each m return the total time and the bubble fraction (rounded to 4). More micro-batches shrink the bubble.",
  [((4, [1, 4, 8, 16, 64], 1.0), [(4.0, 0.75), (7.0, 0.4286), (11.0, 0.2727), (19.0, 0.1579), (67.0, 0.0448)])],
  ("Simulate the schedule grid step by step and count idle slots.", "O(m · p)", "O(1)"),
  ("Closed-form formula.", "O(k)", "O(k)"),
  viz=((2, [2], 1.0)))


@B
def pipeline_bubble(p, ms, t):
    out = []
    for m in ms:
        steps = m + p - 1
        idle = 0
        for s in range(steps):
            for stage in range(p):
                if not (stage <= s < stage + m):
                    idle += 1
        out.append((round(steps * t, 4), round(idle / (steps * p), 4)))
    return out


@O
def pipeline_bubble(p, ms, t):
    m = np.array(ms, dtype=float)
    return [(round(float(a), 4), round(float(b), 4)) for a, b in zip((m + p - 1) * t, (p - 1) / (m + p - 1))]


# 10 --------------------------------------------------------------
Q(None, "Why fp16 Needs Loss Scaling", "Medium", "Tiny gradients underflow",
  "fp16 can't represent magnitudes below about 6e-8 (they become 0) or above 65504 (they become inf). Return how many gradients become zero in fp16 without scaling, how many become zero and how many overflow when multiplied by <code>scale</code> first. Multiplying the loss by a scale (and dividing gradients back in fp32) rescues small gradients.",
  [(([1e-3, 2e-6, 5e-8, 3e-9, 1e-10, 0.5, 120.0], 65536.0), (2, 0, 1)), (([1e-9, 4.0], 1024.0), (1, 0, 0))],
  ("Convert each value with <code>np.float16</code> in a loop.", "O(n)", "O(1)"),
  ("Vectorised casts.", "O(n)", "O(n)"),
  viz=(([1e-9, 1.0], 1024.0)))


@B
def loss_scaling(grads, scale):
    zero_plain = zero_scaled = overflow = 0
    for g in grads:
        if g != 0 and float(np.float16(g)) == 0:
            zero_plain += 1
        s = np.float16(g * scale) if abs(g * scale) < 1e6 else np.float16(np.inf)
        if np.isinf(s):
            overflow += 1
        elif g != 0 and float(s) == 0:
            zero_scaled += 1
    return (zero_plain, zero_scaled, overflow)


@O
def loss_scaling(grads, scale):
    g = np.array(grads, dtype=np.float32)
    plain = g.astype(np.float16)
    with np.errstate(over="ignore"):
        scaled = (g * np.float32(scale)).astype(np.float16)
    nz = g != 0
    return (int((nz & (plain == 0)).sum()), int((nz & (scaled == 0)).sum()), int(np.isinf(scaled).sum()))


# 11 --------------------------------------------------------------
Q(None, "Dynamic Loss Scaler", "Medium", "Back off on overflow, grow when stable",
  "Start with <code>scale</code>. For each step, if the gradients overflowed, skip the update and halve the scale; otherwise apply the update, and after <code>interval</code> consecutive good steps double the scale. Return the scale after each step and the skipped step indices. This is what <code>torch.cuda.amp.GradScaler</code> does.",
  [((65536.0, [False, False, False, True, False, False, False, False, True, True, False, False], 3), ([65536.0, 65536.0, 131072.0, 65536.0, 65536.0, 65536.0, 131072.0, 131072.0, 65536.0, 32768.0, 32768.0, 32768.0], [3, 8, 9]))],
  ("Track a counter with if/else.", "O(n)", "O(n)"),
  ("The same state machine, kept in a small class-free loop.", "O(n)", "O(n)"),
  viz=((8.0, [False, True, False], 2)))


@B
def grad_scaler(scale, overflows, interval):
    trace, skipped, good = [], [], 0
    for i, o in enumerate(overflows):
        if o:
            scale /= 2
            skipped.append(i)
            good = 0
        else:
            good += 1
            if good == interval:
                scale *= 2
                good = 0
        trace.append(scale)
    return (trace, skipped)


@O
def grad_scaler(scale, overflows, interval):
    trace, good = [], 0
    for o in overflows:
        good = 0 if o else good + 1
        scale = scale / 2 if o else (scale * 2 if good == interval else scale)
        good %= interval
        trace.append(scale)
    return (trace, [i for i, o in enumerate(overflows) if o])


# 12 --------------------------------------------------------------
def to_bf16(x):
    bits = struct.unpack(">I", struct.pack(">f", x))[0]
    rounding = 0x7FFF + ((bits >> 16) & 1)
    bits = ((bits + rounding) >> 16) << 16
    return struct.unpack(">f", struct.pack(">I", bits))[0]


Q(None, "bf16 vs fp16", "Medium", "Range or precision?",
  "fp16 has 5 exponent and 10 mantissa bits (range ±65504, ~3 decimal digits); bf16 has 8 exponent bits like fp32 but only 7 mantissa bits (huge range, ~2 digits). Round each value to both formats (bf16 by round-to-nearest-even on the top 16 bits of fp32) and return them as strings with 6 significant digits ('inf' for overflow).",
  [(([1.0, 3.14159, 1000.7, 70000.0, 1e-6, 0.1],), [('1', '1'), ('3.14062', '3.14062'), ('1000.5', '1000'), ('inf', '70144'), ('1.01328e-06', '9.98378e-07'), ('0.0999756', '0.100098')])],
  ("Bit manipulation with <code>struct</code> for every value.", "O(n)", "O(n)"),
  ("Vectorised: view float32 as uint32, round and mask the low 16 bits; <code>astype(float16)</code> for fp16.", "O(n)", "O(n)"),
  viz=(([1.5, 70000.0],)))


@B
def precision_formats(values):
    fmt = lambda v: "inf" if math.isinf(v) else f"{v:.6g}"
    with np.errstate(over="ignore"):
        return [(fmt(float(np.float16(v))), fmt(to_bf16(v))) for v in values]


@O
def precision_formats(values):
    a = np.array(values, dtype=np.float32)
    with np.errstate(over="ignore"):
        f16 = a.astype(np.float16).astype(np.float64)
    bits = a.view(np.uint32).astype(np.uint64)
    bits = ((bits + 0x7FFF + ((bits >> 16) & 1)) >> 16) << 16
    bf = bits.astype(np.uint32).view(np.float32).astype(np.float64)
    fmt = lambda v: "inf" if math.isinf(v) else f"{v:.6g}"
    return [(fmt(x), fmt(y)) for x, y in zip(f16, bf)]


# 13 --------------------------------------------------------------
Q(None, "Scale the Learning Rate With the Batch", "Easy", "Linear scaling plus warm-up",
  "When the batch grows from base_batch to batch, the linear scaling rule multiplies the learning rate by batch / base_batch. Large learning rates are unstable early, so warm up linearly from 0 over <code>warmup</code> steps. Return the peak learning rate and the rate at each requested step, rounded to 6.",
  [((0.1, 256, 8192, 500, [0, 100, 250, 499, 500, 2000]), (3.2, [0.0064, 0.6464, 1.6064, 3.2, 3.2, 3.2]))],
  ("Compute each step's rate in a loop.", "O(s)", "O(s)"),
  ("<code>np.minimum</code> of the ramp and the peak.", "O(s)", "O(s)"),
  viz=((0.1, 32, 64, 2, [0, 1, 2])))


@B
def lr_schedule(base_lr, base_batch, batch, warmup, steps):
    peak = base_lr * batch / base_batch
    out = []
    for s in steps:
        out.append(round(peak * (s + 1) / warmup if s < warmup else peak, 6))
    return (round(peak, 6), out)


@O
def lr_schedule(base_lr, base_batch, batch, warmup, steps):
    peak = base_lr * batch / base_batch
    s = np.array(steps, dtype=float)
    return (round(peak, 6), [round(float(v), 6) for v in np.minimum(peak * (s + 1) / warmup, peak)])


# 14 --------------------------------------------------------------
Q(None, "Model FLOPs Utilisation", "Easy", "How much of the hardware you use",
  "A transformer with N parameters needs about 6·N FLOPs per training token. For each run (N in billions, tokens per second across the cluster, GPUs, peak TFLOP/s per GPU) return MFU = 6·N·tokens/s ÷ (GPUs · peak) as a percentage, rounded to 1. 40–55% is good for large dense models.",
  [(([(7, 700000, 64, 989), (70, 240000, 256, 989), (1.3, 110000, 8, 312)],), [46.4, 39.8, 34.4])],
  ("The formula in a loop.", "O(n)", "O(n)"),
  ("Vectorised.", "O(n)", "O(n)"),
  viz=(([(1, 10000, 1, 100)],)))


@B
def mfu(runs):
    return [round(6 * n * 1e9 * tps / (g * peak * 1e12) * 100, 1) for n, tps, g, peak in runs]


@O
def mfu(runs):
    a = np.array(runs, dtype=float)
    return [round(float(v), 1) for v in 6 * a[:, 0] * 1e9 * a[:, 1] / (a[:, 2] * a[:, 3] * 1e12) * 100]


# 15 --------------------------------------------------------------
Q(None, "How Long Will Training Take?", "Medium", "6·N·D and a realistic MFU",
  "Training takes about 6·N·D FLOPs for N parameters and D tokens (Chinchilla-optimal D ≈ 20·N if <code>tokens</code> is None). With g GPUs at <code>peak</code> TFLOP/s and a given MFU, return the tokens (billions), total FLOPs (as 'x.xxe+yy') and the days needed, rounded to 1.",
  [((7, None, 256, 989, 0.45), (140, '5.88e+21', 0.6)), ((70, 2000, 1024, 989, 0.4), (2000, '8.40e+23', 24.0)), ((0.125, 300, 8, 312, 0.35), (300, '2.25e+20', 3.0))],
  ("Step through the unit conversions one at a time.", "O(1)", "O(1)"),
  ("One formula.", "O(1)", "O(1)"),
  viz=((1, None, 8, 100, 0.5)))


@B
def training_days(N, tokens, gpus, peak, util):
    D = 20 * N if tokens is None else tokens
    flops = 6 * (N * 1e9) * (D * 1e9)
    per_second = gpus * peak * 1e12 * util
    seconds = flops / per_second
    return (round(D, 1), f"{flops:.2e}", round(seconds / 86400, 1))


@O
def training_days(N, tokens, gpus, peak, util):
    D = tokens if tokens is not None else 20 * N
    flops = 6e18 * N * D
    return (round(D, 1), f"{flops:.2e}", round(flops / (gpus * peak * 1e12 * util * 86400), 1))


# 16 --------------------------------------------------------------
Q(None, "Overlap Communication With Compute", "Medium", "Bucketed all-reduce in DDP",
  "During backward, DDP all-reduces gradient buckets as soon as each is ready, while backward continues on earlier layers. Bucket i's backward takes b[i]; its all-reduce takes c[i] and can start only after its backward and after the previous all-reduce. Return the step time without overlap (all backward, then all communication) and with overlap.",
  [(([4, 3, 5, 2], [3, 4, 2, 3]), (26, 17)), (([2, 2, 2], [1, 1, 1]), (9, 7))],
  ("Simulate a timeline of events.", "O(n)", "O(n)"),
  ("A one-line recurrence: comm_end[i] = max(backward_end[i], comm_end[i−1]) + c[i].", "O(n)", "O(1)"),
  viz=(([1, 1], [2, 2])))


@B
def overlap_time(b, c):
    timeline, t = [], 0
    for x in b:
        t += x
        timeline.append(t)
    comm_end = 0
    for i, ready in enumerate(timeline):
        start = ready if ready > comm_end else comm_end
        comm_end = start + c[i]
    return (sum(b) + sum(c), comm_end)


@O
def overlap_time(b, c):
    ends = np.cumsum(b)
    done = 0
    for e, x in zip(ends, c):
        done = max(e, done) + x
    return (int(sum(b) + sum(c)), int(done))


# 17 --------------------------------------------------------------
Q(None, "DistributedSampler Shards", "Easy", "Which examples each rank sees",
  "PyTorch's DistributedSampler (no shuffle) pads the dataset indices by repeating from the start until the length is a multiple of the world size, then rank r takes every world-th index starting at r. Return each rank's indices for n examples.",
  [((10, 4), [[0, 4, 8], [1, 5, 9], [2, 6, 0], [3, 7, 1]]), ((8, 4), [[0, 4], [1, 5], [2, 6], [3, 7]])],
  ("Build the padded list with a while loop, then pick by stride.", "O(n)", "O(n)"),
  ("Index arithmetic with <code>np.arange(total) % n</code>.", "O(n)", "O(n)"),
  viz=((5, 2)))


@B
def sampler_shards(n, world):
    idx = list(range(n))
    i = 0
    while len(idx) % world:
        idx.append(i)
        i += 1
    return [idx[r::world] for r in range(world)]


@O
def sampler_shards(n, world):
    total = math.ceil(n / world) * world
    idx = np.arange(total) % n
    return [idx[r::world].tolist() for r in range(world)]


# 18 --------------------------------------------------------------
Q(None, "Scaling Efficiency", "Easy", "Did more GPUs help?",
  "Given the time per training step measured with 1, 2, 4, … GPUs (same global batch), return each speed-up over 1 GPU and the scaling efficiency (speed-up ÷ GPUs, %), rounded to 2. Efficiency falls as communication starts to dominate.",
  [(([1, 2, 4, 8, 16, 32], [10.0, 5.2, 2.75, 1.5, 0.9, 0.62]), [(1.0, 100.0), (1.92, 96.15), (3.64, 90.91), (6.67, 83.33), (11.11, 69.44), (16.13, 50.4)])],
  ("Divide in a loop.", "O(n)", "O(n)"),
  ("Vectorised.", "O(n)", "O(n)"),
  viz=(([1, 2], [4.0, 2.5])))


@B
def scaling(gpus, times):
    return [(round(times[0] / t, 2), round(times[0] / t / g * 100, 2)) for g, t in zip(gpus, times)]


@O
def scaling(gpus, times):
    t = np.array(times)
    sp = t[0] / t
    return [(round(float(a), 2), round(float(b), 2)) for a, b in zip(sp, sp / np.array(gpus) * 100)]


# 19 --------------------------------------------------------------
Q(None, "Choose a Parallelism Plan", "Medium", "Fit the model, then scale out",
  "A model of N billion parameters needs 16 bytes/parameter for mixed-precision Adam, and you keep 20% of each GPU's memory free for activations. Pick the smallest tensor-parallel degree t from 1, 2, 4, 8 (one node) so that 16·N / t ≤ 0.8 · memory; the remaining GPUs do data parallelism (dp = GPUs / t). If even t = 8 doesn't fit, return 'needs ZeRO-3 or pipeline'. Return (t, dp) for each case (N, GPU memory GB, GPUs).",
  [(([(1.3, 80, 64), (7, 80, 64), (13, 80, 64), (34, 80, 64), (70, 80, 64)],), [(1, 64), (2, 32), (4, 16), 'needs ZeRO-3 or pipeline', 'needs ZeRO-3 or pipeline'])],
  ("Try t = 1, 2, 4, 8 in a loop for each case.", "O(cases)", "O(cases)"),
  ("Compute the needed t directly with ceil and round up to a power of two.", "O(cases)", "O(cases)"),
  viz=(([(1, 40, 8)],)))


@B
def parallel_plan(cases):
    out = []
    for N, mem, gpus in cases:
        plan = "needs ZeRO-3 or pipeline"
        for t in (1, 2, 4, 8):
            if 16 * N / t <= 0.8 * mem:
                plan = (t, gpus // t)
                break
        out.append(plan)
    return out


@O
def parallel_plan(cases):
    out = []
    for N, mem, gpus in cases:
        need = math.ceil(16 * N / (0.8 * mem) - 1e-9)
        t = 1 << max(0, (need - 1).bit_length())
        out.append((t, gpus // t) if t <= 8 else "needs ZeRO-3 or pipeline")
    return out


# 20 --------------------------------------------------------------
Q(None, "Mixture-of-Experts Routing", "Medium", "Top-1 gating and capacity",
  "Each token's router scores pick its top-1 expert (ties: lower index). Each expert can take at most capacity = ceil(factor · tokens / experts) tokens; tokens arriving after an expert is full are dropped (they skip the layer via the residual). Return the tokens each expert received, the dropped token indices, and the load-balance ratio max load ÷ mean load (rounded to 4, using the routed counts before capping).",
  [(([[0.1, 0.7, 0.2], [0.8, 0.1, 0.1], [0.2, 0.6, 0.2], [0.3, 0.3, 0.4], [0.1, 0.8, 0.1], [0.5, 0.4, 0.1]], 1.0), ([2, 2, 1], [4], 1.5))],
  ("Loop over tokens and experts to find each argmax.", "O(t · e)", "O(e)"),
  ("<code>argmax</code> for all tokens at once, then fill capacities in order.", "O(t · e)", "O(t)"),
  viz=(([[0.9, 0.1], [0.8, 0.2]], 1.0)))


@B
def moe_routing(scores, factor):
    e, t = len(scores[0]), len(scores)
    cap = math.ceil(factor * t / e)
    load, wanted, dropped = [0] * e, [0] * e, []
    for i, row in enumerate(scores):
        best = 0
        for j in range(e):
            if row[j] > row[best]:
                best = j
        wanted[best] += 1
        if load[best] < cap:
            load[best] += 1
        else:
            dropped.append(i)
    return (load, dropped, round(max(wanted) / (t / e), 4))


@O
def moe_routing(scores, factor):
    s = np.array(scores)
    t, e = s.shape
    cap = math.ceil(factor * t / e)
    choice = s.argmax(1)
    load, dropped = np.zeros(e, dtype=int), []
    for i, c in enumerate(choice):
        if load[c] < cap:
            load[c] += 1
        else:
            dropped.append(i)
    return (load.tolist(), dropped, round(float(np.bincount(choice, minlength=e).max() / (t / e)), 4))
