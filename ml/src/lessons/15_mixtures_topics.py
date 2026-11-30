from lib import *
import math
import numpy as np
import matplotlib.pyplot as plt

LESSON("Basics", "From hard clusters to soft ones", """
<p>k-means gives each point exactly one cluster. A <b>Gaussian mixture model</b> says the data came from k Gaussian "bumps" with their own weight, mean and spread, and gives each point a <b>probability</b> of belonging to each — useful when clusters overlap or differ in size and shape.</p>
<p>Good seeding matters for both. <b>k-means++</b> picks each new starting centre with probability proportional to its squared distance from the centres already chosen, so starts are spread out; scikit-learn uses it by default.</p>
""", practice=["GMM E-Step: Responsibilities", "Soft vs Hard Assignment", "k-Means++ Seeding"])


@LD
def mixture_picture():
    xs = np.linspace(-2, 11, 400)
    pdf = lambda m, s: np.exp(-((xs - m) ** 2) / (2 * s * s)) / (s * np.sqrt(2 * np.pi))
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(xs, 0.5 * pdf(1.8, 0.53), label="component 1")
    ax.plot(xs, 0.5 * pdf(6.48, 0.53), label="component 2")
    ax.plot(xs, 0.5 * pdf(1.8, 0.53) + 0.5 * pdf(6.48, 0.53), "k--", label="mixture")
    ax.legend(fontsize=8); ax.set_title("A two-component Gaussian mixture")
    fig.tight_layout()


LESSON("Core", "The EM algorithm", """
<p>Fitting a mixture is a chicken-and-egg problem: if we knew which component made each point we could fit each Gaussian, and if we knew the Gaussians we could assign points. <b>Expectation–Maximisation</b> alternates:</p>
<ol>
<li><b>E-step</b>: compute responsibilities — the probability each component generated each point.</li>
<li><b>M-step</b>: refit each component's weight, mean and variance using those responsibilities as weights.</li>
</ol>
<p>The log-likelihood never decreases, but EM finds a local optimum, so use several starts. Choose the number of components with <b>BIC</b> (or AIC), which trades fit against parameter count.</p>
""", practice=["GMM M-Step: Refit the Components", "Mixture Log-Likelihood", "Run EM for a 1-D Mixture", "Choose k With BIC"])


LESSON("Core", "Topic models", """
<p>A <b>topic model</b> explains a collection of documents as mixtures of topics, each topic a weighting of words. Three common methods:</p>
<table>
<tr><th>Method</th><th>Idea</th><th>Notes</th></tr>
<tr><td>LSA</td><td>truncated SVD of the document × word matrix</td><td>fast; components can be negative and hard to read</td></tr>
<tr><td>NMF</td><td>V ≈ W·H with everything ≥ 0</td><td>parts-based, readable topics; works well on TF-IDF</td></tr>
<tr><td>LDA</td><td>a probabilistic model: documents draw topics, topics draw words (Dirichlet priors)</td><td>the classic; fitted by variational inference or Gibbs sampling</td></tr>
</table>
<p>Judge topics with <b>coherence</b> (do the top words co-occur?) and <b>diversity</b> (are topics distinct?), then read them. Today, embedding-based approaches such as BERTopic (embed, reduce with UMAP, cluster with HDBSCAN, describe with c-TF-IDF) are a strong alternative.</p>
<pre><code class="py">from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import NMF
X = TfidfVectorizer(stop_words="english", max_df=0.9, min_df=2).fit_transform(texts)
nmf = NMF(n_components=10, init="nndsvd").fit(X)
</code></pre>
""", practice=["One NMF Update", "Topics From NMF", "Latent Semantic Analysis", "Dominant Topic per Document", "Topic Coherence (UMass)", "Topic Diversity"])


LESSON("Advanced", "LIME: explaining one prediction", """
<p><b>LIME</b> (Local Interpretable Model-agnostic Explanations) explains a single prediction of any black box: perturb the input (switch features or words off), get the model's predictions, weight samples by closeness to the original, and fit a small weighted linear model. Its coefficients say which features pushed this prediction up or down.</p>
<p>Compared with SHAP (Explainability topic), LIME is fast and intuitive but can change with the kernel width and random samples; SHAP has stronger theoretical guarantees. Always sanity-check explanations, and never present them as causal.</p>
""", practice=["LIME: Weight the Perturbations", "LIME: Fit the Local Surrogate", "LIME: Explain in Words"])


LESSON("Advanced", "Fine-tuning a pretrained text encoder", """
<p>For text classification, start from a pretrained encoder (BERT, RoBERTa, DeBERTa) and add a small classification head on the [CLS] vector or on <b>mean-pooled</b> token vectors (ignoring padding via the attention mask). Train with a small learning rate (2e-5 to 5e-5) for a few epochs.</p>
<ul>
<li><b>Freeze</b> lower layers to save compute and avoid forgetting with little data.</li>
<li><b>Layer-wise learning-rate decay</b> gives lower layers smaller updates.</li>
<li>With very little labelled data, try zero-shot LLM prompts or SetFit first; with lots, full fine-tuning; for big models, LoRA (AI Engineering topic).</li>
</ul>
<pre><code class="py">from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer, TrainingArguments
tok = AutoTokenizer.from_pretrained("distilbert-base-uncased")
model = AutoModelForSequenceClassification.from_pretrained("distilbert-base-uncased", num_labels=3)
ds = ds.map(lambda b: tok(b["text"], truncation=True, max_length=256), batched=True)
Trainer(model=model, args=TrainingArguments("out", learning_rate=2e-5, num_train_epochs=3),
        train_dataset=ds["train"], eval_dataset=ds["test"], tokenizer=tok).train()
</code></pre>
""", practice=["A Classification Head on an Encoder", "Mean Pooling With an Attention Mask", "Freeze Layers, Count Trainable Parameters", "Layer-Wise Learning-Rate Decay"])
