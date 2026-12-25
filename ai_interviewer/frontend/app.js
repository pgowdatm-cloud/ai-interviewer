const state = {
  sessionId: null,
  mode: "text",
  questionNumber: 1,
};

document.getElementById("account-logout").addEventListener("click", async () => {
  try {
    await fetch("/api/auth/logout", { method: "POST" });
  } finally {
    window.location.href = "/";
  }
});

function showScreen(id) {
  document.querySelectorAll(".screen").forEach((screen) => screen.classList.remove("active"));
  document.getElementById(id).classList.add("active");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function toast(message) {
  const element = document.getElementById("toast");
  element.textContent = message;
  element.classList.add("show");
  window.setTimeout(() => element.classList.remove("show"), 5000);
}

async function api(url, options = {}) {
  const response = await fetch(url, options);
  let data = {};
  try {
    data = await response.json();
  } catch (_) {
    data = {};
  }
  if (!response.ok) {
    throw new Error(data.detail || "Request failed. Please try again.");
  }
  return data;
}

document.getElementById("candidate-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const submit = event.currentTarget.querySelector("button");
  submit.disabled = true;
  try {
    const payload = {
      candidate_name: document.getElementById("candidate-name").value,
      target_role: document.getElementById("target-role").value,
    };
    document.getElementById("account-name").textContent = payload.candidate_name;
    const data = await api("/api/sessions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    state.sessionId = data.session_id;
    showScreen("resume");
  } catch (error) {
    toast(error.message);
  } finally {
    submit.disabled = false;
  }
});

document.getElementById("resume-file").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  const status = document.getElementById("upload-status");
  status.textContent = "Parsing resume...";
  const form = new FormData();
  form.append("file", file);
  try {
    const data = await api(`/api/sessions/${state.sessionId}/resume`, {
      method: "POST",
      body: form,
    });
    status.textContent = `${file.name} processed successfully`;
    const summary = document.getElementById("resume-summary");
    summary.textContent = data.summary || "Resume summary is ready.";
    summary.classList.remove("hidden");
    document.getElementById("resume-continue").disabled = false;
  } catch (error) {
    status.textContent = "";
    toast(error.message);
  }
});

document.getElementById("resume-continue").addEventListener("click", () => showScreen("mode"));

document.querySelectorAll(".mode-card").forEach((card) => {
  card.addEventListener("click", () => {
    document.querySelectorAll(".mode-card").forEach((item) => item.classList.remove("selected"));
    card.classList.add("selected");
    state.mode = card.dataset.mode;
  });
});

document.getElementById("start-interview").addEventListener("click", async (event) => {
  event.currentTarget.disabled = true;
  try {
    const data = await api(`/api/sessions/${state.sessionId}/interview/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: state.mode }),
    });
    state.questionNumber = data.question_number;
    showScreen("interview");
    document.getElementById("interview-mode-label").textContent =
      state.mode === "video" ? "Video mode" : "Text mode";
    addPriyaMessage(data.question);
  } catch (error) {
    if (state.mode === "video") {
      state.mode = "text";
      document.querySelector('[data-mode="text"]').classList.add("selected");
      document.querySelector('[data-mode="video"]').classList.remove("selected");
      toast(`${error.message} Falling back to text mode.`);
      try {
        const data = await api(`/api/sessions/${state.sessionId}/interview/start`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mode: "text" }),
        });
        state.questionNumber = data.question_number;
        showScreen("interview");
        document.getElementById("interview-mode-label").textContent = "Text mode";
        addPriyaMessage(data.question);
      } catch (fallbackError) {
        toast(fallbackError.message);
      }
    } else {
      toast(error.message);
    }
  } finally {
    event.currentTarget.disabled = false;
  }
});

function addMessage(speaker, text) {
  const transcript = document.getElementById("chat-transcript");
  const message = document.createElement("div");
  message.className = `message ${speaker}`;
  message.textContent = text;
  transcript.appendChild(message);
  transcript.scrollTop = transcript.scrollHeight;
}

function priyaTyping() {
  const transcript = document.getElementById("chat-transcript");
  const typing = document.createElement("div");
  typing.className = "typing-indicator";
  typing.innerHTML = '<span class="typing-avatar">P</span><div><strong>Priya</strong><span>is typing</span><i></i><i></i><i></i></div>';
  transcript.appendChild(typing);
  transcript.scrollTop = transcript.scrollHeight;
  return typing;
}

async function addPriyaMessage(text) {
  const typing = priyaTyping();
  await new Promise((resolve) => window.setTimeout(resolve, 1400 + Math.random() * 600));
  typing.remove();
  addMessage("interviewer", text);
}

document.getElementById("answer-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = document.getElementById("answer-input");
  const answer = input.value.trim();
  if (!answer) return;
  const submit = document.getElementById("answer-submit");
  submit.disabled = true;
  addMessage("candidate", answer);
  input.value = "";
  try {
    const data = await api(`/api/sessions/${state.sessionId}/interview/message`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answer }),
    });
    state.questionNumber = data.question_number;
    document.getElementById("progress").textContent = `Question ${state.questionNumber} of 8`;
    addPriyaMessage(data.interviewer_message);
  } catch (error) {
    toast(error.message);
  } finally {
    submit.disabled = false;
  }
});

async function finishInterview() {
  try {
    await api(`/api/sessions/${state.sessionId}/interview/end`, { method: "POST" });
    const result = await api(`/api/sessions/${state.sessionId}/result`);
    renderResults(result);
  } catch (error) {
    toast(error.message);
  }
}

document.getElementById("end-interview").addEventListener("click", finishInterview);

function renderResults(result) {
  showScreen("results");
  document.getElementById("result-name").textContent = `${result.candidate_name}'s results`;
  document.getElementById("result-role").textContent = `${result.target_role} · ${result.interview_mode} interview`;
  document.getElementById("overall-score").textContent = Math.round(result.overall_score);

  const labels = {
    technical_knowledge: "Technical knowledge",
    communication: "Communication",
    problem_solving: "Problem-solving",
    resume_project_understanding: "Resume / projects",
    professionalism: "Professionalism",
  };
  const categoryScores = document.getElementById("category-scores");
  categoryScores.innerHTML = "";
  Object.entries(result.category_scores).forEach(([key, score]) => {
    const row = document.createElement("div");
    row.className = "category-row";
    row.innerHTML = `<span>${labels[key] || key}</span><div class="bar"><span style="width:${score * 20}%"></span></div><strong>${score}/5</strong>`;
    categoryScores.appendChild(row);
  });

  ["strengths", "improvements", "recommended_topics"].forEach((key) => {
    const target = document.getElementById(key === "recommended_topics" ? "recommendations" : key);
    target.innerHTML = "";
    (result[key] || []).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      target.appendChild(li);
    });
  });
}

document.getElementById("restart").addEventListener("click", () => window.location.reload());
