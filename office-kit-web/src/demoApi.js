// Client-side demo fallback so the GitHub Pages live demo works 100% interactively
// even when the local FastAPI backend isn't running.

const state = {
  lectures: [],
  confusions: [],
  ragChunks: [
    {
      source_type: "lecture",
      source_name: "DBMS: B+ Tree & BCNF",
      subject: "DBMS",
      content:
        "B+ Tree stores all data pointers in leaf nodes linked together for fast range queries. BCNF requires every determinant to be a super key."
    }
  ],
  schedule: {
    strategy_summary: "Click 'Load Demo Data' or 'Generate / Refresh Timetable' to build your adaptive exam plan.",
    daily_plan: []
  }
};

export async function apiFetch(path, options = {}) {
  try {
    const res = await fetch(path, options);
    const ct = res.headers.get("content-type") || "";
    if (!res.ok || !ct.includes("application/json")) {
      throw new Error("Static host fallback");
    }
    return await res.json();
  } catch {
    return handleFallback(path, options);
  }
}

function handleFallback(path, options) {
  const method = (options.method || "GET").toUpperCase();
  const body =
    options.body && typeof options.body === "string"
      ? JSON.parse(options.body)
      : {};

  if (path === "/api/health") {
    return {
      status: "ok",
      mode: "static-demo",
      lectures_count: state.lectures.length,
      open_confusions: state.confusions.filter((c) => !c.resolved).length,
      rag_chunks: state.ragChunks.length
    };
  }

  if (path === "/api/lectures") return [...state.lectures];
  if (path === "/api/confusion") return [...state.confusions];
  if (path === "/api/schedule/latest") return { id: 1, plan: state.schedule };

  if (path === "/api/demo/seed" && method === "POST") {
    if (state.lectures.length === 0) {
      state.lectures.unshift({
        id: Date.now(),
        mode: "offline",
        subject: "DBMS",
        title: "DBMS: B+ Tree & BCNF Normalization",
        board_ocr: "B+ Tree: Internal = Keys | Leaf = Keys + Data Pointers (Linked)\nBCNF: For X -> Y, X must be Super Key",
        summary: {
          key_points: [
            "B+ Tree stores data pointers only at leaf nodes, enabling fast O(log n) lookup and range scans.",
            "Leaf nodes form a linked list for sequential traversal.",
            "BCNF ensures every non-trivial functional dependency X -> Y has X as a Super Key."
          ]
        }
      });
      state.confusions.unshift({
        id: Date.now() + 1,
        subject: "DBMS",
        topic: "BCNF vs 3NF Edge Cases",
        timestamp_label: "14:20",
        note: "Marked via ClassMode OS trigger",
        resolved: 0
      });
      state.schedule = buildSchedule("DBMS", 3.5);
    }
    return { seeded: true };
  }

  if (path === "/api/lectures/capture" && method === "POST") {
    const id = Date.now();
    const lec = {
      id,
      mode: body.mode || "offline",
      subject: body.subject || "General",
      title: `${body.subject || "Class"}: Captured Notes`,
      board_ocr: body.board_ocr || "",
      summary: {
        key_points: (body.transcript || "")
          .split(/(?<=[.!?])\s+/)
          .filter(Boolean)
          .slice(0, 4)
      }
    };
    state.lectures.unshift(lec);
    state.ragChunks.push({
      source_type: "lecture",
      source_name: lec.title,
      subject: lec.subject,
      content: `${body.transcript} ${body.board_ocr || ""}`
    });
    return lec;
  }

  if (path === "/api/confusion" && method === "POST") {
    const item = {
      id: Date.now(),
      subject: body.subject || "General",
      topic: body.topic || "Live Doubt",
      timestamp_label: body.timestamp_label || "Live",
      note: body.note || "Tagged from Floating Smart Pill",
      resolved: 0
    };
    state.confusions.unshift(item);
    return item;
  }

  if (path.startsWith("/api/confusion/") && path.includes("/resolve")) {
    const id = Number(path.split("/")[3]);
    const resolved = path.includes("resolved=true");
    state.confusions = state.confusions.map((c) =>
      c.id === id ? { ...c, resolved: resolved ? 1 : 0 } : c
    );
    return { id, resolved };
  }

  if (path === "/api/overlay/catch-me-up" && method === "POST") {
    const subj = body.subject || "Live Class";
    return {
      summary_bullets: [
        `Captured key ${subj} concepts from recent lecture audio.`,
        body.slide_ocr ? `Slide OCR: ${body.slide_ocr}` : `Active ${body.platform || "online"} session synced.`,
        "Ready for 2-question active recall check."
      ],
      concept_check: [
        {
          question: `What is the core takeaway from this ${subj} segment?`,
          options: [
            body.slide_ocr ? body.slide_ocr.slice(0, 60) : `${subj} core mechanism`,
            "Unrelated legacy protocol",
            "Manual hardware reset",
            "None of the above"
          ],
          correct_index: 0,
          explanation: `Directly captured from your ${subj} slide & audio.`
        },
        {
          question: "How does ClassMode AI help when a live concept feels unclear?",
          options: [
            "Ignore it until exam day",
            "Tap 'Mark Confusion' so the Exam Scheduler prioritizes it",
            "Close the lecture without saving",
            "Skip syllabus PDFs"
          ],
          correct_index: 1,
          explanation: "Marking confusion tags the topic for your adaptive timetable and ELI5 Tutor."
        }
      ]
    };
  }

  if (path === "/api/schedule/generate" && method === "POST") {
    state.schedule = buildSchedule(body.exams?.[0]?.subject || "DBMS", body.daily_hours || 3.5);
    return { id: Date.now(), plan: state.schedule };
  }

  if (path === "/api/rag/upload-pdf" && method === "POST") {
    const subject = options.body?.get?.("subject") || "Syllabus";
    const file = options.body?.get?.("file");
    const name = file?.name || "syllabus.pdf";
    state.ragChunks.push({
      source_type: "pdf",
      source_name: name,
      subject,
      content: `Indexed syllabus material from ${name} for ${subject}.`
    });
    return { filename: name, subject, chunks_indexed: 3 };
  }

  if (path === "/api/tutor/ask" && method === "POST") {
    const q = body.question || "Topic";
    const style = body.style || "hinglish";
    const match = state.ragChunks.find((c) =>
      c.subject.toLowerCase().includes((body.subject || "").toLowerCase())
    ) || state.ragChunks[0];

    const answer =
      style === "hinglish"
        ? `Simple Hinglish mein samjho (${match.source_name} ke basis par): ${match.content} Exam mein definition ke saath ek crisp example zaroor likhna.`
        : style === "eli5"
        ? `Think of it simply (from ${match.source_name}): ${match.content} Imagine organizing data into neat labeled folders so you find anything in 2 hops!`
        : `Grounded in ${match.source_name}: ${match.content}`;

    return {
      answer,
      oral_prompt: `Explain '${q}' aloud in 30 seconds using one example from ${match.source_name}.`,
      mcq: {
        question: `According to ${match.source_name}, which statement is accurate for '${q}'?`,
        options: [
          match.content.slice(0, 72) + "...",
          "It bypasses all syllabus constraints",
          "It only works without indexing",
          "None of the above"
        ],
        correct_index: 0,
        explanation: `Grounded in ${match.source_name}.`
      }
    };
  }

  return {};
}

