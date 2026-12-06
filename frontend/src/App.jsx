import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import ChangePassword from "./pages/ChangePassword.jsx";
import Login from "./pages/Login.jsx";
import Patients from "./pages/Patients.jsx";
import Register from "./pages/Register.jsx";

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api("/auth/me").then((result) => {
      if (result.ok) {
        setUser(result.data);
      }
      setLoading(false);
    });
  }, []);

  async function handleLogout() {
    await api("/auth/logout", { method: "POST" });
    setUser(null);
    navigate("/login");
  }

  if (loading) {
    return <p className="center">Loading...</p>;
  }

  return (
    <>
      {user && (
        <header className="navbar">
          <strong>Hospital Management System</strong>
          <nav>
            <Link to="/patients">Patients</Link>
            <Link to="/change-password">Change password</Link>
          </nav>
          <div className="who">
            <span>
              {user.email} ({user.role})
            </span>
            <button onClick={handleLogout}>Logout</button>
          </div>
        </header>
      )}

      <main className="container">
        <Routes>
          <Route
            path="/login"
            element={user ? <Navigate to="/patients" replace /> : <Login onLogin={setUser} />}
          />
          <Route
            path="/register"
            element={user ? <Navigate to="/patients" replace /> : <Register />}
          />
          <Route
            path="/patients"
            element={
              user ? (
                <Patients user={user} onSessionExpired={() => setUser(null)} />
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />
          <Route
            path="/change-password"
            element={
              user ? (
                <ChangePassword onSessionExpired={() => setUser(null)} />
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />
          <Route path="*" element={<Navigate to={user ? "/patients" : "/login"} replace />} />
        </Routes>
      </main>
    </>
  );
}