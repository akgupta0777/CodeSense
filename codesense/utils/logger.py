import logging
import sys

def get_logger(name: str = "codesense"):
    logger = logging.getLogger(name)

    if not logger.handlers:
        logger.setLevel(logging.INFO)

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)

        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%d-%m-%Y %H:%M:%S"
        )

        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger


logger = get_logger()