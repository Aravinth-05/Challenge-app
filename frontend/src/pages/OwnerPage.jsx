import { useEffect, useState } from "react";
import api, { errMsg } from "../api";

export default function OwnerPage() {
  const [questions, setQuestions] = useState(null);
  const [members, setMembers] = useState([]);
  const [spots, setSpots] = useState(null);
  const [newText, setNewText] = useState("");
  const [newGood, setNewGood] = useState(true);
  const [cap, setCap] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadAll() {
    const [q, s, m] = await Promise.all([
      api.get("/questions/all"),
      api.get("/settings"),
      api.get("/members"),
    ]);
    setQuestions(q.data);
    setSpots(s.data);
    setMembers(m.data);
    setCap(String(s.data.member_cap));
  }

  useEffect(() => {
    loadAll().catch((err) => setError(errMsg(err)));
  }, []);

  function flash(msg) {
    setNotice(msg);
    setTimeout(() => setNotice(""), 2500);
  }

  async function addQuestion(e) {
    e.preventDefault();
    setError("");
    try {
      await api.post("/questions", { text: newText, good_answer: newGood });
      setNewText("");
      await loadAll();
      flash("Question added");
    } catch (err) {
      setError(errMsg(err));
    }
  }

  async function updateQuestion(q, patch) {
    setError("");
    try {
      await api.patch(`/questions/${q.id}`, patch);
      await loadAll();
      flash("Saved");
    } catch (err) {
      setError(errMsg(err));
    }
  }

  async function saveCap(e) {
    e.preventDefault();
    setError("");
    try {
      await api.patch("/settings", { member_cap: Number(cap) });
      await loadAll();
      flash("Member cap updated");
    } catch (err) {
      setError(errMsg(err));
    }
  }

  async function removeMember(m) {
    const ok = window.confirm(
      `Remove ${m.name}? This permanently deletes their account, answers and streaks.`
    );
    if (!ok) return;
    setError("");
    try {
      await api.delete(`/members/${m.id}`);
      await loadAll();
      flash(`${m.name} removed`);
    } catch (err) {
      setError(errMsg(err));
    }
  }

  if (error && !questions) return <p className="error">{error}</p>;
  if (!questions) return <p className="muted">Loading...</p>;

  return (
    <>
      <header className="page-head">
        <h2>Owner settings</h2>
        <p className="muted">You created this group, so you set the rules.</p>
      </header>

      {notice && <div className="banner banner-ok">{notice}</div>}
      {error && <p className="error">{error}</p>}

      <h3>Daily poll questions</h3>
      <div className="q-list">
        {questions.map((q) => (
          <QuestionRow key={q.id} q={q} onSave={updateQuestion} />
        ))}
      </div>

      <form className="card add-q" onSubmit={addQuestion}>
        <h4>Add a question</h4>
        <label className="field">
          <span>Question (yes/no)</span>
          <input
            value={newText}
            onChange={(e) => setNewText(e.target.value)}
            placeholder="e.g. Did I drink 3L of water?"
            required
          />
        </label>
        <label className="field">
          <span>Which answer counts as good?</span>
          <select value={newGood} onChange={(e) => setNewGood(e.target.value === "true")}>
            <option value="true">Yes is good</option>
            <option value="false">No is good</option>
          </select>
        </label>
        <button className="btn btn-primary">Add question</button>
      </form>

      <h3>Members</h3>
      <div className="card member-list">
        {members.map((m) => (
          <div key={m.id} className="member-row">
            <div>
              <span className="member-name">{m.name}</span>
              {m.is_owner && <span className="chip">owner</span>}
              <div className="muted">
                Joined {new Date(m.created_at + "Z").toLocaleDateString()}
              </div>
            </div>
            {!m.is_owner && (
              <button className="btn btn-danger" onClick={() => removeMember(m)}>
                Remove
              </button>
            )}
          </div>
        ))}
      </div>

      <form className="card add-q" onSubmit={saveCap}>
        <p className="muted">
          Currently {spots.member_count} member{spots.member_count === 1 ? "" : "s"}. Signup
          closes automatically once the group is full.
        </p>
        <label className="field">
          <span>Member cap</span>
          <input
            type="number"
            min={Math.max(2, spots.member_count)}
            max={50}
            value={cap}
            onChange={(e) => setCap(e.target.value)}
            required
          />
        </label>
        <button className="btn btn-primary">Save cap</button>
      </form>
    </>
  );
}

function QuestionRow({ q, onSave }) {
  const [text, setText] = useState(q.text);
  const [good, setGood] = useState(q.good_answer);

  const dirty = text !== q.text || good !== q.good_answer;

  return (
    <div className={`card q-row ${!q.is_active ? "q-inactive" : ""}`}>
      <label className="field">
        <span>Question {!q.is_active && "(inactive)"}</span>
        <input value={text} onChange={(e) => setText(e.target.value)} />
      </label>
      <label className="field">
        <span>Good answer</span>
        <select value={good} onChange={(e) => setGood(e.target.value === "true")}>
          <option value="true">Yes</option>
          <option value="false">No</option>
        </select>
      </label>
      <div className="q-row-actions">
        <button className="btn btn-primary" disabled={!dirty} onClick={() => onSave(q, { text, good_answer: good })}>
          Save
        </button>
        <button
          className="btn btn-ghost"
          onClick={() => onSave(q, { is_active: !q.is_active })}
        >
          {q.is_active ? "Deactivate" : "Reactivate"}
        </button>
      </div>
    </div>
  );
}
