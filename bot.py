import requests
from datetime import datetime
import schedule
import time
import os
import json

# YOUR CREDENTIALS

TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '8240626542:AAEZpFZ3GQxL6_giB2pqi2PMltVPwQk1_gs')
TELEGRAM_CHANNEL_ID = os.environ.get('TELEGRAM_CHANNEL_ID', '@ultrasatiptvchannel')
FOOTBALL_DATA_TOKEN = os.environ.get('FOOTBALL_DATA_TOKEN', 'f74eb21ae4694fc8aceb2e46782cb263')

# Top 5 European leagues (FREE on Football-Data.org)
COMPETITIONS = {
    'PL': {"name": "Premier League", "flag": "🏴󠁧󠁢󠁥󠁮󠁧󠁿"},
    'PD': {"name": "La Liga", "flag": "🇪🇸"},
    'SA': {"name": "Serie A", "flag": "🇮🇹"},
    'BL1': {"name": "Bundesliga", "flag": "🇩🇪"},
    'FL1': {"name": "Ligue 1", "flag": "🇫🇷"},
    'CL': {"name": "Champions League", "flag": "🏆"},
}

# Store previous match states
previous_matches = {}

def get_today_matches():
    """Fetch today's matches from Football-Data.org"""
    headers = {
        'X-Auth-Token': FOOTBALL_DATA_TOKEN
    }
    
    today = datetime.now().strftime('%Y-%m-%d')
    matches_by_competition = {}
    
    for comp_code, comp_info in COMPETITIONS.items():
        url = f"https://api.football-data.org/v4/competitions/{comp_code}/matches"
        
        params = {
            'dateFrom': today,
            'dateTo': today
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                matches = data.get('matches', [])
                
                if len(matches) > 0:
                    matches_by_competition[comp_code] = {
                        'info': comp_info,
                        'matches': matches
                    }
                    
            elif response.status_code == 429:
                print(f"  ⚠️ Rate limit, waiting...")
                time.sleep(60)
                
        except Exception as e:
            print(f"  ❌ Error for {comp_info['name']}: {e}")
    
    return matches_by_competition

def format_daily_schedule(matches_data):
    """Format daily match schedule"""
    if not matches_data:
        return "⚽ No matches scheduled today for the tracked competitions."
    
    date_str = datetime.now().strftime('%A, %B %d, %Y')
    message = f"⚽️ <b>TODAY'S FIXTURES - {date_str.upper()}</b> ⚽️\n\n"
    
    total_matches = 0
    
    for comp_code, data in matches_data.items():
        comp_info = data['info']
        matches = data['matches']
        total_matches += len(matches)
        
        message += f"{comp_info['flag']} <b>{comp_info['name']}</b>\n"
        message += "━━━━━━━━━━━━━━━━━\n"
        
        for match in matches:
            home = match['homeTeam']['name']
            away = match['awayTeam']['name']
            
            utc_date = match['utcDate']
            match_time = datetime.fromisoformat(utc_date.replace('Z', '+00:00'))
            time_str = match_time.strftime('%H:%M UTC')
            
            message += f"🕐 {time_str} - {home} vs {away}\n"
        
        message += "\n"
    
    message += f"📊 <b>Total: {total_matches} matches</b>\n\n"
    message += "🔔 Results will be posted after each match!\n"
    message += "#Football #Soccer #Fixtures"
    
    return message

def format_match_result(match, comp_info):
    """Format a single match result"""
    home = match['homeTeam']['name']
    away = match['awayTeam']['name']
    home_score = match['score']['fullTime']['home']
    away_score = match['score']['fullTime']['away']
    
    message = f"🏁 <b>FULL TIME</b>\n\n"
    message += f"{comp_info['flag']} <b>{comp_info['name']}</b>\n"
    message += "━━━━━━━━━━━━━━━━━\n\n"
    
    if home_score > away_score:
        message += f"🏆 <b>{home}</b> {home_score} - {away_score} {away}\n\n"
    elif away_score > home_score:
        message += f"{home} {home_score} - {away_score} <b>{away}</b> 🏆\n\n"
    else:
        message += f"{home} {home_score} - {away_score} {away} 🤝\n\n"
    
    message += f"✅ Final Score\n"
    message += "#FullTime #Result"
    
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
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        result = response.json()
        
        if result.get('ok'):
            return True
        else:
            print(f"❌ Telegram error: {result}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def post_daily_matches():
    """Post daily match schedule at 8:00 UTC"""
    global previous_matches
    
    print("\n" + "="*60)
    print(f"📅 Posting daily schedule - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    matches = get_today_matches()
    message = format_daily_schedule(matches)
    
    if send_telegram_message(message):
        print("✅ Daily schedule posted!")
        
        # Initialize match tracking
        previous_matches = {}
        for comp_code, data in matches.items():
            for match in data['matches']:
                match_id = match['id']
                previous_matches[match_id] = match['status']
    
    print("="*60 + "\n")

def check_finished_matches():
    """Check for newly finished matches and post results"""
    global previous_matches
    
    print(f"⏰ Checking matches - {datetime.now().strftime('%H:%M:%S')}", end="")
    
    matches = get_today_matches()
    newly_finished = []
    
    for comp_code, data in matches.items():
        comp_info = data['info']
        for match in data['matches']:
            match_id = match['id']
            current_status = match['status']
            
            # Check if match just finished
            if match_id in previous_matches:
                old_status = previous_matches[match_id]
                
                if old_status != 'FINISHED' and current_status == 'FINISHED':
                    newly_finished.append({
                        'match': match,
                        'comp_info': comp_info
                    })
                    print(f"\n🏁 Match finished: {match['homeTeam']['name']} vs {match['awayTeam']['name']}")
            
            # Update status
            previous_matches[match_id] = current_status
    
    if not newly_finished:
        print(" - No new results")
    
    # Post each finished match
    for item in newly_finished:
        message = format_match_result(item['match'], item['comp_info'])
        if send_telegram_message(message):
            print(f"✅ Result posted!")
        time.sleep(2)  # Small delay between posts

# Automatic scheduling
if __name__ == "__main__":
    print("="*60)
    print("🤖 GoalStream Bot Started!")
    print("="*60)
    print(f"📢 Channel: {TELEGRAM_CHANNEL_ID}")
    print(f"🌐 API: Football-Data.org (FREE)")
    print(f"⏰ Schedule:")
    print("   - 08:00 UTC: Daily fixtures")
    print("   - Every 15 min: Check for finished matches")
    print("="*60 + "\n")
    
    # Daily schedule at 8:00 AM UTC
    schedule.every().day.at("08:00").do(post_daily_matches)
    
    # Check for finished matches every 15 minutes
    schedule.every(15).minutes.do(check_finished_matches)
    
    # Optional: Run daily schedule now for testing
    print("🚀 Running initial post...\n")
    post_daily_matches()
    
    print("\n⏳ Bot is now running 24/7...")
    print("   Checking for results every 15 minutes")
    print("   Press Ctrl+C to stop\n")
    
    # Main loop
    try:
        while True:
            schedule.run_pending()
            time.sleep(30)
    except KeyboardInterrupt:
        print("\n\n" + "="*60)
        print("🛑 Bot stopped by user")
        print("="*60)