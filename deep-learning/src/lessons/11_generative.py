from lib import *
import numpy as np
import matplotlib.pyplot as plt

LESSON("Basics", "From recognising to creating", """
<p>Classifiers learn p(label | x). <b>Generative models</b> learn the data itself, p(x), so they can produce new samples: images, audio, molecules, synthetic tables. Four families matter:</p>
<table>
<tr><th>Family</th><th>Idea</th><th>Strength</th><th>Weakness</th></tr>
<tr><td>Autoencoder</td><td>compress to a code, reconstruct</td><td>compression, anomaly detection</td><td>not a true generator</td></tr>
<tr><td>VAE</td><td>an autoencoder with a probabilistic, smooth latent space</td><td>stable training, meaningful latents</td><td>blurry samples</td></tr>
<tr><td>GAN</td><td>a generator vs a discriminator</td><td>sharp, fast samples</td><td>unstable training, mode collapse</td></tr>
<tr><td>Diffusion</td><td>learn to remove noise step by step</td><td>best quality and diversity; powers Stable Diffusion, DALL·E, Sora-style video</td><td>slow sampling (many steps)</td></tr>
</table>
<p>Decoders and generators grow images with <b>transposed convolutions</b> (or upsample + convolve).</p>
""", practice=["Encode, Decode, Measure the Error", "Reconstruction Error as an Anomaly Score", "Upsample With a Transposed Convolution"])

LESSON("Core", "Variational autoencoders", """
<p>A VAE's encoder outputs a <b>distribution</b> (μ, σ) per input instead of a single code. Training samples z = μ + σ·ε (the <b>reparameterisation trick</b>, so gradients flow through μ and σ), and adds a <b>KL penalty</b> pulling each distribution towards N(0, 1). The result is a smooth latent space: nearby codes decode to similar outputs, random codes decode to plausible ones, and interpolating between two codes morphs one output into another.</p>
<pre><code class="py">mu, logvar = encoder(x)
z = mu + torch.exp(0.5 * logvar) * torch.randn_like(mu)
x_hat = decoder(z)
loss = F.mse_loss(x_hat, x, reduction="sum") + beta * (-0.5 * torch.sum(1 + logvar - mu**2 - logvar.exp()))</code></pre>
""", practice=["The Reparameterisation Trick", "The VAE's KL Term", "Balance Reconstruction and KL (β-VAE)", "Interpolate Between Two Latents"])

LESSON("Core", "Generative adversarial networks", """
<p>A <b>generator</b> turns random noise into samples; a <b>discriminator</b> tries to tell real from fake. They train in turns, each improving against the other. At the ideal point the generator matches the data and the discriminator can only guess (D = 0.5).</p>
<ul>
<li>Use the <b>non-saturating</b> generator loss −log D(G(z)): the original form gives vanishing gradients early on.</li>
<li>Watch for <b>mode collapse</b>: the generator produces only a few kinds of output that fool the discriminator.</li>
<li>Stabilisers: Wasserstein loss with gradient penalty, spectral normalisation, careful learning rates (StyleGAN, BigGAN).</li>
</ul>
""", practice=["GAN Losses", "Why the Generator Uses −log D", "Detect Mode Collapse", "The Best Possible Discriminator"])


LESSON("Core", "Diffusion models", """
<p><b>Forward process:</b> add a little Gaussian noise at each of T steps until only noise remains; thanks to the maths you can jump straight to any step with x_t = √ᾱ_t·x₀ + √(1−ᾱ_t)·ε. <b>Training:</b> pick a random t, noise the image, and train a U-Net or transformer to predict the noise ε. <b>Sampling:</b> start from pure noise and remove predicted noise step by step (DDPM, ~1,000 steps), or jump with DDIM and modern samplers (20–50 steps).</p>
<p><b>Text-to-image</b> conditions the denoiser on a text embedding and uses <b>classifier-free guidance</b> to follow the prompt more strongly. <b>Latent diffusion</b> (Stable Diffusion) runs all of this on an autoencoder's small latent instead of pixels — about 64× less compute.</p>
<pre><code class="py">from diffusers import StableDiffusionPipeline, DPMSolverMultistepScheduler
pipe = StableDiffusionPipeline.from_pretrained("stabilityai/stable-diffusion-2-1").to("cuda")
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
image = pipe("a watercolour of Pune at sunset", num_inference_steps=25, guidance_scale=7.5).images[0]</code></pre>
""", practice=["A Diffusion Noise Schedule", "Jump Straight to Step t", "Predict the Clean Image From Predicted Noise", "One DDPM Sampling Step", "A Deterministic DDIM Step", "Classifier-Free Guidance", "Linear vs Cosine Schedules", "Why Stable Diffusion Works in Latent Space"])


@LD
def noise_picture():
    rng = np.random.default_rng(0)
    x0 = np.sin(np.linspace(0, 4 * np.pi, 200))
    ab = np.cumprod(1 - np.linspace(0.0001, 0.02, 1000))
    fig, axes = plt.subplots(1, 4, figsize=(9, 1.8), sharey=True)
    for ax, t in zip(axes, [1, 200, 500, 1000]):
        ax.plot(np.sqrt(ab[t - 1]) * x0 + np.sqrt(1 - ab[t - 1]) * rng.standard_normal(200), lw=0.8)
        ax.set_title(f"t = {t}"); ax.set_xticks([])
    fig.suptitle("Forward diffusion: a signal dissolving into noise", fontsize=9)


LESSON("Advanced", "Evaluating generative models", """
<p>There's no single right answer to compare with, so evaluation combines:</p>
<ul>
<li><b>FID</b>: distance between feature statistics of real and generated images (lower is better) — sensitive to both quality and diversity.</li>
<li><b>Precision / recall for generators</b>: are samples realistic (precision) and do they cover the data (recall)?</li>
<li><b>CLIP score</b>: does the image match the prompt?</li>
<li><b>Human preference</b> studies, and safety checks (memorised training images, harmful content, watermarks).</li>
</ul>
""", practice=["Fréchet Distance Between Feature Sets"])
