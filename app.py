from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import hashlib
import secrets
import os
from datetime import datetime
from ai_recommendation_engine import recommendation_engine

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(16))

veiculos = {
    'compactos': [
        {'id': 1, 'nome': 'Fiat Mobi', 'opcionais': ['Ar condicionado', 'Vidros elétricos'], 'valor': 80.00, 'foto': 'mobi.jpg', 'alta_margem': False},
        {'id': 2, 'nome': 'Renault Kwid', 'opcionais': ['Ar condicionado'], 'valor': 75.00, 'foto': 'kwid.jpg', 'alta_margem': True},  # Alta margem
    ],
    'suvs': [
        {'id': 3, 'nome': 'Jeep Renegade', 'opcionais': ['Ar condicionado', 'Multimídia', 'Direção elétrica'], 'valor': 150.00, 'foto': 'renegade.jpg', 'alta_margem': True},  # Alta margem
        {'id': 4, 'nome': 'Nissan Kicks', 'opcionais': ['Ar condicionado', 'Direção elétrica'], 'valor': 140.00, 'foto': 'kicks.jpg', 'alta_margem': False},
    ],
    'esportivos': [
        {'id': 5, 'nome': 'Ford Mustang', 'opcionais': ['Motor V8', 'Câmbio automático', 'Bancos de couro'], 'valor': 350.00, 'foto': 'mustang.jpg', 'alta_margem': True},  # Alta margem
    ]
}

def get_ab_test_group():
    if 'ab_group' not in session:
        import random
        random.seed(hash(request.remote_addr or 'localhost'))
        session['ab_group'] = 'A' if random.random() < 0.5 else 'B'
        
    return session['ab_group']

@app.route('/')
def index():
    ab_group = get_ab_test_group()
    
    user_id = session.get('user_id', 'user_001')
    
    context = {
        'finalidade': session.get('finalidade', 'geral'),
        'orcamento': session.get('orcamento', 200)
    }
    
    preferences = {
        'categoria': session.get('categoria_pref', ''),
        'economia': session.get('economia_pref', 'média'),
        'conforto': session.get('conforto_pref', 'médio')
    }
    
    ai_recommendations = recommendation_engine.get_hybrid_recommendations(
        user_id=user_id,
        user_preferences=preferences,
        context=context,
        limit=3
    )
    
    categorias = veiculos.keys()
    return render_template('index.html', 
                         categorias=categorias, 
                         ab_group=ab_group,
                         ai_recommendations=ai_recommendations)

@app.route('/categoria/<categoria_nome>')
def ver_categoria(categoria_nome):
    if categoria_nome in veiculos:
        ab_group = get_ab_test_group()
        user_id = session.get('user_id', 'user_001')
        
        context = {
            'finalidade': session.get('finalidade', 'geral'),
            'orcamento': session.get('orcamento', 200)
        }
        
        preferences = {
            'categoria': categoria_nome,
            'economia': session.get('economia_pref', 'média'),
            'conforto': session.get('conforto_pref', 'médio')
        }
        
        personalized_recommendations = recommendation_engine.get_hybrid_recommendations(
            user_id=user_id,
            user_preferences=preferences,
            context=context,
            limit=10
        )
        
        lista_veiculos = veiculos[categoria_nome].copy()
        
        for veiculo in lista_veiculos:
            ai_vehicle = next((rec for rec in personalized_recommendations if rec['id'] == veiculo['id']), None)
            veiculo['ai_score'] = ai_vehicle['recommendation_score'] if ai_vehicle else 0
            veiculo['ai_confidence'] = ai_vehicle['confidence'] if ai_vehicle else 0
        
        lista_veiculos.sort(key=lambda x: x.get('ai_score', 0), reverse=True)
        
        return render_template('categoria.html', 
                             categoria=categoria_nome, 
                             veiculos=lista_veiculos,
                             ab_group=ab_group,
                             ai_enabled=True)
    else:
        return "Categoria não encontrada", 404

