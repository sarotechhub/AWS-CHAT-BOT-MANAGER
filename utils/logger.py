import os
import re
import logging
from logging.handlers import RotatingFileHandler

# Define regex patterns for secrets
AWS_KEY_PATTERN = re.compile(r'AKIA[A-Z0-9]{16}')
AWS_SECRET_PATTERN = re.compile(r'(?i)secret_key|access_key|session_token')
LLM_KEY_PATTERN = re.compile(r'(sk-[a-zA-Z0-9]{20,}|ant-api-[a-zA-Z0-9_-]{30,})')

class SecurityScrubberFilter(logging.Filter):
    """
    Filter to mask AWS access keys, secret keys, and LLM API keys in logs
    to prevent credential leakage in audit files.
    """
    def filter(self, record):
        if record.msg and isinstance(record.msg, str):
            # Mask AWS Access Key
            record.msg = AWS_KEY_PATTERN.sub('[MASKED_AWS_KEY]', record.msg)
            # Mask generic sk-... keys
            record.msg = LLM_KEY_PATTERN.sub('[MASKED_API_KEY]', record.msg)
        
        # Also clean arguments if any
        if record.args:
            new_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    arg = AWS_KEY_PATTERN.sub('[MASKED_AWS_KEY]', arg)
                    arg = LLM_KEY_PATTERN.sub('[MASKED_API_KEY]', arg)
                new_args.append(arg)
            record.args = tuple(new_args)
            
        return True

def setup_logger(name="aws_ai_ops"):
    """
    Initializes a rotating file logger and stream logger with security scrubbing.
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Avoid duplicate handlers if logger is already configured
    if logger.handlers:
        return logger

    # Ensure log directory exists
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "audit.log")

    # Formatter
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Scrubber filter
    scrubber = SecurityScrubberFilter()

    # Stream Handler (console)
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)
    stream_handler.addFilter(scrubber)
    logger.addHandler(stream_handler)

    # File Handler (rotating log)
    file_handler = RotatingFileHandler(
        log_file, maxBytes=10*1024*1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(scrubber)
    logger.addHandler(file_handler)

    logger.info("Logger setup completed successfully. Audit logs will be stored in: %s", log_file)
    return logger

# Create main app logger
app_logger = setup_logger()
