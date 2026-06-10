import os
import re
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QTextEdit, QCheckBox, QKeySequenceEdit, QPushButton, QWidget, QPlainTextEdit
)
from PyQt6.QtGui import QColor, QPainter, QIcon
from PyQt6.QtCore import Qt, QRect, QSize

class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.code_editor = editor

    def sizeHint(self):
        return QSize(self.code_editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.code_editor.line_number_area_paint_event(event)


class AdvancedCodeEditor(QPlainTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.update_line_number_area_width(0)

    def line_number_area_width(self):
        digits = 1
        max_blocks = max(1, self.blockCount())
        while max_blocks >= 10:
            max_blocks /= 10
            digits += 1
        return 15 + self.fontMetrics().horizontalAdvance('9') * digits

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor(33, 33, 33))
        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(QColor(128, 128, 128))
                painter.setFont(self.font())
                painter.drawText(0, top, self.line_number_area.width() - 5, self.fontMetrics().height(),
                                 Qt.AlignmentFlag.AlignRight, number)
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            block_number += 1


class NewFeatureDialog(QDialog):
    def __init__(self, asset_path_func, icon_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create New AI Feature")
        self.setMinimumWidth(400)
        self.setStyleSheet("color: white; background-color: #252526;")
        icon_path = asset_path_func(icon_name)
        if os.path.exists(icon_path): self.setWindowIcon(QIcon(icon_path))
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Feature Name (e.g., Translate to Spanish):"))
        self.name_input = QLineEdit()
        self.name_input.setStyleSheet("background-color: #1e1e1e; color: white; border: 1px solid #333;")
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("AI Prompt Instructions:\n(Use [TEXT] where selection marks target execution)"))
        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText("Translate the following text to Spanish smoothly:\n\n[TEXT]")
        self.prompt_input.setStyleSheet("background-color: #1e1e1e; color: white; border: 1px solid #333;")
        layout.addWidget(self.prompt_input)

        self.hotkey_cb = QCheckBox("Enable Keyboard Shortcut")
        self.hotkey_edit = QKeySequenceEdit()
        self.hotkey_edit.setEnabled(False)
        self.hotkey_cb.toggled.connect(self.hotkey_edit.setEnabled)
        
        hk_layout = QHBoxLayout()
        hk_layout.addWidget(self.hotkey_cb)
        hk_layout.addWidget(self.hotkey_edit)
        layout.addLayout(hk_layout)

        self.menu_cb = QCheckBox("Show in Settings Menu dropdown")
        self.menu_cb.setChecked(True)
        self.context_cb = QCheckBox("Show in Right-Click Context Menu")
        self.context_cb.setChecked(True)
        layout.addWidget(self.menu_cb)
        layout.addWidget(self.context_cb)

        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Save & Register Feature")
        save_btn.clicked.connect(self.validate_and_accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

    def validate_and_accept(self):
        if not self.name_input.text().strip() or not self.prompt_input.toPlainText().strip():
            return
        self.accept()

    def get_data(self):
        return {
            "name": self.name_input.text().strip(),
            "prompt_template": self.prompt_input.toPlainText().strip(),
            "use_hotkey": self.hotkey_cb.isChecked(),
            "hotkey": self.hotkey_edit.keySequence().toString() if self.hotkey_cb.isChecked() else "",
            "show_in_menu": self.menu_cb.isChecked(),
            "show_in_context": self.context_cb.isChecked()
        }


class AIPluginGeneratorDialog(QDialog):
    def __init__(self, asset_path_func, icon_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AI Structural Feature Builder")
        self.setMinimumWidth(500)
        self.setStyleSheet("color: white; background-color: #252526;")
        icon_path = asset_path_func(icon_name)
        if os.path.exists(icon_path): self.setWindowIcon(QIcon(icon_path))
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Describe the application tool windows or actions you want developed:"))
        
        self.desc_input = QTextEdit()
        self.desc_input.setPlaceholderText("e.g., A complete Find and Replace tool box. It should initialize a new modal dialog containing find field, replace field, execution matching triggers...")
        self.desc_input.setStyleSheet("background-color: #1e1e1e; color: white; border: 1px solid #333; font-family: Consolas;")
        layout.addWidget(self.desc_input)

        layout.addWidget(QLabel("Internal Feature System Key (e.g., find_replace):"))
        self.filename_input = QLineEdit()
        self.filename_input.setStyleSheet("background-color: #1e1e1e; color: white; border: 1px solid #333;")
        layout.addWidget(self.filename_input)

        btn_layout = QHBoxLayout()
        self.gen_btn = QPushButton("✨ Compile & Inject Core Feature")
        self.gen_btn.clicked.connect(self.validate_and_accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.gen_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

    def validate_and_accept(self):
        filename = self.filename_input.text().strip()
        if not self.desc_input.toPlainText().strip() or not filename:
            return
        filename = re.sub(r'[^a-zA-Z0-9__]', '', filename.replace('.py', ''))
        self.filename_input.setText(filename + ".py")
        self.accept()