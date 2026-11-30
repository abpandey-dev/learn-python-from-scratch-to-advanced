from lib import *
import math
import numpy as np
import heapq
from collections import Counter, deque
from itertools import combinations

TOPIC(
    id="concurrency", title="Concurrency & Async Python", glyph="⇉",
    blurb="Threads, processes and asyncio, and the bugs that come with them: concurrent vs sequential time, semaphores, Amdahl's law, race conditions, deadlocks and lock ordering, compare-and-swap, read–write locks, barriers, producer–consumer backpressure, scheduling, an event loop built from generators, blocking calls, TaskGroup cancellation, request coalescing and result ordering.",
    theory="""
<h3>Cheat sheet</h3>
<table>
<tr><th>Work is mostly…</th><th>Use</th><th>Why</th></tr>
<tr><td>waiting on network / disk (many calls)</td><td><code>asyncio</code></td><td>thousands of tasks on one thread, cheap switching at <code>await</code></td></tr>
<tr><td>waiting, but the library is blocking</td><td><code>ThreadPoolExecutor</code> / <code>asyncio.to_thread</code></td><td>the GIL is released while a thread waits on I/O</td></tr>
<tr><td>CPU-heavy pure Python</td><td><code>ProcessPoolExecutor</code> / <code>multiprocessing</code></td><td>each process has its own interpreter and GIL</td></tr>
<tr><td>CPU-heavy NumPy / PyTorch</td><td>threads are often fine</td><td>the heavy work runs in C with the GIL released</td></tr>
</table>
<pre><code class="py">async def main():
    async with asyncio.TaskGroup() as tg:              # Python 3.11+: cancels the rest if one fails
        tasks = [tg.create_task(fetch(u)) for u in urls]
    return [t.result() for t in tasks]
asyncio.run(main())                                  # in Jupyter: await main()</code></pre>
<p>The practice questions model concurrency deterministically (schedules, interleavings, an event loop made of generators), so they run the same everywhere — including this browser, which can't start real threads.</p>
""")


# 1 ---------------------------------------------------------------
Q(None, "Sequential vs Concurrent Waiting", "Easy", "Why async helps I/O",
  "Each task waits on I/O for the given seconds. Run one after another, the total is the sum; run concurrently (asyncio.gather), it's the longest one. Return both totals and the speed-up, rounded to 4.",
  [(([0.5, 1.2, 0.3, 0.8, 1.0],), (3.8, 1.2, 3.1667))],
  ("Add and compare in a loop.", "O(n)", "O(1)"),
  ("<code>sum</code> and <code>max</code>.", "O(n)", "O(1)"),
  viz=(([1.0, 2.0],)))


@B
def concurrent_time(durations):
    total, longest = 0.0, 0.0
    for d in durations:
        total += d
        if d > longest:
            longest = d
    return (round(total, 4), round(longest, 4), round(total / longest, 4))


@O
def concurrent_time(durations):
    s, m = sum(durations), max(durations)
    return (round(s, 4), round(m, 4), round(s / m, 4))


# 2 ---------------------------------------------------------------
Q(None, "Limit Concurrency With a Semaphore", "Medium", "At most k at once",
  "APIs reject you if you send too many requests at once, so you wrap calls in <code>asyncio.Semaphore(k)</code>. Tasks start in order; each starts as soon as one of the k slots is free. Return each task's start time and the time everything is done.",
  [(([4, 2, 3, 1, 5, 2], 2), ([0, 0, 2, 4, 5, 5], 10)), (([3, 3, 3], 5), ([0, 0, 0], 3))],
  ("Keep a list of running finish times; take the minimum each time a slot is needed.", "O(n · k)", "O(k)"),
  ("A min-heap of slot-free times.", "O(n log k)", "O(k)"),
  viz=(([2, 1, 1], 2)))


@B
def semaphore_schedule(durations, k):
    running, starts = [], []
    for d in durations:
        if len(running) < k:
            t = 0
        else:
            t = min(running)
            running.remove(t)
        starts.append(t)
        running.append(t + d)
    return (starts, max(running))


@O
def semaphore_schedule(durations, k):
    free = [0] * min(k, len(durations))
    starts, end = [], 0
    for d in durations:
        t = heapq.heappop(free)
        starts.append(t)
        heapq.heappush(free, t + d)
        end = max(end, t + d)
    return (starts, end)


