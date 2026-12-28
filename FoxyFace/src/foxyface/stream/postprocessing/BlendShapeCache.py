import time

from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.frames.BlendShapesFrame import BlendShapesFrame


class BlendShapeCache:
    def __init__(self, ttl: float = 1.0):
        """
        Args:
            ttl: The time-to-live in seconds. Blend shape values older than this
                 (based on their source frame's timestamp) will be dropped.
        """
        if ttl < 0.0:
            raise ValueError("ttl cannot be negative")

        self.__ttl_nanos: int = int(ttl * 1_000_000_000)

        self.__values: dict[GeneralBlendShapeEnum, tuple[float, int]] = {}

    def put(self, frame: BlendShapesFrame[GeneralBlendShapeEnum]) -> None:
        for key, value in frame.blend_shapes.items():
            self.__values[key] = (value, frame.timestamp_ns)

    def get(self) -> dict[GeneralBlendShapeEnum, float]:
        oldest = time.perf_counter_ns() - self.__ttl_nanos
        self.__values = {key: value for key, value in self.__values.items() if value[1] >= oldest}

        return {key: value for key, (value, _) in self.__values.items()}
