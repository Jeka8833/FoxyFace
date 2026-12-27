import blendshape_router as br

from foxyface.config.schemas.Config import Config
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.frames.BlendShapesFrame import BlendShapesFrame
from foxyface.stream.router import RouterFrameEncoder
from foxyface.stream.router.RouterChain import RouterChain

_ADDRESS: str = "/avatar/parameters/"

_ROTATIONS: dict[GeneralBlendShapeEnum, br.Output] = {
    GeneralBlendShapeEnum.HeadPitch: br.Output.VRC_V2_HEAD_PITCH,
    GeneralBlendShapeEnum.HeadRoll: br.Output.VRC_V2_HEAD_ROLL,
    GeneralBlendShapeEnum.HeadYaw: br.Output.VRC_V2_HEAD_YAW,
    GeneralBlendShapeEnum.EyeXLeft: br.Output.VRC_V2_EYE_LEFT_X,
    GeneralBlendShapeEnum.EyeYLeft: br.Output.VRC_V2_EYE_LEFT_Y,
    GeneralBlendShapeEnum.EyeXRight: br.Output.VRC_V2_EYE_RIGHT_X,
    GeneralBlendShapeEnum.EyeYRight: br.Output.VRC_V2_EYE_RIGHT_Y,
}


def _get_outputs() -> dict[GeneralBlendShapeEnum, br.Output]:
    """For every blend shape an output that repeats it."""
    outputs: dict[br.Parameter, br.Output] = {}
    for output in br.Output:
        if output.name.startswith("VRC_V2_"):
            info = br.output_info(output)
            if len(info.upper) == 1 and info.lower in ([], info.upper):
                outputs.setdefault(info.upper[0], output)

    result = dict(_ROTATIONS)
    for parameter in RouterFrameEncoder.NUMBERS:
        for source in RouterFrameEncoder.get_response_sources(parameter):
            result.setdefault(source, outputs[parameter])
    return result


class ResponsePreview:
    """
    Calculates what the programs get after the filters and the curves.

    The router does not show the numbers after its filters. This is the same calculation of the library for an avatar
    that has a parameter for every blend shape, and without the network.
    """

    def __init__(self):
        self.__outputs = _get_outputs()

        self.__calculator = br.VrchatCalculator()
        self.__calculator.set_avatar(
            [br.AvatarParameter(_ADDRESS + br.output_info(output).name, br.OscType.FLOAT32)
             for output in dict.fromkeys(self.__outputs.values())],
            br.ConnectionConfig.defaults().with_mode(br.SolverMode.GRAPH))
        self.__places = {parameter.output: i for i, parameter in enumerate(self.__calculator.parameters())}

        self.__numbers = self.__calculator.add_source(list(RouterFrameEncoder.NUMBERS))
        self.__rotations = {parameter: self.__calculator.add_source([parameter])
                            for parameter in RouterFrameEncoder.ROTATIONS}
        self.__chain = RouterChain(self.__calculator)
        self.__last_time = 0

    def calculate(self, frame: BlendShapesFrame[GeneralBlendShapeEnum],
                  config: Config) -> dict[GeneralBlendShapeEnum, float]:
        self.__chain.update(config)

        # The trackers can finish out of order, but the time must grow
        self.__last_time = max(self.__last_time + 1, frame.timestamp_ns)
        encoded = RouterFrameEncoder.encode(frame.blend_shapes, with_slant=False)
        for parameter, rotation in encoded.rotations.items():
            if rotation is None:
                self.__calculator.clear([parameter])
            else:
                self.__calculator.calculate_at(self.__rotations[parameter], self.__last_time, rotation)
        values = self.__calculator.calculate_at(self.__numbers, self.__last_time, encoded.numbers).values

        return {shape: values[self.__places[self.__outputs[shape]]] for shape in frame.blend_shapes
                if shape in self.__outputs}
