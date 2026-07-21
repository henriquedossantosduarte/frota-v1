from app import db
from datetime import datetime

class Veiculo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    placa = db.Column(db.String(10), unique=True, nullable=False)
    modelo = db.Column(db.String(50), nullable=False)
    responsavel = db.Column(db.String(100), nullable=False)
    km_atual = db.Column(db.Integer, default=0)
    limite_fds = db.Column(db.Integer, default=100)
    ativo = db.Column(db.Boolean, default=True) # Adicione isto embaixo de limite_fds

    registros = db.relationship('RegistroUso', backref='veiculo', lazy=True)

    # Este método ensina ao VS Code o que o objeto aceita
    def __init__(self, placa, modelo, responsavel, km_atual=0, limite_fds=100):
        self.placa = placa
        self.modelo = modelo
        self.responsavel = responsavel
        self.km_atual = km_atual
        self.limite_fds = limite_fds
        self.ativo = True

class RegistroUso(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    veiculo_id = db.Column(db.Integer, db.ForeignKey('veiculo.id'), nullable=False)
    data_saida = db.Column(db.DateTime, default=datetime.now)
    km_saida = db.Column(db.Integer, nullable=False)
    data_retorno = db.Column(db.DateTime, nullable=True)
    km_retorno = db.Column(db.Integer, nullable=True)
    km_rodada = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(20), default='Em Aberto')
    justificativa = db.Column(db.Text, nullable=True)
    tratado = db.Column(db.Boolean, default=False)

    def __init__(self, veiculo_id, km_saida):
        self.veiculo_id = veiculo_id
        self.km_saida = km_saida