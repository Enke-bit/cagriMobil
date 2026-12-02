/* MedicalPoint Çağrı — mobil istemci
 * Bağımlılık yok. Veriyi yalnızca /m/api/* uçlarından okur; hiçbir veriyi
 * kalıcı depolamaya yazmaz (yalnızca dönem seçimi sessionStorage'da).
 */
(function () {
  "use strict";

  var PREFIX = document.body.dataset.prefix || "/m";
  var API = window.__MOBILE_API__ || {};
  // Uç yolları düz metin sabittir: statik analiz ve kod incelemesi
  // bunları görebilsin. Önek değişirse baştaki /m parçası değiştirilir.
  function endpoint(path) {
    return PREFIX === "/m" ? path : PREFIX + path.slice(2);
  }
  var URLS = {
    status: endpoint("/m/api/status"),
    panel: endpoint("/m/api/panel"),
    operatorStats: endpoint("/m/api/operator-stats"),
    lastReport: endpoint("/m/api/last-report"),
    randevu: endpoint("/m/api/randevu"),
    health: endpoint("/m/api/health")
  };
  var PAGE = document.body.dataset.page || "";
  var PERIOD_KEY = "mp-mobile-period";

  /* ------------------------------------------------------------ yardımcı */

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function fmtInt(value) {
    var n = Number(value || 0);
    if (!isFinite(n)) n = 0;
    return n.toLocaleString("tr-TR");
  }

  function fmtDuration(seconds) {
    var s = Math.round(Number(seconds || 0));
    if (!s) return "—";
    var m = Math.floor(s / 60);
    return (m ? m + " dk " : "") + String(s % 60).padStart(2, "0") + " sn";
  }

  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  var toastTimer = null;

  /** Başarılı bir istek, tarayıcının "çevrimdışı" ipucunu geçersiz kılar. */
  function markOnline() {
    var banner = $("#offlineBanner");
    if (banner) banner.hidden = true;
    var dot = $("#statusDot");
    if (dot && dot.dataset.state === "off") dot.dataset.state = "unknown";
  }

  /** Ağ hatası: çevrimdışı şeridini göster, durum noktasını kırmızıya çek. */
  function markOffline() {
    var banner = $("#offlineBanner");
    if (banner) banner.hidden = false;
    var dot = $("#statusDot");
    if (dot) dot.dataset.state = "off";
  }

  function toast(message, tone, actionLabel, onAction) {
    var el = $("#toast");
    if (!el) return;
    el.innerHTML = "";
    var text = document.createElement("span");
    text.textContent = message;
    el.appendChild(text);
    if (actionLabel) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip";
      btn.style.marginLeft = "10px";
      btn.textContent = actionLabel;
      btn.addEventListener("click", function () { el.hidden = true; onAction(); });
      el.appendChild(btn);
    }
    el.dataset.tone = tone || "";
    el.hidden = false;
    clearTimeout(toastTimer);
    if (!actionLabel) toastTimer = setTimeout(function () { el.hidden = true; }, 4200);
  }

  function apiGet(url, params) {
    var target = url;
    if (params) {
      var qs = new URLSearchParams();
      Object.keys(params).forEach(function (key) {
        if (params[key]) qs.set(key, params[key]);
      });
      var q = qs.toString();
      if (q) target += (url.indexOf("?") === -1 ? "?" : "&") + q;
    }
    return fetch(target, { headers: { "Accept": "application/json" }, cache: "no-store" })
      .then(function (res) {
        return res.json().catch(function () { return {}; })
          .then(function (body) {
            if (!res.ok) {
              var err = new Error(body.error || body.reason || ("HTTP " + res.status));
              err.status = res.status;
              throw err;
            }
            // Ağ gerçekten çalışıyor: tarayıcının onLine ipucu yanlış olabilir.
            markOnline();
            return body;
          });
      })
      .catch(function (error) {
        // İstek hiç ulaşmadıysa (ağ hatası) çevrimdışı durumunu göster.
        if (error instanceof TypeError) markOffline();
        throw error;
      });
  }

  /* --------------------------------------------------------------- dönem */

  function period() {
    return sessionStorage.getItem(PERIOD_KEY) === "previous" ? "previous" : "current";
  }

  function setPeriod(value) {
    sessionStorage.setItem(PERIOD_KEY, value === "previous" ? "previous" : "current");
  }

  function pad(n) { return String(n).padStart(2, "0"); }

  function stamp(date) {
    return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate()) +
      " " + pad(date.getHours()) + ":" + pad(date.getMinutes()) + ":00";
  }

  function periodRange(value) {
    var now = new Date();
    var thisMonth = new Date(now.getFullYear(), now.getMonth(), 1, 0, 0, 0);
    if (value === "previous") {
      var prev = new Date(now.getFullYear(), now.getMonth() - 1, 1, 0, 0, 0);
      return { baslangic: stamp(prev), bitis: stamp(thisMonth) };
    }
    return { baslangic: stamp(thisMonth), bitis: "" };
  }

  function periodLabel(value) {
    var now = new Date();
    var target = value === "previous"
      ? new Date(now.getFullYear(), now.getMonth() - 1, 1)
      : now;
    var months = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
      "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
    return months[target.getMonth()] + " " + target.getFullYear();
  }

  function bindPeriod(onChange) {
    var chip = $("#periodChip");
    if (!chip) return;
    var value = period();
    chip.dataset.period = value;
    chip.textContent = value === "previous" ? "Geçen ay" : "Bu ay";
    chip.addEventListener("click", function () {
      value = value === "previous" ? "current" : "previous";
      setPeriod(value);
      chip.dataset.period = value;
      chip.textContent = value === "previous" ? "Geçen ay" : "Bu ay";
      onChange(value);
    });
  }

  /* ------------------------------------------------------------ durum noktası */

  function refreshStatusDot() {
    var dot = $("#statusDot");
    if (!dot || !URLS.status) return Promise.resolve();
    return apiGet(URLS.status).then(function (body) {
      var cagri = !!body.connected;
      var randevu = !!body.randevuConnected;
      dot.dataset.state = cagri && randevu ? "ok" : (cagri || randevu ? "warn" : "off");
      dot.title = "Çağrı: " + (cagri ? "bağlı" : "bağlı değil") +
        " · Randevu: " + (randevu ? "bağlı" : "bağlı değil");
      return body;
    }).catch(function () {
      dot.dataset.state = "off";
    });
  }

  /* --------------------------------------------------------------- çizimler */

  function showEmpty(stateId, reasonId, reason) {
    var state = $("#" + stateId);
    if (state) state.hidden = false;
    var target = $("#" + reasonId);
    if (target) target.textContent = reason || "Veri yok.";
  }

  function renderKpi(kpi) {
    var map = {
      total: fmtInt(kpi.total),
      answered: fmtInt(kpi.answered),
      missed: fmtInt(kpi.missed),
      avg: fmtDuration(kpi.avgSeconds)
    };
    Object.keys(map).forEach(function (key) {
      var el = $('[data-kpi="' + key + '"]');
      if (el) el.textContent = map[key];
    });
  }

  function renderBars(containerId, series, totalId, totalLabel) {
    var box = $("#" + containerId);
    if (!box) return;
    var data = (series && series.data) || [];
    var labels = (series && series.labels) || [];
    if (!data.length) { box.hidden = true; return; }
    box.hidden = false;
    box.innerHTML = "";
    var max = Math.max.apply(null, data.concat([1]));
    var wrap = document.createElement("div");
    wrap.className = "bars";
    data.forEach(function (value, index) {
      var bar = document.createElement("div");
      bar.className = "bar";
      var h = Math.max(2, Math.round((Number(value || 0) / max) * 100));
      bar.style.height = h + "%";
      bar.dataset.empty = Number(value || 0) === 0 ? "true" : "false";
      bar.title = (labels[index] || index) + ": " + fmtInt(value);
      wrap.appendChild(bar);
    });
    box.innerHTML = "";
    box.appendChild(wrap);

    var axis = document.createElement("div");
    axis.className = "bar-axis";
    var left = document.createElement("span");
    left.textContent = labels[0] || "";
    var right = document.createElement("span");
    right.textContent = labels[labels.length - 1] || "";
    axis.appendChild(left);
    axis.appendChild(right);
    box.appendChild(axis);

    if (totalId) {
      var totalEl = $("#" + totalId);
      if (totalEl) {
        var sum = data.reduce(function (a, b) { return a + Number(b || 0); }, 0);
        totalEl.textContent = fmtInt(sum) + (totalLabel ? " " + totalLabel : "");
      }
    }
  }

  function renderSplit(answered, missed) {
    var box = $("#statusSplit");
    if (!box) return;
    var total = Number(answered || 0) + Number(missed || 0);
    if (!total) { box.parentElement.hidden = true; return; }
    box.parentElement.hidden = false;
    box.innerHTML = "";
    var ok = document.createElement("div");
    ok.className = "split-ok";
    ok.style.width = (Number(answered || 0) / total * 100) + "%";
    var alert = document.createElement("div");
    alert.className = "split-alert";
    alert.style.width = (Number(missed || 0) / total * 100) + "%";
    box.appendChild(ok);
    box.appendChild(alert);
    var legendOk = $('[data-legend="answered"]');
    var legendMissed = $('[data-legend="missed"]');
    if (legendOk) legendOk.textContent = fmtInt(answered);
    if (legendMissed) legendMissed.textContent = fmtInt(missed);
  }

  function renderHeatmap(heatmap) {
    var box = $("#heatmap");
    var card = $("#heatmapCard");
    if (!box || !card) return;
    var days = (heatmap && heatmap.days) || [];
    if (!days.length) { card.hidden = true; return; }
    card.hidden = false;
    var max = Number(heatmap.max || 0) || 1;
    box.innerHTML = "";
    box.style.gridTemplateColumns = "46px repeat(24, minmax(10px, 1fr))";

    days.forEach(function (day) {
      var label = document.createElement("div");
      label.className = "hm-label";
      label.textContent = String(day.day || "").slice(5);
      box.appendChild(label);
      var counts = day.counts || [];
      for (var hour = 0; hour < 24; hour += 1) {
        var value = Number(counts[hour] || 0);
        var cell = document.createElement("div");
        cell.className = "hm-cell";
        var ratio = value / max;
        cell.style.background = ratio > 0
          ? "rgba(59, 130, 246, " + (0.12 + ratio * 0.78).toFixed(2) + ")"
          : "rgba(148, 163, 184, .12)";
        cell.title = String(day.day || "") + " " + pad(hour) + ":00 · " + fmtInt(value);
        box.appendChild(cell);
      }
    });

    var totalEl = $("#heatmapTotal");
    if (totalEl) totalEl.textContent = fmtInt(heatmap.total) + " çağrı";
  }

  function renderOperatorList(containerId, operators, limit) {
    var list = $("#" + containerId);
    if (!list) return;
    var items = (operators || []).slice(0, limit || 50);
    list.innerHTML = "";
    var max = items.reduce(function (a, op) { return Math.max(a, Number(op.total || 0)); }, 1);
    items.forEach(function (op) {
      var li = document.createElement("li");
      li.className = "op-item";
      var name = document.createElement("span");
      name.className = "op-name";
      name.textContent = op.name || ("Dahili " + op.extension);
      var total = document.createElement("span");
      total.className = "op-total";
      total.textContent = fmtInt(op.total);
      var track = document.createElement("div");
      track.className = "op-track";
      var fill = document.createElement("div");
      fill.className = "op-fill";
      fill.style.width = Math.max(2, Math.round(Number(op.total || 0) / max * 100)) + "%";
      track.appendChild(fill);
      var sub = document.createElement("span");
      sub.className = "op-sub";
      sub.textContent = fmtInt(op.answered) + " cevaplanan · " + fmtInt(op.missed) + " cevapsız";
      li.appendChild(name);
      li.appendChild(total);
      li.appendChild(track);
      li.appendChild(sub);
      list.appendChild(li);
    });
    if (!items.length) {
      var empty = document.createElement("li");
      empty.className = "op-sub";
      empty.textContent = "Kayıt yok.";
      list.appendChild(empty);
    }
  }

  /* ----------------------------------------------------------------- sayfalar */

  function initDashboard() {
    var panelUrl = URLS.panel;
    if (!panelUrl) return;

    function load(value) {
      var range = periodRange(value);
      var cards = ["hourlyCard", "statusCard", "heatmapCard", "opsMiniCard"];
      cards.forEach(function (id) {
        var el = $("#" + id);
        if (el) el.hidden = true;
      });
      var empty = $("#emptyState");
      if (empty) empty.hidden = true;

      return apiGet(panelUrl, { baslangic: range.baslangic, bitis: range.bitis })
        .then(function (body) {
          if (!body.hasData) {
            showEmpty("emptyState", "emptyReason", body.reason || "Veri yok.");
            renderDash(false, null);
            return;
          }
          renderKpi(body.kpi || {});
          renderBars("hourlyBars", body.hourly, "hourlyTotal", "çağrı");
          renderSplit((body.kpi || {}).answered, (body.kpi || {}).missed);
          renderHeatmap(body.heatmap);
          renderOperatorList("opsMini", body.operators, 6);
          var mini = $("#opsMiniCard");
          if (mini) mini.hidden = !(body.operators || []).length;
          if (body.note) toast(String(body.note), "ok");
          renderDash(true, body);
        })
        .catch(function (error) {
          showEmpty("emptyState", "emptyReason", error.message);
          renderDash(false, null);
        });
    }

    function renderDash(hasData, body) {
      ["hourlyCard", "statusCard", "opsMiniCard"].forEach(function (id) {
        var el = $("#" + id);
        if (el && !hasData) el.hidden = true;
      });
      if (hasData) {
        var hourly = $("#hourlyCard");
        if (hourly && body && body.hourly && (body.hourly.data || []).length) hourly.hidden = false;
        var statusCard = $("#statusCard");
        if (statusCard) statusCard.hidden = false;
        var ops = $("#opsMiniCard");
        if (ops) ops.hidden = !(body && (body.operators || []).length);
        var hm = $("#heatmapCard");
        if (hm) hm.hidden = !(body && body.heatmap && (body.heatmap.days || []).length);
      }
    }

    bindPeriod(load);
    load(period());
  }

  function initOperators() {
    if (!URLS.operatorStats) return;

    function load(value) {
      var range = periodRange(value);
      var card = $("#opsCard");
      var empty = $("#opsEmpty");
      if (card) card.hidden = true;
      if (empty) empty.hidden = true;

      return apiGet(URLS.operatorStats, { extension: "all", baslangic: range.baslangic, bitis: range.bitis })
        .then(function (body) {
          if (!body.hasData) {
            showEmpty("opsEmpty", "opsReason", body.reason || "Veri yok.");
            return;
          }
          var operators = body.operators || [];
          var countEl = $('[data-ops="count"]');
          var answeredEl = $('[data-ops="answered"]');
          var missedEl = $('[data-ops="missed"]');
          if (countEl) countEl.textContent = fmtInt(operators.length);
          if (answeredEl) answeredEl.textContent = fmtInt(body.answered);
          if (missedEl) missedEl.textContent = fmtInt(body.missed);
          renderOperatorList("opsList", operators, 40);
          if (card) card.hidden = false;
          var rangeEl = $("#opsRange");
          if (rangeEl) rangeEl.textContent = periodLabel(value);
        })
        .catch(function (error) {
          showEmpty("opsEmpty", "opsReason", error.message);
        });
    }

    bindPeriod(load);
    load(period());
  }

  function initLive() {
    if (!URLS.lastReport) return;

    function load() {
      return apiGet(URLS.lastReport).then(function (body) {
        var label = $("#reportLabel");
        var facts = $("#reportFacts");
        var empty = $("#liveEmpty");
        if (!body.hasData) {
          if (label) label.textContent = "Rapor bulunamadı.";
          if (facts) facts.hidden = true;
          showEmpty("liveEmpty", "liveReason", body.reason || "Rapor yok.");
          return;
        }
        if (empty) empty.hidden = true;
        if (label) {
          label.textContent = body.generatedLabel
            ? body.generatedLabel + " tarihli rapor"
            : "Son rapor";
        }
        var values = {
          charts: fmtInt(body.chartCount),
          tables: fmtInt(body.tableCount),
          total: fmtInt((body.kpi || {}).total),
          missed: fmtInt((body.kpi || {}).missed)
        };
        Object.keys(values).forEach(function (key) {
          var el = $('[data-fact="' + key + '"]');
          if (el) el.textContent = values[key];
        });
        if (facts) facts.hidden = false;
        var list = $("#reportCharts");
        if (list) {
          list.innerHTML = "";
          (body.charts || []).slice(0, 8).forEach(function (title) {
            var li = document.createElement("li");
            li.textContent = title;
            list.appendChild(li);
          });
        }
      }).catch(function (error) {
        showEmpty("liveEmpty", "liveReason", error.message);
      });
    }

    var refresh = $("#refreshReport");
    if (refresh) refresh.addEventListener("click", load);
    load();
  }

  function initRandevu() {
    if (!URLS.randevu) return;
    return apiGet(URLS.randevu).then(function (body) {
      if (!body.hasData) {
        showEmpty("rvEmpty", "rvReason", body.reason || "Randevu verisi yok.");
        return;
      }
      var kpi = body.kpi || {};
      var map = {
        total: kpi.total,
        geldi: kpi.buAy,
        gelmedi: kpi.oncekiAy,
        iptal: kpi.ikiOncekiAy
      };
      Object.keys(map).forEach(function (key) {
        var el = $('[data-rv="' + key + '"]');
        if (el) el.textContent = fmtInt(map[key]);
      });
      var volume = body.volume || {};
      renderBars("rvBars", volume, "rvMonthlyTotal", "randevu");
      var monthlyCard = $("#rvMonthly");
      if (monthlyCard) monthlyCard.hidden = !(volume.data || []).length;

      var doctors = (body.doctors || []).slice().sort(function (a, b) {
        return Number(b.toplam || 0) - Number(a.toplam || 0);
      }).slice(0, 12).map(function (item) {
        return { name: item.doktor || "", total: item.toplam || 0, answered: item.buAy || 0, missed: 0 };
      });
      if (doctors.length) {
        renderOperatorList("rvDoctorList", doctors, 12);
        var doctorCard = $("#rvDoctors");
        if (doctorCard) doctorCard.hidden = false;
      }
    }).catch(function (error) {
      showEmpty("rvEmpty", "rvReason", error.message);
    });
  }

  function initSettings() {
    var list = $("#statusList");
    if (list && URLS.status) {
      apiGet(URLS.status).then(function (body) {
        setConn("cagri", body.connected);
        setConn("randevu", body.randevuConnected);
        var hint = $("#statusHint");
        if (hint) {
          hint.textContent = body.preview
            ? "Önizleme modu: bağlantı bilgisi yok."
            : "Bağlantılar masaüstü uygulamasının bellek durumundan okunur.";
        }
      }).catch(function (error) {
        var hint = $("#statusHint");
        if (hint) hint.textContent = error.message;
      });
    }

    function setConn(key, connected) {
      var el = $('[data-conn="' + key + '"]');
      if (!el) return;
      el.className = "state " + (connected ? "state-ok" : "state-off");
      el.textContent = connected ? "bağlı" : "bağlı değil";
    }

    var swState = $("#swState");
    if (swState) {
      if (!window.isSecureContext) {
        swState.textContent = "kapalı (HTTPS gerekir)";
      } else if ("serviceWorker" in navigator) {
        navigator.serviceWorker.getRegistration(new URL(PREFIX + "/", location.origin).href).then(function (reg) {
          swState.textContent = reg ? "etkin · v" + (document.body.dataset.asset || "—") : "kayıtlı değil";
        }).catch(function () { swState.textContent = "bilinmiyor"; });
      } else {
        swState.textContent = "desteklenmiyor";
      }
    }
  }

  /* ------------------------------------------------------- service worker */

  function registerServiceWorker() {
    if (!("serviceWorker" in navigator)) return;
    if (!window.isSecureContext) return;

    navigator.serviceWorker.register(PREFIX + "/sw.js", { scope: PREFIX + "/" })
      .then(function (registration) {
        registration.addEventListener("updatefound", function () {
          var worker = registration.installing;
          if (!worker) return;
          worker.addEventListener("statechange", function () {
            if (worker.state === "installed" && navigator.serviceWorker.controller) {
              toast("Yeni sürüm hazır.", "ok", "Yenile", function () {
                worker.postMessage("skip-waiting");
                window.location.reload();
              });
            }
          });
        });
      })
      .catch(function () { /* HTTPS yoksa sessizce geç */ });
  }

  /* ------------------------------------------------------------- kurulum UX */

  var deferredPrompt = null;

  window.addEventListener("beforeinstallprompt", function (event) {
    event.preventDefault();
    deferredPrompt = event;
    var btn = $("#installBtn");
    if (btn) btn.hidden = false;
  });

  window.addEventListener("appinstalled", function () {
    deferredPrompt = null;
    var btn = $("#installBtn");
    if (btn) btn.hidden = true;
    toast("Uygulama yüklendi.", "ok");
  });

  function bindInstall() {
    var btn = $("#installBtn");
    if (!btn) return;
    var standalone = window.matchMedia("(display-mode: standalone)").matches ||
      window.navigator.standalone === true;
    var hint = $("#installHint");
    if (standalone) {
      if (hint) hint.textContent = "Uygulama zaten ana ekranda kurulu.";
      return;
    }
    if (deferredPrompt) btn.hidden = false;
    btn.addEventListener("click", function () {
      if (!deferredPrompt) {
        if (hint) hint.textContent = "Tarayıcı menüsünden 'Ana ekrana ekle' seçeneğini kullanın.";
        return;
      }
      deferredPrompt.prompt();
      deferredPrompt.userChoice.then(function (choice) {
        if (choice && choice.outcome === "accepted") toast("Kurulum başlatıldı.", "ok");
        deferredPrompt = null;
        btn.hidden = true;
      });
    });
  }

  /* ------------------------------------------------------------- çevrimiçi */

  function bindConnectivity() {
    function update() {
      // navigator.onLine yalnız bir ipucudur ve yanlış olabilir. Şeridin
      // gösterilmesi/gizlenmesi gerçek istek sonucuna bağlıdır (markOnline /
      // markOffline). Burada yalnız çevrimiçi olayında durumu tazeliyoruz.
      if (navigator.onLine) refreshStatusDot();
    }
    window.addEventListener("online", update);
    window.addEventListener("offline", function () {
      // Tarayıcı çevrimdışı olduğunu bildirdi: bir sonraki istek zaten
      // markOffline çağıracak; burada ek bir şey yapmıyoruz.
    });
  }

  /* ------------------------------------------------------------------ başlat */

  function boot() {
    bindConnectivity();
    refreshStatusDot();
    registerServiceWorker();

    switch (PAGE) {
      case "dashboard": initDashboard(); break;
      case "operatorler": initOperators(); break;
      case "canli": initLive(); break;
      case "randevu": initRandevu(); break;
      case "ayarlar": initSettings(); bindInstall(); break;
      default: break;
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
