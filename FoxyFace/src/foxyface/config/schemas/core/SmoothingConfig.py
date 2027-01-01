from dataclasses import dataclass
from enum import StrEnum, unique

from foxyface.stream.postprocessing.calibration.ResponseOption import FilterType


@unique
class SmoothingLevel(StrEnum):
    OFF = "Off"
    LIGHT = "Light"
    STRONG = "Strong"
    CUSTOM = "Custom"

    @classmethod
    def _missing_(cls, value: object):
        return cls.LIGHT


@dataclass(slots=True)
class SmoothingConfig:
    level: SmoothingLevel = SmoothingLevel.LIGHT

    filter: FilterType = FilterType.NOISE
    noise_threshold: float = 0.02
    min_cutoff: float = 1.0
    beta: float = 0.5
    derivative_cutoff: float = 1.0

    rotation_min_cutoff: float = 2.0
    rotation_beta: float = 0.5
    rotation_derivative_cutoff: float = 1.0


SMOOTHING_PRESETS: dict[SmoothingLevel, SmoothingConfig] = {
    SmoothingLevel.LIGHT: SmoothingConfig(),
    SmoothingLevel.STRONG: SmoothingConfig(level=SmoothingLevel.STRONG, noise_threshold=0.05, rotation_min_cutoff=0.7),
}
