import json
import pandas as pd
from datetime import datetime, timedelta
from scipy import stats
import numpy as np

class ABTestAnalyzer:
    def __init__(self, log_file='analytics.log'):
        self.log_file = log_file
        self.data = []
        
    def load_data(self):
        try:
            with open(self.log_file, 'r') as f:
                for line in f:
                    if ' - ' in line:
                        timestamp_str, event_data = line.strip().split(' - ', 1)
                        event_type, data_str = event_data.split(': ', 1)
                        
                        event_data = {
                            'timestamp': timestamp_str,
                            'event_type': event_type,
                            'data': json.loads(data_str)
                        }
                        self.data.append(event_data)
                        
            print(f"Carregados {len(self.data)} eventos do arquivo {self.log_file}")
            return True
        except FileNotFoundError:
            print(f"Arquivo {self.log_file} não encontrado. Execute a aplicação para gerar dados.")
            return False
        except Exception as e:
            print(f"Erro ao carregar dados: {e}")
            return False
    
    def analyze_ab_test(self, days_back=14):
        if not self.data:
            print("Nenhum dado disponível para análise.")
            return
            
        cutoff_date = datetime.now() - timedelta(days=days_back)
        recent_data = [
            event for event in self.data 
            if datetime.fromisoformat(event['data'].get('timestamp', '2000-01-01')) > cutoff_date
        ]
        
        print(f"\n=== ANÁLISE DO TESTE A/B (Últimos {days_back} dias) ===")
        print(f"Total de eventos analisados: {len(recent_data)}")
        
        clicks_a = [e for e in recent_data if e['event_type'] == 'vehicle_click' and e['data']['ab_group'] == 'A']
        clicks_b = [e for e in recent_data if e['event_type'] == 'vehicle_click' and e['data']['ab_group'] == 'B']
        
        conversions_a = [e for e in recent_data if e['event_type'] == 'conversion' and e['data']['ab_group'] == 'A']
        conversions_b = [e for e in recent_data if e['event_type'] == 'conversion' and e['data']['ab_group'] == 'B']
        
        clicks_alta_margem_a = [e for e in clicks_a if e['data']['alta_margem']]
        clicks_alta_margem_b = [e for e in clicks_b if e['data']['alta_margem']]
        
        conversions_alta_margem_a = [e for e in conversions_a if e['data']['alta_margem']]
        conversions_alta_margem_b = [e for e in conversions_b if e['data']['alta_margem']]
        
        print(f"\n--- MÉTRICAS GERAIS ---")
        print(f"Grupo A - Cliques: {len(clicks_a)}, Conversões: {len(conversions_a)}")
        print(f"Grupo B - Cliques: {len(clicks_b)}, Conversões: {len(conversions_b)}")
        
        print(f"\n--- MÉTRICAS DE VEÍCULOS DE ALTA MARGEM ---")
        print(f"Grupo A - Cliques Alta Margem: {len(clicks_alta_margem_a)}, Conversões Alta Margem: {len(conversions_alta_margem_a)}")
        print(f"Grupo B - Cliques Alta Margem: {len(clicks_alta_margem_b)}, Conversões Alta Margem: {len(conversions_alta_margem_b)}")
        
        if len(clicks_alta_margem_a) > 0:
            ctr_a = len(conversions_alta_margem_a) / len(clicks_alta_margem_a)
        else:
            ctr_a = 0
            
        if len(clicks_alta_margem_b) > 0:
            ctr_b = len(conversions_alta_margem_b) / len(clicks_alta_margem_b)
        else:
            ctr_b = 0
        
        print(f"\n--- TAXA DE CONVERSÃO (ALTA MARGEM) ---")
        print(f"Grupo A (Controle): {ctr_a:.2%}")
        print(f"Grupo B (Variante): {ctr_b:.2%}")
        
        if ctr_b > ctr_a:
            improvement = ((ctr_b - ctr_a) / ctr_a * 100) if ctr_a > 0 else float('inf')
            print(f"Melhoria do Grupo B: +{improvement:.1f}%")
        else:
            decline = ((ctr_a - ctr_b) / ctr_a * 100) if ctr_a > 0 else 0
            print(f"Declínio do Grupo B: -{decline:.1f}%")
        
        self.calculate_statistical_significance(
            len(conversions_alta_margem_a), len(clicks_alta_margem_a),
            len(conversions_alta_margem_b), len(clicks_alta_margem_b)
        )
        
        self.analyze_revenue(conversions_alta_margem_a, conversions_alta_margem_b)
        
    def calculate_statistical_significance(self, conv_a, clicks_a, conv_b, clicks_b):
        print(f"\n--- SIGNIFICÂNCIA ESTATÍSTICA ---")
        
        if clicks_a < 10 or clicks_b < 10:
            print("⚠️  Dados insuficientes para teste de significância (mínimo 10 cliques por grupo)")
            return
            
        p1 = conv_a / clicks_a if clicks_a > 0 else 0
        p2 = conv_b / clicks_b if clicks_b > 0 else 0
        
        p_pool = (conv_a + conv_b) / (clicks_a + clicks_b)
        
        se = np.sqrt(p_pool * (1 - p_pool) * (1/clicks_a + 1/clicks_b))
        
        z_score = (p2 - p1) / se if se > 0 else 0
        
        p_value = 2 * (1 - stats.norm.cdf(abs(z_score)))
        
        print(f"Z-score: {z_score:.3f}")
        print(f"P-valor: {p_value:.3f}")
        
        if p_value < 0.05:
            print("✅ Resultado SIGNIFICATIVO (p < 0.05)")
            if p2 > p1:
                print("🎉 Grupo B (Variante) É VENCEDOR!")
            else:
                print("📊 Grupo A (Controle) É VENCEDOR!")
        else:
            print("❌ Resultado NÃO SIGNIFICATIVO (p ≥ 0.05)")
            print("🔄 Continue o teste por mais tempo ou aumente o tráfego")
            
        margin_error = 1.96 * se 
        diff = p2 - p1
        ci_lower = diff - margin_error
        ci_upper = diff + margin_error
        
        print(f"Intervalo de Confiança (95%): [{ci_lower:.3f}, {ci_upper:.3f}]")
        
    def analyze_revenue(self, conversions_a, conversions_b):
        print(f"\n--- ANÁLISE DE RECEITA ---")
        
        revenue_a = sum(float(c['data'].get('valor', 0)) for c in conversions_a)
        revenue_b = sum(float(c['data'].get('valor', 0)) for c in conversions_b)
        
        avg_revenue_a = revenue_a / len(conversions_a) if conversions_a else 0
        avg_revenue_b = revenue_b / len(conversions_b) if conversions_b else 0
        
        print(f"Receita Total Grupo A: R$ {revenue_a:.2f}")
        print(f"Receita Total Grupo B: R$ {revenue_b:.2f}")
        print(f"Receita Média por Conversão A: R$ {avg_revenue_a:.2f}")
        print(f"Receita Média por Conversão B: R$ {avg_revenue_b:.2f}")
        
        if revenue_b > revenue_a:
            improvement = ((revenue_b - revenue_a) / revenue_a * 100) if revenue_a > 0 else float('inf')
            print(f"💰 Melhoria na Receita: +{improvement:.1f}%")
        
    def generate_recommendations(self):
        print(f"\n--- RECOMENDAÇÕES ---")
        print("1. Se o Grupo B mostrar significância estatística positiva:")
        print("   → Implemente o badge para 100% dos usuários")
        print("   → Continue monitorando por mais 1-2 semanas")
        
        print("\n2. Se não houver significância estatística:")
        print("   → Continue o teste por mais 7-14 dias")
        print("   → Considere aumentar o tráfego")
        print("   → Teste variações do badge (cor, texto, posição)")
        
        print("\n3. Se o Grupo A (controle) for melhor:")
        print("   → Remova o badge e teste outras hipóteses")
        print("   → Considere testar na página de detalhes do produto")
        print("   → Foque em outras estratégias (preço, descrição, etc.)")

def main():
    analyzer = ABTestAnalyzer()
    
    if analyzer.load_data():
        analyzer.analyze_ab_test(days_back=14)
        analyzer.generate_recommendations()
    else:
        print("Execute a aplicação Flask e navegue pelo site para gerar dados de análise.")

if __name__ == "__main__":
    main()