import logging.config
import os

# ./logs in system root
os.makedirs("logs", exist_ok=True)

LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    
    'formatters': {
        'pattern': {
            'format': '%(asctime)s - %(levelname)s - [%(name)s] - %(message)s'
        },
        'details': {
            'format': '%(asctime)s - %(levelname)s - [%(name)s] (%(filename)s:%(lineno)d) - %(message)s'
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
        'settings_file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/settings.log',
            'formatter': 'details',
            'level': 'INFO', # Settings events: ids and field names, never values or names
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
        
        # Config for everything inside src/modules/settings/
        'src.modules.settings': {
            'handlers': ['console', 'settings_file'],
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