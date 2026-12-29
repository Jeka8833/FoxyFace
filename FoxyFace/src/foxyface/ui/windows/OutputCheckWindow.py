import logging

import blendshape_router as br
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QPushButton, QSizePolicy, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
                               QWidget)

from foxyface.pipline.RouterPipeline import RouterPipeline, RouterTarget, SolverSettings
from foxyface.ui.FoxyWindow import FoxyWindow
from foxyface.ui.widgets.ProgramCard import Card

_logger = logging.getLogger(__name__)


class OutputCheckWindow(FoxyWindow):
    """Goes through the parameters of an avatar one by one: moves one, asks whether it is right, turns it off if not.

    Every parameter can be tested again at any time, also one that is off. A check that runs goes on after that."""

    def __init__(self, router_pipeline: RouterPipeline, name: str, targets: tuple[RouterTarget, ...]):
        super().__init__()

        self.__pipeline = router_pipeline
        self.__targets = targets

        self.__connection: br.ConnectionInfo | None = None
        self.__outputs: list[br.Output] = []
        self.__testing: br.Output | None = None
        self.__queue: list[br.Output] = []  # What the check goes through, empty if only one parameter is tested
        self.__position = 0  # The question of the check that has no answer yet
        self.__is_finished = False
        self.__updating = False

        self.setWindowTitle(f"Check: {name}")
        self.resize(520, 640)
        self.setMinimumWidth(460)  # Enough for the buttons, see __create_question

        self.__connection_cb = QComboBox()
        self.__connection_cb.currentIndexChanged.connect(self.__select_connection)

        self.__filter_le = QLineEdit(placeholderText="Search", clearButtonEnabled=True)
        self.__filter_le.textChanged.connect(self.__apply_filter)

        self.__tree = QTreeWidget()
        self.__tree.setHeaderLabels(["Parameter", "State", ""])
        self.__tree.header().setStretchLastSection(False)
        self.__tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.__tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.__tree.itemChanged.connect(self.__item_changed)
        self.__tree.itemSelectionChanged.connect(self.__selection_changed)

        advanced = self.__create_advanced()
        advanced.setVisible(False)
        advanced_btn = QPushButton("Advanced", checkable=True)
        advanced_btn.toggled.connect(advanced.setVisible)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.addWidget(self.__connection_cb)
        layout.addWidget(self.__create_question())
        layout.addWidget(self.__filter_le)
        layout.addWidget(self.__tree, 1)
        layout.addWidget(advanced_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(advanced)
        self.setCentralWidget(content)

        self.__timer = QTimer(self, interval=500)
        self.__timer.timeout.connect(self.__refresh)
        self.__timer.start()
        self.__refresh()

        self.show()

    def closeEvent(self, event, /):
        self.__timer.stop()
        self.__stop_test()
        super().closeEvent(event)

    # ==== Creation ====

    def __create_question(self) -> QWidget:
        self.__question_lb = QLabel(wordWrap=True)
        self.__question_lb.setStyleSheet("font-size: 12pt")
        self.__hint_lb = QLabel(wordWrap=True)

        self.__start_btn = QPushButton("Start")
        self.__start_btn.clicked.connect(self.__start)
        self.__back_btn = QPushButton("Back")
        self.__back_btn.setToolTip("Tests the previous parameter again")
        self.__back_btn.clicked.connect(self.__back)
        self.__works_btn = QPushButton()
        self.__works_btn.clicked.connect(lambda: self.__answer(True))
        self.__broken_btn = QPushButton()
        self.__broken_btn.clicked.connect(lambda: self.__answer(False))
        self.__stop_btn = QPushButton("Stop")
        self.__stop_btn.clicked.connect(self.__stop_test)

        buttons = QHBoxLayout()
        for button in (self.__start_btn, self.__back_btn, self.__works_btn, self.__broken_btn, self.__stop_btn):
            # Other buttons or texts must not change the width of the window
            button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            buttons.addWidget(button)

        card = Card()
        header = QHBoxLayout()
        header.addWidget(self.__question_lb, 1)
        header.addWidget(self.help_button, alignment=Qt.AlignmentFlag.AlignTop)

        layout = QVBoxLayout(card)
        layout.addLayout(header)
        layout.addWidget(self.__hint_lb)
        layout.addLayout(buttons)
        return card

    def __create_advanced(self) -> QWidget:
        self.__disable_mode_cb = QComboBox()
        self.__disable_mode_cb.addItem("Other parameters repeat its movement", br.DisableMode.REPLACE.name)
        self.__disable_mode_cb.addItem("Its movement disappears", br.DisableMode.REMOVE.name)
        self.__disable_mode_cb.setToolTip("For the parameters that you turn off from now on")

        self.__solver_mode_cb = QComboBox()
        self.__solver_mode_cb.addItem("Closest face, smooth", br.SolverMode.SMOOTH.name)
        self.__solver_mode_cb.addItem("Closest face, exact", br.SolverMode.EXACT.name)
        self.__solver_mode_cb.addItem("Every parameter by itself", br.SolverMode.GRAPH.name)
        self.__solver_mode_cb.activated.connect(self.__solver_changed)

        self.__gain_sp = QDoubleSpinBox(minimum=0.0, maximum=100.0, singleStep=0.1, decimals=2, suffix=" ×")
        self.__gain_sp.setToolTip("How many times faster than your face a parameter can move.\n"
                                  "Useful from 1.0 to 1.5, below 1.0 a blink is late")
        self.__drift_sp = QDoubleSpinBox(minimum=0.01, maximum=1000.0, singleStep=0.1, decimals=2, suffix=" per second")
        self.__drift_sp.setToolTip("Additional speed, also when your face does not move")
        for spin_box in (self.__gain_sp, self.__drift_sp):
            spin_box.editingFinished.connect(self.__solver_changed)

        self.__reset_btn = QPushButton("Reset All Choices")
        self.__reset_btn.setToolTip("Turns all parameters on and returns the default calculation")
        self.__reset_btn.clicked.connect(self.__reset)

        widget = QWidget()
        form = QFormLayout(widget)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow("When a parameter is off:", self.__disable_mode_cb)
        form.addRow("Calculation:", self.__solver_mode_cb)
        form.addRow("Speed limit:", self.__gain_sp)
        form.addRow("Additional speed:", self.__drift_sp)
        form.addRow("", self.__reset_btn)
        return widget

    # ==== Refresh ====

    def __refresh(self):
        try:
            self.__refresh_connections()
            self.__refresh_tree()
            self.__refresh_question()
        except br.RouterErrorException as e:  # A program can be closed at any moment
            _logger.info(f"Failed to refresh the check window: {e.error.message}")
        except Exception:
            _logger.warning("Failed to refresh the check window", exc_info=True, stack_info=True)

    def __refresh_connections(self):
        connections = self.__pipeline.get_connections(*self.__targets)
        shown = [self.__connection_cb.itemData(i) for i in range(self.__connection_cb.count())]
        if shown != [connection.id for connection in connections]:
            current = self.__connection_cb.currentData()
            self.__connection_cb.blockSignals(True)
            self.__connection_cb.clear()
            for connection in connections:
                name = self.__pipeline.get_program_name(connection) or "App"
                self.__connection_cb.addItem(f"{name} ({connection.address})", connection.id)
            self.__connection_cb.setCurrentIndex(max(self.__connection_cb.findData(current), 0 if connections else -1))
            self.__connection_cb.blockSignals(False)
        self.__connection_cb.setVisible(len(connections) > 1)

        current = self.__connection_cb.currentData()
        connection = next((connection for connection in connections if connection.id == current), None)
        old = self.__connection
        self.__connection = connection
        if old is None or connection is None or old.id != connection.id or old.avatar_id != connection.avatar_id:
            self.__testing = None  # The library stops the test together with the avatar
            self.__queue = []
            self.__is_finished = False
            self.__refresh_solver()

    def __refresh_solver(self):
        is_known = self.__connection is not None
        for widget in (self.__solver_mode_cb, self.__gain_sp, self.__drift_sp, self.__reset_btn):
            widget.setEnabled(is_known)
        if not is_known:
            return

        solver = self.__pipeline.get_solver(self.__connection)
        self.__solver_mode_cb.setCurrentIndex(self.__solver_mode_cb.findData(solver.mode.name))
        self.__gain_sp.setValue(solver.gain)
        self.__drift_sp.setValue(solver.drift)
        for spin_box in (self.__gain_sp, self.__drift_sp):  # The other modes do not have a limit
            spin_box.setEnabled(solver.mode == br.SolverMode.SMOOTH)

    def __refresh_tree(self):
        connection = self.__connection
        outputs = self.__pipeline.get_outputs(connection) if connection is not None else []
        disabled = {item.output: item for item in
                    self.__pipeline.get_disabled(connection)} if connection is not None else {}

        self.__updating = True
        try:
            if outputs != self.__outputs:
                self.__outputs = outputs
                self.__tree.clear()
                self.__tree.addTopLevelItems([self.__create_item(output) for output in outputs])
                for row, output in enumerate(outputs):
                    self.__tree.setItemWidget(self.__tree.topLevelItem(row), 2, self.__create_test_button(output))
                self.__apply_filter()

            for row, output in enumerate(outputs):
                self.__refresh_item(self.__tree.topLevelItem(row), output, disabled.get(output.name))
        finally:
            self.__updating = False

    def __refresh_question(self):
        outputs = self.__outputs
        testing = self.__testing if self.__testing in outputs else None
        off = self.__get_off()

        if testing is not None:
            question = f"Does {br.output_info(testing).name} move?"
            hint = "Look at the face of the avatar."
            if testing.name in off:
                hint += " It is off now."
            if self.__queue:
                current = self.__queue[self.__position]
                hint += (f" {self.__position + 1} of {len(self.__queue)}" if testing == current
                         else f" After your answer the check returns to {br.output_info(current).name}.")
        elif self.__connection is None:
            question = "The app is closed"
            hint = "Start it again to go on."
        elif not outputs:
            question = "There is nothing to check"
            hint = "The avatar has no face tracking, or another app moves it."
        else:
            question = "Done" if self.__is_finished else "Does every part of the face move?"
            hint = (f"{len(outputs)} parameters, {len(off)} off. " if off else f"{len(outputs)} parameters. ") + (
                "Your choice is saved. To check one again, press Test next to it." if self.__is_finished else
                "The FoxyFace app moves them one by one without the camera. Look at the avatar and answer.")
        self.__question_lb.setText(question)
        self.__hint_lb.setText(hint)

        first = self.__get_selected_row()
        self.__start_btn.setText(f"Start from {br.output_info(outputs[first]).name}" if first else "Start")
        self.__start_btn.setVisible(testing is None)
        self.__start_btn.setEnabled(bool(outputs))

        if testing is not None and testing.name in off:
            self.__works_btn.setText("Yes, Turn It On")
            self.__broken_btn.setText("No, Leave It Off")
        else:
            self.__works_btn.setText("Yes, Next" if self.__queue else "Yes")
            self.__broken_btn.setText("No, Turn It Off")
        for button in (self.__works_btn, self.__broken_btn, self.__stop_btn):
            button.setVisible(testing is not None)
        self.__back_btn.setVisible(testing is not None and bool(self.__queue))
        self.__back_btn.setEnabled(self.__get_previous() is not None)

    def __create_test_button(self, output: br.Output) -> QToolButton:
        button = QToolButton(text="Stop", focusPolicy=Qt.FocusPolicy.NoFocus)
        stop_width = button.sizeHint().width()
        button.setText("Test")
        button.setMinimumWidth(max(stop_width, button.sizeHint().width()))  # The other text must not move the column
        # Not inside the signal of a button that can be deleted together with the list
        button.clicked.connect(lambda: QTimer.singleShot(0, self, lambda: self.__toggle_test(output)))
        return button

    def __refresh_test_button(self, item: QTreeWidgetItem, output: br.Output):
        button = self.__tree.itemWidget(item, 2)
        is_testing = output == self.__testing
        button.setText("Stop" if is_testing else "Test")
        button.setToolTip("Stops the test" if is_testing else "Moves only this parameter, also if it is off")

    @staticmethod
    def __create_item(output: br.Output) -> QTreeWidgetItem:
        info = br.output_info(output)
        item = QTreeWidgetItem([info.name, ""])
        # An output like "cheek puff - cheek suck" has two sides that can be turned off one by one.
        # A rotation has the same parameters on both sides.
        if info.upper and info.lower and set(info.upper).isdisjoint(info.lower):
            for part, parameters in ((br.OutputPart.UPPER, info.upper), (br.OutputPart.LOWER, info.lower)):
                names = ", ".join(parameter.name.replace("_", " ").capitalize() for parameter in parameters)
                child = QTreeWidgetItem([names, ""])
                child.setToolTip(0, names)
                child.setData(0, Qt.ItemDataRole.UserRole, part.name)
                item.addChild(child)
        return item

    def __refresh_item(self, item: QTreeWidgetItem, output: br.Output, disabled):
        part = disabled.part if disabled is not None else None
        for i in range(item.childCount()):
            child = item.child(i)
            is_off = part in (br.OutputPart.WHOLE.name, child.data(0, Qt.ItemDataRole.UserRole))
            child.setCheckState(0, Qt.CheckState.Unchecked if is_off else Qt.CheckState.Checked)

        if part is None:
            state = Qt.CheckState.Checked
        elif part == br.OutputPart.WHOLE.name:
            state = Qt.CheckState.Unchecked
        else:
            state = Qt.CheckState.PartiallyChecked
        item.setCheckState(0, state)
        item.setText(1, "Testing" if output == self.__testing else "" if part is None
                     else "Off" if part == br.OutputPart.WHOLE.name else "Half")
        self.__refresh_test_button(item, output)

    # ==== Actions ====

    def __select_connection(self):
        self.__stop_test()
        self.__refresh()

    def __apply_filter(self):
        text = self.__filter_le.text().strip().lower()
        for row in range(self.__tree.topLevelItemCount()):
            item = self.__tree.topLevelItem(row)
            item.setHidden(text not in item.text(0).lower())

    def __selection_changed(self):
        if not self.__updating:  # The list can be empty at this moment
            self.__refresh_question()

    def __item_changed(self, item: QTreeWidgetItem, column: int):
        if self.__updating or column != 0:
            return

        parent = item.parent() or item
        output = self.__outputs[self.__tree.indexOfTopLevelItem(parent)]
        if item is parent:
            part = None if item.checkState(0) == Qt.CheckState.Checked else br.OutputPart.WHOLE
        else:
            off = [br.OutputPart[parent.child(i).data(0, Qt.ItemDataRole.UserRole)] for i in range(parent.childCount())
                   if parent.child(i).checkState(0) == Qt.CheckState.Unchecked]
            part = None if not off else off[0] if len(off) == 1 else br.OutputPart.WHOLE
        self.__set_disabled(output, part)
        QTimer.singleShot(0, self, self.__refresh)  # Not inside the signal of an item that can be deleted

    def __set_disabled(self, output: br.Output, part: br.OutputPart | None):
        if self.__connection is not None:
            self.__pipeline.set_disabled(self.__connection, output, part,
                                         br.DisableMode[self.__disable_mode_cb.currentData()])

    def __solver_changed(self):
        if self.__connection is not None:
            self.__pipeline.set_solver(self.__connection, SolverSettings(
                br.SolverMode[self.__solver_mode_cb.currentData()], self.__gain_sp.value(), self.__drift_sp.value()))
            self.__refresh_solver()

    def __reset(self):
        self.__stop_test()
        self.__is_finished = False
        if self.__connection is not None:
            self.__pipeline.reset_settings(self.__connection)
            self.__refresh_solver()
            self.__refresh()

    # ==== Test ====

    def __start(self):
        """Checks the visible outputs from the selected one. Outputs that are off already have an answer."""
        off = self.__get_off()
        self.__queue = [output for row, output in enumerate(self.__outputs) if row >= self.__get_selected_row()
                        and not self.__tree.topLevelItem(row).isHidden() and output.name not in off]
        self.__position = 0
        self.__is_finished = False
        self.__test_next()

    def __test_next(self):
        """Tests the first output of the check that has no answer yet."""
        while self.__position < len(self.__queue):
            output = self.__queue[self.__position]
            if output.name not in self.__get_off() and self.__test(output):
                return
            self.__position += 1

        self.__is_finished = True
        self.__stop_test()
        self.__tree.setCurrentItem(None)  # The next check begins from the first one

    def __toggle_test(self, output: br.Output):
        if output == self.__testing:
            self.__stop_test()
        else:
            self.__test(output)

    def __test(self, output: br.Output) -> bool:
        if self.__connection is None or output not in self.__outputs:
            return False
        try:
            self.__pipeline.start_test(self.__connection.id, output)
        except br.RouterErrorException as e:
            _logger.info(f"Failed to test {output.name}: {e.error.message}")
            return False

        self.__testing = output
        self.__tree.setCurrentItem(self.__tree.topLevelItem(self.__outputs.index(output)))
        self.__refresh()
        return True

    def __back(self):
        output = self.__get_previous()
        if output is not None:
            self.__test(output)

    def __stop_test(self):
        if self.__testing is not None and self.__connection is not None:
            self.__pipeline.stop_test(self.__connection.id)
        if not self.__queue:  # A stopped check can go on from the selected parameter
            self.__tree.setCurrentItem(None)
        self.__testing = None
        self.__queue = []
        self.__refresh()

    def __answer(self, works: bool):
        output = self.__testing
        if output not in self.__outputs:
            self.__stop_test()
            return

        if works == (output.name in self.__get_off()):  # Otherwise it is already so
            self.__set_disabled(output, None if works else br.OutputPart.WHOLE)

        if not self.__queue:
            self.__stop_test()
            return
        if output == self.__queue[self.__position]:
            self.__position += 1
        self.__test_next()

    def __get_off(self) -> set[str]:
        if self.__connection is None:
            return set()
        return {item.output for item in self.__pipeline.get_disabled(self.__connection)
                if item.part == br.OutputPart.WHOLE.name}

    def __get_previous(self) -> br.Output | None:
        if not self.__queue:
            return None
        index = self.__queue.index(self.__testing) if self.__testing in self.__queue else self.__position
        return self.__queue[index - 1] if index > 0 else None

    def __get_selected_row(self) -> int:
        items = self.__tree.selectedItems()
        return self.__tree.indexOfTopLevelItem(items[0].parent() or items[0]) if items else 0
