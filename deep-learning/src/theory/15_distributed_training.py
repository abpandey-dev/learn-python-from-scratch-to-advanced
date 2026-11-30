from lib import *

THEORY("Which parallelism when?", """
<table>
<tr><th>Situation</th><th>Use</th></tr>
<tr><td>Model fits on one GPU, want speed</td><td>DDP (data parallel)</td></tr>
<tr><td>Model doesn't quite fit, few nodes</td><td>FSDP / ZeRO-3, plus activation checkpointing</td></tr>
<tr><td>Single layers too large or need low latency</td><td>tensor parallel inside a node</td></tr>
<tr><td>Hundreds of GPUs across many nodes</td><td>3D parallelism: tensor × pipeline × data (Megatron, DeepSpeed)</td></tr>
<tr><td>More parameters for the same compute</td><td>mixture of experts with expert parallelism</td></tr>
<tr><td>Fine-tuning on one GPU</td><td>LoRA/QLoRA, gradient checkpointing, 8-bit optimizers</td></tr>
</table>
""")

FAQ("DDP vs FSDP?", "<p>DDP replicates the whole model, optimizer and gradients on every GPU and all-reduces gradients — simple and fast if it fits. FSDP shards all three across GPUs and gathers each layer on demand, fitting much larger models at the cost of more communication.</p>")
FAQ("Why is ring all-reduce bandwidth-optimal?", "<p>Each GPU sends and receives 2(n−1)/n of the data, close to 2× the gradient size no matter how many GPUs there are, and every link is busy at once. A parameter server's traffic grows with n.</p>")
FAQ("fp16 or bf16?", "<p>bf16 has the same exponent range as fp32, so gradients don't underflow and no loss scaling is needed; fp16 has more mantissa precision but a tiny range. On hardware that supports bf16 (A100, H100, TPUs) it's the usual choice.</p>")
FAQ("What is activation checkpointing?", "<p>Saving only some activations in the forward pass and recomputing the others during backward. It cuts activation memory from O(L) to about O(√L) layers at roughly a third more compute.</p>")
FAQ("How do you estimate training cost?", "<p>FLOPs ≈ 6 × parameters × tokens. Divide by (GPUs × peak FLOP/s × MFU) for time, and multiply GPU-hours by the hourly price for cost.</p>")
FAQ("Why does scaling efficiency drop with more GPUs?", "<p>Each GPU's compute shrinks while communication (all-reduce, all-gather) doesn't shrink as fast, plus stragglers and pipeline bubbles. Bigger per-GPU batches, overlap of communication with compute, and faster interconnects help.</p>")
FAQ("What does the 'micro-batch' vs 'global batch' distinction mean?", "<p>The micro-batch is what one GPU processes in one forward/backward; the global batch is micro-batch × accumulation steps × data-parallel GPUs, the number of examples per optimizer step.</p>")
