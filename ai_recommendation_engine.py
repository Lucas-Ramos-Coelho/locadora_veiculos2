import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timedelta
import json
import random
from typing import Dict, List, Tuple

class VehicleRecommendationEngine:
    def __init__(self):
        self.vehicle_features = None
        self.user_profiles = None
        self.interaction_matrix = None
        self.user_clusters = None
        self.scaler = StandardScaler()
        self.tfidf = TfidfVectorizer(stop_words=None)
        
        self._initialize_sample_data()
        
    def _initialize_sample_data(self):
        
        self.vehicles_db = {
            1: {'nome': 'Fiat Mobi', 'categoria': 'compactos', 'valor': 80.00, 'combustivel': 'flex', 'passageiros': 5, 'bagagem': 2, 'economia': 'alta', 'conforto': 'básico'},
            2: {'nome': 'Renault Kwid', 'categoria': 'compactos', 'valor': 75.00, 'combustivel': 'flex', 'passageiros': 5, 'bagagem': 2, 'economia': 'alta', 'conforto': 'básico'},
            3: {'nome': 'Jeep Renegade', 'categoria': 'suvs', 'valor': 150.00, 'combustivel': 'flex', 'passageiros': 5, 'bagagem': 4, 'economia': 'média', 'conforto': 'alto'},
            4: {'nome': 'Nissan Kicks', 'categoria': 'suvs', 'valor': 140.00, 'combustivel': 'flex', 'passageiros': 5, 'bagagem': 4, 'economia': 'média', 'conforto': 'alto'},
            5: {'nome': 'Ford Mustang', 'categoria': 'esportivos', 'valor': 350.00, 'combustivel': 'gasolina', 'passageiros': 4, 'bagagem': 2, 'economia': 'baixa', 'conforto': 'premium'}
        }
        
        self.users_db = {
            'user_001': {'idade': 28, 'regiao': 'SP', 'ocupacao': 'executivo', 'renda': 'alta', 'finalidade_comum': 'negócios'},
            'user_002': {'idade': 35, 'regiao': 'RJ', 'ocupacao': 'professor', 'renda': 'média', 'finalidade_comum': 'família'},
            'user_003': {'idade': 42, 'regiao': 'MG', 'ocupacao': 'empresário', 'renda': 'alta', 'finalidade_comum': 'lazer'},
            'user_004': {'idade': 25, 'regiao': 'SP', 'ocupacao': 'estudante', 'renda': 'baixa', 'finalidade_comum': 'economia'},
            'user_005': {'idade': 38, 'regiao': 'RS', 'ocupacao': 'engenheiro', 'renda': 'alta', 'finalidade_comum': 'aventura'},
        }
        
        self.interactions_db = [
            ('user_001', 5, 5, '2025-10-01'),  
            ('user_001', 3, 4, '2025-10-05'),  
            ('user_002', 3, 5, '2025-10-02'),  
            ('user_002', 4, 4, '2025-10-07'),
            ('user_003', 5, 5, '2025-10-03'),  
            ('user_003', 3, 3, '2025-10-08'),
            ('user_004', 1, 5, '2025-10-04'),  
            ('user_004', 2, 4, '2025-10-09'),
            ('user_005', 3, 5, '2025-10-05'), 
            ('user_005', 4, 5, '2025-10-10'),
        ]
        
    def extract_vehicle_features(self):
        features_list = []
        
        for vehicle_id, info in self.vehicles_db.items():
            text_features = f"{info['categoria']} {info['combustivel']} {info['economia']} {info['conforto']}"
            features_list.append(text_features)
            
        self.vehicle_features = self.tfidf.fit_transform(features_list)
        
    def build_user_profiles(self):
        profile_data = []
        
        for user_id, info in self.users_db.items():
            idade_norm = (info['idade'] - 20) / 50  
            
            renda_map = {'baixa': 1, 'média': 2, 'alta': 3}
            renda_norm = renda_map[info['renda']] / 3
            
            profile_data.append([idade_norm, renda_norm])
            
        self.user_profiles = np.array(profile_data)
        
    def create_interaction_matrix(self):
        users = list(self.users_db.keys())
        vehicles = list(self.vehicles_db.keys())
        
        matrix = np.zeros((len(users), len(vehicles)))
        
        for user_id, vehicle_id, rating, timestamp in self.interactions_db:
            user_idx = users.index(user_id)
            vehicle_idx = vehicles.index(vehicle_id)
            matrix[user_idx, vehicle_idx] = rating
            
        self.interaction_matrix = matrix
        self.user_list = users
        self.vehicle_list = vehicles
        
    def cluster_users(self):
        if self.user_profiles is None:
            self.build_user_profiles()
            
        profiles_scaled = self.scaler.fit_transform(self.user_profiles)
        
        kmeans = KMeans(n_clusters=3, random_state=42)
        self.user_clusters = kmeans.fit_predict(profiles_scaled)
        
    def get_content_based_recommendations(self, user_preferences: Dict) -> List[Tuple[int, float]]:
        if self.vehicle_features is None:
            self.extract_vehicle_features()
            
        user_pref_text = f"{user_preferences.get('categoria', '')} {user_preferences.get('economia', '')} {user_preferences.get('conforto', '')}"
        user_vector = self.tfidf.transform([user_pref_text])
        
        similarities = cosine_similarity(user_vector, self.vehicle_features).flatten()
        
        vehicle_indices = list(self.vehicles_db.keys())
        recommendations = list(zip(vehicle_indices, similarities))
        recommendations.sort(key=lambda x: x[1], reverse=True)
        
        return recommendations
        
    def get_collaborative_recommendations(self, user_id: str) -> List[Tuple[int, float]]:
        if self.interaction_matrix is None:
            self.create_interaction_matrix()
            
        try:
            user_idx = self.user_list.index(user_id)
            user_ratings = self.interaction_matrix[user_idx]
            
            user_similarities = cosine_similarity([user_ratings], self.interaction_matrix).flatten()
            
            similar_users_idx = np.argsort(user_similarities)[::-1][1:4]  
            
            recommendations = []
            for vehicle_idx, vehicle_id in enumerate(self.vehicle_list):
                if user_ratings[vehicle_idx] == 0: 
                    score = 0
                    weight_sum = 0
                    
                    for similar_idx in similar_users_idx:
                        similar_rating = self.interaction_matrix[similar_idx, vehicle_idx]
                        if similar_rating > 0:
                            weight = user_similarities[similar_idx]
                            score += weight * similar_rating
                            weight_sum += weight
                    
                    if weight_sum > 0:
                        final_score = score / weight_sum
                        recommendations.append((vehicle_id, final_score))
            
            recommendations.sort(key=lambda x: x[1], reverse=True)
            return recommendations
            
        except ValueError:
            return self.get_popularity_recommendations()
            
    def get_popularity_recommendations(self) -> List[Tuple[int, float]]:
        if self.interaction_matrix is None:
            self.create_interaction_matrix()
            
        popularity_scores = []
        for vehicle_idx, vehicle_id in enumerate(self.vehicle_list):
            ratings = self.interaction_matrix[:, vehicle_idx]
            ratings = ratings[ratings > 0]  
            
            if len(ratings) > 0:
                popularity = np.mean(ratings) * len(ratings)  
            else:
                popularity = 0
                
            popularity_scores.append((vehicle_id, popularity))
        
        popularity_scores.sort(key=lambda x: x[1], reverse=True)
        return popularity_scores
        
    def get_contextual_recommendations(self, context: Dict) -> List[Tuple[int, float]]:
        recommendations = []
        
        for vehicle_id, info in self.vehicles_db.items():
            score = 0
            
            if context.get('finalidade') == 'negócios':
                if info['conforto'] in ['alto', 'premium']:
                    score += 2
                if info['categoria'] in ['suvs', 'esportivos']:
                    score += 1
                    
            elif context.get('finalidade') == 'família':
                if info['passageiros'] >= 5:
                    score += 2
                if info['bagagem'] >= 3:
                    score += 1
                if info['categoria'] == 'suvs':
                    score += 1
                    
            elif context.get('finalidade') == 'economia':
                if info['economia'] == 'alta':
                    score += 2
                if info['valor'] <= 100:
                    score += 2
                    
            elif context.get('finalidade') == 'aventura':
                if info['categoria'] == 'suvs':
                    score += 2
                if info['combustivel'] == 'flex':
                    score += 1
                    
            orcamento = context.get('orcamento', 200)
            if info['valor'] <= orcamento:
                score += 1
            else:
                score -= 1
                
            recommendations.append((vehicle_id, score))
        
        recommendations.sort(key=lambda x: x[1], reverse=True)
        return recommendations
        
    def get_hybrid_recommendations(self, user_id: str, user_preferences: Dict, context: Dict, limit: int = 3) -> List[Dict]:
        
        if self.vehicle_features is None:
            self.extract_vehicle_features()
        if self.interaction_matrix is None:
            self.create_interaction_matrix()
        content_recs = self.get_content_based_recommendations(user_preferences)
        collab_recs = self.get_collaborative_recommendations(user_id)
        context_recs = self.get_contextual_recommendations(context)
        popularity_recs = self.get_popularity_recommendations()
        
        final_scores = {}
        
        weights = {
            'content': 0.3,
            'collaborative': 0.35,
            'contextual': 0.25,
            'popularity': 0.1
        }
        
        for vehicle_id in self.vehicles_db.keys():
            final_scores[vehicle_id] = 0
            
            content_score = next((score for vid, score in content_recs if vid == vehicle_id), 0)
            final_scores[vehicle_id] += weights['content'] * content_score
            
            collab_score = next((score for vid, score in collab_recs if vid == vehicle_id), 0)
            final_scores[vehicle_id] += weights['collaborative'] * (collab_score / 5.0)  # Normaliza rating
            
            context_score = next((score for vid, score in context_recs if vid == vehicle_id), 0)
            final_scores[vehicle_id] += weights['contextual'] * (context_score / 5.0)  # Normaliza
            
            pop_score = next((score for vid, score in popularity_recs if vid == vehicle_id), 0)
            max_pop = max([score for _, score in popularity_recs]) if popularity_recs else 1
            final_scores[vehicle_id] += weights['popularity'] * (pop_score / max_pop)
        
        sorted_recommendations = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)
        
        recommendations = []
        for vehicle_id, score in sorted_recommendations[:limit]:
            vehicle_info = self.vehicles_db[vehicle_id].copy()
            vehicle_info['id'] = vehicle_id
            vehicle_info['recommendation_score'] = score
            vehicle_info['confidence'] = min(score * 100, 95)  
            recommendations.append(vehicle_info)
            
        return recommendations
        
    def learn_from_interaction(self, user_id: str, vehicle_id: int, interaction_type: str, rating: float = None):
        timestamp = datetime.now().isoformat()
        
        if rating is not None:
            self.interactions_db.append((user_id, vehicle_id, rating, timestamp))
            
        feedback = {
            'user_id': user_id,
            'vehicle_id': vehicle_id,
            'interaction_type': interaction_type,
            'timestamp': timestamp,
            'rating': rating
        }
        
        print(f"IA LEARNING: {feedback}")
        
        if len(self.interactions_db) % 10 == 0:
            self.create_interaction_matrix()

recommendation_engine = VehicleRecommendationEngine()