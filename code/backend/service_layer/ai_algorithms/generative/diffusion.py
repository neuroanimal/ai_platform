"""
Diffusion models: an own DDPM for low-dimensional data and text-to-image via diffusers.

- ``ToyDDPM`` (own implementation, torch): the denoising diffusion probabilistic
  model of Ho et al. (2020) for vectors (e.g. 2-D point clouds or small tabular
  rows). Forward process q(x_t | x_0) = N(sqrt(abar_t) x_0, (1 - abar_t) I) with
  a linear beta schedule; a small MLP learns the noise eps(x_t, t) with the
  simple MSE loss; sampling runs the reverse chain from pure noise. Small enough
  to train on a CPU in seconds - meant for teaching, data augmentation and tests.
- ``DiffusionImageGenerator``: any diffusers text-to-image pipeline
  (``AutoPipelineForText2Image``). The default ``stabilityai/sd-turbo`` needs
  1 to 4 steps and no guidance; on a CPU expect tens of seconds per 512x512
  image. Weights (about 2.5 GB) are downloaded on first use.
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,too-few-public-methods,invalid-name
# Estimators take hyper-parameters in the constructor; X, y, C follow scikit-learn.
from typing import Any, List, Optional

import numpy as np

from .._optional import require

DEFAULT_IMAGE_MODEL = "stabilityai/sd-turbo"


class ToyDDPM:
    """Denoising diffusion probabilistic model for vectors, with fit / sample."""

    def __init__(self, n_steps: int = 100, hidden: int = 128, beta_start: float = 1e-4,
                 beta_end: float = 0.02, lr: float = 1e-3, epochs: int = 2000,
                 batch_size: int = 256, seed: int = 0,
                 random_state: Optional[int] = None):
        # ``random_state`` is the common name for ``seed`` and wins when given.
        if random_state is not None:
            seed = random_state
        self.n_steps = n_steps
        self.hidden = hidden
        self.beta_start = beta_start
        self.beta_end = beta_end
        self.lr = lr
        self.epochs = epochs
        self.batch_size = batch_size
        self.seed = seed
        self.loss_history_: List[float] = []
        self._net = None
        self._mean = None
        self._std = None

    def _schedule(self, torch):
        """Betas, alphas and cumulative alpha products of the linear schedule."""
        betas = torch.linspace(self.beta_start, self.beta_end, self.n_steps)
        alphas = 1.0 - betas
        return betas, alphas, torch.cumprod(alphas, dim=0)

    def _build(self, torch, dim: int):
        """MLP eps(x_t, t); t enters as t / n_steps plus sinusoidal features."""
        nn = torch.nn
        return nn.Sequential(nn.Linear(dim + 9, self.hidden), nn.SiLU(),
                             nn.Linear(self.hidden, self.hidden), nn.SiLU(),
                             nn.Linear(self.hidden, self.hidden), nn.SiLU(),
                             nn.Linear(self.hidden, dim))

    def _time_features(self, torch, t):
        """Scalar time plus 4 sine / 4 cosine frequencies."""
        s = (t.float() / self.n_steps).unsqueeze(1)
        freqs = torch.tensor([1.0, 2.0, 4.0, 8.0]) * np.pi
        return torch.cat([s, torch.sin(s * freqs), torch.cos(s * freqs)], dim=1)

    def fit(self, data: np.ndarray) -> "ToyDDPM":
        """Train the noise predictor on ``data`` (n_samples x n_features)."""
        torch = require("torch")
        torch.manual_seed(self.seed)
        x0 = np.asarray(data, dtype=np.float32)
        self._mean, self._std = x0.mean(axis=0), x0.std(axis=0) + 1e-8
        x0 = torch.from_numpy((x0 - self._mean) / self._std)
        _, _, abar = self._schedule(torch)
        self._net = self._build(torch, x0.shape[1])
        optimizer = torch.optim.Adam(self._net.parameters(), lr=self.lr)
        self.loss_history_ = []
        for _ in range(self.epochs):
            idx = torch.randint(0, x0.shape[0], (min(self.batch_size, x0.shape[0]),))
            batch = x0[idx]
            t = torch.randint(0, self.n_steps, (batch.shape[0],))
            noise = torch.randn_like(batch)
            a = abar[t].unsqueeze(1)
            noisy = a.sqrt() * batch + (1.0 - a).sqrt() * noise
            pred = self._net(torch.cat([noisy, self._time_features(torch, t)], dim=1))
            loss = torch.nn.functional.mse_loss(pred, noise)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            self.loss_history_.append(loss.item())
        return self

    def sample(self, n_samples: int, seed: Optional[int] = None,
               random_state: Optional[int] = None) -> np.ndarray:
        """Draw samples by running the learned reverse process from Gaussian noise.

        Args:
            n_samples: number of rows to draw.
            seed: generator seed; defaults to the one given at construction.
            random_state: same as ``seed`` (common name); wins when given.

        Returns:
            Array of shape (n_samples, n_features).
        """
        if random_state is not None:
            seed = random_state
        if self._net is None:
            raise RuntimeError("Model not trained")
        torch = require("torch")
        generator = torch.Generator().manual_seed(self.seed if seed is None else seed)
        betas, alphas, abar = self._schedule(torch)
        x = torch.randn(n_samples, len(self._mean), generator=generator)  # ty: ignore[invalid-argument-type]  declared Optional until fit()/construction sets it; narrowing is by runtime guard
        with torch.no_grad():
            for step in reversed(range(self.n_steps)):
                t = torch.full((n_samples,), step, dtype=torch.long)
                eps = self._net(torch.cat([x, self._time_features(torch, t)], dim=1))
                x = (x - betas[step] / (1.0 - abar[step]).sqrt() * eps) / alphas[step].sqrt()
                if step > 0:
                    x = x + betas[step].sqrt() * torch.randn(x.shape, generator=generator)
        return x.numpy() * self._std + self._mean


class DiffusionImageGenerator:
    """Text-to-image generation with a diffusers pipeline."""

    def __init__(self, model: str = DEFAULT_IMAGE_MODEL, device: str = "cpu",
                 dtype: Optional[str] = None):
        self.model = model
        self.device = device
        self.dtype = dtype  # e.g. "float16" on a GPU; float32 on a CPU
        self._pipe = None

    def _load(self):
        """Pipeline, loaded once."""
        if self._pipe is None:
            diffusers = require("diffusers")
            torch = require("torch")
            kwargs = {"torch_dtype": getattr(torch, self.dtype)} if self.dtype else {}
            pipe = diffusers.AutoPipelineForText2Image.from_pretrained(self.model, **kwargs)
            pipe.set_progress_bar_config(disable=True)
            self._pipe = pipe.to(self.device)
        return self._pipe

    def generate(self, prompt: str, n_images: int = 1, steps: int = 1,
                 guidance_scale: float = 0.0, width: Optional[int] = None,
                 height: Optional[int] = None, seed: Optional[int] = None,
                 negative_prompt: Optional[str] = None) -> List[Any]:
        """PIL images for ``prompt``; ``seed`` makes the result reproducible."""
        torch = require("torch")
        pipe = self._load()
        generator = torch.Generator(self.device).manual_seed(seed) if seed is not None else None
        kwargs = {"num_inference_steps": steps, "guidance_scale": guidance_scale,
                  "num_images_per_prompt": n_images, "generator": generator}
        if width:
            kwargs["width"] = width
        if height:
            kwargs["height"] = height
        if negative_prompt:
            kwargs["negative_prompt"] = negative_prompt
        return list(pipe(prompt, **kwargs).images)
