"""Optional Qt client. Importing bdsolar does not load this module."""

from .api import simulate


def launch():
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError as exc:
        raise RuntimeError("Install bd-solarpv[ui] for the desktop app") from exc
    app = QApplication.instance() or QApplication([])
    window = create_window()
    window.show()
    return app.exec()


def create_window():
    from PySide6.QtCore import QThread, Signal
    from PySide6.QtWidgets import (
        QFileDialog, QLabel, QPushButton, QVBoxLayout, QWidget, QMessageBox,
    )

    class Worker(QThread):
        loaded = Signal(object)
        failed = Signal(str)

        def run(self):
            try:
                self.loaded.emit(simulate(self.path))
            except Exception as exc:
                self.failed.emit(str(exc))

    class Window(QWidget):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("BD-SolarPV")
            self.resize(540, 340)
            layout = QVBoxLayout(self)
            layout.addWidget(QLabel("<h2>Bangladesh rooftop solar</h2>"))
            self.open_button = QPushButton("Open local scenario")
            self.open_button.clicked.connect(self.choose)
            layout.addWidget(self.open_button)
            self.details = QLabel("Choose a project JSON file to calculate energy.")
            from PySide6.QtCore import Qt
            self.details.setTextFormat(Qt.TextFormat.PlainText)
            self.details.setWordWrap(True)
            layout.addWidget(self.details, 1)
            self.save_button = QPushButton("Export results")
            self.save_button.setEnabled(False)
            self.save_button.clicked.connect(self.save)
            layout.addWidget(self.save_button)
            self.worker = Worker(self)
            self.worker.loaded.connect(self.display)
            self.worker.failed.connect(self.details.setText)
            self.worker.finished.connect(lambda: self.open_button.setEnabled(True))

        def choose(self):
            path, _ = QFileDialog.getOpenFileName(self, "Scenario", "", "JSON (*.json)")
            if path:
                self.run_project(path)

        def run_project(self, path):
            self.open_button.setEnabled(False)
            self.save_button.setEnabled(False)
            self.details.setText("Calculating local weather intervals...")
            self.worker.path = path
            self.worker.start()

        def display(self, result):
            self.result = result
            s = result.summary
            lines = [f"AC energy   {s['ac_kwh']:.3f} kWh over {s['period_hours']:g} h",
                     f"Specific yield   {s['yield_kwh_per_kwp']:.3f} kWh/kWp"]
            if "savings_bdt" in s:
                lines.append(f"Illustrative bill difference   {s['savings_bdt']:.2f} BDT")
            self.details.setText("\n\n".join(lines + s["warnings"]))
            self.save_button.setEnabled(True)

        def save(self):
            directory = QFileDialog.getExistingDirectory(self, "Export folder")
            if directory:
                try:
                    self.result.export(directory)
                except (OSError, ValueError) as exc:
                    QMessageBox.warning(self, "Export failed", str(exc))

        def closeEvent(self, event):
            if self.worker.isRunning():
                event.ignore()
            else:
                event.accept()

    return Window()
