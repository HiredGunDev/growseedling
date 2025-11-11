from loguru import logger
import config

# Ensure Loguru uses the correct format and level
logger.remove()  # Remove default Loguru handler
logger.add(
    sink=lambda msg: print(msg, end=""),
    level=config.LOG_LEVEL.upper(),
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> - <cyan>{name}</cyan> - <level>{level}</level> - <level>{"
           "message}</level>",
    colorize=True
)


def setup_logger(name):
    """
    Mimic the original setup_logger interface for compatibility.
    Returns the global Loguru logger.
    """
    return logger.bind(name=name)
