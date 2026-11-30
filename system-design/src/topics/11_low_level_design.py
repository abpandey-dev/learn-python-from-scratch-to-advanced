from lib import *
import heapq
import bisect
from collections import deque

TOPIC(
    id="low-level-design", title="Low-Level Design: OOP, SOLID & Patterns", glyph="◫",
    blurb="The 'design the classes' round: SOLID, composition over inheritance, and the patterns interviewers expect (state, strategy, observer, decorator, command, composite, factory, chain of responsibility), applied to parking lots, elevators, vending machines, editors with undo, booking, splitting expenses, leaderboards and order dispatch.",
    theory="""
<h3>Cheat sheet</h3>
<table>
<tr><th>Principle</th><th>In one line</th></tr>
<tr><td><b>S</b>ingle responsibility</td><td>a class has one reason to change</td></tr>
<tr><td><b>O</b>pen/closed</td><td>add behaviour by adding code (a new class), not editing old if/else chains</td></tr>
<tr><td><b>L</b>iskov substitution</td><td>a subclass must work wherever its parent is expected</td></tr>
<tr><td><b>I</b>nterface segregation</td><td>many small interfaces beat one fat one</td></tr>
<tr><td><b>D</b>ependency inversion</td><td>depend on abstractions (pass in a <code>PaymentGateway</code>), not concrete classes</td></tr>
</table>
<p><b>How to run the round:</b> clarify requirements and scope → list the nouns (classes) and verbs (methods) → sketch relationships → pick the data structures for each method's cost → code the core flow → discuss extensions, concurrency and tests.</p>
<p>Every question here is a class with methods; the brute force is the naive design (one big class, if/else chains, linear scans) and the optimal one uses the right pattern and data structure.</p>
""")

SIZES = {"S": 0, "M": 1, "L": 2}


# 1 ---------------------------------------------------------------
Q(None, "Design a Parking Lot", "Medium", "Smallest spot that fits",
  "Spots have sizes 'S', 'M' or 'L' (ids are list positions). <code>park(plate, size)</code> puts a vehicle in the smallest free spot that fits (bigger spots fit smaller vehicles; ties: lowest id) and returns its id, or −1 if full. <code>leave(plate)</code> frees and returns the spot id (−1 if unknown). <code>free(size)</code> counts free spots of exactly that size.",
  [(((["S", "M", "M", "L", "S"],), [("park", ("KA01", "M")), ("park", ("KA02", "S")), ("park", ("KA03", "S")), ("park", ("KA04", "S")), ("park", ("KA05", "L")), ("park", ("KA06", "M")), ("free", ("M",)), ("leave", ("KA01",)), ("park", ("KA06", "M")), ("leave", ("XX99",)), ("free", ("S",))]), [1, 0, 4, 2, 3, -1, 0, 1, 1, -1, 0])],
  ("Scan every spot on each park.", "park O(n)", "O(n)"),
  ("A min-heap of free spot ids per size; try sizes from the vehicle's size upwards.", "park O(log n)", "O(n)"),
  design=True)


@B
class ParkingLot:
    def __init__(self, spots):
        self.spots = spots
        self.taken = {}

    def park(self, plate, size):
        best = -1
        for i, s in enumerate(self.spots):
            if i not in self.taken.values() and SIZES[s] >= SIZES[size]:
                if best == -1 or SIZES[s] < SIZES[self.spots[best]]:
                    best = i
        if best != -1:
            self.taken[plate] = best
        return best

    def leave(self, plate):
        return self.taken.pop(plate, -1)

    def free(self, size):
        used = set(self.taken.values())
        return sum(1 for i, s in enumerate(self.spots) if s == size and i not in used)


@O
class ParkingLot:
    def __init__(self, spots):
        self.size_of = spots
        self.free_ids = {s: [i for i, x in enumerate(spots) if x == s] for s in SIZES}
        self.where = {}

    def park(self, plate, size):
        for s in sorted(SIZES, key=SIZES.get):
            if SIZES[s] >= SIZES[size] and self.free_ids[s]:
                spot = heapq.heappop(self.free_ids[s])
                self.where[plate] = spot
                return spot
        return -1

    def leave(self, plate):
        if plate not in self.where:
            return -1
        spot = self.where.pop(plate)
        heapq.heappush(self.free_ids[self.size_of[spot]], spot)
        return spot

    def free(self, size):
        return len(self.free_ids[size])


# 2 ---------------------------------------------------------------
Q(None, "Design an Elevator", "Medium", "The LOOK algorithm",
  "An elevator starts at <code>floor</code> going up. <code>request(f)</code> adds a stop. <code>next_stop()</code> moves to the nearest requested floor in the current direction (the current floor counts); if there's none, it reverses. It returns the floor, or −1 if there are no requests.",
  [(((5,), [("request", (8,)), ("request", (2,)), ("request", (6,)), ("next_stop", ()), ("request", (3,)), ("next_stop", ()), ("next_stop", ()), ("next_stop", ()), ("next_stop", ()), ("next_stop", ())]), [None, None, None, 6, None, 8, 3, 2, -1, -1])],
  ("Scan the request set for the nearest floor each time.", "next_stop O(r)", "O(r)"),
  ("A sorted list of requests and <code>bisect</code> to find the next one in either direction.", "next_stop O(log r) + delete", "O(r)"),
  design=True)


@B
class Elevator:
    def __init__(self, floor):
        self.floor, self.up, self.reqs = floor, True, set()

    def request(self, f):
        self.reqs.add(f)

    def next_stop(self):
        if not self.reqs:
            return -1
        for _ in range(2):
            ahead = [f for f in self.reqs if (f >= self.floor if self.up else f <= self.floor)]
            if ahead:
                f = min(ahead) if self.up else max(ahead)
                self.reqs.remove(f)
                self.floor = f
                return f
            self.up = not self.up
        return -1


@O
class Elevator:
    def __init__(self, floor):
        self.floor, self.up, self.reqs = floor, True, []

    def request(self, f):
        i = bisect.bisect_left(self.reqs, f)
        if i == len(self.reqs) or self.reqs[i] != f:
            self.reqs.insert(i, f)

    def next_stop(self):
        if not self.reqs:
            return -1
        for _ in range(2):
            if self.up:
                i = bisect.bisect_left(self.reqs, self.floor)
                if i < len(self.reqs):
                    self.floor = self.reqs.pop(i)
                    return self.floor
            else:
                i = bisect.bisect_right(self.reqs, self.floor) - 1
                if i >= 0:
                    self.floor = self.reqs.pop(i)
                    return self.floor
            self.up = not self.up
        return -1


