# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'MainWindow.ui'
##
## Created by: Qt User Interface Compiler version 6.12.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel,
    QMainWindow, QMenu, QMenuBar, QPushButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(920, 193)
        self.start_apps_action = QAction(MainWindow)
        self.start_apps_action.setObjectName(u"start_apps_action")
        self.open_settings_folder_action = QAction(MainWindow)
        self.open_settings_folder_action.setObjectName(u"open_settings_folder_action")
        self.reset_settings_action = QAction(MainWindow)
        self.reset_settings_action.setObjectName(u"reset_settings_action")
        self.window_help_action = QAction(MainWindow)
        self.window_help_action.setObjectName(u"window_help_action")
        self.first_setup_action = QAction(MainWindow)
        self.first_setup_action.setObjectName(u"first_setup_action")
        self.other_camera_action = QAction(MainWindow)
        self.other_camera_action.setObjectName(u"other_camera_action")
        self.update_babble_model_action = QAction(MainWindow)
        self.update_babble_model_action.setObjectName(u"update_babble_model_action")
        self.report_problem_action = QAction(MainWindow)
        self.report_problem_action.setObjectName(u"report_problem_action")
        self.open_log_file_action = QAction(MainWindow)
        self.open_log_file_action.setObjectName(u"open_log_file_action")
        self.check_updates_action = QAction(MainWindow)
        self.check_updates_action.setObjectName(u"check_updates_action")
        self.whats_new_action = QAction(MainWindow)
        self.whats_new_action.setObjectName(u"whats_new_action")
        self.website_action = QAction(MainWindow)
        self.website_action.setObjectName(u"website_action")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.horizontalLayout_2 = QHBoxLayout(self.centralwidget)
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.camera_vertical_layout = QVBoxLayout()
        self.camera_vertical_layout.setObjectName(u"camera_vertical_layout")
        self.camera_zone_lbl = QLabel(self.centralwidget)
        self.camera_zone_lbl.setObjectName(u"camera_zone_lbl")
        font = QFont()
        font.setPointSize(20)
        self.camera_zone_lbl.setFont(font)
        self.camera_zone_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.camera_vertical_layout.addWidget(self.camera_zone_lbl)

        self.camera_fps_lbl = QLabel(self.centralwidget)
        self.camera_fps_lbl.setObjectName(u"camera_fps_lbl")
        font1 = QFont()
        font1.setPointSize(11)
        self.camera_fps_lbl.setFont(font1)
        self.camera_fps_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.camera_vertical_layout.addWidget(self.camera_fps_lbl)

        self.camera_zone_spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.camera_vertical_layout.addItem(self.camera_zone_spacer)

        self.open_camera_preview_btn = QPushButton(self.centralwidget)
        self.open_camera_preview_btn.setObjectName(u"open_camera_preview_btn")
        self.open_camera_preview_btn.setFont(font1)

        self.camera_vertical_layout.addWidget(self.open_camera_preview_btn)

        self.open_camera_settings_btn = QPushButton(self.centralwidget)
        self.open_camera_settings_btn.setObjectName(u"open_camera_settings_btn")
        self.open_camera_settings_btn.setFont(font1)

        self.camera_vertical_layout.addWidget(self.open_camera_settings_btn)


        self.horizontalLayout_2.addLayout(self.camera_vertical_layout)

        self.line = QFrame(self.centralwidget)
        self.line.setObjectName(u"line")
        self.line.setFrameShape(QFrame.Shape.VLine)
        self.line.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_2.addWidget(self.line)

        self.mediapipe_vertical_layout = QVBoxLayout()
        self.mediapipe_vertical_layout.setObjectName(u"mediapipe_vertical_layout")
        self.mediapipe_zone_lbl = QLabel(self.centralwidget)
        self.mediapipe_zone_lbl.setObjectName(u"mediapipe_zone_lbl")
        self.mediapipe_zone_lbl.setFont(font)
        self.mediapipe_zone_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mediapipe_vertical_layout.addWidget(self.mediapipe_zone_lbl)

        self.mediapipe_fps_lbl = QLabel(self.centralwidget)
        self.mediapipe_fps_lbl.setObjectName(u"mediapipe_fps_lbl")
        self.mediapipe_fps_lbl.setFont(font1)
        self.mediapipe_fps_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mediapipe_vertical_layout.addWidget(self.mediapipe_fps_lbl)

        self.mediapipe_latency_lbl = QLabel(self.centralwidget)
        self.mediapipe_latency_lbl.setObjectName(u"mediapipe_latency_lbl")
        self.mediapipe_latency_lbl.setFont(font1)
        self.mediapipe_latency_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mediapipe_vertical_layout.addWidget(self.mediapipe_latency_lbl)

        self.mediapipe_zone_spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.mediapipe_vertical_layout.addItem(self.mediapipe_zone_spacer)

        self.open_mediapipe_preview_btn = QPushButton(self.centralwidget)
        self.open_mediapipe_preview_btn.setObjectName(u"open_mediapipe_preview_btn")
        self.open_mediapipe_preview_btn.setFont(font1)

        self.mediapipe_vertical_layout.addWidget(self.open_mediapipe_preview_btn)

        self.open_mediapipe_settings_btn = QPushButton(self.centralwidget)
        self.open_mediapipe_settings_btn.setObjectName(u"open_mediapipe_settings_btn")
        self.open_mediapipe_settings_btn.setFont(font1)

        self.mediapipe_vertical_layout.addWidget(self.open_mediapipe_settings_btn)


        self.horizontalLayout_2.addLayout(self.mediapipe_vertical_layout)

        self.line_2 = QFrame(self.centralwidget)
        self.line_2.setObjectName(u"line_2")
        self.line_2.setFrameShape(QFrame.Shape.VLine)
        self.line_2.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_2.addWidget(self.line_2)

        self.mediapipe_tongue_layout = QVBoxLayout()
        self.mediapipe_tongue_layout.setObjectName(u"mediapipe_tongue_layout")
        self.mediapipe_tongue_zone_lbl = QLabel(self.centralwidget)
        self.mediapipe_tongue_zone_lbl.setObjectName(u"mediapipe_tongue_zone_lbl")
        self.mediapipe_tongue_zone_lbl.setFont(font)
        self.mediapipe_tongue_zone_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mediapipe_tongue_layout.addWidget(self.mediapipe_tongue_zone_lbl)

        self.mediapipe_tongue_fps_lbl = QLabel(self.centralwidget)
        self.mediapipe_tongue_fps_lbl.setObjectName(u"mediapipe_tongue_fps_lbl")
        self.mediapipe_tongue_fps_lbl.setFont(font1)
        self.mediapipe_tongue_fps_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mediapipe_tongue_layout.addWidget(self.mediapipe_tongue_fps_lbl)

        self.mediapipe_tongue_latency_lbl = QLabel(self.centralwidget)
        self.mediapipe_tongue_latency_lbl.setObjectName(u"mediapipe_tongue_latency_lbl")
        self.mediapipe_tongue_latency_lbl.setFont(font1)
        self.mediapipe_tongue_latency_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mediapipe_tongue_layout.addWidget(self.mediapipe_tongue_latency_lbl)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.mediapipe_tongue_layout.addItem(self.verticalSpacer)

        self.open_mediapipe_tongue_preview_btn = QPushButton(self.centralwidget)
        self.open_mediapipe_tongue_preview_btn.setObjectName(u"open_mediapipe_tongue_preview_btn")
        self.open_mediapipe_tongue_preview_btn.setFont(font1)

        self.mediapipe_tongue_layout.addWidget(self.open_mediapipe_tongue_preview_btn)

        self.open_mediapipe_tongue_settings_btn = QPushButton(self.centralwidget)
        self.open_mediapipe_tongue_settings_btn.setObjectName(u"open_mediapipe_tongue_settings_btn")
        self.open_mediapipe_tongue_settings_btn.setFont(font1)

        self.mediapipe_tongue_layout.addWidget(self.open_mediapipe_tongue_settings_btn)


        self.horizontalLayout_2.addLayout(self.mediapipe_tongue_layout)

        self.line_5 = QFrame(self.centralwidget)
        self.line_5.setObjectName(u"line_5")
        self.line_5.setFrameShape(QFrame.Shape.VLine)
        self.line_5.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_2.addWidget(self.line_5)

        self.babble_vertical_layout = QVBoxLayout()
        self.babble_vertical_layout.setObjectName(u"babble_vertical_layout")
        self.babble_zone_lbl = QLabel(self.centralwidget)
        self.babble_zone_lbl.setObjectName(u"babble_zone_lbl")
        self.babble_zone_lbl.setFont(font)
        self.babble_zone_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.babble_vertical_layout.addWidget(self.babble_zone_lbl)

        self.babble_fps_lbl = QLabel(self.centralwidget)
        self.babble_fps_lbl.setObjectName(u"babble_fps_lbl")
        self.babble_fps_lbl.setFont(font1)
        self.babble_fps_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.babble_vertical_layout.addWidget(self.babble_fps_lbl)

        self.babble_latency_lbl = QLabel(self.centralwidget)
        self.babble_latency_lbl.setObjectName(u"babble_latency_lbl")
        self.babble_latency_lbl.setFont(font1)
        self.babble_latency_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.babble_vertical_layout.addWidget(self.babble_latency_lbl)

        self.babble_zone_spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.babble_vertical_layout.addItem(self.babble_zone_spacer)

        self.open_babble_preview_btn = QPushButton(self.centralwidget)
        self.open_babble_preview_btn.setObjectName(u"open_babble_preview_btn")
        self.open_babble_preview_btn.setFont(font1)

        self.babble_vertical_layout.addWidget(self.open_babble_preview_btn)

        self.open_babble_setting_btn = QPushButton(self.centralwidget)
        self.open_babble_setting_btn.setObjectName(u"open_babble_setting_btn")
        self.open_babble_setting_btn.setFont(font1)

        self.babble_vertical_layout.addWidget(self.open_babble_setting_btn)


        self.horizontalLayout_2.addLayout(self.babble_vertical_layout)

        self.line_3 = QFrame(self.centralwidget)
        self.line_3.setObjectName(u"line_3")
        self.line_3.setFrameShape(QFrame.Shape.VLine)
        self.line_3.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_2.addWidget(self.line_3)

        self.processing_vertical_layout = QVBoxLayout()
        self.processing_vertical_layout.setObjectName(u"processing_vertical_layout")
        self.processing_zone_lbl = QLabel(self.centralwidget)
        self.processing_zone_lbl.setObjectName(u"processing_zone_lbl")
        self.processing_zone_lbl.setFont(font)
        self.processing_zone_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.processing_vertical_layout.addWidget(self.processing_zone_lbl)

        self.processing_spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.processing_vertical_layout.addItem(self.processing_spacer)

        self.open_processing_calibration_btn = QPushButton(self.centralwidget)
        self.open_processing_calibration_btn.setObjectName(u"open_processing_calibration_btn")
        self.open_processing_calibration_btn.setFont(font1)

        self.processing_vertical_layout.addWidget(self.open_processing_calibration_btn)

        self.open_processing_settings_btn = QPushButton(self.centralwidget)
        self.open_processing_settings_btn.setObjectName(u"open_processing_settings_btn")
        self.open_processing_settings_btn.setFont(font1)

        self.processing_vertical_layout.addWidget(self.open_processing_settings_btn)


        self.horizontalLayout_2.addLayout(self.processing_vertical_layout)

        self.line_4 = QFrame(self.centralwidget)
        self.line_4.setObjectName(u"line_4")
        self.line_4.setFrameShape(QFrame.Shape.VLine)
        self.line_4.setFrameShadow(QFrame.Shadow.Sunken)

        self.horizontalLayout_2.addWidget(self.line_4)

        self.output_vertical_layout = QVBoxLayout()
        self.output_vertical_layout.setObjectName(u"output_vertical_layout")
        self.output_zone_lbl = QLabel(self.centralwidget)
        self.output_zone_lbl.setObjectName(u"output_zone_lbl")
        self.output_zone_lbl.setFont(font)
        self.output_zone_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.output_vertical_layout.addWidget(self.output_zone_lbl)

        self.output_pps_lbl = QLabel(self.centralwidget)
        self.output_pps_lbl.setObjectName(u"output_pps_lbl")
        self.output_pps_lbl.setFont(font1)
        self.output_pps_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.output_vertical_layout.addWidget(self.output_pps_lbl)

        self.output_status_lbl = QLabel(self.centralwidget)
        self.output_status_lbl.setObjectName(u"output_status_lbl")
        self.output_status_lbl.setFont(font1)
        self.output_status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.output_vertical_layout.addWidget(self.output_status_lbl)

        self.output_spacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.output_vertical_layout.addItem(self.output_spacer)

        self.open_output_settings_btn = QPushButton(self.centralwidget)
        self.open_output_settings_btn.setObjectName(u"open_output_settings_btn")
        self.open_output_settings_btn.setFont(font1)

        self.output_vertical_layout.addWidget(self.open_output_settings_btn)


        self.horizontalLayout_2.addLayout(self.output_vertical_layout)

        MainWindow.setCentralWidget(self.centralwidget)
        self.menu_bar = QMenuBar(MainWindow)
        self.menu_bar.setObjectName(u"menu_bar")
        self.tools_menu = QMenu(self.menu_bar)
        self.tools_menu.setObjectName(u"tools_menu")
        self.help_menu = QMenu(self.menu_bar)
        self.help_menu.setObjectName(u"help_menu")
        MainWindow.setMenuBar(self.menu_bar)

        self.menu_bar.addAction(self.tools_menu.menuAction())
        self.menu_bar.addAction(self.help_menu.menuAction())
        self.tools_menu.addAction(self.start_apps_action)
        self.tools_menu.addSeparator()
        self.tools_menu.addAction(self.open_settings_folder_action)
        self.tools_menu.addAction(self.reset_settings_action)
        self.help_menu.addAction(self.window_help_action)
        self.help_menu.addSeparator()
        self.help_menu.addAction(self.first_setup_action)
        self.help_menu.addAction(self.other_camera_action)
        self.help_menu.addAction(self.update_babble_model_action)
        self.help_menu.addSeparator()
        self.help_menu.addAction(self.report_problem_action)
        self.help_menu.addAction(self.open_log_file_action)
        self.help_menu.addSeparator()
        self.help_menu.addAction(self.check_updates_action)
        self.help_menu.addAction(self.whats_new_action)
        self.help_menu.addAction(self.website_action)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"FoxyFace #StandWithUkraine", None))
        self.start_apps_action.setText(QCoreApplication.translate("MainWindow", u"Start Apps Automatically...", None))
        self.open_settings_folder_action.setText(QCoreApplication.translate("MainWindow", u"Open Settings Folder", None))
        self.reset_settings_action.setText(QCoreApplication.translate("MainWindow", u"Reset All Settings...", None))
        self.window_help_action.setText(QCoreApplication.translate("MainWindow", u"Help for This Window	F1", None))
        self.first_setup_action.setText(QCoreApplication.translate("MainWindow", u"First Setup Guide", None))
        self.other_camera_action.setText(QCoreApplication.translate("MainWindow", u"Use a Phone as a Camera", None))
        self.update_babble_model_action.setText(QCoreApplication.translate("MainWindow", u"Update the Babble Model", None))
        self.report_problem_action.setText(QCoreApplication.translate("MainWindow", u"Report a Problem", None))
        self.open_log_file_action.setText(QCoreApplication.translate("MainWindow", u"Open Log File", None))
        self.check_updates_action.setText(QCoreApplication.translate("MainWindow", u"Check for Updates", None))
        self.whats_new_action.setText(QCoreApplication.translate("MainWindow", u"What's New", None))
        self.website_action.setText(QCoreApplication.translate("MainWindow", u"FoxyFace Website", None))
        self.camera_zone_lbl.setText(QCoreApplication.translate("MainWindow", u"Camera", None))
        self.camera_fps_lbl.setText(QCoreApplication.translate("MainWindow", u"FPS: 0.0", None))
        self.open_camera_preview_btn.setText(QCoreApplication.translate("MainWindow", u"Preview", None))
        self.open_camera_settings_btn.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.mediapipe_zone_lbl.setText(QCoreApplication.translate("MainWindow", u"MediaPipe", None))
        self.mediapipe_fps_lbl.setText(QCoreApplication.translate("MainWindow", u"FPS: 0.0", None))
        self.mediapipe_latency_lbl.setText(QCoreApplication.translate("MainWindow", u"Latency: 0 ms", None))
        self.open_mediapipe_preview_btn.setText(QCoreApplication.translate("MainWindow", u"Preview", None))
        self.open_mediapipe_settings_btn.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.mediapipe_tongue_zone_lbl.setText(QCoreApplication.translate("MainWindow", u"MPTongue", None))
        self.mediapipe_tongue_fps_lbl.setText(QCoreApplication.translate("MainWindow", u"FPS: 0.0", None))
        self.mediapipe_tongue_latency_lbl.setText(QCoreApplication.translate("MainWindow", u"Latency: 0 ms", None))
        self.open_mediapipe_tongue_preview_btn.setText(QCoreApplication.translate("MainWindow", u"Preview", None))
        self.open_mediapipe_tongue_settings_btn.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.babble_zone_lbl.setText(QCoreApplication.translate("MainWindow", u"Babble", None))
        self.babble_fps_lbl.setText(QCoreApplication.translate("MainWindow", u"FPS: 0.0", None))
        self.babble_latency_lbl.setText(QCoreApplication.translate("MainWindow", u"Latency: 0 ms", None))
        self.open_babble_preview_btn.setText(QCoreApplication.translate("MainWindow", u"Preview", None))
        self.open_babble_setting_btn.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.processing_zone_lbl.setText(QCoreApplication.translate("MainWindow", u"Processing", None))
        self.open_processing_calibration_btn.setText(QCoreApplication.translate("MainWindow", u"Auto Calibration", None))
        self.open_processing_settings_btn.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.output_zone_lbl.setText(QCoreApplication.translate("MainWindow", u"Output", None))
        self.output_pps_lbl.setText(QCoreApplication.translate("MainWindow", u"PPS: 0.0", None))
        self.output_status_lbl.setText(QCoreApplication.translate("MainWindow", u"Status: Searching", None))
        self.open_output_settings_btn.setText(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.tools_menu.setTitle(QCoreApplication.translate("MainWindow", u"Tools", None))
        self.help_menu.setTitle(QCoreApplication.translate("MainWindow", u"Help", None))
    # retranslateUi

