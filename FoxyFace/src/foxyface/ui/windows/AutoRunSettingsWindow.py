import logging
import sys
from pathlib import Path

from PySide6.QtCore import QFileInfo, QTimer, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QFileDialog, QFileIconProvider, QFrame, QHBoxLayout, QLabel, QMenu, QPushButton,
                               QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

from foxyface.autorun import DesktopEntry, SteamApps
from foxyface.autorun.SteamAutoRun import SteamAutoRun
from foxyface.config.ConfigManager import ConfigManager
from foxyface.config.schemas.core.AutoRunConfig import AutoRunAppConfig
from foxyface.ui.FoxyWindow import FoxyWindow
from foxyface.ui.widgets.ProgramCard import Card

_logger = logging.getLogger(__name__)

_ICON_SIZE: int = 32
_FILE_FILTER: str = ("Apps (*.exe *.lnk *.url *.bat *.cmd);;All files (*)" if sys.platform == "win32" else
                     "All files (*)")
_APPS_DIRECTORY: str = {"darwin": "/Applications", "linux": "/usr/share/applications"}.get(sys.platform, "")


class _ElidedLabel(QLabel):
    def __init__(self, text: str):
        super().__init__(text, textFormat=Qt.TextFormat.PlainText)

        self.__text = text
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def resizeEvent(self, event, /):
        super().resizeEvent(event)

        text = self.fontMetrics().elidedText(self.__text, Qt.TextElideMode.ElideMiddle, self.width())
        self.setText(text)
        self.setToolTip(self.__text if text != self.__text else "")


