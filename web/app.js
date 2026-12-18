/* Frontend aplikasi web Kubo terhubung ke backend Flask */

const API_BASE = "/api";

const state = {
  currentPage: "dashboard",
  taskFilter: "semua",
  chart: null,
  activeSession: null,
  timerInterval: null,
  pollInterval: null,
};

async function apiFetch(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || "Terjadi kesalahan koneksi");
  }
  return data;
}

function formatTimeShort(isoStr) {
  if (!isoStr) return "Belum ada data";
  const d = new Date(isoStr);
  if (Number.isNaN(d.getTime())) return isoStr;
  return `Diperbarui ${d.toLocaleTimeString("id-ID", {
    hour: "2-digit",
    minute: "2-digit",
  })}`;
}

function formatDateTime(isoStr) {
  if (!isoStr) return "-";
  const d = new Date(isoStr);
  if (Number.isNaN(d.getTime())) return isoStr;
  return d.toLocaleString("id-ID", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/* Autentikasi sederhana (demo lokal) */
function initAuth() {
  const loginView = document.getElementById("login-view");
  const appShell = document.getElementById("app-shell");
  const isLoggedIn = sessionStorage.getItem("kubo_logged_in") === "true";

  if (isLoggedIn) {
    loginView.classList.add("hidden");
    appShell.classList.remove("hidden");
    startApp();
  }

  document.getElementById("login-form").addEventListener("submit", (e) => {
    e.preventDefault();
    sessionStorage.setItem("kubo_logged_in", "true");
    loginView.classList.add("hidden");
    appShell.classList.remove("hidden");
    startApp();
  });

  document.getElementById("logout-btn").addEventListener("click", () => {
    sessionStorage.removeItem("kubo_logged_in");
    if (state.pollInterval) clearInterval(state.pollInterval);
    appShell.classList.add("hidden");
    loginView.classList.remove("hidden");
  });
}

/* Navigasi Halaman */
function switchPage(page) {
  state.currentPage = page;
  document.querySelectorAll(".page").forEach((el) => el.classList.add("hidden"));
  document.getElementById(`page-${page}`).classList.remove("hidden");
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.page === page);
  });

  if (page === "dashboard") refreshDashboard();
  if (page === "tugas") loadTasks();
  if (page === "riwayat") loadHistory();
  if (page === "pengaturan") loadSettings();
}

function initNavigation() {
  document.querySelectorAll("[data-page]").forEach((el) => {
    el.addEventListener("click", (e) => {
      e.preventDefault();
      switchPage(el.dataset.page);
    });
  });
}

/* Dashboard: Sensor, Chart.js, Aktuator, Pomodoro, OLED */
function initChart() {
  const ctx = document.getElementById("sensor-chart");
  if (!ctx || typeof Chart === "undefined") return;
  state.chart = new Chart(ctx, {
    type: "line",
    data: {
      labels: [],
      datasets: [
        {
          label: "Suhu (°C)",
          data: [],
          borderColor: "#B57A4E",
          backgroundColor: "rgba(181, 122, 78, 0.12)",
          borderWidth: 2,
          tension: 0.3,
        },
        {
          label: "Kelembapan (%)",
          data: [],
          borderColor: "#A7D8FF",
          backgroundColor: "rgba(167, 216, 255, 0.2)",
          borderWidth: 2,
          tension: 0.3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: false },
      },
    },
  });
}

