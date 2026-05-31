"""Composition Root -- single entry point for the application."""

from src.gui.main_window import MainWindow


def main() -> None:
    """Create the GUI main window and start the event loop."""
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()
