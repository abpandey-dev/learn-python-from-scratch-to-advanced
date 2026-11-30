from lib import *
import math
import numpy as np


LESSON("Basics", "Processes, threads and the kernel", """
<p>The <b>operating system</b> shares the CPU, memory and devices between programs. A <b>process</b> is a running program with its own address space, open files and at least one thread; a <b>thread</b> is a path of execution sharing its process's memory but with its own stack and registers.</p>
<table>
<tr><th></th><th>Process</th><th>Thread</th></tr>
<tr><td>Memory</td><td>isolated</td><td>shared with sibling threads</td></tr>
<tr><td>Create / switch cost</td><td>high (new address space)</td><td>low</td></tr>
<tr><td>A crash affects</td><td>only itself</td><td>the whole process</td></tr>
<tr><td>Communicate via</td><td>pipes, sockets, shared memory</td><td>shared variables (needs locks)</td></tr>
</table>
<p>Programs ask the kernel for services through <b>system calls</b> (open, read, fork, exec). <code>fork()</code> copies the calling process (copy-on-write makes it cheap); <code>exec()</code> replaces it with a new program — that's how a shell starts commands. A process moves between <b>new, ready, running, waiting and terminated</b> states.</p>
""", practice=["Process State Transitions", "How Many Processes Does fork() Make?"])


LESSON("Core", "CPU scheduling", """
<table>
<tr><th>Algorithm</th><th>Idea</th><th>Trade-off</th></tr>
<tr><td>FCFS</td><td>run in arrival order</td><td>simple; short jobs stuck behind long ones (convoy effect)</td></tr>
<tr><td>SJF / SRTF</td><td>shortest job (or shortest remaining time) next</td><td>optimal average waiting time; needs burst estimates; long jobs can starve</td></tr>
<tr><td>Priority</td><td>highest priority next</td><td>starvation, fixed by aging</td></tr>
<tr><td>Round robin</td><td>time slices in turn</td><td>responsive; quantum too small wastes time on context switches</td></tr>
<tr><td>Multilevel feedback queue</td><td>demote CPU-hungry jobs, favour interactive ones</td><td>what desktop OSes approximate</td></tr>
</table>
<p>A <b>context switch</b> saves one thread's registers and loads another's; it costs microseconds plus cold caches, so a quantum of q with switch cost s gives efficiency q / (q + s). Round robin itself is in the Concurrency topic.</p>
""", practice=["FCFS vs Shortest Job First", "The Cost of Context Switches"])


LESSON("Core", "Memory: paging, the TLB and page replacement", """
<p>Each process sees its own <b>virtual address space</b>. Memory is split into fixed-size <b>pages</b> (often 4 KB); a <b>page table</b> maps virtual pages to physical frames. A virtual address is page number + offset, so translation is a table lookup plus bit operations.</p>
<ul>
<li>The <b>TLB</b> caches recent translations; a miss costs an extra memory access (more with multi-level tables).</li>
<li>A <b>page fault</b> happens when a page isn't in memory: the OS loads it from disk (milliseconds — a million times slower than RAM).</li>
<li><b>Replacement policies</b>: FIFO (simple, suffers <b>Belady's anomaly</b>), LRU (good, costly to track exactly — approximated by the clock algorithm), Optimal (evict the page used furthest in future; impossible in practice, a benchmark).</li>
<li><b>Thrashing</b>: too little memory for the working set, so the system spends its time paging.</li>
<li>Older contiguous allocation uses first, best or worst fit and suffers <b>external fragmentation</b>; paging removes it but has internal fragmentation within the last page.</li>
</ul>
""", practice=["Translate a Virtual Address", "TLB Hit Ratio and Access Time", "Page Replacement: FIFO, LRU and Optimal", "First Fit, Best Fit, Worst Fit"])


LESSON("Core", "Deadlock avoidance and disks", """
<p>The Concurrency topic covered deadlock prevention (lock ordering). <b>Avoidance</b> lets the OS grant a request only if the system stays in a <b>safe state</b>: some order exists in which every process can get its maximum need and finish. The <b>banker's algorithm</b> checks this by simulating that order.</p>
<p>Spinning disks pay for head movement, so the OS reorders requests: FCFS, SSTF (nearest next; can starve far requests), SCAN/LOOK (sweep like an elevator). SSDs have no head, so modern schedulers focus on fairness and merging.</p>
""", practice=["Banker's Algorithm", "Disk Scheduling: FCFS, SSTF and LOOK"])


LESSON("Basics", "Networking layers, IP and routing", """
<table>
<tr><th>Layer</th><th>Job</th><th>Examples</th></tr>
<tr><td>Application</td><td>what the program says</td><td>HTTP, DNS, gRPC, WebSocket</td></tr>
<tr><td>Transport</td><td>process-to-process delivery</td><td>TCP, UDP, QUIC</td></tr>
<tr><td>Network</td><td>host-to-host across networks</td><td>IPv4, IPv6, ICMP</td></tr>
<tr><td>Link</td><td>one hop</td><td>Ethernet, Wi-Fi</td></tr>
</table>
<p>An IPv4 address is 32 bits; <b>CIDR</b> notation /n says the first n bits are the network. Routers forward each packet using the <b>longest matching prefix</b> in their table. Packets bigger than a link's MTU are <b>fragmented</b> (or dropped, with "fragmentation needed", when the Don't-Fragment bit is set). Headers carry a checksum to detect corruption.</p>
""", practice=["Subnet Calculator", "Route Lookup: Longest Prefix Match", "IP Fragmentation", "The Internet Checksum"])


LESSON("Advanced", "TCP, UDP, HTTPS and DNS", """
<ul>
<li><b>TCP</b> gives a reliable, ordered byte stream: a 3-way handshake (SYN, SYN-ACK, ACK) syncs sequence numbers; acknowledgements and retransmission fix loss; a <b>window</b> limits bytes in flight, so throughput ≤ window / RTT.</li>
<li><b>Congestion control</b> protects the network: slow start doubles the window each RTT, congestion avoidance adds one, loss halves it (AIMD). BBR models bandwidth and RTT instead.</li>
<li><b>UDP</b> just sends datagrams: no handshake, no ordering, no retransmission — good for DNS, video, games, and as the base for <b>QUIC</b> (HTTP/3), which builds reliability and TLS into user space with fewer round trips and no head-of-line blocking.</li>
<li><b>HTTPS</b> = HTTP over TLS. TLS 1.3 needs one round trip (TLS 1.2 needed two); resumed sessions can send data with 0-RTT.</li>
<li><b>DNS</b> turns names into addresses: your resolver asks a root server, then the TLD server (.com), then the domain's authoritative server, caching every answer for its TTL.</li>
</ul>
<p>"What happens when you type a URL?" — DNS lookup → TCP handshake → TLS handshake → HTTP request → server processing → response → the browser parses HTML and fetches more resources (often reusing the connection).</p>
""", practice=["TCP Handshake and Sequence Numbers", "Bandwidth-Delay Product", "TCP Congestion Window", "Round Trips Before the First Byte", "DNS Resolution With Caching", "Parse an HTTP Request"])
