from dataclasses import dataclass, field

from foxyface.config.schemas.core.enums.GeneralBlendShapeEnumConfig import GeneralBlendShapeEnumConfig
from foxyface.stream.postprocessing.calibration.BlendShapeOption import BlendShapeOption
from foxyface.stream.postprocessing.calibration.ResponseOption import ResponseOption
from foxyface.stream.postprocessing.mixer.MixerRoute import MixerRoute


@dataclass(slots=True)
class ProcessingConfig:
    source: dict[GeneralBlendShapeEnumConfig, MixerRoute] = field(
        default_factory=lambda: {GeneralBlendShapeEnumConfig.HeadX: MixerRoute.DISABLED})
    calibration: dict[GeneralBlendShapeEnumConfig, BlendShapeOption] = field(default_factory=dict)

    # Only the blend shapes that the user has changed. The key of a rotation is its first axis, see
    # RouterFrameEncoder.get_response_owner. Replace the dictionary, do not change it.
    response: dict[GeneralBlendShapeEnumConfig, ResponseOption] = field(default_factory=dict)
