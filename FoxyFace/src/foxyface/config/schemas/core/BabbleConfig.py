from dataclasses import dataclass, field, replace

from foxyface.config.schemas.core.SmoothingConfig import SMOOTHING_PRESETS, SmoothingConfig, SmoothingLevel


@dataclass(slots=True)
class BabbleConfig:
    enabled: bool = True

    model_path: str = ""

    provider: str | None = None
    device_id: int = 0
    intra_op_num_threads: int = 1
    allow_spinning: bool = False

    max_head_rotation_x: float = 30
    max_head_rotation_y: float = 50

    smoothing: SmoothingConfig = field(
        default_factory=lambda: replace(SMOOTHING_PRESETS[SmoothingLevel.STRONG]))
