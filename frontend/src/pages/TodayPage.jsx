import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errMsg } from "../api";

export default function TodayPage() {
  const [data, setData] = useState(null); // {date, questions, answers, submitted}
  const [picks, setPicks] = useState({}); // questionId -> bool
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .get("/poll/today")
      .then(({ data }) => {
        setData(data);
        const initial = {};
        for (const [k, v] of Object.entries(data.answers || {})) {
          initial[Number(k)] = v;
        }
        setPicks(initial);
      })
      .catch((err) => setError(errMsg(err)));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="muted">Loading...</p>;

  const allAnswered =
    data.questions.length > 0 &&
    data.questions.every((q) => typeof picks[q.id] === "boolean");

  async function save() {
    setBusy(true);
    setError("");
    try {
      await api.post("/poll/submit", {
        answers: data.questions
          .filter((q) => typeof picks[q.id] === "boolean")
          .map((q) => ({ question_id: q.id, answer: picks[q.id] })),
      });
      setSaved(true);
      setData({ ...data, submitted: true, answers: { ...picks } });
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <header className="page-head">
        <h2>Today's check-in</h2>
        <p className="muted">{prettyDate(data.date)} — answers lock at midnight</p>
      </header>

      {data.submitted && (
        <div className="banner banner-ok">
          Done for today. You can change your answers until midnight.
        </div>
      )}
      {saved && <div className="banner banner-ok">Saved — streak safe for today.</div>}

      <div className="poll-list">
        {data.questions.map((q) => (
          <div key={q.id} className="card poll-card">
            <p className="poll-q">{q.text}</p>
            <div className="poll-choices">
              <button
                className={`choice ${picks[q.id] === true ? "choice-yes choice-picked" : "choice-yes"}`}
                onClick={() => setPicks({ ...picks, [q.id]: true })}
              >
                Yes
              </button>
              <button
                className={`choice ${picks[q.id] === false ? "choice-no choice-picked" : "choice-no"}`}
                onClick={() => setPicks({ ...picks, [q.id]: false })}
              >
                No
              </button>
            </div>
          </div>
        ))}
        {data.questions.length === 0 && (
          <p className="muted">No active questions right now. The owner needs to add some.</p>
        )}
      </div>

      {error && <p className="error">{error}</p>}

      <div className="actions">
        <button
          className="btn btn-primary btn-big"
          disabled={!allAnswered || busy}
          onClick={save}
        >
          {busy ? "Saving..." : data.submitted ? "Update answers" : "Submit check-in"}
        </button>
        <Link className="btn btn-ghost" to="/leaderboard">See leaderboard</Link>
      </div>
    </>
  );
}

function prettyDate(iso) {
  return new Date(iso + "T12:00:00").toLocaleDateString(undefined, {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}
