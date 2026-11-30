from lib import *

THEORY("Which generative model when?", """
<table>
<tr><th>Need</th><th>Good choice</th></tr>
<tr><td>Highest-quality images, video, audio</td><td>diffusion (latent diffusion, diffusion transformers)</td></tr>
<tr><td>Real-time generation, one forward pass</td><td>GANs, or distilled few-step diffusion</td></tr>
<tr><td>A smooth latent space, compression, anomaly detection</td><td>(variational) autoencoders</td></tr>
<tr><td>Text, code</td><td>autoregressive transformers (the LLM topics)</td></tr>
<tr><td>Synthetic tabular data</td><td>CTGAN, TVAE, or diffusion for tables — check privacy</td></tr>
</table>
""")

FAQ("What's the difference between an autoencoder and a VAE?", "<p>An autoencoder maps each input to one code and only learns to reconstruct, so its latent space can have holes. A VAE maps inputs to distributions and adds a KL penalty, giving a smooth latent space you can sample from.</p>")
FAQ("Why is GAN training unstable?", "<p>Two networks optimise opposing goals, so there's no fixed loss to minimise. If the discriminator wins too easily the generator gets no useful gradient; the generator may also collapse onto a few outputs. Wasserstein losses, gradient penalties and spectral normalisation help.</p>")
FAQ("What does a diffusion model actually predict?", "<p>Usually the noise that was added to the image at a given step (sometimes the clean image or a velocity). From that prediction the sampler computes a slightly cleaner image, step by step.</p>")
FAQ("What is classifier-free guidance?", "<p>The model predicts noise with and without the prompt, then extrapolates towards the prompted prediction by a guidance scale. Higher scales follow the prompt more closely but reduce diversity and can over-saturate.</p>")
FAQ("Why do latent diffusion models run on latents?", "<p>An autoencoder compresses each image about 48× (512×512×3 → 64×64×4), so the expensive denoising network works on far fewer positions. The decoder restores full resolution at the end.</p>")
FAQ("How do you evaluate a generator?", "<p>FID for overall quality and diversity, precision and recall for realism vs coverage, CLIP score for prompt alignment, and human preference studies, plus checks for memorised training data.</p>")
