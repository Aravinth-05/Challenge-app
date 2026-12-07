"""Unit tests for the pure streak engine."""

from dataclasses import dataclass
from datetime import date, timedelta

from app.streaks import compute_streaks

TODAY = date(2026, 12, 7)
YDAY = TODAY - timedelta(days=1)


@dataclass(frozen=True)
class Q:
    id: int
    good_answer: bool
    created_on: date
    disabled_on: date | None = None

    def active_on(self, d):
        if d < self.created_on:
            return False
        if self.disabled_on is not None and d >= self.disabled_on:
            return False
        return True


def qs():
    # The three default questions, all created 10 days ago
    start = TODAY - timedelta(days=10)
    return [
        Q(1, False, start),  # Did I smoke? good = No
        Q(2, True, start),   # Did I go to gym? good = Yes
        Q(3, True, start),   # Did I track calories? good = Yes
    ]


def answers(days):
    """days: {days_ago: {qid: answer}}"""
    return {(TODAY - timedelta(days=ago)): v for ago, v in days.items()}


def all_good(ago):
    return {1: False, 2: True, 3: True}


def test_no_answers_zero_streaks():
    r = compute_streaks({}, qs(), TODAY)
    assert r["master_streak"] == 0
    assert r["participation_streak"] == 0
    assert all(s == 0 for s in r["question_streaks"].values())
    assert r["total_master_days"] == 0


def test_today_pending_does_not_break_streak():
    # 3 all-good days ending yesterday, today not yet answered
    a = answers({1: all_good(1), 2: all_good(2), 3: all_good(3)})
    r = compute_streaks(a, qs(), TODAY)
    assert r["master_streak"] == 3
    assert r["participation_streak"] == 3
    assert r["question_streaks"] == {1: 3, 2: 3, 3: 3}


def test_today_good_extends_streak():
    a = answers({0: all_good(0), 1: all_good(1), 2: all_good(2)})
    r = compute_streaks(a, qs(), TODAY)
    assert r["master_streak"] == 3
    assert r["question_streaks"] == {1: 3, 2: 3, 3: 3}


def test_today_bad_answer_breaks_immediately():
    a = answers({0: {1: False, 2: False, 3: True}, 1: all_good(1), 2: all_good(2)})
    r = compute_streaks(a, qs(), TODAY)
    assert r["master_streak"] == 0  # gym answered bad today
    # smoke + calories good today and the two days before; gym broke today
    assert r["question_streaks"] == {1: 3, 2: 0, 3: 3}


def test_missed_day_breaks_streak():
    # good on days 0 and 2, missed day 1 entirely
    a = answers({0: all_good(0), 2: all_good(2)})
    r = compute_streaks(a, qs(), TODAY)
    assert r["master_streak"] == 1
    assert r["participation_streak"] == 1
    assert r["question_streaks"] == {1: 1, 2: 1, 3: 1}


def test_partial_submission_today_no_master_but_keeps_yesterday():
    # yesterday and day-2 all-good, today only q1+q2 answered (both good)
    a = answers({0: {1: False, 2: True}, 1: all_good(1), 2: all_good(2)})
    r = compute_streaks(a, qs(), TODAY)
    assert r["master_streak"] == 2  # today incomplete -> master streak ends at yesterday
    assert r["participation_streak"] == 3  # did submit something today
    # q1/q2 include today; q3 unanswered today -> skipped, streak ends yesterday
    assert r["question_streaks"] == {1: 3, 2: 3, 3: 2}


def test_per_question_independent_streaks():
    # smoke good 4 days, gym good only the last 2 of those days, calories good 4 days
    a = {}
    for ago in range(1, 5):
        a.update(answers({ago: {1: False, 2: True if ago <= 2 else False, 3: True}}))
    r = compute_streaks(a, qs(), TODAY)  # today unanswered
    # q1/q3: good days 1-4; q2: good days 1-2, bad day 3 breaks it
    assert r["question_streaks"] == {1: 4, 2: 2, 3: 4}
    assert r["master_streak"] == 2  # days 1-2 were all-good; gym broke it on day 3


def test_total_master_days_counts_all_history():
    a = {}
    # all-good on days 1,2,5,6; bad on 3,4
    for ago in [1, 2, 5, 6]:
        a.update(answers({ago: all_good(ago)}))
    for ago in [3, 4]:
        a.update(answers({ago: {1: False, 2: False, 3: True}}))
    r = compute_streaks(a, qs(), TODAY)
    assert r["total_master_days"] == 4
    assert r["master_streak"] == 2  # days 1-2 (today pending)


def test_inactive_days_do_not_break_question_streak():
    # q2 disabled since yesterday. It was answered good 2 and 4 days ago,
    # with day 3 unanswered -> q2 streak: day 2 good, day 3 (active, unanswered) breaks.
    metas = qs()
    metas[1] = Q(2, True, metas[1].created_on, disabled_on=YDAY)
    a = answers({0: {1: False, 3: True}, 2: {1: False, 2: True, 3: True}, 4: {1: False, 2: True, 3: True}})
    r = compute_streaks(a, metas, TODAY)
    assert r["question_streaks"][2] == 1
    # today only q1+q3 active, both answered good -> master day
    assert r["master_streak"] == 1


def test_master_day_ignores_inactive_questions():
    # q2 disabled since yesterday; today user answered q1+q3 all good -> master day
    metas = qs()
    metas[1] = Q(2, True, metas[1].created_on, disabled_on=YDAY)
    a = answers({0: {1: False, 3: True}})
    r = compute_streaks(a, metas, TODAY)
    assert r["master_streak"] == 1
    assert r["history"][-1]["status"] == "good"  # history is ordered oldest -> today last


def test_history_statuses():
    metas = qs()
    a = answers({0: all_good(0), 1: {1: True}, 3: all_good(3)})
    r = compute_streaks(a, metas, TODAY)
    statuses = {h["date"]: h["status"] for h in r["history"]}
    assert statuses[TODAY.isoformat()] == "good"
    assert statuses[YDAY.isoformat()] == "partial"  # answered but not all good
    d2 = (TODAY - timedelta(days=2)).isoformat()
    assert statuses[d2] == "missed"
    assert len(r["history"]) == 30
