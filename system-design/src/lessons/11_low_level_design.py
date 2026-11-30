from lib import *


LESSON("Basics", "How the low-level design round works", """
<p>High-level design asks how services, databases and queues fit together. <b>Low-level design</b> (LLD, also "object-oriented design" or "machine coding") asks you to design and often code the <b>classes</b> for one system in 45–90 minutes: a parking lot, an elevator, a vending machine, Splitwise.</p>
<ol>
<li><b>Clarify</b> scope: which features, how many users or floors, what can fail. Write the requirements down.</li>
<li><b>Find the classes</b>: nouns become classes (ParkingLot, Spot, Vehicle, Ticket), verbs become methods (park, leave, pay).</li>
<li><b>Relationships</b>: has-a (a lot <i>has</i> floors) vs is-a (a Car <i>is a</i> Vehicle). Sketch a quick class diagram.</li>
<li><b>Data structures</b>: decide what each method costs. "Find the smallest free spot" wants a heap per size, not a scan.</li>
<li><b>Code the core flow</b> cleanly, with clear names and small methods.</li>
<li><b>Extensions</b>: new vehicle types, payments, concurrency (two cars grabbing one spot), testing.</li>
</ol>
""", practice=["Design a Parking Lot", "Design an Elevator"])


LESSON("Basics", "OOP and SOLID in Python", """
<p>Interviewers look for small classes with one job each, behaviour added without editing old code, and dependencies passed in rather than hard-coded.</p>
<pre><code class="py">from abc import ABC, abstractmethod
from dataclasses import dataclass

class PaymentGateway(ABC):                 # an abstraction (dependency inversion)
    @abstractmethod
    def charge(self, amount: int) -&gt; bool: ...

class Stripe(PaymentGateway):
    def charge(self, amount): return True

@dataclass
class Ticket:                              # plain data: a dataclass, not a hand-written class
    plate: str
    spot: int
    entered_at: int

class ParkingService:
    def __init__(self, gateway: PaymentGateway):   # injected, so tests can pass a fake
        self.gateway = gateway
</code></pre>
<ul>
<li><b>Composition over inheritance</b>: a Car <i>has</i> an Engine; deep inheritance trees break when requirements change.</li>
<li>In Python, <code>typing.Protocol</code> gives interfaces without inheritance ("if it has <code>charge()</code>, it's a gateway").</li>
<li>Many patterns shrink in Python: a strategy can be a plain function, a factory a dictionary of classes, a singleton a module.</li>
</ul>
""", practice=["Pricing Rules at Checkout", "A Notification Factory"])


LESSON("Core", "Behavioural patterns: state, strategy, observer, command, chain", """
<table>
<tr><th>Pattern</th><th>Problem it solves</th><th>Where you'll use it</th></tr>
<tr><td><b>State</b></td><td>behaviour changes with an object's state, and if/else on a status string spreads everywhere</td><td>vending machines, orders, elevators, TCP connections</td></tr>
<tr><td><b>Strategy</b></td><td>swap an algorithm at run time</td><td>pricing and discounts, payment methods, routing, eviction policies</td></tr>
<tr><td><b>Observer</b></td><td>notify many listeners when something changes, without the subject knowing them</td><td>price alerts, UI events, webhooks, pub/sub</td></tr>
<tr><td><b>Command</b></td><td>turn an action into an object you can queue, log or undo</td><td>undo/redo, job queues, transaction logs</td></tr>
<tr><td><b>Chain of responsibility</b></td><td>pass a request along handlers until it's dealt with</td><td>ATM notes, middleware, logging levels, approval flows</td></tr>
</table>
<p>A <b>state machine</b> written as a transition table — (state, event) → next state — is often clearer than state classes, and easy to validate and draw.</p>
""", practice=["Design a Vending Machine", "Order Lifecycle State Machine", "Price Alerts", "Text Editor With Undo and Redo", "ATM Cash Dispenser"])


LESSON("Core", "Structural and creational patterns", """
<table>
<tr><th>Pattern</th><th>Idea</th><th>Example</th></tr>
<tr><td><b>Decorator</b></td><td>wrap an object to add behaviour, keeping the same interface</td><td>coffee toppings, adding caching or retries around a client</td></tr>
<tr><td><b>Composite</b></td><td>treat a group and a single item the same way</td><td>files and folders, UI components, org charts</td></tr>
<tr><td><b>Adapter</b></td><td>make one interface look like another</td><td>wrapping a legacy payment API</td></tr>
<tr><td><b>Facade</b></td><td>one simple entry point over a complex subsystem</td><td><code>BookingService.book()</code> hiding seats, payments and emails</td></tr>
<tr><td><b>Factory</b></td><td>create the right class from a name or config</td><td>notification channels, parsers, database drivers</td></tr>
<tr><td><b>Builder</b></td><td>assemble a complex object step by step</td><td>HTTP requests, SQL queries, test fixtures</td></tr>
<tr><td><b>Singleton</b></td><td>exactly one instance</td><td>config, connection pools — use sparingly; it's global state and hurts testing</td></tr>
</table>
""", practice=["Build a Coffee Order", "File System Sizes"])


LESSON("Advanced", "Games and bookings", """
<p>Game questions (tic-tac-toe, snakes and ladders, chess) test clean turn handling and smart state: tic-tac-toe can detect a win in O(1) with per-line counters instead of scanning the board.</p>
<p>Booking questions (meeting rooms, movie seats, hotels, flights) test interval logic and <b>concurrency</b>: two users must never get the same seat. In memory, keep sorted intervals per resource; in a real system, hold seats with an expiry (a temporary reservation) and confirm inside a database transaction or with a conditional update (<code>UPDATE seats SET user=? WHERE id=? AND user IS NULL</code>).</p>
""", practice=["Design Tic-Tac-Toe", "Snakes and Ladders", "Meeting Room Booking", "Seat Holds That Expire"])


LESSON("Advanced", "Choosing data structures inside a design", """
<p>The best LLD answers pair each method with the right structure:</p>
<ul>
<li>Transactions → an undo log per transaction instead of copying everything.</li>
<li>Topic routing with wildcards → a trie of topic words.</li>
<li>Who owes whom → a running net balance per person, then settle greedily with heaps.</li>
<li>Top-k scores → a heap; nearest free driver → a sorted list with binary search (or a spatial index such as a geohash or quadtree in 2-D).</li>
</ul>
<p>Then mention concurrency (locks around shared maps, or one owner per resource), persistence, and how you'd test it.</p>
""", practice=["In-Memory Store With Transactions", "Event Bus With Wildcards", "Split Expenses", "Design A Leaderboard", "Assign Orders to the Nearest Driver"])
