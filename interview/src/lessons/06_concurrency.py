from lib import *
import math
import numpy as np


LESSON("Basics", "Concurrency vs parallelism", """
<p><b>Concurrency</b> means several tasks are in progress at once, taking turns. <b>Parallelism</b> means several tasks literally run at the same instant on different CPU cores. A chef juggling four pans is concurrent; four chefs are parallel.</p>
<table>
<tr><th>Tool</th><th>How it runs</th><th>Good for</th><th>Cost</th></tr>
<tr><td><code>asyncio</code></td><td>one thread; tasks switch only at <code>await</code></td><td>thousands of network calls (LLM APIs, scraping, websockets)</td><td>everything must be async; one blocking call stalls all</td></tr>
<tr><td><code>threading</code></td><td>OS threads; the GIL lets one run Python at a time</td><td>blocking I/O libraries, a few dozen tasks</td><td>race conditions; no CPU speed-up for pure Python</td></tr>
<tr><td><code>multiprocessing</code></td><td>separate processes, each with its own GIL</td><td>CPU-heavy pure Python</td><td>start-up cost; data must be pickled between processes</td></tr>
</table>
<p>For I/O, concurrency turns "sum of all waits" into "the longest wait". For CPU work, only parallel processes help, and <b>Amdahl's law</b> caps the gain: if 10% of the work is serial, no number of cores gives more than 10×.</p>
""", practice=["Sequential vs Concurrent Waiting", "Amdahl's Law", "Find the Pipeline Bottleneck"])


LESSON("Basics", "The GIL, threads and processes", """
<p>CPython's <b>Global Interpreter Lock</b> lets only one thread execute Python bytecode at a time. Threads still help with I/O because a thread waiting on the network or disk releases the GIL. NumPy, PyTorch and most C extensions also release it during heavy work. (Python 3.13 adds an experimental free-threaded build without the GIL.)</p>
<pre><code class="py">from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import requests

with ThreadPoolExecutor(max_workers=8) as pool:          # I/O-bound
    pages = list(pool.map(requests.get, urls))            # results in input order

def heavy(n):                                             # CPU-bound pure Python
    return sum(i * i for i in range(n))

if __name__ == "__main__":                                # required for processes on macOS/Windows
    with ProcessPoolExecutor() as pool:
        futures = [pool.submit(heavy, n) for n in sizes]
        for f in as_completed(futures):                   # results as they finish
            print(f.result())
</code></pre>
<p><code>map</code> returns results in input order, so one slow early task holds back the rest; <code>as_completed</code> hands you each result as soon as it's ready.</p>
""", practice=["map vs as_completed", "Parallel Word Count: Map Then Reduce", "Limit Concurrency With a Semaphore"])


LESSON("Core", "Race conditions and locks", """
<p>A <b>race condition</b> happens when the result depends on how threads interleave. <code>counter += 1</code> is really read, add, write; if two threads both read before either writes, one increment is lost — and with the GIL switching threads at arbitrary bytecodes, this really happens.</p>
<pre><code class="py">import threading
lock = threading.Lock()
def deposit(n):
    global balance
    with lock:                 # only one thread inside at a time
        balance += n
</code></pre>
<ul>
<li>Keep critical sections small, and never do slow I/O while holding a lock.</li>
<li>Prefer not sharing: give each thread its own data and combine results at the end, or pass messages through a <code>queue.Queue</code> (thread-safe).</li>
<li><b>Lock-free</b> structures use compare-and-swap: try to update only if nobody changed the value since you read it, retry otherwise.</li>
<li>Race detectors (ThreadSanitizer, Eraser) flag shared variables accessed without a common lock.</li>
</ul>
""", practice=["How Often Does the Race Bite?", "Compare-and-Swap Retries", "Detect Races With Locksets"])


