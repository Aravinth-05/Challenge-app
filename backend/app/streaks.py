"""Pure streak computation — no DB or framework imports, fully unit-testable.

Streak definitions (day boundary is IST midnight):

- Question streak: consecutive days, ending today (or yesterday if today's
  poll is still pending), where the question was active, answered, and the
  answer was the good one. A bad answer, a missed day, or a day the question
  was active but unanswered breaks the streak. Days when the question was not
  active are simply skipped (do not break).
- Master streak: consecutive days where the user completed the day's poll
  (every question active that day) and every answer was the good one.
- Participation streak: consecutive days the user submitted any answers.
- Today never breaks a streak while the day is still open — if the user
  hasn't submitted yet today, the streak simply ends at yesterday.
"""

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class StreakInput:
    answers_by_day: dict  # {date: {question_id: answer_bool}}
    question_metas: list  # [QuestionMeta-like objects with id/good_answer/active_on]
    today: date


def _master_day(answers_by_day, metas, d: date) -> bool:
    """Day counts as a master day: all questions active that day answered good."""
    active = [q for q in metas if q.active_on(d)]
    if not active:
        return False
    day_ans = answers_by_day.get(d, {})
    return all(day_ans.get(q.id) == q.good_answer for q in active)


def _fully_answered(answers_by_day, metas, d: date) -> bool:
    active = [q for q in metas if q.active_on(d)]
    if not active:
        return False
    day_ans = answers_by_day.get(d, {})
    return all(q.id in day_ans for q in active)


def compute_streaks(answers_by_day: dict, metas: list, today: date) -> dict:
    answered_dates = sorted(answers_by_day.keys())
    first_answer = answered_dates[0] if answered_dates else None

    # ---- per-question streaks ----
    question_streaks = {}
    for q in metas:
        streak = 0
        if first_answer is not None:
            floor = max(q.created_on if hasattr(q, "created_on") else q.active_since, first_answer)
            d = today
            while d >= floor:
                if q.active_on(d):
                    ans = answers_by_day.get(d, {}).get(q.id)
                    if ans is None:
                        if d == today:
                            d -= timedelta(days=1)
                            continue  # today still open — skip without breaking
                        break  # missed a day the question was active
                    if ans == q.good_answer:
                        streak += 1
                    else:
                        break  # bad answer breaks it
                d -= timedelta(days=1)
        question_streaks[q.id] = streak

    # ---- master streak ----
    master = 0
    if metas and first_answer is not None:
        floor = min(
            min((q.created_on if hasattr(q, "created_on") else q.active_since) for q in metas),
            first_answer,
        )
        d = today
        while d >= floor:
            if _fully_answered(answers_by_day, metas, d):
                if _master_day(answers_by_day, metas, d):
                    master += 1
                else:
                    break
            else:
                if d == today:
                    d -= timedelta(days=1)
                    continue  # today's poll not finished yet — don't break
                break
            d -= timedelta(days=1)

    # ---- participation streak ----
    participation = 0
    if first_answer is not None:
        d = today
        while d >= first_answer:
            if answers_by_day.get(d):
                participation += 1
            elif d == today:
                d -= timedelta(days=1)
                continue  # today still open
            else:
                break
            d -= timedelta(days=1)

    # ---- lifetime all-good days (leaderboard tie-breaker) ----
    total_master_days = 0
    if metas and first_answer is not None:
        floor = min(
            min((q.created_on if hasattr(q, "created_on") else q.active_since) for q in metas),
            first_answer,
        )
        d = floor
        while d <= today:
            if _master_day(answers_by_day, metas, d):
                total_master_days += 1
            d += timedelta(days=1)

    # ---- last 30 days history ----
    history = []
    d = today - timedelta(days=29)
    while d <= today:
        day_ans = answers_by_day.get(d, {})
        if not day_ans:
            status = "missed"
        elif _master_day(answers_by_day, metas, d):
            status = "good"
        else:
            status = "partial"
        history.append({"date": d.isoformat(), "status": status})
        d += timedelta(days=1)

    return {
        "master_streak": master,
        "participation_streak": participation,
        "total_master_days": total_master_days,
        "question_streaks": question_streaks,
        "history": history,
    }
