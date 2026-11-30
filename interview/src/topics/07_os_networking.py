from lib import *
import math
import numpy as np
import heapq
import bisect
import ipaddress
from collections import OrderedDict, deque
from itertools import permutations

TOPIC(
    id="os-networking", title="OS & Networking Fundamentals", glyph="⌬",
    blurb="The CS-fundamentals round: CPU scheduling, page replacement and Belady's anomaly, address translation and the TLB, the banker's algorithm, memory allocation, disk scheduling, process states and fork(); subnets and longest-prefix routing, the TCP handshake, windows and congestion control, round trips for HTTPS and QUIC, DNS caching, HTTP parsing, checksums and IP fragmentation.",
    theory="""
<h3>Cheat sheet</h3>
<table>
<tr><th>OS</th><th>Networking</th></tr>
<tr><td>process = own memory; thread = shared memory, own stack</td><td>TCP: reliable, ordered, connection (3-way handshake); UDP: fire-and-forget datagrams</td></tr>
<tr><td>virtual address = page number + offset; the TLB caches translations</td><td>throughput ≤ window / RTT; bandwidth-delay product = bandwidth × RTT</td></tr>
<tr><td>page fault → load from disk; thrashing = too many faults</td><td>HTTPS first byte: TCP 1 RTT + TLS 1.3 1 RTT + request 1 RTT</td></tr>
<tr><td>deadlock = mutual exclusion + hold-and-wait + no pre-emption + circular wait</td><td>DNS: resolver → root → TLD → authoritative, cached by TTL</td></tr>
</table>
<p>Each question simulates the mechanism in plain Python, the way you'd reason through it on a whiteboard.</p>
""")


# 1 ---------------------------------------------------------------
Q(None, "FCFS vs Shortest Job First", "Easy", "Non-pre-emptive CPU scheduling",
  "Processes are (arrival, burst). FCFS runs them in arrival order; non-pre-emptive SJF, whenever the CPU is free, runs the shortest arrived job (ties: earlier arrival, then index). Return the average waiting time (start − arrival) for each, rounded to 2.",
  [(([(0, 8), (1, 4), (2, 9), (3, 5)],), (8.75, 7.75)), (([(0, 3), (0, 1), (0, 2)],), (2.33, 1.33))],
  ("For SJF, scan every unfinished job each time the CPU frees up.", "O(n²)", "O(n)"),
  ("Sort by arrival and push arrived jobs into a min-heap keyed by (burst, arrival, index).", "O(n log n)", "O(n)"),
  viz=(([(0, 2), (0, 1)],)))


@B
def fcfs_vs_sjf(procs):
    n = len(procs)
    order = sorted(range(n), key=lambda i: (procs[i][0], i))
    t = wait_f = 0
    for i in order:
        t = max(t, procs[i][0])
        wait_f += t - procs[i][0]
        t += procs[i][1]
    done, t, wait_s = set(), 0, 0
    while len(done) < n:
        ready = [i for i in range(n) if i not in done and procs[i][0] <= t]
        if not ready:
            t = min(procs[i][0] for i in range(n) if i not in done)
            continue
        i = min(ready, key=lambda j: (procs[j][1], procs[j][0], j))
        wait_s += t - procs[i][0]
        t += procs[i][1]
        done.add(i)
    return (round(wait_f / n, 2), round(wait_s / n, 2))


@O
def fcfs_vs_sjf(procs):
    n = len(procs)
    order = sorted(range(n), key=lambda i: (procs[i][0], i))
    t = wait_f = 0
    for i in order:
        t = max(t, procs[i][0])
        wait_f += t - procs[i][0]
        t += procs[i][1]
    heap, k, t, wait_s = [], 0, 0, 0
    while k < n or heap:
        while k < n and procs[order[k]][0] <= t:
            i = order[k]
            heapq.heappush(heap, (procs[i][1], procs[i][0], i))
            k += 1
        if not heap:
            t = procs[order[k]][0]
            continue
        burst, arr, i = heapq.heappop(heap)
        wait_s += t - arr
        t += burst
    return (round(wait_f / n, 2), round(wait_s / n, 2))


# 2 ---------------------------------------------------------------
Q(None, "Page Replacement: FIFO, LRU and Optimal", "Medium", "Count page faults",
  "With <code>frames</code> physical frames, count the page faults for a reference string under FIFO, LRU and Optimal (evict the page used furthest in the future; ties: lowest page number). The second test shows Belady's anomaly: FIFO can fault more with more frames.",
  [(([7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1], 3), (15, 12, 9)), (([1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5], 3), (9, 10, 7)), (([1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5], 4), (10, 8, 6))],
  ("Lists for every policy; Optimal scans the rest of the string for each candidate.", "O(n · f) / O(n² · f)", "O(f)"),
  ("A deque for FIFO, an OrderedDict for LRU, and precomputed next-use positions for Optimal.", "O(n · f)", "O(n + f)"),
  viz=(([1, 2, 1, 3, 1], 2)))