function buildSchedule(primarySubject, hours) {
  const open = state.confusions.filter((c) => !c.resolved);
  const plan = open.map((c, idx) => ({
    day_slot: `Day ${idx + 1}`,
    exam_date: "2026-12-18",
    subject: c.subject,
    focus_topic: c.topic,
    hours: Math.min(hours, 2.0),
    priority: "HIGH",
    is_confused_topic: true,
    os_focus_alert: "19:00 Auto-DND ClassMode Revision"
  }));

  plan.push(
    {
      day_slot: `Day ${plan.length + 1}`,
      exam_date: "2026-12-18",
      subject: primarySubject,
      focus_topic: "B+ Tree Indexing & Range Scans",
      hours: 1.5,
      priority: "HIGH",
      is_confused_topic: false,
      os_focus_alert: "19:00 Auto-DND ClassMode Revision"
    },
    {
      day_slot: `Day ${plan.length + 2}`,
      exam_date: "2026-12-21",
      subject: "Operating Systems",
      focus_topic: "Deadlock Prevention & Virtual Memory",
      hours: 1.5,
      priority: "MEDIUM",
      is_confused_topic: false,
      os_focus_alert: "19:00 Auto-DND ClassMode Revision"
    }
  );

  return {
    strategy_summary: `Prioritized ${open.length} 'Mark Confusion' topic(s) at ${hours} hrs/day.`,
    daily_plan: plan
  };
}
