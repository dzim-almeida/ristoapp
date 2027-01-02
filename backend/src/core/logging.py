import json
import logging.config
import os

# ./logs in system root
os.makedirs("logs", exist_ok=True)


# What every LogRecord carries; any other attribute came from `extra`
_STANDARD_ATTRS = frozenset(logging.makeLogRecord({}).__dict__) | {"message", "asctime"}

# Second barrier: the rule is still not to put any of these in `extra`
_SENSITIVE_NAMES = (
    "password", "token", "secret", "code", "pin", "cookie",
    "authorization", "hash", "email", "phone", "cnpj", "document",
)
_SENSITIVE_SUFFIXES = tuple(f"_{name}" for name in _SENSITIVE_NAMES)
_MAX_VALUE_LENGTH = 300


def _render_field(key: str, value: object) -> str:
    name = key.lower()
    if name in _SENSITIVE_NAMES or name.endswith(_SENSITIVE_SUFFIXES):
        value = "[redacted]"
    try:
        # ensure_ascii escapes line breaks, control characters and U+2028: a value cannot forge a line
        text = json.dumps(value, ensure_ascii=True, default=str)
    except Exception:
        # A circular structure, a non-text dict key or a failing __str__ must not lose the line
        text = '"[unserializable]"'
    return f"{key}={text[:_MAX_VALUE_LENGTH]}"


class ExtraFormatter(logging.Formatter):
    """Writes the `extra` fields after the message: ` | key=value key=value`."""

    def formatMessage(self, record: logging.LogRecord) -> str:
        # formatMessage and not format: the fields must come before the traceback
        line = super().formatMessage(record)
        keys = sorted(record.__dict__.keys() - _STANDARD_ATTRS)
        if not keys:
            return line
        return f"{line} | " + " ".join(_render_field(key, record.__dict__[key]) for key in keys)


LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    
    'formatters': {
        # With a factory ('()') the format key is 'fmt', not 'format'
        'pattern': {
            '()': ExtraFormatter,
            'fmt': '%(asctime)s - %(levelname)s - [%(name)s] - %(message)s'
        },
        'details': {
            '()': ExtraFormatter,
            'fmt': '%(asctime)s - %(levelname)s - [%(name)s] (%(filename)s:%(lineno)d) - %(message)s'
        }
    },
    
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'pattern',
            'level': 'INFO',
        },
        'auth_file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/auth.log',
            'formatter': 'details',
            'level': 'DEBUG', # Auth logging
        },
        'inventory_file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/inventory.log',
            'formatter': 'details',
            'level': 'INFO',
        },
        'team_file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/team.log',
            'formatter': 'details',
            'level': 'INFO', # Team events: ids only, never names, e-mails or passwords
        },
        'main_file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/main.log',
            'formatter': 'pattern',
            'level': 'WARNING', # Warnings and global alerts
        }
    },
    
    'loggers': {
        # Config for everything inside src/modules/auth/ (logger names follow __name__)
        'src.modules.auth': {
            'handlers': ['console', 'auth_file'],
            'level': 'DEBUG',
            'propagate': False 
        },
        
        # Config for everything inside src/modules/team/
        'src.modules.team': {
            'handlers': ['console', 'team_file'],
            'level': 'INFO',
            'propagate': False
        },

        # Config for everything inside src/modules/inventory/
        'src.modules.inventory': {
            'handlers': ['console', 'inventory_file'],
            'level': 'INFO',
            'propagate': False
        },
        
        # Config for everything inside src/core/
        'src.core': {
            'handlers': ['console', 'main_file'],
            'level': 'INFO',
            'propagate': False
        }
    },
    
    'root': {
        'handlers': ['console', 'main_file'],
        'level': 'WARNING',
    }
}

def setup_logging():
    """Initialize the application logging configuration."""
    logging.config.dictConfig(LOGGING_CONFIG)