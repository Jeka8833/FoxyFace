import logging

from packaging.version import Version

from foxyface.AppConstants import AppConstants
from foxyface.autorun.RunStrategyEnum import RunStrategyEnum
from foxyface.config.schemas.Config import Config
from foxyface.config.schemas.core.AutoRunConfig import AutoRunAppConfig, AutoRunConfig

_logger = logging.getLogger(__name__)


class ConfigMigrationManager:
    @staticmethod
    def try_migrate(config: Config):
        try:
            ConfigMigrationManager.__migrate_auto_run(config.auto_run)

            version = Version(config.file_version)

            if version < AppConstants.VERSION:
                config.file_version = str(AppConstants.VERSION)

                ConfigMigrationManager.__migrate(config, version)
        except Exception:
            _logger.warning("Failed to migrate config", exc_info=True, stack_info=True)

    @staticmethod
    def __migrate_auto_run(auto_run: AutoRunConfig):
        apps = []
        for name, steam_id, strategy, path in (
                ("VRChat", 438100, auto_run.vrchat_strategy, auto_run.vrchat_path.strip()),
                ("VRCFaceTracking", 3329480, auto_run.vrcft_strategy, auto_run.vrcft_path.strip())):
            if strategy is RunStrategyEnum.USING_STEAM:
                apps.append(AutoRunAppConfig(name, steam_id=steam_id))
            elif strategy is RunStrategyEnum.USING_PATH and path:
                apps.append(AutoRunAppConfig(name, path=path))

        auto_run.vrchat_strategy = auto_run.vrcft_strategy = RunStrategyEnum.DISABLED
        auto_run.apps = [*auto_run.apps, *(app for app in apps if app not in auto_run.apps)]

    @staticmethod
    def __migrate(config: Config, version: Version):
        # if version < Version("1.0.0.0"):
        #    pass
        pass