@B
def page_faults(refs, frames):
    def fifo():
        mem, faults = [], 0
        for p in refs:
            if p not in mem:
                faults += 1
                if len(mem) == frames:
                    mem.pop(0)
                mem.append(p)
        return faults

    def lru():
        mem, faults = [], 0
        for p in refs:
            if p in mem:
                mem.remove(p)
            else:
                faults += 1
                if len(mem) == frames:
                    mem.pop(0)
            mem.append(p)
        return faults

    def opt():
        mem, faults = [], 0
        for i, p in enumerate(refs):
            if p in mem:
                continue
            faults += 1
            if len(mem) == frames:
                def next_use(q):
                    rest = refs[i + 1:]
                    return rest.index(q) if q in rest else float("inf")
                victim = max(mem, key=lambda q: (next_use(q), -q))
                mem.remove(victim)
            mem.append(p)
        return faults
    return (fifo(), lru(), opt())


@O
def page_faults(refs, frames):
    q, inq, f1 = deque(), set(), 0
    for p in refs:
        if p not in inq:
            f1 += 1
            if len(q) == frames:
                inq.discard(q.popleft())
            q.append(p)
            inq.add(p)
    od, f2 = OrderedDict(), 0
    for p in refs:
        if p in od:
            od.move_to_end(p)
        else:
            f2 += 1
            if len(od) == frames:
                od.popitem(last=False)
            od[p] = True
    nxt, last = [0] * len(refs), {}
    for i in range(len(refs) - 1, -1, -1):
        nxt[i] = last.get(refs[i], float("inf"))
        last[refs[i]] = i
    mem, f3 = {}, 0
    for i, p in enumerate(refs):
        if p not in mem:
            f3 += 1
            if len(mem) == frames:
                victim = max(mem, key=lambda x: (mem[x], -x))
                del mem[victim]
        mem[p] = nxt[i]
    return (f1, f2, f3)


# 3 ---------------------------------------------------------------
Q(None, "Translate a Virtual Address", "Easy", "Page number and offset",
  "With a page size (a power of two) and a page table mapping page → frame (None = not in memory), translate each virtual address to a physical address, or 'PAGE FAULT'.",
  [((4096, [5, None, 2, 7], [100, 4100, 8200, 12291, 20000]), [20580, 'PAGE FAULT', 8200, 28675, 'PAGE FAULT'])],
  ("Divide and take the remainder.", "O(n)", "O(n)"),
  ("Bit tricks: page = addr >> log2(size), offset = addr & (size − 1), physical = (frame << bits) | offset.", "O(n)", "O(n)"),
  viz=((256, [3, None], [10, 300])))


@B
def translate(page_size, table, addrs):
    out = []
    for a in addrs:
        page, off = a // page_size, a % page_size
        if page >= len(table) or table[page] is None:
            out.append("PAGE FAULT")
        else:
            out.append(table[page] * page_size + off)
    return out


@O
def translate(page_size, table, addrs):
    bits = page_size.bit_length() - 1
    out = []
    for a in addrs:
        page = a >> bits
        frame = table[page] if page < len(table) else None
        out.append("PAGE FAULT" if frame is None else (frame << bits) | (a & (page_size - 1)))
    return out


# 4 ---------------------------------------------------------------
Q(None, "TLB Hit Ratio and Access Time", "Medium", "Caching address translations",
  "A TLB with <code>size</code> entries caches page translations with LRU eviction. For the page references, count the hit ratio, then the effective access time EAT = h·(t + m) + (1 − h)·(t + 2m) for TLB time t and memory time m (a miss needs one extra memory read for the page table). Round both to 4.",
  [(([1, 2, 3, 1, 2, 4, 1, 5, 2, 1, 3, 1], 3, 2, 100), (0.4167, 160.3333))],
  ("Keep the TLB as a list in recency order.", "O(n · size)", "O(size)"),
  ("An OrderedDict as the LRU TLB.", "O(n)", "O(size)"),
  viz=(([1, 1, 2], 1, 1, 10)))


@B
def tlb(pages, size, t, m):
    cache, hits = [], 0
    for p in pages:
        if p in cache:
            hits += 1
            cache.remove(p)
        elif len(cache) == size:
            cache.pop(0)
        cache.append(p)
    h = hits / len(pages)
    return (round(h, 4), round(h * (t + m) + (1 - h) * (t + 2 * m), 4))


@O
def tlb(pages, size, t, m):
    cache, hits = OrderedDict(), 0
    for p in pages:
        if p in cache:
            hits += 1
            cache.move_to_end(p)
        else:
            if len(cache) == size:
                cache.popitem(last=False)
            cache[p] = True
    h = hits / len(pages)
    return (round(h, 4), round(t + m + (1 - h) * m, 4))


