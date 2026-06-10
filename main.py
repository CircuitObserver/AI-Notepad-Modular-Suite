import sys
import os
import json
import shutil
import importlib.util
import ollama
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QMessageBox, QMenu, QComboBox, 
    QPushButton, QVBoxLayout, QHBoxLayout, QDialog, QTabWidget, QTabBar,
    QListWidget, QListWidgetItem, QLabel, QLineEdit, QCheckBox
)
from PyQt6.QtGui import QAction, QKeySequence, QFont, QPalette, QColor, QIcon
from PyQt6.QtCore import Qt, QThread

# Modular Architecture Dependencies Imports
from ui_components import AdvancedCodeEditor, NewFeatureDialog
from core_logic import OllamaWorker, PLUGINS_DIR

CONFIG_FILE = "config.json"
ICON_NAME = "app_icon.ico"

def get_asset_path(filename):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, filename)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)


# --- NEW SETTINGS WINDOW: AI Feature Configuration & Reordering Manager ---
class AIFeaturesManagerDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.setWindowTitle("AI Features Manager")
        self.resize(500, 400)
        
        icon_path = get_asset_path(ICON_NAME)
        if os.path.exists(icon_path): 
            self.setWindowIcon(QIcon(icon_path))
            
        self.init_ui()
        self.load_features()
        
    def init_ui(self):
        main_layout = QHBoxLayout(self)
        
        # Left side: Feature List
        left_layout = QVBoxLayout()
        left_layout.addWidget(QLabel("Registered AI Features (Drag or use buttons to reorder):"))
        self.list_widget = QListWidget()
        self.list_widget.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.list_widget.model().layoutChanged.connect(self.on_list_reordered)
        left_layout.addWidget(self.list_widget)
        main_layout.addLayout(left_layout, stretch=3)
        
        # Right side: Control Buttons
        right_layout = QVBoxLayout()
        right_layout.addSpacing(20)
        
        self.add_btn = QPushButton("Add Feature...")
        self.delete_btn = QPushButton("Delete Selected")
        self.up_btn = QPushButton("Move Up")
        self.down_btn = QPushButton("Move Down")
        self.hide_checkbox = QCheckBox("Show in Menu")
        self.hide_checkbox.setEnabled(False)
        
        right_layout.addWidget(self.add_btn)
        right_layout.addWidget(self.delete_btn)
        right_layout.addSpacing(15)
        right_layout.addWidget(self.up_btn)
        right_layout.addWidget(self.down_btn)
        right_layout.addSpacing(15)
        right_layout.addWidget(self.hide_checkbox)
        right_layout.addStretch()
        
        self.close_btn = QPushButton("Close")
        right_layout.addWidget(self.close_btn)
        main_layout.addLayout(right_layout, stretch=1)
        
        # Connections
        self.add_btn.clicked.connect(self.add_feature)
        self.delete_btn.clicked.connect(self.delete_feature)
        self.up_btn.clicked.connect(lambda: self.move_item(-1))
        self.down_btn.clicked.connect(lambda: self.move_item(1))
        self.list_widget.itemSelectionChanged.connect(self.on_selection_changed)
        self.hide_checkbox.toggled.connect(self.on_hide_toggled)
        self.close_btn.clicked.connect(self.accept)
        
    def load_features(self):
        self.list_widget.clear()
        for idx, prompt_cfg in enumerate(self.parent_window.settings.get("custom_prompts", [])):
            item = QListWidgetItem(prompt_cfg.get("name", "Unnamed Feature"))
            # Storing structural copy layout directly inside item user data structures
            item.setData(Qt.ItemDataRole.UserRole, prompt_cfg)
            
            # Dim entry visual texture slightly if hidden from dropdowns
            if not prompt_cfg.get("show_in_menu", True):
                item.setForeground(QColor(130, 130, 130))
                item.setText(f"{prompt_cfg.get('name')} (Hidden)")
                
            self.list_widget.addItem(item)
            
    def on_selection_changed(self):
        selected = self.list_widget.selectedItems()
        if not selected:
            self.delete_btn.setEnabled(False)
            self.up_btn.setEnabled(False)
            self.down_btn.setEnabled(False)
            self.hide_checkbox.setEnabled(False)
            return
            
        self.delete_btn.setEnabled(True)
        self.up_btn.setEnabled(self.list_widget.row(selected[0]) > 0)
        self.down_btn.setEnabled(self.list_widget.row(selected[0]) < self.list_widget.count() - 1)
        
        cfg = selected[0].data(Qt.ItemDataRole.UserRole)
        self.hide_checkbox.blockSignals(True)
        self.hide_checkbox.setEnabled(True)
        self.hide_checkbox.setChecked(cfg.get("show_in_menu", True))
        self.hide_checkbox.blockSignals(False)
        
    def add_feature(self):
        dialog = NewFeatureDialog(get_asset_path, ICON_NAME, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            feature_data = dialog.get_data()
            self.parent_window.settings["custom_prompts"].append(feature_data)
            self.parent_window.save_settings()
            self.load_features()
            self.parent_window.register_custom_prompts()
            
    def delete_feature(self):
        selected = self.list_widget.selectedItems()
        if not selected: return
        row = self.list_widget.row(selected[0])
        
        reply = QMessageBox.question(
            self, "Confirm Deletion", 
            f"Are you sure you want to remove the '{selected[0].text()}' AI structural macro feature layers?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.parent_window.settings["custom_prompts"].pop(row)
            self.parent_window.save_settings()
            self.load_features()
            self.parent_window.register_custom_prompts()
            
    def move_item(self, steps):
        selected = self.list_widget.selectedItems()
        if not selected: return
        current_row = self.list_widget.row(selected[0])
        next_row = current_row + steps
        
        # Boundary constraints
        if next_row < 0 or next_row >= self.list_widget.count(): return
        
        # Synchronize configuration structure sequences
        prompts = self.parent_window.settings["custom_prompts"]
        prompts[current_row], prompts[next_row] = prompts[next_row], prompts[current_row]
        
        self.parent_window.save_settings()
        self.load_features()
        self.list_widget.setCurrentRow(next_row)
        self.parent_window.register_custom_prompts()
        
    def on_list_reordered(self):
        # Sync structural sequence layout array tracking rules when internal internal drops complete
        new_prompts = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            new_prompts.append(item.data(Qt.ItemDataRole.UserRole))
        self.parent_window.settings["custom_prompts"] = new_prompts
        self.parent_window.save_settings()
        self.parent_window.register_custom_prompts()
        
    def on_hide_toggled(self, is_checked):
        selected = self.list_widget.selectedItems()
        if not selected: return
        row = self.list_widget.row(selected[0])
        
        self.parent_window.settings["custom_prompts"][row]["show_in_menu"] = is_checked
        self.parent_window.save_settings()
        self.load_features()
        self.list_widget.setCurrentRow(row)
        self.parent_window.register_custom_prompts()


class NotepadApp(QMainWindow):
    def __init__(self):
        super().__init__()
        os.makedirs(PLUGINS_DIR, exist_ok=True)
        
        self.settings = {
            "current_model": "llama3",
            "geometry": [100, 100, 1050, 750],
            "custom_prompts": []
        }
        
        self.plugins = {}
        self.dynamic_actions = [] 
        
        self.load_settings()
        self.init_ui()
        self.apply_premium_dark_theme()
        self.load_plugins()
        self.register_custom_prompts()

    @property
    def text_edit(self):
        """
        Dynamically returns the code editor instance of the currently active tab.
        Preserves complete backward compatibility with external plugin components.
        """
        current_widget = self.tab_widget.currentWidget()
        return current_widget if current_widget else None

    def init_ui(self):
        self.setWindowTitle("AI Notepad Modular Suite")
        geom = self.settings.get("geometry", [100, 100, 1050, 750])
        self.setGeometry(geom[0], geom[1], geom[2], geom[3])

        icon_path = get_asset_path(ICON_NAME)
        if os.path.exists(icon_path): 
            self.setWindowIcon(QIcon(icon_path))

        # --- Tab System Core Configuration ---
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)  
        self.tab_widget.setMovable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        self.tab_widget.currentChanged.connect(self.update_status_bar)
        
        # Minimalist UI Inline "+" Button 
        self.add_tab_btn = QPushButton("+")
        self.add_tab_btn.setFixedSize(28, 24)
        self.add_tab_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_tab_btn.setToolTip("New Tab (Ctrl+N)")
        self.add_tab_btn.clicked.connect(lambda: self.add_new_tab())
        
        self.tab_widget.setCornerWidget(self.add_tab_btn, Qt.Corner.TopRightCorner)
        self.setCentralWidget(self.tab_widget)
        
        # Initialize first workspace
        self.add_new_tab()

        # --- Menu System Construction ---
        menubar = self.menuBar()
        
        # File Architecture
        file_menu = menubar.addMenu("&File")
        file_menu.addAction(QAction("New Tab", self, shortcut=QKeySequence.StandardKey.New, triggered=lambda: self.add_new_tab()))
        file_menu.addAction(QAction("Open File...", self, shortcut=QKeySequence.StandardKey.Open, triggered=self.open_file))
        file_menu.addAction(QAction("Save", self, shortcut=QKeySequence.StandardKey.Save, triggered=self.save_file))
        file_menu.addAction(QAction("Save As...", self, shortcut="Ctrl+Shift+S", triggered=self.save_file_as))
        file_menu.addAction(QAction("Close Tab", self, shortcut="Ctrl+W", triggered=lambda: self.close_tab(self.tab_widget.currentIndex())))
        file_menu.addSeparator()
        file_menu.addAction(QAction("Exit", self, shortcut="Ctrl+Q", triggered=self.close))

        # View Layouts
        view_menu = menubar.addMenu("&View")
        view_menu.addAction(QAction("Zoom In", self, shortcut="Ctrl++", triggered=lambda: self.text_edit.zoomIn() if self.text_edit else None))
        view_menu.addAction(QAction("Zoom Out", self, shortcut="Ctrl+-", triggered=lambda: self.text_edit.zoomOut() if self.text_edit else None))

        # Settings & Core AI Features
        self.settings_menu = menubar.addMenu("&Settings")
        model_act = QAction("Select Ollama Model...", self, triggered=self.open_model_config)
        import_act = QAction("Import External Plugin...", self, triggered=self.import_plugin_dialog)
        
        # NEW MANAGER ATTACHMENT POINT
        manage_ai_act = QAction("AI Features Manager...", self, triggered=self.open_ai_features_manager)
        
        self.settings_menu.addActions([model_act, import_act, manage_ai_act, self.settings_menu.addSeparator()])
        
        self.settings_plugins_submenu = QMenu("Plugins", self)
        self.settings_menu.addMenu(self.settings_plugins_submenu)
        self.settings_menu.addSeparator()
        
        grammar_act = QAction("Fix Grammar & Spelling", self, shortcut="Ctrl+Shift+C", triggered=self.run_base_grammar_check)
        self.settings_menu.addAction(grammar_act)
        
        self.update_status_bar()

    def open_ai_features_manager(self):
        dialog = AIFeaturesManagerDialog(self)
        dialog.exec()

    def apply_premium_dark_theme(self):
        """Applies a clean, unified modern IDE stylesheet with visible text-based close elements."""
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(30, 30, 33))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(240, 240, 240))
        palette.setColor(QPalette.ColorRole.Base, QColor(18, 18, 18))
        palette.setColor(QPalette.ColorRole.Text, QColor(225, 225, 225))
        self.setPalette(palette)
        
        self.setStyleSheet("""
            QMainWindow, QDialog {
                background-color: #1e1e21;
                color: #e0e0e0;
            }
            QMenuBar { 
                background-color: #1e1e21; 
                color: #b5b5b5; 
                padding: 4px;
                font-family: 'Segoe UI', Arial;
                font-size: 12px;
                border-bottom: 1px solid #2d2d30;
            }
            QMenuBar::item {
                background: transparent;
                padding: 4px 10px;
                border-radius: 4px;
            }
            QMenuBar::item:selected { 
                background-color: #2d2d30; 
                color: #ffffff;
            }
            QMenu { 
                background-color: #1e1e21; 
                color: #e0e0e0; 
                border: 1px solid #2d2d30;
                font-family: 'Segoe UI', Arial;
                padding: 4px 0px;
            }
            QMenu::item {
                padding: 6px 24px;
            }
            QMenu::item:selected { 
                background-color: #007acc; 
                color: #ffffff;
            }
            QMenu::separator {
                height: 1px;
                background-color: #2d2d30;
                margin: 4px 0px;
            }
            QTabWidget::pane { 
                border: 1px solid #2d2d30; 
                background: #121212; 
                top: -1px;
            }
            QTabBar {
                background-color: #1e1e21;
                qproperty-drawBase: 0;
            }
            QTabBar::tab { 
                background: #1e1e21; 
                color: #969696; 
                padding: 6px 30px 6px 14px;  
                border: 1px solid transparent;
                border-bottom: 1px solid #2d2d30;
                font-family: 'Segoe UI', Arial;
                font-size: 12px;
                min-width: 95px;
            }
            QTabBar::tab:hover {
                background: #252526;
                color: #dcdcdc;
            }
            QTabBar::tab:selected { 
                background: #121212; 
                color: #ffffff; 
                border-top: 2px solid #007acc;
                border-left: 1px solid #2d2d30;
                border-right: 1px solid #2d2d30;
                border-bottom: 1px solid #121212;
                font-weight: normal;
            }
            
            QTabBar::close-button {
                subcontrol-position: right;
                subcontrol-origin: margin;
                right: 6px;
                width: 14px;
                height: 14px;
                border-radius: 2px;
                image: url(no-file-needed); 
                background-color: transparent;
            }
            QTabBar::close-button:hover {
                background-color: #e81123;
            }
            
            QListWidget {
                background-color: #121212;
                border: 1px solid #2d2d30;
                color: #e0e0e0;
                padding: 5px;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 6px;
                border-bottom: 1px solid #1e1e21;
            }
            QListWidget::item:selected {
                background-color: #007acc;
                color: white;
            }
            
            QPushButton {
                background-color: #2d2d30;
                color: #dcdcdc;
                border: 1px solid #3e3e42;
                border-radius: 4px;
                font-family: 'Segoe UI', Arial;
                font-size: 12px;
                padding: 5px 12px;
                min-height: 18px;
            }
            QPushButton:hover {
                background-color: #3e3e42;
                color: #ffffff;
                border-color: #555555;
            }
            QPushButton:pressed {
                background-color: #007acc;
                border-color: #007acc;
            }
            QPushButton:disabled {
                background-color: #1e1e21;
                color: #555555;
                border-color: #2d2d30;
            }
            QStatusBar { 
                background-color: #1e1e21; 
                color: #858585; 
                font-family: 'Segoe UI', Arial;
                font-size: 11px;
                border-top: 1px solid #2d2d30;
                padding-left: 5px;
            }
        """)

        self.add_tab_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #858585;
                border: none;
                border-radius: 3px;
                font-size: 15px;
                font-weight: bold;
                margin-right: 6px;
                margin-top: 2px;
                padding: 0px;
                min-height: 0px;
            }
            QPushButton:hover {
                background-color: #2d2d30;
                color: #ffffff;
            }
            QPushButton:pressed {
                background-color: #007acc;
                color: #ffffff;
            }
        """)

    def add_new_tab(self, name="Untitled", content="", file_path=None):
        if not isinstance(name, str):
            name = "Untitled"
            
        editor = AdvancedCodeEditor()
        editor.setFont(QFont("Consolas", 11))
        editor.setPlainText(content)
        editor.file_path = file_path
        
        editor.setStyleSheet("QPlainTextEdit { background-color: #121212; color: #d4d4d4; border: none; padding: 4px; }")
        
        editor.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        editor.customContextMenuRequested.connect(self.show_context_menu)
        
        index = self.tab_widget.addTab(editor, name)
        self.tab_widget.setCurrentIndex(index)
        self.update_status_bar()
        return editor

    def close_tab(self, index):
        if index < 0 or self.tab_widget.count() == 0:
            return
            
        widget = self.tab_widget.widget(index)
        if widget:
            widget.deleteLater()
        self.tab_widget.removeTab(index)
        
        if self.tab_widget.count() == 0:
            self.add_new_tab()
        self.update_status_bar()

    def update_status_bar(self):
        editor = self.text_edit
        if editor and hasattr(editor, 'file_path') and editor.file_path:
            file_lbl = os.path.basename(editor.file_path)
            self.setWindowTitle(f"AI Notepad Modular Suite - {editor.file_path}")
        else:
            file_lbl = "Untitled Workspace"
            self.setWindowTitle("AI Notepad Modular Suite")
            
        self.statusBar().showMessage(f"  Active Tab: {file_lbl}   |   Model: {self.settings.get('current_model', 'N/A')}")

    def load_settings(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f: self.settings.update(json.load(f))
            except Exception: pass

    def save_settings(self):
        geom = self.geometry()
        self.settings["geometry"] = [geom.x(), geom.y(), geom.width(), geom.height()]
        try:
            with open(CONFIG_FILE, "w") as f: json.dump(self.settings, f, indent=4)
        except Exception: pass

    def closeEvent(self, event):
        self.save_settings()
        event.accept()

    def register_custom_prompts(self):
        for action in self.dynamic_actions:
            self.removeAction(action)
            self.settings_menu.removeAction(action)
        self.dynamic_actions.clear()

        # Iterate via sorted ordering sequence managed by AIFeaturesManager Dialog
        for prompt_cfg in self.settings.get("custom_prompts", []):
            # Evaluate Hotkeys independently of menu visibility settings
            act = QAction(f"{prompt_cfg['name']}", self, triggered=lambda checked, cfg=prompt_cfg: self.run_custom_prompt_action(cfg))
            if prompt_cfg.get("use_hotkey") and prompt_cfg.get("hotkey"):
                act.setShortcut(QKeySequence(prompt_cfg["hotkey"]))
                self.addAction(act)
                
            # Respect "show_in_menu" visibility setting
            if prompt_cfg.get("show_in_menu", True): 
                self.settings_menu.addAction(act)
                
            self.dynamic_actions.append(act)

    def run_custom_prompt_action(self, cfg):
        if not self.text_edit: return
        cursor = self.text_edit.textCursor()
        if not cursor.hasSelection(): return
        template = cfg.get("prompt_template", "[TEXT]")
        prompt = template.replace("[TEXT]", cursor.selectedText()) if "[TEXT]" in template else f"{template}\n\n{cursor.selectedText()}"
        prompt += "\n\nOutput ONLY the direct modification requested."
        self.queue_ai_task(prompt)

    def queue_ai_task(self, prompt):
        if not self.text_edit: return
        
        origin_editor = self.text_edit
        self.statusBar().showMessage("  AI Processing structural prompt transformation layer...")
        origin_editor.setEnabled(False) 
        
        self.thread = QThread()
        self.worker = OllamaWorker(self.settings["current_model"], prompt)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        
        self.worker.finished.connect(lambda response: self.handle_ai_success(response, origin_editor))
        self.worker.error.connect(self.handle_ai_failure)
        self.worker.finished.connect(self.thread.quit)
        self.worker.error.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.error.connect(self.worker.deleteLater)
        
        self.thread.destroyed.connect(lambda: origin_editor.setEnabled(True))
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def handle_ai_success(self, response_text, target_editor):
        self.update_status_bar()
        if response_text and target_editor:
            cursor = target_editor.textCursor()
            cursor.insertText(response_text)

    def handle_ai_failure(self, error_message):
        self.update_status_bar()
        QMessageBox.critical(self, "Pipeline Error", error_message)

    def run_base_grammar_check(self):
        if not self.text_edit: return
        cursor = self.text_edit.textCursor()
        if not cursor.hasSelection(): return
        self.queue_ai_task(f"Correct the grammar and spelling of this text. Output ONLY the corrected text:\n\n{cursor.selectedText()}")

    def show_context_menu(self, pos):
        if not self.text_edit: return
        menu = QMenu(self)
        cursor = self.text_edit.textCursor()
        has_sel = cursor.hasSelection()

        undo = QAction("Undo", self, triggered=self.text_edit.undo)
        cut = QAction("Cut", self, triggered=self.text_edit.cut)
        copy = QAction("Copy", self, triggered=self.text_edit.copy)
        paste = QAction("Paste", self, triggered=self.text_edit.paste)
        cut.setEnabled(has_sel)
        copy.setEnabled(has_sel)
        menu.addActions([undo, menu.addSeparator(), cut, copy, paste, menu.addSeparator()])

        grammar_act = QAction("Fix Grammar & Spelling", self, triggered=self.run_base_grammar_check)
        grammar_act.setEnabled(has_sel)
        menu.addAction(grammar_act)

        if self.plugins:
            menu.addSeparator()
            context_plugins_submenu = QMenu("Plugins", self)
            for p_id, mod in self.plugins.items():
                act = QAction(f"{mod.PLUGIN_NAME}", self, triggered=lambda checked, m=mod: self.run_plugin_action(m))
                context_plugins_submenu.addAction(act)
            menu.addMenu(context_plugins_submenu)

        custom_prompts = [cfg for cfg in self.settings.get("custom_prompts", []) if cfg.get("show_in_context", True)]
        if custom_prompts:
            menu.addSeparator()
            for cfg in custom_prompts:
                act = QAction(f"{cfg['name']}", self, triggered=lambda checked, c=cfg: self.run_custom_prompt_action(c))
                act.setEnabled(has_sel)
                menu.addAction(act)

        menu.exec(self.text_edit.viewport().mapToGlobal(pos))

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open Document", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                if self.tab_widget.count() == 1 and self.text_edit.toPlainText() == "" and not self.text_edit.file_path:
                    self.close_tab(0)
                
                self.add_new_tab(name=os.path.basename(file_path), content=content, file_path=file_path)
            except Exception as e: QMessageBox.critical(self, "Error", str(e))

    def save_file(self):
        editor = self.text_edit
        if not editor: return
        
        if hasattr(editor, 'file_path') and editor.file_path:
            try:
                with open(editor.file_path, "w", encoding="utf-8") as f: 
                    f.write(editor.toPlainText())
                self.update_status_bar()
            except Exception as e: QMessageBox.critical(self, "Error", str(e))
        else:
            self.save_file_as()

    def save_file_as(self):
        editor = self.text_edit
        if not editor: return
        
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Document As", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            editor.file_path = file_path
            self.tab_widget.setTabText(self.tab_widget.currentIndex(), os.path.basename(file_path))
            self.save_file()

    def open_model_config(self):
        try: models = [m['model'] for m in ollama.list().get('models', [])]
        except: models = []
        if not models: return
        diag = QDialog(self)
        icon_path = get_asset_path(ICON_NAME)
        if os.path.exists(icon_path): diag.setWindowIcon(QIcon(icon_path))
        v = QVBoxLayout(diag)
        box = QComboBox()
        box.addItems(models)
        idx = box.findText(self.settings.get("current_model", ""))
        if idx >= 0: box.setCurrentIndex(idx)
        v.addWidget(box)
        btn = QPushButton("Confirm")
        btn.clicked.connect(diag.accept)
        v.addWidget(btn)
        if diag.exec() == QDialog.DialogCode.Accepted:
            self.settings["current_model"] = box.currentText()
            self.update_status_bar()
            self.save_settings()

    def load_plugins(self):
        self.plugins.clear()
        if hasattr(self, 'settings_plugins_submenu'):
            self.settings_plugins_submenu.clear()
            
        for file in os.listdir(PLUGINS_DIR):
            if file.endswith(".py") and file != "__init__.py":
                try:
                    spec = importlib.util.spec_from_file_location(file[:-3], os.path.join(PLUGINS_DIR, file))
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    
                    if hasattr(mod, "PLUGIN_NAME") and hasattr(mod, "run_feature"):
                        self.plugins[file[:-3]] = mod
                        if hasattr(self, 'settings_plugins_submenu'):
                            act = QAction(f"{mod.PLUGIN_NAME}", self, triggered=lambda checked, m=mod: self.run_plugin_action(m))
                            self.settings_plugins_submenu.addAction(act)
                            
                except Exception as e:
                    print(f"Failed loading plugin {file}: {e}")

    def import_plugin_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Import Plugin", "", "Python Files (*.py)")
        if file_path:
            shutil.copy(file_path, os.path.join(PLUGINS_DIR, os.path.basename(file_path)))
            self.load_plugins()

    def run_plugin_action(self, module):
        try:
            module.run_feature(self)
        except Exception as e:
            QMessageBox.critical(self, "Plugin Runtime Error", f"The application extension module crashed:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = NotepadApp()
    window.show()
    sys.exit(app.exec())
