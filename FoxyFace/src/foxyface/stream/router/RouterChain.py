import logging

import blendshape_router as br

from foxyface.config.schemas.Config import Config
from foxyface.config.schemas.core.RouterConfig import SmoothingLevel
from foxyface.config.schemas.core.enums.GeneralBlendShapeEnumConfig import GeneralBlendShapeEnumConfig
from foxyface.stream.postprocessing.calibration.ResponseOption import FilterType, ResponseOption
from foxyface.stream.router import RouterFrameEncoder

_logger = logging.getLogger(__name__)

_NO_ROTATION: br.Quaternion = br.Quaternion(0.0, 0.0, 0.0, 1.0)

_COMMON: dict[SmoothingLevel, tuple[list[br.Step], list[br.Step]]] = {  # For numbers and for rotations
    SmoothingLevel.OFF: ([], []),
    SmoothingLevel.LIGHT: ([br.Step.noise_filter(0.02)], [br.Step.rotation_one_euro(2.0, 0.5, 1.0)]),
    SmoothingLevel.STRONG: ([br.Step.noise_filter(0.05)], [br.Step.rotation_one_euro(0.7, 0.5, 1.0)]),
}


class RouterChain:
    """Keeps the filters and the curves of a router, or of a calculator, in line with the config."""

    def __init__(self, target: br.Router | br.VrchatCalculator):
        self.__target = target
        self.__applied: dict[br.Parameter, tuple[SmoothingLevel | None, ResponseOption]] = {}

    def update(self, config: Config):
        response = config.processing.response
        for parameter in (*RouterFrameEncoder.NUMBERS, *RouterFrameEncoder.ROTATIONS):
            sources = map(GeneralBlendShapeEnumConfig.from_original,
                          RouterFrameEncoder.get_response_sources(parameter))
            option = next((response[source] for source in sources if source in response), ResponseOption())

            wanted = config.router.smoothing if option.filter is FilterType.COMMON else None, option
            if self.__applied.get(parameter) == wanted:
                continue  # A new chain forgets the previous values

            try:
                steps = self.__create_steps(parameter, *wanted)
            except (br.RouterErrorException, ValueError, TypeError) as e:  # The user can edit the file
                _logger.warning(f"Wrong filter or curve of {parameter.name} in the config: {e}")
                steps = self.__create_steps(parameter, config.router.smoothing, ResponseOption())
            self.__target.set_chain([parameter], steps)
            self.__applied[parameter] = wanted

    @staticmethod
    def __create_steps(parameter: br.Parameter, smoothing: SmoothingLevel | None,
                       option: ResponseOption) -> list[br.Step]:
        is_rotation = parameter in RouterFrameEncoder.ROTATIONS

        match option.filter:
            case FilterType.OFF:
                steps = []
            case FilterType.NOISE if not is_rotation:
                steps = [br.Step.noise_filter(option.noise_threshold)]
            case FilterType.ONE_EURO:
                one_euro = br.Step.rotation_one_euro if is_rotation else br.Step.one_euro
                steps = [one_euro(option.min_cutoff, option.beta, option.derivative_cutoff)]
            case _:
                steps = list(_COMMON[smoothing or SmoothingLevel.OFF][is_rotation])

        # The curve is the last one: it makes the noise different in different places, and a filter has one threshold
        if is_rotation:
            if option.gain != 1.0:
                steps.append(br.Step.rotation_calibration(_NO_ROTATION, option.gain))
        elif option.curve:
            steps.append(br.Step.curve([x for x, _ in option.curve], [y for _, y in option.curve]))
        return steps