# 5 ---------------------------------------------------------------
Q(None, "Banker's Algorithm", "Medium", "Is the system in a safe state?",
  "Given available resources, each process's maximum need and current allocation, return the safe sequence that runs the lowest-numbered runnable process first (a process can run if its remaining need ≤ available; it then releases its allocation), or [] if the state is unsafe.",
  [(([3, 3, 2], [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]], [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]), [1, 3, 0, 2, 4]),
   (([0, 0, 1], [[2, 1, 1], [1, 2, 1]], [[1, 0, 0], [0, 1, 0]]), [])],
  ("Try every ordering of processes in lexicographic order; return the first one that never gets stuck.", "O(n! · n · r)", "O(n)"),
  ("Repeatedly run the lowest-numbered process that fits — running a process only frees resources, so greedy never hurts.", "O(n² · r)", "O(n + r)"),
  viz=(([1], [[2], [1]], [[1], [0]])))


@B
def bankers(available, maximum, allocation):
    n = len(maximum)
    for order in permutations(range(n)):
        work, ok = list(available), True
        for i in order:
            need = [mx - al for mx, al in zip(maximum[i], allocation[i])]
            if any(nd > w for nd, w in zip(need, work)):
                ok = False
                break
            work = [w + a for w, a in zip(work, allocation[i])]
        if ok:
            return list(order)
    return []


@O
def bankers(available, maximum, allocation):
    n = len(maximum)
    need = [[mx - al for mx, al in zip(maximum[i], allocation[i])] for i in range(n)]
    work, done, seq = list(available), [False] * n, []
    while len(seq) < n:
        for i in range(n):
            if not done[i] and all(nd <= w for nd, w in zip(need[i], work)):
                work = [w + a for w, a in zip(work, allocation[i])]
                done[i] = True
                seq.append(i)
                break
        else:
            return []
    return seq


# 6 ---------------------------------------------------------------
Q(None, "First Fit, Best Fit, Worst Fit", "Medium", "Contiguous memory allocation",
  "Free holes have the given sizes. Each request takes part of one hole (which shrinks). First fit takes the first hole big enough, best fit the smallest big-enough hole, worst fit the largest (ties: lowest index). Return the hole index used for each request (−1 if none) under each strategy.",
  [(([100, 500, 200, 300, 600], [212, 417, 112, 426]), ([1, 4, 1, -1], [3, 1, 2, 4], [4, 1, 4, -1]))],
  ("Scan all holes for every request, three times.", "O(r · h)", "O(h)"),
  ("Same scans for first fit; a sorted list with <code>bisect</code> for best fit and for worst fit.", "O(r · h) / O(r log h)", "O(h)"),
  viz=(([10, 20], [15, 5])))


@B
def allocate(holes, requests):
    def run(pick):
        h, out = list(holes), []
        for r in requests:
            fits = [i for i in range(len(h)) if h[i] >= r]
            if not fits:
                out.append(-1)
                continue
            i = pick(fits, h)
            h[i] -= r
            out.append(i)
        return out
    return (run(lambda f, h: f[0]), run(lambda f, h: min(f, key=lambda i: (h[i], i))), run(lambda f, h: max(f, key=lambda i: (h[i], -i))))


@O
def allocate(holes, requests):
    h, first = list(holes), []
    for r in requests:
        i = next((i for i, s in enumerate(h) if s >= r), -1)
        if i >= 0:
            h[i] -= r
        first.append(i)

    def sorted_fit(best):
        srt, out = sorted((s, i) for i, s in enumerate(holes)), []
        for r in requests:
            if best:
                k = bisect.bisect_left(srt, (r, -1))
            else:
                k = len(srt) - 1
                if k >= 0:
                    k = bisect.bisect_left(srt, (srt[-1][0], -1))
            if k >= len(srt) or k < 0 or srt[k][0] < r:
                out.append(-1)
                continue
            s, i = srt.pop(k)
            bisect.insort(srt, (s - r, i))
            out.append(i)
        return out
    return (first, sorted_fit(True), sorted_fit(False))


# 7 ---------------------------------------------------------------
Q(None, "Disk Scheduling: FCFS, SSTF and LOOK", "Medium", "Total head movement",
  "The disk head starts at <code>head</code>. Return the total cylinders moved to serve the requests with FCFS (in order), SSTF (nearest next; ties: lower cylinder) and LOOK (sweep upward to the last request, then reverse).",
  [(([98, 183, 37, 122, 14, 124, 65, 67], 53), (640, 236, 299))],
  ("SSTF scans every pending request each step.", "O(n²)", "O(n)"),
  ("Sort once: SSTF and LOOK both work with two pointers around the head's position.", "O(n log n)", "O(n)"),
  viz=(([10, 40, 20], 25)))


