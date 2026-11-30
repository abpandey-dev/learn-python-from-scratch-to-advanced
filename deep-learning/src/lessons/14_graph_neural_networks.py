from lib import *
import numpy as np
import matplotlib.pyplot as plt

LESSON("Basics", "Data that is a graph", """
<p>Many datasets are <b>networks</b>: people who follow each other, accounts that send money, atoms bonded in a molecule, products bought together, roads, papers citing papers. Treating each row on its own throws the connections away. <b>Graph neural networks</b> learn from both node features and the structure.</p>
<table>
<tr><th>Task</th><th>Example</th></tr>
<tr><td>Node classification</td><td>is this account a fraudster? which topic is this paper?</td></tr>
<tr><td>Link prediction</td><td>people you may know, product recommendations, drug–target interactions</td></tr>
<tr><td>Graph classification / regression</td><td>is this molecule toxic? its solubility?</td></tr>
</table>
<p>Graphs are stored as an <b>adjacency matrix</b> (dense, n²), an <b>edge list</b>, or PyG's <b>edge_index</b>: a 2 × E array of directed (source, target) pairs, sparse and GPU-friendly.</p>
<pre><code class="py">import torch
from torch_geometric.data import Data
data = Data(x=torch.randn(5, 16), edge_index=torch.tensor([[0, 1, 1, 2], [1, 0, 2, 1]]), y=torch.tensor([0, 1, 0, 1, 1]))
</code></pre>
""", practice=["Adjacency Matrix and Degrees", "Build edge_index With Self-Loops", "k-Hop Neighbourhoods"])


LESSON("Core", "Message passing: GCN, GraphSAGE and GAT", """
<p>Every GNN layer does the same three things for each node: build <b>messages</b> from its neighbours, <b>aggregate</b> them (sum, mean or max — order must not matter), and <b>update</b> the node's vector. After k layers a node has seen its k-hop neighbourhood.</p>
<ul>
<li><b>GCN</b> averages neighbours with symmetric degree normalisation, including the node itself.</li>
<li><b>GraphSAGE</b> keeps the node's own vector separate from the neighbour mean and can sample neighbours, so it scales to huge graphs and to unseen nodes (<b>inductive</b>).</li>
<li><b>GAT</b> learns attention weights, so important neighbours count more.</li>
<li><b>GIN</b> uses sum aggregation, which can count neighbours; it matches the Weisfeiler–Lehman test in power.</li>
</ul>
<pre><code class="py">import torch.nn.functional as F
from torch_geometric.nn import GCNConv
class GCN(torch.nn.Module):
    def __init__(self, d_in, d_hid, n_cls):
        super().__init__()
        self.c1, self.c2 = GCNConv(d_in, d_hid), GCNConv(d_hid, n_cls)
    def forward(self, x, edge_index):
        return self.c2(F.relu(self.c1(x, edge_index)), edge_index)
</code></pre>
""", practice=["GCN Normalised Adjacency", "One GCN Layer", "GraphSAGE Mean Aggregation", "Sum, Mean or Max Aggregation?", "Graph Attention Weights"])


LESSON("Core", "Depth, pooling and batching", """
<ul>
<li><b>Over-smoothing</b>: each layer averages neighbours, so after many layers every node's vector converges. Most GNNs use 2–3 layers; residual connections, jumping knowledge and normalisation help go deeper.</li>
<li><b>Over-squashing</b>: information from an exponentially growing neighbourhood is squeezed into one vector; graph transformers and rewiring address it.</li>
<li>For graph-level tasks a <b>readout</b> (sum, mean or max pooling) turns node vectors into one graph vector.</li>
<li><b>Mini-batching</b> stacks small graphs into one big disconnected graph with a batch vector; huge single graphs use <b>neighbour sampling</b> (GraphSAGE, PyG's <code>NeighborLoader</code>).</li>
</ul>
""", practice=["Watch Over-Smoothing Happen", "Readout: From Nodes to a Graph", "Mini-Batch Several Graphs"])


@LD
def smoothing_picture():
    n, edges = 5, [(0, 1), (0, 2), (1, 2), (2, 3), (3, 4)]
    A = np.eye(n)
    for u, v in edges:
        A[u, v] = A[v, u] = 1
    d = A.sum(1)
    An = A / np.sqrt(np.outer(d, d))
    x = np.array([1.0, 0.0, 0.0, 0.0, -1.0])
    rows = [x]
    for _ in range(8):
        x = An @ x
        rows.append(x)
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(np.array(rows), "o-")
    ax.set_xlabel("layers of propagation"); ax.set_ylabel("node feature")
    ax.set_title("Over-smoothing: node features drift together")
    fig.tight_layout()


LESSON("Advanced", "Link prediction and graph embeddings", """
<p>Before GNNs, <b>DeepWalk</b> and <b>node2vec</b> learned node embeddings by running random walks and training word2vec on them. GNN link predictors encode nodes, then score pairs with a dot product (or an MLP), training on true edges against sampled <b>negative</b> edges.</p>
<ul>
<li>Evaluate with ranking metrics: <b>Hits@K</b> and <b>MRR</b>, and split edges by time when the graph grows, to avoid leakage.</li>
<li><b>Knowledge graphs</b> have typed edges (head, relation, tail). TransE, RotatE and ComplEx embed them to fill in missing facts.</li>
<li>Classic baselines still win often: <b>PageRank</b> for importance and <b>label propagation</b> for spreading known labels.</li>
</ul>
<pre><code class="py">from torch_geometric.transforms import RandomLinkSplit
train, val, test = RandomLinkSplit(num_val=0.1, num_test=0.1, add_negative_train_samples=True)(data)
</code></pre>
""", practice=["Score Candidate Links", "Hits@K and MRR", "A Random Walk", "Walks to Skip-Gram Pairs", "Knowledge-Graph Embeddings (TransE)", "PageRank", "Label Propagation"])


LESSON("Advanced", "Theory: spectra and expressive power", """
<ul>
<li>The <b>Laplacian</b> L = D − A connects graphs to signal processing: its eigenvectors are the graph's "frequencies", and GCN is a cheap first-order spectral filter. The number of zero eigenvalues is the number of connected components.</li>
<li>The <b>Weisfeiler–Lehman</b> test bounds what message-passing GNNs can distinguish: graphs that WL can't tell apart (two triangles vs a hexagon) get the same embedding. More expressive models add node IDs, positional encodings (Laplacian eigenvectors, random walks) or higher-order structures.</li>
</ul>
""", practice=["The Graph Laplacian", "The Weisfeiler–Lehman Test"])