LESSON("Core", "Deadlocks and coordination", """
<p>A <b>deadlock</b> needs four conditions at once: mutual exclusion, hold-and-wait, no pre-emption, and a <b>circular wait</b>. Break any one and it can't happen. The practical fix is breaking the cycle with a global <b>lock order</b>: always acquire locks in the same order (e.g. by account id), or use timeouts (<code>lock.acquire(timeout=1)</code>).</p>
<table>
<tr><th>Primitive</th><th>Use it to…</th></tr>
<tr><td><code>Lock</code> / <code>RLock</code></td><td>protect shared state (RLock can be re-acquired by the same thread)</td></tr>
<tr><td><code>Semaphore(k)</code></td><td>allow at most k at once (connection pools, API concurrency limits)</td></tr>
<tr><td><code>Event</code></td><td>signal "something happened" to waiting threads</td></tr>
<tr><td><code>Condition</code></td><td>wait until a condition on shared state becomes true</td></tr>
<tr><td><code>Barrier(n)</code></td><td>make n workers finish a phase before any starts the next</td></tr>
<tr><td>read–write lock</td><td>many readers at once, writers alone (not in the stdlib; databases use them everywhere)</td></tr>
</table>
<p><b>Producer–consumer</b> with a bounded queue is the safest pattern: producers block when the queue is full (<b>backpressure</b>), so a fast producer can't exhaust memory.</p>
""", practice=["Find Deadlocked Threads", "Lock Ordering for Bank Transfers", "Read–Write Lock Timeline", "Barrier Phases and Stragglers", "Producer–Consumer With a Bounded Queue"])


@LD
def generator_scheduler():
    def task(name, steps):
        for i in range(steps):
            yield f"{name} step {i + 1}"
    queue = [task("download", 3), task("parse", 2), task("log", 1)]
    log = []
    while queue:
        t = queue.pop(0)
        try:
            log.append(next(t))
            queue.append(t)
        except StopIteration:
            pass
    return log


LESSON("Advanced", "asyncio: an event loop of coroutines", """
<p>An <code>async def</code> function returns a <b>coroutine</b>, a paused computation (built on the same idea as generators: run until <code>await</code>/<code>yield</code>, hand control back). The <b>event loop</b> keeps a queue of ready tasks and a heap of sleeping ones, runs whichever is ready, and resumes a task when the thing it awaits (a timer, a socket) is done. The demo above interleaves three generators the same way.</p>
<pre><code class="py">import asyncio, httpx

async def fetch(client, url, sem):
    async with sem:                                   # at most 10 requests in flight
        r = await client.get(url, timeout=10)
        return r.status_code

async def main(urls):
    sem = asyncio.Semaphore(10)
    async with httpx.AsyncClient() as client:
        return await asyncio.gather(*(fetch(client, u, sem) for u in urls))

asyncio.run(main(urls))         # in a .py file;  in Jupyter/Colab just:  await main(urls)
</code></pre>
<ul>
<li><b>Never block the loop</b>: <code>time.sleep</code>, <code>requests.get</code> or heavy CPU work inside a coroutine freezes every other task. Use <code>await asyncio.sleep</code>, async clients, or <code>await asyncio.to_thread(blocking_fn)</code>.</li>
<li><b>Structured concurrency</b>: <code>asyncio.TaskGroup</code> (3.11+) waits for all tasks and cancels the rest if one fails; <code>gather(return_exceptions=True)</code> collects errors instead.</li>
<li>Use <code>asyncio.wait_for</code> / <code>asyncio.timeout</code> for deadlines, <code>asyncio.Queue(maxsize=…)</code> for pipelines with backpressure.</li>
</ul>
""", practice=["Build an Event Loop", "One Blocking Call Stalls the Loop", "TaskGroup: Cancel on First Failure", "Coalesce Duplicate Requests"])


LESSON("Advanced", "Scheduling and how the OS shares CPUs", """
<p>Underneath every thread is the operating system's <b>scheduler</b>. Round-robin gives each runnable thread a time slice (quantum) in turn: short quanta feel responsive but waste time on <b>context switches</b>; long quanta behave like first-come-first-served. Real schedulers (Linux CFS/EEVDF) weigh priorities and fairness.</p>
<p>Work with dependencies — build systems, data pipelines, agent tool calls — is a DAG scheduled onto a fixed pool of workers: start any task whose inputs are ready as soon as a worker is free. The <b>critical path</b> bounds the total time no matter how many workers you add.</p>
""", practice=["Round-Robin Scheduling", "Schedule Dependent Tasks on k Workers"])