@B
def disk_schedule(requests, head):
    fcfs, pos = 0, head
    for r in requests:
        fcfs += abs(r - pos); pos = r
    pending, pos, sstf = list(requests), head, 0
    while pending:
        r = min(pending, key=lambda x: (abs(x - pos), x))
        sstf += abs(r - pos); pos = r
        pending.remove(r)
    up = sorted(r for r in requests if r >= head)
    down = sorted((r for r in requests if r < head), reverse=True)
    look, pos = 0, head
    for r in up + down:
        look += abs(r - pos); pos = r
    return (fcfs, sstf, look)


@O
def disk_schedule(requests, head):
    fcfs = sum(abs(b - a) for a, b in zip([head] + requests, requests))
    s = sorted(requests)
    j = bisect.bisect_left(s, head)
    lo, hi, pos, sstf = j - 1, j, head, 0
    while lo >= 0 or hi < len(s):
        if hi >= len(s) or (lo >= 0 and pos - s[lo] <= s[hi] - pos):
            sstf += pos - s[lo]; pos = s[lo]; lo -= 1
        else:
            sstf += s[hi] - pos; pos = s[hi]; hi += 1
    top = s[-1] if s[-1] >= head else head
    look = (top - head) + (top - s[0] if s[0] < head else 0)
    return (fcfs, sstf, look)


# 8 ---------------------------------------------------------------
Q(None, "Process State Transitions", "Easy", "The five-state model",
  "A process moves new → ready (admit), ready → running (dispatch), running → ready (interrupt), running → waiting (io), waiting → ready (io_done), running → terminated (exit). Starting from 'new', apply the events; return the final state, or 'INVALID at i' for the first impossible event.",
  [((["admit", "dispatch", "io", "io_done", "dispatch", "interrupt", "dispatch", "exit"],), 'terminated'), ((["admit", "io"],), 'INVALID at 1')],
  ("An if/elif for every state.", "O(n)", "O(1)"),
  ("A transition table {(state, event): next}.", "O(n)", "O(1)"),
  viz=((["admit", "dispatch"],)))


@B
def process_states(events):
    s = "new"
    for i, e in enumerate(events):
        if s == "new" and e == "admit":
            s = "ready"
        elif s == "ready" and e == "dispatch":
            s = "running"
        elif s == "running" and e == "interrupt":
            s = "ready"
        elif s == "running" and e == "io":
            s = "waiting"
        elif s == "waiting" and e == "io_done":
            s = "ready"
        elif s == "running" and e == "exit":
            s = "terminated"
        else:
            return f"INVALID at {i}"
    return s


@O
def process_states(events):
    moves = {("new", "admit"): "ready", ("ready", "dispatch"): "running", ("running", "interrupt"): "ready",
             ("running", "io"): "waiting", ("waiting", "io_done"): "ready", ("running", "exit"): "terminated"}
    s = "new"
    for i, e in enumerate(events):
        if (s, e) not in moves:
            return f"INVALID at {i}"
        s = moves[(s, e)]
    return s


# 9 ---------------------------------------------------------------
Q(None, "How Many Processes Does fork() Make?", "Easy", "Every process runs the rest of the program",
  "A program is a list of steps, 'fork' or 'print'. Each fork duplicates every running process; each print runs once per running process. Return the final number of processes and the total number of lines printed.",
  [((["fork", "fork", "print"],), (4, 4)), ((["print", "fork", "print", "fork", "fork", "print"],), (8, 11))],
  ("Simulate a list of processes, each executing the remaining steps.", "O(2^forks · steps)", "O(2^forks)"),
  ("Keep a count: fork doubles it, print adds the current count.", "O(steps)", "O(1)"),
  viz=((["fork", "print"],)))


@B
def fork_count(steps):
    procs, printed = [0], 0
    for _ in steps:
        new = []
        for pc in procs:
            if steps[pc] == "fork":
                new += [pc + 1, pc + 1]
            else:
                printed += 1
                new.append(pc + 1)
        procs = new
    return (len(procs), printed)


@O
def fork_count(steps):
    n, printed = 1, 0
    for s in steps:
        if s == "fork":
            n *= 2
        else:
            printed += n
    return (n, printed)


# 10 --------------------------------------------------------------
Q(None, "The Cost of Context Switches", "Easy", "Time slices vs overhead",
  "With a time quantum q and a context-switch cost s, the CPU does useful work for q out of every q + s. Return the CPU efficiency (rounded to 4) for each quantum, and the smallest quantum (from the list) that keeps efficiency at or above <code>target</code> (−1 if none). Short quanta feel responsive but waste CPU.",
  [(([1, 2, 5, 10, 20, 50], 1, 0.9), ([0.5, 0.6667, 0.8333, 0.9091, 0.9524, 0.9804], 10))],
  ("Compute and check each in a loop.", "O(k)", "O(k)"),
  ("Vectorise, then take the first quantum meeting the target from the sorted list.", "O(k log k)", "O(k)"),
  viz=(([1, 4], 1, 0.75)))


