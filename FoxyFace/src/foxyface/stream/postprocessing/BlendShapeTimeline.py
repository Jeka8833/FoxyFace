import time

from foxyface.stream.core.StreamReadOnly import StreamReadOnly
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.frames.BlendShapesFrame import BlendShapesFrame


class BlendShapeTimeline(StreamReadOnly[BlendShapesFrame[GeneralBlendShapeEnum]]):
    def __init__(self, stream: StreamReadOnly[BlendShapesFrame[GeneralBlendShapeEnum]], ttl: float = 1.0):
        if ttl < 0.0:
            raise ValueError("ttl cannot be negative")

        self.__stream: StreamReadOnly[BlendShapesFrame[GeneralBlendShapeEnum]] = stream
        self.__ttl_nanos: int = int(ttl * 1_000_000_000)

        self.__last_time_ns: int = 0
        self.__latency_ns: int = 0

    def poll(self, timeout: float | None = None) -> BlendShapesFrame[GeneralBlendShapeEnum]:
        frame = self.__stream.poll(timeout)

        current_time = time.perf_counter_ns()
        latency = current_time - frame.timestamp_ns
        if latency > self.__ttl_nanos or not frame.blend_shapes:
            return BlendShapesFrame({}, frame.timestamp_ns)

        if frame.timestamp_ns > self.__last_time_ns:
            self.__last_time_ns = frame.timestamp_ns
            self.__latency_ns = latency
        else:
            self.__last_time_ns = max(self.__last_time_ns + 1, current_time - self.__latency_ns)

        return BlendShapesFrame(frame.blend_shapes, self.__last_time_ns)
