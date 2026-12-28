from foxyface.stream.core.StreamReadOnly import StreamReadOnly
from foxyface.stream.core.components.BufferStream import BufferStream
from foxyface.stream.core.components.SingleBufferStream import SingleBufferStream


class SingleReadStreamSplitter[T](StreamReadOnly[T]):
    def __init__(self, stream: StreamReadOnly[T], slave_buffer: BufferStream[T] | SingleBufferStream[T] | None = None):
        self.__stream: StreamReadOnly[T] = stream
        if slave_buffer is None:
            slave_buffer = SingleBufferStream[T]()
        self.__slave_buffer: BufferStream[T] | SingleBufferStream[T] = slave_buffer

    def get_slave_stream(self) -> StreamReadOnly[T]:
        return self.__slave_buffer

    def poll(self, timeout: float | None = None) -> T:
        if timeout is not None and timeout <= 0.0:
            raise TimeoutError()

        value = self.__stream.poll(timeout)
        self.__slave_buffer.put(value)

        return value

    def close(self):
        self.__slave_buffer.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
