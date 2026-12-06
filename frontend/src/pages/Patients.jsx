import { useEffect, useState } from "react";
import { api } from "../api.js";

const EMPTY_FORM = { full_name: "", age: "", phone: "", department: "" };

export default function Patients({ user, onSessionExpired }) {
  const [patients, setPatients] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadPatients() {
    const result = await api("/patients");
    if (result.status === 401) {
      onSessionExpired();
      return;
    }
    if (result.ok) {
      setPatients(result.data);
    } else {
      setError(result.error);
    }
  }

  useEffect(() => {
    loadPatients();
  }, []);

  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");

    const body = {
      full_name: form.full_name,
      age: form.age === "" ? null : Number(form.age),
      phone: form.phone,
      department: form.department,
    };

    const result = editingId
      ? await api(`/patients/${editingId}`, { method: "PUT", body })
      : await api("/patients", { method: "POST", body });

    if (result.status === 401) {
      onSessionExpired();
      return;
    }
    if (!result.ok) {
      setError(result.error);
      return;
    }

    setMessage(editingId ? "Patient updated." : "Patient added.");
    setForm(EMPTY_FORM);
    setEditingId(null);
    loadPatients();
  }

  function startEdit(patient) {
    setEditingId(patient.id);
    setForm({
      full_name: patient.full_name,
      age: String(patient.age),
      phone: patient.phone,
      department: patient.department,
    });
    setError("");
    setMessage("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function cancelEdit() {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setError("");
  }

  async function handleDelete(patient) {
    if (!window.confirm(`Delete the record of ${patient.full_name}?`)) {
      return;
    }
    setError("");
    setMessage("");

    const result = await api(`/patients/${patient.id}`, { method: "DELETE" });
    if (result.status === 401) {
      onSessionExpired();
      return;
    }
    if (!result.ok) {
      setError(result.error);
      return;
    }
    setMessage("Patient deleted.");
    loadPatients();
  }

  return (
    <div>
      <div className="card">
        <h1>{editingId ? "Edit patient" : "Add patient"}</h1>
        <form onSubmit={handleSubmit} className="grid">
          <label>
            Full name
            <input
              name="full_name"
              value={form.full_name}
              onChange={handleChange}
              maxLength={100}
              required
            />
          </label>
          <label>
            Age
            <input
              name="age"
              type="number"
              min="0"
              max="150"
              value={form.age}
              onChange={handleChange}
              required
            />
          </label>
          <label>
            Phone (digits only)
            <input
              name="phone"
              value={form.phone}
              onChange={handleChange}
              placeholder="03001234567"
              required
            />
          </label>
          <label>
            Department
            <input
              name="department"
              value={form.department}
              onChange={handleChange}
              maxLength={50}
              placeholder="Cardiology"
              required
            />
          </label>
          <div className="actions">
            <button type="submit">{editingId ? "Save changes" : "Save"}</button>
            {editingId && (
              <button type="button" className="secondary" onClick={cancelEdit}>
                Cancel
              </button>
            )}
          </div>
        </form>
        {error && <p className="error">{error}</p>}
        {message && <p className="success">{message}</p>}
      </div>

      <div className="card">
        <h1>Patients</h1>
        {patients.length === 0 ? (
          <p className="hint">No patients yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Age</th>
                  <th>Phone</th>
                  <th>Department</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {patients.map((patient) => (
                  <tr key={patient.id}>
                    <td>{patient.id}</td>
                    <td>{patient.full_name}</td>
                    <td>{patient.age}</td>
                    <td>{patient.phone}</td>
                    <td>{patient.department}</td>
                    <td className="row-actions">
                      <button className="secondary" onClick={() => startEdit(patient)}>
                        Edit
                      </button>
                      {user.role === "admin" && (
                        <button className="danger" onClick={() => handleDelete(patient)}>
                          Delete
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}