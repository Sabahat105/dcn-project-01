import { useState } from "react";
import { api } from "../api.js";

export default function ChangePassword({ onSessionExpired }) {
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");

    if (newPassword !== confirm) {
      setError("New passwords do not match");
      return;
    }

    setBusy(true);
    const result = await api("/auth/change-password", {
      method: "POST",
      body: { old_password: oldPassword, new_password: newPassword },
    });
    setBusy(false);

    if (result.status === 401) {
      onSessionExpired();
      return;
    }
    if (!result.ok) {
      setError(result.error);
      return;
    }

    setMessage("Password changed.");
    setOldPassword("");
    setNewPassword("");
    setConfirm("");
  }

  return (
    <div className="card narrow">
      <h1>Change password</h1>
      <form onSubmit={handleSubmit}>
        <label>
          Current password
          <input
            type="password"
            value={oldPassword}
            onChange={(e) => setOldPassword(e.target.value)}
            required
          />
        </label>
        <label>
          New password (8 to 72 characters)
          <input
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            minLength={8}
            maxLength={72}
            required
          />
        </label>
        <label>
          Confirm new password
          <input
            type="password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            required
          />
        </label>
        {error && <p className="error">{error}</p>}
        {message && <p className="success">{message}</p>}
        <button type="submit" disabled={busy}>
          {busy ? "Please wait..." : "Change password"}
        </button>
      </form>
    </div>
  );
}