import logging

import blendshape_router as br

from foxyface.config.schemas.Config import Config
from foxyface.config.schemas.core.SmoothingConfig import SMOOTHING_PRESETS, SmoothingConfig, SmoothingLevel
from foxyface.config.schemas.core.enums.GeneralBlendShapeEnumConfig import GeneralBlendShapeEnumConfig
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.calibration.ResponseOption import FilterType, ResponseOption
from foxyface.stream.postprocessing.mixer.MixerRoute import MixerRoute
from foxyface.stream.router import RouterFrameEncoder

_logger = logging.getLogger(__name__)

_NO_ROTATION: br.Quaternion = br.Quaternion(0.0, 0.0, 0.0, 1.0)


def get_smoothing(config: Config, route: MixerRoute | None) -> SmoothingConfig | None:
    match route:
        case MixerRoute.MEDIA_PIPE:
            return config.media_pipe.smoothing
        case MixerRoute.MEDIA_PIPE_TONGUE:
            return config.media_pipe_tongue.smoothing
        case MixerRoute.BABBLE:
            return config.babble.smoothing
        case _:
            return None


class RouterChain:
    """Keeps the filters and the curves of a router, or of a calculator, in line with the config."""

    def __init__(self, target: br.Router | br.VrchatCalculator):
        self.__target = target
        self.__applied: dict[br.Parameter, tuple[SmoothingConfig | None, ResponseOption]] = {}

    def update(self, config: Config, routes: dict[GeneralBlendShapeEnum, MixerRoute]):
        response = config.processing.response
        for parameter in (*RouterFrameEncoder.NUMBERS, *RouterFrameEncoder.ROTATIONS):
            sources = RouterFrameEncoder.get_response_sources(parameter)
            keys = map(GeneralBlendShapeEnumConfig.from_original, sources)
            option = next((response[key] for key in keys if key in response), ResponseOption())

            route = next((routes[source] for source in sources if source in routes), None)
            smoothing = self.__get_effective_smoothing(get_smoothing(config, route))

            wanted = smoothing if option.filter is FilterType.COMMON else None, option
            if self.__applied.get(parameter) == wanted:
                continue  # A new chain forgets the previous values

            default = SMOOTHING_PRESETS[SmoothingLevel.LIGHT], ResponseOption()
            for smoothing, option in (wanted, (smoothing, ResponseOption()), default):
                try:
                    steps = self.__create_steps(parameter, smoothing, option)
                    break
                except (br.RouterErrorException, ValueError, TypeError) as e:  # The user can edit the file
                    _logger.warning(f"Wrong filter or curve of {parameter.name} in the config: {e}")
            else:
                steps = []
            self.__target.set_chain([parameter], steps)
            self.__applied[parameter] = wanted

    @staticmethod
    def __get_effective_smoothing(smoothing: SmoothingConfig | None) -> SmoothingConfig | None:
        if smoothing is None or smoothing.level is SmoothingLevel.OFF:
            return None
        return SMOOTHING_PRESETS.get(smoothing.level, smoothing)

    @staticmethod
    def __create_steps(parameter: br.Parameter, smoothing: SmoothingConfig | None,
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
            case _ if smoothing is None:
                steps = []
            case _ if is_rotation:
                steps = [br.Step.rotation_one_euro(smoothing.rotation_min_cutoff, smoothing.rotation_beta,
                                                   smoothing.rotation_derivative_cutoff)]
            case _ if smoothing.filter is FilterType.ONE_EURO:
                steps = [br.Step.one_euro(smoothing.min_cutoff, smoothing.beta, smoothing.derivative_cutoff)]
            case _:
                steps = [br.Step.noise_filter(smoothing.noise_threshold)]

        # The curve is the last one: it makes the noise different in different places, and a filter has one threshold
        if is_rotation:
            if option.gain != 1.0:
                steps.append(br.Step.rotation_calibration(_NO_ROTATION, option.gain))
        elif option.curve:
            steps.append(br.Step.curve([x for x, _ in option.curve], [y for _, y in option.curve]))
        return steps