# 3 ---------------------------------------------------------------
Q(None, "Amdahl's Law", "Easy", "Why 64 cores don't give 64×",
  "If a fraction p of the work can run in parallel, n workers give a speed-up of 1 / ((1 − p) + p / n), and never more than 1 / (1 − p). Return the speed-ups for each n and the limit, rounded to 4.",
  [((0.9, [1, 2, 4, 8, 16, 64]), ([1.0, 1.8182, 3.0769, 4.7059, 6.4, 8.7671], 10.0)), ((0.5, [2, 1000]), ([1.3333, 1.998], 2.0))],
  ("The formula in a loop.", "O(k)", "O(k)"),
  ("Vectorised with NumPy.", "O(k)", "O(k)"),
  viz=((0.8, [2, 4])))


@B
def amdahl(p, ns):
    return ([round(1 / ((1 - p) + p / n), 4) for n in ns], round(1 / (1 - p), 4))


@O
def amdahl(p, ns):
    n = np.array(ns, dtype=float)
    return ([round(float(v), 4) for v in 1 / ((1 - p) + p / n)], round(1 / (1 - p), 4))


# 4 ---------------------------------------------------------------
Q(None, "How Often Does the Race Bite?", "Medium", "counter += 1 is not atomic",
  "Two threads each run <code>counter += 1</code>, which is really m steps: read, …, write. An update is lost when each thread reads before the other writes. For each m, count all interleavings of the two threads' steps, how many lose an update, and the share (rounded to 4).",
  [(([2, 3, 4],), [(6, 4, 0.6667), (20, 18, 0.9), (70, 68, 0.9714)])],
  ("Generate every interleaving recursively and simulate the counter.", "O(C(2m, m) · m)", "O(m)"),
  ("Choose which time slots thread A gets with <code>combinations</code>; check the read/write order directly.", "O(C(2m, m) · m)", "O(m)"),
  viz=(([2],)))


@B
def race_odds(ms):
    out = []
    for m in ms:
        def walk(a, b, seq):
            if a == m and b == m:
                yield seq
                return
            if a < m:
                yield from walk(a + 1, b, seq + ["A"])
            if b < m:
                yield from walk(a, b + 1, seq + ["B"])
        total = lost = 0
        for seq in walk(0, 0, []):
            counter, local, step = 0, {}, {"A": 0, "B": 0}
            for t in seq:
                if step[t] == 0:
                    local[t] = counter
                if step[t] == m - 1:
                    counter = local[t] + 1
                step[t] += 1
            total += 1
            lost += counter != 2
        out.append((total, lost, round(lost / total, 4)))
    return out


@O
def race_odds(ms):
    out = []
    for m in ms:
        total = lost = 0
        for a_slots in combinations(range(2 * m), m):
            b_slots = [i for i in range(2 * m) if i not in set(a_slots)]
            ra, wa, rb, wb = a_slots[0], a_slots[-1], b_slots[0], b_slots[-1]
            total += 1
            lost += ra < wb and rb < wa
        out.append((total, lost, round(lost / total, 4)))
    return out


# 5 ---------------------------------------------------------------
Q(None, "Find Deadlocked Threads", "Medium", "Cycles in the wait-for graph",
  "<code>holds</code> maps each lock to the thread holding it; <code>waits</code> maps each blocked thread to the lock it wants. A thread is stuck if following 'waits for the holder of …' leads into a cycle. Return the stuck threads, sorted.",
  [(({"L1": "T1", "L2": "T2", "L3": "T3", "L4": "T5"}, {"T1": "L2", "T2": "L1", "T4": "L1", "T3": "L4"}), ['T1', 'T2', 'T4']),
   (({"A": "T1", "B": "T2"}, {"T1": "B"}), [])],
  ("For every thread, follow the chain and see if it ever repeats.", "O(n²)", "O(n)"),
  ("Peel off threads that can finish (Kahn-style, on the reversed graph); whatever is left is deadlocked.", "O(n)", "O(n)"),
  viz=(({"A": "T1", "B": "T2"}, {"T1": "B", "T2": "A"})))