class AutoRunSettingsWindow(FoxyWindow):
    def __init__(self, config_manager: ConfigManager, steam_auto_run: SteamAutoRun):
        super().__init__()

        self.__config_manager = config_manager
        self.__steam_auto_run = steam_auto_run

        self.__icon_provider = QFileIconProvider()
        self.__error_labels: dict[AutoRunAppConfig, QLabel] = {}

        self.setWindowTitle("Start Apps Automatically")
        self.resize(420, 360)

        title_lb = QLabel("Start together with the FoxyFace app", wordWrap=True)
        title_lb.setStyleSheet("font-size: 14pt")
        header = QHBoxLayout()
        header.addWidget(title_lb, 1)
        header.addWidget(self.help_button, alignment=Qt.AlignmentFlag.AlignTop)

        self.__hint_lb = QLabel(wordWrap=True)

        apps = QWidget()
        apps_layout = QVBoxLayout(apps)
        apps_layout.setContentsMargins(0, 0, 0, 0)
        self.__cards_layout = QVBoxLayout()
        self.__cards_layout.setSpacing(8)
        apps_layout.addLayout(self.__cards_layout)
        apps_layout.addStretch(1)
        scroll = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(apps)

        self.__add_menu = QMenu(self)
        self.__add_menu.aboutToShow.connect(self.__fill_add_menu)
        add_btn = QPushButton("Add App")
        add_btn.setMenu(self.__add_menu)
        self.__start_btn = QPushButton("Start Now")
        self.__start_btn.clicked.connect(self.__steam_auto_run.run)
        footer = QHBoxLayout()
        footer.addWidget(add_btn)
        footer.addStretch(1)
        footer.addWidget(self.__start_btn)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        layout.addLayout(header)
        layout.addWidget(self.__hint_lb)
        layout.addWidget(scroll, 1)
        layout.addLayout(footer)
        self.setCentralWidget(content)

        self.__show_apps()

        self.__timer = QTimer(self, interval=1000, timerType=Qt.TimerType.VeryCoarseTimer)
        self.__timer.timeout.connect(self.__show_errors)
        self.__timer.start()

        self.show()

    def closeEvent(self, event, /):
        super().closeEvent(event)

        self.__timer.stop()

    def __show_apps(self):
        while (item := self.__cards_layout.takeAt(0)) is not None:
            item.widget().hide()
            item.widget().deleteLater()
        self.__error_labels.clear()

        apps = self.__config_manager.config.auto_run.apps
        for app in apps:
            self.__cards_layout.addWidget(self.__create_card(app))
        self.__show_errors()

        self.__start_btn.setVisible(bool(apps))
        self.__hint_lb.setText("These apps start every time you open the FoxyFace app." if apps else
                               "Nothing is added yet. Press \"Add App\" and choose what to start.")

    def __create_card(self, app: AutoRunAppConfig) -> Card:
        icon_lb = QLabel()
        icon_lb.setPixmap(self.__get_icon(app).pixmap(_ICON_SIZE, _ICON_SIZE))
        icon_lb.setFixedSize(_ICON_SIZE, _ICON_SIZE)

        name_lb = _ElidedLabel(app.name)
        name_lb.setStyleSheet("font-weight: bold")
        source_lb = _ElidedLabel(self.__get_source(app))
        error_lb = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        error_lb.setStyleSheet("color: #d03030")
        self.__error_labels[app] = error_lb

        remove_btn = QPushButton("Remove")
        remove_btn.clicked.connect(lambda: self.__remove(app))

        text = QVBoxLayout()
        for label in (name_lb, source_lb, error_lb):
            text.addWidget(label)

        card = Card()
        layout = QHBoxLayout(card)
        layout.addWidget(icon_lb)
        layout.addLayout(text, 1)
        layout.addWidget(remove_btn)
        return card

    def __show_errors(self):
        for app, label in self.__error_labels.items():
            error = self.__steam_auto_run.get_error(app)
            label.setText(error or "")
            label.setVisible(error is not None)

    def __fill_add_menu(self):
        self.__add_menu.clear()

        added = {app.steam_id for app in self.__config_manager.config.auto_run.apps}
        for name, steam_id in SteamApps.PRESETS.items():
            if steam_id in added:
                continue
            app = AutoRunAppConfig(name, steam_id=steam_id)
            text = f"{name} (not installed)" if SteamApps.is_installed(steam_id) is False else name
            self.__add_menu.addAction(self.__get_icon(app), text, lambda app=app: self.__add(app))
        self.__add_menu.addSeparator()
        self.__add_menu.addAction("Another App...", self.__add_file)

    def __add_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose an App", _APPS_DIRECTORY, _FILE_FILTER)
        if path:
            name = DesktopEntry.read_value(Path(path), "Name") or Path(path).stem
            self.__add(AutoRunAppConfig(name, path=path))

    def __add(self, app: AutoRunAppConfig):
        apps = self.__config_manager.config.auto_run.apps
        if app not in apps:
            self.__save([*apps, app])

    def __remove(self, app: AutoRunAppConfig):
        self.__save([item for item in self.__config_manager.config.auto_run.apps if item != app])

    def __save(self, apps: list[AutoRunAppConfig]):
        self.__config_manager.config.auto_run.apps = apps
        self.__config_manager.write()
        self.__show_apps()

    def __get_icon(self, app: AutoRunAppConfig) -> QIcon:
        path = SteamApps.get_icon_path(app.steam_id) if app.steam_id else None
        if path is not None:
            return QIcon(str(path))

        icon = DesktopEntry.read_value(Path(app.path), "Icon")
        if icon is not None:
            return QIcon(icon) if Path(icon).is_absolute() else QIcon.fromTheme(icon, self.__get_file_icon(app))
        return self.__get_file_icon(app)

    def __get_file_icon(self, app: AutoRunAppConfig) -> QIcon:
        if app.path:
            return self.__icon_provider.icon(QFileInfo(app.path))
        return self.__icon_provider.icon(QFileIconProvider.IconType.File)

    @staticmethod
    def __get_source(app: AutoRunAppConfig) -> str:
        if not app.steam_id:
            return str(Path(app.path))
        return "Steam, not installed" if SteamApps.is_installed(app.steam_id) is False else "Steam"
