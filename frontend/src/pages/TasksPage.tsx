import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, CheckSquare, Plus, Shield } from "lucide-react";
import { api, extractApiError } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";

interface TaskRow {
  id: number;
  title: string;
  description?: string;
  task_type: string;
  claim_number?: string;
  assigned_to_name?: string;
  due_date?: string;
  status: string;
  priority: string;
  remarks?: string;
}

interface AuditRow {
  id: number;
  username?: string;
  user_role?: string;
  action: string;
  entity_type: string;
  entity_id?: string;
  created_at?: string;
}

export const TasksPage: React.FC = () => {
  const { canWrite, isAdmin } = useAuth();
  const { pushToast } = useToast();
  const [tasks, setTasks] = useState<TaskRow[]>([]);
  const [audits, setAudits] = useState<AuditRow[]>([]);
  const [title, setTitle] = useState("");
  const [taskType, setTaskType] = useState("claim_verification");
  const [priority, setPriority] = useState("Medium");
  const [dueDate, setDueDate] = useState("");
  const [desc, setDesc] = useState("");

  const loadData = useCallback(async () => {
    try {
      const tRes = await api.get<{ items: TaskRow[] }>("/api/tasks");
      setTasks(tRes.data.items || []);
      if (isAdmin) {
        const aRes = await api.get<{ items: AuditRow[] }>("/api/audit-logs", { params: { limit: 40 } });
        setAudits(aRes.data.items || []);
      }
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  }, [isAdmin, pushToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const createTask = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/tasks", {
        title,
        description: desc || null,
        task_type: taskType,
        priority,
        due_date: dueDate || null,
      });
      pushToast("Task assigned.", "success");
      setTitle("");
      setDesc("");
      setDueDate("");
      loadData();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const updateStatus = async (id: number, status: string) => {
    try {
      await api.patch(`/api/tasks/${id}`, { status });
      pushToast(`Task marked ${status}.`, "success");
      loadData();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  return (
    <div className="page-container">
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <CheckSquare size={18} color="#00d6b5" />
            <span>Officer Verification Tasks & Workflow Queue ({tasks.length})</span>
          </div>
        </div>

        {canWrite && (
          <form onSubmit={createTask} style={{ display: "flex", flexDirection: "column", gap: 10, marginBottom: 14 }}>
            <div className="form-grid">
              <input className="input-dark" required placeholder="Task Title (e.g. FRC field verification for Angul block)" value={title} onChange={(e) => setTitle(e.target.value)} />
              <select className="select-dark" value={taskType} onChange={(e) => setTaskType(e.target.value)}>
                <option value="claim_verification">Claim Verification</option>
                <option value="document_review">Document Review</option>
                <option value="field_inspection">Field Inspection</option>
                <option value="scheme_convergence">Scheme Convergence</option>
                <option value="appeal_hearing">Appeal Hearing</option>
              </select>
              <select className="select-dark" value={priority} onChange={(e) => setPriority(e.target.value)}>
                <option value="High">High</option>
                <option value="Medium">Medium</option>
                <option value="Low">Low</option>
              </select>
              <input className="input-dark" type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
            </div>
            <input className="input-dark" placeholder="Verification instructions / notes..." value={desc} onChange={(e) => setDesc(e.target.value)} />
            <div>
              <button type="submit" className="btn btn-primary btn-sm">
                <Plus size={13} /> Create Task
              </button>
            </div>
          </form>
        )}

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Title</th>
                <th>Category</th>
                <th>Priority</th>
                <th>Due Date</th>
                <th>Status</th>
                {canWrite && <th>Update</th>}
              </tr>
            </thead>
            <tbody>
              {tasks.map((t) => (
                <tr key={t.id}>
                  <td>
                    <strong>{t.title}</strong>
                    {t.description && <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>{t.description}</div>}
                  </td>
                  <td>{t.task_type}</td>
                  <td>
                    <span className={`badge ${t.priority === "High" ? "badge-red" : t.priority === "Medium" ? "badge-amber" : "badge-slate"}`}>
                      {t.priority}
                    </span>
                  </td>
                  <td>{t.due_date || "—"}</td>
                  <td>
                    <span className={`badge ${t.status === "completed" ? "badge-green" : "badge-amber"}`}>{t.status}</span>
                  </td>
                  {canWrite && (
                    <td style={{ display: "flex", gap: 6 }}>
                      {t.status !== "in_progress" && t.status !== "completed" && (
                        <button type="button" className="btn btn-sm" onClick={() => updateStatus(t.id, "in_progress")}>Start</button>
                      )}
                      {t.status !== "completed" && (
                        <button type="button" className="btn btn-primary btn-sm" onClick={() => updateStatus(t.id, "completed")}>
                          <CheckCircle2 size={12} /> Complete
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
              {tasks.length === 0 && (
                <tr>
                  <td colSpan={canWrite ? 6 : 5} style={{ color: "var(--text-secondary)" }}>No officer tasks created yet.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {isAdmin && (
        <div className="panel">
          <div className="panel-header">
            <div className="panel-title">
              <Shield size={16} color="#00d6b5" />
              <span>Security & Administrative Audit Trail ({audits.length})</span>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>User</th>
                  <th>Role</th>
                  <th>Action</th>
                  <th>Entity</th>
                  <th>Ref ID</th>
                </tr>
              </thead>
              <tbody>
                {audits.map((a) => (
                  <tr key={a.id}>
                    <td>{a.created_at ? a.created_at.slice(0, 19).replace("T", " ") : "—"}</td>
                    <td><strong>{a.username || "system"}</strong></td>
                    <td>{a.user_role || "—"}</td>
                    <td><code>{a.action}</code></td>
                    <td>{a.entity_type}</td>
                    <td>{a.entity_id || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
