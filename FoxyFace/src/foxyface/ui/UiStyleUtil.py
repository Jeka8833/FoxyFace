from PySide6.QtWidgets import QApplication

from foxyface.AppConstants import AppConstants

CHECKBOX_SIZE: int = 18
CHECKBOX_SPACING: int = 6

_BORDER: int = 1


def apply_style(app: QApplication):
    style_sheet = __get_style_sheet()

    def update():
        app.setStyleSheet("")
        app.setStyleSheet(style_sheet)

    app.setStyle("Fusion")
    app.setStyleSheet(style_sheet)
    app.styleHints().colorSchemeChanged.connect(update)


def __get_style_sheet() -> str:
    check_mark = str(AppConstants.get_file_from_assets("check.png")).replace("\\", "/")
    size = CHECKBOX_SIZE - 2 * _BORDER
    return f"""
        QCheckBox {{ spacing: {CHECKBOX_SPACING}px; }}
        QCheckBox::indicator {{
            width: {size}px;
            height: {size}px;
            border: {_BORDER}px solid #808080;
            border-radius: 4px;
            background: palette(base);
        }}
        QCheckBox::indicator:checked {{ border-color: #0067c0; background: #0067c0; image: url("{check_mark}"); }}
        QCheckBox::indicator:disabled {{ background: transparent; }}
        QCheckBox::indicator:checked:disabled {{ border-color: #808080; background: #808080; }}
    """
