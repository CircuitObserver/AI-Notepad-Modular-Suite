import os
import re
import importlib.util
import ollama
from PyQt6.QtCore import QObject, pyqtSignal

PLUGINS_DIR = "plugins"

def clean_model_output(raw_output: str, extract_code: bool = False) -> str:
    """
    Robust extraction utility tailored for diverse LLM outputs.
    Removes <think>...</think> blocks entirely, and pulls source blocks if requested.
    """
    # 1. Clean out recursive or isolated chain-of-thought blocks
    cleaned = re.sub(r'<think>.*?</think>', '', raw_output, flags=re.DOTALL).strip()
    
    if extract_code:
        # 2. Extract targeted Python formatting markdown frames
        python_match = re.search(r"```python\s*(.*?)\s*```", cleaned, re.DOTALL)
        if python_match:
            return python_match.group(1).strip()
            
        # Fallback to generic code blocks if explicit language tag is dropped
        generic_match = re.search(r"```\s*(.*?)\s*```", cleaned, re.DOTALL)
        if generic_match:
            return generic_match.group(1).strip()
            
    return cleaned


class OllamaWorker(QObject):
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, model, prompt):
        super().__init__()
        self.model = model
        self.prompt = prompt

    def run(self):
        try:
            # Extended 10-minute timeout allows reasoning phases to resolve silently
            client = ollama.Client(timeout=600.0)
            response = client.generate(model=self.model, prompt=self.prompt, stream=False)
            raw_text = response.get("response", "").strip()
            
            # Standard custom prompts expect clean text replacements
            processed_text = clean_model_output(raw_text, extract_code=False)
            self.finished.emit(processed_text)
        except Exception as e:
            self.error.emit(str(e))


class PluginGeneratorWorker(QObject):
    finished = pyqtSignal(str, str)
    error = pyqtSignal(str)

    def __init__(self, model, user_description, filename):
        super().__init__()
        self.model = model
        self.user_description = user_description
        self.filename = filename

    def run(self):
        system_doc = (
            "You are an expert PyQt6 software automation developer. Your task is to write a self-contained "
            "Python module that adds a brand-new functional tool window to an IDE/Notepad app. This script will run entirely "
            "locally on the user's machine without AI requests.\n\n"
            "Architecture Guidelines:\n"
            "1. You must declare a global variable: PLUGIN_NAME = \"Feature Name\"\n"
            "2. You must implement a function: run_feature(parent_window)\n"
            "3. The parent_window parameter provides full access to the running application context. "
            "Specifically, parent_window.text_edit is an advanced QPlainTextEdit subclass containing the active document text.\n"
            "4. If UI views are needed (like a Find/Replace box), create a QDialog(parent_window) container inside the function.\n\n"
            "Example Template Layout:\n"
            "```python\n"
            "from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel\n\n"
            "PLUGIN_NAME = \"Document Summary\"\n\n"
            "def run_feature(parent_window):\n"
            "    text_content = parent_window.text_edit.toPlainText()\n"
            "    count = len(text_content)\n"
            "    dialog = QDialog(parent_window)\n"
            "    dialog.setWindowTitle(\"Stats\")\n"
            "    layout = QVBoxLayout(dialog)\n"
            "    layout.addWidget(QLabel(f\"Total Characters: {count}\"))\n"
            "    dialog.setStyleSheet(\"background-color: #252526; color: white;\")\n"
            "    dialog.exec()\n"
            "```\n\n"
            f"User Requirement: {self.user_description}\n\n"
            "CRITICAL: Output ONLY clean executable Python code wrapped inside a single ```python code block. "
            "Do not provide extra chat explanations or conversational filler outside the code block."
        )
        try:
            client = ollama.Client(timeout=600.0)
            response = client.generate(model=self.model, prompt=system_doc, stream=False)
            raw_text = response.get("response", "")
            
            # Extract raw code block, robustly dropping reasoning tags or adjacent markdown text
            compiled_code = clean_model_output(raw_text, extract_code=True)
            self.finished.emit(self.filename, compiled_code)
        except Exception as e:
            self.error.emit(str(e))