@B
def deadlocked(holds, waits):
    threads = set(holds.values()) | set(waits)
    stuck = []
    for t in sorted(threads):
        seen, cur = set(), t
        while cur in waits and holds.get(waits[cur]) is not None:
            if cur in seen:
                stuck.append(t)
                break
            seen.add(cur)
            cur = holds[waits[cur]]
    return stuck


@O
def deadlocked(holds, waits):
    threads = set(holds.values()) | set(waits)
    nxt = {t: holds.get(waits[t]) for t in waits}
    waiters = {}
    for t, h in nxt.items():
        if h is not None:
            waiters.setdefault(h, []).append(t)
    free = deque(t for t in threads if nxt.get(t) is None)
    done = set(free)
    while free:
        h = free.popleft()
        for t in waiters.get(h, []):
            if t not in done:
                done.add(t)
                free.append(t)
    return sorted(threads - done)


# 6 ---------------------------------------------------------------
Q(None, "Lock Ordering for Bank Transfers", "Easy", "Always lock the lower id first",
  "A transfer from account a to b locks both accounts. If one thread locks a then b and another locks b then a, they can deadlock. Return the safe lock order for every transfer (lower id first) and every pair of transfer indices that could deadlock with the naive from-then-to order.",
  [(([(1, 2), (3, 1), (2, 1), (2, 3), (1, 3), (4, 5)],), ([(1, 2), (1, 3), (1, 2), (2, 3), (1, 3), (4, 5)], [(0, 2), (1, 4)]))],
  ("Compare every pair of transfers.", "O(n²)", "O(n)"),
  ("Group transfers by their unordered account pair; opposite directions in the same group conflict.", "O(n + conflicts)", "O(n)"),
  viz=(([(1, 2), (2, 1)],)))


@B
def lock_order(transfers):
    order = [(min(a, b), max(a, b)) for a, b in transfers]
    risky = []
    for i in range(len(transfers)):
        for j in range(i + 1, len(transfers)):
            if transfers[i] == transfers[j][::-1]:
                risky.append((i, j))
    return (order, risky)


@O
def lock_order(transfers):
    groups = {}
    for i, (a, b) in enumerate(transfers):
        groups.setdefault((min(a, b), max(a, b)), []).append((i, a < b))
    risky = sorted((min(i, j), max(i, j)) for g in groups.values() for (i, d1) in g for (j, d2) in g if i < j and d1 != d2)
    return ([(min(a, b), max(a, b)) for a, b in transfers], risky)


# 7 ---------------------------------------------------------------
Q(None, "Producer–Consumer With a Bounded Queue", "Medium", "Backpressure",
  "A producer makes an item every p time units and puts it on a queue of capacity k, blocking while the queue is full. A consumer takes items one at a time and needs c units each. For n items, return when the consumer finishes and how long the producer spent blocked. A bounded <code>asyncio.Queue(maxsize=k)</code> gives exactly this backpressure.",
  [((6, 1, 3, 2), (19, 4)), ((5, 3, 1, 2), (16, 0))],
  ("Simulate one time unit at a time.", "O(total time)", "O(k)"),
  ("Event formulas: put_i = max(ready_i, take_{i−k}), take_i = max(put_i, take_{i−1} + c).", "O(n)", "O(n)"),
  viz=((3, 1, 2, 1)))


@B
def bounded_queue(n, p, c, k):
    queue, made, taken = deque(), 0, 0
    ready_at, blocked = p, 0
    busy_until, t = 0, 0
    while taken < n:
        if busy_until <= t and queue:
            queue.popleft(); taken += 1; busy_until = t + c
        if made < n and t >= ready_at:
            if len(queue) < k:
                queue.append(made); made += 1; ready_at = t + p
            else:
                blocked += 1
        if busy_until <= t and queue:
            queue.popleft(); taken += 1; busy_until = t + c
        t += 1
    return (busy_until, blocked)


@O
def bounded_queue(n, p, c, k):
    put, take = [0] * n, [0] * n
    ready, blocked = p, 0
    for i in range(n):
        put[i] = max(ready, take[i - k]) if i >= k else ready
        blocked += put[i] - ready
        take[i] = max(put[i], take[i - 1] + c) if i else put[i]
        ready = put[i] + p
    return (take[-1] + c, blocked)