@app.route('/checkout/<int:veiculo_id>')
def checkout(veiculo_id):
    veiculo_selecionado = None
    for categoria in veiculos.values():
        for veiculo in categoria:
            if veiculo['id'] == veiculo_id:
                veiculo_selecionado = veiculo
                break
        if veiculo_selecionado:
            break

    if veiculo_selecionado:
        ab_group = get_ab_test_group()
        
        track_event('vehicle_click', {
            'vehicle_id': veiculo_id,
            'vehicle_name': veiculo_selecionado['nome'],
            'ab_group': ab_group,
            'alta_margem': veiculo_selecionado.get('alta_margem', False),
            'timestamp': datetime.now().isoformat()
        })
        
        return render_template('checkout.html', veiculo=veiculo_selecionado, ab_group=ab_group)
    else:
        return "Veículo não encontrado", 404

@app.route('/confirmar-locacao/<int:veiculo_id>')
def confirmar_locacao(veiculo_id):
    veiculo_selecionado = None
    for categoria in veiculos.values():
        for veiculo in categoria:
            if veiculo['id'] == veiculo_id:
                veiculo_selecionado = veiculo
                break
        if veiculo_selecionado:
            break

    if veiculo_selecionado:
        ab_group = get_ab_test_group()
        
        track_event('conversion', {
            'vehicle_id': veiculo_id,
            'vehicle_name': veiculo_selecionado['nome'],
            'ab_group': ab_group,
            'alta_margem': veiculo_selecionado.get('alta_margem', False),
            'valor': veiculo_selecionado['valor'],
            'timestamp': datetime.now().isoformat()
        })
        
        recommendation_engine.learn_from_interaction(
            user_id=session.get('user_id', 'user_001'),
            vehicle_id=veiculo_id,
            interaction_type='conversion',
            rating=5.0
        )
        
        return f"Locação confirmada para {veiculo_selecionado['nome']}! Obrigado pela preferência."
    else:
        return "Veículo não encontrado", 404

@app.route('/perfil')
def perfil():
    return render_template('perfil.html')

@app.route('/salvar-perfil', methods=['POST'])
def salvar_perfil():
    session['user_id'] = request.form.get('user_id', 'user_demo')
    session['idade'] = request.form.get('idade', 30)
    session['finalidade'] = request.form.get('finalidade', 'geral')
    session['orcamento'] = int(request.form.get('orcamento', 200))
    session['categoria_pref'] = request.form.get('categoria_pref', '')
    session['economia_pref'] = request.form.get('economia_pref', 'média')
    session['conforto_pref'] = request.form.get('conforto_pref', 'médio')
    
    return redirect(url_for('index'))

@app.route('/api/feedback', methods=['POST'])
def registrar_feedback():
    data = request.get_json()
    
    recommendation_engine.learn_from_interaction(
        user_id=session.get('user_id', 'user_001'),
        vehicle_id=data['vehicle_id'],
        interaction_type=data['interaction_type'],
        rating=data.get('rating')
    )
    
    return jsonify({'status': 'success'})

@app.route('/api/recommendations')
def api_recommendations():
    user_id = session.get('user_id', 'user_001')
    
    context = {
        'finalidade': request.args.get('finalidade', session.get('finalidade', 'geral')),
        'orcamento': int(request.args.get('orcamento', session.get('orcamento', 200)))
    }
    
    preferences = {
        'categoria': request.args.get('categoria', session.get('categoria_pref', '')),
        'economia': request.args.get('economia', session.get('economia_pref', 'média')),
        'conforto': request.args.get('conforto', session.get('conforto_pref', 'médio'))
    }
    
    recommendations = recommendation_engine.get_hybrid_recommendations(
        user_id=user_id,
        user_preferences=preferences,
        context=context,
        limit=5
    )
    
    return jsonify(recommendations)

def track_event(event_type, data):
    print(f"ANALYTICS - {event_type}: {data}")
    try:
        with open('analytics.log', 'a') as f:
            import json
            f.write(f"{datetime.now().isoformat()} - {event_type}: {json.dumps(data)}\n")
    except:
        pass
if __name__ == '__main__':
    app.run(debug=True)