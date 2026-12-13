"""
SimCLR-style contrastive self-supervised learning (own, torch) on small images.

Two random augmentations of every image form a positive pair; the other
images of the batch are negatives. ``SimCLR`` trains a small CNN encoder and a
projection head with the NT-Xent loss and **no labels**. ``encode`` returns the
encoder features (before the head), which a linear classifier can use:
``linear_probe`` fits logistic regression on them. Augmentations (random
shift, scaling of intensity, Gaussian noise and random erasing) work on
tensors, so they need no image library. Inputs: (N, H, W) or (N, C, H, W).
"""
# pylint: disable=too-many-positional-arguments,too-many-instance-attributes,invalid-name
import numpy as np

from .._optional import require


def nt_xent_loss(z1, z2, temperature: float = 0.5):
    """NT-Xent loss of two (B, D) batches of projections whose rows i form positive pairs."""
    torch = require("torch")
    z = torch.nn.functional.normalize(torch.cat([z1, z2]), dim=1)
    sim = z @ z.T / temperature
    n = len(z1)
    sim.fill_diagonal_(float("-inf"))
    target = torch.cat([torch.arange(n, 2 * n), torch.arange(0, n)]).to(z.device)
    return torch.nn.functional.cross_entropy(sim, target)


class SimCLR:
    """Contrastive pre-training of a CNN encoder."""

    def __init__(self, channels=(16, 32), embedding: int = 64, projection: int = 32,
                 temperature: float = 0.5, epochs: int = 30, batch_size: int = 128,
                 lr: float = 2e-3, max_shift: int = 1, noise: float = 0.1, erase: float = 0.25,
                 device: str = "cpu", seed: int = 0, verbose: bool = False):
        self.channels = tuple(channels)
        self.embedding = embedding
        self.projection = projection
        self.temperature = temperature
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.max_shift = max_shift
        self.noise = noise
        self.erase = erase
        self.device = device
        self.seed = seed
        self.verbose = verbose
        self.loss_history_ = []
        self._encoder = None
        self._head = None
        self._mean = 0.0
        self._std = 1.0

    @staticmethod
    def _as_nchw(X) -> np.ndarray:
        """(N, H, W) -> (N, 1, H, W); (N, C, H, W) unchanged."""
        X = np.asarray(X, dtype=np.float32)
        if X.ndim == 3:
            X = X[:, None]
        if X.ndim != 4:
            raise ValueError("images must have shape (N, H, W) or (N, C, H, W)")
        return X

    def augment(self, batch, generator):
        """One random view of a standardised (B, C, H, W) batch."""
        torch = require("torch")
        b, _, h, w = batch.shape
        out = torch.empty_like(batch)
        pad = self.max_shift
        padded = torch.nn.functional.pad(batch, (pad, pad, pad, pad), mode="replicate")
        shifts = torch.randint(0, 2 * pad + 1, (b, 2), generator=generator)
        for i in range(b):
            dy, dx = int(shifts[i, 0]), int(shifts[i, 1])
            out[i] = padded[i, :, dy:dy + h, dx:dx + w]
        out = out * (0.8 + 0.4 * torch.rand(b, 1, 1, 1, generator=generator))
        out = out + self.noise * torch.randn(out.shape, generator=generator)
        eh, ew = max(1, int(h * self.erase)), max(1, int(w * self.erase))
        tops = torch.randint(0, h - eh + 1, (b,), generator=generator)
        lefts = torch.randint(0, w - ew + 1, (b,), generator=generator)
        for i in range(b):
            out[i, :, tops[i]:tops[i] + eh, lefts[i]:lefts[i] + ew] = 0.0
        return out

    def _build(self, torch, in_channels: int):
        """Conv encoder (to ``embedding`` features) and the projection head."""
        nn = torch.nn
        layers, previous = [], in_channels
        for width in self.channels:
            layers += [nn.Conv2d(previous, width, 3, padding=1), nn.BatchNorm2d(width), nn.ReLU(),
                       nn.MaxPool2d(2, ceil_mode=True)]
            previous = width
        layers += [nn.AdaptiveAvgPool2d(2), nn.Flatten(), nn.Linear(previous * 4, self.embedding),
                   nn.ReLU()]
        encoder = nn.Sequential(*layers).to(self.device)
        head = nn.Sequential(nn.Linear(self.embedding, self.embedding), nn.ReLU(),
                             nn.Linear(self.embedding, self.projection)).to(self.device)
        return encoder, head

    def fit(self, X) -> "SimCLR":
        """Pre-train on unlabelled images ``X``."""
        torch = require("torch")
        torch.manual_seed(self.seed)
        X = self._as_nchw(X)
        self._mean, self._std = float(X.mean()), float(X.std() + 1e-8)
        data = torch.from_numpy((X - self._mean) / self._std)
        self._encoder, self._head = self._build(torch, X.shape[1])
        params = list(self._encoder.parameters()) + list(self._head.parameters())
        optimizer = torch.optim.Adam(params, lr=self.lr)
        generator = torch.Generator().manual_seed(self.seed)
        self.loss_history_ = []
        for epoch in range(self.epochs):
            self._encoder.train()
            self._head.train()
            order = torch.randperm(len(data), generator=generator)
            total, count = 0.0, 0
            for start in range(0, len(data) - 1, self.batch_size):
                batch = data[order[start:start + self.batch_size]]
                if len(batch) < 2:
                    continue
                v1 = self.augment(batch, generator).to(self.device)
                v2 = self.augment(batch, generator).to(self.device)
                optimizer.zero_grad()
                loss = nt_xent_loss(self._head(self._encoder(v1)), self._head(self._encoder(v2)),
                                    self.temperature)
                loss.backward()
                optimizer.step()
                total += loss.item() * len(batch)
                count += len(batch)
            self.loss_history_.append(total / count)
            if self.verbose:
                print(f"epoch {epoch + 1}/{self.epochs} loss {self.loss_history_[-1]:.4f}")
        return self

    def encode(self, X) -> np.ndarray:
        """Encoder features (N, embedding), without the projection head."""
        if self._encoder is None:
            raise RuntimeError("Model not trained")
        torch = require("torch")
        data = torch.from_numpy((self._as_nchw(X) - self._mean) / self._std)
        self._encoder.eval()
        with torch.no_grad():
            out = [self._encoder(data[i:i + 256].to(self.device)).cpu()
                   for i in range(0, len(data), 256)]
        return torch.cat(out).numpy()

    def linear_probe(self, X_train, y_train, X_test, y_test) -> float:
        """Accuracy of logistic regression on the frozen features (the usual SSL evaluation)."""
        from sklearn.linear_model import LogisticRegression  # pylint: disable=import-outside-toplevel
        clf = LogisticRegression(max_iter=2000).fit(self.encode(X_train), y_train)
        return float(clf.score(self.encode(X_test), y_test))
