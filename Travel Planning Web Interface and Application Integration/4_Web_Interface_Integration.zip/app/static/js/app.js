(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const STORE_KEY = "tripmate.thread";
  const THREAD_RE = /^[A-Za-z0-9_-]{8,64}$/;
  const state = { threadId: null, plan: null, busy: false };

  // ---- helpers ---------------------------------------------------------
  function store(op, value) {
    try {
      if (op === "get") return localStorage.getItem(STORE_KEY);
      if (op === "set") localStorage.setItem(STORE_KEY, value);
      if (op === "del") localStorage.removeItem(STORE_KEY);
    } catch (_) { /* storage can be blocked; the app still works */ }
    return null;
  }

  // Build DOM with textContent only, so server data can never inject HTML.
  function h(tag, props, ...children) {
    const node = document.createElement(tag);
    for (const [key, val] of Object.entries(props || {})) {
      if (val == null || val === false) continue;
      if (key === "class") node.className = val;
      else if (key === "text") node.textContent = val;
      else node.setAttribute(key, val === true ? "" : String(val));
    }
    for (const child of children.flat()) {
      if (child == null || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  const safeUrl = (u) => {
    try { const p = new URL(u); return ["http:", "https:"].includes(p.protocol) ? p.href : null; }
    catch (_) { return null; }
  };

  function money(value, currency) {
    const n = Number(value) || 0;
    try {
      return new Intl.NumberFormat(undefined, { style: "currency", currency, maximumFractionDigits: 0 }).format(n);
    } catch (_) { return `${Math.round(n).toLocaleString()} ${currency || ""}`.trim(); }
  }

  function when(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    return isNaN(d) ? iso : d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  }

  function formatDetail(detail) {
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((e) => {
        const field = (e.loc || []).filter((p) => p !== "body").join(".");
        return field ? `${field}: ${e.msg}` : e.msg;
      }).join("; ");
    }
    return "Something went wrong.";
  }

  // ---- UI state --------------------------------------------------------
  function setBusy(busy, message) {
    state.busy = busy;
    $("#plan-btn").disabled = busy;
    $("#load-session-btn").disabled = busy;
    $("#plan-btn").textContent = busy ? "Planning…" : "Plan my trip";
    const status = $("#status");
    status.hidden = !busy;
    status.textContent = busy ? (message || "Working…") : "";
  }

  function showError(message) {
    const box = $("#error");
    box.textContent = message || "";
    box.hidden = !message;
    if (message) box.scrollIntoView({ block: "nearest" });
  }

  function setThread(id) {
    state.threadId = id || null;
    $("#thread-id").textContent = id || "new trip";
    $("#copy-thread-btn").disabled = !id;
    if (id) store("set", id); else store("del");
  }

  // ---- rendering -------------------------------------------------------
  const empty = (text) => h("p", { class: "empty", text });

  function renderFlights(flights) {
    const box = $("#flights");
    box.replaceChildren();
    if (!flights.length) return box.append(empty("No flight data available for this request."));
    const head = h("tr", null, ["Flight", "Airline", "From", "Departs", "To", "Arrives", "Status"].map((t) => h("th", { scope: "col", text: t })));
    const rows = flights.map((f) => h("tr", null,
      h("td", { text: f.flight_number || "—" }),
      h("td", { text: f.airline || "—" }),
      h("td", { text: f.departure_iata || f.departure_airport || "—" }),
      h("td", { text: when(f.departure_time) }),
      h("td", { text: f.arrival_iata || f.arrival_airport || "—" }),
      h("td", { text: when(f.arrival_time) }),
      h("td", { text: f.flight_status || "—" }),
    ));
    box.append(h("div", { class: "table-wrap" }, h("table", null, h("thead", null, head), h("tbody", null, rows))));
  }

  function renderHotels(hotels, currency) {
    const box = $("#hotels");
    box.replaceChildren();
    if (!hotels.length) return box.append(empty("No hotel suggestions available for this request."));
    box.append(h("div", { class: "cards" }, hotels.map((x) => {
      const url = safeUrl(x.url);
      return h("article", { class: "card" },
        h("h4", { text: x.name }),
        h("p", { class: "meta", text: x.area || "" }),
        x.price_per_night ? h("p", { class: "price", text: `${money(x.price_per_night, x.currency || currency)} / night` }) : h("p", { class: "meta", text: "Price not listed" }),
        x.why_recommended ? h("p", { text: x.why_recommended }) : null,
        x.highlights && x.highlights.length ? h("ul", null, x.highlights.map((t) => h("li", { text: t }))) : null,
        url ? h("p", null, h("a", { href: url, target: "_blank", rel: "noopener noreferrer", text: "View source" })) : null,
      );
    })));
  }

  function renderItinerary(days, currency) {
    const box = $("#itinerary");
    box.replaceChildren();
    if (!days.length) return box.append(empty("No itinerary was generated."));
    days.forEach((d) => box.append(h("article", { class: "day" },
      h("div", { class: "day-num" }, "Day", h("b", { text: d.day }), d.date ? h("span", { text: d.date }) : null),
      h("div", null,
        h("h4", { text: d.title || `Day ${d.day}` }),
        h("dl", null,
          h("dt", { text: "Morning" }), h("dd", { text: d.morning }),
          h("dt", { text: "Afternoon" }), h("dd", { text: d.afternoon }),
          h("dt", { text: "Evening" }), h("dd", { text: d.evening }),
        ),
        d.estimated_cost ? h("p", { class: "day-cost", text: `Estimated spend: ${money(d.estimated_cost, currency)}` }) : null,
        d.notes ? h("p", { class: "note", text: d.notes }) : null,
      ),
    )));
  }

  function renderBudget(b) {
    const box = $("#budget");
    box.replaceChildren();
    const items = [["Flights", b.flights], ["Accommodation", b.accommodation], ["Food", b.food],
      ["Activities", b.activities], ["Local transport", b.local_transport], ["Miscellaneous", b.miscellaneous]];
    const max = Math.max(...items.map(([, v]) => Number(v) || 0), 1);
    const bars = h("div", { class: "bars" },
      items.map(([label, v]) => h("div", { class: "bar-row" },
        h("span", { text: label }),
        h("span", { class: "bar-track", "aria-hidden": "true" }, h("span", { class: "bar-fill", style: `width:${Math.round(((Number(v) || 0) / max) * 100)}%` })),
        h("span", { class: "bar-val", text: money(v, b.currency) }),
      )),
      h("div", { class: "bar-row bar-total" }, h("span", { text: "Total" }), h("span"), h("span", { class: "bar-val", text: money(b.total, b.currency) })),
    );
    box.append(bars);
    if (b.within_budget === true) box.append(h("p", { class: "verdict ok", text: "Within your budget." }));
    if (b.within_budget === false) box.append(h("p", { class: "verdict over", text: "Over your budget." }));
    if (b.notes) box.append(h("p", { class: "note", text: b.notes }));
  }

  function renderRecs(recs, tips) {
    const box = $("#recommendations");
    box.replaceChildren();
    if (recs.length) box.append(h("ul", { class: "recs" }, recs.map((r) => h("li", { text: r }))));
    else box.append(empty("No recommendations were generated."));
    if (tips.length) box.append(h("div", { class: "tips" }, h("h4", { text: "Travel tips" }), h("ul", { class: "recs" }, tips.map((t) => h("li", { text: t })))));
  }

  function renderPlan(plan, scroll = true) {
    state.plan = plan;
    setThread(plan.thread_id);
    const cur = plan.budget.currency;
    $("#results-title").textContent = `${plan.request.destination_city}, ${plan.request.num_days} day${plan.request.num_days === 1 ? "" : "s"}`;
    $("#summary").textContent = plan.summary;
    $("#warnings").replaceChildren(...plan.warnings.map((w) => h("p", { class: "warn", text: w })));
    renderFlights(plan.flights);
    renderHotels(plan.hotels, cur);
    renderItinerary(plan.itinerary, cur);
    renderBudget(plan.budget);
    renderRecs(plan.recommendations, plan.travel_tips);
    $("#disclaimer").textContent = plan.disclaimer;
    $("#results").hidden = false;
    if (scroll) $("#results").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // ---- network ---------------------------------------------------------
  async function api(url, options, timeoutMs) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const res = await fetch(url, { ...options, signal: controller.signal });
      let data = null;
      try { data = await res.json(); } catch (_) { /* non-JSON error page */ }
      if (!res.ok) throw new Error(data ? formatDetail(data.detail) : `Server error (${res.status}).`);
      return data;
    } catch (err) {
      if (err.name === "AbortError") throw new Error("The request took too long. Please try again.");
      if (err instanceof TypeError) throw new Error("Could not reach the server. Check your connection.");
      throw err;
    } finally { clearTimeout(timer); }
  }

  async function submitPlan(event) {
    event.preventDefault();
    if (state.busy) return;
    const query = $("#query").value.trim();
    showError("");
    if (query.length < 10) return showError("Describe your trip in at least 10 characters.");
    setBusy(true, "Searching flights and hotels, then writing your itinerary. This can take up to a minute.");
    try {
      const plan = await api("/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, thread_id: state.threadId }),
      }, 180000);
      renderPlan(plan);
    } catch (err) { showError(err.message); }
    finally { setBusy(false); }
  }

  async function loadSession(event) {
    event.preventDefault();
    if (state.busy) return;
    const id = $("#session-id").value.trim();
    showError("");
    if (!THREAD_RE.test(id)) return showError("A session ID is 8 to 64 letters, digits, dashes or underscores.");
    setBusy(true, "Loading saved trip…");
    try {
      renderPlan(await api(`/api/sessions/${encodeURIComponent(id)}`, {}, 30000));
      $("#session-id").value = "";
    } catch (err) { showError(err.message); }
    finally { setBusy(false); }
  }

  async function loadHealth() {
    const list = $("#health");
    try {
      const data = await api("/health", {}, 8000);
      const s = data.services;
      const pill = (text, cls) => h("li", { class: `pill ${cls}`, text });
      list.replaceChildren(
        pill(s.llm.configured ? "AI model ready" : "AI key missing", s.llm.configured ? "pill-ok" : "pill-bad"),
        pill(s.aviationstack.configured ? "Flights ready" : "Flights key missing", s.aviationstack.configured ? "pill-ok" : "pill-warn"),
        pill(s.tavily.configured ? "Hotels ready" : "Hotels key missing", s.tavily.configured ? "pill-ok" : "pill-warn"),
        pill(s.database.backend === "postgres" && s.database.ok ? "PostgreSQL saved" : "Sessions in memory", s.database.backend === "postgres" && s.database.ok ? "pill-ok" : "pill-warn"),
      );
    } catch (_) {
      list.replaceChildren(h("li", { class: "pill pill-bad", text: "Server unreachable" }));
    }
  }

  // ---- wiring ----------------------------------------------------------
  function init() {
    const query = $("#query");
    const counter = $("#char-count");
    const updateCount = () => { counter.textContent = `${query.value.length} / 2000`; };
    query.addEventListener("input", updateCount);

    document.querySelectorAll(".chip").forEach((chip) =>
      chip.addEventListener("click", () => { query.value = chip.dataset.example; updateCount(); query.focus(); }));

    $("#trip-form").addEventListener("submit", submitPlan);
    $("#load-form").addEventListener("submit", loadSession);

    $("#new-trip-btn").addEventListener("click", () => {
      setThread(null); state.plan = null;
      query.value = ""; updateCount();
      $("#results").hidden = true; showError("");
      query.focus();
    });

    $("#copy-thread-btn").addEventListener("click", async (e) => {
      if (!state.threadId) return;
      const btn = e.currentTarget;
      try { await navigator.clipboard.writeText(state.threadId); btn.textContent = "Copied"; }
      catch (_) { btn.textContent = "Select ID above"; }
      setTimeout(() => { btn.textContent = "Copy ID"; }, 1800);
    });

    $("#download-btn").addEventListener("click", () => {
      if (!state.plan) return;
      const blob = new Blob([JSON.stringify(state.plan, null, 2)], { type: "application/json" });
      const a = h("a", { href: URL.createObjectURL(blob), download: `tripmate-${state.plan.thread_id.slice(0, 8)}.json` });
      document.body.append(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    });

    $("#print-btn").addEventListener("click", () => window.print());

    const saved = store("get");
    if (saved && THREAD_RE.test(saved)) {
      setThread(saved);
      // Restore the last plan so a page refresh does not look like lost work.
      api(`/api/sessions/${encodeURIComponent(saved)}`, {}, 15000).then((p) => renderPlan(p, false)).catch(() => setThread(null));
    }
    loadHealth();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
