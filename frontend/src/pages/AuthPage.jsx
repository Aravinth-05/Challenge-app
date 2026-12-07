import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import api, { errMsg, setSession } from "../api";
import { useAuth } from "../App";

export default function AuthPage() {
  const { user, refresh } = useAuth();
  const [mode, setMode] = useState("login"); // "login" | "signup"
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [spots, setSpots] = useState(null); // {member_count, member_cap}

  useEffect(() => {
    api.get("/settings").then(({ data }) => setSpots(data)).catch(() => {});
  }, [mode]);

  if (user) return <Navigate to="/" replace />;

  const full = spots && spots.member_count >= spots.member_cap;

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const { data } = await api.post(
        mode === "login" ? "/auth/login" : "/auth/signup",
        { name, password }
      );
      setSession(data.token, data.user);
      await refresh();
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-wrap">
      <form className="card auth-card" onSubmit={submit}>
        <h1 className="brand">Challenge Board</h1>
        <p className="muted">
          Answer the daily check-in, keep your streak alive, beat your friends.
        </p>

        {spots && (
          <p className={`spots ${full && mode === "signup" ? "spots-full" : ""}`}>
            {full
              ? "The group is full — no new members can join."
              : `${spots.member_count} / ${spots.member_cap} members`}
          </p>
        )}

        <div className="tabs">
          <button
            type="button"
            className={mode === "login" ? "tab tab-active" : "tab"}
            onClick={() => { setMode("login"); setError(""); }}
          >
            Sign in
          </button>
          <button
            type="button"
            className={mode === "signup" ? "tab tab-active" : "tab"}
            onClick={() => { setMode("signup"); setError(""); }}
          >
            Create account
          </button>
        </div>

        <label className="field">
          <span>Your name</span>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Aravinth"
            maxLength={32}
            required
          />
        </label>
        <label className="field">
          <span>Password</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="At least 4 characters"
            required
          />
        </label>

        {error && <p className="error">{error}</p>}

        <button className="btn btn-primary btn-block" disabled={busy || (mode === "signup" && full)}>
          {busy ? "Please wait..." : mode === "login" ? "Sign in" : "Join the challenge"}
        </button>
      </form>
    </div>
  );
}
