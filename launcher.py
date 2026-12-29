import re
import sys
from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate, QProcess
from PySide6.QtGui import QColor, QTextCharFormat
from PySide6.QtWidgets import (QApplication, QCalendarWidget, QDialog, QLabel,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

import app as practice

HERE = Path(__file__).parent
PLAN = HERE / "plan.json"
WEEKS = HERE / "weeks"


class Launcher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Commitment App")
        self.setMinimumWidth(420)
        WEEKS.mkdir(exist_ok=True)
        layout = QVBoxLayout(self)
        self.buttons = []
        for label, action in (("Previous week", self.previous),
                              ("Continue this week", self.current),
                              ("Next week", self.next_week),
                              ("Practice calendar", self.calendar)):
            button = QPushButton(label)
            button.clicked.connect(action)
            layout.addWidget(button)
            self.buttons.append(button)
        self.status = QLabel(wordWrap=True)
        layout.addWidget(self.status)
        self.process = None
        self.window = None

    def open_practice(self, plan, review):
        if self.window:
            self.window.timer.stop()
            self.window.web.setHtml("")
            self.window.close()
        self.window = practice.App(plan, review)
        self.window.show()

    def previous(self):
        old = sorted(WEEKS.glob("week-*.json"))
        if not old:
            self.status.setText("No previous week yet.")
            return
        self.open_practice(old[-1], True)

    def current(self):
        steps = practice.json.loads(PLAN.read_text(encoding="utf-8"))
        if not any(step["type"] == "text" for step in steps):
            self.open_practice(PLAN, False)
            return
        for button in self.buttons:
            button.setEnabled(False)
        self.status.setText("Finding videos...")
        self.run("add_videos.py", "", self.ready)

    def ready(self, code):
        self.finish("" if code == 0 else f"Videos failed: {self.error_line()}")
        self.open_practice(PLAN, False)

    def calendar(self):
        log = HERE / "PROGRESS.md"
        text = log.read_text(encoding="utf-8") if log.exists() else ""
        days = {line.split()[2 if line.startswith("## ") else 1]
                for line in text.splitlines()
                if re.match(r"(- |## Session )\d{4}-", line) and "(review)" not in line}
        dialog = QDialog(self)
        dialog.setWindowTitle("Practice calendar")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(f"{len(days)} days practised"))
        calendar = QCalendarWidget()
        mark = QTextCharFormat()
        mark.setBackground(QColor("#e0a43a"))
        mark.setForeground(QColor("#17212b"))
        for day in days:
            calendar.setDateTextFormat(QDate.fromString(day, "yyyy-MM-dd"), mark)
        layout.addWidget(calendar)
        dialog.resize(480, 380)
        dialog.exec()

    def next_week(self):
        answer = QMessageBox.question(self, "Start next week", "Make a new plan now?")
        if answer != QMessageBox.Yes:
            return
        if self.window:
            self.window.timer.stop()
            self.window.web.setHtml("")
            self.window.close()
        for button in self.buttons:
            button.setEnabled(False)
        self.backup = PLAN.read_bytes()
        self.status.setText("Writing next week's plan...")
        self.run("generate_plan.py", "", self.planned)

    def run(self, script, text, then):
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(HERE))
        self.process.finished.connect(lambda code, _: then(code))
        self.process.start(sys.executable, ["-X", "utf8", str(HERE / script)])
        self.process.write(text.encode())
        self.process.closeWriteChannel()

    def error_line(self):
        lines = bytes(self.process.readAllStandardError()).decode(errors="replace").strip()
        return lines.splitlines()[-1] if lines else "unknown error"

    def finish(self, message):
        self.status.setText(message)
        for button in self.buttons:
            button.setEnabled(True)

    def planned(self, code):
        if code != 0:
            self.finish(f"No new plan, so nothing changed. {self.error_line()}")
            return
        number = len(list(WEEKS.glob("week-*.json"))) + 1
        (WEEKS / f"week-{number:03}.json").write_bytes(self.backup)
        progress = practice.load_progress()
        progress.pop(date.today().isoformat(), None)  # old checkmarks don't apply
        practice.PROGRESS.write_text(practice.json.dumps(progress, indent=2), encoding="utf-8")
        self.status.setText("Finding videos...")
        self.run("add_videos.py", "", self.videos_added)

    def videos_added(self, code):
        if code == 0:
            self.finish("Next week is ready. Press Continue this week.")
        else:
            self.finish(f"Plan saved, but videos failed: {self.error_line()}")


if __name__ == "__main__":
    qt = QApplication(sys.argv)
    qt.setStyleSheet(practice.STYLE)
    window = Launcher()
    window.show()
    sys.exit(qt.exec())
