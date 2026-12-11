import React, { useEffect, useState } from "react";
import {
  BookOpen,
  Calendar,
  CheckCircle2,
  Cpu,
  FileUp,
  GraduationCap,
  Laptop,
  Mic,
  Smartphone,
  Sparkles,
  Zap,
} from "lucide-react";
import { apiFetch } from "./demoApi";

export default function App() {
  const [tab, setTab] = useState("office-kit");
  const [wsConnected, setWsConnected] = useState(false);
  const [health, setHealth] = useState(null);
  const [lectures, setLectures] = useState([]);
  const [confusions, setConfusions] = useState([]);
  const [schedule, setSchedule] = useState({ strategy_summary: "", daily_plan: [] });
  const [liveToast, setLiveToast] = useState("");

  // Phone Simulator State
  const [dndOn, setDndOn] = useState(true);
  const [simSubject, setSimSubject] = useState("DBMS");
  const [simTranscript, setSimTranscript] = useState(
    "Aaj B+ Tree indexing aur BCNF normalization samjhenge. Leaf nodes linked hote hain so range queries fast hoti hain."
  );
  const [simBoard, setSimBoard] = useState("B+ Tree: Internal = Keys | Leaf = Keys + Data Pointers");
  const [catchUpResult, setCatchUpResult] = useState(null);
  const [quizAnswers, setQuizAnswers] = useState({});

  // PDF & Tutor State
  const [pdfSubject, setPdfSubject] = useState("DBMS");
  const [pdfStatus, setPdfStatus] = useState("");
  const [tutorQuery, setTutorQuery] = useState("Explain B+ Tree indexing");
  const [tutorStyle, setTutorStyle] = useState("hinglish");
  const [tutorReply, setTutorReply] = useState(null);
  const [tutorQuizChoice, setTutorQuizChoice] = useState(null);

  const refreshAll = async () => {
    try {
      const [h, l, c, s] = await Promise.all([
        apiFetch("/api/health"),
        apiFetch("/api/lectures"),
        apiFetch("/api/confusion"),
        apiFetch("/api/schedule/latest"),
      ]);
      setHealth(h);
      setLectures(l);
      setConfusions(c);
      if (s?.plan) setSchedule(s.plan);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    refreshAll();
    if (window.location.hostname.includes("github.io")) {
      return;
    }
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/office-kit`);
    ws.onopen = () => setWsConnected(true);
    ws.onclose = () => setWsConnected(false);
    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        setLiveToast(`Office Kit Sync: ${msg.event.replace("_", " ")}`);
        refreshAll();
        setTimeout(() => setLiveToast(""), 3500);
      } catch {
        // ignore
      }
    };
    return () => ws.close();
  }, []);

  const seedDemo = async () => {
    await apiFetch("/api/demo/seed", { method: "POST" });
    await refreshAll();
  };

  const handleCaptureOffline = async () => {
    await apiFetch("/api/lectures/capture", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mode: "offline",
        subject: simSubject,
        transcript: simTranscript,
        board_ocr: simBoard,
        language_hint: "Hinglish",
        confusion_timestamps: ["12:30"],
      }),
    });
    await refreshAll();
  };

  const handleMarkConfusion = async () => {
    await apiFetch("/api/confusion", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        subject: simSubject,
        topic: `${simSubject} — Live Doubt`,
        timestamp_label: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        note: "Tagged from Floating Smart Pill",
      }),
    });
    await refreshAll();
  };

  const handleCatchMeUp = async () => {
    const data = await apiFetch("/api/overlay/catch-me-up", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        subject: simSubject,
        recent_transcript: simTranscript,
        slide_ocr: simBoard,
        platform: "YouTube / Google Meet",
      }),
    });
    setCatchUpResult(data);
    setQuizAnswers({});
  };

  const handleResolveConfusion = async (id, current) => {
    await apiFetch(`/api/confusion/${id}/resolve?resolved=${!current}`, { method: "PATCH" });
    await refreshAll();
  };

  const handleGenerateSchedule = async () => {
    const data = await apiFetch("/api/schedule/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        daily_hours: 3.5,
        exams: [
          {
            subject: simSubject || "DBMS",
            exam_date: "2026-12-18",
            syllabus_topics: ["B+ Tree Indexing", "BCNF Normalization", "ACID Properties"],
          },
          {
            subject: "Operating Systems",
            exam_date: "2026-12-21",
            syllabus_topics: ["Deadlock Prevention", "Virtual Memory Paging"],
          },
        ],
      }),
    });
    if (data?.plan) setSchedule(data.plan);
  };

  const handlePdfUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("subject", pdfSubject);
    form.append("file", file);
    setPdfStatus("Indexing PDF...");
    const data = await apiFetch("/api/rag/upload-pdf", { method: "POST", body: form });
    setPdfStatus(`Indexed ${data.chunks_indexed ?? 0} chunks from ${data.filename}`);
    await refreshAll();
  };

  const handleAskTutor = async () => {
    setTutorQuizChoice(null);
    const data = await apiFetch("/api/tutor/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: tutorQuery,
        subject: pdfSubject,
        style: tutorStyle,
        include_drill: true,
      }),
    });
    setTutorReply(data);
  };

  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <Zap size={26} color="#f59e0b" />
          <div>
            <div style={{ fontSize: 20, fontWeight: 800 }}>ClassMode AI — iQOO Office Kit</div>
            <div style={{ fontSize: 12, color: "var(--muted)" }}>
              OS-Level Classroom & Exam Co-Pilot • Phone-to-Laptop Sync
            </div>
          </div>
          <span className="badge">iQOO Hackathon</span>
        </div>

        <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
          {liveToast && (
            <span className="status-pill" style={{ borderColor: "var(--emerald)", color: "var(--emerald)" }}>
              {liveToast}
            </span>
          )}
          <span className="status-pill">
            <span className="dot" style={{ background: wsConnected || health?.mode === "static-demo" ? "var(--emerald)" : "var(--rose)" }} />
            {wsConnected ? "Office Kit Live" : health?.mode === "static-demo" ? "Interactive Demo Mode" : "Connecting..."}
          </span>
          <span className="status-pill">
            RAG Chunks: {health?.rag_chunks ?? 0} • Confused: {health?.open_confusions ?? 0}
          </span>
          <button className="btn btn-amber" onClick={seedDemo}>
            <Sparkles size={15} /> Load Demo Data
          </button>
        </div>
      </header>

      <nav className="tabs">
        <button className={`tab-btn ${tab === "office-kit" ? "active" : ""}`} onClick={() => setTab("office-kit")}>
          <Laptop size={16} /> Office Kit Notes & Confusions
        </button>
        <button className={`tab-btn ${tab === "phone-sim" ? "active" : ""}`} onClick={() => setTab("phone-sim")}>
          <Smartphone size={16} /> Phone OS Simulator (Tile + Pill)
        </button>
        <button className={`tab-btn ${tab === "planner" ? "active" : ""}`} onClick={() => setTab("planner")}>
          <Calendar size={16} /> Exam Scheduler
        </button>
        <button className={`tab-btn ${tab === "tutor" ? "active" : ""}`} onClick={() => setTab("tutor")}>
          <GraduationCap size={16} /> PDF RAG & AI Tutor
        </button>
      </nav>

      {tab === "office-kit" && (
        <div className="grid-2">
          <div className="card">
            <h3><BookOpen size={18} color="#38bdf8" /> Synced Classroom Notes ({lectures.length})</h3>
            {lectures.length === 0 ? (
              <p style={{ color: "var(--muted)" }}>No lectures captured yet. Click "Load Demo Data" or use the Phone OS Simulator.</p>
            ) : (
              lectures.map((lec) => (
                <div className="item-box" key={lec.id}>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                    <strong>{lec.title}</strong>
                    <span className="tag tag-med">{lec.mode.toUpperCase()}</span>
                  </div>
                  <ul style={{ margin: "6px 0", paddingLeft: 18, color: "#cbd5e1", fontSize: 13.5 }}>
                    {(lec.summary?.key_points || []).map((kp, i) => (
                      <li key={i}>{kp}</li>
                    ))}
                  </ul>
                  {lec.board_ocr && (
                    <div style={{ fontSize: 12, color: "var(--amber)", marginTop: 6 }}>
                      Board OCR: {lec.board_ocr}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          <div className="card">
            <h3><Cpu size={18} color="#f59e0b" /> "Mark Confusion" Bookmarks ({confusions.length})</h3>
            {confusions.length === 0 ? (
              <p style={{ color: "var(--muted)" }}>No confusion bookmarks yet.</p>
            ) : (
              confusions.map((c) => (
                <div className="item-box" key={c.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                  <div>
                    <div style={{ fontWeight: 700 }}>{c.topic}</div>
                    <div style={{ fontSize: 12, color: "var(--muted)" }}>
                      {c.subject} • @{c.timestamp_label} • {c.note}
                    </div>
                  </div>
                  <button
                    className={`btn ${c.resolved ? "btn-ghost" : "btn-emerald"}`}
                    onClick={() => handleResolveConfusion(c.id, Boolean(c.resolved))}
                  >
                    <CheckCircle2 size={14} /> {c.resolved ? "Resolved" : "Mark Done"}
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {tab === "phone-sim" && (
        <div className="grid-2">
          <div className="phone-frame">
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, color: "var(--muted)", marginBottom: 10 }}>
              <span>iQOO OS • Quick Settings</span>
              <span>{dndOn ? "DND ON" : "DND OFF"}</span>
            </div>

            <button
              className="btn btn-amber"
              style={{ width: "100%", justifyContent: "center", marginBottom: 12 }}
              onClick={() => setDndOn(!dndOn)}
            >
              <Zap size={16} /> Quick Tile: ClassMode AI ({dndOn ? "ACTIVE" : "OFF"})
            </button>

            <div className="floating-pill">
              <span style={{ fontSize: 12, fontWeight: 700, color: "var(--cyan)" }}>Smart Pill</span>
              <div style={{ display: "flex", gap: 6 }}>
                <button className="btn btn-cyan" style={{ padding: "6px 10px", fontSize: 12 }} onClick={handleCatchMeUp}>
                  Catch Me Up
                </button>
                <button className="btn btn-amber" style={{ padding: "6px 10px", fontSize: 12 }} onClick={handleMarkConfusion}>
                  Mark Confusion
                </button>
              </div>
            </div>

            <label>Subject</label>
            <input value={simSubject} onChange={(e) => setSimSubject(e.target.value)} />

            <label>Room / Online Audio (Hinglish)</label>
            <textarea value={simTranscript} onChange={(e) => setSimTranscript(e.target.value)} />

            <label>On-Device ML Kit Whiteboard / Slide OCR</label>
            <input value={simBoard} onChange={(e) => setSimBoard(e.target.value)} />

            <button className="btn btn-emerald" style={{ width: "100%", justifyContent: "center" }} onClick={handleCaptureOffline}>
              <Mic size={16} /> Capture & Sync to Office Kit
            </button>
          </div>

          <div className="card">
            <h3><Sparkles size={18} color="#38bdf8" /> Online Overlay: "Catch Me Up" + 2-Q Check</h3>
            {!catchUpResult ? (
              <p style={{ color: "var(--muted)" }}>
                Tap <strong>Catch Me Up</strong> on the Floating Smart Pill to summarize the last 2 minutes and run a 2-question active recall check.
              </p>
            ) : (
              <div>
                <div className="item-box">
                  <strong>30-Sec Summary</strong>
                  <ul style={{ margin: "6px 0", paddingLeft: 18 }}>
                    {catchUpResult.summary_bullets.map((b, i) => (
                      <li key={i}>{b}</li>
                    ))}
                  </ul>
                </div>

                {catchUpResult.concept_check.map((q, qi) => (
                  <div className="item-box" key={qi}>
                    <div style={{ fontWeight: 700, marginBottom: 8 }}>Q{qi + 1}: {q.question}</div>
                    {q.options.map((opt, oi) => {
                      const picked = quizAnswers[qi];
                      const isCorrect = oi === q.correct_index;
                      let bg = "var(--surface)";
                      if (picked !== undefined) {
                        if (isCorrect) bg = "rgba(16, 185, 129, 0.25)";
                        else if (picked === oi) bg = "rgba(244, 63, 94, 0.25)";
                      }
                      return (
                        <button
                          key={oi}
                          className="btn btn-ghost"
                          style={{ width: "100%", justifyContent: "flex-start", marginBottom: 6, background: bg }}
                          onClick={() => setQuizAnswers({ ...quizAnswers, [qi]: oi })}
                        >
                          {opt}
                        </button>
                      );
                    })}
                    {quizAnswers[qi] !== undefined && (
                      <div style={{ fontSize: 12, color: "var(--emerald)", marginTop: 4 }}>{q.explanation}</div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "planner" && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
            <h3 style={{ margin: 0 }}><Calendar size={18} color="#f59e0b" /> Adaptive Exam Scheduler</h3>
            <button className="btn btn-amber" onClick={handleGenerateSchedule}>
              Generate / Refresh Timetable
            </button>
          </div>
          <p style={{ color: "var(--muted)", marginTop: 0 }}>{schedule.strategy_summary}</p>
          <div className="grid-2">
            {(schedule.daily_plan || []).map((slot, idx) => (
              <div className="item-box" key={idx}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                  <strong>{slot.day_slot} • {slot.subject}</strong>
                  <span className={`tag ${slot.priority === "HIGH" ? "tag-high" : "tag-med"}`}>
                    {slot.priority} {slot.is_confused_topic ? "• CONFUSED TOPIC" : ""}
                  </span>
                </div>
                <div style={{ fontSize: 15, fontWeight: 600, marginBottom: 4 }}>{slot.focus_topic}</div>
                <div style={{ fontSize: 12, color: "var(--muted)" }}>
                  {slot.hours} hrs • Exam: {slot.exam_date} • {slot.os_focus_alert}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "tutor" && (
        <div className="grid-2">
          <div className="card">
            <h3><FileUp size={18} color="#10b981" /> Upload Syllabus PDF to RAG</h3>
            <label>Subject</label>
            <input value={pdfSubject} onChange={(e) => setPdfSubject(e.target.value)} />
            <label>Choose PDF</label>
            <input type="file" accept=".pdf" onChange={handlePdfUpload} />
            {pdfStatus && <div className="tag tag-ok">{pdfStatus}</div>}

            <hr style={{ borderColor: "var(--border)", margin: "18px 0" }} />

            <h3><GraduationCap size={18} color="#38bdf8" /> Ask Grounded AI Exam Tutor</h3>
            <label>Explanation Style</label>
            <select value={tutorStyle} onChange={(e) => setTutorStyle(e.target.value)}>
              <option value="hinglish">Hinglish (Friendly Senior)</option>
              <option value="eli5">ELI5 (Simple Analogies)</option>
              <option value="standard">Standard Exam Answer</option>
            </select>
            <label>Your Doubt / Weak Topic</label>
            <input value={tutorQuery} onChange={(e) => setTutorQuery(e.target.value)} />
            <button className="btn btn-cyan" onClick={handleAskTutor}>Ask Tutor</button>
          </div>

          <div className="card">
            <h3><Sparkles size={18} color="#f59e0b" /> Tutor Response & Oral/MCQ Drill</h3>
            {!tutorReply ? (
              <p style={{ color: "var(--muted)" }}>Ask a question grounded strictly in your uploaded PDFs and captured lectures.</p>
            ) : (
              <div>
                <div className="item-box">
                  <div style={{ lineHeight: 1.55 }}>{tutorReply.answer}</div>
                </div>
                {tutorReply.oral_prompt && (
                  <div className="item-box">
                    <strong style={{ color: "var(--amber)" }}>Oral Practice Prompt:</strong>
                    <div style={{ marginTop: 4, fontSize: 13.5 }}>{tutorReply.oral_prompt}</div>
                  </div>
                )}
                {tutorReply.mcq && (
                  <div className="item-box">
                    <div style={{ fontWeight: 700, marginBottom: 8 }}>{tutorReply.mcq.question}</div>
                    {tutorReply.mcq.options.map((opt, idx) => {
                      let bg = "var(--surface)";
                      if (tutorQuizChoice !== null) {
                        if (idx === tutorReply.mcq.correct_index) bg = "rgba(16, 185, 129, 0.25)";
                        else if (idx === tutorQuizChoice) bg = "rgba(244, 63, 94, 0.25)";
                      }
                      return (
                        <button
                          key={idx}
                          className="btn btn-ghost"
                          style={{ width: "100%", justifyContent: "flex-start", marginBottom: 6, background: bg }}
                          onClick={() => setTutorQuizChoice(idx)}
                        >
                          {opt}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