# 8 ---------------------------------------------------------------
Q(None, "Barrier Phases and Stragglers", "Easy", "Everyone waits for the slowest",
  "Each worker does several phases; <code>threading.Barrier</code> makes every worker finish phase i before anyone starts phase i + 1. Given durations[worker][phase], return the total time with barriers, without them (each worker runs straight through), and the total idle time spent waiting at barriers.",
  [(([[2, 3, 1], [4, 1, 2], [3, 2, 5]],), (12, 10, 13))],
  ("Nested loops over phases and workers.", "O(w · p)", "O(1)"),
  ("Column maxima and row sums with NumPy.", "O(w · p)", "O(w · p)"),
  viz=(([[1, 2], [2, 1]],)))


@B
def barrier_time(durations):
    phases = len(durations[0])
    with_b = idle = 0
    for ph in range(phases):
        m = max(w[ph] for w in durations)
        with_b += m
        idle += sum(m - w[ph] for w in durations)
    return (with_b, max(sum(w) for w in durations), idle)


@O
def barrier_time(durations):
    d = np.array(durations)
    col = d.max(0)
    return (int(col.sum()), int(d.sum(1).max()), int((col - d).sum()))


# 9 ---------------------------------------------------------------
Q(None, "Find the Pipeline Bottleneck", "Easy", "Throughput is set by the slowest stage",
  "A pipeline has stages (name, seconds per item, workers). A stage handles workers / seconds items per second. Return every stage's throughput (rounded to 4), the bottleneck stage, and items per minute for the whole pipeline. Adding workers anywhere except the bottleneck changes nothing.",
  [(([("download", 0.5, 4), ("parse", 0.2, 1), ("embed", 1.5, 8), ("store", 0.1, 1)],), ([8.0, 5.0, 5.3333, 10.0], 'parse', 300.0))],
  ("Compute and track the minimum in a loop.", "O(s)", "O(s)"),
  ("A comprehension and <code>min</code> with a key.", "O(s)", "O(s)"),
  viz=(([("a", 1.0, 1), ("b", 2.0, 1)],)))


@B
def bottleneck(stages):
    rates, worst = [], None
    for name, sec, w in stages:
        r = w / sec
        rates.append(round(r, 4))
        if worst is None or r < worst[1]:
            worst = (name, r)
    return (rates, worst[0], round(worst[1] * 60, 4))


@O
def bottleneck(stages):
    rates = [w / s for _, s, w in stages]
    i = min(range(len(stages)), key=rates.__getitem__)
    return ([round(r, 4) for r in rates], stages[i][0], round(rates[i] * 60, 4))


# 10 --------------------------------------------------------------
Q(None, "Read–Write Lock Timeline", "Medium", "Readers share, writers are alone",
  "Operations queue up at time 0 in order. A fair read–write lock lets a run of consecutive readers work together, while a writer needs everyone before it to finish and holds the lock alone. Given (kind, duration) with kind 'R' or 'W', return each start time and the finish time.",
  [(([("R", 3), ("R", 5), ("W", 2), ("R", 1), ("R", 4), ("W", 3), ("R", 2)],), ([0, 0, 5, 7, 7, 11, 14], 16))],
  ("For each op, scan every earlier op it must wait for.", "O(n²)", "O(n)"),
  ("One pass tracking the finish of the last writer and the latest finish so far.", "O(n)", "O(n)"),
  viz=(([("R", 2), ("W", 1)],)))


@B
def rw_lock(ops):
    starts, ends = [], []
    for i, (kind, d) in enumerate(ops):
        if kind == "R":
            s = max([ends[j] for j in range(i) if ops[j][0] == "W"], default=0)
        else:
            s = max(ends[:i], default=0)
        starts.append(s)
        ends.append(s + d)
    return (starts, max(ends))


@O
def rw_lock(ops):
    starts, last_writer_end, latest = [], 0, 0
    for kind, d in ops:
        s = last_writer_end if kind == "R" else latest
        starts.append(s)
        latest = max(latest, s + d)
        if kind == "W":
            last_writer_end = s + d
    return (starts, latest)


