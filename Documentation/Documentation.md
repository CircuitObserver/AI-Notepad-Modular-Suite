# Developer Documentation: Creating Custom Plugins

This documentation serves as a comprehensive technical guide for developing, importing, and executing modular plugins for the AI Notepad++ Modular Suite.

By adhering to the architectural layout, data structures, and context-locking mechanisms detailed below, any external developer or automated AI engine can write a fully compatible application extension.

## 1. Core Plugin Architecture & Lifecycles

The host application handles extensions dynamically through Python's native runtime evaluation tools. At boot time (or when a user manually triggers an import), the host system scans the "/plugins" directory for standard .py modules.

For an external script to register successfully as a valid plugin, it must expose exactly two global components:

### Structural Requirements
1. PLUGIN_NAME (String): A global string variable defining the user-facing text displayed in the host application's Settings menu and tab right-click context layouts.
2. run_feature(parent_window) (Function): The primary execution entry point invoked by the application thread whenever a user selects the plugin.

### Lifecycle Execution Sequence
[User Clicks Menu / Context Option]  
                 │  
                 ▼  
     [Host Calls run_feature()]  
                 │  
                 ▼  
[Plugin Captures Active Tab Reference] ◄─── CRITICAL FOR ACCURACY  
                 │  
                 ▼  
[Execute Dialogs / Manipulate Text Engine]  
                 │  
                 ▼  
     [Return Focus to Active Editor]

## 2. API Reference & The Host Application Hook

When the host invokes run_feature(parent_window), it passes a live object reference of the QMainWindow (the core application class) into the plugin function as parent_window.

### Critical Properties Available via parent_window
To dynamically interact with user documents without breaking layout operations, you must interact with these primary endpoints:

* parent_window.text_edit (Property): Returns a dynamic reference to the active QPlainTextEdit code editor layout instance running in the selected workspace tab. If no tabs are open, this returns None.
* parent_window.tab_widget (Property): Provides access to the application's underlying QTabWidget workspace matrix.

### Active Workspace Lock Isolation

Because the application uses a dynamic workspace layout where a user can swap tabs rapidly while a plugin dialog is running, plugins must never call parent_window.text_edit directly inside sub-loops or nested button trigger connections.

Instead, always lock onto the exact text container active at the exact millisecond the plugin launches:

```python
def run_feature(parent_window):
    # Establish a structural context lock immediately
    target_editor = parent_window.text_edit
    if not target_editor:
        return  # Safeguard against zero-tab anomaly crashes
```

## 3. Working with Text, Selections, and Document Vectors

Every code editor tab is a subclassed QPlainTextEdit. To change text, find items, or insert generation blocks seamlessly, use the underlying document structure model via a QTextCursor.

Read Operations
To inspect what a user has typed or highlighted:

* Get entire file content: target_editor.toPlainText()
* Get raw document layout model: target_editor.document() 
* Get cursor context wrapper: cursor = target_editor.textCursor()
* Extract highlighted text: selected_text = cursor.selectedText()
* Verify active user selection status: cursor.hasSelection() (Returns a boolean)

Write and Edit Block Operations
When modifying text, you should always wrap your actions inside a structural edit block (beginEditBlock() and endEditBlock()). This groups your modifications together so that if the user hits Ctrl+Z, the entire plugin operation is undone in a single step instead of undoing character-by-character.

```python
cursor = target_editor.textCursor()

cursor.beginEditBlock()          # Starts a single undo/redo transaction group  
cursor.removeSelectedText()      # Wipes out current highlighted region  
cursor.insertText("New Text")    # Injects text vector at active position  
cursor.endEditBlock()            # Commits edit transaction block safely  

target_editor.setFocus()         # Always return GUI keyboard focus to the editor pane
```

## 4. UI Integration Guidelines (PyQt6 Standards)

Plugins can launch their own dialog interfaces to gather parameters from users (e.g., matching options, search parameters, configurations). To ensure these dialog windows match the host application's appearance and behave correctly, follow these rules:

* Inherit from QDialog: Always build interfaces inside a standard subclassed QDialog.
* Pass explicit parental tracking references: Pass parent_window into your dialog constructor initialization call (super().init(parent)). This keeps the plugin window linked to the main app layout.
* Use Non-Blocking Layout Execution: Invoke your module layout dialog via .exec(). This opens the interface as a standard system modal, letting the user finish their work before handing control back to the host process loop.

## 5. Complete Blueprint Blueprint Example

Below is an annotated, production-grade template module matching the exact implementation rules specified above. Use this as your standard reference layout when generating new plugins.

```python
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox  
from PyQt6.QtCore import Qt  

# 1. GLOBAL REGISTRATION IDENTIFIER  
PLUGIN_NAME = "Case Inverter Suite"  

# 2. APPLICATION FORWARD-FACING lifecycle RUN HOOK  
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
    class CaseInverterDialog(QDialog):  
        def __init__(self, parent=None):  
            super().__init__(parent)  
            self.setWindowTitle(PLUGIN_NAME)  
            self.resize(350, 110) 
 
            # Setup Layout Elements  
            self.info_label = QLabel("Click invert to flip case of active document or selection:")  
            self.invert_selection_btn = QPushButton("Invert Selected Only")  
            self.invert_all_btn = QPushButton("Invert Entire Document")  
            self.cancel_btn = QPushButton("Cancel") 
 
            # Formulate Layout Matrices  
            main_layout = QVBoxLayout(self) 
            buttons_layout = QHBoxLayout() 
 
            buttons_layout.addWidget(self.invert_selection_btn)  
            buttons_layout.addWidget(self.invert_all_btn)  
            buttons_layout.addWidget(self.cancel_btn) 
 
            main_layout.addWidget(self.info_label)  
            main_layout.addStretch(1)  
            main_layout.addLayout(buttons_layout) 

            # Map Interface Trigger Vectors 
            self.invert_selection_btn.clicked.connect(self.process_selection)
            self.invert_all_btn.clicked.connect(self.process_entire_file)
            self.cancel_btn.clicked.connect(self.reject)

        def process_selection(self):
            cursor = target_editor.textCursor()
            if not cursor.hasSelection():
                QMessageBox.information(self, "No Highlighted Text", "Please highlight a text block first.")
                return 
 
            original_text = cursor.selectedText() 
            # Swap uppercase characters for lowercase and vice-versa
            transformed_text = original_text.swapcase()

            # Execute change safely inside an atomic edit block  
            cursor.beginEditBlock()
            cursor.insertText(transformed_text) 
            cursor.endEditBlock()

            target_editor.setFocus()
            self.accept()
 
        def process_entire_file(self):
            # Access the locked editor's full string buffer directly
            full_text = target_editor.toPlainText()
            if not full_text:
                QMessageBox.information(self, "Empty Document", "Active workspace contains no text.")
                return 
 
            transformed_text = full_text.swapcase()

            # Select everything to cleanly replace the document text vector  
            cursor = target_editor.textCursor()
            cursor.beginEditBlock()
            target_editor.selectAll() 
            target_editor.textCursor().insertText(transformed_text)
            cursor.endEditBlock()

            target_editor.setFocus()
            self.accept()
 
    # 4. MODAL INSTANTIATION TRIGGER  
    dialog = CaseInverterDialog(parent=parent_window)  
    dialog.exec()
```

## 6. Verification and Deployment Steps

To deploy a new plugin module:

* Save the target file using a descriptive name with a standard .py extension (e.g., text_analyzer.py). Avoid using special characters or spaces in the file name.
* Drop or save the file directly into the application's local /plugins directory folder path.
* Open the app, click Settings, and expand the Plugins submenu layout. Your plugin will appear automatically under its declared PLUGIN_NAME string representation. No app restarts or code changes are required.

(Only direct modification requested)