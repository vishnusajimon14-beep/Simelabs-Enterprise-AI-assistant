import logging
import queue
from logging.handlers import QueueHandler,QueueListener,RotatingFileHandler
import os

os.makedirs("logs", exist_ok=True)

log_queue=queue.Queue()
formatter=logging.Formatter(
    "%(asctime)s - %(name)s -%(levelname)s -%(message)s"
)
file_handler=RotatingFileHandler("logs/app.log",maxBytes=1024*1024,backupCount=5)
file_handler.setFormatter(formatter)

listener=QueueListener(log_queue,file_handler)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("huggingface_hub").setLevel(logging.WARNING)
logging.getLogger("sentence_transformer").setLevel(logging.WARNING)

def setup_logger():
    logger=logging.getLogger()
    if any(isinstance(h, QueueHandler) for h in logger.handlers):
        return logger
    listener.start()
    queue_handler=QueueHandler(log_queue)
    logger.setLevel(logging.INFO)
    logger.addHandler(queue_handler)
    return logger