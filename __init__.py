from config import Config
from flask import Flask
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()
app = None

def create_app():
    global app
    app = Flask(__name__)
    app.config.from_object('config.Config') 
    db.init_app(app)

    from . import routes  
    app.register_blueprint(routes.bp)

    return app