async function refreshDashboard() {
  try {
    const [robotStatus, sensorData, actuatorData, taskData, sessionData] =
      await Promise.all([
        apiFetch("/robot/status"),
        apiFetch("/sensor?limit=15"),
        apiFetch("/aktuator"),
        apiFetch("/tugas?status=belum"),
        apiFetch("/sesi-belajar?limit=5"),
      ]);

    // Status koneksi & wajah OLED
    const alertBox = document.getElementById("robot-alert");
    if (robotStatus.terputus) {
      alertBox.classList.remove("hidden");
      document.getElementById("robot-alert-text").textContent =
        robotStatus.pesan_koneksi;
    } else {
      alertBox.classList.add("hidden");
    }

    document.getElementById("oled-status-badge").textContent =
      robotStatus.ekspresi.teks;
    document.getElementById("svg-oled-eyes").textContent =
      robotStatus.ekspresi.mata;

    // Tugas terdekat di hero
    const nearestEl = document.getElementById("nearest-task-text");
    if (taskData.items.length > 0) {
      const t = taskData.items[0];
      nearestEl.textContent = `Tugas terdekat: ${t.judul} (${t.prioritas} · tenggat ${formatDateTime(t.tenggat)})`;
    } else {
      nearestEl.textContent = "Belum ada tugas mendesak. Tetap jaga ritme belajarmu!";
    }

    // Kartu sensor
    const latest = sensorData.latest;
    if (latest) {
      document.getElementById("val-suhu").textContent = Number(latest.suhu).toFixed(1);
      document.getElementById("val-lembap").textContent = Math.round(latest.kelembapan);
      document.getElementById("val-cahaya").textContent = Math.round(latest.cahaya);
      document.getElementById("val-gerak").textContent = latest.gerak
        ? "Terdeteksi"
        : "Diam";
      const tText = formatTimeShort(latest.waktu);
      ["suhu", "lembap", "cahaya", "gerak"].forEach((k) => {
        document.getElementById(`time-${k}`).textContent = tText;
      });
    }

    // Grafik suhu & kelembapan
    if (state.chart && sensorData.history.length > 0) {
      const ordered = [...sensorData.history].reverse();
      state.chart.data.labels = ordered.map((d) =>
        new Date(d.waktu).toLocaleTimeString("id-ID", {
          hour: "2-digit",
          minute: "2-digit",
        })
      );
      state.chart.data.datasets[0].data = ordered.map((d) => d.suhu);
      state.chart.data.datasets[1].data = ordered.map((d) => d.kelembapan);
      state.chart.update("none");
    }

    // Aktuator
    actuatorData.items.forEach((act) => {
      const statusEl = document.getElementById(`status-${act.nama}-text`);
      const toggleBtn = document.getElementById(`toggle-${act.nama}-btn`);
      const modeBtn = document.getElementById(`mode-${act.nama}-btn`);
      if (!statusEl || !toggleBtn || !modeBtn) return;

      statusEl.textContent = act.status ? "Menyala" : "Mati";
      statusEl.classList.toggle("off", !act.status);
      toggleBtn.textContent = act.status ? "Matikan" : "Nyalakan";
      modeBtn.textContent = act.mode === "otomatis" ? "Otomatis" : "Manual";
      modeBtn.classList.toggle("otomatis", act.mode === "otomatis");
    });

    // Sesi Pomodoro aktif
    updatePomodoroUI(sessionData.active);
  } catch (err) {
    console.error("Gagal memuat dashboard:", err);
  }
}

function updatePomodoroUI(activeSession) {
  state.activeSession = activeSession;
  const btn = document.getElementById("pomodoro-btn");
  const timerEl = document.getElementById("pomodoro-timer");
  if (state.timerInterval) {
    clearInterval(state.timerInterval);
    state.timerInterval = null;
  }

  if (!activeSession) {
    btn.textContent = "Mulai belajar";
    timerEl.classList.add("hidden");
    return;
  }

  btn.textContent = "Selesai belajar";
  timerEl.classList.remove("hidden");

  const renderTick = () => {
    const startMs = new Date(activeSession.mulai).getTime();
    const diffSec = Math.max(0, Math.floor((Date.now() - startMs) / 1000));
    const m = String(Math.floor(diffSec / 60)).padStart(2, "0");
    const s = String(diffSec % 60).padStart(2, "0");
    timerEl.textContent = `${m}:${s}`;
  };
  renderTick();
  state.timerInterval = setInterval(renderTick, 1000);
}

