from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox
from PyQt6.QtCore import Qt
import collections
import re

# 1. GLOBAL REGISTRATION IDENTIFIER
PLUGIN_NAME = "Word Counter Dashboard"

# 2. APPLICATION FORWARD-FACING LIFECYCLE RUN HOOK
def run_feature(parent_window):
    """
    Primary execution module invoked by host application layer hook.
    """
    # CRITICAL HOOK: Establish strict workspace tab isolation context lock
    target_editor = parent_window.text_edit
    if not target_editor:
        QMessageBox.warning(parent_window, "Execution Error", "No active document workspace tab found.")
        return

    # 3. INTERNAL PLUGIN DIALOG COMPONENT
    class WordCounterDialog(QDialog):
        def __init__(self, parent=None):
            super().__init__(parent)
            self.setWindowTitle(PLUGIN_NAME)
            self.resize(450, 400)

            # Gather and process metrics immediately
            metrics = self.calculate_metrics()

            # Setup Layout Elements
            self.summary_label = QLabel(
                f"<b>Total Words:</b> {metrics['total_words']} | "
                f"<b>Characters (with spaces):</b> {metrics['total_chars_space']} | "
                f"<b>Characters (no spaces):</b> {metrics['total_chars_no_space']}"
            )
            
            self.table_label = QLabel("<b>Top Keyword Density (Top 10):</b>")
            
            # Setup Keyword Table
            self.density_table = QTableWidget()
            self.density_table.setColumnCount(3)
            self.density_table.setHorizontalHeaderLabels(["Word", "Count", "Density"])
            self.density_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            self.density_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers) # Read-only
            
            self.populate_table(metrics['top_words'], metrics['total_words'])

            self.close_btn = QPushButton("Close Dashboard")

            # Formulate Layout Matrices
            main_layout = QVBoxLayout(self)
            
            main_layout.addWidget(self.summary_label)
            main_layout.addSpacing(10)
            main_layout.addWidget(self.table_label)
            main_layout.addWidget(self.density_table)
            main_layout.addSpacing(10)
            
            button_layout = QHBoxLayout()
            button_layout.addStretch(1)
            button_layout.addWidget(self.close_btn)
            main_layout.addLayout(button_layout)

            # Map Interface Trigger Vectors
            self.close_btn.clicked.connect(self.accept)

        def calculate_metrics(self):
            """
            Extracts text safely using the isolated editor reference and parses word statistics.
            """
            # Access the locked editor's full string buffer directly
            full_text = target_editor.toPlainText()
            
            # Basic counting
            total_chars_space = len(full_text)
            total_chars_no_space = len(full_text.replace(" ", "").replace("\n", "").replace("\r", ""))
            
            # Normalize and find words using a regex token pattern
            words = re.findall(r'\b\w+\b', full_text.lower())
            total_words = len(words)
            
            # Calculate top frequencies (excluding common stop words can be added here if desired)
            word_counts = collections.Counter(words)
            top_words = word_counts.most_common(10)
            
            return {
                "total_words": total_words,
                "total_chars_space": total_chars_space,
                "total_chars_no_space": total_chars_no_space,
                "top_words": top_words
            }

        def populate_table(self, top_words, total_words):
            """
            Dynamically populates the QTableWidget with word frequency and percentage data.
            """
            self.density_table.setRowCount(len(top_words))
            
            for row, (word, count) in enumerate(top_words):
                density_percentage = (count / total_words * 100) if total_words > 0 else 0.0
                
                word_item = QTableWidgetItem(word)
                count_item = QTableWidgetItem(str(count))
                density_item = QTableWidgetItem(f"{density_percentage:.2f}%")
                
                # Align numbers cleanly to the right
                count_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                density_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                
                self.density_table.setItem(row, 0, word_item)
                self.density_table.setItem(row, 1, count_item)
                self.density_table.setItem(row, 2, density_item)

    # 4. MODAL INSTANTIATION TRIGGER
    dialog = WordCounterDialog(parent=parent_window)
    dialog.exec()
    
    # Return UI control/keyboard focus cleanly back to the text engine layout
    target_editor.setFocus()