@B
def switch_cost(quanta, s, target):
    eff, best = [], -1
    for q in quanta:
        e = q / (q + s)
        eff.append(round(e, 4))
        if e >= target and (best == -1 or q < best):
            best = q
    return (eff, best)


@O
def switch_cost(quanta, s, target):
    q = np.array(quanta, dtype=float)
    e = q / (q + s)
    ok = sorted(int(x) for x, v in zip(quanta, e) if v >= target)
    return ([round(float(v), 4) for v in e], ok[0] if ok else -1)


# 11 --------------------------------------------------------------
Q(None, "Subnet Calculator", "Medium", "CIDR in binary",
  "For an address in CIDR form like '192.168.10.77/26', return the network address, broadcast address, first and last usable host, and the number of usable hosts (2^(32 − prefix) − 2; for /31 and /32 return the count of addresses and use the network/broadcast as hosts).",
  [(("192.168.10.77/26",), ('192.168.10.64', '192.168.10.127', '192.168.10.65', '192.168.10.126', 62)), (("10.0.5.200/20",), ('10.0.0.0', '10.0.15.255', '10.0.0.1', '10.0.15.254', 4094)), (("172.16.0.1/31",), ('172.16.0.0', '172.16.0.1', '172.16.0.0', '172.16.0.1', 2))],
  ("Convert to a 32-bit integer by hand and mask with shifts.", "O(1)", "O(1)"),
  ("Python's <code>ipaddress</code> module.", "O(1)", "O(1)"),
  viz=(("10.0.0.5/30",)))


@B
def subnet(cidr):
    ip, prefix = cidr.split("/")
    prefix = int(prefix)
    a, b, c, d = map(int, ip.split("."))
    x = (a << 24) | (b << 16) | (c << 8) | d
    mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
    net, bcast = x & mask, (x & mask) | (~mask & 0xFFFFFFFF)
    dotted = lambda v: ".".join(str(v >> s & 255) for s in (24, 16, 8, 0))
    if prefix >= 31:
        return (dotted(net), dotted(bcast), dotted(net), dotted(bcast), bcast - net + 1)
    return (dotted(net), dotted(bcast), dotted(net + 1), dotted(bcast - 1), bcast - net - 1)


@O
def subnet(cidr):
    n = ipaddress.ip_network(cidr, strict=False)
    net, b = n.network_address, n.broadcast_address
    if n.prefixlen >= 31:
        return (str(net), str(b), str(net), str(b), n.num_addresses)
    return (str(net), str(b), str(net + 1), str(b - 1), n.num_addresses - 2)


# 12 --------------------------------------------------------------
Q(None, "Route Lookup: Longest Prefix Match", "Medium", "How routers choose",
  "A routing table has (CIDR, next hop) entries. For each destination IP, use the entry with the longest matching prefix; return 'drop' if none matches (add '0.0.0.0/0' for a default route).",
  [(([("10.0.0.0/8", "A"), ("10.1.0.0/16", "B"), ("10.1.2.0/24", "C"), ("0.0.0.0/0", "default")], ["10.1.2.3", "10.1.9.9", "10.200.0.1", "8.8.8.8"]), ['C', 'B', 'A', 'default']),
   (([("192.168.0.0/16", "lan")], ["192.168.5.5", "1.1.1.1"]), ['lan', 'drop'])],
  ("Check every route for every destination and keep the longest match.", "O(d · r)", "O(1)"),
  ("Sort routes by prefix length (longest first) and stop at the first match; real routers use a binary trie.", "O(r log r + d · r)", "O(r)"),
  viz=(([("10.0.0.0/8", "A"), ("10.1.0.0/16", "B")], ["10.1.1.1"])))


@B
def longest_prefix(routes, dests):
    def to_int(ip):
        return sum(int(p) << s for p, s in zip(ip.split("."), (24, 16, 8, 0)))
    out = []
    for d in dests:
        x, best, hop = to_int(d), -1, "drop"
        for cidr, nh in routes:
            ip, pre = cidr.split("/")
            pre = int(pre)
            mask = (0xFFFFFFFF << (32 - pre)) & 0xFFFFFFFF
            if x & mask == to_int(ip) & mask and pre > best:
                best, hop = pre, nh
        out.append(hop)
    return out


@O
def longest_prefix(routes, dests):
    table = sorted(((ipaddress.ip_network(c), nh) for c, nh in routes), key=lambda r: -r[0].prefixlen)
    out = []
    for d in dests:
        a = ipaddress.ip_address(d)
        out.append(next((nh for net, nh in table if a in net), "drop"))
    return out


