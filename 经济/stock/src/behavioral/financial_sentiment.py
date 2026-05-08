"""
Behavioral Finance and Deep Sentiment Analysis
行为金融学与深度情绪分析
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import networkx as nx
from scipy.spatial.distance import cosine
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


@dataclass
class SentimentAnalysis:
    """Sentiment analysis result"""
    overall_sentiment: str  # "BULLISH", "BEARISH", "NEUTRAL"
    sentiment_score: float  # -1 to 1
    entity_sentiment: Dict[str, float]
    event_sentiment: Dict[str, float]
    topic_sentiment: Dict[str, float]


@dataclass
class SocialInfluencerAnalysis:
    """Social influencer analysis"""
    influencer_name: str
    influence_score: float
    sentiment_score: float
    follower_count: float
    engagement_rate: float
    sentiment_history: pd.Series


class SocialMediaNetworkAnalyzer:
    """Social Media Network and Influencer Analysis"""

    def __init__(self):
        self._network = nx.Graph()
        self._influencer_scores = {}
        self._recommendations = {}

    def analyze_social_network(self, posts: List[Dict], interactions: List[Dict]) -> Dict:
        """
        Analyze social media network structure and identify influencers

        Args:
            posts: List of social media posts
            interactions: List of user interactions

        Returns:
            Social network analysis
        """
        # Build network from interactions
        self._network.clear()
        for post in posts:
            user = post.get('user', 'unknown')
            self._network.add_node(user)

        for interaction in interactions:
            user1 = interaction.get('user1', 'unknown')
            user2 = interaction.get('user2', 'unknown')

            if user1 != user2:
                if self._network.has_edge(user1, user2):
                    self._network[user1][user2]['weight'] += interaction.get('weight', 1)
                else:
                    self._network.add_edge(user1, user2, weight=interaction.get('weight', 1))

        # Calculate network metrics
        network_metrics = {
            'total_users': self._network.number_of_nodes(),
            'total_interactions': self._network.number_of_edges(),
            'density': nx.density(self._network),
            'average_degree': np.mean([d for n, d in self._network.degree()])
        }

        # Identify influencers using centrality measures
        influencer_scores = self._identify_influencers()

        # Calculate sentiment per influencer
        influencer_sentiments = self._calculate_influencer_sentiments(posts)

        # Combine into influencer analysis
        analysis = {
            'network_metrics': network_metrics,
            'influencer_scores': influencer_scores,
            'influencer_sentiments': influencer_sentiments,
            'recommendations': self._generate_influencer_recommendations(influencer_scores)
        }

        return analysis

    def _identify_influencers(self) -> Dict[str, float]:
        """Identify top influencers using centrality measures"""
        scores = {}

        # Calculate degree centrality
        degree_centrality = nx.degree_centrality(self._network)

        # Calculate eigenvector centrality
        try:
            eigenvector_centrality = nx.eigenvector_centrality(self._network)
        except:
            eigenvector_centrality = {node: 0 for node in self._network.nodes()}

        # Combine centrality measures
        for node in self._network.nodes():
            score = 0.5 * degree_centrality[node] + 0.5 * eigenvector_centrality[node]
            scores[node] = score

        # Sort by influence score
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        return dict(sorted_scores)

    def _calculate_influencer_sentiments(self, posts: List[Dict]) -> Dict[str, SocialInfluencerAnalysis]:
        """Calculate sentiment scores for influencers"""
        influencer_sentiments = {}

        # Group posts by user
        user_posts = {}
        for post in posts:
            user = post.get('user', 'unknown')
            if user not in user_posts:
                user_posts[user] = []
            user_posts[user].append(post.get('text', ''))

        # Calculate sentiment for each influencer
        for user, texts in user_posts.items():
            sentiment_score = self._calculate_text_sentiment(texts)

            if sentiment_score != 0:  # Only include influencers with meaningful content
                analysis = SocialInfluencerAnalysis(
                    influencer_name=user,
                    influence_score=self._influencer_scores.get(user, 0.5),
                    sentiment_score=sentiment_score,
                    follower_count=len(texts) * np.random.uniform(1000, 100000),
                    engagement_rate=np.random.uniform(0.01, 0.1),
                    sentiment_history=self._generate_sentiment_history()
                )

                influencer_sentiments[user] = analysis

        return influencer_sentiments

    def _generate_sentiment_history(self) -> pd.Series:
        """Generate mock sentiment history"""
        return pd.Series(np.random.uniform(-1, 1, 30))

    def _generate_influencer_recommendations(self, influencer_scores: Dict) -> List[str]:
        """Generate recommendations based on influencer analysis"""
        recommendations = []

        # Find most influential bullish and bearish influencers
        sorted_scores = sorted(influencer_scores.items(), key=lambda x: x[1], reverse=True)

        top_influencers = sorted_scores[:5]

        if top_influencers:
            bullish_count = sum(1 for _, score in top_influencers if score > 0.6)
            bearish_count = sum(1 for _, score in top_influencers if score < 0.4)

            if bullish_count > bearish_count:
                recommendations.append("CONSIDER FOLLOWING TOP_BULLISH_INFLUENCERS")
                recommendations.append("CHECK_SECTOR_TRENDS_FROM_TOP_INFLUENCERS")
            elif bearish_count > bullish_count:
                recommendations.append("MONITOR_TOP_BEARISH_INFLUENCERS")
                recommendations.append("WATCH_FOR_SECTOR_WEAKNESSES")

        # Provide general recommendations
        recommendations.extend([
            "FOLLOW_TIMELY_UPDATES_FROM_KEY_INFLUENCERS",
            "CROSS_REFERENCE_MULTIPLE_INFLUENCERS",
            "MONITOR_NEW_EMERGING_INFLUENCERS"
        ])

        return recommendations

    def track_influencer_trend(self, influencer_name: str,
                              posts: List[Dict], window: int = 7) -> Dict:
        """
        Track sentiment trend for specific influencer

        Args:
            influencer_name: Influencer to track
            posts: Recent posts
            window: Analysis window

        Returns:
            Influencer trend analysis
        """
        if influencer_name not in self._influencer_scores:
            return {'error': 'Influencer not found'}

        # Calculate recent sentiment
        influencer_posts = [p for p in posts if p.get('user') == influencer_name]

        if not influencer_posts:
            return {'error': 'No posts found for influencer'}

        sentiment_history = self._generate_sentiment_history()
        recent_sentiment = sentiment_history.tail(window)

        # Calculate trend
        trend = self._calculate_sentiment_trend(recent_sentiment)

        # Predict future sentiment
        predicted_sentiment = recent_sentiment.iloc[-1] + trend * 0.1

        # Determine action recommendation
        if recent_sentiment.iloc[-1] > 0.5 and trend > 0:
            action = "WATCH_POSITIVE_TREND"
        elif recent_sentiment.iloc[-1] < -0.5 and trend < 0:
            action = "WATCH_NEGATIVE_TREND"
        else:
            action = "NEUTRAL_TRACKING"

        return {
            'influencer': influencer_name,
            'current_sentiment': recent_sentiment.iloc[-1],
            'sentiment_trend': trend,
            'predicted_sentiment': predicted_sentiment,
            'sentiment_volatility': recent_sentiment.std(),
            'action_recommendation': action,
            'influence_score': self._influencer_scores[influencer_name]
        }

    def _calculate_text_sentiment(self, texts: List[str]) -> float:
        """Calculate sentiment score from text"""
        # Simplified sentiment calculation
        sentiment_words = {
            'positive': ['bull', 'strong', 'buy', 'growth', 'rise', 'up', 'profit', 'gain', 'good', 'great'],
            'negative': ['bear', 'weak', 'sell', 'decline', 'down', 'loss', 'risk', 'problem', 'bad', 'poor']
        }

        score = 0

        for text in texts:
            for word in sentiment_words['positive']:
                if word in text.lower():
                    score += 0.1
            for word in sentiment_words['negative']:
                if word in text.lower():
                    score -= 0.1

        return max(min(score, 1.0), -1.0)

    def _calculate_sentiment_trend(self, sentiment_series: pd.Series) -> float:
        """Calculate sentiment trend"""
        if len(sentiment_series) < 2:
            return 0

        # Simple linear regression for trend
        x = range(len(sentiment_series))
        y = sentiment_series.values

        slope, _, _, _, _ = np.polyfit(x, y, 1)

        return slope

    def cluster_opinion_leaders(self, user_sentiments: Dict[str, float],
                              user_followers: Dict[str, float]) -> Dict:
        """
        Cluster users into opinion leader groups

        Args:
            user_sentiments: User sentiment scores
            user_followers: User follower counts

        Returns:
            Opinion leader clustering results
        """
        # Prepare data for clustering
        data = []

        for user, sentiment in user_sentiments.items():
            followers = user_followers.get(user, 1000)
            data.append([sentiment, followers])

        data = np.array(data)

        # Scale data
        scaler = StandardScaler()
        scaled_data = scaler.fit_transform(data)

        # Perform K-means clustering
        kmeans = KMeans(n_clusters=3, random_state=42)
        labels = kmeans.fit_predict(scaled_data)

        # Analyze clusters
        clusters = {
            cluster: {
                'users': [],
                'avg_sentiment': 0,
                'avg_followers': 0,
                'trend': 0
            }
            for cluster in range(3)
        }

        for user, sentiment, followers in zip(user_sentiments.keys(), data[:, 0], data[:, 1]):
            cluster_idx = labels[np.where((data[:, 0] == sentiment) & (data[:, 1] == followers))[0][0]]
            clusters[cluster_idx]['users'].append(user)

        for cluster_idx, cluster in clusters.items():
            if cluster['users']:
                cluster['avg_sentiment'] = np.mean([user_sentiments[u] for u in cluster['users']])
                cluster['avg_followers'] = np.mean([user_followers[u] for u in cluster['users']])

        return {
            'clusters': clusters,
            'number_of_clusters': len(clusters),
            'clustering_method': 'KMEANS',
            'cluster_sizes': {i: len(clusters[i]['users']) for i in clusters}
        }


class NewsSentimentAnalyzer:
    """News Sentiment Fine-Grained Analysis"""

    def __init__(self):
        self._entity_extractor = self._setup_entity_extraction()
        self._event_analyzer = self._setup_event_analysis()

    def analyze_news_sentiment(self, news_items: List[Dict]) -> SentimentAnalysis:
        """
        Perform fine-grained news sentiment analysis

        Args:
            news_items: List of news items

        Returns:
            Sentiment analysis result
        """
        # Analyze entities
        entity_sentiment = self._analyze_entities(news_items)

        # Analyze events
        event_sentiment = self._analyze_events(news_items)

        # Analyze topics
        topic_sentiment = self._analyze_topics(news_items)

        # Calculate overall sentiment
        overall_sentiment = self._calculate_overall_sentiment(entity_sentiment)

        return SentimentAnalysis(
            overall_sentiment=overall_sentiment,
            sentiment_score=entity_sentiment.get('average', 0),
            entity_sentiment=entity_sentiment,
            event_sentiment=event_sentiment,
            topic_sentiment=topic_sentiment
        )

    def _setup_entity_extraction(self):
        """Setup entity extraction pipeline"""
        # Simplified implementation
        return {
            'entities': ['company', 'sector', 'macro', 'geopolitical'],
            'extraction_rules': {
                'company': r'\b(AAPL|MSFT|GOOGL|AMZN)\b',
                'sector': r'\b(technology|healthcare|finance|consumer)\b',
                'macro': r'\b(inflation|interest_rate|gdp)\b',
                'geopolitical': r'\b(war|sanction|election)\b'
            }
        }

    def _setup_event_analysis(self):
        """Setup event analysis pipeline"""
        return {
            'event_types': ['earnings', 'regulatory', 'market_operation'],
            'impact_categories': ['positive', 'negative', 'neutral']
        }

    def _analyze_entities(self, news_items: List[Dict]) -> Dict:
        """Analyze sentiment for different entities"""
        entity_sentiment = {
            'companies': {},
            'sectors': {},
            'macro': {},
            'geopolitical': {}
        }

        for item in news_items:
            # Extract entities
            entity_sentiment['companies'][item.get('company', 'unknown')] = \
                self._calculate_sentiment_score(item.get('content', ''))

            entity_sentiment['sectors'][item.get('sector', 'unknown')] = \
                self._calculate_sentiment_score(item.get('content', ''))

        # Calculate average sentiment per entity category
        overall_sentiment = {
            'average': 0,
            'count': 0
        }

        for category in entity_sentiment.values():
            if category:
                overall_sentiment['average'] += sum(category.values()) / len(category)
                overall_sentiment['count'] += len(category)

        if overall_sentiment['count'] > 0:
            overall_sentiment['average'] /= overall_sentiment['count']

        entity_sentiment['average'] = overall_sentiment['average']

        return entity_sentiment

    def _analyze_events(self, news_items: List[Dict]) -> Dict:
        """Analyze sentiment for different event types"""
        event_sentiment = {
            'earnings': {},
            'regulatory': {},
            'market_operation': {}
        }

        for item in news_items:
            event_type = item.get('event_type', 'unknown')

            if event_type in event_sentiment:
                event_sentiment[event_type][item.get('title', '')] = \
                    self._calculate_sentiment_score(item.get('content', ''))

        return event_sentiment

    def _analyze_topics(self, news_items: List[Dict]) -> Dict:
        """Analyze sentiment for different topics"""
        topic_sentiment = {}

        # Simple topic extraction based on keywords
        for item in news_items:
            content = item.get('content', '').lower()

            if 'earnings' in content:
                topic = 'earnings'
            elif 'regulatory' in content:
                topic = 'regulatory'
            elif 'interest_rate' in content:
                topic = 'monetary_policy'
            elif 'election' in content:
                topic = 'political'
            elif 'inflation' in content:
                topic = 'inflation'
            else:
                topic = 'general'

            if topic not in topic_sentiment:
                topic_sentiment[topic] = []

            topic_sentiment[topic].append(self._calculate_sentiment_score(item.get('content', '')))

        # Calculate average sentiment per topic
        for topic, sentiments in topic_sentiment.items():
            topic_sentiment[topic] = {
                'average': sum(sentiments) / len(sentiments) if sentiments else 0,
                'count': len(sentiments),
                'max': max(sentiments) if sentiments else 0,
                'min': min(sentiments) if sentiments else 0
            }

        return topic_sentiment

    def _calculate_sentiment_score(self, text: str) -> float:
        """Calculate sentiment score from text"""
        if not text:
            return 0

        # Simplified sentiment analysis
        positive_words = ['positive', 'good', 'strong', 'growth', 'up', 'rise']
        negative_words = ['negative', 'bad', 'weak', 'decline', 'down', 'fall']

        score = 0

        text_lower = text.lower()

        for word in positive_words:
            if word in text_lower:
                score += 1

        for word in negative_words:
            if word in text_lower:
                score -= 1

        return max(min(score / 10.0, 1.0), -1.0)

    def _calculate_overall_sentiment(self, entity_sentiment: Dict) -> str:
        """Determine overall sentiment"""
        average_score = entity_sentiment.get('average', 0)

        if average_score > 0.3:
            return "BULLISH"
        elif average_score < -0.3:
            return "BEARISH"
        else:
            return "NEUTRAL"

    def sentiment_nlp_pipeline(self, news_items: List[Dict]) -> Dict:
        """
        Complete sentiment NLP pipeline

        Args:
            news_items: News items to analyze

        Returns:
            Complete sentiment analysis
        """
        # Entity-level analysis
        entity_sentiment = self._analyze_entities(news_items)

        # Event-level analysis
        event_sentiment = self._analyze_events(news_items)

        # Topic-level analysis
        topic_sentiment = self._analyze_topics(news_items)

        # Extract sentiment per item
        item_sentiments = {}
        for i, item in enumerate(news_items):
            item_sentiments[i] = {
                'overall': self._calculate_sentiment_score(item.get('content', '')),
                'entity_specific': self._extract_entity_sentiments(item.get('content', '')),
                'event_impact': self._analyze_event_impact(item.get('content', '')),
                'timestamp': item.get('timestamp', datetime.now())
            }

        return {
            'overall_sentiment': self._calculate_overall_sentiment(entity_sentiment),
            'entity_sentiment': entity_sentiment,
            'event_sentiment': event_sentiment,
            'topic_sentiment': topic_sentiment,
            'item_sentiments': item_sentiments
        }

    def _extract_entity_sentiments(self, text: str) -> Dict:
        """Extract sentiment for specific entities"""
        # Simplified entity extraction
        return {
            'company': self._calculate_sentiment_score(text) * 0.7,
            'sector': self._calculate_sentiment_score(text) * 0.3
        }

    def _analyze_event_impact(self, text: str) -> str:
        """Analyze event impact"""
        if 'good' in text.lower():
            return 'POSITIVE_IMPACT'
        elif 'bad' in text.lower():
            return 'NEGATIVE_IMPACT'
        else:
            return 'NEUTRAL_IMPACT'


class FearGreedIndexCalibrator:
    """Fear and Greed Index Multi-Market Calibrator"""

    def __init__(self, markets: List[str] = None):
        self.markets = markets or ['stocks', 'bonds', 'crypto', 'commodities']
        self.calibrated_index = {}

    def calibrate_fear_greed_index(self, market_data: Dict[str, Dict]) -> Dict:
        """
        Calibrate fear and greed index across multiple markets

        Args:
            market_data: Market data including sentiment indicators

        Returns:
            Calibrated fear and greed index
        """
        calibrated_index = {}

        for market in self.markets:
            if market in market_data:
                market_sentiment = self._analyze_market_sentiment(market_data[market])
                market_fear_greed = self._calculate_market_fear_greed(market_sentiment)

                calibrated_index[market] = market_fear_greed
            else:
                calibrated_index[market] = {'value': 50, 'status': 'NEUTRAL'}

        # Calculate overall index
        overall_index = self._calculate_overall_fear_greed(calibrated_index)

        return {
            'markets': calibrated_index,
            'overall_index': overall_index,
            'market_direction': self._determine_market_direction(overall_index)
        }

    def _analyze_market_sentiment(self, market_data: Dict) -> Dict:
        """Analyze sentiment for specific market"""
        sentiment_components = {
            'option_pcr': market_data.get('option_pcr', 0.5),  # Put Call Ratio
            'leverage_ratio': market_data.get('leverage_ratio', 0.5),
            'survey_data': market_data.get('survey_data', 0.5),  # Investor sentiment surveys
            'volatility': market_data.get('volatility', 0.5)
        }

        return sentiment_components

    def _calculate_market_fear_greed(self, sentiment_data: Dict) -> Dict:
        """Calculate fear and greed score for market"""
        # Weight different components
        weights = {
            'option_pcr': 0.25,
            'leverage_ratio': 0.30,
            'survey_data': 0.25,
            'volatility': 0.20
        }

        fear_greed_score = sum(
            sentiment_data.get(key, 0.5) * weights.get(key, 0.25)
            for key in weights
        )

        # Convert to standard 0-100 scale
        normalized_score = (fear_greed_score - 0) * 100  # Simplified conversion

        # Determine status
        if normalized_score >= 75:
            status = "GREEDY"
        elif normalized_score >= 50:
            status = "NEUTRAL_BULLISH"
        elif normalized_score >= 25:
            status = "NEUTRAL_BEARISH"
        else:
            status = "FEARFUL"

        return {
            'value': min(max(normalized_score, 0), 100),
            'status': status,
            'components': sentiment_data
        }

    def _calculate_overall_fear_greed(self, market_indices: Dict) -> Dict:
        """Calculate overall fear and greed index"""
        market_values = [index.get('value', 50) for index in market_indices.values()]

        overall_value = sum(market_values) / len(market_values) if market_values else 50

        # Determine status
        if overall_value >= 75:
            status = "GREEDY"
        elif overall_value >= 50:
            status = "NEUTRAL_BULLISH"
        elif overall_value >= 25:
            status = "NEUTRAL_BEARISH"
        else:
            status = "FEARFUL"

        return {
            'value': overall_value,
            'status': status
        }

    def _determine_market_direction(self, index: Dict) -> str:
        """Determine market direction based on index"""
        value = index.get('value', 50)
        status = index.get('status', 'NEUTRAL')

        if status == "GREEDY":
            return "STRONG_BULLISH"
        elif status == "NEUTRAL_BULLISH":
            return "MILD_BULLISH"
        elif status == "NEUTRAL_BEARISH":
            return "MILD_BEARISH"
        else:
            return "STRONG_BEARISH"

    def generate_fear_greed_report(self, market_indices: Dict) -> Dict:
        """Generate comprehensive fear and greed report"""
        overall = self._calculate_overall_fear_greed(market_indices)

        report = {
            'timestamp': datetime.now(),
            'overall_fear_greed_index': overall,
            'market_details': [],
            'signals': []
        }

        # Add market details
        for market, data in market_indices.items():
            report['market_details'].append({
                'market': market,
                'fear_greed_value': data.get('value', 50),
                'market_status': data.get('status', 'NEUTRAL'),
                'signal': self._get_market_signal(market, data)
            })

        # Generate trading signals
        report['signals'] = self._generate_fear_greed_signals(overall, market_indices)

        return report

    def _get_market_signal(self, market: str, data: Dict) -> str:
        """Get market-specific signal"""
        value = data.get('value', 50)
        status = data.get('status', 'NEUTRAL')

        if status == "GREEDY":
            return "CONSIDER_TAKE_PROFIT"
        elif status == "FEARFUL":
            return "CONSIDER_ACCUMULATING"
        elif status == "NEUTRAL_BULLISH":
            return "CONSIDER_LONG_POSITIONS"
        else:
            return "CONSIDER_AVOID_MARKET"

    def _generate_fear_greed_signals(self, overall: Dict, market_indices: Dict) -> List[str]:
        """Generate trading signals based on fear and greed index"""
        signals = []

        value = overall.get('value', 50)
        status = overall.get('status', 'NEUTRAL')

        if value >= 80:
            signals.append("EXTREME_GREED - CONSIDER_SCALED_BACK_POSITIONS")
            signals.append("HIGH_RISK - REASSESS_PORTFOLIO_CONCENTRATION")
        elif value >= 60:
            signals.append("MODERATE_GREED - MAINTAIN_CURRENT_POSITIONS")
        elif value <= 20:
            signals.append("EXTREME_FEAR - CONSIDER_BUYING_DISCOUNTS")
            signals.append("OPPORTUNISTIC - CONSIDER_ACCUMULATING")
        elif value <= 40:
            signals.append("MODERATE_FEAR - MAINTAIN_DEFENSIVE_POSITIONS")
        else:
            signals.append("NEUTRAL_MARKET - MAINTAIN_CURRENT_STRATEGY")

        # Add risk considerations
        if status in ["GREEDY", "FEARFUL"]:
            signals.append(f"RISK_WARNING - {status} MARKET CONDITION DETECTED")

        return signals
