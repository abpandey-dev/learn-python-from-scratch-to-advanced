from lib import *

THEORY("Definitions", """
<ul>
<li><b>Kernel</b>: the core of the OS, running in privileged mode; user programs reach it through system calls.</li>
<li><b>Virtual memory</b>: each process sees a private address space mapped onto physical memory and disk by the OS and the MMU.</li>
<li><b>Page fault</b>: access to a page not in RAM, handled by loading it. <b>Thrashing</b>: constant page faults because the working set doesn't fit.</li>
<li><b>Socket</b>: an endpoint (IP, port, protocol) a process reads and writes network data through.</li>
<li><b>Latency</b>: time for one message; <b>bandwidth</b>: data per second; <b>RTT</b>: there and back.</li>
</ul>
""")

THEORY("TCP vs UDP", """
<table>
<tr><th></th><th>TCP</th><th>UDP</th></tr>
<tr><td>Connection</td><td>yes (3-way handshake)</td><td>no</td></tr>
<tr><td>Reliability and order</td><td>guaranteed</td><td>none</td></tr>
<tr><td>Flow / congestion control</td><td>yes</td><td>no (application's job)</td></tr>
<tr><td>Header</td><td>20+ bytes</td><td>8 bytes</td></tr>
<tr><td>Used by</td><td>HTTP/1.1, HTTP/2, SSH, databases</td><td>DNS, video calls, games, QUIC/HTTP3</td></tr>
</table>
""")

FAQ("Process vs thread?", "<p>A process has its own address space and resources; threads inside a process share memory and files but each has its own stack and registers. Threads are cheaper to create and switch, but a bug in one can corrupt the others.</p>")
FAQ("What is virtual memory and why use it?", "<p>Each process gets a private, contiguous-looking address space mapped page by page to physical memory. It isolates processes, lets programs use more memory than RAM (with paging to disk), and allows sharing (libraries, copy-on-write after fork).</p>")
FAQ("What happens on a page fault?", "<p>The MMU traps to the OS, which finds the page on disk, picks a victim frame if memory is full (writing it back if dirty), loads the page, updates the page table and restarts the instruction.</p>")
FAQ("What's Belady's anomaly?", "<p>With FIFO replacement, giving a process more frames can increase page faults. Stack algorithms like LRU and Optimal never show it.</p>")
FAQ("What happens when you type a URL and press Enter?", "<p>The browser resolves the name with DNS (caches first), opens a TCP connection (or QUIC), does a TLS handshake, sends the HTTP request, the server responds, and the browser parses and renders the page, fetching more resources, usually over the same connection.</p>")
FAQ("Why does TCP need a three-way handshake?", "<p>Both sides must agree on initial sequence numbers and confirm the other can send and receive; two messages can't confirm both directions, and random initial numbers protect against stale or spoofed segments.</p>")
FAQ("How does TCP congestion control work?", "<p>The sender keeps a congestion window: slow start doubles it each RTT until a threshold, then congestion avoidance grows it by one segment per RTT; a loss halves it (fast recovery) or resets it to one segment (timeout).</p>")
FAQ("Why is HTTP/3 built on UDP?", "<p>TCP's in-order delivery blocks every stream when one packet is lost, and its handshake can't be combined with TLS. QUIC runs over UDP in user space, combines transport and TLS handshakes, multiplexes independent streams, and survives network changes via connection IDs.</p>")
FAQ("What is a subnet mask?", "<p>It marks which bits of an address identify the network: /24 = 255.255.255.0 means the first 24 bits. Two hosts are on the same subnet when their addresses AND the mask are equal.</p>")
FAQ("How does DNS caching affect changes?", "<p>Resolvers keep answers for the record's TTL, so changing an IP takes up to that long to reach everyone. Lower the TTL well before a planned migration.</p>")