# 13 --------------------------------------------------------------
Q(None, "TCP Handshake and Sequence Numbers", "Medium", "SYN, SYN-ACK, ACK, then data",
  "The client's initial sequence number is x and the server's is y. Return the (seq, ack) of the SYN (ack 0), SYN-ACK and final ACK, then for each data segment the client sends (with the given byte lengths) its seq and the server's ACK number. SYN consumes one sequence number.",
  [((1000, 5000, [100, 200, 50]), ([(1000, 0), (5000, 1001), (1001, 5001)], [(1001, 1101), (1101, 1301), (1301, 1351)]))],
  ("Track both sides' counters step by step.", "O(n)", "O(n)"),
  ("Prefix sums of the segment lengths give every seq and ack directly.", "O(n)", "O(n)"),
  viz=((0, 0, [10])))


@B
def tcp_numbers(x, y, lengths):
    hs = [(x, 0), (y, x + 1), (x + 1, y + 1)]
    data, seq = [], x + 1
    for L in lengths:
        data.append((seq, seq + L))
        seq += L
    return (hs, data)


@O
def tcp_numbers(x, y, lengths):
    starts = np.concatenate([[0], np.cumsum(lengths)]) + x + 1
    return ([(x, 0), (y, x + 1), (x + 1, y + 1)], [(int(a), int(b)) for a, b in zip(starts[:-1], starts[1:])])


# 14 --------------------------------------------------------------
Q(None, "Bandwidth-Delay Product", "Easy", "Why a small window caps throughput",
  "For each link (bandwidth in Mbit/s, RTT in ms, window in KB, with 1 KB = 1000 bytes), TCP can send at most one window per RTT. Return the achievable throughput in Mbit/s (min of bandwidth and window/RTT), the bandwidth-delay product in KB, and whether the window fills the pipe. Round to 2.",
  [(([(100, 50, 64), (1000, 10, 256), (10, 200, 512)],), [(10.24, 625.0, False), (204.8, 1250.0, False), (10.0, 250.0, True)])],
  ("Unit conversions in a loop.", "O(n)", "O(n)"),
  ("The same formulas vectorised.", "O(n)", "O(n)"),
  viz=(([(10, 100, 64)],)))


@B
def bdp(links):
    out = []
    for bw, rtt, win in links:
        window_rate = win * 1000 * 8 / (rtt / 1000) / 1e6
        bdp_kb = bw * 1e6 * (rtt / 1000) / 8 / 1000
        out.append((round(min(bw, window_rate), 2), round(bdp_kb, 2), win >= bdp_kb))
    return out


@O
def bdp(links):
    a = np.array(links, dtype=float)
    bw, rtt, win = a[:, 0], a[:, 1] / 1000, a[:, 2]
    rate = np.minimum(bw, win * 8e3 / rtt / 1e6)
    b = bw * 1e6 * rtt / 8e3
    return [(round(float(r), 2), round(float(x), 2), bool(w >= x)) for r, x, w in zip(rate, b, win)]


# 15 --------------------------------------------------------------
Q(None, "TCP Congestion Window", "Medium", "Slow start, AIMD and fast recovery",
  "cwnd starts at 1 MSS. Each RTT's event: 'ok' — double cwnd below ssthresh (slow start, capped at ssthresh), else add 1 (congestion avoidance); 'dup' (3 duplicate ACKs) — ssthresh = max(cwnd // 2, 1), cwnd = ssthresh; 'timeout' — ssthresh = max(cwnd // 2, 1), cwnd = 1. Return cwnd after each event.",
  [((16, ["ok", "ok", "ok", "ok", "ok", "ok", "dup", "ok", "ok", "timeout", "ok", "ok", "ok", "ok"]), [2, 4, 8, 16, 17, 18, 9, 10, 11, 1, 2, 4, 5, 6])],
  ("Nested if/elif per event.", "O(n)", "O(n)"),
  ("A small dispatch table of event handlers.", "O(n)", "O(n)"),
  viz=((4, ["ok", "ok", "ok", "dup"])))


