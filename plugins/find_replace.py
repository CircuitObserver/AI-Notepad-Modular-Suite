from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QCheckBox, QMessageBox
)
from PyQt6.QtCore import Qt

PLUGIN_NAME = "Find & Replace"

def run_feature(parent_window):
    """Launch a find and replace dialog pinned safely to the active document at execution time."""
    
    # Capture a structural lock on the editor tab active right now
    target_editor = parent_window.text_edit
    if not target_editor:
        return

    class FindReplaceDialog(QDialog):
        def __init__(self, parent=None):
            super().__init__(parent)
            self.setWindowTitle("Find & Replace")
            self.resize(400, 150)

            # Widgets
            self.find_label = QLabel("Find:")
            self.find_edit = QLineEdit()
            self.replace_label = QLabel("Replace with:")
            self.replace_edit = QLineEdit()

            self.case_cb = QCheckBox("Case Sensitive")
            self.whole_cb = QCheckBox("Whole Word")

            self.find_btn = QPushButton("Find Next")
            self.replace_btn = QPushButton("Replace")
            self.replace_all_btn = QPushButton("Replace All")
            self.cancel_btn = QPushButton("Cancel")

            # Layout
            main_layout = QVBoxLayout(self)

            find_layout = QHBoxLayout()
            find_layout.addWidget(self.find_label)
            find_layout.addWidget(self.find_edit)

            replace_layout = QHBoxLayout()
            replace_layout.addWidget(self.replace_label)
            replace_layout.addWidget(self.replace_edit)

            options_layout = QHBoxLayout()
            options_layout.addWidget(self.case_cb)
            options_layout.addWidget(self.whole_cb)

            buttons_layout = QHBoxLayout()
            buttons_layout.addStretch(1)
            buttons_layout.addWidget(self.find_btn)
            buttons_layout.addWidget(self.replace_btn)
            buttons_layout.addWidget(self.replace_all_btn)
            buttons_layout.addWidget(self.cancel_btn)

            main_layout.addLayout(find_layout)
            main_layout.addLayout(replace_layout)
            main_layout.addLayout(options_layout)
            main_layout.addStretch(1)
            main_layout.addLayout(buttons_layout)

            # Connections
            self.find_btn.clicked.connect(self.find_next)
            self.replace_btn.clicked.connect(self.replace_current)
            self.replace_all_btn.clicked.connect(self.replace_all)
            self.cancel_btn.clicked.connect(self.reject)

        def get_flags(self):
            flags = Qt.TextFlag.FindFlags()
            if self.case_cb.isChecked():
                flags |= Qt.TextFlag.FindCaseSensitively
            else:
                flags &= ~Qt.TextFlag.FindCaseSensitively
            if self.whole_cb.isChecked():
                flags |= Qt.TextFlag.FindWholeWords
            return flags

        def find_next(self):
            search_text = self.find_edit.text()
            if not search_text:
                QMessageBox.information(self, "No Search Text", "Please enter text to find.")
                return
            
            # Isolated structural targets
            doc = target_editor.document()
            cursor = target_editor.textCursor()

            start_pos = cursor.position() + len(search_text)
            flags = self.get_flags()

            found_cursor = doc.find(search_text, start_pos, flags)
            if not found_cursor.isNull():
                target_editor.setTextCursor(found_cursor)
                target_editor.setFocus()
            else:
                # Wrap around search
                found_cursor = doc.find(search_text, 0, flags)
                if not found_cursor.isNull():
                    target_editor.setTextCursor(found_cursor)
                    target_editor.setFocus()
                else:
                    QMessageBox.information(self, "Not Found", f"'{search_text}' not found.")

        def replace_current(self):
            cursor = target_editor.textCursor()
            if cursor.hasSelection():
                selected_text = cursor.selectedText()
                search_text = self.find_edit.text()
                flags = self.get_flags()

                # Check match according to flags
                def matches(text, pattern, case_sensitive, whole_word):
                    if not case_sensitive:
                        text = text.lower()
                        pattern = pattern.lower()
                    if whole_word:
                        return text == pattern
                    else:
                        return pattern in text

                if matches(selected_text, search_text,
                           self.case_cb.isChecked(),
                           self.whole_cb.isChecked()):
                    cursor.insertText(self.replace_edit.text())
                    target_editor.setFocus()
                else:
                    QMessageBox.information(self, "Mismatch", "Selection does not match the find criteria.")
            else:
                self.find_next()

        def replace_all(self):
            search_text = self.find_edit.text()
            if not search_text:
                QMessageBox.information(self, "No Search Text", "Please enter text to find.")
                return
            
            doc = target_editor.document()
            flags = self.get_flags()
            cursor = doc.find(search_text, 0, flags)
            replaced_count = 0

            while not cursor.isNull():
                cursor.beginEditBlock()
                cursor.removeSelectedText()
                cursor.insertText(self.replace_edit.text())
                cursor.endEditBlock()

                replaced_count += 1
                start_pos = cursor.position()
                cursor = doc.find(search_text, start_pos, flags)

            QMessageBox.information(self, "Replace All", f"Replaced {replaced_count} occurrence(s).")
            target_editor.setFocus()

    dialog = FindReplaceDialog(parent=parent_window)
    dialog.exec()