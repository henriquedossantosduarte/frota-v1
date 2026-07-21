from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# Inicializamos as extensões fora da função para que fiquem acessíveis
db = SQLAlchemy()
migrate = Migrate()


def create_app():
    app = Flask(__name__)
    
    # Configurações
    app.config['SECRET_KEY'] = 'dev-key-123'
    # Usaremos SQLite para desenvolvimento (gera um arquivo .db na raiz)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///frota.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    migrate.init_app(app, db)

    # Importamos as rotas e modelos aqui para evitar importação circular
    from app import routes, models

    # Registrar rotas (vamos criar esse arquivo routes.py em seguida)
    app.register_blueprint(routes.bp)

    return app

