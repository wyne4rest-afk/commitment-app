import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QListWidget,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

HERE = Path(__file__).parent
PROGRESS = HERE / "progress.json"

STYLE = """
QWidget { background: #17212b; color: #eef1f4; font: 15px 'Segoe UI'; }
QPushButton { background: #2b3b4a; border: 0; border-radius: 6px; padding: 10px 18px; }
QPushButton:hover, QPushButton:focus { background: #3b5266; }
QListWidget { background: #101820; border: 0; }
QListWidget::item { padding: 14px; border-bottom: 1px solid #2b3b4a; }
QListWidget::item:selected { background: #e0a43a; color: #17212b; }
"""


def youtube_id(source):
    match = re.search(r"(?:v=|youtu\.be/|shorts/|embed/|^)([\w-]{11})(?:$|[?&])", source)
    return match.group(1) if match else None


def load_progress():
    try:
        return json.loads(PROGRESS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


class App(QWidget):
    def __init__(self, plan=HERE / "plan.json", review=False):
        super().__init__()
        self.review = review
        self.setWindowTitle("Commitment App")
        self.resize(1100, 650)
        self.steps = json.loads(Path(plan).read_text(encoding="utf-8"))

        saved = {} if review else load_progress().get(date.today().isoformat(), {})
        self.done = {i for i in saved.get("done", []) if i < len(self.steps)}
        self.index = min(saved.get("current", 0), len(self.steps) - 1)
        if saved.get("left") == 0:  # last session ended, so start clean
            self.done, self.index = set(), 0
        self.total = 15 * 60
        self.left = saved.get("left") or self.total  # a finished clock starts over
        self.started = False

        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self.tick)

        self.text = QLabel(wordWrap=True, alignment=Qt.AlignCenter)
        self.text.setStyleSheet("font-size: 26px; padding: 30px;")
        self.image = QLabel(alignment=Qt.AlignCenter)
        self.web = QWebEngineView()
        self.web.settings().setAttribute(
            QWebEngineSettings.PlaybackRequiresUserGesture, False)
        self.stage = QStackedWidget()
        for widget in (self.text, self.image, self.web):
            self.stage.addWidget(widget)

        self.cards = QListWidget(wordWrap=True)
        self.cards.setFixedWidth(280)
        self.cards.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.cards.itemClicked.connect(lambda item: self.show_step(self.cards.row(item)))

        self.clock = QLabel()
        self.pause_button = self.button("Start", self.toggle)
        controls = QHBoxLayout()
        controls.addWidget(self.button("Back", lambda: self.show_step(self.index - 1)))
        controls.addWidget(self.pause_button)
        controls.addWidget(self.button("Done, next", self.next_step))
        controls.addWidget(self.button("Open in browser", self.open_browser))
        controls.addStretch()
        controls.addWidget(self.clock)

        top = QHBoxLayout()
        top.addWidget(self.stage, 1)
        top.addWidget(self.cards)
        layout = QVBoxLayout(self)
        layout.addLayout(top, 1)
        self.note = QLabel(wordWrap=True)
        layout.addWidget(self.note)
        layout.addLayout(controls)

        self.refresh_cards()
        self.text.setText("Ready for your practice?\n\nGet your guitar, then press Start.")
        self.update_clock()

    def button(self, label, action):
        button = QPushButton(label)
        button.clicked.connect(action)
        return button

    def toggle(self):
        if not self.started:
            self.show_step(self.index)
        elif self.timer.isActive():
            self.timer.stop()
            self.web.page().runJavaScript(self.player_command("pauseVideo"))
            self.pause_button.setText("Resume")
        else:
            self.timer.start()
            self.web.page().runJavaScript(self.player_command("playVideo"))
            self.pause_button.setText("Pause")

    def player_command(self, name):
        return ("var f = document.querySelector('iframe'); if (f) f.contentWindow.postMessage("
                f"JSON.stringify({{event: 'command', func: '{name}', args: []}}), '*');")

    def show_step(self, index):
        if not 0 <= index < len(self.steps):
            return
        self.started = True
        self.index = index
        step = self.steps[index]
        self.web.setHtml("")  # stop the previous video
        self.note.setText(step.get("instructions", ""))

        if step["type"] == "video" and youtube_id(step["source"]):
            url = (f"https://www.youtube.com/embed/{youtube_id(step['source'])}"
                   "?autoplay=1&enablejsapi=1"
                   f"&loop=1&playlist={youtube_id(step['source'])}")
            html = ('<body style="margin:0;background:#000">'
                    f'<iframe src="{url}" style="border:0;width:100vw;height:100vh" '
                    'referrerpolicy="strict-origin-when-cross-origin" '
                    'allow="autoplay; encrypted-media"></iframe>')
            self.web.setHtml(html, QUrl("https://commitment-app.local/"))
            self.stage.setCurrentWidget(self.web)
        elif step["type"] == "image" and not QPixmap(str(HERE / step["source"])).isNull():
            picture = QPixmap(str(HERE / step["source"]))
            self.image.setPixmap(picture.scaled(
                760, 520, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.stage.setCurrentWidget(self.image)
        else:
            message = step["source"]
            if step["type"] != "text":
                message = f"Add a valid {step['type']} for this step in plan.json"
            self.text.setText(f"{step['title']}\n\n{message}")
            self.stage.setCurrentWidget(self.text)

        self.pause_button.setText("Pause")
        self.timer.start()
        self.update_clock()
        self.refresh_cards()
        self.save()

    def next_step(self):
        if not self.started:
            return
        self.done.add(self.index)
        self.log_step(self.steps[self.index]["title"])
        if len(self.done) == len(self.steps):
            self.end("All steps done. See you tomorrow.")
            return
        later = [i for i in range(len(self.steps)) if i not in self.done]
        self.show_step(next((i for i in later if i > self.index), later[0]))

    def tick(self):
        self.left -= 1
        self.update_clock()
        if self.left <= 0:
            self.end("Time is up. See you tomorrow.")
        else:
            self.save()

    def end(self, message):
        self.timer.stop()
        self.web.setHtml("")
        self.note.clear()
        self.started = False
        self.pause_button.setText("Start")
        self.text.setText(message)
        self.stage.setCurrentWidget(self.text)
        self.refresh_cards()
        self.write_summary()
        self.left = 0
        self.save()
        for widget in self.findChildren(QPushButton) + [self.cards]:
            widget.setEnabled(False)
        if self.review:
            QTimer.singleShot(4000, QApplication.quit)
            return
        self.text.setText(message + "\n\nHow was it? Tap one to close.")
        row = QHBoxLayout()
        for rating in ("easy", "okay", "hard"):
            row.addWidget(self.button(rating.title(), lambda _, r=rating: self.rate(r)))
        self.layout().addLayout(row)

    def rate(self, rating):
        path = HERE / "ratings.json"
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        data[date.today().isoformat()] = rating
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        with open(HERE / "PROGRESS.md", "a", encoding="utf-8") as log:
            log.write(f"Rating: {rating}\n")
        QApplication.quit()

    def write_summary(self):
        used = self.total - max(self.left, 0)
        label = " (review)" if self.review else ""
        lines = [f"\n## Session {datetime.now():%Y-%m-%d %H:%M}{label}",
                 f"{len(self.done)} of {len(self.steps)} steps done, "
                 f"{used // 60}:{used % 60:02} practised", ""]
        for i, step in enumerate(self.steps):
            lines.append(f"- [{'x' if i in self.done else ' '}] {step['title']}")
        with open(HERE / "PROGRESS.md", "a", encoding="utf-8") as log:
            log.write("\n".join(lines) + "\n\n")

    def update_clock(self):
        self.clock.setText(f"{self.left // 60:02}:{self.left % 60:02} left")

    def refresh_cards(self):
        self.cards.clear()
        for i, step in enumerate(self.steps):
            mark = "✓ " if i in self.done else ""
            self.cards.addItem(f"{mark}{i + 1}. {step['title']}")
        self.cards.setCurrentRow(self.index)

    def open_browser(self):
        step = self.steps[self.index]
        video = youtube_id(step["source"]) if step["type"] == "video" else None
        if video:
            QDesktopServices.openUrl(QUrl(f"https://www.youtube.com/watch?v={video}"))

    def log_step(self, title):
        label = " (review)" if self.review else ""
        with open(HERE / "PROGRESS.md", "a", encoding="utf-8") as log:
            log.write(f"- {datetime.now():%Y-%m-%d %H:%M} {title}{label}\n")

    def save(self):
        if self.review:
            return
        data = load_progress()
        data[date.today().isoformat()] = {"current": self.index, "done": sorted(self.done),
                                         "left": self.left}
        PROGRESS.write_text(json.dumps(data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = App()
    window.show()
    sys.exit(app.exec())
