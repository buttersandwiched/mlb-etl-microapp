# logging_config.py
import logging.config

def setup_logging(env='development'):
    """
    Sets up the logging configuration for the Flask application.
    """
    if env == 'development':
        config = {
            'version': 1,
            'formatters': {
                'standard': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                },
            },
            'handlers': {
                'console': {
                    'level': 'DEBUG',
                    'class': 'logging.StreamHandler',
                    'formatter': 'standard',
                },
            },
            'loggers': {
                '': {  # root logger
                    'handlers': ['console'],
                    'level': 'DEBUG',
                    'propagate': True,
                },
                'my_etl_service': {
                    'handlers': ['console'],
                    'level': 'DEBUG',
                    'propagate': False,
                },
            }
        }
    else: # Production configuration
        config = {
            'version': 1,
            'formatters': {
                'standard': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                },
            },
            'handlers': {
                'file_handler': {
                    'level': 'INFO',
                    'class': 'logging.handlers.RotatingFileHandler',
                    'filename': 'etl_app.log',
                    'maxBytes': 1024 * 1024 * 10, # 10 MB
                    'backupCount': 2, # Keep up to 2 files
                    'formatter': 'standard',
                },
            },
            'loggers': {
                '': {  # root logger
                    'handlers': ['file_handler'],
                    'level': 'INFO',
                    'propagate': True,
                },
                'my_etl_service': {
                    'handlers': ['file_handler'],
                    'level': 'INFO',
                    'propagate': False,
                },
            }
        }

    logging.config.dictConfig(config)
