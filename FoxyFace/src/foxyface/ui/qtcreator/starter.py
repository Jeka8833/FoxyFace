# This Python file uses the following encoding: utf-8
import sys

from PySide6.QtWidgets import QApplication, QMainWindow

# Important:
# You need to run the following command to generate the ui_form.py file
#     pyside6-uic form.ui -o ui_form.py, or
#     pyside2-uic form.ui -o ui_form.py
from ui_mainwindow import Ui_MainWindow
from ui_camerasettings import Ui_CameraSettings
from ui_mediapipesettings import Ui_MediaPipeSettings
from ui_AutoCalibrationWindow import Ui_AutoCalibrationWindow
from ui_AutoRunSettings import Ui_AutoRunSettings

class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        #self.ui = Ui_MainWindow()
        #self.ui = Ui_CameraSettings()
        #self.ui = Ui_MediaPipeSettings()
        #self.ui = Ui_AutoCalibrationWindow()
        self.ui = Ui_AutoRunSettings()
        self.ui.setupUi(self)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    widget = MainWindow()
    widget.show()
    sys.exit(app.exec())
