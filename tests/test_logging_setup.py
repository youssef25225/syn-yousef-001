import logging

from summ_validation.logging_setup import setup_logging


def test_setup_logging_preserves_root_handlers(tmp_path):
    root = logging.getLogger()
    original_handlers = root.handlers[:]
    try:
        setup_logging(log_file=tmp_path / "app.log")
        assert root.handlers == original_handlers
    finally:
        package_logger = logging.getLogger("summ_validation")
        for handler in package_logger.handlers[:]:
            package_logger.removeHandler(handler)
            handler.close()


def test_setup_logging_does_not_duplicate_package_handlers(tmp_path):
    package_logger = logging.getLogger("summ_validation")
    original_handlers = package_logger.handlers[:]
    try:
        setup_logging(log_file=tmp_path / "app.log")
        count = len(package_logger.handlers)
        setup_logging(log_file=tmp_path / "app.log")
        assert len(package_logger.handlers) == count
    finally:
        for handler in package_logger.handlers[:]:
            if handler not in original_handlers:
                package_logger.removeHandler(handler)
                handler.close()
