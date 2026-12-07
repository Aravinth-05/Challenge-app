import { useEffect, useState } from "react";
import api, { errMsg } from "../api";

export default function LeaderboardPage() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/leaderboard").then(({ data }) => setRows(data)).catch((err) => setError(errMsg(err)));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!rows) return <p className="muted">Loading...</p>;

  return (
    <>
      <header className="page-head">
        <h2>Leaderboard</h2>
        <p className="muted">Ranked by master streak — ties broken by total perfect days</p>
      </header>

      <div className="board">
        {rows.map((r) => (
          <div key={r.user_id} className={`card board-row ${r.is_me ? "board-me" : ""}`}>
            <span className={`rank rank-${r.rank <= 3 ? r.rank : "n"}`}>{r.rank}</span>
            <div className="board-main">
              <span className="board-name">{r.name}{r.is_me ? " (you)" : ""}</span>
              <div className="board-chips">
                {r.question_streaks.map((q) => (
                  <span key={q.question_id} className="chip" title={q.text}>
                    {shortName(q.text)} <b>{q.streak}</b>
                  </span>
                ))}
              </div>
            </div>
            <div className="board-streak">
              <span className="stat-num">{r.master_streak}</span>
              <span className="stat-sub">master streak · {r.total_master_days} perfect days</span>
            </div>
          </div>
        ))}
        {rows.length === 0 && <p className="muted">No members yet.</p>}
      </div>
    </>
  );
}

function shortName(text) {
  // "Did I go to gym?" -> "gym"
  const stripped = text.replace(/^did i |^do i |[\?.]$/gi, "").trim();
  const words = stripped.split(/\s+/);
  return words.length > 1 ? words[words.length - 1] : stripped;
}
