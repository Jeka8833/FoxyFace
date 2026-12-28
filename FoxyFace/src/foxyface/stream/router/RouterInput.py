from itertools import chain

import blendshape_router as br

from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.frames.BlendShapesFrame import BlendShapesFrame
from foxyface.stream.router import RouterFrameEncoder

_NO_DATA_TIMEOUT_NS: int = 1_000_000_000


class RouterInput:
    def __init__(self, target: br.Router | br.VrchatCalculator):
        self.__target = target
        self.__submit = target.submit_at if isinstance(target, br.Router) else target.calculate_at

        self.__sources: dict[tuple[br.Parameter, ...], int] = {}
        self.__last_seen: dict[br.Parameter, int] = {}

    def submit(self, frame: BlendShapesFrame[GeneralBlendShapeEnum], with_slant: bool) -> br.CalculatedFrame | None:
        values = RouterFrameEncoder.encode(frame.blend_shapes, with_slant)
        if not values:
            return None

        parameters = tuple(values)
        source = self.__sources.get(parameters)
        if source is None:
            source = self.__sources[parameters] = self.__target.add_source(list(parameters))

        result = self.__submit(source, frame.timestamp_ns, list(chain.from_iterable(values.values())))

        self.__last_seen.update(dict.fromkeys(parameters, frame.timestamp_ns))
        self.__clear_lost(frame.timestamp_ns)

        return result

    def __clear_lost(self, current_time: int):
        lost = [parameter for parameter, seen in self.__last_seen.items()
                if current_time - seen > _NO_DATA_TIMEOUT_NS]
        if lost:
            self.__target.clear(lost)
            for parameter in lost:
                del self.__last_seen[parameter]
