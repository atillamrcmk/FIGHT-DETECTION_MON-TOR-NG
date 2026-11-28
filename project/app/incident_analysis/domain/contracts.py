from __future__ import annotations

from typing import Any, Optional, Protocol


class PoseProvider(Protocol):
    model_id: str

    def detect(self, frame_bgr: Any) -> list[Any]:
        """Mevcut PoseDetection listesi döndürür. UI iş parçacığında çağrılmaz."""

    def close(self) -> None:
        ...


class TemporalActionModel(Protocol):
    """İleride VideoMAE, SlowFast veya iskelet modeli bağlanabilir.

    Bu sürümde kullanılmaz. predict sonucu hareket sınıfı olarak kayda geçmez.
    """

    model_id: str

    def available(self) -> bool:
        ...

    def predict(self, frames: list[Any]) -> Optional[dict[str, Any]]:
        ...


class NoTemporalActionModel:
    model_id = "none"

    def available(self) -> bool:
        return False

    def predict(self, frames: list[Any]) -> Optional[dict[str, Any]]:
        return None