# 11 --------------------------------------------------------------
Q(None, "Schedule Dependent Tasks on k Workers", "Hard", "A thread pool meets a DAG",
  "Tasks are (duration, list of tasks they depend on). Whenever a worker is free, it takes the lowest-numbered task whose dependencies are all finished. Return each task's start time and the total time with k workers.",
  [(([(3, []), (2, []), (4, [0]), (1, [0, 1]), (2, [2, 3]), (5, [])], 2), ([0, 0, 3, 7, 8, 2], 10)), (([(3, []), (2, []), (4, [0]), (1, [0, 1]), (2, [2, 3]), (5, [])], 3), ([0, 0, 3, 3, 7, 0], 9))],
  ("Simulate one time unit at a time.", "O(T · n)", "O(n)"),
  ("Jump between events with a heap of running tasks.", "O(n² log n)", "O(n)"),
  viz=(([(1, []), (1, [0])], 1)))


@B
def dag_schedule(tasks, k):
    n = len(tasks)
    start, end = [None] * n, [None] * n
    t = 0
    while any(e is None or e > t for e in end):
        running = sum(1 for i in range(n) if start[i] is not None and end[i] > t)
        for i in range(n):
            if running >= k:
                break
            if start[i] is None and all(end[d] is not None and end[d] <= t for d in tasks[i][1]):
                start[i], end[i] = t, t + tasks[i][0]
                running += 1
        t += 1
    return (start, max(end))


@O
def dag_schedule(tasks, k):
    n = len(tasks)
    start, done = [None] * n, set()
    running, t = [], 0
    while len(done) < n:
        while running and running[0][0] <= t:
            done.add(heapq.heappop(running)[1])
        for i in range(n):
            if len(running) >= k:
                break
            if start[i] is None and all(d in done for d in tasks[i][1]):
                start[i] = t
                heapq.heappush(running, (t + tasks[i][0], i))
        if len(done) < n:
            t = running[0][0]
    return (start, t)


# 12 --------------------------------------------------------------
Q(None, "Build an Event Loop", "Hard", "What asyncio does underneath",
  "Each task is (name, sleeps): it runs, then awaits sleep(sleeps[0]), runs again, awaits sleep(sleeps[1]) and so on, then finishes. All tasks are ready at time 0. The loop always runs the ready task with the earliest wake-up time (ties: whoever was scheduled first). Running takes no time. Return the log of (time, task name) for every run.",
  [(([("A", [2, 1]), ("B", [1, 1, 1]), ("C", [3])],), [(0, 'A'), (0, 'B'), (0, 'C'), (1, 'B'), (2, 'A'), (2, 'B'), (3, 'C'), (3, 'A'), (3, 'B')])],
  ("Keep a list of (wake time, order, task) and scan it for the minimum each step.", "O(r · n)", "O(n)"),
  ("A heap keyed by (wake time, order) — exactly how asyncio's scheduler works.", "O(r log n)", "O(n)"),
  viz=(([("A", [1]), ("B", [])],)))


@B
def event_loop(tasks):
    ready = [(0, i, name, 0) for i, (name, _) in enumerate(tasks)]
    sleeps = dict(tasks)
    order, log = len(tasks), []
    while ready:
        best = min(range(len(ready)), key=lambda j: ready[j][:2])
        t, _, name, step = ready.pop(best)
        log.append((t, name))
        if step < len(sleeps[name]):
            ready.append((t + sleeps[name][step], order, name, step + 1))
            order += 1
    return log


@O
def event_loop(tasks):
    sleeps = dict(tasks)
    heap = [(0, i, name, 0) for i, (name, _) in enumerate(tasks)]
    heapq.heapify(heap)
    order, log = len(tasks), []
    while heap:
        t, _, name, step = heapq.heappop(heap)
        log.append((t, name))
        if step < len(sleeps[name]):
            heapq.heappush(heap, (t + sleeps[name][step], order, name, step + 1))
            order += 1
    return log


# 13 --------------------------------------------------------------
Q(None, "One Blocking Call Stalls the Loop", "Hard", "time.sleep inside async code",
  "Tasks are (name, steps); each step is ('await', d) — the task sleeps and others can run — or ('block', d) — a blocking call like <code>time.sleep</code> or a sync HTTP client that freezes the whole loop for d. All start at 0; the loop picks the earliest ready task (ties: scheduled first). Return each task's finish time.",
  [(([("A", [("await", 2)]), ("B", [("await", 2)]), ("C", [("await", 2)])],), [2, 2, 2]),
   (([("A", [("block", 2)]), ("B", [("await", 2)]), ("C", [("await", 2)])],), [2, 4, 4]),
   (([("fetch", [("await", 1), ("block", 3), ("await", 1)]), ("ui", [("await", 1), ("await", 1), ("await", 1)])],), [5, 6])],
  ("Scan the ready list for the earliest task each time.", "O(s · n)", "O(n)"),
  ("A heap of (ready time, order, task), with a loop clock that blocking steps push forward.", "O(s log n)", "O(n)"),
  viz=(([("A", [("block", 1)]), ("B", [("await", 1)])],)))