function initDashboardActions() {
  document.getElementById("pomodoro-btn").addEventListener("click", async () => {
    if (state.activeSession) {
      await apiFetch("/sesi-belajar/stop", { method: "POST", body: "{}" });
    } else {
      await apiFetch("/sesi-belajar/start", { method: "POST", body: "{}" });
    }
    refreshDashboard();
  });

  ["lampu", "kipas"].forEach((nama) => {
    document
      .getElementById(`toggle-${nama}-btn`)
      .addEventListener("click", async () => {
        await apiFetch(`/aktuator/${nama}/toggle`, { method: "POST" });
        refreshDashboard();
      });

    document
      .getElementById(`mode-${nama}-btn`)
      .addEventListener("click", async (e) => {
        const isAuto = e.target.classList.contains("otomatis");
        await apiFetch(`/aktuator/${nama}`, {
          method: "PATCH",
          body: JSON.stringify({ mode: isAuto ? "manual" : "otomatis" }),
        });
        refreshDashboard();
      });
  });

  document
    .getElementById("simulate-sensor-btn")
    .addEventListener("click", async () => {
      const suhu = (26 + Math.random() * 6).toFixed(1);
      const kelembapan = Math.round(55 + Math.random() * 20);
      const cahaya = Math.round(200 + Math.random() * 300);
      await apiFetch("/sensor", {
        method: "POST",
        body: JSON.stringify({
          suhu: Number(suhu),
          kelembapan,
          cahaya,
          gerak: Math.random() > 0.3,
        }),
      });
      refreshDashboard();
    });

  const voiceInput = document.getElementById("voice-input");
  const voiceReply = document.getElementById("voice-reply");
  const micBtn = document.getElementById("voice-mic-btn");

  function speakReply(text) {
    if (!("speechSynthesis" in window) || !text) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = "id-ID";
    window.speechSynthesis.speak(utter);
  }

  async function sendVoiceText(teks) {
    const clean = teks.trim();
    if (!clean) return;
    try {
      const res = await apiFetch("/voice/intent", {
        method: "POST",
        body: JSON.stringify({ teks: clean }),
      });
      voiceReply.textContent = `"${clean}" → ${res.balasan}`;
      speakReply(res.balasan);
      voiceInput.value = "";
      refreshDashboard();
    } catch (err) {
      voiceReply.textContent = err.message || "Gagal memproses perintah suara.";
    }
  }

  document.getElementById("voice-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    await sendVoiceText(voiceInput.value);
  });

  if (micBtn) {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      micBtn.addEventListener("click", () => {
        voiceReply.textContent =
          "Browser belum mendukung pengenalan suara. Gunakan Chrome/Edge di http://localhost:5050 atau ketik perintahnya.";
      });
    } else {
      const recognition = new SpeechRecognition();
      recognition.lang = "id-ID";
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;

      let isListening = false;

      const setListeningState = (active) => {
        isListening = active;
        micBtn.classList.toggle("listening", active);
        micBtn.textContent = active ? "⏹️ Stop" : "🎤 Bicara";
      };

      micBtn.addEventListener("click", () => {
        if (isListening) {
          recognition.stop();
          return;
        }
        try {
          recognition.start();
        } catch (err) {
          voiceReply.textContent = "Mikrofon sedang digunakan, coba lagi sebentar.";
        }
      });

      recognition.onstart = () => {
        setListeningState(true);
        voiceReply.textContent = "Mendengarkan... silakan ucapkan perintah.";
      };

      recognition.onresult = async (event) => {
        const transcript = event.results?.[0]?.[0]?.transcript || "";
        if (!transcript) {
          voiceReply.textContent = "Suara tidak terdengar jelas, coba ulangi.";
          return;
        }
        voiceInput.value = transcript;
        await sendVoiceText(transcript);
      };

      recognition.onerror = (event) => {
        const messages = {
          "not-allowed":
            "Izin mikrofon ditolak. Aktifkan izin mikrofon di browser lalu coba lagi.",
          "no-speech": "Tidak ada suara terdeteksi. Coba bicara lebih dekat ke mikrofon.",
          "audio-capture": "Mikrofon tidak ditemukan di perangkat ini.",
          network: "Koneksi layanan pengenalan suara bermasalah.",
        };
        voiceReply.textContent =
          messages[event.error] || `Gagal mengenali suara (${event.error}).`;
      };

      recognition.onend = () => {
        setListeningState(false);
      };
    }
  }
}

/* Halaman Tugas */
async function loadTasks() {
  const query =
    state.taskFilter === "semua" ? "" : `?status=${state.taskFilter}`;
  const data = await apiFetch(`/tugas${query}`);
  const container = document.getElementById("task-list");

  if (data.items.length === 0) {
    container.innerHTML = `<div class="card"><p class="muted">Belum ada tugas. Tambahkan tugas pertamamu.</p></div>`;
    return;
  }

  container.innerHTML = data.items
    .map(
      (t) => `
      <article class="card task-item">
        <div class="task-left">
          <input type="checkbox" ${t.status === "selesai" ? "checked" : ""} data-toggle-task="${t.id}" aria-label="Tandai ${t.judul}" />
          <div>
            <div class="task-title ${t.status === "selesai" ? "done" : ""}">${t.judul}</div>
            <p class="caption">Tenggat: ${formatDateTime(t.tenggat)} · Durasi ${t.durasi_menit} menit</p>
          </div>
        </div>
        <div class="task-right">
          <span class="badge badge-${t.prioritas}">${t.prioritas}</span>
          <button class="btn btn-danger btn-sm" data-delete-task="${t.id}">Hapus</button>
        </div>
      </article>
    `
    )
    .join("");

  container.querySelectorAll("[data-toggle-task]").forEach((cb) => {
    cb.addEventListener("change", async () => {
      await apiFetch(`/tugas/${cb.dataset.toggleTask}`, {
        method: "PATCH",
        body: JSON.stringify({ status: cb.checked ? "selesai" : "belum" }),
      });
      loadTasks();
    });
  });

  container.querySelectorAll("[data-delete-task]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await apiFetch(`/tugas/${btn.dataset.deleteTask}`, { method: "DELETE" });
      loadTasks();
    });
  });
}

