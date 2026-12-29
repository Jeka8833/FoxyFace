from PySide6.QtCore import QSize, QTimer, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QCommandLinkButton, QGridLayout, QLabel, QVBoxLayout, QWidget

from foxyface.config.schemas.core.RouterConfig import VrchatConflictChoice
from foxyface.pipline.RouterPipeline import TARGET_NAMES, RouterPipeline, VrchatConflict
from foxyface.ui.FoxyWindow import FoxyWindow

_CHOICE_STYLE: str = """
    QCommandLinkButton { background: palette(button); border: 1px solid palette(mid); border-radius: 6px; }
    QCommandLinkButton:hover, QCommandLinkButton:focus { border-color: #0067c0; }
    QCommandLinkButton:pressed { background: palette(base); }
"""
_RECOMMENDED_STYLE: str = "QCommandLinkButton { border: 2px solid #1f7a33; }"
_BADGE_STYLE: str = ("background: #1f7a33; color: white; font-weight: bold; border-radius: 4px; padding: 2px 6px; "
                     "margin: 6px 8px 0px 0px;")


class VrchatConflictWindow(FoxyWindow):
    def __init__(self, router_pipeline: RouterPipeline, conflicts: list[VrchatConflict]):
        super().__init__()

        self.__pipeline = router_pipeline
        self.__conflicts = conflicts

        self.setWindowTitle("Who moves your avatar?")
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMinimumWidth(520)

        self.__title_lb = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        self.__title_lb.setStyleSheet("font-size: 14pt")
        self.__problem_lb = QLabel(wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        question_lb = QLabel("What should the FoxyFace app do?")
        question_lb.setStyleSheet("font-weight: bold")
        self.__direct_btn = self.__create_choice(self.__choose_direct)
        self.__other_btn = self.__create_choice(lambda: self.__choose(VrchatConflictChoice.OTHER_PROGRAM))
        self.__both_btn = self.__create_choice(lambda: self.__choose(VrchatConflictChoice.BOTH))
        hint_lb = QLabel("The FoxyFace app remembers your answer. To change it, open Output > Settings and press "
                         "\"Choose Again\".", wordWrap=True)

        content = QWidget(focusPolicy=Qt.FocusPolicy.ClickFocus)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        for widget in (self.__title_lb, self.__problem_lb, question_lb,
                       self.__create_recommended(self.__direct_btn, "Right in 99% of cases"), self.__other_btn,
                       self.__both_btn, hint_lb):
            layout.addWidget(widget)
        layout.addStretch(1)
        self.setCentralWidget(content)
        content.setFocus()

        self.__timer = QTimer(self, interval=500)
        self.__timer.timeout.connect(self.__refresh)
        self.__timer.start()
        self.__show_question()

        self.show()
        QApplication.alert(self)

    def closeEvent(self, event, /):
        self.__timer.stop()
        super().closeEvent(event)

    @staticmethod
    def __create_choice(action) -> QCommandLinkButton:
        button = QCommandLinkButton(focusPolicy=Qt.FocusPolicy.TabFocus, iconSize=QSize(0, 0))
        button.setIcon(QIcon())
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setStyleSheet(_CHOICE_STYLE)
        button.clicked.connect(action)
        return button

    @staticmethod
    def __create_recommended(button: QCommandLinkButton, text: str) -> QWidget:
        button.setStyleSheet(_CHOICE_STYLE + _RECOMMENDED_STYLE)
        badge = QLabel(text)
        badge.setStyleSheet(_BADGE_STYLE)
        badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(button, 0, 0)
        layout.addWidget(badge, 0, 0, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)
        return widget

    def __show_question(self):
        conflict = self.__conflicts[0]
        game = conflict.game
        protocol = TARGET_NAMES[conflict.target]
        program = conflict.program or "the other app"

        self.__title_lb.setText("Two apps can move your avatar")
        self.__problem_lb.setText(
            f"The FoxyFace app sends your face to {game} and also to {conflict.program or 'another app'} "
            f"(through the {protocol}).\n\n"
            f"If {program} moves the avatar in {game} too, the avatar gets two different faces at once and shakes.")

        self.__direct_btn.setText("Only the FoxyFace app moves the avatar")
        self.__direct_btn.setDescription(
            f"Choose this if you are not sure. The FoxyFace app stops sending your face to {program}.")
        self.__other_btn.setText(f"Only {program} moves the avatar")
        self.__other_btn.setDescription(
            f"Choose this if you have set up {program} to move the avatar. The FoxyFace app does not send your face to "
            f"{game} until you close {program}.")
        self.__both_btn.setText("Send to both apps")
        self.__both_btn.setDescription(
            f"Choose this if {program} does not touch {game}, for example it shows another character on a stream.")

    def __refresh(self):
        targets = {conflict.target for conflict in self.__pipeline.get_vrchat_conflicts()}
        if self.__conflicts[0].target not in targets:
            self.__show_next()

    def __show_next(self):
        self.__conflicts = self.__conflicts[1:]
        if self.__conflicts:
            self.__show_question()
        else:
            self.close()

    def __choose_direct(self):
        self.__pipeline.turn_off(self.__conflicts[0].target)
        self.__show_next()

    def __choose(self, choice: VrchatConflictChoice):
        self.__pipeline.set_vrchat_choice(self.__conflicts[0].target, choice)
        if choice is VrchatConflictChoice.OTHER_PROGRAM:
            self.close()
        else:
            self.__show_next()
