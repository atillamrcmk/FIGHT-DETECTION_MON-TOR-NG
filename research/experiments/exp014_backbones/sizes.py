import json

import torch
from torchvision.models import (
    EfficientNet_B0_Weights,
    MobileNet_V3_Large_Weights,
    ResNet18_Weights,
    efficientnet_b0,
    mobilenet_v3_large,
    resnet18,
)

pairs = [
    ("efficientnet_b0", efficientnet_b0, EfficientNet_B0_Weights.IMAGENET1K_V1),
    ("mobilenet_v3_large", mobilenet_v3_large, MobileNet_V3_Large_Weights.IMAGENET1K_V1),
    ("resnet18", resnet18, ResNet18_Weights.IMAGENET1K_V1),
]
payload = {}
for name, factory, weights in pairs:
    model = factory(weights=weights)
    payload[name] = int(sum(p.numel() for p in model.parameters()))
print(json.dumps(payload))
