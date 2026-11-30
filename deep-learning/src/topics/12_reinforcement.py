from lib import *
import math
import numpy as np

TOPIC(
    id="reinforcement", title="Reinforcement Learning: Bandits to RLHF", glyph="🎮",
    blurb="Learning by trial and error: exploration with ε-greedy and UCB, regret, discounted returns, Bellman equations, policy evaluation, value and policy iteration, Monte Carlo, TD(0), Q-learning vs SARSA, replay buffers, policy gradients, advantages and GAE, PPO's clipped objective, and the reward models behind RLHF.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">return       G_t = r_t + γ·r_{t+1} + γ²·r_{t+2} + …
Bellman      V(s) = Σ_a π(a|s) Σ_s' P(s'|s,a) [r + γ·V(s')]
Q-learning   Q(s,a) ← Q(s,a) + α [r + γ·max_a' Q(s',a') − Q(s,a)]      # off-policy
SARSA        Q(s,a) ← Q(s,a) + α [r + γ·Q(s',a') − Q(s,a)]             # on-policy
policy grad  ∇J = E[ ∇ log π(a|s) · A(s,a) ]
PPO          L = E[ min(ρ·A, clip(ρ, 1−ε, 1+ε)·A) ],  ρ = π_new / π_old</code></pre>
<p>Libraries: <code>gymnasium</code> for environments, <code>stable-baselines3</code> for DQN/PPO, <code>trl</code> for RLHF on language models.</p>
""")

# A 4-state slippery corridor: actions 0 = left, 1 = right; the move slips the other way 10% of the time.
# Reaching state 3 gives reward 1 and ends the episode. P[s][a] = [(prob, next_state, reward, done), ...]
P = [
    [[(0.9, 0, 0.0, False), (0.1, 1, 0.0, False)], [(0.9, 1, 0.0, False), (0.1, 0, 0.0, False)]],
    [[(0.9, 0, 0.0, False), (0.1, 2, 0.0, False)], [(0.9, 2, 0.0, False), (0.1, 0, 0.0, False)]],
    [[(0.9, 1, 0.0, False), (0.1, 3, 1.0, True)], [(0.9, 3, 1.0, True), (0.1, 1, 0.0, False)]],
    [[(1.0, 3, 0.0, True)], [(1.0, 3, 0.0, True)]],
]


def r4(x):
    return [round(float(v), 4) for v in x]


def model_arrays(P):
    """Expected reward R[s, a] and transition matrix T[s, a, s'] (no future value after a terminal step)."""
    S, A = len(P), len(P[0])
    T, R = np.zeros((S, A, S)), np.zeros((S, A))
    for s in range(S):
        for a in range(A):
            for p, s2, r, done in P[s][a]:
                R[s, a] += p * r
                if not done:
                    T[s, a, s2] += p
    return T, R


Q(None, "ε-Greedy Action Choice", "Easy", "Explore a little, exploit the rest",
  "With probability ε pick a random arm, otherwise the arm with the highest estimate (lowest index on ties). Each step gives a uniform random number u and the random arm to use if exploring. Return the arms chosen.",
  [(([0.2, 0.8, 0.5], 0.1, [(0.05, 2), (0.50, 0), (0.95, 1), (0.08, 0), (0.30, 2)]), [2, 1, 1, 0, 1])],
  ("A loop with if/else and a manual argmax.", "O(n · k)", "O(n)"),
  ("<code>np.argmax</code> on the estimates once.", "O(k + n)", "O(n)"),
  viz=(([0.1, 0.9], 0.5, [(0.2, 0), (0.7, 0)])))


@B
def eps_greedy(estimates, eps, draws):
    best = 0
    for i in range(len(estimates)):
        if estimates[i] > estimates[best]:
            best = i
    out = []
    for u, rand_arm in draws:
        out.append(rand_arm if u < eps else best)
    return out


@O
def eps_greedy(estimates, eps, draws):
    best = int(np.argmax(estimates))
    return [arm if u < eps else best for u, arm in draws]


Q(None, "Update Action Values Incrementally", "Easy", "A running mean without storing rewards",
  "For a stream of (arm, reward) pulls, keep each arm's estimate with Q ← Q + (r − Q)/n. Return the final estimates (rounded to 4) and pull counts. It equals the sample average, without keeping every reward.",
  [((3, [(0, 1.0), (1, 0.0), (0, 0.0), (2, 1.0), (0, 1.0), (1, 1.0), (2, 1.0), (2, 0.0)]), ([0.6667, 0.5, 0.6667], [3, 2, 3]))],
  ("Incremental updates in a loop.", "O(n)", "O(k)"),
  ("<code>np.bincount</code> of rewards over counts.", "O(n + k)", "O(k)"),
  viz=((2, [(0, 1.0), (0, 0.0)])))


@B
def incremental_values(k, pulls):
    q, n = [0.0] * k, [0] * k
    for a, r in pulls:
        n[a] += 1
        q[a] += (r - q[a]) / n[a]
    return ([round(v, 4) for v in q], n)


@O
def incremental_values(k, pulls):
    arms = np.array([a for a, _ in pulls])
    rewards = np.array([r for _, r in pulls])
    n = np.bincount(arms, minlength=k)
    s = np.bincount(arms, weights=rewards, minlength=k)
    return (r4(np.divide(s, n, out=np.zeros(k), where=n > 0)), n.tolist())


Q(None, "Upper Confidence Bound (UCB1)", "Medium", "Optimism in the face of uncertainty",
  "UCB1 scores each arm as its estimate + c·√(ln t / n), so rarely tried arms get a bonus. Untried arms are picked first (lowest index). Return the chosen arm and the scores (rounded to 4; None for untried arms) for each situation (estimates, counts, t).",
  [(([([0.6, 0.5, 0.2], [10, 5, 1], 16), ([0.6, 0.5, 0.2], [100, 50, 10], 160), ([0.6, 0.5, 0.0], [3, 2, 0], 5)], 2.0), [(2, [1.6531, 1.9893, 3.5302]), (2, [1.0506, 1.1372, 1.6248]), (2, [2.0649, 2.2941, None])])],
  ("Score each arm in a loop.", "O(s · k)", "O(k)"),
  ("Vectorised bonus and argmax.", "O(s · k)", "O(k)"),
  viz=(([([0.5, 0.4], [1, 1], 2)], 1.0)))


@B
def ucb1(situations, c):
    out = []
    for q, n, t in situations:
        scores = []
        for qi, ni in zip(q, n):
            scores.append(None if ni == 0 else round(qi + c * math.sqrt(math.log(t) / ni), 4))
        if 0 in n:
            arm = n.index(0)
        else:
            arm = max(range(len(q)), key=lambda i: (scores[i], -i))
        out.append((arm, scores))
    return out


@O
def ucb1(situations, c):
    out = []
    for q, n, t in situations:
        n_arr = np.array(n, dtype=float)
        with np.errstate(divide="ignore"):
            s = np.array(q) + c * np.sqrt(np.log(t) / n_arr)
        arm = int(np.argmin(n_arr)) if 0 in n else int(np.argmax(s))
        out.append((arm, [None if ni == 0 else round(float(v), 4) for v, ni in zip(s, n)]))
    return out


Q(None, "Measure Regret", "Easy", "What exploration costs",
  "Regret is how much reward you lost versus always pulling the best arm. Given the arms' true means and the arms a strategy pulled, return the cumulative regret after each pull (rounded to 4).",
  [(([0.2, 0.7, 0.5], [0, 2, 1, 1, 0, 1, 1, 1]), [0.5, 0.7, 0.7, 0.7, 1.2, 1.2, 1.2, 1.2])],
  ("Add up the gaps in a loop.", "O(n)", "O(n)"),
  ("<code>np.cumsum</code> of the gaps.", "O(n)", "O(n)"),
  viz=(([0.1, 0.9], [0, 1])))


@B
def regret(means, pulls):
    best, total, out = max(means), 0.0, []
    for a in pulls:
        total += best - means[a]
        out.append(round(total, 4))
    return out


@O
def regret(means, pulls):
    m = np.array(means)
    return r4(np.cumsum(m.max() - m[pulls]))


Q(None, "Discounted Return", "Easy", "Rewards now are worth more",
  "The return is G = r₀ + γ·r₁ + γ²·r₂ + …. Return G (rounded to 4) for each discount factor. γ near 0 is short-sighted; near 1 values the future almost as much as now.",
  [(([0.0, 0.0, 1.0, 0.0, 5.0], [0.0, 0.5, 0.9, 0.99, 1.0]), [0.0, 0.5625, 4.0905, 5.7831, 6.0])],
  ("A loop with a running power of γ.", "O(g · n)", "O(1)"),
  ("A dot product with <code>γ ** np.arange(n)</code>.", "O(g · n)", "O(n)"),
  viz=(([1.0, 1.0], [0.5])))


@B
def discounted(rewards, gammas):
    out = []
    for g in gammas:
        total, w = 0.0, 1.0
        for r in rewards:
            total += w * r
            w *= g
        out.append(round(total, 4))
    return out


@O
def discounted(rewards, gammas):
    r = np.array(rewards)
    return [round(float(r @ (g ** np.arange(len(r)))), 4) for g in gammas]


Q(None, "Returns-to-Go for Every Step", "Easy", "Work backwards",
  "Policy-gradient methods need the return from every step onwards. Compute G_t = r_t + γ·G_{t+1} from the end backwards, and return the list (rounded to 4).",
  [(([1.0, 0.0, -1.0, 2.0, 0.0, 3.0], 0.9), [3.4195, 2.6883, 2.987, 4.43, 2.7, 3.0])],
  ("For each step, sum the discounted future (quadratic).", "O(n²)", "O(n)"),
  ("One backward pass.", "O(n)", "O(n)"),
  viz=(([1.0, 1.0, 1.0], 0.5)))


@B
def returns_to_go(rewards, gamma):
    out = []
    for t in range(len(rewards)):
        out.append(round(sum(gamma ** (k - t) * rewards[k] for k in range(t, len(rewards))), 4))
    return out


@O
def returns_to_go(rewards, gamma):
    out, g = [], 0.0
    for r in reversed(rewards):
        g = r + gamma * g
        out.append(g)
    return r4(out[::-1])


Q(None, "Evaluate a Policy", "Medium", "The Bellman expectation equation",
  "For the slippery corridor <code>P</code> and a policy giving the probability of each action in each state, compute V(s) for γ = 0.9. The brute force repeats Bellman updates until nothing changes; the efficient way solves the linear system (I − γ·P_π)·V = R_π directly. Return V rounded to 4 for each policy.",
  [((P, [[[0.5, 0.5]] * 4, [[0.0, 1.0]] * 4, [[1.0, 0.0]] * 4], 0.9), [[0.4288, 0.5241, 0.7358, 0.0], [0.7661, 0.8607, 0.9775, 0.0], [0.0078, 0.0166, 0.1134, 0.0]])],
  ("Iterative policy evaluation until the change is below 1e-12.", "O(iters · S² · A)", "O(S)"),
  ("<code>np.linalg.solve</code> on the Bellman system.", "O(S³)", "O(S²)"),
  viz=(([[[(1.0, 1, 1.0, True)]], [[(1.0, 1, 0.0, True)]]], [[[1.0], [1.0]]], 0.9)))


@B
def evaluate_policy(P, policies, gamma):
    out = []
    for pi in policies:
        V = [0.0] * len(P)
        while True:
            new = []
            for s in range(len(P)):
                v = 0.0
                for a, pa in enumerate(pi[s]):
                    for p, s2, r, done in P[s][a]:
                        v += pa * p * (r + (0 if done else gamma * V[s2]))
                new.append(v)
            delta = max(abs(a - b) for a, b in zip(new, V))
            V = new
            if delta < 1e-12:
                break
        out.append([round(v, 4) for v in V])
    return out


@O
def evaluate_policy(P, policies, gamma):
    T, R = model_arrays(P)
    out = []
    for pi in policies:
        pi = np.array(pi)
        P_pi, R_pi = np.einsum("sa,sat->st", pi, T), (pi * R).sum(1)
        out.append(r4(np.linalg.solve(np.eye(len(P)) - gamma * P_pi, R_pi)))
    return out


Q(None, "Value Iteration", "Medium", "Find the best values and policy",
  "Repeat V(s) ← max_a Σ p·(r + γ·V(s')) until it stops changing, then act greedily. Return the optimal values (rounded to 4) and the best action in each non-terminal state (ties: the lower action), for γ = 0.9.",
  [((P, 0.9), ([0.7661, 0.8607, 0.9775, 0.0], [1, 1, 1]))],
  ("Nested loops over states, actions and outcomes.", "O(iters · S · A · S')", "O(S)"),
  ("Vectorised with the R and T arrays.", "O(iters · S² · A)", "O(S² · A)"),
  viz=(([[[(1.0, 1, 1.0, True)], [(1.0, 1, 0.0, True)]], [[(1.0, 1, 0.0, True)], [(1.0, 1, 0.0, True)]]], 0.9)))


@B
def value_iteration(P, gamma):
    V = [0.0] * len(P)
    while True:
        new = []
        for s in range(len(P)):
            new.append(max(sum(p * (r + (0 if d else gamma * V[s2])) for p, s2, r, d in P[s][a]) for a in range(len(P[s]))))
        delta = max(abs(a - b) for a, b in zip(new, V))
        V = new
        if delta < 1e-12:
            break
    policy = []
    for s in range(len(P) - 1):
        qs = [sum(p * (r + (0 if d else gamma * V[s2])) for p, s2, r, d in P[s][a]) for a in range(len(P[s]))]
        policy.append(qs.index(max(qs)))
    return ([round(v, 4) for v in V], policy)


@O
def value_iteration(P, gamma):
    T, R = model_arrays(P)
    V = np.zeros(len(P))
    while True:
        Qsa = R + gamma * T @ V
        new = Qsa.max(1)
        if np.abs(new - V).max() < 1e-12:
            V = new
            break
        V = new
    return (r4(V), [int(a) for a in (R + gamma * T @ V).argmax(1)[:-1]])


Q(None, "Policy Iteration", "Medium", "Evaluate, improve, repeat",
  "Start from 'always go left', evaluate the policy exactly, switch every state to the greedy action, and repeat until the policy stops changing. Return the final policy for non-terminal states, the values (rounded to 4) and how many improvement rounds it took. It reaches the same answer as value iteration in very few rounds.",
  [((P, 0.9), ([1, 1, 1], [0.7661, 0.8607, 0.9775, 0.0], 2))],
  ("Iterative evaluation inside the loop.", "O(rounds · iters · S² · A)", "O(S)"),
  ("Exact evaluation with a linear solve.", "O(rounds · S³)", "O(S²)"),
  viz=(([[[(1.0, 1, 1.0, True)], [(1.0, 1, 0.0, True)]], [[(1.0, 1, 0.0, True)], [(1.0, 1, 0.0, True)]]], 0.9)))


@B
def policy_iteration(P, gamma):
    policy = [0] * len(P)
    rounds = 0
    while True:
        rounds += 1
        V = [0.0] * len(P)
        while True:
            new = [sum(p * (r + (0 if d else gamma * V[s2])) for p, s2, r, d in P[s][policy[s]]) for s in range(len(P))]
            delta = max(abs(a - b) for a, b in zip(new, V))
            V = new
            if delta < 1e-12:
                break
        better = []
        for s in range(len(P)):
            qs = [sum(p * (r + (0 if d else gamma * V[s2])) for p, s2, r, d in P[s][a]) for a in range(len(P[s]))]
            better.append(qs.index(max(qs)) if max(qs) > qs[policy[s]] + 1e-12 else policy[s])
        if better == policy:
            return (policy[:-1], [round(v, 4) for v in V], rounds)
        policy = better


@O
def policy_iteration(P, gamma):
    T, R = model_arrays(P)
    S = len(P)
    policy, rounds = np.zeros(S, dtype=int), 0
    while True:
        rounds += 1
        V = np.linalg.solve(np.eye(S) - gamma * T[np.arange(S), policy], R[np.arange(S), policy])
        Qsa = R + gamma * T @ V
        better = np.where(Qsa.max(1) > Qsa[np.arange(S), policy] + 1e-12, Qsa.argmax(1), policy)
        if (better == policy).all():
            return ([int(a) for a in policy[:-1]], r4(V), rounds)
        policy = better


Q(None, "From Values to Action Values", "Easy", "One-step lookahead",
  "Given state values V, the action value is Q(s, a) = Σ p·(r + γ·V(s')) (no future after a terminal step). Return the Q table (rounded to 4) for the corridor with γ = 0.9.",
  [((P, [0.6, 0.75, 0.92, 0.0], 0.9), [[0.5535, 0.6615], [0.5688, 0.7992], [0.7075, 0.9675], [0.0, 0.0]])],
  ("Loops over states, actions and outcomes.", "O(S · A · S')", "O(S · A)"),
  ("<code>R + γ · T @ V</code>.", "O(S² · A)", "O(S · A)"),
  viz=(([[[(1.0, 1, 1.0, True)]], [[(1.0, 1, 0.0, True)]]], [0.0, 0.0], 0.9)))


@B
def q_from_v(P, V, gamma):
    return [[round(sum(p * (r + (0 if d else gamma * V[s2])) for p, s2, r, d in P[s][a]), 4) for a in range(len(P[s]))] for s in range(len(P))]


@O
def q_from_v(P, V, gamma):
    T, R = model_arrays(P)
    return (R + gamma * T @ np.array(V)).round(4).tolist()


Q(None, "Monte Carlo Value Estimates", "Medium", "Average the returns you saw",
  "Each episode is a list of (state, reward received after leaving it). First-visit Monte Carlo averages, for each state, the return from its first visit in every episode. Return the estimates for states 0–2 (rounded to 4; None if never visited) with γ = 0.9.",
  [(([[(0, 0.0), (1, 0.0), (2, 1.0)], [(0, 0.0), (0, 0.0), (1, 0.0), (0, 0.0), (1, 0.0), (2, 1.0)], [(1, 0.0), (2, 0.0), (1, 0.0), (2, 1.0)]], 3, 0.9), [0.7002, 0.786, 0.9367])],
  ("Compute every visit's return by summing forwards.", "O(e · n²)", "O(n)"),
  ("Backward returns, keep the earliest per state.", "O(e · n)", "O(n)"),
  viz=(([[(0, 1.0)]], 1, 0.9)))


@B
def mc_first_visit(episodes, n_states, gamma):
    totals, counts = [0.0] * n_states, [0] * n_states
    for ep in episodes:
        seen = set()
        for t, (s, _) in enumerate(ep):
            if s in seen:
                continue
            seen.add(s)
            G = sum(gamma ** (k - t) * ep[k][1] for k in range(t, len(ep)))
            totals[s] += G
            counts[s] += 1
    return [round(totals[s] / counts[s], 4) if counts[s] else None for s in range(n_states)]


@O
def mc_first_visit(episodes, n_states, gamma):
    totals, counts = np.zeros(n_states), np.zeros(n_states)
    for ep in episodes:
        G, first = 0.0, {}
        for s, r in reversed(ep):
            G = r + gamma * G
            first[s] = G
        for s, g in first.items():
            totals[s] += g
            counts[s] += 1
    return [round(float(t / c), 4) if c else None for t, c in zip(totals, counts)]


Q(None, "TD(0) Learning", "Medium", "Learn from every step, not every episode",
  "Temporal-difference learning updates after each transition: V(s) ← V(s) + α·(r + γ·V(s') − V(s)), with no future value after a terminal step. Starting from zeros, apply the transitions <code>(s, r, s', done)</code> in order and return V (rounded to 4).",
  [(([(0, 0.0, 1, False), (1, 0.0, 2, False), (2, 1.0, 3, True), (0, 0.0, 1, False), (1, 0.0, 2, False), (2, 1.0, 3, True), (1, 0.0, 2, False), (2, 1.0, 3, True)], 4, 0.5, 0.9), [0.0, 0.45, 0.875, 0.0])],
  ("A loop of updates on a list.", "O(n)", "O(S)"),
  ("The same updates on a NumPy array.", "O(n)", "O(S)"),
  viz=(([(0, 1.0, 1, True)], 2, 0.5, 0.9)))


@B
def td0(transitions, n_states, alpha, gamma):
    V = [0.0] * n_states
    for s, r, s2, done in transitions:
        target = r + (0 if done else gamma * V[s2])
        V[s] += alpha * (target - V[s])
    return [round(v, 4) for v in V]


@O
def td0(transitions, n_states, alpha, gamma):
    V = np.zeros(n_states)
    for s, r, s2, done in transitions:
        V[s] += alpha * (r + gamma * V[s2] * (not done) - V[s])
    return r4(V)


TRANSITIONS = [(0, 1, 0.0, 1, False), (1, 1, 0.0, 2, False), (2, 1, 1.0, 3, True), (0, 0, 0.0, 0, False), (0, 1, 0.0, 1, False),
               (1, 0, 0.0, 0, False), (0, 1, 0.0, 1, False), (1, 1, 0.0, 2, False), (2, 0, 0.0, 1, False), (1, 1, 0.0, 2, False), (2, 1, 1.0, 3, True)]


Q(None, "Q-Learning", "Medium", "Learn the best action values off-policy",
  "Apply Q(s,a) ← Q(s,a) + α·(r + γ·max_a' Q(s',a') − Q(s,a)) for each transition <code>(s, a, r, s', done)</code>, starting from zeros. Return the Q table (rounded to 4) and the greedy action in states 0–2.",
  [((TRANSITIONS, 4, 2, 0.5, 0.9), ([[0.0, 0.0], [0.0, 0.3375], [0.1013, 0.75], [0.0, 0.0]], [0, 1, 1]))],
  ("Lists of lists and max() per update.", "O(n · A)", "O(S · A)"),
  ("A NumPy Q table and <code>.max()</code>.", "O(n · A)", "O(S · A)"),
  viz=(([(0, 1, 1.0, 1, True)], 2, 2, 0.5, 0.9)))


@B
def q_learning(transitions, n_states, n_actions, alpha, gamma):
    Qt = [[0.0] * n_actions for _ in range(n_states)]
    for s, a, r, s2, done in transitions:
        target = r + (0 if done else gamma * max(Qt[s2]))
        Qt[s][a] += alpha * (target - Qt[s][a])
    greedy = [row.index(max(row)) for row in Qt[:3]]
    return ([[round(v, 4) for v in row] for row in Qt], greedy)


@O
def q_learning(transitions, n_states, n_actions, alpha, gamma):
    Qt = np.zeros((n_states, n_actions))
    for s, a, r, s2, done in transitions:
        Qt[s, a] += alpha * (r + gamma * Qt[s2].max() * (not done) - Qt[s, a])
    return (Qt.round(4).tolist(), [int(a) for a in Qt[:3].argmax(1)])


Q(None, "SARSA vs Q-Learning", "Medium", "On-policy vs off-policy targets",
  "For one transition (s, a, r, s', a') — where a' is the action the agent actually takes next, possibly exploring — SARSA's target uses Q(s', a'), Q-learning's uses max Q(s', ·). Return both targets and both updated Q(s, a) values (rounded to 4). SARSA learns the value of the policy it follows, including its exploration; Q-learning learns the greedy policy.",
  [(([[0.2, 0.5], [0.1, 0.9], [0.0, 0.0]], (0, 1, 0.0, 1, 0), 0.5, 0.9), (0.09, 0.81, 0.295, 0.655)), (([[0.2, 0.5], [0.1, 0.9], [0.0, 0.0]], (0, 1, 0.0, 1, 1), 0.5, 0.9), (0.81, 0.81, 0.655, 0.655))],
  ("Arithmetic with list indexing.", "O(A)", "O(1)"),
  ("NumPy indexing.", "O(A)", "O(1)"),
  viz=(([[0.0, 1.0], [0.5, 0.2]], (0, 0, 0.0, 1, 1), 0.5, 0.9)))


@B
def sarsa_vs_q(Qt, transition, alpha, gamma):
    s, a, r, s2, a2 = transition
    t_sarsa = r + gamma * Qt[s2][a2]
    t_q = r + gamma * max(Qt[s2])
    return (round(t_sarsa, 4), round(t_q, 4), round(Qt[s][a] + alpha * (t_sarsa - Qt[s][a]), 4), round(Qt[s][a] + alpha * (t_q - Qt[s][a]), 4))


@O
def sarsa_vs_q(Qt, transition, alpha, gamma):
    Qt = np.array(Qt)
    s, a, r, s2, a2 = transition
    targets = np.array([r + gamma * Qt[s2, a2], r + gamma * Qt[s2].max()])
    return tuple(r4(np.concatenate([targets, Qt[s, a] + alpha * (targets - Qt[s, a])])))


Q(None, "An Experience Replay Buffer", "Easy", "Why DQN remembers",
  "DQN stores transitions in a fixed-size circular buffer and trains on random samples, which breaks the correlation between consecutive steps. Push the items in order into a buffer of <code>capacity</code> (the oldest is overwritten), then return the buffer contents in slot order and the items at the given sample slots.",
  [((5, ["t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8"], [0, 3, 4, 1]), (['t6', 't7', 't8', 't4', 't5'], ['t6', 't4', 't5', 't7']))],
  ("A list that pops from the front when full, re-ordered into slots.", "O(n · c)", "O(c)"),
  ("A fixed array with a write pointer (modulo).", "O(n)", "O(c)"),
  viz=((2, ["a", "b", "c"], [0])))


@B
def replay_buffer(capacity, pushes, sample_slots):
    slots = [None] * capacity
    for i, item in enumerate(pushes):
        slots[i % capacity] = item
    return ([x for x in slots if x is not None], [slots[i] for i in sample_slots])


@O
def replay_buffer(capacity, pushes, sample_slots):
    buf = np.empty(capacity, dtype=object)
    ptr = 0
    for item in pushes:
        buf[ptr] = item
        ptr = (ptr + 1) % capacity
    filled = min(len(pushes), capacity)
    return (buf[:filled].tolist(), buf[sample_slots].tolist())


Q(None, "The Policy-Gradient Step", "Medium", "∇ log π for a softmax policy",
  "For a softmax policy over action logits, the gradient of log π(a) with respect to the logits is onehot(a) − π. REINFORCE multiplies it by the return or advantage. Return π (rounded to 4), log π(a) (rounded to 4) and the gradient (rounded to 4) for each (logits, action).",
  [(([([2.0, 1.0, 0.1], 0), ([2.0, 1.0, 0.1], 2), ([0.0, 0.0, 0.0, 0.0], 1)],), [([0.659, 0.2424, 0.0986], -0.417, [0.341, -0.2424, -0.0986]), ([0.659, 0.2424, 0.0986], -2.317, [-0.659, -0.2424, 0.9014]), ([0.25, 0.25, 0.25, 0.25], -1.3863, [-0.25, 0.75, -0.25, -0.25])])],
  ("Softmax and the gradient by hand.", "O(n · k)", "O(k)"),
  ("Stable softmax with NumPy and <code>np.eye</code>.", "O(n · k)", "O(k)"),
  viz=(([([0.0, 1.0], 1)],)))


@B
def policy_gradient(cases):
    out = []
    for logits, a in cases:
        m = max(logits)
        e = [math.exp(z - m) for z in logits]
        pi = [v / sum(e) for v in e]
        grad = [(1.0 if i == a else 0.0) - p for i, p in enumerate(pi)]
        out.append(([round(p, 4) for p in pi], round(math.log(pi[a]), 4), [round(g, 4) for g in grad]))
    return out


@O
def policy_gradient(cases):
    out = []
    for logits, a in cases:
        z = np.array(logits)
        pi = np.exp(z - z.max())
        pi /= pi.sum()
        out.append((r4(pi), round(float(np.log(pi[a])), 4), r4(np.eye(len(z))[a] - pi)))
    return out


Q(None, "Advantages With a Baseline", "Easy", "Lower variance, same direction",
  "Subtracting a baseline (the critic's value estimate) from each return gives the advantage A = G − V(s): how much better the action was than expected. Many implementations then normalise advantages to mean 0 and standard deviation 1 (population std). Return both, rounded to 4.",
  [(([4.0, 2.5, 1.0, 3.0, 0.5], [3.0, 3.0, 1.5, 2.0, 1.0]), ([1.0, -0.5, -0.5, 1.0, -0.5], [1.2247, -0.8165, -0.8165, 1.2247, -0.8165]))],
  ("Mean and std by hand.", "O(n)", "O(n)"),
  ("Vectorised.", "O(n)", "O(n)"),
  viz=(([1.0, 3.0], [2.0, 2.0])))


@B
def advantages(returns, values):
    A = [g - v for g, v in zip(returns, values)]
    m = sum(A) / len(A)
    sd = math.sqrt(sum((x - m) ** 2 for x in A) / len(A))
    return ([round(x, 4) for x in A], [round((x - m) / sd, 4) for x in A])


@O
def advantages(returns, values):
    A = np.array(returns) - np.array(values)
    return (r4(A), r4((A - A.mean()) / A.std()))


Q(None, "Generalised Advantage Estimation", "Hard", "Blend one-step and long-run advantages",
  "GAE sums TD errors δ_t = r_t + γ·V(s_{t+1})·(1 − done_t) − V(s_t) with weights (γλ)^k, computed backwards: A_t = δ_t + γλ·(1 − done_t)·A_{t+1}. λ = 0 gives one-step TD; λ = 1 gives Monte Carlo minus the baseline. <code>values</code> has one more entry than <code>rewards</code> (the bootstrap value). Return the advantages (rounded to 4) for each λ.",
  [(([1.0, 0.0, 0.0, 1.0, 0.0], [0.5, 0.4, 0.6, 0.8, 0.3, 0.2], [False, False, False, True, False], 0.9, [0.0, 0.95, 1.0]), [[0.86, 0.14, 0.12, 0.2, -0.12], [1.1924, 0.3888, 0.291, 0.2, -0.12], [1.229, 0.41, 0.3, 0.2, -0.12]])],
  ("Sum the weighted TD errors forwards for every step.", "O(n²)", "O(n)"),
  ("One backward recursion.", "O(n)", "O(n)"),
  viz=(([1.0], [0.0, 0.0], [True], 0.9, [0.95])))


@B
def gae(rewards, values, dones, gamma, lams):
    out = []
    n = len(rewards)
    deltas = [rewards[t] + gamma * values[t + 1] * (0 if dones[t] else 1) - values[t] for t in range(n)]
    for lam in lams:
        adv = []
        for t in range(n):
            total, w = 0.0, 1.0
            for k in range(t, n):
                total += w * deltas[k]
                if dones[k]:
                    break
                w *= gamma * lam
            adv.append(round(total, 4))
        out.append(adv)
    return out


@O
def gae(rewards, values, dones, gamma, lams):
    r, v, nd = np.array(rewards), np.array(values), 1 - np.array(dones, dtype=float)
    delta = r + gamma * v[1:] * nd - v[:-1]
    out = []
    for lam in lams:
        adv, A = np.zeros(len(r)), 0.0
        for t in range(len(r) - 1, -1, -1):
            A = delta[t] + gamma * lam * nd[t] * A
            adv[t] = A
        out.append(r4(adv))
    return out


Q(None, "PPO's Clipped Objective", "Medium", "Don't move the policy too far at once",
  "PPO compares new and old log-probabilities of the taken actions: ρ = exp(new − old). Each sample's objective is min(ρ·A, clip(ρ, 1 − ε, 1 + ε)·A), so a single update can't profit from moving the policy far. Return the ratios, the per-sample objectives and their mean (rounded to 4).",
  [(([-0.5, -1.2, -0.1, -2.0], [-0.9, -1.0, -0.4, -1.5], [1.0, -0.5, 2.0, -1.0], 0.2), ([1.4918, 0.8187, 1.3499, 0.6065], [1.2, -0.4094, 2.4, -0.8], 0.5977))],
  ("exp, clip and min in a loop.", "O(n)", "O(n)"),
  ("<code>np.minimum</code> and <code>np.clip</code>.", "O(n)", "O(n)"),
  viz=(([0.0], [-0.5], [1.0], 0.2)))


@B
def ppo_clip(new_logp, old_logp, adv, eps):
    ratios, objs = [], []
    for n, o, a in zip(new_logp, old_logp, adv):
        rho = math.exp(n - o)
        clipped = min(max(rho, 1 - eps), 1 + eps)
        ratios.append(round(rho, 4))
        objs.append(min(rho * a, clipped * a))
    return (ratios, [round(v, 4) for v in objs], round(sum(objs) / len(objs), 4))


@O
def ppo_clip(new_logp, old_logp, adv, eps):
    rho, A = np.exp(np.array(new_logp) - np.array(old_logp)), np.array(adv)
    obj = np.minimum(rho * A, np.clip(rho, 1 - eps, 1 + eps) * A)
    return (r4(rho), r4(obj), round(float(obj.mean()), 4))


Q(None, "Train a Reward Model for RLHF", "Medium", "Learn from human preferences",
  "RLHF trains a reward model on pairs where people preferred one answer: the Bradley–Terry loss is −log σ(r_chosen − r_rejected). Then the policy is optimised for that reward minus a KL penalty that keeps it close to the reference model. Return the mean loss (rounded to 4), the share of pairs ranked correctly (%, rounded to 1), and the KL-penalised rewards r − β·(log π − log π_ref) (rounded to 4).",
  [(([(2.1, 0.3), (0.5, 1.2), (1.0, 0.9), (3.0, -1.0)], [1.5, 2.0, 0.8], [-1.2, -0.4, -2.0], [-1.5, -1.6, -1.9], 0.1), (0.4797, 75.0, [1.47, 1.88, 0.81]))],
  ("log1p and exp in loops.", "O(p + n)", "O(n)"),
  ("Vectorised with <code>np.logaddexp</code> for stability.", "O(p + n)", "O(n)"),
  viz=(([(1.0, 0.0)], [1.0], [-1.0], [-1.0], 0.1)))


@B
def reward_model(pairs, rewards, logp_policy, logp_ref, beta):
    losses, correct = [], 0
    for c, r in pairs:
        d = c - r
        losses.append(math.log(1 + math.exp(-d)))
        if d > 0:
            correct += 1
    shaped = [rw - beta * (lp - lr) for rw, lp, lr in zip(rewards, logp_policy, logp_ref)]
    return (round(sum(losses) / len(losses), 4), round(correct / len(pairs) * 100, 1), [round(v, 4) for v in shaped])


@O
def reward_model(pairs, rewards, logp_policy, logp_ref, beta):
    d = np.array([c - r for c, r in pairs])
    shaped = np.array(rewards) - beta * (np.array(logp_policy) - np.array(logp_ref))
    return (round(float(np.logaddexp(0, -d).mean()), 4), round(float(100 * (d > 0).mean()), 1), r4(shaped))
