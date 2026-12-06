import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api.js";

export default function Login({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const notice = location.state?.message;

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);

    const result = await api("/auth/login", {
      method: "POST",
      body: { email, password },
    });
    setBusy(false);

    if (result.ok) {
      onLogin(result.data);
      navigate("/patients");
    } else {
      setError(result.error);
    }
  }

  return (
    <div className="card narrow">
      <h1>Log in</h1>
      {notice && <p className="success">{notice}</p>}
      <form onSubmit={handleSubmit}>
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={busy}>
          {busy ? "Please wait..." : "Log in"}
        </button>
      </form>
      <p className="hint">
        No account yet? <Link to="/register">Register</Link>
      </p>
    </div>
  );
}