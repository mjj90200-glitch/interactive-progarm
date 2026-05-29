"""Composition Root -- single entry point for the application."""

from src.cli.menu_controller import MenuController


def main() -> None:
    """Create controller and start the main loop."""
    controller = MenuController()
    controller.run()


if __name__ == "__main__":
    main()
