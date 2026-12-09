from datetime import date, timedelta


def update_streak(user, today=None):
    """Qualifying activity: an accepted solution or a completed lesson. Once per day."""
    today = today or date.today()
    if user.last_active_date == today:
        return
    user.current_streak = user.current_streak + 1 if user.last_active_date == today - timedelta(days=1) else 1
    user.longest_streak = max(user.longest_streak, user.current_streak)
    user.last_active_date = today
