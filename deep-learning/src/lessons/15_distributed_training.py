from lib import *
import numpy as np
import matplotlib.pyplot as plt

LESSON("Basics", "Where training memory goes", """
<p>Training memory has four parts: <b>weights</b>, <b>gradients</b>, <b>optimizer state</b> (Adam keeps two numbers per parameter) and <b>activations</b> saved for the backward pass. With mixed-precision Adam the first three cost about 16 bytes per parameter, so a 7B model needs ~112 GB before activations — more than one 80 GB GPU.</p>
<ul>
<li><b>Activation checkpointing</b> stores only some layers' outputs and recomputes the rest during backward: about √L memory for ~33% more compute.</li>
<li><b>Gradient accumulation</b> runs several micro-batches before one optimizer step, so a big effective batch fits in small memory.</li>
<li>Inference needs only the weights (2 bytes/param in bf16) plus the KV cache.</li>
</ul>
""", practice=["Training Memory per Parameter", "Activation Checkpointing", "Split a Global Batch Across GPUs"])


LESSON("Core", "Data parallelism and all-reduce", """
<p><b>Data parallel</b> training puts a full model copy on every GPU, gives each a different slice of the batch, and <b>all-reduces</b> the gradients so every copy takes the same step. <b>Ring all-reduce</b> sends each GPU only 2(n − 1)/n of the gradient size, regardless of n, so bandwidth per GPU stays flat as you scale. DDP overlaps this with backward by reducing gradient buckets as soon as they're ready.</p>
<pre><code class="py">import torch, torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.utils.data.distributed import DistributedSampler

dist.init_process_group("nccl")                     # launched with: torchrun --nproc_per_node=8 train.py
rank = dist.get_rank(); torch.cuda.set_device(rank)
model = DDP(MyModel().cuda(), device_ids=[rank])
loader = DataLoader(ds, batch_size=32, sampler=DistributedSampler(ds))
for epoch in range(E):
    loader.sampler.set_epoch(epoch)                 # different shuffle each epoch
    for x, y in loader:
        loss = loss_fn(model(x.cuda()), y.cuda())
        loss.backward()                             # gradients all-reduced here
        opt.step(); opt.zero_grad()
</code></pre>
<p>When the global batch grows, scale the learning rate (linear rule) and warm it up.</p>
""", practice=["All-Reduce the Gradients", "Ring All-Reduce Cost", "Overlap Communication With Compute", "DistributedSampler Shards", "Scale the Learning Rate With the Batch", "Scaling Efficiency"])


@LD
def ring_vs_server():
    n = np.array([2, 4, 8, 16, 32, 64])
    S = 14.0
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(n, 2 * (n - 1) / n * S, "o-", label="ring: sent per GPU")
    ax.plot(n, (n - 1) * S, "o-", label="parameter server: received by server")
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xlabel("GPUs"); ax.set_ylabel("GB per step"); ax.legend(fontsize=8)
    ax.set_title("Ring all-reduce traffic per GPU stays flat")
    fig.tight_layout()


LESSON("Core", "Sharding: ZeRO and FSDP", """
<p>Data parallelism wastes memory: every GPU holds identical optimizer states, gradients and weights. <b>ZeRO</b> shards them across the data-parallel GPUs — stage 1 the optimizer states, stage 2 also gradients, stage 3 also weights. <b>FSDP</b> is PyTorch's ZeRO-3: each GPU keeps 1/n of every layer, all-gathers a layer just before using it, and frees it after.</p>
<pre><code class="py">from torch.distributed.fsdp import FullyShardedDataParallel as FSDP, MixedPrecision
model = FSDP(MyModel(), mixed_precision=MixedPrecision(param_dtype=torch.bfloat16,
                                                       reduce_dtype=torch.bfloat16))
</code></pre>
<p>The price is more communication (an all-gather per layer forward and backward), which is why fast interconnects matter.</p>
""", practice=["ZeRO Memory per GPU", "FSDP Parameter Shards"])


LESSON("Advanced", "Model parallelism: tensor, pipeline and experts", """
<ul>
<li><b>Tensor parallelism</b> (Megatron-LM) splits each weight matrix across GPUs: a column-parallel layer then a row-parallel layer need one all-reduce per MLP. It communicates every layer, so keep it inside a node on NVLink.</li>
<li><b>Pipeline parallelism</b> puts groups of layers on different GPUs and streams micro-batches through; the idle "bubble" is (p − 1)/(m + p − 1), so use many micro-batches (or interleaved schedules).</li>
<li><b>3D parallelism</b> combines tensor (inside a node) × pipeline (across nodes) × data (everything else).</li>
<li><b>Mixture of experts</b> replaces the MLP with many experts and a router that sends each token to one or two; experts are spread across GPUs (expert parallelism). Capacity limits and a load-balancing loss keep experts evenly used.</li>
</ul>
""", practice=["Tensor Parallel Matrix Multiply", "Pipeline Bubbles", "Choose a Parallelism Plan", "Mixture-of-Experts Routing"])


LESSON("Advanced", "Mixed precision and measuring efficiency", """
<p>Modern GPUs compute far faster in 16-bit. <b>fp16</b> has more precision but a tiny range, so small gradients underflow to zero — <b>loss scaling</b> multiplies the loss before backward and divides the gradients after, backing off when it overflows. <b>bf16</b> keeps fp32's range with less precision, so it needs no scaling; it's the default on A100/H100. Master weights and optimizer states stay in fp32.</p>
<pre><code class="py">scaler = torch.cuda.amp.GradScaler()                 # only needed for fp16
with torch.autocast("cuda", dtype=torch.float16):
    loss = loss_fn(model(x), y)
scaler.scale(loss).backward(); scaler.step(opt); scaler.update()
</code></pre>
<p>Measure efficiency with <b>MFU</b>: achieved training FLOPs (≈ 6·N per token) over the hardware's peak. Estimate a run's cost from 6·N·D FLOPs ÷ (GPUs × peak × MFU).</p>
""", practice=["Why fp16 Needs Loss Scaling", "Dynamic Loss Scaler", "bf16 vs fp16", "Model FLOPs Utilisation", "How Long Will Training Take?"])