# 3 ---------------------------------------------------------------
Q(None, "Design a Vending Machine", "Medium", "State pattern",
  "<code>insert(amount)</code> returns the balance. <code>select(item)</code> returns [item, change] on success, or 'INSERT_MONEY' (no balance), 'SOLD_OUT' or 'INSUFFICIENT' (balance kept). <code>cancel()</code> refunds the balance. The machine is either Idle (no money) or HasMoney.",
  [((({"cola": 25, "chips": 30}, {"cola": 1, "chips": 5}), [("select", ("cola",)), ("insert", (20,)), ("select", ("cola",)), ("insert", (10,)), ("select", ("cola",)), ("insert", (25,)), ("select", ("cola",)), ("select", ("chips",)), ("insert", (40,)), ("cancel", ()), ("cancel", ())]), ['INSERT_MONEY', 20, 'INSUFFICIENT', 30, ['cola', 5], 25, 'SOLD_OUT', 'INSUFFICIENT', 65, 65, 0])],
  ("One class with an if/else on a state string in every method.", "O(1) per call", "O(items)"),
  ("A class per state (Idle, HasMoney) with the same methods; the machine delegates to its current state object, so adding a state doesn't touch the others.", "O(1) per call", "O(items)"),
  design=True)


@B
class VendingMachine:
    def __init__(self, prices, stock):
        self.prices, self.stock = prices, dict(stock)
        self.state, self.balance = "IDLE", 0

    def insert(self, amount):
        self.balance += amount
        self.state = "HAS_MONEY"
        return self.balance

    def select(self, item):
        if self.state == "IDLE":
            return "INSERT_MONEY"
        if self.stock.get(item, 0) == 0:
            return "SOLD_OUT"
        if self.balance < self.prices[item]:
            return "INSUFFICIENT"
        self.stock[item] -= 1
        change, self.balance, self.state = self.balance - self.prices[item], 0, "IDLE"
        return [item, change]

    def cancel(self):
        refund, self.balance, self.state = self.balance, 0, "IDLE"
        return refund


class Idle:
    def insert(self, m, amount):
        m.balance += amount
        m.state = HasMoney()
        return m.balance

    def select(self, m, item):
        return "INSERT_MONEY"

    def cancel(self, m):
        return 0


class HasMoney:
    def insert(self, m, amount):
        m.balance += amount
        return m.balance

    def select(self, m, item):
        if m.stock.get(item, 0) == 0:
            return "SOLD_OUT"
        if m.balance < m.prices[item]:
            return "INSUFFICIENT"
        m.stock[item] -= 1
        change, m.balance, m.state = m.balance - m.prices[item], 0, Idle()
        return [item, change]

    def cancel(self, m):
        refund, m.balance, m.state = m.balance, 0, Idle()
        return refund


@O
class VendingMachine:
    def __init__(self, prices, stock):
        self.prices, self.stock = prices, dict(stock)
        self.balance, self.state = 0, Idle()

    def insert(self, amount):
        return self.state.insert(self, amount)

    def select(self, item):
        return self.state.select(self, item)

    def cancel(self):
        return self.state.cancel(self)


# 4 ---------------------------------------------------------------
def no_discount(prices):
    return sum(prices)


def ten_percent(prices):
    return sum(prices) * 0.9


def buy_one_get_one(prices):
    s = sorted(prices, reverse=True)
    return sum(s[0::2])


def bulk_over_three(prices):
    return sum(prices) * (0.85 if len(prices) >= 3 else 1)


Q(None, "Pricing Rules at Checkout", "Easy", "Strategy pattern",
  "A checkout applies one pricing rule: 'none', 'percent10' (10% off), 'bogo' (sort prices high to low; every second item is free) or 'bulk' (15% off when there are 3+ items). <code>add(price)</code> adds an item, <code>use(rule)</code> switches rule, <code>total()</code> returns the total rounded to 2.",
  [((("none",), [("add", (100,)), ("add", (40,)), ("add", (60,)), ("total", ()), ("use", ("percent10",)), ("total", ()), ("use", ("bogo",)), ("total", ()), ("use", ("bulk",)), ("total", ())]), [None, None, None, 200, None, 180.0, None, 140, None, 170.0])],
  ("An if/elif chain inside total(); every new rule edits this method.", "total O(n log n)", "O(n)"),
  ("Each rule is a function in a registry; adding a rule adds an entry (open/closed principle).", "total O(n log n)", "O(n)"),
  design=True)


@B
class Checkout:
    def __init__(self, rule):
        self.rule, self.items = rule, []

    def add(self, price):
        self.items.append(price)

    def use(self, rule):
        self.rule = rule

    def total(self):
        p = self.items
        if self.rule == "percent10":
            t = sum(p) * 0.9
        elif self.rule == "bogo":
            s = sorted(p, reverse=True)
            t = sum(s[i] for i in range(0, len(s), 2))
        elif self.rule == "bulk":
            t = sum(p) * (0.85 if len(p) >= 3 else 1)
        else:
            t = sum(p)
        return round(t, 2)


@O
class Checkout:
    RULES = {"none": no_discount, "percent10": ten_percent, "bogo": buy_one_get_one, "bulk": bulk_over_three}

    def __init__(self, rule):
        self.strategy, self.items = self.RULES[rule], []

    def add(self, price):
        self.items.append(price)

    def use(self, rule):
        self.strategy = self.RULES[rule]

    def total(self):
        return round(self.strategy(self.items), 2)


# 5 ---------------------------------------------------------------
Q(None, "Price Alerts", "Easy", "Observer pattern",
  "Users subscribe to a stock price alert: <code>subscribe(user, threshold, 'above' or 'below')</code>. <code>update(price)</code> notifies every alert whose condition now holds (price ≥ threshold for above, ≤ for below), removes those alerts, and returns the notified users sorted.",
  [(((), [("subscribe", ("asha", 110, "above")), ("subscribe", ("ben", 95, "below")), ("subscribe", ("chen", 105, "above")), ("subscribe", ("dev", 90, "below")), ("update", (100,)), ("update", (106,)), ("update", (93,)), ("update", (120,)), ("update", (80,))]), [None, None, None, None, [], ['chen'], ['ben'], ['asha'], ['dev']])],
  ("Check every alert on every update.", "update O(n)", "O(n)"),
  ("Two heaps: a min-heap of 'above' thresholds and a max-heap of 'below' ones; pop only the alerts that fire.", "update O(k log n)", "O(n)"),
  design=True)


