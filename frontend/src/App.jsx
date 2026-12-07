import { createContext, useContext, useEffect, useState } from "react";
import { Link, Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import api, { clearSession, currentUser } from "./api";
import AuthPage from "./pages/AuthPage";
import TodayPage from "./pages/TodayPage";
import SummaryPage from "./pages/SummaryPage";
import LeaderboardPage from "./pages/LeaderboardPage";
import OwnerPage from "./pages/OwnerPage";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

function createContextValue(user, setUser, navigate) {
  return {
    user,
    refresh: async () => {
      try {
        const { data } = await api.get("/auth/me");
        setUser(data);
        localStorage.setItem("user", JSON.stringify(data));
        return data;
      } catch {
        clearSession();
        setUser(null);
        return null;
      }
    },
    logout: () => {
      clearSession();
      setUser(null);
      navigate("/login");
    },
  };
}

function RequireAuth({ children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  const [user, setUser] = useState(currentUser);
  const navigate = useNavigate();

  useEffect(() => {
    if (localStorage.getItem("token")) {
      api
        .get("/auth/me")
        .then(({ data }) => {
          setUser(data);
          localStorage.setItem("user", JSON.stringify(data));
        })
        .catch(() => setUser(null));
    }
  }, []);

  return (
    <AuthContext.Provider value={createContextValue(user, setUser, navigate)}>
      {user && <NavBar />}
      <main className="container">
        <Routes>
          <Route path="/login" element={<AuthPage />} />
          <Route path="/" element={<RequireAuth><TodayPage /></RequireAuth>} />
          <Route path="/summary" element={<RequireAuth><SummaryPage /></RequireAuth>} />
          <Route path="/leaderboard" element={<RequireAuth><LeaderboardPage /></RequireAuth>} />
          <Route path="/owner" element={
            <RequireAuth>
              {user?.is_owner ? <OwnerPage /> : <Navigate to="/" replace />}
            </RequireAuth>
          } />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </AuthContext.Provider>
  );
}

function NavBar() {
  const { user, logout } = useAuth();
  return (
    <nav className="nav">
      <Link to="/" className="nav-brand">Challenge Board</Link>
      <div className="nav-links">
        <NavLink to="/" end>Today</NavLink>
        <NavLink to="/summary">My Streaks</NavLink>
        <NavLink to="/leaderboard">Leaderboard</NavLink>
        {user?.is_owner && <NavLink to="/owner">Owner</NavLink>}
      </div>
      <div className="nav-right">
        <span className="nav-user">{user?.name}</span>
        <button className="btn btn-ghost" onClick={logout}>Sign out</button>
      </div>
    </nav>
  );
}
