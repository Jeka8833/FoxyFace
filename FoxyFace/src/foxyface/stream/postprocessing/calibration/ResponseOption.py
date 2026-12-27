from dataclasses import dataclass, field
from enum import StrEnum, unique


@unique
class FilterType(StrEnum):
    COMMON = "Common"  # The smoothing that is selected in the Output window
    OFF = "Off"
    NOISE = "Noise Filter"
    ONE_EURO = "One Euro"

    @classmethod
    def _missing_(cls, value: object):
        return cls.COMMON


@dataclass(slots=True)
class ResponseOption:
    """
    What happens with a blend shape after the calibration: first the filter, then the curve.

    The config is read in other threads, so replace the object, do not change it.
    """
    filter: FilterType = FilterType.COMMON
    noise_threshold: float = 0.02
    min_cutoff: float = 1.0
    beta: float = 0.5
    derivative_cutoff: float = 1.0

    # Points [input, output]. Empty: a straight line. A rotation has no curve
    curve: list[list[float]] = field(default_factory=list)
    # Only for a rotation
    gain: float = 1.0