@B
class PriceAlerts:
    def __init__(self):
        self.alerts = []

    def subscribe(self, user, threshold, direction):
        self.alerts.append((user, threshold, direction))

    def update(self, price):
        fired = [a for a in self.alerts if (price >= a[1] if a[2] == "above" else price <= a[1])]
        self.alerts = [a for a in self.alerts if a not in fired]
        return sorted(a[0] for a in fired)


@O
class PriceAlerts:
    def __init__(self):
        self.above, self.below = [], []

    def subscribe(self, user, threshold, direction):
        if direction == "above":
            heapq.heappush(self.above, (threshold, user))
        else:
            heapq.heappush(self.below, (-threshold, user))

    def update(self, price):
        out = []
        while self.above and self.above[0][0] <= price:
            out.append(heapq.heappop(self.above)[1])
        while self.below and -self.below[0][0] >= price:
            out.append(heapq.heappop(self.below)[1])
        return sorted(out)


# 6 ---------------------------------------------------------------
BASES = {"espresso": 2.0, "latte": 3.0, "tea": 1.5}
TOPPINGS = {"milk": 0.5, "caramel": 0.7, "shot": 0.8, "oat": 0.6}


class Drink:
    def __init__(self, name):
        self.name = name

    def cost(self):
        return BASES[self.name]

    def description(self):
        return self.name


class Topping:
    def __init__(self, inner, name):
        self.inner, self.name = inner, name

    def cost(self):
        return self.inner.cost() + TOPPINGS[self.name]

    def description(self):
        return self.inner.description() + " + " + self.name


Q(None, "Build a Coffee Order", "Easy", "Decorator pattern",
  "Start with a base drink, then <code>add(topping)</code> any number of times (repeats allowed). <code>cost()</code> returns the price rounded to 2 and <code>description()</code> the drink and toppings joined by ' + '.",
  [((("latte",), [("add", ("oat",)), ("add", ("shot",)), ("add", ("shot",)), ("cost", ()), ("description", ())]), [None, None, None, 5.2, 'latte + oat + shot + shot'])],
  ("One class that keeps a list of toppings and an if/elif price table.", "O(t)", "O(t)"),
  ("Wrap the drink in Topping objects that each add their price and name — new toppings never change existing classes.", "O(t)", "O(t)"),
  design=True)


@B
class CoffeeOrder:
    def __init__(self, base):
        self.base, self.toppings = base, []

    def add(self, topping):
        self.toppings.append(topping)

    def cost(self):
        total = BASES[self.base]
        for t in self.toppings:
            total += TOPPINGS[t]
        return round(total, 2)

    def description(self):
        return " + ".join([self.base] + self.toppings)


@O
class CoffeeOrder:
    def __init__(self, base):
        self.drink = Drink(base)

    def add(self, topping):
        self.drink = Topping(self.drink, topping)

    def cost(self):
        return round(self.drink.cost(), 2)

    def description(self):
        return self.drink.description()


# 7 ---------------------------------------------------------------
Q(None, "Text Editor With Undo and Redo", "Medium", "Command pattern",
  "<code>type(s)</code> appends text, <code>delete(k)</code> removes the last k characters (fewer if shorter), <code>undo()</code> and <code>redo()</code> step through history (no-ops when empty). A new type or delete clears the redo history. Every method returns the current text.",
  [(((), [("type", ("hello",)), ("type", (" world",)), ("delete", (3,)), ("undo", ()), ("undo", ()), ("redo", ()), ("type", ("!",)), ("redo", ()), ("delete", (100,)), ("undo", ())]), ['hello', 'hello world', 'hello wo', 'hello world', 'hello', 'hello world', 'hello world!', 'hello world!', '', 'hello world!'])],
  ("Save a full copy of the text after every change.", "O(n) memory per change", "O(changes · n)"),
  ("Store each change as a command that knows how to undo itself (what was typed, what was deleted).", "O(change size)", "O(total change size)"),
  design=True)


@B
class Editor:
    def __init__(self):
        self.history, self.pos = [""], 0

    def _push(self, text):
        self.history = self.history[:self.pos + 1] + [text]
        self.pos += 1
        return text

    def type(self, s):
        return self._push(self.history[self.pos] + s)

    def delete(self, k):
        t = self.history[self.pos]
        return self._push(t[:max(0, len(t) - k)])

    def undo(self):
        self.pos = max(0, self.pos - 1)
        return self.history[self.pos]

    def redo(self):
        self.pos = min(len(self.history) - 1, self.pos + 1)
        return self.history[self.pos]


@O
class Editor:
    def __init__(self):
        self.text, self.done, self.undone = "", [], []

    def _apply(self, cmd):
        kind, s = cmd
        self.text = self.text + s if kind == "type" else self.text[:len(self.text) - len(s)]

    def _invert(self, cmd):
        return ("delete" if cmd[0] == "type" else "type", cmd[1])

    def type(self, s):
        cmd = ("type", s)
        self._apply(cmd)
        self.done.append(cmd)
        self.undone.clear()
        return self.text

    def delete(self, k):
        cmd = ("delete", self.text[max(0, len(self.text) - k):])
        self._apply(cmd)
        self.done.append(cmd)
        self.undone.clear()
        return self.text

    def undo(self):
        if self.done:
            cmd = self.done.pop()
            self._apply(self._invert(cmd))
            self.undone.append(cmd)
        return self.text

    def redo(self):
        if self.undone:
            cmd = self.undone.pop()
            self._apply(cmd)
            self.done.append(cmd)
        return self.text


