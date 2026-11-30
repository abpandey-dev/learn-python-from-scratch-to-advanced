from lib import *
import math
import numpy as np

TOPIC(
    id="graph-neural-networks", title="Graph Neural Networks", glyph="🕸",
    blurb="Learning on networks of users, molecules, transactions and knowledge: adjacency and edge_index formats, GCN normalisation and layers, GraphSAGE and aggregators, graph attention, over-smoothing, k-hop receptive fields, readout and mini-batching, link prediction with Hits@K and MRR, label propagation, PageRank, random walks and skip-gram pairs, the Laplacian, TransE and the Weisfeiler–Lehman test.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">message passing   h_v' = UPDATE( h_v, AGGREGATE{ MESSAGE(h_v, h_u) : u ∈ N(v) } )
GCN               H' = σ( D̂^-½ Â D̂^-½ · H · W ),   Â = A + I
GraphSAGE         h_v' = σ( W_self·h_v + W_neigh·mean(h_u) )
GAT               α_vu = softmax_u( LeakyReLU( aᵀ[W h_v ‖ W h_u] ) )
link score        σ( z_u · z_v )
TransE            score(h, r, t) = −‖ e_h + r − e_t ‖</code></pre>
<p>Libraries: <code>torch_geometric</code> (PyG), <code>dgl</code>, <code>networkx</code> for classic graph algorithms.</p>
""")


def r4(x):
    return [round(float(v), 4) for v in x]


def norm_adj(n, edges):
    A = np.eye(n)
    for u, v in edges:
        A[u, v] = A[v, u] = 1
    d = A.sum(1)
    return A / np.sqrt(np.outer(d, d))


G5 = [(0, 1), (0, 2), (1, 2), (2, 3), (3, 4)]


Q(None, "Adjacency Matrix and Degrees", "Easy", "From an edge list to a matrix",
  "Build the adjacency matrix of an undirected graph with n nodes from its edge list, and return it with each node's degree.",
  [((5, G5), ([[0, 1, 1, 0, 0], [1, 0, 1, 0, 0], [1, 1, 0, 1, 0], [0, 0, 1, 0, 1], [0, 0, 0, 1, 0]], [2, 2, 3, 2, 1]))],
  ("Fill a list of lists.", "O(n² + m)", "O(n²)"),
  ("NumPy fancy indexing for both directions at once.", "O(n² + m)", "O(n²)"),
  viz=((3, [(0, 1), (1, 2)])))


@B
def adjacency(n, edges):
    A = [[0] * n for _ in range(n)]
    for u, v in edges:
        A[u][v] = A[v][u] = 1
    return (A, [sum(row) for row in A])


@O
def adjacency(n, edges):
    A = np.zeros((n, n), dtype=int)
    e = np.array(edges)
    A[e[:, 0], e[:, 1]] = A[e[:, 1], e[:, 0]] = 1
    return (A.tolist(), A.sum(1).tolist())


Q(None, "GCN Normalised Adjacency", "Medium", "Add self-loops, then scale by degree",
  "GCN uses Â = A + I and normalises it symmetrically: Â_ij / √(d_i·d_j), where d counts the self-loop. This keeps feature scales stable however many neighbours a node has. Return the matrix rounded to 4.",
  [((4, [(0, 1), (0, 2), (0, 3)]), [[0.25, 0.3536, 0.3536, 0.3536], [0.3536, 0.5, 0.0, 0.0], [0.3536, 0.0, 0.5, 0.0], [0.3536, 0.0, 0.0, 0.5]])],
  ("Loops over every entry.", "O(n²)", "O(n²)"),
  ("<code>A / np.sqrt(np.outer(d, d))</code>.", "O(n²)", "O(n²)"),
  viz=((2, [(0, 1)])))


@B
def gcn_norm(n, edges):
    A = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for u, v in edges:
        A[u][v] = A[v][u] = 1.0
    d = [sum(row) for row in A]
    return [[round(A[i][j] / math.sqrt(d[i] * d[j]), 4) for j in range(n)] for i in range(n)]


@O
def gcn_norm(n, edges):
    return norm_adj(n, edges).round(4).tolist()


Q(None, "One GCN Layer", "Medium", "Average neighbours, then transform",
  "Compute H' = ReLU(Â_norm · H · W) for node features H and weights W, with the normalised adjacency from the previous question. Return H' rounded to 4.",
  [((5, G5, [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0], [0.0, 0.0], [2.0, 1.0]], [[1.0, -1.0, 0.5], [0.5, 1.0, -1.0]]), [[0.933, 0.0, 0.0], [0.933, 0.0, 0.0], [0.808, 0.0, 0.0], [1.4536, 0.0, 0.0], [1.25, 0.0, 0.0]])],
  ("Triple loops for the two products.", "O(n² · f + n · f · h)", "O(n · f)"),
  ("Two matrix products.", "O(n² · f + n · f · h)", "O(n²)"),
  viz=((2, [(0, 1)], [[1.0], [0.0]], [[1.0]])))


@B
def gcn_layer(n, edges, H, W):
    A = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for u, v in edges:
        A[u][v] = A[v][u] = 1.0
    d = [sum(row) for row in A]
    An = [[A[i][j] / math.sqrt(d[i] * d[j]) for j in range(n)] for i in range(n)]
    AH = [[sum(An[i][k] * H[k][f] for k in range(n)) for f in range(len(H[0]))] for i in range(n)]
    return [[round(max(0.0, sum(AH[i][f] * W[f][o] for f in range(len(W)))), 4) for o in range(len(W[0]))] for i in range(n)]


@O
def gcn_layer(n, edges, H, W):
    return np.maximum(norm_adj(n, edges) @ np.array(H) @ np.array(W), 0).round(4).tolist()


Q(None, "GraphSAGE Mean Aggregation", "Medium", "Keep yourself, add your neighbourhood",
  "GraphSAGE keeps a node's own features separate: h' = ReLU(h·W_self + mean(neighbours' h)·W_neigh) (zero mean for isolated nodes). Return h' for every node, rounded to 4. Because it only needs a node's neighbourhood, it works on nodes never seen in training (inductive).",
  [((4, [(0, 1), (0, 2), (1, 2)], [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0], [3.0, 3.0]], [[1.0, 0.0], [0.0, 1.0]], [[0.5, -0.5], [0.5, 0.5]]), [[1.75, 0.25], [0.75, 0.75], [1.5, 1.0], [3.0, 3.0]])],
  ("Neighbour lists and manual sums.", "O(m · f + n · f · h)", "O(n · f)"),
  ("A row-normalised adjacency times H.", "O(n² · f)", "O(n²)"),
  viz=((2, [(0, 1)], [[1.0], [2.0]], [[1.0]], [[1.0]])))


@B
def sage_mean(n, edges, H, W_self, W_neigh):
    nb = [[] for _ in range(n)]
    for u, v in edges:
        nb[u].append(v)
        nb[v].append(u)
    f = len(H[0])
    out = []
    for i in range(n):
        m = [sum(H[j][k] for j in nb[i]) / len(nb[i]) if nb[i] else 0.0 for k in range(f)]
        row = []
        for o in range(len(W_self[0])):
            z = sum(H[i][k] * W_self[k][o] for k in range(f)) + sum(m[k] * W_neigh[k][o] for k in range(f))
            row.append(round(max(0.0, z), 4))
        out.append(row)
    return out


@O
def sage_mean(n, edges, H, W_self, W_neigh):
    A = np.zeros((n, n))
    for u, v in edges:
        A[u, v] = A[v, u] = 1
    deg = A.sum(1, keepdims=True)
    M = np.divide(A, deg, out=np.zeros_like(A), where=deg > 0) @ np.array(H)
    return np.maximum(np.array(H) @ np.array(W_self) + M @ np.array(W_neigh), 0).round(4).tolist()


Q(None, "Sum, Mean or Max Aggregation?", "Easy", "Which one can count?",
  "For a scalar feature on each node, return every node's (sum, mean, max) over its neighbours. Node 0 has neighbours with features [1, 1] and node 3 has [1]: mean and max can't tell them apart, sum can. That's why GIN uses sum.",
  [((5, [(0, 1), (0, 2), (3, 4)], [0.0, 1.0, 1.0, 0.0, 1.0]), [(2.0, 1.0, 1.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0)])],
  ("Neighbour lists and three reductions.", "O(n + m)", "O(n + m)"),
  ("<code>np.add.at</code> and <code>np.maximum.at</code>.", "O(n + m)", "O(n)"),
  viz=((2, [(0, 1)], [1.0, 2.0])))


@B
def aggregators(n, edges, x):
    nb = [[] for _ in range(n)]
    for u, v in edges:
        nb[u].append(x[v])
        nb[v].append(x[u])
    return [(round(sum(v), 4), round(sum(v) / len(v), 4), round(max(v), 4)) if v else (0.0, 0.0, 0.0) for v in nb]


@O
def aggregators(n, edges, x):
    e = np.array(edges); x = np.array(x, dtype=float)
    src, dst = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    s, c, mx = np.zeros(n), np.zeros(n), np.full(n, -np.inf)
    np.add.at(s, dst, x[src]); np.add.at(c, dst, 1); np.maximum.at(mx, dst, x[src])
    mean = np.divide(s, c, out=np.zeros(n), where=c > 0)
    mx[c == 0] = 0.0
    return [(round(float(a), 4), round(float(b), 4), round(float(m), 4)) for a, b, m in zip(s, mean, mx)]


Q(None, "Graph Attention Weights", "Hard", "Learn how much each neighbour matters",
  "In GAT, z = H·W; for node i and each j in its neighbours plus itself, e_ij = LeakyReLU₀.₂(a · [z_i ‖ z_j]), and α_ij is the softmax of e over those j. Return, for each node, the (j, α_ij) pairs sorted by j and the new feature Σ α_ij·z_j, rounded to 4.",
  [((3, [(0, 1), (1, 2)], [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]], [[1.0, 0.0], [0.0, 2.0]], [0.5, -0.5, 1.0, 0.5]), ([[(0, 0.5), (1, 0.5)], [(0, 0.2119), (1, 0.2119), (2, 0.5761)], [(1, 0.2689), (2, 0.7311)]], [[0.5, 1.0], [0.7881, 1.5761], [0.7311, 2.0]]))],
  ("Loops over each node's neighbourhood.", "O(m · h)", "O(n · h)"),
  ("Score all pairs, mask non-edges with −∞, softmax rows.", "O(n² · h)", "O(n²)"),
  viz=((2, [(0, 1)], [[1.0], [0.0]], [[1.0]], [1.0, 1.0])))


@B
def gat(n, edges, H, W, a):
    z = [[sum(H[i][k] * W[k][o] for k in range(len(W))) for o in range(len(W[0]))] for i in range(n)]
    nb = [{i} for i in range(n)]
    for u, v in edges:
        nb[u].add(v)
        nb[v].add(u)
    h = len(z[0])
    att, out = [], []
    for i in range(n):
        js = sorted(nb[i])
        e = []
        for j in js:
            s = sum(a[k] * z[i][k] for k in range(h)) + sum(a[h + k] * z[j][k] for k in range(h))
            e.append(s if s > 0 else 0.2 * s)
        m = max(e)
        w = [math.exp(v - m) for v in e]
        al = [v / sum(w) for v in w]
        att.append([(j, round(x, 4)) for j, x in zip(js, al)])
        out.append([round(sum(al[t] * z[js[t]][k] for t in range(len(js))), 4) for k in range(h)])
    return (att, out)


@O
def gat(n, edges, H, W, a):
    z = np.array(H) @ np.array(W)
    h = z.shape[1]
    a = np.array(a)
    mask = np.eye(n, dtype=bool)
    for u, v in edges:
        mask[u, v] = mask[v, u] = True
    e = (z @ a[:h])[:, None] + (z @ a[h:])[None, :]
    e = np.where(e > 0, e, 0.2 * e)
    e = np.where(mask, e, -np.inf)
    al = np.exp(e - e.max(1, keepdims=True))
    al /= al.sum(1, keepdims=True)
    att = [[(int(j), round(float(al[i, j]), 4)) for j in np.flatnonzero(mask[i])] for i in range(n)]
    return (att, (al @ z).round(4).tolist())


Q(None, "Watch Over-Smoothing Happen", "Medium", "Too many layers make every node look the same",
  "Apply the GCN propagation x ← Â_norm·x (no weights) repeatedly to a scalar feature and return the population standard deviation across nodes after each step, rounded to 4. It shrinks towards a constant: deep GCNs blur nodes together, so most use only 2–3 layers.",
  [((5, G5, [1.0, 0.0, 0.0, 0.0, -1.0], 6), [0.3799, 0.2988, 0.2374, 0.1889, 0.1504, 0.1198])],
  ("Matrix–vector product by hand each step.", "O(k · n²)", "O(n²)"),
  ("NumPy matrix–vector products.", "O(k · n²)", "O(n²)"),
  viz=((2, [(0, 1)], [1.0, 0.0], 2)))


@B
def oversmoothing(n, edges, x, steps):
    A = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for u, v in edges:
        A[u][v] = A[v][u] = 1.0
    d = [sum(r) for r in A]
    An = [[A[i][j] / math.sqrt(d[i] * d[j]) for j in range(n)] for i in range(n)]
    out = []
    for _ in range(steps):
        x = [sum(An[i][j] * x[j] for j in range(n)) for i in range(n)]
        m = sum(x) / n
        out.append(round(math.sqrt(sum((v - m) ** 2 for v in x) / n), 4))
    return out


@O
def oversmoothing(n, edges, x, steps):
    An, x, out = norm_adj(n, edges), np.array(x), []
    for _ in range(steps):
        x = An @ x
        out.append(round(float(x.std()), 4))
    return out


Q(None, "k-Hop Neighbourhoods", "Easy", "What a k-layer GNN can see",
  "A k-layer GNN combines information from nodes up to k hops away. Return, for k = 1..kmax, the sorted list of nodes within k hops of <code>src</code> (excluding src).",
  [((6, [(0, 1), (1, 2), (2, 3), (3, 4), (1, 5)], 0, 3), [[1], [1, 2, 5], [1, 2, 3, 5]])],
  ("Breadth-first search level by level.", "O(k · (n + m))", "O(n)"),
  ("Boolean reachability with powers of (A + I).", "O(k · n²)", "O(n²)"),
  viz=((3, [(0, 1), (1, 2)], 0, 2)))


@B
def k_hop(n, edges, src, kmax):
    nb = [[] for _ in range(n)]
    for u, v in edges:
        nb[u].append(v)
        nb[v].append(u)
    seen, frontier, out = {src}, [src], []
    for _ in range(kmax):
        nxt = []
        for u in frontier:
            for v in nb[u]:
                if v not in seen:
                    seen.add(v)
                    nxt.append(v)
        frontier = nxt
        out.append(sorted(seen - {src}))
    return out


@O
def k_hop(n, edges, src, kmax):
    A = np.eye(n, dtype=bool)
    for u, v in edges:
        A[u, v] = A[v, u] = True
    reach, out = np.eye(n, dtype=bool)[src], []
    for _ in range(kmax):
        reach = (reach.astype(int) @ A.astype(int)) > 0
        out.append([int(i) for i in np.flatnonzero(reach) if i != src])
    return out


Q(None, "Readout: From Nodes to a Graph", "Easy", "Graph classification needs one vector per graph",
  "Node embeddings from several graphs arrive together with a <code>batch</code> vector saying which graph each node belongs to. Return each graph's sum, mean and max pooled vectors, rounded to 4. Molecule property prediction works this way.",
  [(([[1.0, 2.0], [3.0, 0.0], [0.0, 1.0], [2.0, 2.0], [4.0, -1.0]], [0, 0, 0, 1, 1]), [([4.0, 3.0], [1.3333, 1.0], [3.0, 2.0]), ([6.0, 1.0], [3.0, 0.5], [4.0, 2.0])])],
  ("Group by graph in a dictionary.", "O(n · f)", "O(g · f)"),
  ("Boolean masks per graph.", "O(g · n · f)", "O(n · f)"),
  viz=(([[1.0], [3.0]], [0, 0])))


@B
def readout(emb, batch):
    groups = {}
    for e, g in zip(emb, batch):
        groups.setdefault(g, []).append(e)
    out = []
    for g in sorted(groups):
        rows = groups[g]
        f = len(rows[0])
        s = [sum(r[k] for r in rows) for k in range(f)]
        out.append(([round(v, 4) for v in s], [round(v / len(rows), 4) for v in s], [round(max(r[k] for r in rows), 4) for k in range(f)]))
    return out


@O
def readout(emb, batch):
    E, b = np.array(emb), np.array(batch)
    return [(r4(E[b == g].sum(0)), r4(E[b == g].mean(0)), r4(E[b == g].max(0))) for g in np.unique(b)]


Q(None, "Mini-Batch Several Graphs", "Easy", "One big disconnected graph",
  "PyG batches small graphs by stacking them into one graph with no edges between them. Each graph is (number of nodes, edges). Shift each graph's node ids by the nodes before it, and return the combined edge list and the batch vector.",
  [(([(3, [(0, 1), (1, 2)]), (2, [(0, 1)]), (4, [(0, 1), (1, 2), (2, 3), (3, 0)])],), ([(0, 1), (1, 2), (3, 4), (5, 6), (6, 7), (7, 8), (8, 5)], [0, 0, 0, 1, 1, 2, 2, 2, 2]))],
  ("Loop with a running offset.", "O(n + m)", "O(n + m)"),
  ("<code>np.cumsum</code> for the offsets and <code>np.repeat</code> for the batch.", "O(n + m)", "O(n + m)"),
  viz=(([(2, [(0, 1)]), (1, [])],)))


@B
def batch_graphs(graphs):
    edges, batch, off = [], [], 0
    for g, (n, es) in enumerate(graphs):
        edges += [(u + off, v + off) for u, v in es]
        batch += [g] * n
        off += n
    return (edges, batch)


@O
def batch_graphs(graphs):
    sizes = np.array([n for n, _ in graphs])
    offs = np.concatenate([[0], np.cumsum(sizes)[:-1]])
    edges = [(int(u + o), int(v + o)) for o, (_, es) in zip(offs, graphs) for u, v in es]
    return (edges, np.repeat(np.arange(len(graphs)), sizes).tolist())


Q(None, "Build edge_index With Self-Loops", "Easy", "The format PyG expects",
  "PyG stores edges as a 2×E <code>edge_index</code> of directed pairs. For an undirected edge list, add both directions and a self-loop on every node, remove duplicates, sort by (source, target) and return [sources, targets].",
  [((4, [(0, 1), (1, 2), (1, 0), (2, 3)]), [[0, 0, 1, 1, 1, 2, 2, 2, 3, 3], [0, 1, 0, 1, 2, 1, 2, 3, 2, 3]])],
  ("Collect pairs in a set and sort.", "O(m log m)", "O(m)"),
  ("<code>np.unique(..., axis=0)</code> on stacked pairs.", "O(m log m)", "O(m)"),
  viz=((2, [(0, 1)])))


@B
def edge_index(n, edges):
    pairs = {(i, i) for i in range(n)}
    for u, v in edges:
        pairs.add((u, v))
        pairs.add((v, u))
    s = sorted(pairs)
    return [[u for u, _ in s], [v for _, v in s]]


@O
def edge_index(n, edges):
    e = np.array(edges)
    allp = np.vstack([e, e[:, ::-1], np.repeat(np.arange(n)[:, None], 2, 1)])
    u = np.unique(allp, axis=0)
    return [u[:, 0].tolist(), u[:, 1].tolist()]


Q(None, "Score Candidate Links", "Easy", "Will these two connect?",
  "Link prediction scores a pair (u, v) as σ(z_u · z_v) from node embeddings. Return the scores (rounded to 4) and the pairs ranked from most to least likely. This powers 'people you may know' and product recommendations.",
  [(([[1.0, 0.5], [0.8, 0.9], [-1.0, 0.2], [0.1, -0.7]], [(0, 1), (0, 2), (1, 3), (2, 3)]), ([0.7773, 0.2891, 0.3659, 0.4403], [(0, 1), (2, 3), (1, 3), (0, 2)]))],
  ("Dot products in a loop.", "O(p · d + p log p)", "O(p)"),
  ("Row-wise dot with <code>np.einsum</code>.", "O(p · d + p log p)", "O(p)"),
  viz=(([[1.0], [1.0], [-1.0]], [(0, 1), (0, 2)])))


@B
def link_scores(emb, pairs):
    sc = [1 / (1 + math.exp(-sum(a * b for a, b in zip(emb[u], emb[v])))) for u, v in pairs]
    order = sorted(range(len(pairs)), key=lambda i: -sc[i])
    return ([round(s, 4) for s in sc], [pairs[i] for i in order])


@O
def link_scores(emb, pairs):
    E, p = np.array(emb), np.array(pairs)
    s = 1 / (1 + np.exp(-np.einsum("ij,ij->i", E[p[:, 0]], E[p[:, 1]])))
    return (r4(s), [pairs[i] for i in np.argsort(-s, kind="stable")])


Q(None, "Hits@K and MRR", "Medium", "How link predictors are compared",
  "Each true edge is scored against its own negative edges. Its rank is 1 + the number of negatives scoring higher. Return each rank, Hits@K (share with rank ≤ K) and the mean reciprocal rank, rounded to 4.",
  [(([0.9, 0.6, 0.4], [[0.5, 0.95, 0.2], [0.7, 0.8, 0.65], [0.1, 0.2, 0.3]], 2), ([2, 4, 1], 0.6667, 0.5833))],
  ("Count higher negatives in a loop.", "O(p · q)", "O(p)"),
  ("Broadcast comparison and sum.", "O(p · q)", "O(p · q)"),
  viz=(([0.9], [[0.5]], 1)))


@B
def hits_mrr(pos, negs, k):
    ranks = [1 + sum(1 for s in ns if s > p) for p, ns in zip(pos, negs)]
    return (ranks, round(sum(r <= k for r in ranks) / len(ranks), 4), round(sum(1 / r for r in ranks) / len(ranks), 4))


@O
def hits_mrr(pos, negs, k):
    r = 1 + (np.array(negs) > np.array(pos)[:, None]).sum(1)
    return (r.tolist(), round(float((r <= k).mean()), 4), round(float((1 / r).mean()), 4))


Q(None, "Label Propagation", "Medium", "Spread a few known labels across the graph",
  "Some nodes have a known score (e.g. 1 = fraud, 0 = legitimate); the rest start at 0.5. Each iteration, every unknown node takes the mean of its neighbours' previous values while known nodes stay fixed. Return the values after <code>iters</code> iterations, rounded to 4. It's a strong, cheap baseline before training a GNN.",
  [((6, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (1, 4)], [1.0, None, None, None, None, 0.0], 20), [1.0, 0.6354, 0.5469, 0.4531, 0.3646, 0.0])],
  ("Rebuild the list each iteration.", "O(t · (n + m))", "O(n)"),
  ("Row-normalised adjacency times the vector, then reset known nodes.", "O(t · n²)", "O(n²)"),
  viz=((3, [(0, 1), (1, 2)], [1.0, None, 0.0], 1)))


@B
def label_prop(n, edges, labels, iters):
    nb = [[] for _ in range(n)]
    for u, v in edges:
        nb[u].append(v)
        nb[v].append(u)
    x = [0.5 if l is None else l for l in labels]
    for _ in range(iters):
        x = [labels[i] if labels[i] is not None else sum(x[j] for j in nb[i]) / len(nb[i]) for i in range(n)]
    return [round(v, 4) for v in x]


@O
def label_prop(n, edges, labels, iters):
    A = np.zeros((n, n))
    for u, v in edges:
        A[u, v] = A[v, u] = 1
    P = A / A.sum(1, keepdims=True)
    known = np.array([l is not None for l in labels])
    y = np.array([0.0 if l is None else l for l in labels])
    x = np.where(known, y, 0.5)
    for _ in range(iters):
        x = np.where(known, y, P @ x)
    return r4(x)


Q(None, "PageRank", "Medium", "Importance from the links pointing at you",
  "Rank nodes of a directed graph: PR ← (1 − d)/n + d·(Σ over in-links PR(u)/outdeg(u) + share of dangling nodes' rank spread evenly). Start uniform, run <code>iters</code> iterations, return ranks rounded to 4.",
  [((4, [(0, 1), (0, 2), (1, 2), (2, 0), (3, 2)], 0.85, 50), [0.3725, 0.1958, 0.3941, 0.0375]), ((3, [(0, 1), (1, 2)], 0.85, 50), [0.1844, 0.3412, 0.4744])],
  ("Loop over edges each iteration.", "O(t · (n + m))", "O(n)"),
  ("A column-stochastic matrix and matrix–vector products.", "O(t · n²)", "O(n²)"),
  viz=((2, [(0, 1)], 0.85, 2)))


@B
def pagerank(n, edges, d, iters):
    out = [0] * n
    for u, _ in edges:
        out[u] += 1
    pr = [1 / n] * n
    for _ in range(iters):
        dangling = sum(pr[i] for i in range(n) if out[i] == 0)
        new = [(1 - d) / n + d * dangling / n] * n
        for u, v in edges:
            new[v] += d * pr[u] / out[u]
        pr = new
    return [round(v, 4) for v in pr]


@O
def pagerank(n, edges, d, iters):
    M = np.zeros((n, n))
    for u, v in edges:
        M[v, u] += 1
    out = M.sum(0)
    M = np.where(out > 0, M / np.where(out > 0, out, 1), 1 / n)
    pr = np.full(n, 1 / n)
    for _ in range(iters):
        pr = (1 - d) / n + d * M @ pr
    return r4(pr)


Q(None, "A Random Walk", "Easy", "The raw material of DeepWalk and node2vec",
  "Walk an undirected graph from <code>start</code>. At each step, with u the next number from <code>us</code>, move to neighbour index floor(u × degree) of the current node's sorted neighbours. Return the walk.",
  [((5, G5, 0, [0.7, 0.9, 0.1, 0.6, 0.3, 0.99]), [0, 2, 3, 2, 1, 0, 2])],
  ("Sorted neighbour lists, one step per number.", "O(m log m + L)", "O(n + m)"),
  ("The same walk on a CSR (indptr/indices) layout, the way graph libraries store it.", "O(m log m + L)", "O(n + m)"),
  viz=((3, [(0, 1), (1, 2)], 0, [0.5, 0.5])))


@B
def random_walk(n, edges, start, us):
    nb = [[] for _ in range(n)]
    for u, v in edges:
        nb[u].append(v)
        nb[v].append(u)
    nb = [sorted(x) for x in nb]
    walk = [start]
    for u in us:
        cur = nb[walk[-1]]
        walk.append(cur[int(u * len(cur))])
    return walk


@O
def random_walk(n, edges, start, us):
    e = np.array(edges)
    src, dst = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    o = np.lexsort((dst, src))
    indices = dst[o]
    indptr = np.concatenate([[0], np.cumsum(np.bincount(src, minlength=n))])
    walk = [start]
    for u in us:
        a, b = indptr[walk[-1]], indptr[walk[-1] + 1]
        walk.append(int(indices[a + int(u * (b - a))]))
    return walk


Q(None, "Walks to Skip-Gram Pairs", "Easy", "Treat walks like sentences",
  "DeepWalk turns each walk into training pairs exactly like word2vec: every node is paired with the nodes within <code>window</code> positions of it. Return the (centre, context) pairs in order.",
  [(([[0, 2, 3, 4], [1, 2, 0]], 2), [(0, 2), (0, 3), (2, 0), (2, 3), (2, 4), (3, 0), (3, 2), (3, 4), (4, 2), (4, 3), (1, 2), (1, 0), (2, 1), (2, 0), (0, 1), (0, 2)])],
  ("Nested loops over positions.", "O(L · w)", "O(L · w)"),
  ("A comprehension over offsets.", "O(L · w)", "O(L · w)"),
  viz=(([[0, 1, 2]], 1)))


@B
def skipgram_pairs(walks, window):
    out = []
    for w in walks:
        for i in range(len(w)):
            for j in range(max(0, i - window), min(len(w), i + window + 1)):
                if j != i:
                    out.append((w[i], w[j]))
    return out


@O
def skipgram_pairs(walks, window):
    return [(w[i], w[j]) for w in walks for i in range(len(w))
            for j in range(max(0, i - window), min(len(w), i + window + 1)) if j != i]


Q(None, "The Graph Laplacian", "Medium", "Spectral view of a graph",
  "The Laplacian is L = D − A. Its number of zero eigenvalues equals the number of connected components, and its eigenvectors underpin spectral clustering and spectral GNNs. Return L and the number of components.",
  [((6, [(0, 1), (1, 2), (3, 4)]), ([[1, -1, 0, 0, 0, 0], [-1, 2, -1, 0, 0, 0], [0, -1, 1, 0, 0, 0], [0, 0, 0, 1, -1, 0], [0, 0, 0, -1, 1, 0], [0, 0, 0, 0, 0, 0]], 3))],
  ("Build L by hand; count components with breadth-first search.", "O(n² + m)", "O(n²)"),
  ("Count near-zero eigenvalues from <code>np.linalg.eigvalsh</code>.", "O(n³)", "O(n²)"),
  viz=((3, [(0, 1)])))


@B
def laplacian(n, edges):
    A = [[0] * n for _ in range(n)]
    for u, v in edges:
        A[u][v] = A[v][u] = 1
    L = [[(sum(A[i]) if i == j else 0) - A[i][j] for j in range(n)] for i in range(n)]
    seen, comps = set(), 0
    for s in range(n):
        if s in seen:
            continue
        comps += 1
        stack = [s]
        seen.add(s)
        while stack:
            u = stack.pop()
            for v in range(n):
                if A[u][v] and v not in seen:
                    seen.add(v)
                    stack.append(v)
    return (L, comps)


@O
def laplacian(n, edges):
    A = np.zeros((n, n), dtype=int)
    for u, v in edges:
        A[u, v] = A[v, u] = 1
    L = np.diag(A.sum(1)) - A
    return (L.tolist(), int((np.abs(np.linalg.eigvalsh(L)) < 1e-9).sum()))


Q(None, "Knowledge-Graph Embeddings (TransE)", "Medium", "Relations as translations",
  "TransE learns vectors so that head + relation ≈ tail. Score each candidate tail as −‖e_head + r − e_tail‖₂ and return the scores (rounded to 4) and the best candidate. Used for completing knowledge graphs and drug–target prediction.",
  [(({"paris": [1.0, 0.0], "france": [1.0, 1.0], "germany": [3.0, 1.0], "berlin": [3.0, 0.0]}, "paris", [0.0, 1.0], ["france", "germany", "berlin"]), ([0.0, -2.0, -2.2361], 'france'))],
  ("Distances in a loop.", "O(c · d)", "O(c)"),
  ("<code>np.linalg.norm</code> over stacked candidates.", "O(c · d)", "O(c · d)"),
  viz=(({"a": [0.0], "b": [1.0]}, "a", [1.0], ["b"])))


@B
def transe(ent, head, rel, cands):
    h = ent[head]
    sc = [-math.sqrt(sum((h[k] + rel[k] - ent[c][k]) ** 2 for k in range(len(h)))) for c in cands]
    return ([round(s, 4) for s in sc], cands[sc.index(max(sc))])


@O
def transe(ent, head, rel, cands):
    T = np.array([ent[c] for c in cands])
    sc = -np.linalg.norm(np.array(ent[head]) + np.array(rel) - T, axis=1)
    return (r4(sc), cands[int(sc.argmax())])


Q(None, "The Weisfeiler–Lehman Test", "Hard", "The limit of message-passing GNNs",
  "WL colour refinement gives every node colour 0, then repeatedly recolours each node by (its colour, the sorted colours of its neighbours), sharing one relabelling table across both graphs. If the colour counts ever differ, the graphs are not isomorphic. Return whether WL tells the two graphs apart within <code>iters</code> rounds, and the round it did (or None). Standard message-passing GNNs are at most this powerful: two triangles and a hexagon look the same to them.",
  [(((6, [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)]), (6, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)]), 3), (False, None)),
   (((4, [(0, 1), (0, 2), (0, 3)]), (4, [(0, 1), (1, 2), (2, 3)]), 3), (True, 1))],
  ("Signatures as tuples and a dictionary of new colours.", "O(t · (n + m) log n)", "O(n + m)"),
  ("The same refinement, comparing histograms with <code>collections.Counter</code>.", "O(t · (n + m) log n)", "O(n + m)"),
  viz=(((2, [(0, 1)]), (2, [(0, 1)]), 1)))


@B
def wl_test(g1, g2, iters):
    def nbrs(g):
        n, es = g
        nb = [[] for _ in range(n)]
        for u, v in es:
            nb[u].append(v)
            nb[v].append(u)
        return nb
    n1, n2 = nbrs(g1), nbrs(g2)
    c1, c2 = [0] * g1[0], [0] * g2[0]
    for it in range(1, iters + 1):
        s1 = [(c1[i], tuple(sorted(c1[j] for j in n1[i]))) for i in range(len(c1))]
        s2 = [(c2[i], tuple(sorted(c2[j] for j in n2[i]))) for i in range(len(c2))]
        table = {s: k for k, s in enumerate(sorted(set(s1) | set(s2)))}
        c1, c2 = [table[s] for s in s1], [table[s] for s in s2]
        if sorted(c1) != sorted(c2):
            return (True, it)
    return (False, None)


@O
def wl_test(g1, g2, iters):
    from collections import Counter
    def adj(g):
        nb = [[] for _ in range(g[0])]
        for u, v in g[1]:
            nb[u].append(v)
            nb[v].append(u)
        return nb
    A1, A2 = adj(g1), adj(g2)
    c1, c2 = [0] * g1[0], [0] * g2[0]
    for it in range(1, iters + 1):
        sig = lambda c, A: [(c[i], tuple(sorted(c[j] for j in A[i]))) for i in range(len(c))]
        s1, s2 = sig(c1, A1), sig(c2, A2)
        table = {s: k for k, s in enumerate(sorted(set(s1) | set(s2)))}
        c1, c2 = [table[s] for s in s1], [table[s] for s in s2]
        if Counter(c1) != Counter(c2):
            return (True, it)
    return (False, None)