@B
def congestion(ssthresh, events):
    cwnd, trace = 1, []
    for e in events:
        if e == "ok":
            cwnd = min(cwnd * 2, ssthresh) if cwnd < ssthresh else cwnd + 1
        elif e == "dup":
            ssthresh = max(cwnd // 2, 1)
            cwnd = ssthresh
        else:
            ssthresh = max(cwnd // 2, 1)
            cwnd = 1
        trace.append(cwnd)
    return trace


@O
def congestion(ssthresh, events):
    st = {"cwnd": 1, "ss": ssthresh}

    def ok():
        st["cwnd"] = min(st["cwnd"] * 2, st["ss"]) if st["cwnd"] < st["ss"] else st["cwnd"] + 1

    def dup():
        st["ss"] = max(st["cwnd"] // 2, 1)
        st["cwnd"] = st["ss"]

    def timeout():
        st["ss"] = max(st["cwnd"] // 2, 1)
        st["cwnd"] = 1
    handlers, trace = {"ok": ok, "dup": dup, "timeout": timeout}, []
    for e in events:
        handlers[e]()
        trace.append(st["cwnd"])
    return trace


# 16 --------------------------------------------------------------
Q(None, "Round Trips Before the First Byte", "Easy", "Why HTTP/3 and TLS 1.3 feel faster",
  "Time to first byte = round trips × RTT (+ DNS if not cached). Setups: 'http' (TCP 1 + request 1), 'https-tls12' (TCP 1 + TLS 2 + request 1), 'https-tls13' (TCP 1 + TLS 1 + request 1), 'http3' (QUIC+TLS 1 + request 1), 'http3-0rtt' (request only, 1). DNS adds one RTT when not cached. Return milliseconds for each (setup, rtt_ms, dns_cached).",
  [(([("http", 50, True), ("https-tls12", 50, True), ("https-tls13", 50, False), ("http3", 50, True), ("http3-0rtt", 50, True), ("https-tls13", 200, True)],), [100, 200, 200, 100, 50, 600])],
  ("An if/elif chain per setup.", "O(n)", "O(1)"),
  ("A dictionary of round trips per setup.", "O(n)", "O(1)"),
  viz=(([("http", 10, False)],)))


@B
def first_byte(cases):
    out = []
    for setup, rtt, cached in cases:
        if setup == "http":
            trips = 2
        elif setup == "https-tls12":
            trips = 4
        elif setup == "https-tls13":
            trips = 3
        elif setup == "http3":
            trips = 2
        else:
            trips = 1
        if not cached:
            trips += 1
        out.append(trips * rtt)
    return out


@O
def first_byte(cases):
    trips = {"http": 2, "https-tls12": 4, "https-tls13": 3, "http3": 2, "http3-0rtt": 1}
    return [(trips[s] + (0 if cached else 1)) * rtt for s, rtt, cached in cases]


# 17 --------------------------------------------------------------
Q(None, "DNS Resolution With Caching", "Medium", "Root, TLD, authoritative — or the cache",
  "A recursive resolver answers lookups (time, name). With nothing cached it asks the root, the TLD server and the authoritative server (3 upstream queries). It caches the answer for <code>ttl</code> seconds and the TLD's server for <code>tld_ttl</code> seconds; with only the TLD cached it needs 1 query (the authoritative one). Return the upstream queries for each lookup.",
  [(([(0, "a.com"), (10, "a.com"), (20, "b.com"), (70, "a.com"), (400, "c.org"), (500, "a.com")], 60, 300), [3, 0, 1, 1, 3, 3])],
  ("Keep lists of (key, expiry) and scan them for each lookup.", "O(n²)", "O(n)"),
  ("Dictionaries from name / TLD to expiry time.", "O(n)", "O(n)"),
  viz=(([(0, "x.io"), (1, "x.io")], 10, 20)))


@B
def dns(lookups, ttl, tld_ttl):
    answers, tlds, out = [], [], []
    for t, name in lookups:
        tld = name.rsplit(".", 1)[1]
        if any(n == name and t < exp for n, exp in answers):
            out.append(0)
            continue
        q = 1 if any(d == tld and t < exp for d, exp in tlds) else 3
        if q == 3:
            tlds.append((tld, t + tld_ttl))
        answers.append((name, t + ttl))
        out.append(q)
    return out


@O
def dns(lookups, ttl, tld_ttl):
    ans, tlds, out = {}, {}, []
    for t, name in lookups:
        if ans.get(name, -1) > t:
            out.append(0)
            continue
        tld = name.rsplit(".", 1)[1]
        if tlds.get(tld, -1) > t:
            out.append(1)
        else:
            tlds[tld] = t + tld_ttl
            out.append(3)
        ans[name] = t + ttl
    return out


# 18 --------------------------------------------------------------
Q(None, "Parse an HTTP Request", "Medium", "Request line, headers, body",
  "Parse a raw HTTP/1.1 request (lines end with \\r\\n; a blank line ends the headers). Return the method, the path, the query parameters as a sorted list of [key, value], the headers as a sorted list of [lower-case name, value], and the body (exactly Content-Length bytes, '' if absent).",
  [(("POST /api/orders?id=42&debug=1 HTTP/1.1\r\nHost: shop.example\r\nContent-Type: application/json\r\nContent-Length: 13\r\n\r\n{\"qty\": 3}xyz",), ('POST', '/api/orders', [['debug', '1'], ['id', '42']], [['content-length', '13'], ['content-type', 'application/json'], ['host', 'shop.example']], '{"qty": 3}xyz')),
   (("GET /health HTTP/1.1\r\nHost: a\r\n\r\n",), ('GET', '/health', [], [['host', 'a']], ''))],
  ("Walk character by character to find line breaks.", "O(n)", "O(n)"),
  ("<code>partition</code> on the blank line, then <code>split</code> the head into lines.", "O(n)", "O(n)"),
  viz=(("GET /?a=1 HTTP/1.1\r\nHost: x\r\n\r\n",)))


@B
def parse_http(raw):
    lines, cur, i = [], "", 0
    while i < len(raw):
        if raw[i:i + 2] == "\r\n":
            lines.append(cur)
            cur = ""
            i += 2
            if lines[-1] == "":
                break
        else:
            cur += raw[i]
            i += 1
    body_raw = raw[i:]
    method, target, _ = lines[0].split(" ")
    path, query = (target.split("?", 1) + [""])[:2]
    params = sorted([kv.split("=", 1) for kv in query.split("&") if kv])
    headers = sorted([[k.strip().lower(), v.strip()] for k, v in (l.split(":", 1) for l in lines[1:] if l)])
    length = int(dict(headers).get("content-length", 0))
    return (method, path, params, headers, body_raw[:length])


@O
def parse_http(raw):
    head, _, body = raw.partition("\r\n\r\n")
    request_line, *header_lines = head.split("\r\n")
    method, target, _ = request_line.split(" ")
    path, _, query = target.partition("?")
    params = sorted(kv.split("=", 1) for kv in query.split("&") if kv)
    headers = sorted([k.strip().lower(), v.strip()] for k, v in (h.split(":", 1) for h in header_lines))
    n = int(next((v for k, v in headers if k == "content-length"), 0))
    return (method, path, params, headers, body[:n])


# 19 --------------------------------------------------------------
Q(None, "The Internet Checksum", "Medium", "Ones' complement sum",
  "IP, TCP and UDP headers carry a checksum: add the 16-bit words with end-around carry (any carry out of 16 bits is added back in), then flip all bits. Return the checksum as 4 hex digits, and whether a receiver adding all words plus the checksum gets 0xFFFF.",
  [(([0x4500, 0x0073, 0x0000, 0x4000, 0x4011, 0x0000, 0xC0A8, 0x0001, 0xC0A8, 0x00C7],), ('b861', True)), (([0xFFFF, 0x0001],), ('fffe', True))],
  ("Add word by word, wrapping the carry immediately each time.", "O(n)", "O(1)"),
  ("Sum everything first, then fold the carries back in at the end.", "O(n)", "O(1)"),
  viz=(([0x1234, 0xF000],)))


@B
def checksum(words):
    s = 0
    for w in words:
        s += w
        if s > 0xFFFF:
            s = (s & 0xFFFF) + 1
    c = ~s & 0xFFFF
    t = 0
    for w in words + [c]:
        t += w
        if t > 0xFFFF:
            t = (t & 0xFFFF) + 1
    return (format(c, "04x"), t == 0xFFFF)


@O
def checksum(words):
    def fold(s):
        while s >> 16:
            s = (s & 0xFFFF) + (s >> 16)
        return s
    c = ~fold(sum(words)) & 0xFFFF
    return (format(c, "04x"), fold(sum(words) + c) == 0xFFFF)


# 20 --------------------------------------------------------------
Q(None, "IP Fragmentation", "Medium", "Fitting a packet through a small MTU",
  "An IPv4 packet carries <code>payload</code> bytes with a 20-byte header. To cross a link with the given MTU, split the payload so each fragment's data is a multiple of 8 bytes (except the last). Return (offset in 8-byte units, data bytes, more-fragments flag) for each fragment.",
  [((4000, 1500), [(0, 1480, True), (185, 1480, True), (370, 1040, False)]), ((1000, 1500), [(0, 1000, False)]), ((3000, 576), [(0, 552, True), (69, 552, True), (138, 552, True), (207, 552, True), (276, 552, True), (345, 240, False)])],
  ("Peel off the largest allowed chunk repeatedly.", "O(fragments)", "O(fragments)"),
  ("Compute the chunk size once ((MTU − 20) // 8 · 8) and use <code>range</code>.", "O(fragments)", "O(fragments)"),
  viz=((100, 68)))


@B
def fragment(payload, mtu):
    out, sent = [], 0
    while sent < payload:
        room = (mtu - 20) // 8 * 8
        size = min(room, payload - sent)
        out.append((sent // 8, size, sent + size < payload))
        sent += size
    return out


@O
def fragment(payload, mtu):
    chunk = (mtu - 20) // 8 * 8
    return [(s // 8, min(chunk, payload - s), s + chunk < payload) for s in range(0, payload, chunk)]