# 8 ---------------------------------------------------------------
Q(None, "File System Sizes", "Medium", "Composite pattern",
  "<code>mkdir(path)</code> creates a directory (and its parents); <code>add_file(path, size)</code> creates a file (and its parent directories); <code>size(path)</code> returns a file's size or a directory's total size (−1 if it doesn't exist). Paths look like '/a/b'; '/' is the root.",
  [(((), [("mkdir", ("/docs/old",)), ("add_file", ("/docs/cv.pdf", 120)), ("add_file", ("/docs/old/cv.pdf", 100)), ("add_file", ("/music/song.mp3", 4000)), ("size", ("/docs",)), ("size", ("/docs/old",)), ("size", ("/",)), ("size", ("/docs/cv.pdf",)), ("size", ("/nope",)), ("size", ("/docs/old/",))]), [None, None, None, None, 220, 100, 4220, 120, -1, 100])],
  ("Store files in a flat dict; a directory's size sums every file whose path starts with it.", "size O(files)", "O(files)"),
  ("A tree where files and folders share one interface (size()), and each folder caches its total, updated along the path when a file is added.", "size O(depth)", "O(nodes)"),
  design=True)


@B
class FileSystem:
    def __init__(self):
        self.files, self.dirs = {}, {"/"}

    def _parents(self, path):
        parts = path.strip("/").split("/")
        return ["/" + "/".join(parts[:i]) for i in range(1, len(parts))]

    def mkdir(self, path):
        self.dirs.update(self._parents(path) + ["/" + path.strip("/")])

    def add_file(self, path, size):
        self.dirs.update(self._parents(path))
        self.files["/" + path.strip("/")] = size

    def size(self, path):
        p = "/" + path.strip("/")
        if p in self.files:
            return self.files[p]
        if p == "/":
            return sum(self.files.values())
        if p not in self.dirs:
            return -1
        return sum(s for f, s in self.files.items() if f.startswith(p + "/"))


class Folder:
    def __init__(self):
        self.children, self.total = {}, 0

    def size(self):
        return self.total


class File:
    def __init__(self, size):
        self.total = size

    def size(self):
        return self.total


@O
class FileSystem:
    def __init__(self):
        self.root = Folder()

    def _walk(self, parts, create):
        node, path = self.root, [self.root]
        for p in parts:
            if p not in node.children:
                if not create:
                    return None, path
                node.children[p] = Folder()
            node = node.children[p]
            path.append(node)
        return node, path

    def mkdir(self, path):
        self._walk([p for p in path.split("/") if p], True)

    def add_file(self, path, size):
        parts = [p for p in path.split("/") if p]
        folder, path_nodes = self._walk(parts[:-1], True)
        folder.children[parts[-1]] = File(size)
        for n in path_nodes:
            n.total += size

    def size(self, path):
        node, _ = self._walk([p for p in path.split("/") if p], False)
        return -1 if node is None else node.size()


# 9 ---------------------------------------------------------------
class EmailChannel:
    def render(self, user, text):
        return f"To: {user} | Subject: {text[:20]}"


class SmsChannel:
    def render(self, user, text):
        return f"SMS {user}: {text[:30]}"


class PushChannel:
    def render(self, user, text):
        return f"PUSH @{user}: {text}"


Q(None, "A Notification Factory", "Easy", "Factory + registry",
  "<code>send(channel, user, text)</code> formats a message for 'email' ('To: user | Subject: ' + first 20 chars), 'sms' ('SMS user: ' + first 30 chars) or 'push' ('PUSH @user: ' + text), or returns 'UNSUPPORTED'. <code>stats()</code> returns [channel, count] pairs for sent messages, sorted by channel.",
  [(((), [("send", ("email", "asha", "Your order #1234 has shipped today")), ("send", ("sms", "ben", "OTP 482913 is valid for 10 minutes only")), ("send", ("push", "chen", "Flash sale!")), ("send", ("fax", "dev", "hi")), ("send", ("sms", "asha", "Delivered")), ("stats", ())]), ['To: asha | Subject: Your order #1234 has', 'SMS ben: OTP 482913 is valid for 10 min', 'PUSH @chen: Flash sale!', 'UNSUPPORTED', 'SMS asha: Delivered', [['email', 1], ['push', 1], ['sms', 2]]])],
  ("An if/elif on the channel name inside send().", "O(1)", "O(c)"),
  ("A registry maps names to channel classes; the factory creates the right one, so adding WhatsApp is one new class and one entry.", "O(1)", "O(c)"),
  design=True)


@B
class Notifier:
    def __init__(self):
        self.count = {}

    def send(self, channel, user, text):
        if channel == "email":
            msg = f"To: {user} | Subject: {text[:20]}"
        elif channel == "sms":
            msg = f"SMS {user}: {text[:30]}"
        elif channel == "push":
            msg = f"PUSH @{user}: {text}"
        else:
            return "UNSUPPORTED"
        self.count[channel] = self.count.get(channel, 0) + 1
        return msg

    def stats(self):
        return [[c, self.count[c]] for c in sorted(self.count)]


@O
class Notifier:
    REGISTRY = {"email": EmailChannel, "sms": SmsChannel, "push": PushChannel}

    def __init__(self):
        self.count = {}

    def send(self, channel, user, text):
        cls = self.REGISTRY.get(channel)
        if cls is None:
            return "UNSUPPORTED"
        self.count[channel] = self.count.get(channel, 0) + 1
        return cls().render(user, text)

    def stats(self):
        return [[c, n] for c, n in sorted(self.count.items())]


