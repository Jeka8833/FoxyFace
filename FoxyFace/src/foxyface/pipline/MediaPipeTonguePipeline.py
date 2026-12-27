import logging
from typing import Any, Callable

from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.ConfigUpdateListener import ConfigUpdateListener
from foxyface.config.schemas.Config import Config
from foxyface.pipline.MediaPipePipeline import MediaPipePipeline
from foxyface.stream.core.StreamWriteOnly import StreamWriteOnly
from foxyface.stream.core.components.SingleBufferStream import SingleBufferStream
from foxyface.stream.mediapipe.face.core.MediaPipeFrame import MediaPipeFrame
from foxyface.stream.mediapipe.tongue.MediaPipeTongueBlendshapeEnum import MediaPipeTongueBlendshapeEnum
from foxyface.stream.mediapipe.tongue.MediaPipeTongueProcess import Status
from foxyface.stream.mediapipe.tongue.MediaPipeTongueStream import MediaPipeTongueStream
from foxyface.stream.mediapipe.tongue.image_processing.MediaPipeTongueImageProcessing import \
    MediaPipeTongueImageProcessing
from foxyface.stream.mediapipe.tongue.image_processing.MediaPipeTonguePreview import MediaPipeTonguePreview
from foxyface.stream.mediapipe.tongue.image_processing.MediaPipeTongueProcessingOptions import \
    MediaPipeTongueProcessingOptions
from foxyface.stream.postprocessing.filter.BlendShapesOneEuroFilter import BlendShapesOneEuroFilter
from foxyface.stream.postprocessing.filter.BlendShapesOneEuroFilterOptions import BlendShapesOneEuroFilterOptions
from foxyface.stream.postprocessing.frames.BlendShapesFrame import BlendShapesFrame

_logger = logging.getLogger(__name__)


class MediaPipeTonguePipeline:
    def __init__(self, config_manager: ConfigManager, media_pipe_pipeline: MediaPipePipeline):
        self.__config_manager: ConfigManager = config_manager
        self.__media_pipe_pipeline: MediaPipePipeline = media_pipe_pipeline

        self.__buffer = SingleBufferStream[MediaPipeFrame]()
        self.__media_pipe_pipeline.register_stream(self.__buffer)

        self.__processing_options = MediaPipeTongueProcessingOptions()
        processed_stream = MediaPipeTongueImageProcessing(self.__buffer, self.__processing_options)
        self.__stream = MediaPipeTongueStream(processed_stream, 1.0)

        self.__filter_processing_options = BlendShapesOneEuroFilterOptions()
        self.__media_pipe_tongue_stream = BlendShapesOneEuroFilter[MediaPipeTongueBlendshapeEnum](
            self.__filter_processing_options)
        self.__stream.register_stream(self.__media_pipe_tongue_stream)

        self.__enabled_listener: ConfigUpdateListener = self.__register_change_enabled()
        self.__processing_options_listener: ConfigUpdateListener = self.__register_change_processing_options()
        self.__media_pipe_tongue_loader_options_listener: ConfigUpdateListener = self.__register_change_model_options()
        self.__filter_processing_options_listener: ConfigUpdateListener = self.__register_change_filter_processing_options()

        self.__preview_window: MediaPipeTonguePreview | None = None

    def register_stream(self, stream: StreamWriteOnly[BlendShapesFrame[MediaPipeTongueBlendshapeEnum]]) -> None:
        self.__media_pipe_tongue_stream.register_stream(stream)

    def unregister_stream(self, stream: StreamWriteOnly[BlendShapesFrame[MediaPipeTongueBlendshapeEnum]]) -> None:
        self.__media_pipe_tongue_stream.unregister_stream(stream)

    def trigger_view_preview(self):
        if self.__preview_window is None or self.__preview_window.is_closed():
            self.__preview_window = MediaPipeTonguePreview(self.__media_pipe_pipeline, self.__processing_options)
        else:
            self.__preview_window.close()

    @property
    def process_status(self) -> Status:
        return self.__stream.process_status

    def set_status_listener(self, listener: Callable[[], None]) -> None:
        self.__stream.set_status_listener(listener)

    def close(self):
        if self.__preview_window is not None:
            self.__preview_window.close()

        self.__enabled_listener.unregister()
        self.__processing_options_listener.unregister()
        self.__media_pipe_tongue_loader_options_listener.unregister()
        self.__filter_processing_options_listener.unregister()

        self.__media_pipe_pipeline.unregister_stream(self.__buffer)
        self.__stream.unregister_stream(self.__media_pipe_tongue_stream)

        self.__stream.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __register_change_processing_options(self) -> ConfigUpdateListener:
        watch_array: list[Callable[[Config], Any]] = [lambda config: config.media_pipe_tongue.padding_x,
                                                      lambda config: config.media_pipe_tongue.padding_top,
                                                      lambda config: config.media_pipe_tongue.padding_bottom]

        return self.__config_manager.create_update_listener(self.__update_processing_options, watch_array, True)

    def __update_processing_options(self, config_manager: ConfigManager):
        self.__processing_options.padding_x = config_manager.config.media_pipe_tongue.padding_x
        self.__processing_options.padding_top = config_manager.config.media_pipe_tongue.padding_top
        self.__processing_options.padding_bottom = config_manager.config.media_pipe_tongue.padding_bottom

    def __register_change_filter_processing_options(self) -> ConfigUpdateListener:
        watch_array: list[Callable[[Config], Any]] = [lambda config: config.media_pipe_tongue.mincutoff,
                                                      lambda config: config.media_pipe_tongue.beta,
                                                      lambda config: config.media_pipe_tongue.dcutoff]

        return self.__config_manager.create_update_listener(self.__update_filter_processing_options, watch_array, True)

    def __update_filter_processing_options(self, config_manager: ConfigManager):
        self.__filter_processing_options.mincutoff = config_manager.config.media_pipe_tongue.mincutoff
        self.__filter_processing_options.beta = config_manager.config.media_pipe_tongue.beta
        self.__filter_processing_options.dcutoff = config_manager.config.media_pipe_tongue.dcutoff

        self.__media_pipe_tongue_stream.recreate()

    def __register_change_enabled(self) -> ConfigUpdateListener:
        watch_array: list[Callable[[Config], Any]] = [lambda config: config.media_pipe_tongue.enabled]

        return self.__config_manager.create_update_listener(self.__update_enabled, watch_array, True)

    def __update_enabled(self, config_manager: ConfigManager):
        if config_manager.config.media_pipe_tongue.enabled:
            self.__media_pipe_pipeline.register_stream(self.__buffer)
        else:
            self.__media_pipe_pipeline.unregister_stream(self.__buffer)

    def __register_change_model_options(self) -> ConfigUpdateListener:
        watch_array: list[Callable[[Config], Any]] = [lambda config: config.media_pipe_tongue.provider,
                                                      lambda config: config.media_pipe_tongue.intra_op_num_threads,
                                                      lambda config: config.media_pipe_tongue.allow_spinning,
                                                      lambda config: config.media_pipe_tongue.device_id]

        return self.__config_manager.create_update_listener(self.__update_model_options, watch_array, True)

    def __update_model_options(self, config_manager: ConfigManager):
        try:
            self.__stream.load_model(
                config_manager.config.media_pipe_tongue.provider,
                config_manager.config.media_pipe_tongue.intra_op_num_threads,
                config_manager.config.media_pipe_tongue.allow_spinning,
                config_manager.config.media_pipe_tongue.device_id
            )
        except Exception:
            _logger.warning("Failed to send model config to tongue worker", exc_info=True, stack_info=True)
