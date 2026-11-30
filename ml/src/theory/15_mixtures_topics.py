from lib import *

THEORY("Which method when?", """
<table>
<tr><th>Need</th><th>Use</th></tr>
<tr><td>Round, similar-size clusters, fast</td><td>k-means (k-means++ init)</td></tr>
<tr><td>Overlapping or elongated clusters, membership probabilities</td><td>Gaussian mixture (full covariance)</td></tr>
<tr><td>Arbitrary shapes and noise</td><td>DBSCAN / HDBSCAN</td></tr>
<tr><td>Readable topics from short texts quickly</td><td>NMF on TF-IDF, or BERTopic</td></tr>
<tr><td>Probabilistic topic proportions</td><td>LDA</td></tr>
<tr><td>Explain one prediction of any model</td><td>LIME or SHAP</td></tr>
<tr><td>Text classification with labels</td><td>fine-tune a pretrained encoder</td></tr>
</table>
""")

FAQ("k-means vs Gaussian mixtures?", "<p>k-means is a special case: hard assignments, equal spherical clusters. A GMM gives soft assignments and can model different sizes, shapes and orientations, at more cost and with more risk of overfitting.</p>")
FAQ("Explain the EM algorithm.", "<p>For models with hidden variables: the E-step computes the expected hidden assignments given current parameters; the M-step maximises the likelihood given those expectations. Repeat until the log-likelihood stops improving; it never decreases but can reach a local optimum.</p>")
FAQ("How do you choose the number of mixture components or topics?", "<p>BIC/AIC for mixtures; for topics, coherence and diversity across k, plus human reading. Prefer the smallest k that captures the structure you need.</p>")
FAQ("LDA vs NMF?", "<p>LDA is a generative probabilistic model with Dirichlet priors, giving proper topic proportions; NMF is a matrix factorisation with non-negativity, usually faster and often more readable on TF-IDF. Both need preprocessing and a chosen number of topics.</p>")
FAQ("LIME vs SHAP?", "<p>Both explain individual predictions. LIME fits a local weighted linear surrogate on perturbations; SHAP computes Shapley values with consistency guarantees. LIME is simpler; SHAP is more stable and principled but can be slower.</p>")
FAQ("Why use a small learning rate when fine-tuning BERT?", "<p>The pretrained weights already encode useful language knowledge; large updates destroy it (catastrophic forgetting). Small rates, warm-up, few epochs and sometimes frozen or decayed lower layers keep it.</p>")