# 10 --------------------------------------------------------------
class NoteHandler:
    def __init__(self, note, count, nxt):
        self.note, self.count, self.nxt = note, count, nxt

    def plan(self, amount):
        use = min(amount // self.note, self.count)
        rest = [] if self.nxt is None else self.nxt.plan(amount - use * self.note)
        if self.nxt is None and amount - use * self.note:
            return None
        if rest is None:
            return None
        return ([[self.note, use]] if use else []) + rest


Q(None, "ATM Cash Dispenser", "Medium", "Chain of responsibility",
  "The ATM holds notes as [value, count] pairs. <code>withdraw(amount)</code> dispenses greedily from the largest note down; if that can't make the exact amount it dispenses nothing and returns []. Otherwise it returns the [note, count] pairs used, largest first. <code>cash()</code> returns the total left.",
  [((([[2000, 2], [500, 3], [200, 5], [100, 4]],), [("withdraw", (5700,)), ("cash", ()), ("withdraw", (1700,)), ("withdraw", (150,)), ("withdraw", (5000,)), ("cash", ())]), [[[2000, 2], [500, 3], [200, 1]], 1200, [], [], [], 1200])],
  ("One method with a loop over sorted notes and a rollback if it fails.", "O(d)", "O(d)"),
  ("A chain of handlers, one per note value; each takes what it can and passes the rest on — adding a note value is adding a handler.", "O(d)", "O(d)"),
  design=True)


@B
class ATM:
    def __init__(self, notes):
        self.notes = {v: c for v, c in notes}

    def withdraw(self, amount):
        plan, left = [], amount
        for v in sorted(self.notes, reverse=True):
            use = min(left // v, self.notes[v])
            if use:
                plan.append([v, use])
                left -= use * v
        if left:
            return []
        for v, c in plan:
            self.notes[v] -= c
        return plan

    def cash(self):
        return sum(v * c for v, c in self.notes.items())


@O
class ATM:
    def __init__(self, notes):
        self.notes = sorted(([v, c] for v, c in notes), reverse=True)

    def _chain(self):
        head = None
        for v, c in reversed(self.notes):
            head = NoteHandler(v, c, head)
        return head

    def withdraw(self, amount):
        plan = self._chain().plan(amount)
        if not plan:
            return []
        used = dict((v, c) for v, c in plan)
        for row in self.notes:
            row[1] -= used.get(row[0], 0)
        return plan

    def cash(self):
        return sum(v * c for v, c in self.notes)


# 11 --------------------------------------------------------------
Q(None, "Order Lifecycle State Machine", "Easy", "A transition table",
  "An order starts 'created'. Events: pay (created→paid), ship (paid→shipped), deliver (shipped→delivered), cancel (created or paid→cancelled), return (delivered→returned). <code>event(name)</code> returns the new state, or 'INVALID:' + current state. <code>state()</code> returns the current state.",
  [(((), [("event", ("ship",)), ("event", ("pay",)), ("event", ("ship",)), ("event", ("cancel",)), ("event", ("deliver",)), ("event", ("return",)), ("state", ())]), ['INVALID:created', 'paid', 'shipped', 'INVALID:shipped', 'delivered', 'returned', 'returned'])],
  ("Nested if/elif for every state and event.", "O(1)", "O(1)"),
  ("A dictionary (state, event) → next state: the rules are data, easy to read, test and extend.", "O(1)", "O(transitions)"),
  design=True)


@B
class Order:
    def __init__(self):
        self.s = "created"

    def event(self, name):
        s, new = self.s, None
        if name == "pay" and s == "created":
            new = "paid"
        elif name == "ship" and s == "paid":
            new = "shipped"
        elif name == "deliver" and s == "shipped":
            new = "delivered"
        elif name == "cancel" and s in ("created", "paid"):
            new = "cancelled"
        elif name == "return" and s == "delivered":
            new = "returned"
        if new is None:
            return "INVALID:" + s
        self.s = new
        return new

    def state(self):
        return self.s


@O
class Order:
    MOVES = {("created", "pay"): "paid", ("paid", "ship"): "shipped", ("shipped", "deliver"): "delivered",
             ("created", "cancel"): "cancelled", ("paid", "cancel"): "cancelled", ("delivered", "return"): "returned"}

    def __init__(self):
        self.s = "created"

    def event(self, name):
        nxt = self.MOVES.get((self.s, name))
        if nxt is None:
            return "INVALID:" + self.s
        self.s = nxt
        return nxt

    def state(self):
        return self.s


# 12 --------------------------------------------------------------
Q(348, "Design Tic-Tac-Toe", "Medium", "Count per line",
  "On an n×n board, <code>move(row, col, player)</code> places player 1 or 2 and returns the winner (0 if nobody has won yet). A player wins with a full row, column or diagonal.",
  [(((3,), [("move", (0, 0, 1)), ("move", (0, 2, 2)), ("move", (2, 2, 1)), ("move", (1, 1, 2)), ("move", (2, 0, 1)), ("move", (1, 0, 2)), ("move", (2, 1, 1))]), [0, 0, 0, 0, 0, 0, 1])],
  ("Keep the board and check every row, column and diagonal after each move.", "O(n²) per move", "O(n²)"),
  ("Keep a running count per row, column and diagonal (+1 for player 1, −1 for player 2); a line wins when its count reaches ±n.", "O(1) per move", "O(n)"),
  design=True)


@B
class TicTacToe:
    def __init__(self, n):
        self.n, self.b = n, [[0] * n for _ in range(n)]

    def move(self, row, col, player):
        self.b[row][col] = player
        n, b = self.n, self.b
        lines = [b[i] for i in range(n)] + [[b[i][j] for i in range(n)] for j in range(n)]
        lines += [[b[i][i] for i in range(n)], [b[i][n - 1 - i] for i in range(n)]]
        return player if any(all(x == player for x in line) for line in lines) else 0


@O
class TicTacToe:
    def __init__(self, n):
        self.n, self.rows, self.cols, self.diag, self.anti = n, [0] * n, [0] * n, 0, 0

    def move(self, row, col, player):
        d = 1 if player == 1 else -1
        self.rows[row] += d
        self.cols[col] += d
        if row == col:
            self.diag += d
        if row + col == self.n - 1:
            self.anti += d
        if self.n in (abs(self.rows[row]), abs(self.cols[col]), abs(self.diag), abs(self.anti)):
            return player
        return 0


# 13 --------------------------------------------------------------
Q(None, "Snakes and Ladders", "Medium", "Game loop and turn order",
  "The board has squares 1..size; <code>jumps</code> are [from, to] pairs (ladders go up, snakes down). Players start at 0 and take turns. <code>roll(value)</code> moves the current player (no move if it would pass the last square), applies a jump, and returns [player, square] — or 'WINNER:' + name on reaching the last square, after which every roll returns 'GAME OVER'.",
  [(((20, [[3, 11], [6, 17], [14, 4], [19, 2]], ["ana", "raj"]), [("roll", (3,)), ("roll", (6,)), ("roll", (3,)), ("roll", (5,)), ("roll", (6,)), ("roll", (4,)), ("roll", (6,)), ("roll", (2,)), ("roll", (1,)), ("roll", (4,)), ("roll", (3,)), ("roll", (1,))]), [['ana', 11], ['raj', 17], ['ana', 4], ['raj', 17], ['ana', 10], ['raj', 17], ['ana', 16], ['raj', 2], ['ana', 17], ['raj', 17], 'WINNER:ana', 'GAME OVER'])],
  ("Search the list of jumps on every move.", "O(j) per roll", "O(p + j)"),
  ("A dictionary of jumps and a deque that rotates the turn order.", "O(1) per roll", "O(p + j)"),
  design=True)


@B
class SnakesAndLadders:
    def __init__(self, size, jumps, players):
        self.size, self.jumps, self.players = size, jumps, players
        self.pos, self.turn, self.over = [0] * len(players), 0, False

    def roll(self, value):
        if self.over:
            return "GAME OVER"
        i = self.turn
        self.turn = (self.turn + 1) % len(self.players)
        target = self.pos[i] + value
        if target <= self.size:
            for a, b in self.jumps:
                if a == target:
                    target = b
            self.pos[i] = target
        if self.pos[i] == self.size:
            self.over = True
            return "WINNER:" + self.players[i]
        return [self.players[i], self.pos[i]]


@O
class SnakesAndLadders:
    def __init__(self, size, jumps, players):
        self.size, self.jumps = size, {a: b for a, b in jumps}
        self.order, self.pos, self.over = deque(players), {p: 0 for p in players}, False

    def roll(self, value):
        if self.over:
            return "GAME OVER"
        p = self.order[0]
        self.order.rotate(-1)
        if self.pos[p] + value <= self.size:
            sq = self.pos[p] + value
            self.pos[p] = self.jumps.get(sq, sq)
        if self.pos[p] == self.size:
            self.over = True
            return "WINNER:" + p
        return [p, self.pos[p]]


# 14 --------------------------------------------------------------
Q(None, "Meeting Room Booking", "Medium", "Interval checks per room",
  "<code>book(room, start, end)</code> reserves [start, end) if it doesn't overlap an existing booking in that room and returns True, otherwise False. <code>bookings(room)</code> returns that room's bookings sorted.",
  [(((), [("book", ("A", 10, 20)), ("book", ("A", 15, 25)), ("book", ("A", 20, 30)), ("book", ("B", 15, 25)), ("book", ("A", 5, 10)), ("book", ("A", 0, 6)), ("bookings", ("A",))]), [True, False, True, True, True, False, [[5, 10], [10, 20], [20, 30]]])],
  ("Check the new interval against every booking in the room.", "book O(b)", "O(b)"),
  ("Keep each room's bookings sorted and check only the neighbours found with <code>bisect</code>.", "book O(log b) + insert", "O(b)"),
  design=True)


@B
class RoomBooker:
    def __init__(self):
        self.b = {}

    def book(self, room, start, end):
        for s, e in self.b.get(room, []):
            if start < e and s < end:
                return False
        self.b.setdefault(room, []).append((start, end))
        return True

    def bookings(self, room):
        return [list(x) for x in sorted(self.b.get(room, []))]


@O
class RoomBooker:
    def __init__(self):
        self.b = {}

    def book(self, room, start, end):
        lst = self.b.setdefault(room, [])
        i = bisect.bisect_left(lst, (start, end))
        if i > 0 and lst[i - 1][1] > start:
            return False
        if i < len(lst) and lst[i][0] < end:
            return False
        lst.insert(i, (start, end))
        return True

    def bookings(self, room):
        return [list(x) for x in self.b.get(room, [])]


# 15 --------------------------------------------------------------
Q(None, "Seat Holds That Expire", "Medium", "Booking with a time-to-live",
  "Like a movie or flight booking: <code>hold(user, seats, t)</code> holds all the seats if none is booked or held by someone else at time t (holds last <code>ttl</code>), returning True or False; a user's new hold replaces their old one. <code>confirm(user, t)</code> books the held seats if the hold is still valid (t &lt; hold time + ttl) and returns them sorted, else []. <code>available(t)</code> counts free seats.",
  [(((10, 5), [("hold", ("asha", [1, 2], 0)), ("hold", ("ben", [2, 3], 1)), ("hold", ("ben", [3, 4], 1)), ("available", (2,)), ("confirm", ("asha", 4)), ("confirm", ("ben", 6)), ("hold", ("chen", [3, 4, 5], 6)), ("available", (7,)), ("confirm", ("chen", 8)), ("available", (8,))]), [True, False, True, 6, [1, 2], [], True, 5, [3, 4, 5], 5])],
  ("Scan every user's hold for each seat check.", "O(users · seats)", "O(seats)"),
  ("A dictionary seat → (holder, expiry), plus a set of booked seats.", "O(seats in the request)", "O(seats)"),
  design=True)


@B
class SeatHolds:
    def __init__(self, n, ttl):
        self.n, self.ttl, self.holds, self.booked = n, ttl, {}, set()

    def _held_by_other(self, seat, user, t):
        for u, (seats, at) in self.holds.items():
            if u != user and seat in seats and t < at + self.ttl:
                return True
        return False

    def hold(self, user, seats, t):
        if any(s in self.booked or self._held_by_other(s, user, t) for s in seats):
            return False
        self.holds[user] = (list(seats), t)
        return True

    def confirm(self, user, t):
        if user not in self.holds:
            return []
        seats, at = self.holds.pop(user)
        if t >= at + self.ttl:
            return []
        self.booked.update(seats)
        return sorted(seats)

    def available(self, t):
        busy = set(self.booked)
        for seats, at in self.holds.values():
            if t < at + self.ttl:
                busy.update(seats)
        return self.n - len(busy)


@O
class SeatHolds:
    def __init__(self, n, ttl):
        self.n, self.ttl = n, ttl
        self.seat = {}
        self.mine = {}
        self.booked = set()

    def _free_for(self, s, user, t):
        if s in self.booked:
            return False
        h = self.seat.get(s)
        return h is None or h[0] == user or t >= h[1]

    def hold(self, user, seats, t):
        if not all(self._free_for(s, user, t) for s in seats):
            return False
        for s in self.mine.pop(user, ([], 0))[0]:
            if self.seat.get(s, (None,))[0] == user:
                del self.seat[s]
        for s in seats:
            self.seat[s] = (user, t + self.ttl)
        self.mine[user] = (list(seats), t + self.ttl)
        return True

    def confirm(self, user, t):
        seats, expiry = self.mine.pop(user, ([], 0))
        for s in seats:
            self.seat.pop(s, None)
        if t >= expiry:
            return []
        self.booked.update(seats)
        return sorted(seats)

    def available(self, t):
        return self.n - len(self.booked) - sum(1 for s, (u, e) in self.seat.items() if t < e)


# 16 --------------------------------------------------------------
Q(None, "In-Memory Store With Transactions", "Hard", "Nested begin, rollback, commit",
  "<code>set(k, v)</code>, <code>get(k)</code> (None if missing) and <code>delete(k)</code> work on a key-value store. <code>begin()</code> opens a (possibly nested) transaction; <code>rollback()</code> undoes the innermost one and <code>commit()</code> makes all open ones permanent — both return False if there's no open transaction.",
  [(((), [("set", ("a", 10)), ("begin", ()), ("set", ("a", 20)), ("begin", ()), ("delete", ("a",)), ("get", ("a",)), ("rollback", ()), ("get", ("a",)), ("rollback", ()), ("get", ("a",)), ("begin", ()), ("set", ("b", 5)), ("commit", ()), ("rollback", ()), ("get", ("b",))]), [None, None, None, None, None, None, True, 20, True, 10, None, None, True, False, 5])],
  ("Copy the whole store on every begin and restore the copy on rollback.", "begin O(n)", "O(n · depth)"),
  ("Keep an undo log per transaction: record each key's old value the first time it changes, and restore only those keys.", "O(1) per write", "O(changes)"),
  design=True)


@B
class TxStore:
    def __init__(self):
        self.data, self.snaps = {}, []

    def set(self, k, v):
        self.data[k] = v

    def get(self, k):
        return self.data.get(k)

    def delete(self, k):
        self.data.pop(k, None)

    def begin(self):
        self.snaps.append(dict(self.data))

    def rollback(self):
        if not self.snaps:
            return False
        self.data = self.snaps.pop()
        return True

    def commit(self):
        if not self.snaps:
            return False
        self.snaps = []
        return True


MISSING = "<missing>"


@O
class TxStore:
    def __init__(self):
        self.data, self.logs = {}, []

    def _remember(self, k):
        if self.logs and k not in self.logs[-1]:
            self.logs[-1][k] = self.data.get(k, MISSING)

    def set(self, k, v):
        self._remember(k)
        self.data[k] = v

    def get(self, k):
        return self.data.get(k)

    def delete(self, k):
        self._remember(k)
        self.data.pop(k, None)

    def begin(self):
        self.logs.append({})

    def rollback(self):
        if not self.logs:
            return False
        for k, old in self.logs.pop().items():
            if old == MISSING:
                self.data.pop(k, None)
            else:
                self.data[k] = old
        return True

    def commit(self):
        if not self.logs:
            return False
        self.logs = []
        return True


# 17 --------------------------------------------------------------
def topic_match(pattern, topic):
    if not pattern:
        return not topic
    if pattern[0] == "#":
        return any(topic_match(pattern[1:], topic[i:]) for i in range(len(topic) + 1))
    return bool(topic) and pattern[0] in ("*", topic[0]) and topic_match(pattern[1:], topic[1:])


Q(None, "Event Bus With Wildcards", "Medium", "Topic routing like RabbitMQ",
  "Topics are dot-separated words, e.g. 'orders.eu.created'. In a subscription pattern '*' matches exactly one word and '#' matches zero or more. <code>subscribe(name, pattern)</code>, <code>unsubscribe(name, pattern)</code>, and <code>publish(topic)</code> returns the sorted names that receive it (each once).",
  [(((), [("subscribe", ("audit", "#")), ("subscribe", ("eu_ops", "orders.eu.*")), ("subscribe", ("created", "*.*.created")), ("subscribe", ("orders", "orders.#")), ("publish", ("orders.eu.created",)), ("publish", ("orders.us.created",)), ("publish", ("payments.failed",)), ("unsubscribe", ("audit", "#")), ("publish", ("payments.failed",)), ("publish", ("orders",))]), [None, None, None, None, ['audit', 'created', 'eu_ops', 'orders'], ['audit', 'created', 'orders'], ['audit'], None, [], ['orders']])],
  ("Test every subscription's pattern against the topic.", "publish O(s · L)", "O(s)"),
  ("A trie of pattern words; walk it with the topic, branching into '*' and '#' children only where they exist.", "publish O(matching paths)", "O(total pattern length)"),
  design=True)


@B
class EventBus:
    def __init__(self):
        self.subs = set()

    def subscribe(self, name, pattern):
        self.subs.add((name, pattern))

    def unsubscribe(self, name, pattern):
        self.subs.discard((name, pattern))

    def publish(self, topic):
        words = topic.split(".")
        return sorted({n for n, p in self.subs if topic_match(p.split("."), words)})


@O
class EventBus:
    def __init__(self):
        self.root = {"subs": set(), "kids": {}}

    def _node(self, pattern, create):
        node = self.root
        for w in pattern.split("."):
            if w not in node["kids"]:
                if not create:
                    return None
                node["kids"][w] = {"subs": set(), "kids": {}}
            node = node["kids"][w]
        return node

    def subscribe(self, name, pattern):
        self._node(pattern, True)["subs"].add(name)

    def unsubscribe(self, name, pattern):
        node = self._node(pattern, False)
        if node:
            node["subs"].discard(name)

    def publish(self, topic):
        words, out = topic.split("."), set()

        def walk(node, i):
            if i == len(words):
                out.update(node["subs"])
            hash_node = node["kids"].get("#")
            if hash_node:
                for j in range(i, len(words) + 1):
                    walk(hash_node, j)
            if i < len(words):
                for key in (words[i], "*"):
                    if key in node["kids"]:
                        walk(node["kids"][key], i + 1)
        walk(self.root, 0)
        return sorted(out)


# 18 --------------------------------------------------------------
Q(None, "Split Expenses", "Hard", "Net balances and settling up",
  "Like Splitwise: <code>expense(payer, amount, people)</code> splits the amount equally among the people (who may include the payer). <code>balances()</code> returns [person, net] pairs (positive = is owed), non-zero only, sorted by name, rounded to 2. <code>settle()</code> returns payments [from, to, amount] made greedily: the person who owes most pays the person owed most (ties by name), until everyone is even.",
  [(((), [("expense", ("asha", 900, ["asha", "ben", "chen"])), ("expense", ("ben", 300, ["ben", "chen"])), ("expense", ("chen", 120, ["asha", "chen"])), ("balances", ()), ("settle", ())]), [None, None, None, [['asha', 540.0], ['ben', -150.0], ['chen', -390.0]], [['chen', 'asha', 390.0], ['ben', 'asha', 150.0]]])],
  ("Recompute every balance from the full expense log each time.", "balances O(expenses · people)", "O(expenses)"),
  ("Keep a running net per person; settle with two heaps (biggest creditor, biggest debtor).", "settle O(p log p)", "O(p)"),
  design=True)


@B
class Splitter:
    def __init__(self):
        self.log = []

    def _net(self):
        net = {}
        for payer, amount, people in self.log:
            share = amount / len(people)
            net[payer] = net.get(payer, 0) + amount
            for p in people:
                net[p] = net.get(p, 0) - share
        return net

    def expense(self, payer, amount, people):
        self.log.append((payer, amount, people))

    def balances(self):
        return [[p, round(v, 2)] for p, v in sorted(self._net().items()) if round(v, 2) != 0]

    def settle(self):
        net = {p: round(v, 2) for p, v in self._net().items()}
        out = []
        while True:
            debt = [(v, p) for p, v in net.items() if v < 0]
            cred = [(-v, p) for p, v in net.items() if v > 0]
            if not debt or not cred:
                return out
            dv, d = min(debt)
            cv, c = min(cred)
            amt = round(min(-dv, -cv), 2)
            out.append([d, c, amt])
            net[d] = round(net[d] + amt, 2)
            net[c] = round(net[c] - amt, 2)


@O
class Splitter:
    def __init__(self):
        self.net = {}

    def expense(self, payer, amount, people):
        share = amount / len(people)
        self.net[payer] = self.net.get(payer, 0) + amount
        for p in people:
            self.net[p] = self.net.get(p, 0) - share

    def balances(self):
        return [[p, round(v, 2)] for p, v in sorted(self.net.items()) if round(v, 2) != 0]

    def settle(self):
        debt = [(round(v, 2), p) for p, v in self.net.items() if round(v, 2) < 0]
        cred = [(-round(v, 2), p) for p, v in self.net.items() if round(v, 2) > 0]
        heapq.heapify(debt)
        heapq.heapify(cred)
        out = []
        while debt and cred:
            dv, d = heapq.heappop(debt)
            cv, c = heapq.heappop(cred)
            amt = round(min(-dv, -cv), 2)
            out.append([d, c, amt])
            if round(dv + amt, 2) < 0:
                heapq.heappush(debt, (round(dv + amt, 2), d))
            if round(cv + amt, 2) < 0:
                heapq.heappush(cred, (round(cv + amt, 2), c))
        return out


# 19 --------------------------------------------------------------
Q(1244, "Design A Leaderboard", "Medium", "Scores and top-k",
  "<code>addScore(player, score)</code> adds to a player's score (new players start at 0). <code>top(k)</code> returns the sum of the k highest scores. <code>reset(player)</code> sets the player's score to 0.",
  [(((), [("addScore", (1, 73)), ("addScore", (2, 56)), ("addScore", (3, 39)), ("addScore", (4, 51)), ("addScore", (5, 4)), ("top", (1,)), ("reset", (1,)), ("reset", (2,)), ("addScore", (2, 51)), ("top", (3,))]), [None, None, None, None, None, 73, None, None, None, 141])],
  ("Sort all scores on every top(k).", "top O(n log n)", "O(n)"),
  ("<code>heapq.nlargest</code> over the scores.", "top O(n log k)", "O(n)"),
  design=True)


@B
class Leaderboard:
    def __init__(self):
        self.s = {}

    def addScore(self, player, score):
        self.s[player] = self.s.get(player, 0) + score

    def top(self, k):
        return sum(sorted(self.s.values(), reverse=True)[:k])

    def reset(self, player):
        self.s[player] = 0


@O
class Leaderboard:
    def __init__(self):
        self.s = {}

    def addScore(self, player, score):
        self.s[player] = self.s.get(player, 0) + score

    def top(self, k):
        return sum(heapq.nlargest(k, self.s.values()))

    def reset(self, player):
        self.s.pop(player, None)


# 20 --------------------------------------------------------------
Q(None, "Assign Orders to the Nearest Driver", "Medium", "Food-delivery dispatch",
  "Drivers start free at positions on a road: [id, position]. <code>order(position)</code> assigns the nearest free driver (ties: the one at the lower position, then lower id) and returns their id, or −1. <code>complete(driver_id, new_position)</code> frees that driver at their new position.",
  [((([[1, 0], [2, 10], [3, 25], [4, 40]],), [("order", (12,)), ("order", (12,)), ("order", (30,)), ("complete", (2, 31)), ("order", (33,)), ("order", (5,)), ("order", (5,)), ("complete", (1, 6)), ("order", (8,))]), [2, 1, 3, None, 2, 4, -1, None, 1])],
  ("Scan every free driver for the closest.", "order O(d)", "O(d)"),
  ("Keep free drivers in a list sorted by (position, id) and check the two neighbours found with <code>bisect</code>.", "order O(log d) + delete", "O(d)"),
  design=True)


@B
class Dispatcher:
    def __init__(self, drivers):
        self.free = {i: p for i, p in drivers}

    def order(self, position):
        if not self.free:
            return -1
        best = min(self.free, key=lambda i: (abs(self.free[i] - position), self.free[i], i))
        del self.free[best]
        return best

    def complete(self, driver_id, new_position):
        self.free[driver_id] = new_position


@O
class Dispatcher:
    def __init__(self, drivers):
        self.free = sorted((p, i) for i, p in drivers)

    def order(self, position):
        if not self.free:
            return -1
        j = bisect.bisect_left(self.free, (position, -1))
        cands = [k for k in (j - 1, j) if 0 <= k < len(self.free)]
        k = min(cands, key=lambda k: (abs(self.free[k][0] - position), self.free[k]))
        return self.free.pop(k)[1]

    def complete(self, driver_id, new_position):
        bisect.insort(self.free, (new_position, driver_id))
