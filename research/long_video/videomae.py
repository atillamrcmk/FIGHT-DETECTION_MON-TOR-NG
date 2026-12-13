"""VideoMAE V2 ViT-B/16 (Kinetics-710, dev modelden damıtılmış) özellik çıkarıcısı.

Ağırlık: OpenGVLab/VideoMAE2 `distill/vit_b_k710_dl_from_giant.pth`, kart lisansı Apache-2.0.
Yapı makaledeki ViT tanımından yazıldı. Yazarların uzak kodu çalıştırılmaz.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional

WEIGHT = Path(__file__).resolve().parent / "weights" / "videomae_b_k710.pth"
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
FRAMES, SIDE = 16, 224


class Attention(nn.Module):
    def __init__(self, width: int, heads: int) -> None:
        super().__init__()
        self.heads = heads
        self.qkv = nn.Linear(width, width * 3, bias=False)
        self.q_bias = nn.Parameter(torch.zeros(width))
        self.v_bias = nn.Parameter(torch.zeros(width))
        self.proj = nn.Linear(width, width)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        count, tokens, width = x.shape
        bias = torch.cat((self.q_bias, torch.zeros_like(self.v_bias), self.v_bias))
        q, k, v = functional.linear(x, self.qkv.weight, bias).reshape(count, tokens, 3, self.heads, -1).permute(2, 0, 3, 1, 4)
        return self.proj(functional.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(count, tokens, width))


class Block(nn.Module):
    def __init__(self, width: int, heads: int) -> None:
        super().__init__()
        self.norm1 = nn.LayerNorm(width, eps=1e-6)
        self.attn = Attention(width, heads)
        self.norm2 = nn.LayerNorm(width, eps=1e-6)
        self.mlp = nn.ModuleDict({"fc1": nn.Linear(width, width * 4), "fc2": nn.Linear(width * 4, width)})

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.norm1(x))
        return x + self.mlp["fc2"](functional.gelu(self.mlp["fc1"](self.norm2(x))))


def _positions(count: int, width: int) -> torch.Tensor:
    angle = np.arange(count)[:, None] / np.power(10000, 2 * (np.arange(width) // 2) / width)[None]
    angle[:, 0::2], angle[:, 1::2] = np.sin(angle[:, 0::2]), np.cos(angle[:, 1::2])
    return torch.tensor(angle, dtype=torch.float32)[None]


class VideoMae(nn.Module):
    """Girdi (N, 3, 16, 224, 224). `forward` 768 boyutlu özellik, `classify` 710 sınıf skoru verir."""

    def __init__(self, width: int = 768, depth: int = 12, heads: int = 12) -> None:
        super().__init__()
        self.patch_embed = nn.ModuleDict({"proj": nn.Conv3d(3, width, (2, 16, 16), (2, 16, 16))})
        self.blocks = nn.ModuleList(Block(width, heads) for _ in range(depth))
        self.fc_norm = nn.LayerNorm(width, eps=1e-6)
        self.head = nn.Linear(width, 710)
        self.register_buffer("positions", _positions(FRAMES // 2 * (SIDE // 16) ** 2, width), persistent=False)

    def forward(self, clip: torch.Tensor) -> torch.Tensor:
        x = self.patch_embed["proj"](clip).flatten(2).transpose(1, 2) + self.positions
        for block in self.blocks:
            x = block(x)
        return self.fc_norm(x.mean(1))

    def classify(self, clip: torch.Tensor) -> torch.Tensor:
        return self.head(self(clip))


def load(device: torch.device) -> VideoMae:
    if not WEIGHT.is_file():
        raise FileNotFoundError(f"VideoMAE ağırlığı yok: {WEIGHT}. İndirme adresi README_TR.md dosyasındadır.")
    model = VideoMae()
    model.load_state_dict(torch.load(WEIGHT, map_location="cpu", weights_only=True)["module"])
    return model.to(device).eval().requires_grad_(False)
