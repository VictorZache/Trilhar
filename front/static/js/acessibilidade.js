(function () {
  var STORAGE_KEY = "trilhar_a11y_prefs";
  var FONTES_LEGIVEIS = [
    "arial",
    "verdana",
    "tahoma",
    "roboto",
    "open sans",
    "inter",
    "system-ui",
    "segoe ui"
  ];
  var MODOS_DALTONISMO = [
    { id: "off", label: "Desativado" },
    { id: "protanopia", label: "Protanopia" },
    { id: "deuteranopia", label: "Deuteranopia" },
    { id: "tritanopia", label: "Tritanopia" },
    { id: "achromatopsia", label: "Acromatopsia" }
  ];

  var padrao = {
    fontScale: 100,
    readableFont: false,
    highlightLinks: false,
    highContrast: false,
    colorblind: "off",
    focusRing: false
  };

  function carregarPrefs() {
    try {
      var salvo = localStorage.getItem(STORAGE_KEY);
      if (!salvo) return Object.assign({}, padrao);
      return Object.assign({}, padrao, JSON.parse(salvo));
    } catch (e) {
      return Object.assign({}, padrao);
    }
  }

  function salvarPrefs(prefs) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
    } catch (e) {
      /* ignora falha se storage estiver bloqueado */
    }
  }

  function fonteOriginalJaEhLegivel() {
    if (!document.body || !window.getComputedStyle) return false;
    var computed = window.getComputedStyle(document.body).fontFamily.toLowerCase();
    return FONTES_LEGIVEIS.some(function (f) {
      return computed.indexOf(f) !== -1;
    });
  }

  var prefs = carregarPrefs();

  var root = document.getElementById("a11y-widget-root");
  if (!root) return;

  var trigger = document.getElementById("a11y-widget-trigger");
  var panel = document.getElementById("a11y-widget-panel");
  var closeBtn = document.getElementById("a11y-widget-close");
  var btnFontDec = document.getElementById("a11y-font-dec");
  var btnFontInc = document.getElementById("a11y-font-inc");
  var fontValueEl = document.getElementById("a11y-font-value");
  var btnReadable = document.getElementById("a11y-btn-readable");
  var readableNote = document.getElementById("a11y-readable-note");
  var btnLinks = document.getElementById("a11y-btn-links");
  var btnContrast = document.getElementById("a11y-btn-contrast");
  var btnColorblind = document.getElementById("a11y-btn-colorblind");
  var btnFocus = document.getElementById("a11y-btn-focus");
  var btnSkip = document.getElementById("a11y-btn-skip");
  var btnReset = document.getElementById("a11y-btn-reset");
  var liveEl = document.getElementById("a11y-live-region");

  function anunciar(msg) {
    if (liveEl) liveEl.textContent = msg;
  }

  function aplicarEstado() {
    var html = document.documentElement;
    html.style.fontSize = prefs.fontScale + "%";

    var jaLegivel = fonteOriginalJaEhLegivel();
    if (prefs.readableFont && !jaLegivel) {
      html.setAttribute("data-a11y-readable-font", "true");
    } else {
      html.removeAttribute("data-a11y-readable-font");
      if (jaLegivel && prefs.readableFont) {
        prefs.readableFont = false;
      }
    }

    if (prefs.highlightLinks) {
      html.setAttribute("data-a11y-highlight-links", "true");
    } else {
      html.removeAttribute("data-a11y-highlight-links");
    }

    if (prefs.highContrast) {
      html.setAttribute("data-a11y-contrast", "true");
    } else {
      html.removeAttribute("data-a11y-contrast");
    }

    if (prefs.colorblind && prefs.colorblind !== "off") {
      html.setAttribute("data-a11y-colorblind", prefs.colorblind);
    } else {
      html.removeAttribute("data-a11y-colorblind");
    }

    if (prefs.focusRing) {
      html.setAttribute("data-a11y-focus", "true");
    } else {
      html.removeAttribute("data-a11y-focus");
    }

    // Atualiza interface do painel
    fontValueEl.textContent = prefs.fontScale + "%";
    btnFontDec.disabled = prefs.fontScale <= 90;
    btnFontInc.disabled = prefs.fontScale >= 150;

    btnReadable.setAttribute("aria-pressed", prefs.readableFont ? "true" : "false");
    btnReadable.querySelector(".a11y-widget-status").textContent = jaLegivel
      ? "Já legível"
      : prefs.readableFont
      ? "Ativo"
      : "Off";
    if (readableNote) {
      readableNote.hidden = !jaLegivel;
    }

    btnLinks.setAttribute("aria-pressed", prefs.highlightLinks ? "true" : "false");
    btnLinks.querySelector(".a11y-widget-status").textContent = prefs.highlightLinks ? "Ativo" : "Off";

    btnContrast.setAttribute("aria-pressed", prefs.highContrast ? "true" : "false");
    btnContrast.querySelector(".a11y-widget-status").textContent = prefs.highContrast ? "Ativo" : "Off";

    var modoAtual = MODOS_DALTONISMO.find(function (m) {
      return m.id === prefs.colorblind;
    }) || MODOS_DALTONISMO[0];
    btnColorblind.setAttribute("aria-pressed", modoAtual.id !== "off" ? "true" : "false");
    btnColorblind.querySelector(".a11y-widget-status").textContent = modoAtual.label;

    btnFocus.setAttribute("aria-pressed", prefs.focusRing ? "true" : "false");
    btnFocus.querySelector(".a11y-widget-status").textContent = prefs.focusRing ? "Ativo" : "Off";

    salvarPrefs(prefs);
  }

  function abrirFecharPainel(abrir) {
    var estaAberto = typeof abrir === "boolean" ? abrir : !panel.classList.contains("a11y-widget-open");
    panel.classList.toggle("a11y-widget-open", estaAberto);
    trigger.setAttribute("aria-expanded", estaAberto ? "true" : "false");
    if (estaAberto) {
      closeBtn.focus();
    } else {
      trigger.focus();
    }
  }

  trigger.addEventListener("click", function () {
    abrirFecharPainel();
  });

  closeBtn.addEventListener("click", function () {
    abrirFecharPainel(false);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && panel.classList.contains("a11y-widget-open")) {
      abrirFecharPainel(false);
    }
  });

  btnFontDec.addEventListener("click", function () {
    if (prefs.fontScale > 90) {
      prefs.fontScale -= 10;
      aplicarEstado();
      anunciar("Tamanho da fonte ajustado para " + prefs.fontScale + "%");
    }
  });

  btnFontInc.addEventListener("click", function () {
    if (prefs.fontScale < 150) {
      prefs.fontScale += 10;
      aplicarEstado();
      anunciar("Tamanho da fonte ajustado para " + prefs.fontScale + "%");
    }
  });

  btnReadable.addEventListener("click", function () {
    if (fonteOriginalJaEhLegivel()) {
      anunciar("A fonte padrão da página já é legível.");
      return;
    }
    prefs.readableFont = !prefs.readableFont;
    aplicarEstado();
    anunciar("Fonte legível " + (prefs.readableFont ? "ativada" : "desativada"));
  });

  btnLinks.addEventListener("click", function () {
    prefs.highlightLinks = !prefs.highlightLinks;
    aplicarEstado();
    anunciar("Destaque de links e botões " + (prefs.highlightLinks ? "ativado" : "desativado"));
  });

  btnContrast.addEventListener("click", function () {
    prefs.highContrast = !prefs.highContrast;
    aplicarEstado();
    anunciar("Alto contraste " + (prefs.highContrast ? "ativado" : "desativado"));
  });

  btnColorblind.addEventListener("click", function () {
    var idx = MODOS_DALTONISMO.findIndex(function (m) {
      return m.id === prefs.colorblind;
    });
    var proximo = MODOS_DALTONISMO[(idx + 1) % MODOS_DALTONISMO.length];
    prefs.colorblind = proximo.id;
    aplicarEstado();
    anunciar("Modo daltonismo: " + proximo.label);
  });

  btnFocus.addEventListener("click", function () {
    prefs.focusRing = !prefs.focusRing;
    aplicarEstado();
    anunciar("Destaque de foco do teclado " + (prefs.focusRing ? "ativado" : "desativado"));
  });

  btnSkip.addEventListener("click", function () {
    var alvo = document.getElementById("main-content") || document.querySelector("main") || document.querySelector(".app");
    if (alvo) {
      if (!alvo.hasAttribute("tabindex")) alvo.setAttribute("tabindex", "-1");
      alvo.focus();
      alvo.scrollIntoView({ behavior: "smooth" });
      abrirFecharPainel(false);
    }
  });

  btnReset.addEventListener("click", function () {
    prefs = Object.assign({}, padrao);
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch (e) {}
    aplicarEstado();
    anunciar("Configurações de acessibilidade restauradas para o padrão.");
  });

  aplicarEstado();
})();