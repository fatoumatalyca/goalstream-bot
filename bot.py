import requests
from datetime import datetime
import schedule
import time

# VOS INFORMATIONS - METTEZ VOS VRAIES VALEURS ICI
TELEGRAM_BOT_TOKEN = "8240626542:AAEZpFZ3GQxL6_giB2pqi2PMltVPwQk1_gs"
TELEGRAM_CHANNEL_ID = "@goalstreamchannel"
FOOTBALL_API_KEY = "bee6629178849f7f7218647890791474"

# Top 5 European leagues + major international competitions
LEAGUES = {
    39: {"name": "Premier League", "flag": "🏴󠁧󠁢󠁥󠁮󠁧󠁿"},
    140: {"name": "La Liga", "flag": "🇪🇸"},
    135: {"name": "Serie A", "flag": "🇮🇹"},
    78: {"name": "Bundesliga", "flag": "🇩🇪"},
    61: {"name": "Ligue 1", "flag": "🇫🇷"},
    2: {"name": "UEFA Champions League", "flag": "🏆"},
    3: {"name": "UEFA Europa League", "flag": "🏆"},
}

def get_today_matches():
    """Fetch today's matches from API-Football"""
    url = "https://v3.football.api-sports.io/fixtures"
    headers = {
        'x-rapidapi-key': FOOTBALL_API_KEY,
        'x-rapidapi-host': 'v3.football.api-sports.io'
    }
    
    today = "2025-11-01"  # Test avec samedi 1er novembre
    matches_by_league = {}
    
    print(f"🔍 Fetching matches for {today}...")
    
    for league_id, league_info in LEAGUES.items():
        params = {
            'league': league_id,
            'date': today,
            'season': datetime.now().year,
            'timezone': 'UTC'
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('results', 0) > 0:
                    matches_by_league[league_id] = {
                        'info': league_info,
                        'matches': data['response']
                    }
                    print(f"  ✅ {league_info['name']}: {len(data['response'])} matches")
                else:
                    print(f"  ⚪ {league_info['name']}: No matches")
            else:
                print(f"  ❌ {league_info['name']}: API error {response.status_code}")
                
        except Exception as e:
            print(f"  ❌ {league_info['name']}: Error - {e}")
    
    return matches_by_league

def format_matches_message(matches_data):
    """Format matches into a Telegram message"""
    if not matches_data:
        return "⚽ No matches scheduled today for the tracked competitions."
    
    date_str = datetime.now().strftime('%A, %B %d, %Y')
    message = f"⚽️ <b>TODAY'S MATCHES - {date_str.upper()}</b> ⚽️\n\n"
    
    total_matches = 0
    
    for league_id, data in sorted(matches_data.items()):
        league_info = data['info']
        matches = data['matches']
        total_matches += len(matches)
        
        message += f"{league_info['flag']} <b>{league_info['name']}</b>\n"
        message += "━━━━━━━━━━━━━━━━━\n"
        
        for match in matches:
            home = match['teams']['home']['name']
            away = match['teams']['away']['name']
            match_time = datetime.fromisoformat(match['fixture']['date'].replace('Z', '+00:00'))
            time_str = match_time.strftime('%H:%M UTC')
            
            status = match['fixture']['status']['short']
            
            if status == 'NS':  # Not Started
                message += f"🕐 {time_str} - {home} vs {away}\n"
            elif status in ['1H', '2H', 'HT', 'LIVE']:  # Live
                home_score = match['goals']['home'] or 0
                away_score = match['goals']['away'] or 0
                message += f"🔴 LIVE - {home} {home_score}-{away_score} {away}\n"
            elif status == 'FT':  # Finished
                home_score = match['goals']['home']
                away_score = match['goals']['away']
                message += f"✅ FT - {home} {home_score}-{away_score} {away}\n"
        
        message += "\n"
    
    message += f"📊 <b>Total: {total_matches} matches</b>\n\n"
    message += "🔔 Follow for live updates!\n"
    message += "#Football #Soccer #MatchDay"
    
    return message

def send_telegram_message(text):
    """Send message to Telegram channel"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    
    payload = {
        'chat_id': TELEGRAM_CHANNEL_ID,
        'text': text,
        'parse_mode': 'HTML',
        'disable_web_page_preview': True
    }
    
    response = requests.post(url, json=payload, timeout=10)
    result = response.json()
    
    if result.get('ok'):
        print("✅ Message posted to channel successfully!")
        return True
    else:
        print(f"❌ Error posting message: {result}")
        return False

def post_daily_matches():
    """Main function to post daily matches"""
    print("\n" + "="*50)
    print(f"🤖 Running at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*50)
    
    matches = get_today_matches()
    message = format_matches_message(matches)
    send_telegram_message(message)
    
    print("="*50 + "\n")

# For testing: run immediately
if __name__ == "__main__":
    print("🤖 GoalStream Bot - Testing Mode")
    print(f"📢 Channel: {TELEGRAM_CHANNEL_ID}\n")
    post_daily_matches()
    print("\n✅ Test complete! Check your Telegram channel.")