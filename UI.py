import sys
import threading
import queue
import os
from dotenv import load_dotenv

from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QLabel, QFrame
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor

import assemblyai as aai
from assemblyai.streaming.v3 import (
    BeginEvent, StreamingClient, StreamingClientOptions,
    StreamingError, StreamingEvents, StreamingParameters,
    TerminationEvent, TurnEvent,
)
from translator import translate
load_dotenv()
API_KEY = os.getenv("ASSEMBLYAI_API_KEY")
msg_queue = queue.Queue()
client = None


def start_session():
    global client
    client = StreamingClient(
        StreamingClientOptions(api_key=API_KEY, api_host="streaming.assemblyai.com")
    )

    def on_begin(self, event: BeginEvent):
        msg_queue.put(("status", "🔴  Live"))

    def on_turn(self, event: TurnEvent):
        if not event.transcript or not event.end_of_turn:
            return
        lang = getattr(event, "language_code", None) or "en"
        text = event.transcript
        if lang == "en":
            msg_queue.put(("en", text))
            threading.Thread(target=lambda: msg_queue.put(("vi", translate(text, "en", "vi"))), daemon=True).start()
        else:
            msg_queue.put(("vi", text))
            threading.Thread(target=lambda: msg_queue.put(("en", translate(text, "vi", "en"))), daemon=True).start()

    def on_terminated(self, event: TerminationEvent):
        msg_queue.put(("status", "⚫  Idle"))

    def on_error(self, error: StreamingError):
        msg_queue.put(("status", f"⚠️  {error}"))

    client.on(StreamingEvents.Begin, on_begin)
    client.on(StreamingEvents.Turn, on_turn)
    client.on(StreamingEvents.Termination, on_terminated)
    client.on(StreamingEvents.Error, on_error)

    client.connect(StreamingParameters(speech_model="whisper-rt", sample_rate=16000, language_detection=True))
    try:
        client.stream(aai.extras.MicrophoneStream(sample_rate=16000))
    finally:
        client.disconnect(terminate=True)


class App(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Interpreter  —  EN ↔ VI")
        self.setMinimumSize(900, 560)
        self.setStyleSheet("background-color: #111111;")
        self.running = False
        self._build()

        self.timer = QTimer()
        self.timer.timeout.connect(self._poll)
        self.timer.start(80)

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 12)
        root.setSpacing(8)

        # Header
        header = QHBoxLayout()
        title = QLabel("AI INTERPRETER")
        title.setFont(QFont("Menlo", 13, QFont.Weight.Bold))
        title.setStyleSheet("color: #f0f0f0;")

        self.status = QLabel("⚫  Idle")
        self.status.setFont(QFont("Menlo", 10))
        self.status.setStyleSheet("color: #555;")

        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.status)
        root.addLayout(header)

        # Divider
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #2a2a2a;")
        root.addWidget(line)

        # Column labels
        col_labels = QHBoxLayout()
        en_lbl = QLabel("🇬🇧  English")
        en_lbl.setFont(QFont("Menlo", 10, QFont.Weight.Bold))
        en_lbl.setStyleSheet("color: #5b9cf6;")

        vi_lbl = QLabel("🇻🇳  Vietnamese")
        vi_lbl.setFont(QFont("Menlo", 10, QFont.Weight.Bold))
        vi_lbl.setStyleSheet("color: #f97316;")

        col_labels.addWidget(en_lbl)
        col_labels.addWidget(vi_lbl)
        root.addLayout(col_labels)

        # Text boxes
        cols = QHBoxLayout()
        cols.setSpacing(12)

        self.en_box = self._textbox()
        self.vi_box = self._textbox()
        cols.addWidget(self.en_box)
        cols.addWidget(self.vi_box)
        root.addLayout(cols)

        # Buttons
        bar = QHBoxLayout()
        self.btn = QPushButton("▶  Start")
        self.btn.setFixedHeight(36)
        self.btn.setFont(QFont("Menlo", 11, QFont.Weight.Bold))
        self.btn.setStyleSheet("background:#5b9cf6; color:#000; border:none; padding: 0 24px; border-radius:4px;")
        self.btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn.clicked.connect(self.toggle)

        clear_btn = QPushButton("Clear")
        clear_btn.setFixedHeight(36)
        clear_btn.setFont(QFont("Menlo", 10))
        clear_btn.setStyleSheet("background:#2a2a2a; color:#888; border:none; padding: 0 16px; border-radius:4px;")
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self.clear)

        bar.addWidget(self.btn)
        bar.addWidget(clear_btn)
        bar.addStretch()
        root.addLayout(bar)

    def _textbox(self):
        box = QTextEdit()
        box.setReadOnly(True)
        box.setFont(QFont("Menlo", 12))
        box.setStyleSheet("background:#1a1a1a; color:#e0e0e0; border:none; padding:10px;")
        return box

    def toggle(self):
        if self.running:
            self.running = False
            self.btn.setText("▶  Start")
            self.btn.setStyleSheet("background:#5b9cf6; color:#000; border:none; padding: 0 24px; border-radius:4px;")
            self.status.setText("⚫  Stopping...")
            if client:
                try:
                    client.disconnect(terminate=True)
                except Exception:
                    pass
        else:
            self.running = True
            self.btn.setText("■  Stop")
            self.btn.setStyleSheet("background:#ef4444; color:#fff; border:none; padding: 0 24px; border-radius:4px;")
            self.status.setText("⏳  Connecting...")
            threading.Thread(target=start_session, daemon=True).start()

    def clear(self):
        self.en_box.clear()
        self.vi_box.clear()

    def _poll(self):
        try:
            while True:
                kind, data = msg_queue.get_nowait()
                if kind == "status":
                    self.status.setText(data)
                    if "Idle" in data:
                        self.running = False
                        self.btn.setText("▶  Start")
                        self.btn.setStyleSheet("background:#5b9cf6; color:#000; border:none; padding: 0 24px; border-radius:4px;")
                elif kind == "en":
                    self.en_box.append(f'<span style="color:#5b9cf6">{data}</span>')
                elif kind == "vi":
                    self.vi_box.append(f'<span style="color:#f97316">{data}</span>')
        except queue.Empty:
            pass


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = App()
    window.show()
    sys.exit(app.exec())