@B
def blocking_loop(tasks):
    steps = dict(tasks)
    ready = [(0, i, name, 0) for i, (name, _) in enumerate(tasks)]
    clock, order, finish = 0, len(tasks), {}
    while ready:
        j = min(range(len(ready)), key=lambda x: ready[x][:2])
        t, _, name, k = ready.pop(j)
        clock = max(clock, t)
        if k == len(steps[name]):
            finish[name] = clock
            continue
        kind, d = steps[name][k]
        if kind == "block":
            clock += d
            ready.append((clock, order, name, k + 1))
        else:
            ready.append((clock + d, order, name, k + 1))
        order += 1
    return [finish[name] for name, _ in tasks]


@O
def blocking_loop(tasks):
    steps = dict(tasks)
    heap = [(0, i, name, 0) for i, (name, _) in enumerate(tasks)]
    clock, order, finish = 0, len(tasks), {}
    while heap:
        t, _, name, k = heapq.heappop(heap)
        clock = max(clock, t)
        if k == len(steps[name]):
            finish[name] = clock
            continue
        kind, d = steps[name][k]
        if kind == "block":
            clock += d
        heapq.heappush(heap, (clock if kind == "block" else clock + d, order, name, k + 1))
        order += 1
    return [finish[name] for name, _ in tasks]


# 14 --------------------------------------------------------------
Q(None, "Round-Robin Scheduling", "Medium", "How an OS shares one CPU",
  "Processes all arrive at time 0 in order. Each turn, the front process runs for up to <code>quantum</code> units, then goes to the back if it isn't done. Return each process's completion time and the average waiting time (completion − burst), rounded to 4.",
  [(([5, 3, 8, 6], 2), ([16, 11, 22, 20], 11.75)), (([4, 4, 4], 10), ([4, 8, 12], 4.0))],
  ("Advance one time unit at a time.", "O(total burst)", "O(n)"),
  ("A deque; each turn jumps the clock by min(quantum, remaining).", "O(total burst / quantum)", "O(n)"),
  viz=(([3, 2], 2)))


@B
def round_robin(bursts, quantum):
    left = bursts[:]
    queue = list(range(len(bursts)))
    done, t = [0] * len(bursts), 0
    while queue:
        i = queue.pop(0)
        used = 0
        while used < quantum and left[i] > 0:
            t += 1; used += 1; left[i] -= 1
        if left[i] > 0:
            queue.append(i)
        else:
            done[i] = t
    wait = sum(done[i] - bursts[i] for i in range(len(bursts))) / len(bursts)
    return (done, round(wait, 4))


@O
def round_robin(bursts, quantum):
    left, q = bursts[:], deque(range(len(bursts)))
    done, t = [0] * len(bursts), 0
    while q:
        i = q.popleft()
        run = min(quantum, left[i])
        t += run
        left[i] -= run
        if left[i]:
            q.append(i)
        else:
            done[i] = t
    return (done, round(sum(d - b for d, b in zip(done, bursts)) / len(bursts), 4))


# 15 --------------------------------------------------------------
Q(None, "Compare-and-Swap Retries", "Medium", "Lock-free counters",
  "Each thread increments a shared counter lock-free: load the value, then CAS (set to value + 1 only if the counter still equals what it loaded); if the CAS fails it loads again. <code>schedule</code> says which thread takes its next step; steps of finished threads are ignored. Return the final counter, the number of failed CAS attempts, and which threads finished.",
  [((3, [0, 1, 0, 1, 1, 2, 2, 1, 2]), (2, 2, [0, 2])), ((2, [0, 0, 1, 1]), (2, 0, [0, 1]))],
  ("Simulate with lists for each thread's state.", "O(s)", "O(t)"),
  ("The same simulation with a dictionary of loaded values.", "O(s)", "O(t)"),
  viz=((2, [0, 1, 0, 1, 1])))


