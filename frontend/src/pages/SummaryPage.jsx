import { useEffect, useState } from "react";
import api, { errMsg } from "../api";

export default function SummaryPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/summary").then(({ data }) => setData(data)).catch((err) => setError(errMsg(err)));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="muted">Loading...</p>;

  return (
    <>
      <header className="page-head">
        <h2>My streaks</h2>
      </header>

      <div className="stat-row">
        <div className="card stat stat-hero">
          <span className="stat-num">{data.master_streak}</span>
          <span className="stat-label">Master streak — all good, every question</span>
        </div>
        <div className="card stat">
          <span className="stat-num">{data.participation_streak}</span>
          <span className="stat-label">Days in a row you checked in</span>
        </div>
        <div className="card stat">
          <span className="stat-num">{data.total_master_days}</span>
          <span className="stat-label">Perfect days, all time</span>
        </div>
      </div>

      <h3>Per-question streaks</h3>
      <div className="stat-row">
        {data.question_streaks.map((q) => (
          <div key={q.question_id} className="card stat">
            <span className="stat-num">{q.streak}</span>
            <span className="stat-label">{q.text}</span>
            <span className="stat-sub">
              Goal: answer {q.good_answer ? "Yes" : "No"} daily
            </span>
          </div>
        ))}
      </div>

      <h3>Last 30 days</h3>
      <div className="dots card">
        {data.history.map((d) => (
          <span
            key={d.date}
            className={`dot dot-${d.status}`}
            title={`${d.date} — ${
              d.status === "good" ? "perfect day" : d.status === "partial" ? "checked in, not perfect" : "missed"
            }`}
          />
        ))}
        <div className="dots-legend muted">
          <span className="dot dot-good" /> perfect
          <span className="dot dot-partial" /> checked in
          <span className="dot dot-missed" /> missed
        </div>
      </div>
    </>
  );
}
