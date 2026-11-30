from lib import *

THEORY("Which graph method when?", """
<table>
<tr><th>Situation</th><th>Good choice</th></tr>
<tr><td>Few labels, need a quick baseline</td><td>label propagation, PageRank features, or node2vec + logistic regression</td></tr>
<tr><td>Node classification on a mid-sized graph</td><td>GCN or GAT, 2–3 layers</td></tr>
<tr><td>Huge or growing graph, unseen nodes</td><td>GraphSAGE with neighbour sampling</td></tr>
<tr><td>Molecules and other small graphs</td><td>GIN or message-passing networks with edge features, sum readout</td></tr>
<tr><td>Recommendations</td><td>LightGCN / PinSAGE on the user–item graph, ranked by Hits@K</td></tr>
<tr><td>Knowledge-graph completion</td><td>TransE, RotatE, ComplEx, or R-GCN</td></tr>
</table>
""")

FAQ("Why not just use an MLP on node features?", "<p>An MLP treats nodes as independent. In graphs, neighbours carry signal (fraudsters transact with fraudsters; papers cite related papers). GNNs combine a node's features with its neighbourhood's.</p>")
FAQ("What's the difference between transductive and inductive learning on graphs?", "<p>Transductive models (classic GCN) learn embeddings for a fixed set of nodes. Inductive models (GraphSAGE) learn a function of a node's neighbourhood, so they work on new nodes and new graphs without retraining.</p>")
FAQ("Why do GNNs usually have only 2–3 layers?", "<p>Over-smoothing: repeated averaging makes node vectors nearly identical. Deeper models also suffer over-squashing. Residual connections and normalisation help, but shallow models are the norm.</p>")
FAQ("How do you split data for link prediction?", "<p>Hide a set of edges for validation and testing, remove them from the message-passing graph, sample negative edges, and if the graph grows over time, split by time to avoid predicting the past from the future.</p>")
FAQ("How do GNNs scale to billions of edges?", "<p>Neighbour sampling (GraphSAGE), cluster-based batching (Cluster-GCN), precomputed propagation (SIGN), and distributed graph stores. PinSAGE served recommendations on Pinterest's graph this way.</p>")
FAQ("What limits a GNN's expressive power?", "<p>Message-passing GNNs are at most as powerful as the 1-WL test, so they can't distinguish some non-isomorphic graphs or count cycles. Positional encodings, subgraph methods and graph transformers go further.</p>")
