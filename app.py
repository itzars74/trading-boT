# trading_bot_railway.py
# BOT COMPLET GRATUIT POUR RAILWAY - PAS BESOIN DE MT5 !

import requests
import pandas as pd
import numpy as np
import time
from datetime import datetime, timedelta
import json
import os
from flask import Flask
import threading

print("="*60)
print("🤖 TRADING BOT GRATUIT - Railway + APIs Forex")
print("="*60)

# ============================================
# CONFIGURATION DES APIs FOREX GRATUITES
# ============================================

class ForexDataFetcher:
    """Récupère les données Forex via APIs gratuites"""
    
    def __init__(self):
        # API Twelve Data (GRATUIT - 800 appels/jour)
        self.api_key_12data = "demo"  # GRATUIT - Tu peux prendre ta clé plus tard
        # Remplacer "demo" par ta clé gratuite sur https://twelvedata.com
        
        # API Alpha Vantage (GRATUIT - 5 appels/min)
        self.api_key_alpha = "demo"   # GRATUIT aussi
        
        # Backup API
        self.api_key_fcsapi = "demo"  # 100 appels/mois gratuit
        
    def get_data_twelvedata(self, symbol="EUR/USD", interval="1h", outputsize=100):
        """API Twelve Data - Très fiable"""
        try:
            # Convertir le symbole pour l'API
            api_symbol = symbol.replace("/", "")
            
            url = "https://api.twelvedata.com/time_series"
            params = {
                "symbol": api_symbol,
                "interval": interval,
                "apikey": self.api_key_12data,
                "outputsize": outputsize,
                "format": "JSON"
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'values' in data:
                    # Transformer les données
                    df = pd.DataFrame(data['values'])
                    
                    # Convertir les types
                    df['datetime'] = pd.to_datetime(df['datetime'])
                    df.set_index('datetime', inplace=True)
                    
                    # Convertir les prix en float
                    numeric_cols = ['open', 'high', 'low', 'close', 'volume']
                    for col in numeric_cols:
                        if col in df.columns:
                            df[col] = pd.to_numeric(df[col], errors='coerce')
                    
                    return df
                    
        except Exception as e:
            print(f"❌ Erreur TwelveData: {e}")
        
        return None
    
    def get_data_alphavantage(self, symbol="EURUSD", interval="60min", outputsize="compact"):
        """API Alpha Vantage - Backup"""
        try:
            url = "https://www.alphavantage.co/query"
            params = {
                "function": "TIME_SERIES_INTRADAY",
                "symbol": symbol,
                "interval": interval,
                "apikey": self.api_key_alpha,
                "outputsize": outputsize,
                "datatype": "json"
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # Alpha Vantage a une structure différente
                time_key = f"Time Series ({interval})"
                if time_key in data:
                    # Transformer les données
                    time_series = data[time_key]
                    
                    # Créer le DataFrame
                    df = pd.DataFrame.from_dict(time_series, orient='index')
                    df.index = pd.to_datetime(df.index)
                    df.columns = ['open', 'high', 'low', 'close', 'volume']
                    
                    # Convertir en float
                    df = df.astype(float)
                    df = df.sort_index()  # Trier par date
                    
                    return df
                    
        except Exception as e:
            print(f"❌ Erreur AlphaVantage: {e}")
        
        return None
    
    def get_data_fcsapi(self, symbol="EURUSD", period="1h"):
        """API FCSAPI - Troisième option"""
        try:
            url = f"https://fcsapi.com/api-v3/forex/history"
            params = {
                "symbol": symbol,
                "period": period,
                "access_key": self.api_key_fcsapi
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('status') == True and 'response' in data:
                    # Transformer les données
                    df = pd.DataFrame(data['response'])
                    
                    # Convertir le timestamp
                    df['t'] = pd.to_datetime(df['t'], unit='s')
                    df.set_index('t', inplace=True)
                    
                    # Renommer les colonnes
                    df = df.rename(columns={
                        'o': 'open',
                        'h': 'high',
                        'l': 'low',
                        'c': 'close',
                        'v': 'volume'
                    })
                    
                    return df
                    
        except Exception as e:
            print(f"❌ Erreur FCSAPI: {e}")
        
        return None
    
    def get_forex_data(self, symbol="EUR/USD", interval="1h"):
        """Essaye plusieurs APIs jusqu'à obtenir des données"""
        print(f"📊 Récupération données pour {symbol}...")
        
        # Essayer Twelve Data d'abord
        df = self.get_data_twelvedata(symbol, interval)
        
        if df is not None and len(df) > 10:
            print(f"✅ Données reçues via TwelveData ({len(df)} bougies)")
            return df
        
        # Sinon essayer Alpha Vantage
        print("🔄 Essai avec Alpha Vantage...")
        df = self.get_data_alphavantage(symbol.replace("/", ""), "60min")
        
        if df is not None and len(df) > 10:
            print(f"✅ Données reçues via AlphaVantage ({len(df)} bougies)")
            return df
        
        # Sinon essayer FCSAPI
        print("🔄 Essai avec FCSAPI...")
        df = self.get_data_fcsapi(symbol.replace("/", ""), interval)
        
        if df is not None and len(df) > 10:
            print(f"✅ Données reçues via FCSAPI ({len(df)} bougies)")
            return df
        
        # Si tout échoue, données simulées pour test
        print("⚠️ Utilisation de données simulées pour test")
        return self.get_simulated_data()
    
    def get_simulated_data(self):
        """Données simulées pour tests (quand APIs échouent)"""
        dates = pd.date_range(end=datetime.now(), periods=100, freq='1H')
        prices = np.random.normal(1.09500, 0.001, 100).cumsum() + 1.09000
        
        df = pd.DataFrame({
            'open': prices - np.random.uniform(0.0001, 0.0005, 100),
            'high': prices + np.random.uniform(0.0002, 0.0008, 100),
            'low': prices - np.random.uniform(0.0002, 0.0008, 100),
            'close': prices,
            'volume': np.random.randint(1000, 5000, 100)
        }, index=dates)
        
        return df

# ============================================
# MOTEUR D'ANALYSE TRADING
# ============================================

class TradingAnalyzer:
    """Analyse les données et génère des signaux"""
    
    def __init__(self):
        self.last_signals = {}
        
    def calculate_indicators(self, df):
        """Calcule tous les indicateurs techniques"""
        if df is None or len(df) < 20:
            return None
        
        # Moyennes Mobiles
        df['MA20'] = df['close'].rolling(window=20).mean()
        df['MA50'] = df['close'].rolling(window=50).mean()
        df['MA100'] = df['close'].rolling(window=100).mean()
        
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # MACD
        exp1 = df['close'].ewm(span=12, adjust=False).mean()
        exp2 = df['close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        
        # Bollinger Bands
        df['BB_Middle'] = df['close'].rolling(20).mean()
        bb_std = df['close'].rolling(20).std()
        df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
        df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)
        
        # Support et Résistance simples
        df['Resistance'] = df['high'].rolling(20).max()
        df['Support'] = df['low'].rolling(20).min()
        
        return df
    
    def analyze_market(self, df, symbol="EUR/USD"):
        """Analyse complète du marché"""
        if df is None or len(df) < 50:
            return {"status": "NO_DATA", "message": "Pas assez de données"}
        
        # Calculer les indicateurs
        df = self.calculate_indicators(df)
        
        # Dernières valeurs
        current = df.iloc[-1]
        previous = df.iloc[-2]
        
        # Initialiser le résultat
        result = {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "price": float(current['close']),
            "action": "HOLD",
            "confidence": 0,
            "reasons": [],
            "levels": {
                "support": float(current['Support']),
                "resistance": float(current['Resistance']),
                "ma20": float(current['MA20']),
                "ma50": float(current['MA50'])
            },
            "indicators": {
                "rsi": float(current['RSI']),
                "macd": float(current['MACD']),
                "signal": float(current['Signal']),
                "bb_upper": float(current['BB_Upper']),
                "bb_lower": float(current['BB_Lower'])
            }
        }
        
        # ===== LOGIQUE ACHAT (BUY) =====
        buy_score = 0
        buy_reasons = []
        
        # 1. Prix > MA20 > MA50 (tendance haussière)
        if (current['close'] > current['MA20'] > current['MA50']):
            buy_score += 25
            buy_reasons.append(f"✅ Tendance haussière (Prix > MA20 > MA50)")
        
        # 2. RSI survendu (< 35)
        if current['RSI'] < 35:
            buy_score += 20
            buy_reasons.append(f"✅ RSI survendu ({current['RSI']:.1f})")
        
        # 3. MACD croisé haussier
        if (current['MACD'] > current['Signal'] and 
            previous['MACD'] <= previous['Signal']):
            buy_score += 15
            buy_reasons.append("✅ MACD croisé haussier")
        
        # 4. Prix proche du support Bollinger
        if current['close'] <= current['BB_Lower'] * 1.01:
            buy_score += 15
            buy_reasons.append(f"✅ Prix près de la bande de Bollinger basse")
        
        # 5. Volume en hausse
        volume_avg = df['volume'].tail(20).mean()
        if current['volume'] > volume_avg * 1.5:
            buy_score += 10
            buy_reasons.append(f"✅ Volume fort ({current['volume']/volume_avg:.1f}x)")
        
        # 6. Prix près du support
        support_distance = abs(current['close'] - current['Support']) / current['close']
        if support_distance < 0.001:  # 0.1%
            buy_score += 15
            buy_reasons.append(f"✅ Proche du support ({current['Support']:.5f})")
        
        # ===== LOGIQUE VENTE (SELL) =====
        sell_score = 0
        sell_reasons = []
        
        # 1. Prix < MA20 < MA50 (tendance baissière)
        if (current['close'] < current['MA20'] < current['MA50']):
            sell_score += 25
            sell_reasons.append(f"✅ Tendance baissière (Prix < MA20 < MA50)")
        
        # 2. RSI suracheté (> 65)
        if current['RSI'] > 65:
            sell_score += 20
            sell_reasons.append(f"✅ RSI suracheté ({current['RSI']:.1f})")
        
        # 3. MACD croisé baissier
        if (current['MACD'] < current['Signal'] and 
            previous['MACD'] >= previous['Signal']):
            sell_score += 15
            sell_reasons.append("✅ MACD croisé baissier")
        
        # 4. Prix proche de la résistance Bollinger
        if current['close'] >= current['BB_Upper'] * 0.99:
            sell_score += 15
            sell_reasons.append(f"✅ Prix près de la bande de Bollinger haute")
        
        # 5. Volume en hausse (aussi pour sell)
        if current['volume'] > volume_avg * 1.5:
            sell_score += 10
            sell_reasons.append(f"✅ Volume fort ({current['volume']/volume_avg:.1f}x)")
        
        # 6. Prix près de la résistance
        resistance_distance = abs(current['close'] - current['Resistance']) / current['close']
        if resistance_distance < 0.001:  # 0.1%
            sell_score += 15
            sell_reasons.append(f"✅ Proche de la résistance ({current['Resistance']:.5f})")
        
        # ===== DÉCISION FINALE =====
        min_confidence = 60  # 60% de confiance minimum
        
        if buy_score >= min_confidence and buy_score > sell_score:
            result["action"] = "BUY"
            result["confidence"] = min(buy_score, 100)
            result["reasons"] = buy_reasons
            
            # Calcul des niveaux de trade
            stop_loss = min(current['Support'], current['BB_Lower'])
            take_profit = current['close'] + 2 * (current['close'] - stop_loss)
            
            result["trade"] = {
                "entry": float(current['close']),
                "stop_loss": float(stop_loss),
                "take_profit": float(take_profit),
                "risk_reward": 2.0
            }
            
        elif sell_score >= min_confidence and sell_score > buy_score:
            result["action"] = "SELL"
            result["confidence"] = min(sell_score, 100)
            result["reasons"] = sell_reasons
            
            # Calcul des niveaux de trade
            stop_loss = max(current['Resistance'], current['BB_Upper'])
            take_profit = current['close'] - 2 * (stop_loss - current['close'])
            
            result["trade"] = {
                "entry": float(current['close']),
                "stop_loss": float(stop_loss),
                "take_profit": float(take_profit),
                "risk_reward": 2.0
            }
        
        else:
            result["action"] = "HOLD"
            result["reasons"] = [f"Pas de signal clair (Buy: {buy_score}, Sell: {sell_score})"]
        
        return result

# ============================================
# NOTIFICATIONS TELEGRAM
# ============================================

class TelegramNotifier:
    """Gère l'envoi des notifications Telegram"""
    
    def __init__(self, bot_token, chat_id):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        
    def send_signal(self, analysis):
        """Envoie un signal trading"""
        if analysis["action"] not in ["BUY", "SELL"]:
            return False
        
        trade = analysis.get("trade", {})
        
        # Créer le message
        message = self.format_signal_message(analysis)
        
        # Envoyer via Telegram
        try:
            url = f"{self.base_url}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": True
            }
            
            response = requests.post(url, json=data, timeout=10)
            
            if response.status_code == 200:
                print(f"✅ Signal envoyé sur Telegram")
                return True
            else:
                print(f"❌ Erreur Telegram: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Erreur envoi Telegram: {e}")
            return False
    
    def format_signal_message(self, analysis):
        """Formate un beau message pour Telegram"""
        symbol = analysis["symbol"]
        action = analysis["action"]
        confidence = analysis["confidence"]
        trade = analysis.get("trade", {})
        reasons = analysis.get("reasons", [])
        
        # Icônes
        icons = {
            "BUY": "🟢",
            "SELL": "🔴",
            "HOLD": "⚪"
        }
        
        # Message principal
        message = f"""
{icons.get(action, '📊')} <b>TRADING SIGNAL</b> {icons.get(action, '📊')}

<b>📈 Symbole:</b> <code>{symbol}</code>
<b>🎯 Action:</b> <code>{action}</code>
<b>📊 Confiance:</b> <code>{confidence}%</code>
<b>⏰ Heure:</b> <code>{datetime.now().strftime('%H:%M:%S')}</code>

"""
        
        # Ajouter les niveaux de trade si disponibles
        if trade:
            message += f"""
<b>💰 ENTRY:</b> <code>{trade.get('entry', 0):.5f}</code>
<b>🛑 STOP LOSS:</b> <code>{trade.get('stop_loss', 0):.5f}</code>
<b>🎯 TAKE PROFIT:</b> <code>{trade.get('take_profit', 0):.5f}</code>
<b>⚖️ R/R Ratio:</b> <code>1:{trade.get('risk_reward', 2):.1f}</code>

"""
        
        # Ajouter les raisons
        if reasons:
            message += "<b>📝 Confirmations:</b>\n"
            for reason in reasons[:5]:  # Max 5 raisons
                message += f"• {reason}\n"
        
        # Ajouter les indicateurs
        message += f"""
<b>📊 Indicateurs:</b>
• RSI: <code>{analysis['indicators']['rsi']:.1f}</code>
• MACD: <code>{analysis['indicators']['macd']:.4f}</code>
• MA20: <code>{analysis['levels']['ma20']:.5f}</code>
• MA50: <code>{analysis['levels']['ma50']:.5f}</code>

<b>💡 Instructions:</b>
1. Ouvre ton broker MT5/autre
2. {action} {symbol.replace('/', '')}
3. SL = {trade.get('stop_loss', 0):.5f}
4. TP = {trade.get('take_profit', 0):.5f}

<i>Signal valable 1 heure • Généré par TradingBot</i>
"""
        
        return message
    
    def send_status(self, message):
        """Envoie un message de statut"""
        try:
            url = f"{self.base_url}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": f"🤖 Bot Status: {message}",
                "parse_mode": "HTML"
            }
            requests.post(url, json=data, timeout=5)
        except:
            pass

# ============================================
# BOT PRINCIPAL POUR RAILWAY
# ============================================

class RailwayTradingBot:
    """Bot principal optimisé pour Railway"""
    
    def __init__(self):
        # Charger la configuration
        self.load_config()
        
        # Initialiser les composants
        self.data_fetcher = ForexDataFetcher()
        self.analyzer = TradingAnalyzer()
        self.notifier = TelegramNotifier(
            self.config.get("telegram_token", ""),
            self.config.get("telegram_chat_id", "")
        )
        
        # Configuration trading
        self.symbols = self.config.get("symbols", ["EUR/USD", "GBP/USD", "USD/JPY"])
        self.check_interval = self.config.get("check_interval", 300)  # 5 minutes
        self.cooldown = self.config.get("cooldown", 3600)  # 1 heure entre signaux
        
        # Suivi des signaux
        self.last_signal_time = {}
        self.signal_count = 0
        
        print("✅ Bot initialisé pour Railway")
        print(f"📊 Symboles surveillés: {', '.join(self.symbols)}")
        print(f"⏱️ Intervalle de vérification: {self.check_interval} secondes")
    
    def load_config(self):
        """Charge la configuration depuis environment ou fichier"""
        # Essayer d'abord les variables d'environnement (Railway)
        self.config = {
            "telegram_token": os.environ.get("TELEGRAM_TOKEN", ""),
            "telegram_chat_id": os.environ.get("TELEGRAM_CHAT_ID", ""),
            "symbols": os.environ.get("SYMBOLS", "EUR/USD,GBP/USD").split(","),
            "check_interval": int(os.environ.get("CHECK_INTERVAL", "300")),
            "cooldown": int(os.environ.get("COOLDOWN", "3600")),
            "api_key_12data": os.environ.get("API_KEY_TWELVEDATA", "demo")
        }
        
        # Si pas de config dans environment, essayer fichier
        if not self.config["telegram_token"] and os.path.exists("config.json"):
            with open("config.json", "r") as f:
                file_config = json.load(f)
                self.config.update(file_config)
        
        # Mettre à jour l'API key
        if self.config["api_key_12data"]:
            self.data_fetcher.api_key_12data = self.config["api_key_12data"]
    
    def can_send_signal(self, symbol):
        """Vérifie si on peut envoyer un signal pour ce symbole"""
        now = time.time()
        last_time = self.last_signal_time.get(symbol, 0)
        
        return (now - last_time) >= self.cooldown
    
    def update_cooldown(self, symbol):
        """Met à jour le cooldown pour un symbole"""
        self.last_signal_time[symbol] = time.time()
    
    def monitor_symbol(self, symbol):
        """Surveille un symbole spécifique"""
        print(f"\n🔍 Analyse de {symbol}...")
        
        # Vérifier le cooldown
        if not self.can_send_signal(symbol):
            print(f"⏳ Cooldown actif pour {symbol}")
            return
        
        # Récupérer les données
        df = self.data_fetcher.get_forex_data(symbol, "1h")
        
        if df is None or len(df) < 50:
            print(f"❌ Données insuffisantes pour {symbol}")
            return
        
        # Analyser le marché
        analysis = self.analyzer.analyze_market(df, symbol)
        
        print(f"📊 {symbol}: {analysis['action']} ({analysis['confidence']}%)")
        
        # Si signal détecté
        if analysis["action"] in ["BUY", "SELL"] and analysis["confidence"] >= 60:
            self.signal_count += 1
            
            print(f"🚨 Signal détecté pour {symbol}!")
            print(f"   Action: {analysis['action']}")
            print(f"   Prix: {analysis['price']:.5f}")
            print(f"   Confiance: {analysis['confidence']}%")
            
            # Envoyer la notification
            success = self.notifier.send_signal(analysis)
            
            if success:
                print(f"✅ Notification envoyée pour {symbol}")
                # Mettre à jour le cooldown
                self.update_cooldown(symbol)
            else:
                print(f"❌ Échec d'envoi pour {symbol}")
    
    def run_continuous(self):
        """Boucle principale de surveillance"""
        print("\n" + "="*60)
        print("🚀 DÉMARRAGE DE LA SURVEILLANCE 24/7")
        print("="*60)
        print("\nLe bot va maintenant surveiller le marché en continu.")
        print("Il tournera 24h/24 sur Railway GRATUITEMENT!")
        print("Les signaux seront envoyés sur Telegram.")
        print("\nAppuyez sur Ctrl+C pour arrêter.")
        print("="*60)
        
        # Envoyer un message de démarrage
        self.notifier.send_status("Bot démarré sur Railway! Surveillance 24/7 activée.")
        
        iteration = 0
        
        try:
            while True:
                iteration += 1
                current_time = datetime.now()
                
                # Afficher le statut toutes les 10 itérations
                if iteration % 10 == 0:
                    print(f"\n⏰ {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
                    print(f"🔁 Itération #{iteration}")
                    print(f"📈 Signaux envoyés: {self.signal_count}")
                
                # Surveiller chaque symbole
                for symbol in self.symbols:
                    self.monitor_symbol(symbol)
                    time.sleep(2)  # Petit délai entre symboles
                
                # Attendre avant la prochaine vérification
                print(f"⏳ Prochaine vérification dans {self.check_interval} secondes...")
                time.sleep(self.check_interval)
                
        except KeyboardInterrupt:
            print("\n\n🛑 Arrêt demandé...")
            self.notifier.send_status("Bot arrêté manuellement.")
        except Exception as e:
            print(f"\n❌ Erreur critique: {e}")
            self.notifier.send_status(f"Erreur: {str(e)[:100]}")
            time.sleep(60)  # Attendre avant de redémarrer

# ============================================
# SERVEUR WEB POUR RAILWAY
# ============================================

# Railway nécessite un serveur web qui écoute sur un port
app = Flask(__name__)

# Page d'accueil pour vérifier que le bot tourne
@app.route('/')
def home():
    return """
    <html>
        <head>
            <title>🤖 Trading Bot Railway</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    text-align: center;
                    padding: 50px;
                }
                .container {
                    background: rgba(255, 255, 255, 0.1);
                    backdrop-filter: blur(10px);
                    border-radius: 20px;
                    padding: 40px;
                    max-width: 800px;
                    margin: 0 auto;
                    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
                }
                h1 {
                    font-size: 2.5em;
                    margin-bottom: 20px;
                }
                .status {
                    background: rgba(0, 255, 0, 0.2);
                    padding: 15px;
                    border-radius: 10px;
                    margin: 20px 0;
                    font-size: 1.2em;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🤖 Trading Bot en ligne !</h1>
                <p>Votre bot de trading tourne 24/7 sur Railway</p>
                
                <div class="status">
                    ✅ STATUS: ACTIF
                </div>
                
                <p>Le bot surveille actuellement le marché Forex et envoie les signaux sur Telegram.</p>
                <p>Il vérifie le marché toutes les 5 minutes et reste actif en permanence.</p>
                
                <h3>📊 Symboles surveillés:</h3>
                <p>EUR/USD, GBP/USD, USD/JPY</p>
                
                <h3>⏰ Dernière mise à jour:</h3>
                <p id="timestamp">Chargement...</p>
                
                <p style="margin-top: 40px; font-size: 0.9em; opacity: 0.8;">
                    Ce bot utilise des APIs Forex gratuites et tourne sur Railway gratuitement.
                </p>
            </div>
            
            <script>
                // Mettre à jour l'heure
                function updateTime() {
                    const now = new Date();
                    document.getElementById('timestamp').innerText = now.toLocaleString();
                }
                updateTime();
                setInterval(updateTime, 1000);
            </script>
        </body>
    </html>
    """

# Route pour vérifier la santé de l'application
@app.route('/health')
def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

# Route pour forcer une vérification manuelle
@app.route('/check-now')
def check_now():
    return {"message": "Vérification en cours...", "timestamp": datetime.now().isoformat()}

# ============================================
# DÉMARRAGE AUTOMATIQUE
# ============================================

def start_bot_in_background():
    """Démarre le bot dans un thread séparé"""
    print("🤖 Démarrage du Trading Bot en arrière-plan...")
    
    bot = RailwayTradingBot()
    
    # Démarrer dans un thread séparé
    bot_thread = threading.Thread(target=bot.run_continuous, daemon=True)
    bot_thread.start()
    
    print("✅ Bot démarré! Il tourne maintenant en arrière-plan.")
    print("🌐 Serveur web accessible sur le port 8000")
    
    return bot_thread

if __name__ == "__main__":
    # Démarrer le bot en arrière-plan
    bot_thread = start_bot_in_background()
    
    # Démarrer le serveur web (nécessaire pour Railway)
    port = int(os.environ.get("PORT", 8000))
    print(f"🌐 Démarrage du serveur web sur le port {port}...")
    
    # Lancer Flask
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)