from lib import *
import math
import numpy as np
import pandas as pd

TOPIC(
    id="mixtures-topics", title="Mixtures, Topic Models & Local Explanations", glyph="◐",
    blurb="Soft clustering and text structure: Gaussian mixtures with the EM algorithm, log-likelihood and BIC, soft vs hard assignment, k-means++ seeding; topic models with NMF and LSA, dominant topics, coherence and diversity; LIME local explanations; and fine-tuning a pretrained text encoder — pooling, a classification head, frozen layers and layer-wise learning rates.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">from sklearn.mixture import GaussianMixture
gm = GaussianMixture(n_components=3).fit(X); gm.predict_proba(X); gm.bic(X)

from sklearn.decomposition import NMF, TruncatedSVD, LatentDirichletAllocation
W = NMF(n_components=5).fit_transform(tfidf)         # document × topic
H = model.components_                                 # topic × word

from lime.lime_tabular import LimeTabularExplainer   # local surrogate explanations
from transformers import AutoModelForSequenceClassification   # fine-tune a pretrained encoder</code></pre>
<p>EM alternates an <b>E-step</b> (how much each cluster explains each point) and an <b>M-step</b> (refit each cluster from its weighted points), never decreasing the likelihood.</p>
""")


def r4(x):
    return [round(float(v), 4) for v in x]


def normal_pdf(x, m, s):
    return math.exp(-((x - m) ** 2) / (2 * s * s)) / (s * math.sqrt(2 * math.pi))


# 1 ---------------------------------------------------------------
Q(None, "GMM E-Step: Responsibilities", "Medium", "Soft cluster membership",
  "For a 1-D Gaussian mixture with mixing weights, means and standard deviations, the responsibility of component j for point x is weight_j·N(x; μ_j, σ_j) divided by the sum over components. Return each point's responsibilities, rounded to 4.",
  [(([1.0, 2.0, 4.5, 6.0, 7.5], [0.5, 0.5], [2.0, 6.5], [1.0, 1.0]), [[1.0, 0.0], [1.0, 0.0], [0.2451, 0.7549], [0.0004, 0.9996], [0.0, 1.0]])],
  ("Densities and normalisation in nested loops.", "O(n · k)", "O(n · k)"),
  ("Broadcast the density over a points × components array.", "O(n · k)", "O(n · k)"),
  viz=(([0.0, 3.0], [0.5, 0.5], [0.0, 3.0], [1.0, 1.0])))


@B
def gmm_e_step(xs, weights, means, sds):
    out = []
    for x in xs:
        p = [w * normal_pdf(x, m, s) for w, m, s in zip(weights, means, sds)]
        t = sum(p)
        out.append([round(v / t, 4) for v in p])
    return out


@O
def gmm_e_step(xs, weights, means, sds):
    x = np.array(xs)[:, None]
    m, s, w = np.array(means), np.array(sds), np.array(weights)
    p = w * np.exp(-((x - m) ** 2) / (2 * s ** 2)) / (s * np.sqrt(2 * np.pi))
    return (p / p.sum(1, keepdims=True)).round(4).tolist()


# 2 ---------------------------------------------------------------
Q(None, "GMM M-Step: Refit the Components", "Medium", "Weighted means and variances",
  "Given points and their responsibilities, each component's new weight is its average responsibility, its mean the responsibility-weighted mean, and its variance the weighted variance. Return weights, means and standard deviations, rounded to 4.",
  [(([1.0, 2.0, 4.5, 6.0, 7.5], [[0.99, 0.01], [0.95, 0.05], [0.5, 0.5], [0.05, 0.95], [0.01, 0.99]]), ([0.5, 0.5], [2.206, 6.194], [1.4299, 1.3128]))],
  ("Weighted sums per component in loops.", "O(n · k)", "O(k)"),
  ("Matrix products with the responsibility matrix.", "O(n · k)", "O(n · k)"),
  viz=(([0.0, 2.0], [[1.0, 0.0], [0.0, 1.0]])))


@B
def gmm_m_step(xs, resp):
    k, n = len(resp[0]), len(xs)
    ws, ms, ss = [], [], []
    for j in range(k):
        nk = sum(r[j] for r in resp)
        m = sum(r[j] * x for r, x in zip(resp, xs)) / nk
        v = sum(r[j] * (x - m) ** 2 for r, x in zip(resp, xs)) / nk
        ws.append(round(nk / n, 4))
        ms.append(round(m, 4))
        ss.append(round(math.sqrt(v), 4))
    return (ws, ms, ss)


@O
def gmm_m_step(xs, resp):
    x, R = np.array(xs), np.array(resp)
    nk = R.sum(0)
    m = R.T @ x / nk
    v = (R * (x[:, None] - m) ** 2).sum(0) / nk
    return (r4(nk / len(x)), r4(m), r4(np.sqrt(v)))


# 3 ---------------------------------------------------------------
Q(None, "Mixture Log-Likelihood", "Easy", "How well the mixture explains the data",
  "Return the log-likelihood Σ log Σ_j weight_j·N(x; μ_j, σ_j) of the points under a 1-D mixture, rounded to 4, for each candidate set of parameters. EM never decreases it.",
  [(([1.0, 2.0, 4.5, 6.0, 7.5], [([0.5, 0.5], [2.0, 6.5], [1.0, 1.0]), ([1.0], [4.2], [2.4])]), [-10.9039, -11.5154])],
  ("Loops over points and components.", "O(n · k)", "O(1)"),
  ("Vectorised densities and <code>np.log</code>.", "O(n · k)", "O(n · k)"),
  viz=(([0.0], [([1.0], [0.0], [1.0])])))


@B
def mixture_loglik(xs, candidates):
    out = []
    for w, m, s in candidates:
        ll = 0.0
        for x in xs:
            ll += math.log(sum(wj * normal_pdf(x, mj, sj) for wj, mj, sj in zip(w, m, s)))
        out.append(round(ll, 4))
    return out


@O
def mixture_loglik(xs, candidates):
    x = np.array(xs)[:, None]
    out = []
    for w, m, s in candidates:
        m, s, w = np.array(m), np.array(s), np.array(w)
        p = (w * np.exp(-((x - m) ** 2) / (2 * s ** 2)) / (s * np.sqrt(2 * np.pi))).sum(1)
        out.append(round(float(np.log(p).sum()), 4))
    return out


# 4 ---------------------------------------------------------------
Q(None, "Run EM for a 1-D Mixture", "Hard", "Alternate E and M",
  "Starting from the given weights, means and standard deviations, run <code>iters</code> rounds of EM on 1-D data and return the final weights, means and standard deviations (rounded to 3) and the log-likelihood after each round (rounded to 3) — it should never go down.",
  [(([1.0, 1.5, 2.2, 1.8, 6.0, 6.5, 7.2, 5.8, 6.9, 2.5], [0.5, 0.5], [0.0, 5.0], [1.0, 1.0], 5), ([0.5, 0.5], [1.8, 6.48], [0.525, 0.527], [-17.981, -15.517, -14.699, -14.699, -14.699]))],
  ("Plain loops for each E- and M-step.", "O(iters · n · k)", "O(n · k)"),
  ("Vectorised steps with NumPy arrays.", "O(iters · n · k)", "O(n · k)"),
  viz=(([0.0, 4.0], [0.5, 0.5], [1.0, 3.0], [1.0, 1.0], 1)))


@B
def run_em(xs, weights, means, sds, iters):
    w, m, s = list(weights), list(means), list(sds)
    lls = []
    for _ in range(iters):
        resp = []
        for x in xs:
            p = [wj * normal_pdf(x, mj, sj) for wj, mj, sj in zip(w, m, s)]
            t = sum(p)
            resp.append([v / t for v in p])
        for j in range(len(w)):
            nk = sum(r[j] for r in resp)
            m[j] = sum(r[j] * x for r, x in zip(resp, xs)) / nk
            s[j] = math.sqrt(sum(r[j] * (x - m[j]) ** 2 for r, x in zip(resp, xs)) / nk)
            w[j] = nk / len(xs)
        lls.append(round(sum(math.log(sum(wj * normal_pdf(x, mj, sj) for wj, mj, sj in zip(w, m, s))) for x in xs), 3))
    return ([round(v, 3) for v in w], [round(v, 3) for v in m], [round(v, 3) for v in s], lls)


@O
def run_em(xs, weights, means, sds, iters):
    x = np.array(xs)[:, None]
    w, m, s = np.array(weights, float), np.array(means, float), np.array(sds, float)
    dens = lambda: w * np.exp(-((x - m) ** 2) / (2 * s ** 2)) / (s * np.sqrt(2 * np.pi))
    lls = []
    for _ in range(iters):
        R = dens()
        R /= R.sum(1, keepdims=True)
        nk = R.sum(0)
        m = (R * x).sum(0) / nk
        s = np.sqrt((R * (x - m) ** 2).sum(0) / nk)
        w = nk / len(xs)
        lls.append(round(float(np.log(dens().sum(1)).sum()), 3))
    return ([round(float(v), 3) for v in w], [round(float(v), 3) for v in m], [round(float(v), 3) for v in s], lls)


# 5 ---------------------------------------------------------------
Q(None, "Choose k With BIC", "Easy", "Reward fit, punish parameters",
  "BIC = −2·log-likelihood + p·ln(n), where a 1-D mixture with k components has p = 3k − 1 parameters. Given each k's best log-likelihood, return the BIC values (rounded to 2) and the k with the lowest BIC. AIC (−2·LL + 2p) penalises less and tends to pick more components.",
  [(([1, 2, 3, 4], [-245.3, -201.8, -197.9, -195.6], 120), ([500.17, 427.54, 434.1, 443.86], 2))],
  ("Loop and track the minimum.", "O(k)", "O(k)"),
  ("Vectorised, then <code>argmin</code>.", "O(k)", "O(k)"),
  viz=(([1, 2], [-10.0, -5.0], 20)))


@B
def bic_choice(ks, lls, n):
    bics, best = [], None
    for k, ll in zip(ks, lls):
        b = -2 * ll + (3 * k - 1) * math.log(n)
        bics.append(round(b, 2))
        if best is None or b < best[1]:
            best = (k, b)
    return (bics, best[0])


@O
def bic_choice(ks, lls, n):
    k = np.array(ks)
    b = -2 * np.array(lls) + (3 * k - 1) * np.log(n)
    return ([round(float(v), 2) for v in b], int(k[b.argmin()]))


# 6 ---------------------------------------------------------------
Q(None, "Soft vs Hard Assignment", "Easy", "When is a point unsure?",
  "From each point's responsibilities, return the hard label (argmax), the entropy of its membership in bits (rounded to 3; 0 = certain), and the indices of uncertain points whose largest responsibility is below <code>threshold</code>.",
  [(([[0.98, 0.02], [0.55, 0.45], [0.1, 0.9], [0.45, 0.55], [0.5, 0.5]], 0.6), ([0, 0, 1, 1, 0], [0.141, 0.993, 0.469, 0.993, 1.0], [1, 3, 4]))],
  ("Loops with max and logs.", "O(n · k)", "O(n)"),
  ("Vectorised <code>argmax</code> and entropy.", "O(n · k)", "O(n · k)"),
  viz=(([[0.9, 0.1], [0.5, 0.5]], 0.6)))


@B
def soft_vs_hard(resp, threshold):
    labels, ent, unsure = [], [], []
    for i, r in enumerate(resp):
        j = max(range(len(r)), key=lambda t: r[t])
        labels.append(j)
        ent.append(round(-sum(p * math.log2(p) for p in r if p > 0), 3) + 0.0)
        if r[j] < threshold:
            unsure.append(i)
    return (labels, ent, unsure)


@O
def soft_vs_hard(resp, threshold):
    R = np.array(resp, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        e = -np.nansum(np.where(R > 0, R * np.log2(R), 0), axis=1)
    return (R.argmax(1).tolist(), [round(float(v), 3) + 0.0 for v in e], np.flatnonzero(R.max(1) < threshold).tolist())


# 7 ---------------------------------------------------------------
Q(None, "k-Means++ Seeding", "Medium", "Spread out the starting centres",
  "Pick the first centre as point index floor(r₀·n). Each next centre is drawn with probability proportional to D(x)², the squared distance to the nearest centre so far: use the next random number r, walk the cumulative D² and take the first point where it exceeds r·total. Return the chosen indices for k centres.",
  [(([[0, 0], [1, 0], [0, 1], [10, 10], [11, 10], [10, 11], [5, 5]], 3, [0.1, 0.5, 0.95]), [0, 4, 6])],
  ("Recompute every distance to every centre each round.", "O(k² · n · d)", "O(n)"),
  ("Keep each point's nearest-centre distance and update it with the newest centre only.", "O(k · n · d)", "O(n)"),
  viz=(([[0, 0], [5, 0], [10, 0]], 2, [0.0, 0.9])))


@B
def kmeanspp(points, k, rands):
    n = len(points)
    centres = [int(rands[0] * n)]
    for r in rands[1:k]:
        d2 = []
        for p in points:
            d2.append(min(sum((a - b) ** 2 for a, b in zip(p, points[c])) for c in centres))
        target, acc = r * sum(d2), 0.0
        for i, v in enumerate(d2):
            acc += v
            if acc > target:
                centres.append(i)
                break
    return centres


@O
def kmeanspp(points, k, rands):
    X = np.array(points, dtype=float)
    centres = [int(rands[0] * len(X))]
    d2 = ((X - X[centres[0]]) ** 2).sum(1)
    for r in rands[1:k]:
        i = int(np.searchsorted(np.cumsum(d2), r * d2.sum(), side="right"))
        centres.append(i)
        d2 = np.minimum(d2, ((X - X[i]) ** 2).sum(1))
    return centres


# 8 ---------------------------------------------------------------
Q(None, "One NMF Update", "Medium", "Multiplicative updates keep everything non-negative",
  "Non-negative matrix factorisation approximates V ≈ W·H. Lee–Seung updates: H ← H ∘ (WᵀV) / (WᵀWH), then W ← W ∘ (VHᵀ) / (WHHᵀ). Apply one update and return the new H, W and the reconstruction error ‖V − WH‖_F before and after, rounded to 4.",
  [(([[3.0, 1.0, 0.0], [2.0, 1.0, 0.0], [0.0, 1.0, 3.0], [0.0, 0.0, 2.0]], [[1.0, 0.2], [0.8, 0.3], [0.1, 1.0], [0.2, 0.7]], [[2.0, 0.8, 0.2], [0.1, 0.5, 2.0]]), ([[2.6682, 0.8983, 0.0824], [0.0788, 0.5539, 2.6066]], [[1.0967, 0.0674], [0.7531, 0.0744], [0.0668, 1.1631], [0.0148, 0.7072]], 2.0274, 0.7618))],
  ("Matrix products written as triple loops.", "O(m · n · k)", "O(m · n)"),
  ("NumPy matrix products and element-wise operations.", "O(m · n · k)", "O(m · n)"),
  viz=(([[1.0, 0.0], [0.0, 1.0]], [[1.0, 0.1], [0.1, 1.0]], [[1.0, 0.1], [0.1, 1.0]])))


@B
def nmf_step(V, W, H):
    def mm(A, B):
        return [[sum(A[i][t] * B[t][j] for t in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]

    def T(A):
        return [list(r) for r in zip(*A)]

    def err(W, H):
        P = mm(W, H)
        return math.sqrt(sum((V[i][j] - P[i][j]) ** 2 for i in range(len(V)) for j in range(len(V[0]))))
    before = err(W, H)
    num, den = mm(T(W), V), mm(mm(T(W), W), H)
    H = [[H[i][j] * num[i][j] / den[i][j] for j in range(len(H[0]))] for i in range(len(H))]
    num, den = mm(V, T(H)), mm(W, mm(H, T(H)))
    W = [[W[i][j] * num[i][j] / den[i][j] for j in range(len(W[0]))] for i in range(len(W))]
    return ([[round(v, 4) for v in r] for r in H], [[round(v, 4) for v in r] for r in W], round(before, 4), round(err(W, H), 4))


@O
def nmf_step(V, W, H):
    V, W, H = np.array(V), np.array(W), np.array(H)
    before = np.linalg.norm(V - W @ H)
    H = H * (W.T @ V) / (W.T @ W @ H)
    W = W * (V @ H.T) / (W @ H @ H.T)
    return (H.round(4).tolist(), W.round(4).tolist(), round(float(before), 4), round(float(np.linalg.norm(V - W @ H)), 4))


# 9 ---------------------------------------------------------------
Q(None, "Topics From NMF", "Hard", "Read the topic-word matrix",
  "Factorise a document × word count matrix with NMF (2 topics, starting from the given W and H, 200 multiplicative updates). Return each topic's top 3 words (by H weight) and each document's dominant topic.",
  [((["goal", "match", "team", "stock", "market", "price"], [[3, 2, 4, 0, 0, 0], [2, 3, 2, 0, 1, 0], [0, 0, 0, 3, 4, 2], [0, 1, 0, 2, 3, 4], [4, 3, 3, 1, 0, 0]], [[1.0, 0.5], [0.9, 0.6], [0.4, 1.0], [0.5, 0.9], [1.0, 0.4]], [[1.0, 0.8, 0.9, 0.5, 0.4, 0.3], [0.3, 0.5, 0.4, 1.0, 0.9, 0.8]]), ([['goal', 'team', 'match'], ['market', 'price', 'stock']], [0, 0, 1, 1, 0]))],
  ("Run the updates with Python loops.", "O(iters · m · n · k)", "O(m · n)"),
  ("Vectorised updates, then <code>argsort</code> each topic row.", "O(iters · m · n · k)", "O(m · n)"),
  viz=((["a", "b"], [[1, 0], [0, 1]], [[1.0, 0.1], [0.1, 1.0]], [[1.0, 0.1], [0.1, 1.0]])))


@B
def nmf_topics(vocab, V, W, H):
    m, n, k = len(V), len(V[0]), len(H)
    for _ in range(200):
        WtV = [[sum(W[t][i] * V[t][j] for t in range(m)) for j in range(n)] for i in range(k)]
        WtW = [[sum(W[t][i] * W[t][j] for t in range(m)) for j in range(k)] for i in range(k)]
        WtWH = [[sum(WtW[i][t] * H[t][j] for t in range(k)) for j in range(n)] for i in range(k)]
        H = [[H[i][j] * WtV[i][j] / WtWH[i][j] for j in range(n)] for i in range(k)]
        VHt = [[sum(V[i][t] * H[j][t] for t in range(n)) for j in range(k)] for i in range(m)]
        HHt = [[sum(H[i][t] * H[j][t] for t in range(n)) for j in range(k)] for i in range(k)]
        WHHt = [[sum(W[i][t] * HHt[t][j] for t in range(k)) for j in range(k)] for i in range(m)]
        W = [[W[i][j] * VHt[i][j] / WHHt[i][j] for j in range(k)] for i in range(m)]
    tops = [[vocab[j] for j in sorted(range(n), key=lambda j: -H[i][j])[:3]] for i in range(k)]
    dom = [max(range(k), key=lambda t: W[i][t]) for i in range(m)]
    return (tops, dom)


@O
def nmf_topics(vocab, V, W, H):
    V, W, H = np.array(V, float), np.array(W, float), np.array(H, float)
    for _ in range(200):
        H *= (W.T @ V) / (W.T @ W @ H)
        W *= (V @ H.T) / (W @ H @ H.T)
    return ([[vocab[j] for j in np.argsort(-row, kind="stable")[:3]] for row in H], W.argmax(1).tolist())


# 10 --------------------------------------------------------------
Q(None, "Latent Semantic Analysis", "Medium", "Topics from the top singular vector",
  "LSA applies a truncated SVD to the document × word matrix. Find the largest singular value and its left singular vector (one score per document), with the sign chosen so the largest-magnitude entry is positive. Return both, rounded to 3. Power iteration on AᵀA finds the same direction.",
  [(([[2, 1, 0, 0], [3, 2, 0, 1], [0, 0, 3, 2], [0, 1, 2, 3]],), (5.294, [0.176, 0.422, 0.589, 0.667]))],
  ("Power iteration: repeatedly multiply by AᵀA and normalise.", "O(iters · m · n)", "O(n)"),
  ("<code>np.linalg.svd</code>.", "O(m · n · min(m, n))", "O(m · n)"),
  viz=(([[1, 0], [0, 2]],)))


@B
def lsa_top(A):
    m, n = len(A), len(A[0])
    v = [1.0] * n
    for _ in range(500):
        Av = [sum(A[i][j] * v[j] for j in range(n)) for i in range(m)]
        AtAv = [sum(A[i][j] * Av[i] for i in range(m)) for j in range(n)]
        norm = math.sqrt(sum(x * x for x in AtAv))
        v = [x / norm for x in AtAv]
    Av = [sum(A[i][j] * v[j] for j in range(n)) for i in range(m)]
    s = math.sqrt(sum(x * x for x in Av))
    u = [x / s for x in Av]
    if max(u, key=abs) < 0:
        u = [-x for x in u]
    return (round(s, 3), [round(x, 3) + 0.0 for x in u])


@O
def lsa_top(A):
    U, S, Vt = np.linalg.svd(np.array(A, dtype=float))
    u = U[:, 0]
    if u[np.abs(u).argmax()] < 0:
        u = -u
    return (round(float(S[0]), 3), [round(float(x), 3) + 0.0 for x in u])


# 11 --------------------------------------------------------------
Q(None, "Dominant Topic per Document", "Easy", "Read the document-topic matrix",
  "Given each document's topic proportions, return its dominant topic, the proportion (rounded to 3), and the indices of 'mixed' documents whose top proportion is below 0.5. Normalise rows first if they don't sum to 1.",
  [(([[0.7, 0.2, 0.1], [2.0, 2.0, 6.0], [0.4, 0.35, 0.25], [0.05, 0.9, 0.05]],), ([0, 2, 0, 1], [0.7, 0.6, 0.4, 0.9], [2]))],
  ("Normalise and scan each row.", "O(d · k)", "O(d)"),
  ("Row-normalise with NumPy and take <code>argmax</code>.", "O(d · k)", "O(d · k)"),
  viz=(([[1.0, 3.0]],)))


@B
def dominant_topic(theta):
    tops, props, mixed = [], [], []
    for i, row in enumerate(theta):
        s = sum(row)
        p = [x / s for x in row]
        j = max(range(len(p)), key=lambda t: p[t])
        tops.append(j)
        props.append(round(p[j], 3))
        if p[j] < 0.5:
            mixed.append(i)
    return (tops, props, mixed)


@O
def dominant_topic(theta):
    P = np.array(theta, dtype=float)
    P /= P.sum(1, keepdims=True)
    return (P.argmax(1).tolist(), [round(float(v), 3) for v in P.max(1)], np.flatnonzero(P.max(1) < 0.5).tolist())


# 12 --------------------------------------------------------------
Q(None, "Topic Coherence (UMass)", "Medium", "Do the top words appear together?",
  "For a topic's top words w₁…w_k (in rank order), UMass coherence = Σ over pairs i &gt; j of log((D(wᵢ, wⱼ) + 1) / D(wⱼ)), where D counts documents containing the word(s). Higher (closer to 0) means more coherent. Return each topic's coherence, rounded to 3.",
  [(([["goal", "team", "match"], ["goal", "price", "rain"]], [["goal", "team", "match", "fans"], ["team", "match", "coach"], ["goal", "team"], ["price", "market"], ["rain", "weather"], ["goal", "match"]]), [0.0, -2.197])],
  ("Count co-occurrences by scanning documents for each pair.", "O(k² · D · L)", "O(1)"),
  ("Convert documents to sets once, then count with set lookups.", "O(k² · D)", "O(D · L)"),
  viz=(([["a", "b"]], [["a", "b"], ["a"]])))


@B
def umass(topics, docs):
    out = []
    for words in topics:
        score = 0.0
        for i in range(1, len(words)):
            for j in range(i):
                both = sum(1 for d in docs if words[i] in d and words[j] in d)
                dj = sum(1 for d in docs if words[j] in d)
                score += math.log((both + 1) / dj)
        out.append(round(score, 3))
    return out


@O
def umass(topics, docs):
    sets = [set(d) for d in docs]
    D = lambda *ws: sum(all(w in s for w in ws) for s in sets)
    return [round(sum(math.log((D(t[i], t[j]) + 1) / D(t[j])) for i in range(1, len(t)) for j in range(i)), 3) for t in topics]


# 13 --------------------------------------------------------------
Q(None, "Topic Diversity", "Easy", "Are the topics actually different?",
  "Topic diversity is the share of unique words among all topics' top-k words (1.0 = no overlap). Return it (rounded to 3) and the words shared by more than one topic, sorted.",
  [(([["game", "team", "score", "win"], ["market", "stock", "price", "win"], ["team", "coach", "season", "game"]],), (0.75, ['game', 'team', 'win']))],
  ("Count each word with a dictionary.", "O(T · k)", "O(T · k)"),
  ("<code>collections.Counter</code> over the flattened lists.", "O(T · k)", "O(T · k)"),
  viz=(([["a", "b"], ["b", "c"]],)))


@B
def topic_diversity(topics):
    counts = {}
    for t in topics:
        for w in t:
            counts[w] = counts.get(w, 0) + 1
    total = sum(len(t) for t in topics)
    return (round(len(counts) / total, 3), sorted(w for w, c in counts.items() if c > 1))


@O
def topic_diversity(topics):
    from collections import Counter
    c = Counter(w for t in topics for w in t)
    return (round(len(c) / sum(c.values()), 3), sorted(w for w, n in c.items() if n > 1))


# 14 --------------------------------------------------------------
Q(None, "LIME: Weight the Perturbations", "Easy", "Closer samples matter more",
  "LIME explains one prediction by sampling perturbed versions of the input. Each sample is weighted by an exponential kernel of its distance to the original: w = exp(−d² / width²). Return the weights rounded to 4 for each kernel width.",
  [(([0.0, 0.5, 1.0, 2.0, 3.0], [0.75, 2.0]), [[1.0, 0.6412, 0.169, 0.0008, 0.0], [1.0, 0.9394, 0.7788, 0.3679, 0.1054]])],
  ("Nested loops over widths and distances.", "O(w · n)", "O(w · n)"),
  ("<code>np.exp</code> with an outer product.", "O(w · n)", "O(w · n)"),
  viz=(([0.0, 1.0], [1.0])))


@B
def lime_weights(distances, widths):
    return [[round(math.exp(-d * d / (w * w)), 4) for d in distances] for w in widths]


@O
def lime_weights(distances, widths):
    d, w = np.array(distances), np.array(widths)
    return np.exp(-np.outer(1 / w ** 2, d ** 2)).round(4).tolist()


# 15 --------------------------------------------------------------
Q(None, "LIME: Fit the Local Surrogate", "Medium", "Weighted linear regression",
  "Each perturbed sample says which features were kept (1) or removed (0), the black-box prediction, and its kernel weight. Fit a weighted linear model prediction ≈ b + Σ cᵢ·featureᵢ by weighted least squares; the coefficients are the explanation. Return the intercept and coefficients, rounded to 3.",
  [(([[1, 1, 1], [1, 0, 1], [0, 1, 1], [1, 1, 0], [0, 0, 1], [1, 0, 0], [0, 1, 0], [0, 0, 0]], [0.82, 0.55, 0.70, 0.78, 0.40, 0.50, 0.66, 0.35], [1.0, 0.6, 0.6, 0.6, 0.3, 0.3, 0.3, 0.1]), (0.369, [0.13, 0.283, 0.043]))],
  ("Build XᵀWX and XᵀWy by hand and solve with Gaussian elimination.", "O(n · d² + d³)", "O(d²)"),
  ("Scale rows by √w and use <code>np.linalg.lstsq</code>.", "O(n · d²)", "O(n · d)"),
  viz=(([[1], [0]], [1.0, 0.0], [1.0, 1.0])))


@B
def lime_surrogate(masks, preds, weights):
    rows = [[1.0] + list(m) for m in masks]
    d = len(rows[0])
    A = [[sum(w * r[i] * r[j] for r, w in zip(rows, weights)) for j in range(d)] for i in range(d)]
    v = [sum(w * r[i] * y for r, w, y in zip(rows, weights, preds)) for i in range(d)]
    for i in range(d):
        p = max(range(i, d), key=lambda k: abs(A[k][i]))
        A[i], A[p], v[i], v[p] = A[p], A[i], v[p], v[i]
        for k in range(i + 1, d):
            f = A[k][i] / A[i][i]
            A[k] = [a - f * b for a, b in zip(A[k], A[i])]
            v[k] -= f * v[i]
    x = [0.0] * d
    for i in range(d - 1, -1, -1):
        x[i] = (v[i] - sum(A[i][j] * x[j] for j in range(i + 1, d))) / A[i][i]
    return (round(x[0], 3), [round(c, 3) for c in x[1:]])


@O
def lime_surrogate(masks, preds, weights):
    X = np.column_stack([np.ones(len(masks)), np.array(masks, dtype=float)])
    sw = np.sqrt(np.array(weights))
    coef = np.linalg.lstsq(X * sw[:, None], np.array(preds) * sw, rcond=None)[0]
    return (round(float(coef[0]), 3), [round(float(c), 3) for c in coef[1:]])


# 16 --------------------------------------------------------------
Q(None, "LIME: Explain in Words", "Easy", "Top features and their direction",
  "Turn surrogate coefficients into an explanation: return the top k features by absolute coefficient as (name, 'raises' or 'lowers', coefficient), largest first (ties: name).",
  [((["income", "age", "late_payments", "tenure", "loan_amount"], [0.21, -0.03, -0.35, 0.08, -0.12], 3), [('late_payments', 'lowers', -0.35), ('income', 'raises', 0.21), ('loan_amount', 'lowers', -0.12)])],
  ("Selection by repeated maximum.", "O(k · d)", "O(d)"),
  ("Sort once by (−|c|, name).", "O(d log d)", "O(d)"),
  viz=((["a", "b"], [0.5, -1.0], 1)))


@B
def lime_words(names, coefs, k):
    left = list(range(len(names)))
    out = []
    for _ in range(k):
        i = min(left, key=lambda j: (-abs(coefs[j]), names[j]))
        left.remove(i)
        out.append((names[i], "raises" if coefs[i] > 0 else "lowers", coefs[i]))
    return out


@O
def lime_words(names, coefs, k):
    order = sorted(zip(names, coefs), key=lambda nc: (-abs(nc[1]), nc[0]))[:k]
    return [(n, "raises" if c > 0 else "lowers", c) for n, c in order]


# 17 --------------------------------------------------------------
Q(None, "A Classification Head on an Encoder", "Easy", "Fine-tuning BERT-style models",
  "Fine-tuning a pretrained encoder for classification adds a linear head on the [CLS] (first-token) vector: logits = W·h + b, probabilities = softmax(logits). Return the probabilities (rounded to 4) and the predicted label.",
  [(([0.2, -1.0, 0.5, 0.8], [[0.5, -0.2, 0.1, 0.3], [-0.4, 0.6, 0.2, -0.1], [0.1, 0.1, -0.5, 0.9]], [0.0, 0.1, -0.2], ["negative", "neutral", "positive"]), ([0.5033, 0.1594, 0.3374], 'negative'))],
  ("Dot products and a stable softmax by hand.", "O(c · d)", "O(c)"),
  ("<code>W @ h + b</code> and a vectorised softmax.", "O(c · d)", "O(c)"),
  viz=(([1.0, 0.0], [[1.0, 0.0], [0.0, 1.0]], [0.0, 0.0], ["a", "b"])))


@B
def classifier_head(h, W, b, labels):
    logits = [sum(wi * hi for wi, hi in zip(row, h)) + bi for row, bi in zip(W, b)]
    m = max(logits)
    e = [math.exp(z - m) for z in logits]
    p = [v / sum(e) for v in e]
    return ([round(v, 4) for v in p], labels[p.index(max(p))])


@O
def classifier_head(h, W, b, labels):
    z = np.array(W) @ np.array(h) + np.array(b)
    p = np.exp(z - z.max())
    p /= p.sum()
    return (r4(p), labels[int(p.argmax())])


# 18 --------------------------------------------------------------
Q(None, "Mean Pooling With an Attention Mask", "Medium", "Ignore the padding",
  "Batches pad short sentences, and the attention mask marks real tokens with 1. Sentence-embedding models average only real token vectors. Return the masked mean (rounded to 3) and the naive mean over all positions (rounded to 3) for one sentence — padding drags the naive one towards zero.",
  [(([[1.0, 2.0], [3.0, 0.0], [2.0, 4.0], [0.0, 0.0], [0.0, 0.0]], [1, 1, 1, 0, 0]), ([2.0, 2.0], [1.2, 1.2]))],
  ("Sum the masked rows in a loop.", "O(L · d)", "O(d)"),
  ("<code>(E * mask[:, None]).sum(0) / mask.sum()</code>.", "O(L · d)", "O(L · d)"),
  viz=(([[2.0], [0.0]], [1, 0])))


@B
def masked_mean(emb, mask):
    d = len(emb[0])
    s, n = [0.0] * d, 0
    for row, m in zip(emb, mask):
        if m:
            s = [a + b for a, b in zip(s, row)]
            n += 1
    naive = [sum(r[j] for r in emb) / len(emb) for j in range(d)]
    return ([round(v / n, 3) for v in s], [round(v, 3) for v in naive])


@O
def masked_mean(emb, mask):
    E, m = np.array(emb), np.array(mask, dtype=float)
    return ([round(float(v), 3) for v in (E * m[:, None]).sum(0) / m.sum()], [round(float(v), 3) for v in E.mean(0)])


# 19 --------------------------------------------------------------
Q(None, "Freeze Layers, Count Trainable Parameters", "Easy", "Cheaper fine-tuning",
  "A model is a list of (layer name, parameter count). Freezing the first <code>frozen</code> layers keeps their weights fixed. Return the trainable parameters, the total, and the trainable share (%, rounded to 2), for each choice of frozen.",
  [(([("embeddings", 23440896), ("layer_1-4", 28351488), ("layer_5-8", 28351488), ("layer_9-12", 28351488), ("pooler", 590592), ("classifier", 2307)], [0, 4, 5]), [(109088259, 109088259, 100.0), (592899, 109088259, 0.54), (2307, 109088259, 0.0)])],
  ("Sum in a loop for each choice.", "O(c · L)", "O(1)"),
  ("Prefix sums: trainable = total − prefix[frozen].", "O(L + c)", "O(L)"),
  viz=(([("a", 10), ("b", 5)], [1])))


@B
def trainable_params(layers, choices):
    total = sum(p for _, p in layers)
    out = []
    for f in choices:
        t = sum(p for _, p in layers[f:])
        out.append((t, total, round(t / total * 100, 2)))
    return out


@O
def trainable_params(layers, choices):
    prefix = np.concatenate([[0], np.cumsum([p for _, p in layers])])
    total = int(prefix[-1])
    return [(total - int(prefix[f]), total, round((total - int(prefix[f])) / total * 100, 2)) for f in choices]


# 20 --------------------------------------------------------------
Q(None, "Layer-Wise Learning-Rate Decay", "Easy", "Change the top layers more",
  "When fine-tuning, lower layers hold general language knowledge, so they get smaller learning rates: the top layer (and the new head) uses base_lr, and each layer below is multiplied by <code>decay</code>. Return the learning rate for layers 1..L (bottom to top), formatted with 3 significant digits ('1.23e-05').",
  [((2e-5, 0.8, 6), ['6.55e-06', '8.19e-06', '1.02e-05', '1.28e-05', '1.60e-05', '2.00e-05']), ((1e-4, 0.5, 4), ['1.25e-05', '2.50e-05', '5.00e-05', '1.00e-04'])],
  ("Multiply down from the top in a loop.", "O(L)", "O(L)"),
  ("Powers in one expression: base · decay^(L − i).", "O(L)", "O(L)"),
  viz=((1e-3, 0.5, 2)))


@B
def layer_lrs(base, decay, L):
    lrs, lr = [], base
    for _ in range(L):
        lrs.append(lr)
        lr *= decay
    return [f"{v:.2e}" for v in reversed(lrs)]


@O
def layer_lrs(base, decay, L):
    return [f"{base * decay ** (L - i):.2e}" for i in range(1, L + 1)]
