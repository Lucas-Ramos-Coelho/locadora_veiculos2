import requests
import time
import random
from datetime import datetime

class ABTestDemo:
    def __init__(self, base_url='http://localhost:5000'):
        self.base_url = base_url
        self.session = requests.Session()
        
    def simulate_user_session(self, user_id):
        print(f"👤 Usuário {user_id} iniciando sessão...")
        
        try:
            response = self.session.get(f'{self.base_url}/')
            if response.status_code != 200:
                print(f"❌ Erro ao acessar página inicial: {response.status_code}")
                return False
                
            categorias = ['compactos', 'suvs', 'esportivos']
            categoria = random.choice(categorias)
            
            print(f"  📂 Navegando para categoria: {categoria}")
            response = self.session.get(f'{self.base_url}/categoria/{categoria}')
            
            if response.status_code != 200:
                print(f"❌ Erro ao acessar categoria: {response.status_code}")
                return False
            
            if random.random() < 0.7:  
                veiculos_ids = {
                    'compactos': [1, 2],
                    'suvs': [3, 4], 
                    'esportivos': [5]
                }
                
                veiculo_id = random.choice(veiculos_ids[categoria])
                
                print(f"  🚗 Clicando no veículo ID: {veiculo_id}")
                response = self.session.get(f'{self.base_url}/checkout/{veiculo_id}')
                
                if response.status_code != 200:
                    print(f"❌ Erro ao acessar checkout: {response.status_code}")
                    return False
                
                if random.random() < 0.3:  
                    print(f"  ✅ Confirmando locação do veículo {veiculo_id}")
                    response = self.session.get(f'{self.base_url}/confirmar-locacao/{veiculo_id}')
                    
                    if response.status_code == 200:
                        print(f"  🎉 Locação confirmada com sucesso!")
                        return True
                else:
                    print(f"  ❌ Usuário abandonou no checkout")
            else:
                print(f"  👀 Usuário apenas navegou sem clicar")
                
        except requests.exceptions.ConnectionError:
            print(f"❌ Não foi possível conectar ao servidor. Certifique-se que a aplicação está rodando em {self.base_url}")
            return False
        except Exception as e:
            print(f"❌ Erro durante simulação: {e}")
            return False
            
        return False
    
    def run_simulation(self, num_users=50):
        print(f"🚀 Iniciando simulação com {num_users} usuários...")
        print(f"🌐 Servidor: {self.base_url}")
        print("=" * 60)
        
        conversions = 0
        
        for i in range(num_users):
            time.sleep(random.uniform(0.1, 0.5))
            
            if self.simulate_user_session(i + 1):
                conversions += 1
            
            if (i + 1) % 10 == 0:
                print(f"📊 Progresso: {i + 1}/{num_users} usuários processados")
                
        print("=" * 60)
        print(f"📈 RESULTADOS DA SIMULAÇÃO")
        print(f"👥 Total de usuários: {num_users}")
        print(f"✅ Conversões: {conversions}")
        print(f"📊 Taxa de conversão: {(conversions/num_users)*100:.1f}%")
        print("=" * 60)
        print(f"📋 Para analisar os resultados detalhados, execute:")
        print(f"   python analytics_analyzer.py")

def main():
    print("🧪 DEMONSTRAÇÃO DO TESTE A/B - LOCADORA DE VEÍCULOS")
    print("=" * 60)
    
    demo = ABTestDemo()
    
    try:
        response = requests.get('http://localhost:5000', timeout=5)
        if response.status_code == 200:
            print("✅ Servidor Flask detectado e funcionando!")
            
            try:
                num_users = int(input("Quantos usuários deseja simular? (padrão: 50): ") or "50")
                if num_users <= 0:
                    num_users = 50
            except ValueError:
                num_users = 50
                
            demo.run_simulation(num_users)
            
        else:
            print(f"⚠️ Servidor respondeu com status {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("❌ ERRO: Servidor Flask não está rodando!")
        print("📝 Para iniciar o teste:")
        print("   1. Execute: python app.py")
        print("   2. Aguarde a mensagem 'Running on http://127.0.0.1:5000'")
        print("   3. Execute novamente: python demo_ab_test.py")
        
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")

if __name__ == "__main__":
    main()