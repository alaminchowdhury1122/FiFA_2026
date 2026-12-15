import subprocess, requests, os
from datetime import datetime, timedelta
import pytz

YOUR_TIMEZONE = "Asia/Dhaka"
REMINDER_BEFORE_MINUTES = 30
YOUR_TEAMS = []
WORLDCUP_URL = "https://www.thestatsapi.com/world-cup/data/fixtures.json"
SCRIPT_PATH = os.path.expanduser("~/scripts/match_reminder.sh")
LOCAL_TZ = pytz.timezone(YOUR_TIMEZONE)


def fetch_all_matches():
    print("🌍 World Cup schedule downloading ...")
    r = requests.get(WORLDCUP_URL, timeout=10)
    data = r.json()
    matches = [] 
    for m in data.get("fixtures", []):
        try:
            team1 = m["homeTeam"]
            team2 = m["awayTeam"]
            utc_time = datetime.fromisoformat(m["kickoffUtc"].replace("Z", "+00:00"))
            local_time = utc_time.astimezone(LOCAL_TZ)
            score_data = m.get("score", {})
            ft = score_data.get("ft", [])
            score_str = f"{ft[0]} - {ft[1]}" if len(ft) == 2 else None
            matches.append({
                "name": f"{team1} vs {team2}",
                "local_time": local_time,
                "competition": "FIFA World Cup 2026",
                "stage": m.get("stage", "group-stage"),
                "group": m.get("group", ""),
                "score": score_str,
            })
        except Exception:
            continue
    print(f"✓ {len(matches)} টা match পেয়েছি")
    return matches


def show_schedule(matches):
    now = datetime.now(LOCAL_TZ)
    today = now.date()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)

    yesterday_matches = [m for m in matches if m["local_time"].date() == yesterday]
    today_matches     = [m for m in matches if m["local_time"].date() == today]
    tomorrow_matches  = [m for m in matches if m["local_time"].date() == tomorrow]

    print("\n" + "="*50)
    print(f"📊 yesterday results  ({yesterday.strftime('%d %b %Y')})")
    print("="*50)
    if yesterday_matches:
        for m in yesterday_matches:
            t = m["local_time"].strftime("%I:%M %p")
            if m["score"]:
                print(f"  ✅  {m['name']}")
                print(f"      ⚽ Score: {m['score']}  |  ⏰ {t}")
            else:
                print(f"  ❓  {m['name']}  ⏰ {t}  (score আসেনি)")
    else:
        print(" There was no match yesterday")

    print("\n" + "="*50)
    print(f"📅 Today matches  ({today.strftime('%d %b %Y')})")
    print("="*50)
    if today_matches:
        for m in today_matches:
            t = m["local_time"].strftime("%I:%M %p")
            if m["local_time"] < now:
                score_part = f"  ⚽ {m['score']}" if m["score"] else ""
                status = f"🔴 End/LIVE{score_part}"
            else:
                mins_left = int((m["local_time"] - now).total_seconds() / 60)
                hrs = mins_left // 60
                mins = mins_left % 60
                status = f"⏳ {hrs}h {mins}m বাকি" if hrs > 0 else f"⏳ {mins}m বাকি"
            grp = f"Group {m['group']}" if m["group"] else m["stage"]
            print(f"  🏆  {m['name']}")
            print(f"      ⏰ {t}  |  {status}  [{grp}]")
    else:
        print(" There's no match today")

    print("\n" + "="*50)
    print(f"📅 Tomorrow matches  ({tomorrow.strftime('%d %b %Y')})")
    print("="*50)
    if tomorrow_matches:
        for m in tomorrow_matches:
            t = m["local_time"].strftime("%I:%M %p")
            grp = f"Group {m['group']}" if m["group"] else m["stage"]
            print(f"  🏆  {m['name']}")
            print(f"      ⏰ {t}  |  [{grp}]")
    else:
        print(" There's no match tomorrow")
    print()


def ensure_notify_script():
    os.makedirs(os.path.dirname(SCRIPT_PATH), exist_ok=True)
    script = (
        '#!/bin/bash\n'
        'export DISPLAY=:0\n'
        'export XAUTHORITY=$HOME/.Xauthority\n'
        'notify-send "$3" "⏰ $1\nকিক অফ: $2" --urgency=critical --expire-time=15000\n'
    )
    with open(SCRIPT_PATH, "w") as f:
        f.write(script)
    os.chmod(SCRIPT_PATH, 0o755)
    print("✓ Notification script ready")


def write_crontab(matches):
    now = datetime.now(LOCAL_TZ)
    future = [m for m in matches if m["local_time"] > now + timedelta(minutes=35)]

    result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    existing = result.stdout if result.returncode == 0 else ""
    clean = [l for l in existing.splitlines() if "match_reminder.sh" not in l]
    new_entries = []

    for m in future:
        name = m["name"].replace('"', '')
        kickoff_hm  = m["local_time"].strftime("%I:%M %p")
        kickoff_str = m["local_time"].strftime("%d %b %I:%M %p")


        rt = m["local_time"] - timedelta(minutes=REMINDER_BEFORE_MINUTES)
        new_entries.append(
            f'{rt.minute} {rt.hour} {rt.day} {rt.month} * '
            f'DISPLAY=:0 XAUTHORITY=$HOME/.Xauthority '
            f'{SCRIPT_PATH} "{name}" "{kickoff_hm}" "⚽ Match শুরু হচ্ছে!"'
        )

        day_before = m["local_time"].date() - timedelta(days=1)
        new_entries.append(
            f'0 21 {day_before.day} {day_before.month} * '
            f'DISPLAY=:0 XAUTHORITY=$HOME/.Xauthority '
            f'{SCRIPT_PATH} "কাল: {name}" "{kickoff_str}" "🗓️ আগামীকালের Match"'
        )

    all_lines = clean + ["# === Match Reminders (auto) ==="] + new_entries
    subprocess.run(["crontab", "-"], input="\n".join(all_lines) + "\n", text=True)
    print(f"✅ {len(future)} টা match এর reminder set!")
    print(f"   (প্রতিটায় ২টা করে: ৩০ মিনিট আগে + ১ দিন আগে রাত ৯টায়)")


if __name__ == "__main__":
    print("="*50)
    print("🏟️   FIFA World Cup 2026 — Match Reminder")
    print("="*50)
    ensure_notify_script()
    matches = fetch_all_matches()
    show_schedule(matches)
    write_crontab(matches)
