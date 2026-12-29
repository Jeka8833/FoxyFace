import multiprocessing


def show_splash():
    import logging
    import sys
    from foxyface.LoggerManager import LoggerManager
    from PySide6.QtWidgets import QApplication, QSplashScreen
    from foxyface.ui import UiImageUtil, UiStyleUtil

    LoggerManager.init(logging.DEBUG if '--debug' in sys.argv else logging.INFO)

    app = QApplication(sys.argv)
    UiImageUtil.allow_change_windows_icon()
    UiStyleUtil.apply_style(app)

    icon = UiImageUtil.get_window_icon()
    if icon is not None:
        splash = QSplashScreen(icon)
        splash.show()
        app.processEvents()
    else:
        splash = None
    return app, splash


def initialize_and_run(app, splash, close_handler):
    # Try to load ONNX runtime or crash
    # noinspection PyUnusedImports
    import foxyface.util.OnnxUtil

    from pathlib import Path
    import logging
    from foxyface.AppConstants import AppConstants
    from foxyface.UpdateChecker import UpdateChecker
    from foxyface.autorun.SteamAutoRun import SteamAutoRun
    from foxyface.ui.windows.MainWindow import MainWindow
    from foxyface.pipline.calibration.AutoCalibrationEndpoint import AutoCalibrationEndpoint
    from foxyface.pipline.BabblePipeline import BabblePipeline
    from foxyface.pipline.CameraPipeline import CameraPipeline
    from foxyface.pipline.MediaPipeTonguePipeline import MediaPipeTonguePipeline
    from foxyface.pipline.MediaPipePipeline import MediaPipePipeline
    from foxyface.pipline.RouterPipeline import RouterPipeline
    from foxyface.pipline.ProcessingPipeline import ProcessingPipeline
    from foxyface.config.AvatarConfigManager import AvatarConfigManager
    from foxyface.config.ConfigManager import ConfigManager
    import sys

    logger = logging.getLogger(__name__)

    class RunMainStream:
        def __init__(self, splash_screen=None):
            logger.info(f"Hello, I'm FoxyFace {str(AppConstants.VERSION)}")
            self.__config_manager = ConfigManager(Path("configs") / "config.json")
            self.__config_manager.load(wait=True)

            self.__camera_pipeline = CameraPipeline(self.__config_manager)
            logger.info(f"Available camera backends: {self.__camera_pipeline.get_camera_list.backends.values()}")

            self.__media_pipe_pipeline = MediaPipePipeline(self.__config_manager, self.__camera_pipeline)
            self.__media_pipe_tongue_pipeline = MediaPipeTonguePipeline(
                self.__config_manager,
                self.__media_pipe_pipeline
            )
            self.__babble_pipeline = BabblePipeline(self.__config_manager, self.__media_pipe_pipeline)
            self.__processing_pipeline = ProcessingPipeline(
                self.__config_manager,
                self.__media_pipe_pipeline,
                self.__media_pipe_tongue_pipeline,
                self.__babble_pipeline
            )
            self.__router_pipeline = RouterPipeline(
                self.__config_manager,
                AvatarConfigManager(Path("configs") / "vrchat"),
                self.__processing_pipeline
            )
            self.__auto_calibration_endpoint = AutoCalibrationEndpoint(
                self.__config_manager,
                self.__media_pipe_pipeline,
                self.__processing_pipeline
            )
            self.__steam_auto_run = SteamAutoRun(self.__config_manager)
            self.__main_window = MainWindow(
                self.__config_manager,
                self.__camera_pipeline,
                self.__media_pipe_pipeline,
                self.__media_pipe_tongue_pipeline,
                self.__babble_pipeline,
                self.__processing_pipeline,
                self.__router_pipeline,
                self.__auto_calibration_endpoint,
                self.__steam_auto_run
            )

            if splash_screen is not None:
                splash_screen.finish(self.__main_window)

            self.__update_checker = UpdateChecker(self.__config_manager, self.__main_window)
            self.__steam_auto_run.run()
            self.__update_checker.startup_check()

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            self.__config_manager.close()
            self.__babble_pipeline.close()
            self.__media_pipe_pipeline.close()
            self.__media_pipe_tongue_pipeline.close()
            self.__camera_pipeline.close()
            self.__processing_pipeline.close()
            self.__router_pipeline.close()
            self.__auto_calibration_endpoint.close()
            self.__update_checker.close()
            self.__steam_auto_run.close()

    with RunMainStream(splash):
        close_handler.try_close()

        sys.exit(app.exec())


def init_sigint():
    import logging
    import signal
    import sys
    from PySide6.QtWidgets import QApplication

    logger = logging.getLogger(__name__)

    class SigintHandler:
        def __init__(self):
            self.__is_closing = False

            signal.signal(signal.SIGINT, self._handle_signal)
            signal.signal(signal.SIGTERM, self._handle_signal)

        def _handle_signal(self, signum, frame):
            self.__is_closing = True
            logger.info(f"Received signal {signum}, initiating shutdown...")

            app = QApplication.instance()
            if app is not None:
                app.quit()
            else:
                sys.exit(0)

        def try_close(self):
            if self.__is_closing:
                logger.info("Shutdown already requested, exiting before exec...")

                sys.exit(0)

    return SigintHandler()


def main():
    multiprocessing.freeze_support()

    close_handler = init_sigint()

    app_instance, splash_instance = show_splash()  # Must be without any heavy imports, danke

    close_handler.try_close()

    initialize_and_run(app_instance, splash_instance, close_handler)
