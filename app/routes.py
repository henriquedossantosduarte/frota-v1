from flask import Blueprint, render_template, request, redirect, url_for
from app import db
from app.models import Veiculo, RegistroUso
from datetime import datetime
from sqlalchemy import desc
from flask import render_template, request, redirect, url_for, Blueprint, flash
from datetime import datetime



bp = Blueprint('routes', __name__)
@bp.route('/')
def index():
    total_veiculos = Veiculo.query.count()
    registros_ativos = RegistroUso.query.filter_by(data_retorno=None).count()

    pendencias = RegistroUso.query.filter(
        RegistroUso.status.in_(['Laranja', 'Vermelho']),
        RegistroUso.tratado.is_(False) # type: ignore
    ).count()

    return render_template(
        'index.html',
        total=total_veiculos,
        ativos=registros_ativos,
        pendencias=pendencias,
        now=datetime.now()
    )
@bp.route('/veiculos', methods=['GET', 'POST'])
def veiculos():
    if request.method == 'POST':
        placa = request.form.get('placa').upper() # type: ignore
        modelo = request.form.get('modelo')
        responsavel = request.form.get('responsavel')
        km_atual = request.form.get('km_atual', 0)
        limite = request.form.get('limite', 100)

        if Veiculo.query.filter_by(placa=placa).first():
            return "Erro: Veículo já cadastrado!"

        novo = Veiculo(placa=placa, modelo=modelo, responsavel=responsavel, 
                       km_atual=int(km_atual), limite_fds=int(limite))
        db.session.add(novo)
        db.session.commit()
        return redirect(url_for('routes.veiculos'))

    todos = Veiculo.query.all()
    return render_template('veiculos.html', veiculos=todos)

@bp.route('/registrar-saida', methods=['GET', 'POST'])
def registrar_saida():
    if request.method == 'POST':
        veiculo_id = int(request.form.get('veiculo_id'))  # type: ignore
        km_saida = int(request.form.get('km_saida'))  # type: ignore

        veiculo = db.session.get(Veiculo, veiculo_id)

        # Validação: KM de saída não pode ser menor que a KM atual do veículo
        if veiculo and km_saida < veiculo.km_atual:
            flash(f'Erro! A KM de saída ({km_saida} km) não pode ser menor que a KM atual do veículo ({veiculo.km_atual} km).', 'danger')
            return redirect(url_for('routes.registrar_saida'))

        novo_registro = RegistroUso(veiculo_id=veiculo_id, km_saida=km_saida)
        db.session.add(novo_registro)

        if veiculo:
            veiculo.km_atual = km_saida

        db.session.commit()
        flash('Saída registrada com sucesso!', 'success')
        return redirect(url_for('routes.index'))

    veiculos_em_uso = db.session.query(RegistroUso.veiculo_id).filter(  # type: ignore
        RegistroUso.data_retorno.is_(None)
    )
    veiculos_disponiveis = Veiculo.query.filter(
        ~Veiculo.id.in_(veiculos_em_uso),
        Veiculo.ativo == True  # type: ignore
    ).all()

    return render_template('registrar_saida.html', veiculos=veiculos_disponiveis)
    

@bp.route('/registrar-retorno', methods=['GET', 'POST'])
def registrar_retorno():
    if request.method == 'POST':
        registro_id = int(request.form.get('registro_id')) # type: ignore
        km_retorno = int(request.form.get('km_retorno')) # type: ignore
        justificativa = request.form.get('justificativa', '').strip()
        acao = request.form.get('acao', 'normal')

        registro = db.session.get(RegistroUso, registro_id)
        veiculo = db.session.get(Veiculo, registro.veiculo_id) # type: ignore

        km_rodada = km_retorno - registro.km_saida # type: ignore
        limite = veiculo.limite_fds # type: ignore
        
        # Definição de Status
        if km_rodada <= limite: status = 'Verde'
        elif km_rodada <= (limite * 1.10): status = 'Amarelo'
        elif km_rodada <= (limite * 1.30): status = 'Laranja'
        else: status = 'Vermelho'

        # SALVAMENTO
        registro.data_retorno = datetime.now() # type: ignore
        registro.km_retorno = km_retorno # type: ignore
        registro.km_rodada = km_rodada # type: ignore
        registro.status = status # type: ignore
        registro.justificativa = justificativa # type: ignore
        
        # NOVA LÓGICA: Se for Laranja/Vermelho e NÃO tiver justificativa, fica pendente (tratado = False)
        if status in ['Laranja', 'Vermelho'] and not justificativa:
            registro.tratado = False # type: ignore
        else:
            # Se for verde/amarelo OU se o cara já justificou na hora, marca como tratado
            registro.tratado = True # type: ignore
            
        veiculo.km_atual = km_retorno # type: ignore
        db.session.commit()
        return redirect(url_for('routes.index'))

    ativos = RegistroUso.query.filter_by(data_retorno=None).all()
    return render_template('registrar_retorno.html', registros=ativos)

@bp.route('/historico')
def historico():
    # Busca todos os registros finalizados (com retorno) primeiro o mais recente
    registros = RegistroUso.query.filter(RegistroUso.data_retorno != None).order_by(desc(RegistroUso.data_retorno)).all()
    return render_template('historico.html', registros=registros)

@bp.route('/pendencias', methods=['GET', 'POST'])
def pendencias():
    if request.method == 'POST':
        registro_id = request.form.get('registro_id')
        nova_justificativa = request.form.get('justificativa', '').strip()
        
        # VALIDAÇÃO: Se o cara tentar salvar a pendência vazia, a gente barra
        if not nova_justificativa:
            flash('Erro: Você precisa digitar uma justificativa para resolver a pendência.', 'danger')
            return redirect(url_for('routes.pendencias'))

        registro = db.session.get(RegistroUso, registro_id)
        if registro:
            registro.justificativa = nova_justificativa
            registro.tratado = True # Agora sim, com texto, ele marca como resolvido
            db.session.commit()
            flash('Justificativa registrada com sucesso!', 'success')
        
        return redirect(url_for('routes.pendencias'))

    # Busca apenas os que precisam de tratamento
    lista_pendentes = RegistroUso.query.filter(
        RegistroUso.status.in_(['Laranja', 'Vermelho']),
        RegistroUso.tratado == False
    ).all()
    
    return render_template('pendencias.html', registros=lista_pendentes)
@bp.route('/veiculo/editar/<int:id>', methods=['GET', 'POST'])
def editar_veiculo(id):
    veiculo = db.session.get(Veiculo, id)
    if request.method == 'POST':
        veiculo.placa = request.form.get('placa').upper() # type: ignore
        veiculo.modelo = request.form.get('modelo') # type: ignore
        veiculo.responsavel = request.form.get('responsavel') # type: ignore
        veiculo.limite_fds = int(request.form.get('limite_fds')) # type: ignore
        veiculo.km_atual = int(request.form.get('km_atual')) # type: ignore
        
        db.session.commit()
        return redirect(url_for('routes.veiculos'))
    
    return render_template('editar_veiculo.html', veiculo=veiculo)

@bp.route('/veiculo/status/<int:id>')
def alternar_status_veiculo(id):
    veiculo = db.session.get(Veiculo, id)
    veiculo.ativo = not veiculo.ativo # Se está True vira False, e vice-versa # type: ignore
    db.session.commit()
    return redirect(url_for('routes.veiculos'))