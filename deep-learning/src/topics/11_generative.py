from lib import *
import math
import numpy as np

TOPIC(
    id="generative", title="Generative Models: Autoencoders, VAEs, GANs & Diffusion", glyph="✨",
    blurb="How models create new images, audio and data: autoencoders and reconstruction error, transposed convolutions, the VAE's reparameterisation trick, KL term and latent interpolation, GAN losses, vanishing gradients, mode collapse and the optimal discriminator, and diffusion — noise schedules, the forward jump, predicting noise, DDPM and DDIM steps, classifier-free guidance — plus FID and why Stable Diffusion works in a latent space.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">autoencoder:  x → encoder → z → decoder → x̂,   loss = ‖x − x̂‖²
VAE:          z = μ + σ·ε  (ε ~ N(0, I)),     loss = reconstruction + β·KL(q(z|x) ‖ N(0, I))
GAN:          D learns real vs fake;  G learns to fool D  (loss_G = −log D(G(z)))
diffusion:    x_t = √ᾱ_t·x₀ + √(1−ᾱ_t)·ε,    the network learns to predict ε;  sampling reverses the steps
guidance:     ε̂ = ε_uncond + w·(ε_cond − ε_uncond)</code></pre>
<p>PyTorch / libraries: <code>nn.ConvTranspose2d</code>, <code>diffusers.StableDiffusionPipeline</code>, <code>diffusers.DDIMScheduler</code>, <code>torchmetrics.image.fid.FrechetInceptionDistance</code>.</p>
""")


def r4(x):
    return [round(float(v), 4) for v in x]


Q(None, "Encode, Decode, Measure the Error", "Easy", "A linear autoencoder",
  "An autoencoder squeezes data through a small code. With encoder weights <code>W</code> (k × d, orthonormal rows), the code is z = W·x and the reconstruction is x̂ = Wᵀ·z. Return the codes, reconstructions and the mean squared reconstruction error over all values (each rounded to 4).",
  [(([[2.0, 1.9, 0.1], [1.0, 1.1, -0.1], [3.0, 2.8, 0.3]], [[0.7071, 0.7071, 0.0]]), ([[2.7577], [1.4849], [4.1012]], [[1.95, 1.95, 0.0], [1.05, 1.05, 0.0], [2.8999, 2.8999, 0.0]], 0.0156))],
  ("Dot products in loops.", "O(n · k · d)", "O(n · d)"),
  ("Matrix products: <code>Z = X @ W.T</code>, <code>X_hat = Z @ W</code>.", "O(n · k · d)", "O(n · d)"),
  viz=(([[1.0, 1.0]], [[0.7071, 0.7071]])))


@B
def autoencode(X, W):
    codes, recon, err, count = [], [], 0.0, 0
    for x in X:
        z = [sum(w * v for w, v in zip(row, x)) for row in W]
        xh = [sum(W[k][j] * z[k] for k in range(len(W))) for j in range(len(x))]
        codes.append([round(v, 4) for v in z])
        recon.append([round(v, 4) for v in xh])
        err += sum((a - b) ** 2 for a, b in zip(x, xh))
        count += len(x)
    return (codes, recon, round(err / count, 4))


@O
def autoencode(X, W):
    X, W = np.array(X), np.array(W)
    Z = X @ W.T
    Xh = Z @ W
    return (Z.round(4).tolist(), Xh.round(4).tolist(), round(float(((X - Xh) ** 2).mean()), 4))


Q(None, "Reconstruction Error as an Anomaly Score", "Easy", "Normal data reconstructs well",
  "Train an autoencoder on normal data only, and anything it reconstructs badly is suspicious. Using the same linear autoencoder, return each row's mean squared reconstruction error (rounded to 4) and the indexes above <code>threshold</code>.",
  [(([[2.0, 2.1, 0.0], [1.0, 0.9, 0.1], [2.0, -2.0, 0.0], [0.5, 0.5, 3.0], [3.0, 3.1, -0.1]], [[0.7071, 0.7071, 0.0]], 0.5), ([0.0017, 0.005, 2.6667, 3.0, 0.005], [2, 3]))],
  ("Reconstruct each row and average its squared errors.", "O(n · k · d)", "O(n)"),
  ("Vectorised reconstruction and <code>mean(axis=1)</code>.", "O(n · k · d)", "O(n · d)"),
  viz=(([[1.0, 1.0], [1.0, -1.0]], [[0.7071, 0.7071]], 0.1)))


@B
def ae_anomalies(X, W, threshold):
    errs = []
    for x in X:
        z = [sum(w * v for w, v in zip(row, x)) for row in W]
        xh = [sum(W[k][j] * z[k] for k in range(len(W))) for j in range(len(x))]
        errs.append(round(sum((a - b) ** 2 for a, b in zip(x, xh)) / len(x), 4))
    return (errs, [i for i, e in enumerate(errs) if e > threshold])


@O
def ae_anomalies(X, W, threshold):
    X, W = np.array(X), np.array(W)
    e = ((X - X @ W.T @ W) ** 2).mean(axis=1).round(4)
    return (e.tolist(), np.flatnonzero(e > threshold).tolist())


Q(None, "Upsample With a Transposed Convolution", "Medium", "How decoders grow images",
  "Decoders and GAN generators grow small feature maps into big images with transposed convolutions: each input value 'paints' a scaled copy of the kernel into the output, starting at position i × stride, and overlaps add up. Output length = (n − 1) × stride + k. Return the 1-D output.",
  [(([1.0, 2.0, 3.0], [1.0, 0.5], 2), [1.0, 0.5, 2.0, 1.0, 3.0, 1.5]), (([1.0, 2.0, 3.0], [1.0, 1.0, 1.0], 1), [1.0, 3.0, 6.0, 5.0, 3.0]), (([2.0, -1.0], [0.25, 0.5, 0.25], 2), [0.5, 1.0, 0.25, -0.5, -0.25])],
  ("Loop over inputs and kernel taps, adding into the output.", "O(n · k)", "O(n · s + k)"),
  ("Place scaled kernels with slicing (np.add.at style).", "O(n · k)", "O(n · s + k)"),
  viz=(([1.0, 2.0], [1.0, 1.0], 2)))


@B
def conv_transpose_1d(x, kernel, stride):
    out = [0.0] * ((len(x) - 1) * stride + len(kernel))
    for i, v in enumerate(x):
        for j, w in enumerate(kernel):
            out[i * stride + j] += v * w
    return out


@O
def conv_transpose_1d(x, kernel, stride):
    k = np.array(kernel)
    out = np.zeros((len(x) - 1) * stride + len(k))
    for i, v in enumerate(x):
        out[i * stride:i * stride + len(k)] += v * k
    return out.tolist()


Q(None, "The Reparameterisation Trick", "Easy", "Sampling you can backpropagate through",
  "A VAE's encoder outputs a mean μ and a log-variance for each latent dimension. Instead of sampling z directly (which blocks gradients), sample ε ~ N(0, 1) and compute z = μ + exp(½·logvar)·ε. Given ε, return z (rounded to 4) and the standard deviations used.",
  [(([0.5, -1.0, 2.0], [0.0, -2.0, 1.0], [1.2, -0.3, 0.0]), ([1.7, -1.1104, 2.0], [1.0, 0.3679, 1.6487]))],
  ("A loop with math.exp.", "O(d)", "O(d)"),
  ("Vectorised: <code>mu + np.exp(0.5 * logvar) * eps</code>.", "O(d)", "O(d)"),
  viz=(([0.0], [0.0], [1.0])))


@B
def reparameterise(mu, logvar, eps):
    sd = [math.exp(0.5 * lv) for lv in logvar]
    return ([round(m + s * e, 4) for m, s, e in zip(mu, sd, eps)], [round(s, 4) for s in sd])


@O
def reparameterise(mu, logvar, eps):
    sd = np.exp(0.5 * np.array(logvar))
    return (r4(np.array(mu) + sd * np.array(eps)), r4(sd))


Q(None, "The VAE's KL Term", "Medium", "Keep the latent space tidy",
  "The KL divergence between the encoder's Gaussian N(μ, σ²) and the prior N(0, 1), summed over dimensions, is −½ Σ (1 + logvar − μ² − exp(logvar)). It's 0 exactly when μ = 0 and σ = 1. Return the KL (rounded to 4) for each latent vector.",
  [(([([0.0, 0.0], [0.0, 0.0]), ([1.0, -1.0], [0.0, 0.0]), ([0.0, 0.0], [-2.0, 1.0]), ([0.5, 2.0], [-1.0, -0.5])],), [0.0, 1.0, 0.9268, 2.3622])],
  ("Sum the per-dimension terms in a loop.", "O(n · d)", "O(n)"),
  ("NumPy over each (μ, logvar) pair.", "O(n · d)", "O(n)"),
  viz=(([([1.0], [0.0])],)))


@B
def vae_kl(pairs):
    out = []
    for mu, lv in pairs:
        out.append(round(-0.5 * sum(1 + l - m * m - math.exp(l) for m, l in zip(mu, lv)), 4))
    return out


@O
def vae_kl(pairs):
    return [round(float(-0.5 * np.sum(1 + np.array(l) - np.array(m) ** 2 - np.exp(l))), 4) for m, l in pairs]


Q(None, "Balance Reconstruction and KL (β-VAE)", "Medium", "The VAE loss",
  "The VAE loss is reconstruction error (sum of squared errors) + β × KL. Higher β pushes the latent space towards the prior (smoother, more disentangled) at the cost of blurrier reconstructions. For each β, return the total loss rounded to 4, and which term dominates (<code>'reconstruction'</code> or <code>'kl'</code>).",
  [(([1.0, 0.5, 0.0, 0.8], [0.6, 0.8, 0.3, 0.4], [0.8, -0.5], [-0.5, 0.2], [0.1, 1.0, 4.0]), [(0.5509, 'reconstruction'), (1.009, 'kl'), (2.5359, 'kl')])],
  ("Compute both terms with loops.", "O(d + z + b)", "O(b)"),
  ("NumPy for both terms.", "O(d + z + b)", "O(b)"),
  viz=(([1.0], [0.5], [0.0], [0.0], [1.0])))


@B
def vae_loss(x, x_hat, mu, logvar, betas):
    rec = sum((a - b) ** 2 for a, b in zip(x, x_hat))
    kl = -0.5 * sum(1 + l - m * m - math.exp(l) for m, l in zip(mu, logvar))
    out = []
    for b in betas:
        out.append((round(rec + b * kl, 4), "reconstruction" if rec >= b * kl else "kl"))
    return out


@O
def vae_loss(x, x_hat, mu, logvar, betas):
    rec = float(np.sum((np.array(x) - np.array(x_hat)) ** 2))
    kl = float(-0.5 * np.sum(1 + np.array(logvar) - np.array(mu) ** 2 - np.exp(logvar)))
    return [(round(rec + b * kl, 4), "reconstruction" if rec >= b * kl else "kl") for b in betas]


Q(None, "Interpolate Between Two Latents", "Medium", "Linear vs spherical (slerp)",
  "Walking between two latent vectors makes smooth morphs between generated images. Straight-line interpolation shrinks the vector's length in the middle (moving it into a low-probability region of a Gaussian); spherical interpolation (slerp) keeps it. For each t, return the norms of the linear and slerp points, rounded to 4.",
  [(([3.0, 0.0, 0.0], [0.0, 3.0, 0.0], [0.0, 0.25, 0.5, 0.75, 1.0]), [(3.0, 3.0), (2.3717, 3.0), (2.1213, 3.0), (2.3717, 3.0), (3.0, 3.0)])],
  ("Compute the angle and mix with sin terms in loops.", "O(t · d)", "O(d)"),
  ("NumPy vectors and <code>np.linalg.norm</code>.", "O(t · d)", "O(d)"),
  viz=(([1.0, 0.0], [0.0, 1.0], [0.5])))


@B
def interpolate(z1, z2, ts):
    n1 = math.sqrt(sum(v * v for v in z1))
    n2 = math.sqrt(sum(v * v for v in z2))
    omega = math.acos(sum(a * b for a, b in zip(z1, z2)) / (n1 * n2))
    out = []
    for t in ts:
        lin = [(1 - t) * a + t * b for a, b in zip(z1, z2)]
        sl = [(math.sin((1 - t) * omega) * a + math.sin(t * omega) * b) / math.sin(omega) for a, b in zip(z1, z2)]
        out.append((round(math.sqrt(sum(v * v for v in lin)), 4), round(math.sqrt(sum(v * v for v in sl)), 4)))
    return out


@O
def interpolate(z1, z2, ts):
    a, b = np.array(z1), np.array(z2)
    om = np.arccos(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))
    lin = lambda t: (1 - t) * a + t * b
    slerp = lambda t: (np.sin((1 - t) * om) * a + np.sin(t * om) * b) / np.sin(om)
    return [(round(float(np.linalg.norm(lin(t))), 4), round(float(np.linalg.norm(slerp(t))), 4)) for t in ts]


Q(None, "GAN Losses", "Easy", "The discriminator vs the generator",
  "The discriminator outputs D(x) — its probability that x is real. With binary cross-entropy, its loss is −mean(log D(real)) − mean(log(1 − D(fake))); the generator's (non-saturating) loss is −mean(log D(fake)). Return both, rounded to 4, for each training moment.",
  [(([([0.9, 0.8, 0.95], [0.1, 0.2, 0.05]), ([0.6, 0.5, 0.55], [0.45, 0.5, 0.4]), ([0.99, 0.98], [0.01, 0.02])],), [(0.2532, 2.3026), (1.2012, 0.8026), (0.0303, 4.2586)])],
  ("Logs in loops.", "O(n)", "O(1)"),
  ("NumPy means of logs.", "O(n)", "O(1)"),
  viz=(([([0.9], [0.1])],)))


@B
def gan_losses(moments):
    out = []
    for real, fake in moments:
        d = -sum(math.log(p) for p in real) / len(real) - sum(math.log(1 - p) for p in fake) / len(fake)
        g = -sum(math.log(p) for p in fake) / len(fake)
        out.append((round(d, 4), round(g, 4)))
    return out


@O
def gan_losses(moments):
    out = []
    for real, fake in moments:
        r, f = np.array(real), np.array(fake)
        out.append((round(float(-np.log(r).mean() - np.log(1 - f).mean()), 4), round(float(-np.log(f).mean()), 4)))
    return out


Q(None, "Why the Generator Uses −log D", "Medium", "Saturating vs non-saturating loss",
  "Early in training the discriminator easily spots fakes (D(fake) ≈ 0). Measured with respect to the discriminator's logit, the original generator loss log(1 − D) has gradient −D, which vanishes as D → 0; the non-saturating loss −log D has gradient −(1 − D), which stays large. Return both gradient sizes (rounded to 4) for each value of D(fake).",
  [(([0.001, 0.01, 0.1, 0.5, 0.9],), [(0.001, 0.999), (0.01, 0.99), (0.1, 0.9), (0.5, 0.5), (0.9, 0.1)])],
  ("A loop.", "O(n)", "O(n)"),
  ("NumPy arrays.", "O(n)", "O(n)"),
  viz=(([0.01, 0.5],)))


@B
def generator_gradients(ds):
    out = []
    for d in ds:
        out.append((round(d, 4), round(1 - d, 4)))
    return out


@O
def generator_gradients(ds):
    d = np.array(ds)
    return [(round(float(a), 4), round(float(b), 4)) for a, b in zip(d, 1 - d)]


Q(None, "Detect Mode Collapse", "Medium", "Is the generator only making one kind of thing?",
  "The real data has several modes (cluster centres). Assign each generated sample to its nearest mode and return <code>(samples per mode, modes covered, share of samples in the most common mode as % rounded to 1)</code>. A collapsed generator covers few modes.",
  [(([[0.0, 0.0], [5.0, 5.0], [0.0, 5.0], [5.0, 0.0]], [[0.1, -0.2], [4.8, 5.1], [0.3, 0.1], [-0.1, 0.2], [0.2, 0.0], [5.2, 4.9], [0.0, -0.1], [0.1, 0.3]]), ([6, 2, 0, 0], 2, 75.0))],
  ("Nearest centre by looping.", "O(n · m · d)", "O(m)"),
  ("Pairwise distances with broadcasting and argmin.", "O(n · m · d)", "O(n · m)"),
  viz=(([[0.0, 0.0], [5.0, 5.0]], [[0.1, 0.1], [0.2, 0.0]])))


@B
def mode_coverage(modes, samples):
    counts = [0] * len(modes)
    for s in samples:
        best = min(range(len(modes)), key=lambda m: sum((a - b) ** 2 for a, b in zip(s, modes[m])))
        counts[best] += 1
    return (counts, sum(c > 0 for c in counts), round(max(counts) / len(samples) * 100, 1))


@O
def mode_coverage(modes, samples):
    M, S = np.array(modes), np.array(samples)
    counts = np.bincount(np.argmin(((S[:, None, :] - M[None]) ** 2).sum(-1), axis=1), minlength=len(M))
    return (counts.tolist(), int((counts > 0).sum()), round(100 * counts.max() / len(S), 1))


Q(None, "The Best Possible Discriminator", "Medium", "D*(x) = p_data / (p_data + p_g)",
  "For a fixed generator, the optimal discriminator at a point is p_data(x) / (p_data(x) + p_g(x)). Given both densities at several points, return D* (rounded to 4). When the generator matches the data perfectly, D* = 0.5 everywhere — the discriminator can only guess.",
  [(([0.4, 0.3, 0.2, 0.1, 0.0], [0.1, 0.3, 0.3, 0.2, 0.1]), [0.8, 0.5, 0.4, 0.3333, 0.0]), (([0.25, 0.25, 0.5], [0.25, 0.25, 0.5]), [0.5, 0.5, 0.5])],
  ("Element by element in a loop.", "O(n)", "O(n)"),
  ("Vectorised division.", "O(n)", "O(n)"),
  viz=(([0.5], [0.5])))


@B
def optimal_discriminator(p_data, p_g):
    return [round(a / (a + b), 4) for a, b in zip(p_data, p_g)]


@O
def optimal_discriminator(p_data, p_g):
    a, b = np.array(p_data), np.array(p_g)
    return r4(a / (a + b))


Q(None, "A Diffusion Noise Schedule", "Easy", "How much signal is left at step t?",
  "DDPM adds noise over T steps with a linear schedule β_t from <code>beta_start</code> to <code>beta_end</code>. With α_t = 1 − β_t and ᾱ_t = the product of α up to t, √ᾱ_t is how much of the original image survives. Return √ᾱ_t (rounded to 4) at the requested steps (1-based).",
  [((1000, 0.0001, 0.02, [1, 100, 250, 500, 750, 1000]), [0.9999, 0.9471, 0.7239, 0.2803, 0.0579, 0.0064])],
  ("Multiply step by step in a loop.", "O(T)", "O(T)"),
  ("<code>np.linspace</code> and <code>np.cumprod</code>.", "O(T)", "O(T)"),
  viz=((10, 0.1, 0.2, [1, 10])))


@B
def signal_left(T, beta_start, beta_end, steps):
    prod, ab = 1.0, []
    for t in range(T):
        beta = beta_start + (beta_end - beta_start) * t / (T - 1)
        prod *= 1 - beta
        ab.append(prod)
    return [round(math.sqrt(ab[s - 1]), 4) for s in steps]


@O
def signal_left(T, beta_start, beta_end, steps):
    ab = np.cumprod(1 - np.linspace(beta_start, beta_end, T))
    return r4(np.sqrt(ab[np.array(steps) - 1]))


Q(None, "Jump Straight to Step t", "Easy", "The forward process in one line",
  "You don't need to add noise t times: x_t = √ᾱ_t·x₀ + √(1 − ᾱ_t)·ε. Given x₀, ε and ᾱ_t values, return x_t for each (rounded to 4) — training picks a random t and does exactly this.",
  [(([0.8, -0.5, 0.2], [0.3, 1.2, -0.7], [0.99, 0.5, 0.01]), [[0.826, -0.3775, 0.129], [0.7778, 0.495, -0.3536], [0.3785, 1.144, -0.6765]])],
  ("Loops.", "O(a · d)", "O(d)"),
  ("Broadcast all ᾱ values at once.", "O(a · d)", "O(a · d)"),
  viz=(([1.0], [0.0], [0.5])))


@B
def forward_jump(x0, eps, alpha_bars):
    out = []
    for ab in alpha_bars:
        out.append([round(math.sqrt(ab) * x + math.sqrt(1 - ab) * e, 4) for x, e in zip(x0, eps)])
    return out


@O
def forward_jump(x0, eps, alpha_bars):
    ab = np.array(alpha_bars)[:, None]
    return (np.sqrt(ab) * np.array(x0) + np.sqrt(1 - ab) * np.array(eps)).round(4).tolist()


Q(None, "Predict the Clean Image From Predicted Noise", "Medium", "What the network really learns",
  "The denoiser predicts the noise ε̂ in x_t. Rearranging the forward equation gives an estimate of the clean image: x̂₀ = (x_t − √(1 − ᾱ_t)·ε̂) / √ᾱ_t. Return x̂₀ (rounded to 4), and its mean absolute error against the true x₀ (rounded to 4) — small noise errors blow up at large t, where √ᾱ_t is tiny.",
  [(([0.8, -0.5, 0.2], [0.3, 1.2, -0.7], [0.35, 1.1, -0.65], [0.9, 0.05]), [([0.7833, -0.4667, 0.1833], 0.0222), ([0.5821, -0.0641, -0.0179], 0.2906)])],
  ("Build x_t, then invert, in loops.", "O(a · d)", "O(d)"),
  ("Vectorised over ᾱ.", "O(a · d)", "O(a · d)"),
  viz=(([1.0], [0.0], [0.1], [0.5])))


@B
def predict_x0(x0, eps, eps_hat, alpha_bars):
    out = []
    for ab in alpha_bars:
        xt = [math.sqrt(ab) * x + math.sqrt(1 - ab) * e for x, e in zip(x0, eps)]
        xh = [(v - math.sqrt(1 - ab) * eh) / math.sqrt(ab) for v, eh in zip(xt, eps_hat)]
        mae = sum(abs(a - b) for a, b in zip(xh, x0)) / len(x0)
        out.append(([round(v, 4) for v in xh], round(mae, 4)))
    return out


@O
def predict_x0(x0, eps, eps_hat, alpha_bars):
    x0, eps, eh = map(np.array, (x0, eps, eps_hat))
    out = []
    for ab in alpha_bars:
        xh = (np.sqrt(ab) * x0 + np.sqrt(1 - ab) * eps - np.sqrt(1 - ab) * eh) / np.sqrt(ab)
        out.append((r4(xh), round(float(np.abs(xh - x0).mean()), 4)))
    return out


Q(None, "One DDPM Sampling Step", "Medium", "Denoise a little, add a little noise",
  "A DDPM reverse step computes the mean μ = (x_t − β_t/√(1 − ᾱ_t)·ε̂) / √α_t, then adds fresh noise σ_t·z with σ_t = √β_t (z given; no noise at the last step). Return μ and x_{t−1} (rounded to 4) for a middle step and for the final step.",
  [(([0.5, -0.3], [0.2, -0.6], [0.1, 0.4], 0.02, 0.3), ([0.5002, -0.2886], [0.5144, -0.232])), (([0.1, 0.05], [0.2, -0.1], [0.0, 0.0], 0.0001, 0.9999), ([0.098, 0.051], [0.098, 0.051]))],
  ("Per-element arithmetic in loops.", "O(d)", "O(d)"),
  ("Vectorised arithmetic.", "O(d)", "O(d)"),
  viz=(([1.0], [0.0], [0.0], 0.1, 0.5)))


@B
def ddpm_step(x_t, eps_hat, z, beta_t, alpha_bar_t):
    alpha_t = 1 - beta_t
    mu = [(x - beta_t / math.sqrt(1 - alpha_bar_t) * e) / math.sqrt(alpha_t) for x, e in zip(x_t, eps_hat)]
    last = alpha_bar_t > 0.999
    nxt = [m + (0 if last else math.sqrt(beta_t) * zz) for m, zz in zip(mu, z)]
    return ([round(v, 4) for v in mu], [round(v, 4) for v in nxt])


@O
def ddpm_step(x_t, eps_hat, z, beta_t, alpha_bar_t):
    mu = (np.array(x_t) - beta_t / np.sqrt(1 - alpha_bar_t) * np.array(eps_hat)) / np.sqrt(1 - beta_t)
    nxt = mu if alpha_bar_t > 0.999 else mu + np.sqrt(beta_t) * np.array(z)
    return (r4(mu), r4(nxt))


Q(None, "A Deterministic DDIM Step", "Medium", "Fewer steps, no fresh noise",
  "DDIM (with η = 0) jumps from t to an earlier step without adding noise: estimate x̂₀ = (x_t − √(1 − ᾱ_t)·ε̂)/√ᾱ_t, then x_prev = √ᾱ_prev·x̂₀ + √(1 − ᾱ_prev)·ε̂. That lets you sample in 20–50 steps instead of 1,000. Return x̂₀ and x_prev (rounded to 4).",
  [(([0.4, -0.9, 0.3], [0.5, -1.0, 0.2], 0.3, 0.6), ([-0.0335, -0.1156, 0.2422], [0.2903, -0.722, 0.3141]))],
  ("Loops.", "O(d)", "O(d)"),
  ("Vectorised.", "O(d)", "O(d)"),
  viz=(([1.0], [0.5], 0.5, 0.9)))


@B
def ddim_step(x_t, eps_hat, alpha_bar_t, alpha_bar_prev):
    x0 = [(x - math.sqrt(1 - alpha_bar_t) * e) / math.sqrt(alpha_bar_t) for x, e in zip(x_t, eps_hat)]
    prev = [math.sqrt(alpha_bar_prev) * a + math.sqrt(1 - alpha_bar_prev) * e for a, e in zip(x0, eps_hat)]
    return ([round(v, 4) for v in x0], [round(v, 4) for v in prev])


@O
def ddim_step(x_t, eps_hat, alpha_bar_t, alpha_bar_prev):
    xt, e = np.array(x_t), np.array(eps_hat)
    x0 = (xt - np.sqrt(1 - alpha_bar_t) * e) / np.sqrt(alpha_bar_t)
    return (r4(x0), r4(np.sqrt(alpha_bar_prev) * x0 + np.sqrt(1 - alpha_bar_prev) * e))


Q(None, "Classifier-Free Guidance", "Easy", "How strongly to follow the prompt",
  "Text-to-image models predict the noise twice — with the prompt and without — and push the result towards the prompt: ε̂ = ε_uncond + w·(ε_cond − ε_uncond). w = 1 is plain conditional; 7–8 is a common default; very high w gives over-saturated images. Return ε̂ (rounded to 4) and its distance from ε_uncond (rounded to 4) for each w.",
  [(([0.2, -0.1, 0.4], [0.5, -0.3, 0.1], [0.0, 1.0, 7.5, 15.0]), [([0.2, -0.1, 0.4], 0.0), ([0.5, -0.3, 0.1], 0.469), ([2.45, -1.6, -1.85], 3.5178), ([4.7, -3.1, -4.1], 7.0356)])],
  ("Loops.", "O(w · d)", "O(d)"),
  ("Broadcast all guidance scales at once.", "O(w · d)", "O(w · d)"),
  viz=(([0.0], [1.0], [2.0])))


@B
def guidance(eps_uncond, eps_cond, ws):
    out = []
    for w in ws:
        e = [u + w * (c - u) for u, c in zip(eps_uncond, eps_cond)]
        dist = math.sqrt(sum((a - u) ** 2 for a, u in zip(e, eps_uncond)))
        out.append(([round(v, 4) for v in e], round(dist, 4)))
    return out


@O
def guidance(eps_uncond, eps_cond, ws):
    u, c = np.array(eps_uncond), np.array(eps_cond)
    E = u + np.array(ws)[:, None] * (c - u)
    return [(r4(e), round(float(np.linalg.norm(e - u)), 4)) for e in E]


Q(None, "Linear vs Cosine Schedules", "Medium", "Don't destroy the image too early",
  "The linear schedule wipes out most of the signal well before the last step, wasting steps on pure noise. The cosine schedule (Nichol & Dhariwal) uses ᾱ(t) = f(t)/f(0) with f(t) = cos²(((t/T) + s)/(1 + s) · π/2), s = 0.008. Return ᾱ for both schedules (rounded to 4) at the given fractions of T = 1,000 (linear β from 0.0001 to 0.02).",
  [(([0.1, 0.25, 0.5, 0.75, 0.9],), [(0.897, 0.9721), (0.5241, 0.847), (0.0786, 0.4938), (0.0034, 0.1443), (0.0003, 0.0241)])],
  ("Loops for both schedules.", "O(T)", "O(T)"),
  ("<code>np.cumprod</code> and vectorised cosines.", "O(T)", "O(T)"),
  viz=(([0.5],)))


@B
def schedules(fractions):
    T = 1000
    prod, lin = 1.0, []
    for t in range(T):
        prod *= 1 - (0.0001 + (0.02 - 0.0001) * t / (T - 1))
        lin.append(prod)
    s = 0.008
    f = lambda u: math.cos((u + s) / (1 + s) * math.pi / 2) ** 2
    out = []
    for fr in fractions:
        t = int(fr * T)
        out.append((round(lin[t - 1], 4), round(f(t / T) / f(0), 4)))
    return out


@O
def schedules(fractions):
    T, s = 1000, 0.008
    lin = np.cumprod(1 - np.linspace(0.0001, 0.02, T))
    f = lambda u: np.cos((u + s) / (1 + s) * np.pi / 2) ** 2
    ts = (np.array(fractions) * T).astype(int)
    return [(round(float(a), 4), round(float(b), 4)) for a, b in zip(lin[ts - 1], f(ts / T) / f(0))]


Q(None, "Fréchet Distance Between Feature Sets", "Hard", "How FID scores generators",
  "FID compares real and generated images through features from a pretrained network, modelling each set as a Gaussian: ‖μ_r − μ_g‖² + Tr(Σ_r + Σ_g − 2(Σ_r Σ_g)^½). Using diagonal covariances (population variances, so the square root is per dimension), return the distance (rounded to 4) between the real features and each generated set. Lower is better.",
  [(([[1.0, 2.0], [2.0, 3.0], [3.0, 2.5], [2.0, 2.5]], [[[1.1, 2.1], [2.1, 2.9], [2.9, 2.6], [1.9, 2.4]], [[2.0, 2.5], [2.0, 2.5], [2.1, 2.5], [2.0, 2.4]], [[5.0, 6.0], [6.0, 7.0], [7.0, 6.5], [6.0, 6.5]]]), [0.0083, 0.5381, 32.0])],
  ("Means and variances per dimension in loops.", "O(s · n · d)", "O(d)"),
  ("<code>mean(axis=0)</code> and <code>var(axis=0)</code>.", "O(s · n · d)", "O(d)"),
  viz=(([[0.0], [2.0]], [[[0.0], [2.0]]])))


@B
def fid_diag(real, generated_sets):
    def stats(X):
        d = len(X[0])
        mu = [sum(r[j] for r in X) / len(X) for j in range(d)]
        var = [sum((r[j] - mu[j]) ** 2 for r in X) / len(X) for j in range(d)]
        return mu, var
    mr, vr = stats(real)
    out = []
    for G in generated_sets:
        mg, vg = stats(G)
        out.append(round(sum((a - b) ** 2 for a, b in zip(mr, mg)) + sum(a + b - 2 * math.sqrt(a * b) for a, b in zip(vr, vg)), 4))
    return out


@O
def fid_diag(real, generated_sets):
    R = np.array(real)
    mr, vr = R.mean(0), R.var(0)
    out = []
    for G in map(np.array, generated_sets):
        mg, vg = G.mean(0), G.var(0)
        out.append(round(float(((mr - mg) ** 2).sum() + (vr + vg - 2 * np.sqrt(vr * vg)).sum()), 4))
    return out


Q(None, "Why Stable Diffusion Works in Latent Space", "Easy", "Compress first, then diffuse",
  "Latent diffusion runs the expensive denoising network on a compressed latent from an autoencoder instead of on pixels. Given image sizes (height, width, channels) and the autoencoder's downsampling factor f with c latent channels, return <code>(pixel values, latent values, compression ×, rough compute saving ×)</code>. Treat compute as proportional to spatial positions (height × width), rounded to 1.",
  [(([(512, 512, 3), (1024, 1024, 3), (256, 256, 3)], 8, 4), [(786432, 16384, 48.0, 64.0), (3145728, 65536, 48.0, 64.0), (196608, 4096, 48.0, 64.0)])],
  ("Arithmetic in a loop.", "O(n)", "O(n)"),
  ("A comprehension.", "O(n)", "O(n)"),
  viz=(([(64, 64, 3)], 8, 4)))


@B
def latent_savings(sizes, f, c):
    out = []
    for h, w, ch in sizes:
        pixels = h * w * ch
        latent = (h // f) * (w // f) * c
        out.append((pixels, latent, round(pixels / latent, 1), round((h * w) / ((h // f) * (w // f)), 1)))
    return out


@O
def latent_savings(sizes, f, c):
    return [(h * w * ch, (h // f) * (w // f) * c, round(h * w * ch / ((h // f) * (w // f) * c), 1), round(float(f * f), 1)) for h, w, ch in sizes]
