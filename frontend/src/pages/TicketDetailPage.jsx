import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, RefreshCw, Send, Sparkles } from "lucide-react";
import api from "../api/client";
import { PriorityBadge, StatusBadge } from "../components/Badges";
import { useAuth } from "../context/AuthContext";

export default function TicketDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [ticket, setTicket] = useState(null);
  const [loading, setLoading] = useState(true);
  const [commentBody, setCommentBody] = useState("");
  const [isInternal, setIsInternal] = useState(false);
  const [posting, setPosting] = useState(false);
  const [regenerating, setRegenerating] = useState(false);

  const isStaff = user?.role === "ADMIN" || user?.role === "AGENT";

  const fetchTicket = async () => {
    try {
      const res = await api.get(`/tickets/${id}`);
      setTicket(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTicket();
  }, [id]);

  const handleUpdateField = async (field, value) => {
    const res = await api.patch(`/tickets/${id}`, { [field]: value });
    setTicket((prev) => ({ ...prev, ...res.data }));
  };

  const handleAddComment = async (e) => {
    e.preventDefault();
    if (!commentBody.trim()) return;
    setPosting(true);
    try {
      await api.post(`/tickets/${id}/comments`, {
        body: commentBody,
        is_internal: isStaff ? isInternal : false,
      });
      setCommentBody("");
      setIsInternal(false);
      await fetchTicket();
    } finally {
      setPosting(false);
    }
  };

  const handleRegenerateDraft = async () => {
    setRegenerating(true);
    try {
      const res = await api.post(`/tickets/${id}/ai-draft`);
      setTicket((prev) => ({ ...prev, ai_suggested_reply: res.data.ai_suggested_reply }));
    } finally {
      setRegenerating(false);
    }
  };

  const useAiDraft = () => {
    if (ticket?.ai_suggested_reply) {
      setCommentBody(ticket.ai_suggested_reply);
      setIsInternal(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-sm text-slate-500">Loading ticket...</div>;
  }

  if (!ticket) {
    return <div className="p-8 text-sm text-rose-600">Ticket not found.</div>;
  }

  return (
    <div className="space-y-6">
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Tickets
      </Link>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={ticket.status} />
              <PriorityBadge priority={ticket.priority} />
              <span className="text-xs font-medium px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700">
                {ticket.category}
              </span>
            </div>
            <h1 className="text-xl font-bold text-slate-900">{ticket.title}</h1>
            <p className="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">
              {ticket.description}
            </p>
          </div>

          <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
            <h2 className="text-base font-semibold text-slate-900">
              Conversation Thread ({ticket.comments?.length || 0})
            </h2>

            <div className="space-y-3">
              {ticket.comments?.length === 0 && (
                <p className="text-sm text-slate-500">No replies yet.</p>
              )}
              {ticket.comments?.map((c) => (
                <div
                  key={c.id}
                  className={`p-4 rounded-lg border text-sm ${
                    c.is_internal
                      ? "bg-amber-50 border-amber-200"
                      : "bg-slate-50 border-slate-200"
                  }`}
                >
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="font-medium text-slate-900">
                      {c.author_name || "User"}{" "}
                      <span className="text-xs font-normal text-slate-500">
                        ({c.author_role})
                      </span>
                    </span>
                    <div className="flex items-center gap-2">
                      {c.is_internal && (
                        <span className="text-[11px] font-semibold uppercase px-2 py-0.5 rounded bg-amber-200 text-amber-900">
                          Internal Note
                        </span>
                      )}
                      <span className="text-xs text-slate-400">
                        {new Date(c.created_at).toLocaleString()}
                      </span>
                    </div>
                  </div>
                  <p className="text-slate-700 whitespace-pre-wrap">{c.body}</p>
                </div>
              ))}
            </div>

            <form onSubmit={handleAddComment} className="pt-3 border-t border-slate-200 space-y-3">
              <textarea
                rows={3}
                required
                value={commentBody}
                onChange={(e) => setCommentBody(e.target.value)}
                placeholder="Write a reply..."
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-slate-900"
              />
              <div className="flex items-center justify-between">
                {isStaff ? (
                  <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                    <input
                      type="checkbox"
                      checked={isInternal}
                      onChange={(e) => setIsInternal(e.target.checked)}
                      className="rounded border-slate-300"
                    />
                    Internal note (hidden from customer)
                  </label>
                ) : (
                  <div />
                )}
                <button
                  type="submit"
                  disabled={posting}
                  className="inline-flex items-center gap-2 px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-lg hover:bg-slate-800 disabled:opacity-50"
                >
                  <Send className="w-4 h-4" />
                  {posting ? "Sending..." : "Send Reply"}
                </button>
              </div>
            </form>
          </div>
        </div>

        <div className="space-y-6">
          {isStaff && (
            <div className="bg-white p-5 rounded-xl border border-slate-200 space-y-4">
              <h3 className="text-sm font-semibold text-slate-900">Ticket Controls</h3>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">
                  Status
                </label>
                <select
                  value={ticket.status}
                  onChange={(e) => handleUpdateField("status", e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
                >
                  <option value="OPEN">OPEN</option>
                  <option value="IN_PROGRESS">IN PROGRESS</option>
                  <option value="RESOLVED">RESOLVED</option>
                  <option value="CLOSED">CLOSED</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">
                  Priority
                </label>
                <select
                  value={ticket.priority}
                  onChange={(e) => handleUpdateField("priority", e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
                >
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="URGENT">URGENT</option>
                </select>
              </div>
            </div>
          )}

          <div className="bg-white p-5 rounded-xl border border-slate-200 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-emerald-600" />
                <h3 className="text-sm font-semibold text-slate-900">
                  AI Triage Insights
                </h3>
              </div>
              {isStaff && (
                <button
                  onClick={handleRegenerateDraft}
                  disabled={regenerating}
                  className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900 disabled:opacity-50"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${regenerating ? "animate-spin" : ""}`} />
                  Regenerate
                </button>
              )}
            </div>

            <div>
              <p className="text-xs font-medium text-slate-500 mb-1">Summary</p>
              <p className="text-sm text-slate-700 bg-slate-50 p-3 rounded-lg border border-slate-200">
                {ticket.ai_summary || "No AI summary available."}
              </p>
            </div>

            {isStaff && (
              <div>
                <p className="text-xs font-medium text-slate-500 mb-1">
                  Suggested Draft Reply
                </p>
                <p className="text-sm text-slate-700 bg-emerald-50/60 p-3 rounded-lg border border-emerald-200 whitespace-pre-wrap">
                  {ticket.ai_suggested_reply || "No draft generated yet."}
                </p>
                {ticket.ai_suggested_reply && (
                  <button
                    type="button"
                    onClick={useAiDraft}
                    className="mt-2.5 w-full py-2 px-3 bg-emerald-600 text-white text-xs font-medium rounded-lg hover:bg-emerald-700 transition-colors"
                  >
                    One-Click Copy to Reply Box
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
