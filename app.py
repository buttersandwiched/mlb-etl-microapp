from etl.logger import setup_logging
import logging
from flask import Flask
from etl.routes import etl_routes
from etl.models import db
from dotenv import load_dotenv
from flask_cors import CORS
load_dotenv()


def create_app():
    etl_app = Flask(__name__)
    CORS(etl_app)
    etl_app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:postgres@localhost:5432/sports_analytics'
    db.init_app(etl_app)
    etl_app.register_blueprint(etl_routes, url_prefix='/api/etl')
    return etl_app

#Get a logger for the main module
setup_logging(env='production')
logger = logging.getLogger(__name__)

if __name__ == '__main__':
    logger.info('Starting ETL app')
    app = create_app()
    app.run()