@B
def cas_counter(threads, schedule):
    counter, fails = 0, 0
    loaded = [None] * threads
    finished = [False] * threads
    for t in schedule:
        if finished[t]:
            continue
        if loaded[t] is None:
            loaded[t] = counter
        elif counter == loaded[t]:
            counter += 1
            finished[t] = True
        else:
            fails += 1
            loaded[t] = None
    return (counter, fails, [i for i in range(threads) if finished[i]])


@O
def cas_counter(threads, schedule):
    counter, fails, loaded, finished = 0, 0, {}, set()
    for t in schedule:
        if t in finished:
            continue
        if t not in loaded:
            loaded[t] = counter
        elif loaded.pop(t) == counter:
            counter += 1
            finished.add(t)
        else:
            fails += 1
    return (counter, fails, sorted(finished))


# 16 --------------------------------------------------------------
Q(None, "Parallel Word Count: Map Then Reduce", "Easy", "Split work across processes",
  "<code>ProcessPoolExecutor.map</code> over chunks: split the documents into contiguous chunks of size ceil(n / workers) (so there may be fewer chunks than workers), count words in each chunk (map), then add the counters (reduce). Return the chunk sizes and the top 3 (word, count), most frequent first, ties alphabetical.",
  [((["the cat sat", "the dog sat", "a cat and a dog", "the end"], 3), ([2, 2], [('the', 3), ('a', 2), ('cat', 2)]))],
  ("One loop over every word with a dictionary.", "O(words)", "O(vocabulary)"),
  ("A Counter per chunk, merged with <code>sum(..., Counter())</code>.", "O(words)", "O(workers · vocabulary)"),
  viz=((["a b", "b c"], 2)))


@B
def parallel_word_count(docs, workers):
    size = -(-len(docs) // workers)
    sizes = [len(docs[i:i + size]) for i in range(0, len(docs), size)]
    counts = {}
    for d in docs:
        for w in d.split():
            counts[w] = counts.get(w, 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return (sizes, top)


@O
def parallel_word_count(docs, workers):
    size = math.ceil(len(docs) / workers)
    chunks = [docs[i:i + size] for i in range(0, len(docs), size)]
    partial = [Counter(w for d in ch for w in d.split()) for ch in chunks]
    total = sum(partial, Counter())
    return ([len(c) for c in chunks], sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))[:3])


# 17 --------------------------------------------------------------
Q(None, "Coalesce Duplicate Requests", "Medium", "singleflight for expensive calls",
  "Requests (time, key) arrive in time order and each backend call takes d. If a call for the same key is still in flight (finishes after this request arrives), the request waits for it instead of calling again. Return how many backend calls were made and when each request gets its answer. This keeps a thundering herd off an LLM or database.",
  [(([(0, "a"), (1, "a"), (1, "b"), (4, "a"), (5, "a"), (5, "b"), (9, "a")], 5), (3, [5, 5, 6, 5, 10, 6, 10]))],
  ("Search every earlier call for one with the same key still running.", "O(n²)", "O(n)"),
  ("A dictionary from key to the finish time of its in-flight call.", "O(n)", "O(keys)"),
  viz=(([(0, "x"), (1, "x")], 2)))


@B
def coalesce(requests, d):
    calls, answers = [], []
    for t, key in requests:
        joined = None
        for k2, end in calls:
            if k2 == key and end > t:
                joined = end
        if joined is None:
            joined = t + d
            calls.append((key, joined))
        answers.append(joined)
    return (len(calls), answers)


@O
def coalesce(requests, d):
    inflight, calls, answers = {}, 0, []
    for t, key in requests:
        if inflight.get(key, -1) <= t:
            inflight[key] = t + d
            calls += 1
        answers.append(inflight[key])
    return (calls, answers)


# 18 --------------------------------------------------------------
Q(None, "Detect Races With Locksets", "Medium", "How race detectors think",
  "Each access is (thread, variable, 'R' or 'W', locks held). Two accesses race if they come from different threads, touch the same variable, at least one writes, and they hold no lock in common. Return the variables with a race, sorted.",
  [(([("T1", "x", "W", ["m"]), ("T2", "x", "R", ["m"]), ("T1", "y", "W", []), ("T2", "y", "W", ["m"]), ("T1", "z", "R", []), ("T2", "z", "R", []), ("T3", "w", "W", ["a", "b"]), ("T1", "w", "W", ["b"])],), ['y'])],
  ("Compare every pair of accesses.", "O(n²)", "O(1)"),
  ("Group by variable first, then compare only within a variable.", "O(Σ per-variable²)", "O(n)"),
  viz=(([("T1", "v", "W", []), ("T2", "v", "R", [])],)))


