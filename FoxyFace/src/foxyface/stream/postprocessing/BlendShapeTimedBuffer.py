from foxyface.stream.core.StreamReadOnly import StreamReadOnly
from foxyface.stream.postprocessing.BlendShapeCache import BlendShapeCache
from foxyface.stream.postprocessing.GeneralBlendShapeEnum import GeneralBlendShapeEnum
from foxyface.stream.postprocessing.frames.BlendShapesFrame import BlendShapesFrame


class BlendShapeTimedBuffer(StreamReadOnly[BlendShapesFrame[GeneralBlendShapeEnum]]):
    def __init__(self, stream: StreamReadOnly[BlendShapesFrame[GeneralBlendShapeEnum]], ttl: float = 1.0):
        """
        Initializes the buffer.

        Args:
            stream: The underlying stream of BlendShapesFrame objects.
            ttl: The time-to-live in seconds. Blend shape values older than this
                 (based on their source frame's timestamp) will be dropped.
        """
        self.__stream: StreamReadOnly[BlendShapesFrame[GeneralBlendShapeEnum]] = stream
        self.__cache: BlendShapeCache = BlendShapeCache(ttl)

    def poll(self, timeout: float | None = None) -> BlendShapesFrame[GeneralBlendShapeEnum]:
        frame = self.__stream.poll(timeout=timeout)
        self.__cache.put(frame)

        return BlendShapesFrame(self.__cache.get(), frame.timestamp_ns)
