from lib import *

THEORY("Definitions", """
<ul>
<li><b>Process</b>: a running program with its own memory. <b>Thread</b>: a path of execution inside a process, sharing its memory. <b>Coroutine</b>: a function that can pause and resume, scheduled by an event loop rather than the OS.</li>
<li><b>Concurrency</b>: tasks overlap in time. <b>Parallelism</b>: tasks run at the same instant on different cores.</li>
<li><b>Race condition</b>: the result depends on the timing of threads. <b>Critical section</b>: code that touches shared state and must not be interleaved.</li>
<li><b>Deadlock</b>: tasks wait on each other in a cycle forever. <b>Livelock</b>: tasks keep reacting to each other without progress. <b>Starvation</b>: a task never gets its turn.</li>
<li><b>Thread-safe</b>: correct when called from several threads at once.</li>
</ul>
""")

THEORY("Choosing a model", """
<table>
<tr><th>Workload</th><th>Choice</th></tr>
<tr><td>Many concurrent network calls (LLM APIs, crawlers, chat servers)</td><td>asyncio with an async client and a semaphore</td></tr>
<tr><td>A blocking library you can't replace</td><td>threads, or <code>asyncio.to_thread</code></td></tr>
<tr><td>CPU-heavy pure Python</td><td>processes (<code>ProcessPoolExecutor</code>), or move the hot loop to NumPy / Numba / Rust</td></tr>
<tr><td>Heavy NumPy / PyTorch</td><td>threads or the library's own parallelism</td></tr>
<tr><td>Work across many machines</td><td>a task queue (Celery, RQ, Kafka consumers) or Ray / Dask</td></tr>
</table>
""")

FAQ("What is the GIL and why does it exist?", "<p>The Global Interpreter Lock lets only one thread run Python bytecode at a time. It keeps CPython's memory management (reference counting) simple and fast. It doesn't block I/O concurrency, because waiting threads release it, but it prevents pure-Python CPU work from using several cores with threads. Python 3.13 has an optional free-threaded build without it.</p>")
FAQ("Threads, processes or asyncio — how do you choose?", "<p>I/O-bound with many connections: asyncio. I/O-bound with blocking libraries: threads. CPU-bound pure Python: processes. CPU-bound in NumPy/PyTorch: threads are often fine because the C code releases the GIL.</p>")
FAQ("Is counter += 1 thread-safe in Python?", "<p>No. It compiles to separate load, add and store steps, and the interpreter can switch threads between them, losing updates. Protect it with a Lock, or avoid sharing (per-thread results combined at the end).</p>")
FAQ("What are the four conditions for deadlock, and how do you prevent it?", "<p>Mutual exclusion, hold and wait, no pre-emption, circular wait. Prevent it with a global lock ordering, acquiring all locks at once, timeouts with retry, or designs that avoid shared locks (message passing).</p>")
FAQ("What happens if you call time.sleep or requests.get inside an async function?", "<p>It blocks the event loop thread, so every other coroutine stops until it returns. Use await asyncio.sleep, an async HTTP client like httpx or aiohttp, or wrap the blocking call in asyncio.to_thread.</p>")
FAQ("gather vs TaskGroup?", "<p>gather runs awaitables concurrently and returns results in order; if one raises, the exception propagates but the others keep running unless cancelled. TaskGroup (3.11+) is structured concurrency: if one task fails, the rest are cancelled and the errors are raised together as an ExceptionGroup.</p>")
FAQ("How do you limit concurrency, e.g. to respect an API's rate limit?", "<p>An asyncio.Semaphore (or a bounded worker pool) caps requests in flight; a token bucket or sliding window limits requests per second; add retries with exponential backoff and jitter for 429 errors.</p>")
FAQ("What is backpressure?", "<p>A way for a slow consumer to slow down a fast producer, usually a bounded queue that makes the producer wait when it's full. Without it, queues grow until memory runs out.</p>")
FAQ("What's the difference between a Lock and a Semaphore?", "<p>A Lock allows one holder at a time and protects shared state. A Semaphore(k) allows up to k holders and limits use of a resource, like database connections or concurrent API calls.</p>")
FAQ("How would you debug a race condition?", "<p>Make it reproducible (stress tests with many threads, random sleeps), log with thread ids, use a race detector where available, and review every shared mutable variable for a consistent lock. Often the real fix is to remove the sharing.</p>")