@B
def lockset_races(accesses):
    racy = set()
    for i in range(len(accesses)):
        for j in range(i + 1, len(accesses)):
            t1, v1, o1, l1 = accesses[i]
            t2, v2, o2, l2 = accesses[j]
            if v1 == v2 and t1 != t2 and "W" in (o1, o2) and not set(l1) & set(l2):
                racy.add(v1)
    return sorted(racy)


@O
def lockset_races(accesses):
    by_var = {}
    for t, v, op, locks in accesses:
        by_var.setdefault(v, []).append((t, op, frozenset(locks)))
    return sorted(v for v, acc in by_var.items()
                  if any(a[0] != b[0] and "W" in (a[1], b[1]) and not a[2] & b[2] for a, b in combinations(acc, 2)))


# 19 --------------------------------------------------------------
Q(None, "TaskGroup: Cancel on First Failure", "Medium", "Structured concurrency",
  "Tasks (name, duration, fails) all start at 0 inside an <code>asyncio.TaskGroup</code>. When the first task fails, every task still running is cancelled. Return the tasks that completed, the ones cancelled, and when the group exits. (Plain <code>gather</code> would let the others keep running.)",
  [(([("users", 2, False), ("orders", 5, False), ("search", 3, True), ("ads", 1, False), ("recs", 4, False)],), (['users', 'ads'], ['orders', 'recs'], 3)),
   (([("a", 2, False), ("b", 1, False)],), (['a', 'b'], [], 2))],
  ("Sort tasks by duration and walk until the first failure.", "O(n log n)", "O(n)"),
  ("One pass for the earliest failure time, one pass to split the tasks.", "O(n)", "O(n)"),
  viz=(([("a", 1, False), ("b", 2, True), ("c", 3, False)],)))


@B
def task_group(tasks):
    order = sorted(range(len(tasks)), key=lambda i: (tasks[i][1], i))
    fail_at = None
    for i in order:
        if tasks[i][2]:
            fail_at = tasks[i][1]
            break
    if fail_at is None:
        return ([n for n, _, _ in tasks], [], max(d for _, d, _ in tasks))
    done = [n for n, d, f in tasks if not f and d <= fail_at]
    cancelled = [n for n, d, f in tasks if not f and d > fail_at]
    return (done, cancelled, fail_at)


@O
def task_group(tasks):
    fail_at = min((d for _, d, f in tasks if f), default=None)
    if fail_at is None:
        return ([n for n, _, _ in tasks], [], max(d for _, d, _ in tasks))
    ok = [(n, d) for n, d, f in tasks if not f]
    return ([n for n, d in ok if d <= fail_at], [n for n, d in ok if d > fail_at], fail_at)


# 20 --------------------------------------------------------------
Q(None, "map vs as_completed", "Easy", "When do you get each result?",
  "Pool tasks finish at the given times. <code>executor.map</code> yields results in input order, so result i arrives only when results 0..i are all done; <code>as_completed</code> yields each as soon as it finishes (ties by index). Return map's yield times and as_completed's order of indices.",
  [(([4, 1, 3, 7, 2, 5],), ([4, 4, 4, 7, 7, 7], [1, 4, 2, 0, 5, 3]))],
  ("For each i, take the max of all earlier finish times.", "O(n²)", "O(n)"),
  ("A running maximum, and one sort for the completion order.", "O(n log n)", "O(n)"),
  viz=(([3, 1, 2],)))


@B
def result_order(finish):
    yields = [max(finish[:i + 1]) for i in range(len(finish))]
    remaining, order = list(range(len(finish))), []
    while remaining:
        best = min(remaining, key=lambda i: (finish[i], i))
        order.append(best)
        remaining.remove(best)
    return (yields, order)


@O
def result_order(finish):
    yields, m = [], 0
    for f in finish:
        m = max(m, f)
        yields.append(m)
    return (yields, sorted(range(len(finish)), key=lambda i: (finish[i], i)))
