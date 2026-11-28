"""SimpleAppLock application entry point."""

from __future__ import annotations

import argparse
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys

from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

from applock.constants import APP_NAME, SINGLE_INSTANCE_MUTEX_NAME, get_config_dir
from applock.icons import create_app_icon, export_ico_file
from applock.ui.tray_app import (
    AppLockTrayController,
    notify_running_instance_show_dashboard,
)
from applock.win32_api import (
    acquire_single_instance_mutex,
    release_handle,
    relaunch_as_admin,
)


def _configure_logging() -> None:
    log_dir = get_config_dir()
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "simpleapplock.log"

    handlers: list[logging.Handler] = [
        RotatingFileHandler(
            log_path, maxBytes=1_048_576, backupCount=2, encoding="utf-8"
        )
    ]
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler(sys.stderr))

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument(
        "--generate-icon",
        type=Path,
        default=None,
        help="Export multi-resolution application .ico file to the given path and exit.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Optional custom path to applock_config.json.",
    )
    parser.add_argument(
        "--background",
        action="store_true",
        help="Start silently in the System Tray without opening the Dashboard window.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    if args.generate_icon is not None:
        app = QApplication(sys.argv)
        export_ico_file(args.generate_icon)
        return 0

    _configure_logging()
    logger = logging.getLogger(__name__)

    mutex_handle = acquire_single_instance_mutex(SINGLE_INSTANCE_MUTEX_NAME)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(create_app_icon())
    app.setQuitOnLastWindowClosed(False)

    if mutex_handle is None:
        # Ask the running tray instance to open its Dashboard immediately.
        if not notify_running_instance_show_dashboard():
            QMessageBox.information(
                None,
                APP_NAME,
                "SimpleAppLock is already running in your Windows System Tray.",
            )
        return 0

    relaunch_elevated = False
    try:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            QMessageBox.critical(
                None,
                APP_NAME,
                "Windows System Tray is not available in the current desktop session.",
            )
            return 1

        controller = AppLockTrayController(
            app,
            config_path=args.config,
            open_dashboard_on_start=not args.background,
        )
        app.aboutToQuit.connect(controller.shutdown)

        if not controller.start():
            logger.info("Initial setup cancelled; exiting cleanly.")
            return 0

        logger.info("SimpleAppLock started.")
        exit_code = app.exec()
        relaunch_elevated = controller.relaunch_admin_requested
        return exit_code
    finally:
        release_handle(mutex_handle)
        if relaunch_elevated:
            relaunch_as_admin()


if __name__ == "__main__":
    raise SystemExit(main())