function initTasks() {
  const modal = document.getElementById("task-modal");
  document
    .getElementById("open-task-modal-btn")
    .addEventListener("click", () => modal.classList.remove("hidden"));
  document
    .getElementById("close-task-modal-btn")
    .addEventListener("click", () => modal.classList.add("hidden"));

  document.querySelectorAll(".filter-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      state.taskFilter = chip.dataset.filter;
      document
        .querySelectorAll(".filter-chip")
        .forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      loadTasks();
    });
  });

  document
    .getElementById("recalc-priority-btn")
    .addEventListener("click", async () => {
      await apiFetch("/tugas/prioritas/recalculate", { method: "POST" });
      loadTasks();
    });

  document.getElementById("task-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const tenggatRaw = document.getElementById("task-tenggat").value;
    const payload = {
      judul: document.getElementById("task-judul").value.trim(),
      tenggat: new Date(tenggatRaw).toISOString(),
      kesulitan: Number(document.getElementById("task-kesulitan").value),
      durasi_menit: Number(document.getElementById("task-durasi").value),
    };
    const prioritas = document.getElementById("task-prioritas").value;
    if (prioritas) payload.prioritas = prioritas;

    await apiFetch("/tugas", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    e.target.reset();
    modal.classList.add("hidden");
    loadTasks();
  });
}

/* Halaman Riwayat */
async function loadHistory() {
  const [sesiData, remData] = await Promise.all([
    apiFetch("/sesi-belajar"),
    apiFetch("/pengingat"),
  ]);

  const summaryBody = document.getElementById("study-summary-body");
  if (sesiData.ringkasan_harian.length === 0) {
    summaryBody.innerHTML = `<tr><td colspan="2" class="muted">Belum ada catatan sesi belajar.</td></tr>`;
  } else {
    summaryBody.innerHTML = sesiData.ringkasan_harian
      .map(
        (row) => `<tr><td>${row.tanggal}</td><td>${row.total_menit} menit</td></tr>`
      )
      .join("");
  }

  const remBody = document.getElementById("reminder-body");
  if (remData.items.length === 0) {
    remBody.innerHTML = `<tr><td colspan="4" class="muted">Belum ada riwayat pengingat.</td></tr>`;
  } else {
    remBody.innerHTML = remData.items
      .map(
        (r) => `
        <tr>
          <td>${r.jenis}</td>
          <td>${formatDateTime(r.jadwal)}</td>
          <td>${r.respons || "Menunggu"}</td>
          <td>
            ${
              r.respons
                ? "-"
                : `<button class="btn btn-secondary btn-sm" data-rem-id="${r.id}" data-resp="selesai">Selesai</button>`
            }
          </td>
        </tr>
      `
      )
      .join("");

    remBody.querySelectorAll("[data-rem-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await apiFetch(`/pengingat/${btn.dataset.remId}/respond`, {
          method: "POST",
          body: JSON.stringify({ respons: btn.dataset.resp }),
        });
        loadHistory();
      });
    });
  }
}

/* Halaman Pengaturan */
async function loadSettings() {
  const data = await apiFetch("/pengaturan");
  document.getElementById("set-jam-tidur").value = String(data.jam_tidur).slice(0, 5);
  document.getElementById("set-batas-suhu").value = data.batas_suhu;
  document.getElementById("set-jeda-gerak").value = data.jeda_tanpa_gerak;
}

function initSettings() {
  document
    .getElementById("settings-form")
    .addEventListener("submit", async (e) => {
      e.preventDefault();
      const feedback = document.getElementById("settings-feedback");
      try {
        await apiFetch("/pengaturan", {
          method: "PATCH",
          body: JSON.stringify({
            jam_tidur: document.getElementById("set-jam-tidur").value,
            batas_suhu: Number(document.getElementById("set-batas-suhu").value),
            jeda_tanpa_gerak: Number(
              document.getElementById("set-jeda-gerak").value
            ),
          }),
        });
        feedback.textContent = "Perubahan tersimpan.";
      } catch (_err) {
        feedback.textContent =
          "Perubahan belum tersimpan. Periksa koneksi lalu coba lagi.";
      }
    });
}

function startApp() {
  if (!state.chart) initChart();
  refreshDashboard();
  if (state.pollInterval) clearInterval(state.pollInterval);
  state.pollInterval = setInterval(() => {
    if (state.currentPage === "dashboard") refreshDashboard();
  }, 5000);
}

document.addEventListener("DOMContentLoaded", () => {
  initNavigation();
  initDashboardActions();
  initTasks();
  initSettings();
  initAuth();
});
