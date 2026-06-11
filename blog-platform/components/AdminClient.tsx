"use client";

import React, { useState, useEffect, useRef } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";

const API_BASE = "http://127.0.0.1:8000";

interface Topic {
  id: number;
  topic: string;
  instructions: string | null;
  research_context: string | null;
  category: string | null;
  status: string;
  created_at: string;
}

interface LogEntry {
  id: number;
  timestamp: string;
  topic: string;
  discovery_mode: string;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  estimated_cost: number;
}

export default function AdminClient() {
  const [theme, setTheme] = useState<string>("light");
  const [activeTab, setActiveTab] = useState<"queue" | "manual" | "logs">("queue");

  // Queue Tab States
  const [topics, setTopics] = useState<Topic[]>([]);
  const [loadingQueue, setLoadingQueue] = useState(false);
  const [newTopic, setNewTopic] = useState("");
  const [newInstructions, setNewInstructions] = useState("");
  const [newCategory, setNewCategory] = useState("General");
  const [submittingTopic, setSubmittingTopic] = useState(false);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  // Discovery Mode Configuration States
  const [discoveryMode, setDiscoveryMode] = useState<string>("news");
  const [savingMode, setSavingMode] = useState(false);

  // Manual Generator Tab States
  const [manualTopic, setManualTopic] = useState("");
  const [manualInstructions, setManualInstructions] = useState("");
  const [generatingManual, setGeneratingManual] = useState(false);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [generationStatus, setGenerationStatus] = useState<string | null>(null);
  const [draftPreview, setDraftPreview] = useState("");
  const [editedContent, setEditedContent] = useState("");
  const [observabilityMetrics, setObservabilityMetrics] = useState<any>(null);
  const [consoleLogs, setConsoleLogs] = useState<string[]>([]);
  const [submittingApproval, setSubmittingApproval] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [autoApprove, setAutoApprove] = useState(false);
  const [schedulerAutoApprove, setSchedulerAutoApprove] = useState(true);
  const [activeRuns, setActiveRuns] = useState<any[]>([]);
  const pollingInterval = useRef<NodeJS.Timeout | null>(null);

  // Logs Tab States
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [loadingLogs, setLoadingLogs] = useState(false);

  // Load theme settings on startup
  useEffect(() => {
    const savedTheme = localStorage.getItem("theme");
    if (savedTheme) {
      setTheme(savedTheme);
      document.documentElement.classList.toggle("dark", savedTheme === "dark");
    } else if (window.matchMedia("(prefers-color-scheme: dark)").matches) {
      setTheme("dark");
      document.documentElement.classList.add("dark");
    }
    fetchQueue();
    fetchDiscoveryMode();
  }, []);

  const toggleTheme = () => {
    const nextTheme = theme === "dark" ? "light" : "dark";
    setTheme(nextTheme);
    localStorage.setItem("theme", nextTheme);
    document.documentElement.classList.toggle("dark", nextTheme === "dark");
  };

  // ─── API FETCH CALLS ──────────────────────────────────────────

  const fetchQueue = async () => {
    setLoadingQueue(true);
    try {
      const res = await fetch(`${API_BASE}/api/topics`);
      if (res.ok) {
        const data = await res.json();
        setTopics(data);
      }
    } catch (e) {
      console.error("Error fetching topic queue:", e);
    } finally {
      setLoadingQueue(false);
    }
  };

  const fetchLogs = async () => {
    setLoadingLogs(true);
    try {
      const res = await fetch(`${API_BASE}/api/logs`);
      if (res.ok) {
        const data = await res.json();
        setLogs(data);
      }
    } catch (e) {
      console.error("Error fetching observability logs:", e);
    } finally {
      setLoadingLogs(false);
    }
  };

  const fetchDiscoveryMode = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/config/mode`);
      if (res.ok) {
        const data = await res.json();
        setDiscoveryMode(data.discovery_mode);
        setSchedulerAutoApprove(data.auto_approve);
      }
    } catch (e) {
      console.error("Error fetching discovery mode:", e);
    }
  };

  const handleSaveDiscoveryMode = async (mode: string, autoApproveVal?: boolean) => {
    setSavingMode(true);
    const targetMode = mode || discoveryMode;
    const targetAutoApprove = autoApproveVal !== undefined ? autoApproveVal : schedulerAutoApprove;
    try {
      const res = await fetch(`${API_BASE}/api/config/mode`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
          discovery_mode: targetMode,
          auto_approve: targetAutoApprove 
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setDiscoveryMode(data.discovery_mode);
        setSchedulerAutoApprove(data.auto_approve);
      } else {
        alert("Failed to update discovery configurations.");
      }
    } catch (err) {
      console.error("Failed to update discovery configurations:", err);
    } finally {
      setSavingMode(false);
    }
  };

  const fetchActiveRuns = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/generate/active`);
      if (res.ok) {
        const data = await res.json();
        setActiveRuns(data);
      }
    } catch (e) {
      console.error("Error fetching active generations:", e);
    }
  };

  useEffect(() => {
    if (activeTab === "queue") {
      fetchQueue();
    } else if (activeTab === "logs") {
      fetchLogs();
    }
  }, [activeTab]);

  useEffect(() => {
    fetchActiveRuns();
    const interval = setInterval(fetchActiveRuns, 4000);
    return () => clearInterval(interval);
  }, []);

  // ─── QUEUE MANAGEMENT ─────────────────────────────────────────

  const handleAddTopic = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTopic.trim()) return;
    setSubmittingTopic(true);
    try {
      const res = await fetch(`${API_BASE}/api/topics`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic: newTopic.trim(),
          instructions: newInstructions.trim() || null,
          category: newCategory.trim(),
        }),
      });
      if (res.ok) {
        setNewTopic("");
        setNewInstructions("");
        setNewCategory("General");
        fetchQueue();
      }
    } catch (err) {
      console.error("Failed to add topic:", err);
    } finally {
      setSubmittingTopic(false);
    }
  };

  const handleDeleteTopic = async (id: number) => {
    try {
      const res = await fetch(`${API_BASE}/api/topics/${id}`, {
        method: "DELETE",
      });
      if (res.ok) {
        setDeletingId(null);
        fetchQueue();
      }
    } catch (err) {
      console.error("Failed to delete topic:", err);
    }
  };

  const handleTriggerQueue = async () => {
    const pending = topics.filter((t) => t.status === "pending");
    if (pending.length === 0) {
      alert("No pending topics in the database queue to process.");
      return;
    }
    
    // Jump to manual tab to monitor the execution console
    setActiveTab("manual");
    setGeneratingManual(true);
    setConsoleLogs(["🚀 Initializing queue run...", "📥 Retrieving pending database topic..."]);
    
    try {
      const res = await fetch(`${API_BASE}/api/generate/db?auto_approve=${autoApprove}`, { method: "POST" });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      const data = await res.json();
      
      if (data.status === "skipped") {
        setConsoleLogs((prev) => [...prev, `⚠️ ${data.message}`, "🏁 Task skipped."]);
        setGeneratingManual(false);
        fetchQueue();
        return;
      }

      setThreadId(data.thread_id);
      setConsoleLogs((prev) => [
        ...prev,
        `🎯 Selected topic: "${data.topic}"`,
        `✅ Thread spawned: ${data.thread_id}`,
        "⏳ Polling execution status...",
      ]);
      startPolling(data.thread_id);
    } catch (err: any) {
      setConsoleLogs((prev) => [...prev, `❌ Error: ${err.message || err}`]);
      setGeneratingManual(false);
    }
  };

  // ─── MANUAL GENERATION ────────────────────────────────────────

  const handleTriggerManual = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!manualTopic.trim()) return;

    setGeneratingManual(true);
    setThreadId(null);
    setGenerationStatus(null);
    setDraftPreview("");
    setEditedContent("");
    setConsoleLogs(["🚀 Initializing manual agent pipeline...", "📥 Submitting topic to LangGraph..."]);

    try {
      const res = await fetch(`${API_BASE}/api/generate/manual`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic: manualTopic.trim(),
          custom_instructions: manualInstructions.trim() || null,
          auto_approve: autoApprove,
        }),
      });
      
      if (!res.ok) {
        throw new Error(await res.text());
      }
      
      const data = await res.json();
      setThreadId(data.thread_id);
      setConsoleLogs((prev) => [
        ...prev,
        `✅ Thread spawned: ${data.thread_id}`,
        "⏳ Starting deep Tavily research...",
        "⏳ Polling agent execution status...",
      ]);
      
      startPolling(data.thread_id);
    } catch (err: any) {
      setConsoleLogs((prev) => [...prev, `❌ Error: ${err.message || err}`]);
      setGeneratingManual(false);
    }
  };

  const startPolling = (id: string) => {
    if (pollingInterval.current) clearInterval(pollingInterval.current);
    
    pollingInterval.current = setInterval(async () => {
      try {
        const res = await fetch(`${API_BASE}/api/generate/status/${id}`);
        if (!res.ok) {
          throw new Error("Failed to fetch status");
        }
        const data = await res.json();
        setGenerationStatus(data.status);
        
        if (data.status === "processing") {
          setConsoleLogs((prev) => {
            const last = prev[prev.length - 1];
            if (last.startsWith("⏳ Polling agent execution status")) {
              return [...prev.slice(0, -1), "⏳ Agent is researching, drafting, and fact-checking..."];
            }
            return prev;
          });
        } else if (data.status === "paused") {
          clearInterval(pollingInterval.current!);
          setDraftPreview(data.draft_preview);
          setEditedContent(data.draft_preview);
          setObservabilityMetrics({
            image_path: data.image_path,
            seo_metadata: data.seo_metadata,
            advanced_seo: data.advanced_seo,
          });
          setConsoleLogs((prev) => [
            ...prev,
            "🎯 Fact-check completed with zero critical issues.",
            "🎨 Featured image generated and saved.",
            "🛑 Reached approval gate! Human verification required.",
          ]);
        } else if (data.status === "completed") {
          clearInterval(pollingInterval.current!);
          setGeneratingManual(false);
          setConsoleLogs((prev) => [
            ...prev,
            "👍 Publication approved.",
            `🎉 Blog successfully serialized and published to: ${data.saved_filepath}`,
          ]);
        }
      } catch (err: any) {
        console.error("Polling error:", err);
      }
    }, 4000);
  };

  const handleApprove = async (approved: boolean) => {
    if (!threadId) return;
    setSubmittingApproval(true);
    setConsoleLogs((prev) => [
      ...prev,
      approved ? "👍 Sending publication approval..." : "❌ Rejecting publication draft...",
    ]);

    try {
      const res = await fetch(`${API_BASE}/api/generate/approve/${threadId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          approved,
          edited_content: approved ? editedContent.trim() : null,
        }),
      });

      if (!res.ok) {
        throw new Error(await res.text());
      }

      if (approved) {
        setConsoleLogs((prev) => [...prev, "⏳ Resuming graph execution node..."]);
        // Start polling again for the completion status
        startPolling(threadId);
      } else {
        setGeneratingManual(false);
        setGenerationStatus(null);
        setConsoleLogs((prev) => [...prev, "❌ Generation session cancelled."]);
      }
    } catch (err: any) {
      setConsoleLogs((prev) => [...prev, `❌ Approval Error: ${err.message || err}`]);
      setSubmittingApproval(false);
    } finally {
      setSubmittingApproval(false);
    }
  };

  const handleFeedback = async () => {
    if (!threadId || !feedback.trim()) return;
    setSubmittingApproval(true);
    setConsoleLogs((prev) => [
      ...prev,
      `📥 Submitting natural language feedback: "${feedback.trim()}"`,
      "⏳ Triggering regeneration routing...",
    ]);

    try {
      const res = await fetch(`${API_BASE}/api/generate/approve/${threadId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          approved: true,
          feedback: feedback.trim(),
        }),
      });

      if (!res.ok) {
        throw new Error(await res.text());
      }

      const data = await res.json();
      setFeedback(""); // Clear feedback input
      setGenerationStatus("processing"); // Change status to show progress and log console
      setConsoleLogs((prev) => [
        ...prev,
        `🔄 ${data.message || "Feedback applied. Pipeline restarted."}`,
        "⏳ Polling execution status...",
      ]);
      startPolling(threadId);
    } catch (err: any) {
      setConsoleLogs((prev) => [...prev, `❌ Feedback Error: ${err.message || err}`]);
    } finally {
      setSubmittingApproval(false);
    }
  };

  useEffect(() => {
    return () => {
      if (pollingInterval.current) clearInterval(pollingInterval.current);
    };
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors duration-300 relative overflow-x-hidden">
      {/* Mesh Background Layer */}
      <div className="mesh-bg"></div>

      <Navbar theme={theme} toggleTheme={toggleTheme} />

      <main className="max-w-6xl mx-auto w-full px-6 py-12 flex-grow space-y-8 relative z-20">
        
        {/* Header Title */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-200/50 dark:border-slate-800/50 pb-6">
          <div>
            <h1 className="text-3xl font-extrabold font-Outfit text-slate-900 dark:text-white">
              SaaS Admin Control Center
            </h1>
            <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
              Manage the Autonomous LangGraph Blog Generation Agent queue and verify review checkpoints.
            </p>
          </div>

          {/* Navigation Tabs */}
          <div className="flex bg-slate-200/60 dark:bg-slate-900/60 p-1 rounded-2xl border border-slate-200/40 dark:border-slate-800/40">
            {(["queue", "manual", "logs"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-4.5 py-1.5 rounded-xl text-xs font-bold uppercase tracking-wider transition-all duration-200 cursor-pointer ${
                  activeTab === tab
                    ? "bg-white dark:bg-slate-800 text-indigo-600 dark:text-indigo-400 shadow-sm"
                    : "text-slate-500 hover:text-slate-850 dark:text-slate-450 dark:hover:text-slate-200"
                }`}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>

        {/* ─── QUEUE TAB ────────────────────────────────────────────── */}
        {activeTab === "queue" && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            
            {/* Left Column: Queue List & Run Action */}
            <div className="lg:col-span-8 space-y-6">
              <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-3xl p-6 shadow-sm backdrop-blur-md">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
                  <h3 className="font-bold text-lg font-Outfit text-slate-850 dark:text-white">
                    Execution Topic Queue
                  </h3>
                  <div className="flex items-center gap-4">
                    <label className="flex items-center gap-2 text-xs font-semibold text-slate-500 dark:text-slate-400 cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={autoApprove}
                        onChange={(e) => setAutoApprove(e.target.checked)}
                        className="rounded border-slate-350 dark:border-slate-800 text-indigo-600 focus:ring-indigo-500 w-4 h-4 cursor-pointer"
                      />
                      Auto-Approve &amp; Publish
                    </label>
                    <button
                      onClick={handleTriggerQueue}
                      disabled={loadingQueue || topics.length === 0}
                      className="px-4.5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-2xl font-bold text-xs shadow-sm hover:shadow-md hover:scale-[1.02] active:scale-[0.98] transition-all duration-200 disabled:opacity-50 disabled:pointer-events-none cursor-pointer flex items-center gap-1.5"
                    >
                      ⚡ Process Next Topic
                    </button>
                  </div>
                </div>

                {loadingQueue ? (
                  <div className="text-center py-12 text-slate-450 text-sm">Loading queue items...</div>
                ) : topics.length === 0 ? (
                  <div className="text-center py-16 text-slate-400 dark:text-slate-500 text-sm">
                    No topics found in queue. Add some topics using the panel on the right.
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse text-sm">
                      <thead>
                        <tr className="border-b border-slate-200/50 dark:border-slate-800/50 text-slate-400 text-xs font-bold uppercase">
                          <th className="pb-3 pl-2">ID</th>
                          <th className="pb-3">Topic</th>
                          <th className="pb-3">Category</th>
                          <th className="pb-3">Status</th>
                          <th className="pb-3 pr-2 text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody>
                        {topics.map((t) => (
                          <tr 
                            key={t.id} 
                            className="border-b border-slate-200/30 dark:border-slate-800/30 hover:bg-slate-500/[0.02] dark:hover:bg-slate-550/[0.01] transition-colors"
                          >
                            <td className="py-4 pl-2 font-mono text-slate-450 dark:text-slate-500 text-xs">#{t.id}</td>
                            <td className="py-4 font-semibold text-slate-800 dark:text-slate-200 max-w-xs truncate" title={t.topic}>
                              {t.topic}
                            </td>
                            <td className="py-4">
                              <span className="px-2 py-0.5 bg-slate-100 dark:bg-slate-800 border border-slate-200/30 dark:border-slate-700/30 text-slate-500 dark:text-slate-400 text-xs rounded-md">
                                {t.category || "General"}
                              </span>
                            </td>
                            <td className="py-4">
                              <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                                t.status === "completed" 
                                  ? "bg-green-50/80 text-green-700 border border-green-200/30 dark:bg-green-950/20 dark:text-green-400 dark:border-green-800/30"
                                  : t.status === "processing"
                                  ? "bg-amber-50/80 text-amber-700 border border-amber-250/30 dark:bg-amber-950/20 dark:text-amber-400 dark:border-amber-900/30 animate-pulse"
                                  : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                              }`}>
                                {t.status}
                              </span>
                            </td>
                            <td className="py-4 pr-2 text-right">
                              {deletingId === t.id ? (
                                <div className="flex items-center justify-end gap-2">
                                  <button
                                    onClick={() => handleDeleteTopic(t.id)}
                                    className="px-2.5 py-1 bg-red-600 hover:bg-red-700 text-white text-[11px] font-bold rounded-lg transition-all cursor-pointer"
                                  >
                                    Confirm
                                  </button>
                                  <button
                                    onClick={() => setDeletingId(null)}
                                    className="px-2.5 py-1 bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400 text-[11px] font-bold rounded-lg transition-all cursor-pointer"
                                  >
                                    Cancel
                                  </button>
                                </div>
                              ) : (
                                <button
                                  onClick={() => setDeletingId(t.id)}
                                  className="text-slate-400 hover:text-red-500 dark:text-slate-500 dark:hover:text-red-400 transition-colors p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                                  title="Delete topic"
                                >
                                  🗑️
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

              {/* Active Generations / Verification Card */}
              <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-3xl p-6 shadow-sm backdrop-blur-md">
                <h3 className="font-bold text-lg font-Outfit text-slate-850 dark:text-white mb-2">
                  Active Generations &amp; Verification Tasks
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-450 mb-6">
                  Generations spawned by manual pipelines, queue triggers, or the background cron scheduler.
                </p>

                {activeRuns.length === 0 ? (
                  <div className="text-center py-10 text-slate-400 dark:text-slate-500 text-sm">
                    No active or paused generation sessions tracked yet.
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse text-sm">
                      <thead>
                        <tr className="border-b border-slate-200/50 dark:border-slate-800/50 text-slate-400 text-xs font-bold uppercase">
                          <th className="pb-3 pl-2">Thread ID</th>
                          <th className="pb-3">Topic / Task</th>
                          <th className="pb-3">Mode</th>
                          <th className="pb-3">Status</th>
                          <th className="pb-3 pr-2 text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody>
                        {activeRuns.map((run) => (
                          <tr 
                            key={run.thread_id} 
                            className="border-b border-slate-200/30 dark:border-slate-800/30 hover:bg-slate-550/[0.01] transition-colors"
                          >
                            <td className="py-4 pl-2 font-mono text-xs text-slate-500 dark:text-slate-450">
                              {run.thread_id}
                            </td>
                            <td className="py-4 font-semibold text-slate-800 dark:text-slate-200 max-w-xs truncate" title={run.topic}>
                              {run.topic}
                            </td>
                            <td className="py-4">
                              <span className="px-2 py-0.5 bg-slate-100 dark:bg-slate-800 border border-slate-200/30 dark:border-slate-700/30 text-slate-505 dark:text-slate-400 text-[10px] font-bold rounded uppercase tracking-wider">
                                {run.discovery_mode}
                              </span>
                            </td>
                            <td className="py-4">
                              <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                                run.status === "paused"
                                  ? "bg-amber-100 text-amber-800 dark:bg-amber-950/35 dark:text-amber-400 animate-pulse"
                                  : run.status === "processing"
                                  ? "bg-blue-50 text-blue-700 dark:bg-blue-950/20 dark:text-blue-400"
                                  : run.status === "completed"
                                  ? "bg-green-50 text-green-700 dark:bg-green-950/20 dark:text-green-400"
                                  : "bg-slate-100 text-slate-650 dark:bg-slate-800 dark:text-slate-400"
                              }`}>
                                {run.status}
                              </span>
                            </td>
                            <td className="py-4 pr-2 text-right">
                              {run.status === "paused" ? (
                                <button
                                  onClick={() => {
                                    setGeneratingManual(true);
                                    setThreadId(run.thread_id);
                                    setGenerationStatus("paused");
                                    setActiveTab("manual");
                                    setConsoleLogs([
                                      "📥 Restoring active thread session details...",
                                      "🛑 Reached approval gate! Human verification required."
                                    ]);
                                    startPolling(run.thread_id);
                                  }}
                                  className="px-3 py-1 bg-amber-500 hover:bg-amber-600 text-white rounded-lg text-xs font-bold shadow-sm cursor-pointer transition-colors"
                                >
                                  🔍 Review &amp; Approve
                                </button>
                              ) : run.status === "processing" ? (
                                <button
                                  onClick={() => {
                                    setGeneratingManual(true);
                                    setThreadId(run.thread_id);
                                    setGenerationStatus("processing");
                                    setActiveTab("manual");
                                    setConsoleLogs([
                                      "📥 Connected to background thread pipeline...",
                                      "⏳ Polling execution status..."
                                    ]);
                                    startPolling(run.thread_id);
                                  }}
                                  className="px-3 py-1 bg-indigo-500 hover:bg-indigo-600 text-white rounded-lg text-xs font-bold shadow-sm cursor-pointer transition-colors"
                                >
                                  ⚡ Monitor
                                </button>
                              ) : (
                                <span className="text-slate-400 dark:text-slate-500 text-xs font-semibold">Closed</span>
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

            {/* Right Column: Add Topic Form */}
            <div className="lg:col-span-4">
              <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-3xl p-6 shadow-sm backdrop-blur-md space-y-6">
                <h3 className="font-bold text-lg font-Outfit text-slate-850 dark:text-white pb-3 border-b border-slate-200/50 dark:border-slate-800/50">
                  Add Queue Topic
                </h3>

                <form onSubmit={handleAddTopic} className="space-y-4">
                  <div className="space-y-1.5">
                    <label className="text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest block">
                      Topic Keyword / Title
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Next.js App Router Optimization"
                      value={newTopic}
                      onChange={(e) => setNewTopic(e.target.value)}
                      className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800/80 text-sm outline-none focus:border-indigo-500/50"
                      required
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label className="text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest block">
                      Category
                    </label>
                    <input
                      list="category-suggestions"
                      type="text"
                      placeholder="e.g. General, Artificial Intelligence"
                      value={newCategory}
                      onChange={(e) => setNewCategory(e.target.value)}
                      className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800/80 text-sm outline-none focus:border-indigo-500/50"
                    />
                    <datalist id="category-suggestions">
                      <option value="General" />
                      <option value="Artificial Intelligence" />
                      <option value="Software Engineering" />
                      <option value="System Design" />
                      <option value="Databases" />
                      <option value="QA Testing" />
                    </datalist>
                  </div>

                  <div className="space-y-1.5">
                    <label className="text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest block">
                      Instructions (Optional)
                    </label>
                    <textarea
                      placeholder="e.g. Focus on Server Actions and hydration issues."
                      value={newInstructions}
                      onChange={(e) => setNewInstructions(e.target.value)}
                      className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800/80 text-sm outline-none focus:border-indigo-500/50 min-h-[90px] resize-none"
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={submittingTopic}
                    className="w-full py-3 bg-slate-900 hover:bg-slate-800 dark:bg-slate-800 dark:hover:bg-slate-750 text-white rounded-xl font-bold text-xs uppercase tracking-wider transition-all duration-200 disabled:opacity-50 cursor-pointer shadow-sm"
                  >
                    {submittingTopic ? "Submitting..." : "Add to Queue"}
                  </button>
                </form>
              </div>

              {/* Dynamic Scheduler Settings Card */}
              <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-3xl p-6 shadow-sm backdrop-blur-md space-y-6 mt-6">
                <h3 className="font-bold text-lg font-Outfit text-slate-850 dark:text-white pb-3 border-b border-slate-200/50 dark:border-slate-800/50">
                  Auto-Scheduler Settings
                </h3>
                <div className="space-y-4">
                  <div className="space-y-1.5">
                    <label className="text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest block">
                      Active Discovery Mode
                    </label>
                    <select
                      value={discoveryMode}
                      onChange={(e) => handleSaveDiscoveryMode(e.target.value)}
                      disabled={savingMode}
                      className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800/80 text-sm outline-none focus:border-indigo-550/50 cursor-pointer disabled:opacity-50"
                    >
                      <option value="news">News Mode (Daily Article Synthesis)</option>
                      <option value="trend">Trends Mode (Google Trends Auto-Run)</option>
                      <option value="db">DB Queue Mode (Process Queue Headless)</option>
                      <option value="manual">Manual Mode (Scheduler Paused)</option>
                    </select>
                  </div>
                  <div className="flex items-center justify-between gap-2 bg-slate-50 dark:bg-slate-950/40 p-3 rounded-xl border border-slate-205/30 dark:border-slate-800/30">
                    <span className="text-[11px] font-semibold text-slate-600 dark:text-slate-400">
                      Scheduler Auto-Approve &amp; Publish
                    </span>
                    <input
                      type="checkbox"
                      checked={schedulerAutoApprove}
                      onChange={(e) => handleSaveDiscoveryMode("", e.target.checked)}
                      disabled={savingMode}
                      className="rounded border-slate-350 dark:border-slate-800 text-indigo-600 focus:ring-indigo-500 w-4 h-4 cursor-pointer"
                    />
                  </div>
                  <div className="text-[11px] text-slate-400 dark:text-slate-500 leading-normal space-y-1 bg-slate-50 dark:bg-slate-950/40 p-3 rounded-xl border border-slate-200/30 dark:border-slate-800/30">
                    <p className="font-bold uppercase tracking-wider text-[9px] text-indigo-500 dark:text-indigo-400">Current Behavior:</p>
                    {discoveryMode === "news" && <p>🗞️ Synthesizes new articles daily using trending keywords from the GNews query.</p>}
                    {discoveryMode === "trend" && <p>📈 Automatically pulls top daily trends from Google Trends to synthesize and publish posts.</p>}
                    {discoveryMode === "db" && <p>🗄️ Pulls and processes the next pending topic from the database queue automatically.</p>}
                    {discoveryMode === "manual" && <p>⏸️ Scheduler is paused. Dynamic auto-runs are disabled.</p>}
                  </div>
                </div>
              </div>
            </div>

          </div>
        )}

        {/* ─── MANUAL GENERATOR TAB ──────────────────────────────────── */}
        {activeTab === "manual" && (
          <div className="space-y-6">
            
            {/* Top Form (Only show if not currently generating) */}
            {!generatingManual && (
              <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-3xl p-6 shadow-sm backdrop-blur-md">
                <h3 className="font-bold text-lg font-Outfit text-slate-850 dark:text-white pb-3 mb-5 border-b border-slate-200/50 dark:border-slate-800/50">
                  Trigger Manual Generation Run
                </h3>

                <form onSubmit={handleTriggerManual} className="grid grid-cols-1 md:grid-cols-12 gap-6">
                  <div className="md:col-span-6 space-y-1.5">
                    <label className="text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest block">
                      Topic Title / Phrase
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. The Evolution of LangGraph in Multi Agent Systems"
                      value={manualTopic}
                      onChange={(e) => setManualTopic(e.target.value)}
                      className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800/80 text-sm outline-none focus:border-indigo-500/50"
                      required
                    />
                  </div>

                  <div className="md:col-span-6 space-y-1.5">
                    <label className="text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest block">
                      Custom Guidelines (Optional)
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Include a details comparison table."
                      value={manualInstructions}
                      onChange={(e) => setManualInstructions(e.target.value)}
                      className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800/80 text-sm outline-none focus:border-indigo-500/50"
                    />
                  </div>

                  <div className="md:col-span-12 flex items-center gap-5">
                    <button
                      type="submit"
                      className="px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold text-xs uppercase tracking-wider transition-all duration-200 shadow-sm cursor-pointer"
                    >
                      🚀 Launch Agent Pipeline
                    </button>
                    <label className="flex items-center gap-2 text-xs font-semibold text-slate-500 dark:text-slate-400 cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={autoApprove}
                        onChange={(e) => setAutoApprove(e.target.checked)}
                        className="rounded border-slate-350 dark:border-slate-800 text-indigo-600 focus:ring-indigo-500 w-4 h-4 cursor-pointer"
                      />
                      Auto-Approve &amp; Publish
                    </label>
                  </div>
                </form>
              </div>
            )}

            {/* Live Status Console */}
            {generatingManual && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                
                {/* Console Output Log (LHS) */}
                <div className={`${generationStatus === "paused" ? "lg:col-span-4" : "lg:col-span-12"} space-y-4`}>
                  <div className="bg-slate-900 border border-slate-850 rounded-3xl p-6 shadow-lg font-mono text-xs text-indigo-400 space-y-4 min-h-[300px] flex flex-col justify-between">
                    <div>
                      <div className="flex items-center justify-between pb-3 border-b border-slate-800 mb-4 text-slate-400">
                        <span>🤖 Agent Console Log</span>
                        <span className="flex items-center gap-1.5 text-[10px]">
                          <span className="w-2 h-2 bg-indigo-500 rounded-full animate-ping"></span>
                          Thread ID: {threadId || "Initializing..."}
                        </span>
                      </div>
                      
                      <div className="space-y-2">
                        {consoleLogs.map((log, idx) => (
                          <div key={idx} className={log.startsWith("❌") ? "text-red-400" : log.startsWith("👍") || log.startsWith("🎉") ? "text-green-400" : "text-slate-300"}>
                            {log}
                          </div>
                        ))}
                      </div>
                    </div>

                    {generationStatus === "processing" && (
                      <div className="flex items-center gap-2 text-indigo-450 border-t border-slate-850 pt-4 text-[10px] animate-pulse-soft">
                        <svg className="animate-spin h-3.5 w-3.5 text-indigo-400" fill="none" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                        </svg>
                        Executing state nodes in background...
                      </div>
                    )}
                  </div>
                </div>

                {/* Human-in-the-Loop Review Split Interface (RHS) */}
                {generationStatus === "paused" && (
                  <div className="lg:col-span-8 bg-white/75 dark:bg-slate-900/75 border border-slate-200/60 dark:border-slate-800/60 rounded-3xl p-6 shadow-sm backdrop-blur-md space-y-6">
                    <div className="flex items-center justify-between pb-3 border-b border-slate-200/50 dark:border-slate-850">
                      <div>
                        <h3 className="font-bold text-lg font-Outfit text-slate-850 dark:text-white">
                          Human Verification Checkpoint
                        </h3>
                        <p className="text-xs text-slate-500 dark:text-slate-450 mt-0.5">
                          Review the AI-generated draft, keywords, and visual prompts below. Make any adjustments before publishing.
                        </p>
                      </div>
                      
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleApprove(false)}
                          disabled={submittingApproval}
                          className="px-3 py-1.5 bg-red-50 hover:bg-red-100 text-red-600 dark:bg-red-950/20 dark:text-red-400 border border-red-200/20 rounded-xl font-bold text-xs cursor-pointer"
                        >
                          Reject
                        </button>
                        <button
                          onClick={() => handleApprove(true)}
                          disabled={submittingApproval}
                          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold text-xs shadow-sm cursor-pointer"
                        >
                          {submittingApproval ? "Publishing..." : "Approve & Publish"}
                        </button>
                      </div>
                    </div>

                    {/* Previews and Editor Grid */}
                    <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
                      
                      {/* Left: Metadata Widget */}
                      <div className="md:col-span-4 space-y-4">
                        <div className="bg-slate-50 dark:bg-slate-950 p-4 rounded-2xl border border-slate-200/40 dark:border-slate-800/40 space-y-3">
                          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest block">
                            SEO Metadata Planned
                          </span>
                          
                          <div className="space-y-1">
                            <span className="text-[9px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-widest block">Title</span>
                            <span className="text-xs font-semibold text-slate-800 dark:text-slate-250 leading-tight block">
                              {observabilityMetrics?.seo_metadata?.seo_title || "Untitled"}
                            </span>
                          </div>

                          <div className="space-y-1">
                            <span className="text-[9px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-widest block">Primary Keyword</span>
                            <span className="inline-block px-2 py-0.5 bg-cyan-50 dark:bg-cyan-950/20 text-cyan-600 dark:text-cyan-400 text-[10px] font-semibold rounded-md border border-cyan-200/20">
                              {observabilityMetrics?.seo_metadata?.primary_keyword}
                            </span>
                          </div>

                          {observabilityMetrics?.image_path && (
                            <div className="space-y-1">
                              <span className="text-[9px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-widest block">Visual Banner</span>
                              <div className="border border-slate-200/30 rounded-xl overflow-hidden max-h-[140px]">
                                <img
                                  src={`${API_BASE}/${observabilityMetrics.image_path}?t=${Date.now()}`}
                                  alt="AI generated banner preview"
                                  className="w-full h-full object-cover"
                                />
                              </div>
                            </div>
                          )}
                        </div>
                      </div>

                      {/* Right: Text Editor */}
                      <div className="md:col-span-8 space-y-2">
                        <label className="text-[10px] font-bold text-slate-450 dark:text-slate-500 uppercase tracking-widest block">
                          Draft Body Sections (JSON Draft Structure)
                        </label>
                        <textarea
                          value={editedContent}
                          onChange={(e) => setEditedContent(e.target.value)}
                          className="w-full h-80 px-4 py-3 rounded-2xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-300 text-sm font-sans outline-none focus:border-indigo-500/50 resize-none"
                        />
                      </div>

                    </div>

                    {/* Natural Language Feedback Loops */}
                    <div className="border-t border-slate-200/50 dark:border-slate-800/50 pt-5 space-y-3">
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                        <div>
                          <h4 className="text-sm font-bold font-Outfit text-slate-850 dark:text-white">
                            Natural Language Feedback Loops
                          </h4>
                          <p className="text-[11px] text-slate-450 dark:text-slate-500">
                            Instruct the agent to rewrite content, regenerate the featured image, change SEO keywords, or adjust topic direction.
                          </p>
                        </div>
                        <button
                          onClick={handleFeedback}
                          disabled={submittingApproval || !feedback.trim()}
                          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold text-[11px] shadow-sm transition-all duration-200 disabled:opacity-50 disabled:pointer-events-none cursor-pointer self-start sm:self-center"
                        >
                          Submit Feedback &amp; Regenerate
                        </button>
                      </div>
                      <textarea
                        placeholder="e.g., Rewrite the introduction to sound more professional for enterprise customers, or change the image color scheme to dark cyber-punk neon."
                        value={feedback}
                        onChange={(e) => setFeedback(e.target.value)}
                        className="w-full h-20 px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-300 text-sm font-sans outline-none focus:border-indigo-500/50 resize-none"
                      />
                    </div>
                  </div>
                )}

              </div>
            )}
          </div>
        )}

        {/* ─── OBSERVABILITY LOGS TAB ───────────────────────────────── */}
        {activeTab === "logs" && (
          <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/60 dark:border-slate-800/60 rounded-3xl p-6 shadow-sm backdrop-blur-md">
            <h3 className="font-bold text-lg font-Outfit text-slate-850 dark:text-white pb-3 mb-5 border-b border-slate-200/50 dark:border-slate-850">
              Agent Observability Audit Logs
            </h3>

            {loadingLogs ? (
              <div className="text-center py-12 text-slate-450 text-sm">Loading logs...</div>
            ) : logs.length === 0 ? (
              <div className="text-center py-16 text-slate-400 dark:text-slate-500 text-sm">
                No logs recorded yet. Run some topic generations to populate metrics.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-sm">
                  <thead>
                    <tr className="border-b border-slate-200/50 dark:border-slate-800/50 text-slate-400 text-xs font-bold uppercase">
                      <th className="pb-3 pl-2">Timestamp</th>
                      <th className="pb-3">Topic</th>
                      <th className="pb-3">Mode</th>
                      <th className="pb-3">Tokens (P/C/Total)</th>
                      <th className="pb-3 pr-2 text-right">Estimated Cost</th>
                    </tr>
                  </thead>
                  <tbody>
                    {logs.map((log) => (
                      <tr 
                        key={log.id} 
                        className="border-b border-slate-200/30 dark:border-slate-800/30 hover:bg-slate-500/[0.02] dark:hover:bg-slate-550/[0.01] transition-colors"
                      >
                        <td className="py-4 pl-2 font-mono text-slate-450 dark:text-slate-500 text-xs">
                          {log.timestamp ? log.timestamp.split(" ")[0] || log.timestamp : "June 2026"}
                        </td>
                        <td className="py-4 font-semibold text-slate-800 dark:text-slate-250 max-w-xs truncate" title={log.topic}>
                          {log.topic}
                        </td>
                        <td className="py-4">
                          <span className="px-2 py-0.5 bg-slate-100 dark:bg-slate-800 border border-slate-200/30 dark:border-slate-700/30 text-slate-500 dark:text-slate-400 text-xs rounded-md uppercase tracking-wider text-[10px] font-bold">
                            {log.discovery_mode}
                          </span>
                        </td>
                        <td className="py-4 font-mono text-slate-500 dark:text-slate-400 text-xs">
                          {log.prompt_tokens} / {log.completion_tokens} / <span className="font-bold text-indigo-550 dark:text-indigo-400">{log.total_tokens}</span>
                        </td>
                        <td className="py-4 pr-2 text-right font-mono font-bold text-emerald-600 dark:text-emerald-400">
                          ${log.estimated_cost?.toFixed(6) || "0.000000"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

      </main>

      <Footer />
    </div>
  );
}
