from lib import *

THEORY("Definitions", """
<ul>
<li><b>Encapsulation</b>: keep data and the code that changes it together, and hide internals behind methods.</li>
<li><b>Abstraction</b>: expose what an object does, not how.</li>
<li><b>Inheritance</b>: an is-a relationship that reuses behaviour. <b>Composition</b>: a has-a relationship that builds objects from parts.</li>
<li><b>Polymorphism</b>: code written against an interface works with any class that implements it.</li>
<li><b>Coupling</b> (how much classes depend on each other) should be low; <b>cohesion</b> (how focused a class is) should be high.</li>
<li><b>Design pattern</b>: a named, reusable solution to a common design problem (from the "Gang of Four" catalogue: creational, structural, behavioural).</li>
</ul>
""")

THEORY("Which pattern when?", """
<table>
<tr><th>You hear…</th><th>Reach for</th></tr>
<tr><td>"behaviour depends on status"</td><td>State, or a transition table</td></tr>
<tr><td>"different ways to calculate / pay / route"</td><td>Strategy</td></tr>
<tr><td>"notify when it changes"</td><td>Observer (pub/sub)</td></tr>
<tr><td>"undo", "queue the action", "audit log"</td><td>Command</td></tr>
<tr><td>"add features à la carte"</td><td>Decorator</td></tr>
<tr><td>"folders contain files and folders"</td><td>Composite</td></tr>
<tr><td>"create the right type from input"</td><td>Factory</td></tr>
<tr><td>"pass it along until someone handles it"</td><td>Chain of responsibility</td></tr>
<tr><td>"integrate a third-party API"</td><td>Adapter, behind your own interface</td></tr>
</table>
""")

FAQ("Explain SOLID briefly.", "<p>Single responsibility: one reason to change. Open/closed: extend by adding code, not editing it. Liskov: subclasses must be usable wherever the parent is. Interface segregation: small, focused interfaces. Dependency inversion: depend on abstractions and inject concrete implementations.</p>")
FAQ("Composition or inheritance?", "<p>Prefer composition. Inheritance couples a child to its parent's internals and gets brittle as requirements change; composition lets you swap parts (strategies, gateways) at run time. Use inheritance for genuine is-a relationships with a stable shared interface.</p>")
FAQ("What's the difference between the State and Strategy patterns?", "<p>Both delegate to an object. In Strategy the client chooses the algorithm and it rarely changes; in State the object switches its own state object as events happen, and each state decides the next one.</p>")
FAQ("Why is Singleton often called an anti-pattern?", "<p>It's hidden global state: it couples code to one instance, makes tests share state, and complicates concurrency. Pass dependencies in instead; in Python a module-level object already gives you one instance when you really need it.</p>")
FAQ("How do you handle concurrency in an LLD answer?", "<p>Identify shared mutable state (free spots, seats, balances), protect it with a lock or make one component own it, keep critical sections small, and in a real system rely on database transactions or conditional updates so two users can't take the same resource.</p>")
FAQ("How would you make a parking lot support a new vehicle type or pricing rule?", "<p>Vehicle types map to required spot sizes in one place (data, not if/else), and pricing is a Strategy injected into the payment step, so adding either means adding a class or an entry, not editing existing logic (open/closed).</p>")
FAQ("How do you test a design like this?", "<p>Unit-test each class with fakes for its dependencies (a fake clock, a fake payment gateway), test the state transitions including invalid ones, and add a few end-to-end scenarios like the test cases in these questions.</p>")
FAQ("LLD vs HLD — what's the difference?", "<p>HLD designs a distributed system: services, databases, caches, queues, scaling and failure. LLD designs the code inside one component: classes, interfaces, data structures and patterns.</p>")
