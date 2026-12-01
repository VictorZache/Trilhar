(function () {
  var root = document.getElementById("hq-app");
  if (!root) return;

  var dadosEl = document.getElementById("hq-dados-json");
  if (!dadosEl) return;

  var dados = JSON.parse(dadosEl.textContent);
  var cenas = dados.cenas || [];
  var fechamento = dados.fechamento || {};

var estado = {
    fase: "cenas",
    cenaIdx: 0,
    etapaIdx: 0,
    appAberto: "desktop",
    codeMenuAberto: false,
    urlCopiada: false,
    comandoValidado: false,
    repoClonado: false,
    feedback: null,
    cenasConcluidas: [],
    respostasQuiz: {},
    quizConferido: false
  };

  var ICONS = {
    win: '<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M3 3h8v8H3V3zm10 0h8v8h-8V3zM3 13h8v8H3v-8zm10 0h8v8h-8v-8z"/></svg>',
    browser: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" fill="#3b82f6"/><circle cx="12" cy="12" r="4" fill="#ffffff"/><path d="M12 2a10 10 0 0 1 8.66 5H12V2z" fill="#ef4444"/><path d="M3.34 7A10 10 0 0 0 12 22l4-6.93A4 4 0 0 1 8 12H3.34z" fill="#22c55e"/></svg>',
    ia: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none"><rect width="24" height="24" rx="6" fill="#7c3aed"/><path d="M12 5l1.6 4.4L18 11l-4.4 1.6L12 17l-1.6-4.4L6 11l4.4-1.6L12 5z" fill="#ffffff"/></svg>',
    cmd: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none"><rect x="2" y="4" width="20" height="16" rx="3" fill="#0c0c0c" stroke="#94a3b8" stroke-width="1.5"/><path d="M6 10l3 2.5L6 15M11 15h5" stroke="#22c55e" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    vscode: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none"><rect width="24" height="24" rx="5" fill="#1e293b"/><path d="M17.5 4.5L10 11.2 6.5 8.5 5 9.6l3.3 2.4L5 14.4l1.5 1.1 3.5-2.7 7.5 6.7 2.5-1.2V5.7l-2.5-1.2z" fill="#38bdf8"/></svg>',
    octocat: '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"/></svg>',
    copy: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    check: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>'
  };

  function copiarTexto(texto) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(texto).catch(function () {});
    }
  }

  function renderBalao(b) {
    var cls = "hq-balao hq-balao--" + (b.tipo || "fala");
    var autor = b.personagem ? '<span class="hq-balao-autor">' + b.personagem + "</span>" : "";
    return '<div class="' + cls + '">' + autor + b.texto + "</div>";
  }

  function tentarAcao(app, elemento) {
    var cena = cenas[estado.cenaIdx];
    var etapa = cena.etapas[estado.etapaIdx];
    if (!etapa) return;

    if (etapa.alvo.app === app && etapa.alvo.elemento === elemento) {
      estado.appAberto = app;
      if (elemento === "btn_copiar_https") estado.urlCopiada = true;
      if (elemento === "btn_validar_comando_ia") estado.comandoValidado = true;
      if (elemento === "btn_executar_clone") estado.repoClonado = true;

      estado.feedback = { tipo: "sucesso", texto: etapa.feedback_sucesso };
      estado.etapaIdx += 1;

      if (estado.etapaIdx >= cena.etapas.length) {
        if (estado.cenasConcluidas.indexOf(cena.id) === -1) {
          estado.cenasConcluidas.push(cena.id);
        }
      }
    } else {
      estado.feedback = { tipo: "erro", texto: etapa.feedback_erro };
    }
    render();
  }

  function renderJanelaSO(cena) {
    var repo = cena.repositorio_alvo || {};
    var app = estado.appAberto;
    if (app === "desktop") return "";

    if (app === "navegador_github") {
      return (
        '<div class="pc-app-window">' +
        '<div class="safari-bar">' +
        '<div class="mac-dots"><span class="mac-dot mac-dot--red"></span><span class="mac-dot mac-dot--yellow"></span><span class="mac-dot mac-dot--green"></span></div>' +
        '<div class="safari-url">🔒 github.com/' + (repo.nome || "") + "</div>" +
        '<button type="button" class="pc-win-close" data-minimizar="1">✕</button>' +
        "</div>" +
        '<div class="pc-win-body">' +
        '<div class="gh-header">' + ICONS.octocat + "<span>" + (repo.nome || "") + "</span></div>" +
        '<div class="gh-content">' +
        '<div class="gh-repo-bar">' +
        '<span style="font-size:0.7rem;color:#57606a;">Branch: <strong>' + (repo.branch || "main") + "</strong></span>" +
        '<button type="button" class="gh-code-btn" id="btn-toggle-gh-code">' +
        (estado.urlCopiada ? "<> Code ✓" : "<> Code (HTTPS) ▾") +
        "</button></div>" +
        (estado.codeMenuAberto || estado.urlCopiada
          ? '<div class="gh-code-popover">' +
            '<div class="gh-code-popover-title">Clone via HTTPS</div>' +
            '<div class="copy-box">' +
            "<span>" + (repo.url_https || "") + "</span>" +
            '<button type="button" class="copy-btn" data-acao="navegador_github:btn_copiar_https" title="Copiar URL">' +
            (estado.urlCopiada ? "Copiado ✓" : "Copiar") +
            "</button></div></div>"
          : "") +
        '<div class="gh-files">' +
        '<div class="gh-file-row"><span>📁 backend/</span><span>app inicial</span></div>' +
        '<div class="gh-file-row"><span>📄 README.md</span><span>instruções</span></div>' +
        '<div class="gh-file-row"><span>📄 requirements.txt</span><span>dependências</span></div>' +
        "</div></div></div></div>"
      );
    }

    if (app === "assistente_ia") {
      return (
        '<div class="pc-app-window">' +
        '<div class="pc-win-titlebar pc-win-titlebar--dark"><span>Assistente de IA</span><button type="button" class="pc-win-close" data-minimizar="1">✕</button></div>' +
        '<div class="ia-chat-shell">' +
        '<div class="ia-chat-messages">' +
        '<div class="ia-msg ia-msg--user">Já tenho a URL HTTPS do repositório. Qual comando uso no terminal para baixar uma cópia para o meu PC?</div>' +
        '<div class="ia-msg ia-msg--bot">' +
        '<div class="ia-bot-head"><span class="ia-avatar"></span><span>Assistente de IA</span></div>' +
        '<div>Para baixar um repositório remoto pela primeira vez, use <strong>git clone</strong>. Cuidado: comandos como <code>git reset --hard</code> apagam alterações locais. Qual você valida?</div>' +
        '<button type="button" class="ia-choice-btn ' + (estado.comandoValidado ? "ia-choice-btn--ok" : "") + '" data-acao="assistente_ia:btn_validar_comando_ia">' +
        (estado.comandoValidado ? "✓ Validado: git clone <url>" : "✓ Validar: git clone <url> (baixa cópia local)") +
        "</button>" +
        '<button type="button" class="ia-choice-btn" data-acao="assistente_ia:btn_comando_perigoso">⚠ Executar: git reset --hard (apaga alterações locais)</button>' +
        "</div></div>" +
        '<div class="ia-composer">' +
        '<span class="ia-avatar"></span>' +
        '<input type="text" class="ia-composer-input" placeholder="Escreva sua pergunta..." disabled>' +
        '<span class="ia-composer-icons">' +
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>' +
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>' +
        "</span></div></div></div>"
      );
    }

    if (app === "terminal") {
      var cmd = "git clone " + (repo.url_https || "");
      var termLines = estado.repoClonado
        ? '<div class="term-line" style="animation-delay:0.05s">> ' + cmd + "</div>" +
          '<div class="term-line term-line--ok" style="animation-delay:0.35s">✓ Conectando ao GitHub (HTTPS)...</div>' +
          '<div class="term-line term-line--ok" style="animation-delay:0.70s">✓ Recebendo objetos de projeto-trilhar...</div>' +
          '<div class="term-line term-line--info" style="animation-delay:1.05s">i Pasta local \'projeto-trilhar\' criada.</div>' +
          '<div class="term-line term-line--ok" style="animation-delay:1.35s">Success! Repositório conectado.</div>'
        : "<div>> aguardando comando...</div>";
      return (
        '<div class="pc-app-window">' +
        '<div class="magic-term">' +
        '<div class="magic-term-head">' +
        '<div class="mac-dots"><span class="mac-dot mac-dot--red"></span><span class="mac-dot mac-dot--yellow"></span><span class="mac-dot mac-dot--green"></span></div>' +
        '<button type="button" class="pc-win-close" data-minimizar="1">✕</button>' +
        "</div>" +
        '<div class="magic-term-body">' +
        "<div>" + termLines + "</div>" +
        '<button type="button" class="cmd-run-btn" data-acao="terminal:btn_executar_clone">' +
        (estado.repoClonado ? "Clonado com sucesso ✓" : "Executar: " + cmd) +
        "</button></div></div></div>"
      );
    }

    if (app === "vscode") {
      return (
        '<div class="pc-app-window">' +
        '<div class="pc-win-titlebar pc-win-titlebar--dark"><span>Visual Studio Code — projeto-trilhar</span><button type="button" class="pc-win-close" data-minimizar="1">✕</button></div>' +
        '<div class="vscode-shell">' +
        '<div class="vscode-workbench">' +
        '<div class="vscode-activity">' +
        '<span class="vscode-act-item vscode-act-item--active" title="Explorador"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg></span>' +
        '<span class="vscode-act-item" title="Pesquisar"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg></span>' +
        '<span class="vscode-act-item" title="Controle de Código"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><line x1="6" y1="9" x2="6" y2="21"/></svg><span class="vscode-act-badge">1</span></span>' +
        '<span class="vscode-act-item" title="Extensões"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg></span>' +
        "</div>" +
        '<div class="vscode-sidebar">' +
        '<div style="font-size:0.54rem;color:#9ca3af;letter-spacing:0.05em;margin-bottom:0.25rem;">EXPLORADOR</div>' +
        '<div style="color:#e2e8f0;font-weight:600;">▾ PROJETO-TRILHAR</div>' +
        '<div style="padding-left:0.45rem;">▾ backend<br>' +
        '<span style="padding-left:0.45rem;color:#93c5fd;">▸ app</span><br>' +
        '<span style="padding-left:0.45rem;color:#fde047;">🐍 main.py</span><br>' +
        '📘 README.md<br>📄 requirements.txt</div>' +
        "</div>" +
        '<div class="vscode-main">' +
        '<div class="vscode-tabs"><span class="vscode-tab vscode-tab--active">🐍 main.py</span><span class="vscode-tab">📘 README.md</span></div>' +
        '<div class="vscode-editor">' +
        (estado.repoClonado
          ? '<div><span class="vscode-ln">1</span><span style="color:#6a9955;"># projeto-trilhar (branch: main)</span></div>' +
            '<div><span class="vscode-ln">2</span><span style="color:#c586c0;">from</span> <span style="color:#4ec9b0;">fastapi</span> <span style="color:#c586c0;">import</span> <span style="color:#9cdcfe;">FastAPI</span></div>' +
            '<div><span class="vscode-ln">3</span><span style="color:#9cdcfe;">app</span> = <span style="color:#dcdcaa;">FastAPI</span>(title=<span style="color:#ce9178;">"Trilhar"</span>)</div>' +
            '<div><span class="vscode-ln">4</span><span style="color:#dcdcaa;">print</span>(<span style="color:#ce9178;">"Repositório conectado!"</span>)</div>'
          : '<div><span class="vscode-ln">1</span><span style="color:#9ca3af;">Nenhuma pasta conectada ainda.</span></div>') +
        "</div>" +
        '<div class="vscode-terminal">' +
        '<div class="vscode-term-tabs"><span>PROBLEMAS</span><span>SAÍDA</span><span class="ativo">TERMINAL</span></div>' +
        (estado.repoClonado
          ? '<div style="color:#9ca3af;">PS C:\\Estagiario\\projeto-trilhar> <span style="color:#e2e8f0;">git status</span></div>' +
            '<div style="color:#4ade80;">On branch main — Your branch is up to date with \'origin/main\'.</div>'
          : '<div style="color:#9ca3af;">Aguardando clonagem do repositório...</div>') +
        "</div></div></div>" +
        '<div class="vscode-statusbar"><span>🌿 main* · ✓ 0 ⚠ 0</span><span>Python 3.12 · UTF-8</span></div>' +
        "</div></div>"
      );
    }
    return "";
  }

  function renderCena() {
    var cena = cenas[estado.cenaIdx];
    var html =
      '<div class="hq-topbar">' +
      "<strong>" + cena.titulo + "</strong>" +
      '<span class="hq-step-pill">Cena ' + (estado.cenaIdx + 1) + " de " + cenas.length + "</span>" +
      "</div>";

    if (cena.tipo_cena === "hq") {
      html += '<div class="hq-panel">';
      html += '<div class="hq-scene-art"><img src="' + cena.visual.src + '" alt="' + cena.titulo + '"></div>';
      html += '<div class="hq-baloes">' + (cena.baloes || []).map(renderBalao).join("") + "</div>";
      html += '<div class="hq-actions"><button type="button" class="btn btn-primary" id="btn-avancar-hq">' + (cena.acao_avancar || "Continuar") + "</button></div>";
      html += "</div>";
      root.innerHTML = html;

      document.getElementById("btn-avancar-hq").onclick = function () {
        if (estado.cenasConcluidas.indexOf(cena.id) === -1) estado.cenasConcluidas.push(cena.id);
        if (estado.cenaIdx + 1 < cenas.length) {
          estado.cenaIdx += 1;
          estado.etapaIdx = 0;
          estado.feedback = null;
        } else {
          estado.fase = "leitura";
        }
        render();
      };
      return;
    }

    var etapas = cena.etapas || [];
    var concluida = estado.etapaIdx >= etapas.length;
    var etapaAtual = concluida ? null : etapas[estado.etapaIdx];

    if (etapaAtual && etapaAtual.balao) html += renderBalao(etapaAtual.balao);
    if (estado.feedback) {
      html += '<div class="pc-feedback pc-feedback--' + estado.feedback.tipo + '">' + estado.feedback.texto + "</div>";
    }

    html +=
      '<div class="pc-stage">' +
      '<img class="pc-stage-bg" src="' + cena.visual.src + '" alt="Mesa de trabalho">' +
      '<div class="pc-screen-overlay">' +
      '<div class="pc-desktop-area">' +
      '<div class="pc-icons-grid">' +
      '<button type="button" class="pc-desktop-icon" data-acao="navegador_github:icone_navegador">' + ICONS.browser + "<span>Navegador</span></button>" +
      '<button type="button" class="pc-desktop-icon" data-acao="assistente_ia:icone_ia">' + ICONS.ia + "<span>IA</span></button>" +
      '<button type="button" class="pc-desktop-icon" data-acao="terminal:icone_terminal">' + ICONS.cmd + "<span>Prompt</span></button>" +
      '<button type="button" class="pc-desktop-icon" data-acao="vscode:icone_vscode">' + ICONS.vscode + "<span>VS Code</span></button>" +
      "</div>" +
      renderJanelaSO(cena) +
      "</div>" +
      '<div class="pc-dock-wrap">' +
      '<div class="pc-dock-pill">' +
      '<button type="button" class="pc-task-btn ' + (estado.appAberto === "navegador_github" ? "ativo" : "") + '" data-acao="navegador_github:icone_navegador" title="Navegador">' + ICONS.browser + "</button>" +
      '<button type="button" class="pc-task-btn ' + (estado.appAberto === "assistente_ia" ? "ativo" : "") + '" data-acao="assistente_ia:icone_ia" title="Assistente de IA">' + ICONS.ia + "</button>" +
      '<button type="button" class="pc-task-btn ' + (estado.appAberto === "terminal" ? "ativo" : "") + '" data-acao="terminal:icone_terminal" title="Terminal">' + ICONS.cmd + "</button>" +
      '<button type="button" class="pc-task-btn ' + (estado.appAberto === "vscode" ? "ativo" : "") + '" data-acao="vscode:icone_vscode" title="VS Code">' + ICONS.vscode + "</button>" +
      "</div>" +
      '<span class="pc-stage-badge">Etapa ' + Math.min(estado.etapaIdx + 1, etapas.length) + "/" + etapas.length + "</span>" +
      "</div></div></div>";

    if (concluida) {
      html += '<div style="display:flex; justify-content:flex-end;"><button type="button" class="btn btn-primary" id="btn-proxima-cena">Continuar história</button></div>';
    }

    root.innerHTML = html;

    root.querySelectorAll("[data-acao]").forEach(function (btn) {
      btn.onclick = function () {
        var copyTxt = btn.getAttribute("data-copy-text");
        if (copyTxt) copiarTexto(copyTxt);
        var partes = btn.getAttribute("data-acao").split(":");
        tentarAcao(partes[0], partes[1]);
      };
    });
    
    root.querySelectorAll("[data-minimizar]").forEach(function (btn) {
      btn.onclick = function () {
        estado.appAberto = "desktop";
        render();
      };
    });

    var btnCodeToggle = document.getElementById("btn-toggle-gh-code");
    if (btnCodeToggle) {
      btnCodeToggle.onclick = function () {
        estado.codeMenuAberto = !estado.codeMenuAberto;
        render();
      };
    }

    var btnProx = document.getElementById("btn-proxima-cena");
    if (btnProx) {
      btnProx.onclick = function () {
        estado.cenaIdx += 1;
        estado.feedback = null;
        render();
      };
    }
  }

  function renderLeitura() {
    var blocos = fechamento.leitura || [];
    var t1 = blocos[0] ? blocos[0].texto : "Quando você roda git clone <URL-HTTPS>, o Git cria uma cópia completa do projeto no seu computador conectada ao repositório original.";
    var t2 = blocos[1] ? blocos[1].texto : "O Terminal permite conversar diretamente com ferramentas como Git, Python e Node.js por meio de comandos curtos e precisos.";
    var t3 = blocos[2] ? blocos[2].texto : "Assistentes de IA ajudam muito, mas sempre leia o que um comando faz antes de executá-lo.";

    var html =
      '<div class="hq-topbar"><strong>Revisão — O que você aprendeu</strong><span class="hq-step-pill">Etapa 1 de 3: Leitura</span></div>' +
      '<div class="readme-shell">' +
      '<div class="readme-topbar">' +
      '<span class="readme-topbar-file">' + ICONS.octocat + '<span>README.md — Introdução ao GitHub</span></span>' +
      '<div class="readme-badges">' +
      '<span class="readme-badge">🌿 Branch: main</span>' +
      '<span class="readme-badge">📦 git clone</span>' +
      '<span class="readme-badge">🤖 IA com senso crítico</span>' +
      "</div></div>" +
      '<div class="readme-body">' +
      '<div class="readme-hero">' +
      "<h2>🚀 Guia Rápido: Conectando ao Repositório</h2>" +
      "<p>Resumo prático da sua primeira missão na empresa: localizar o código no GitHub, validar o comando com segurança e trazer o projeto para a sua máquina.</p>" +
      "</div>" +
      '<div class="readme-section">' +
      "<h3>📦 1. Clonando um repositório (git clone)</h3>" +
      "<p>" + t1 + "</p>" +
      '<div class="readme-code-win">' +
      '<div class="readme-code-head"><span>● ● ●   Terminal — Exemplo de execução</span><span>bash / PowerShell</span></div>' +
      '<pre class="readme-code-pre">' +
      '<span style="color:#6f95ff;">$</span> <span style="color:#fde047;">git clone</span> <span style="color:#93c5fd;">https://github.com/empresa-tech/projeto-trilhar.git</span>\n' +
      '<span style="color:#94a3b8;">Cloning into \'projeto-trilhar\'...</span>\n' +
      '<span style="color:#4ade80;">Receiving objects: 100% (42/42), done.</span>' +
      "</pre></div>" +
      '<div class="readme-callout"><strong>💡 Dica:</strong> Você encontra a URL HTTPS clicando no botão verde <strong><> Code</strong> na página principal do repositório no GitHub.</div>' +
      "</div>" +
      '<div class="readme-section">' +
      "<h3>💻 2. Terminal no dia a dia de desenvolvimento</h3>" +
      "<p>" + t2 + "</p>" +
      '<table class="readme-table">' +
      "<thead><tr><th>Comando</th><th>O que faz</th><th>Quando usar</th></tr></thead>" +
      "<tbody>" +
      "<tr><td><code>git clone <url></code></td><td>Baixa uma cópia conectada do projeto</td><td>Na primeira vez que você entra no projeto</td></tr>" +
      "<tr><td><code>cd projeto-trilhar</code></td><td>Entra na pasta recém-criada</td><td>Logo após concluir o clone</td></tr>" +
      "<tr><td><code>git status</code></td><td>Mostra a branch atual e arquivos alterados</td><td>Antes e depois de editar código</td></tr>" +
      "</tbody></table>" +
      "</div>" +
      '<div class="readme-section">' +
      "<h3>🛡️ 3. Usando a IA com senso crítico</h3>" +
      "<p>" + t3 + "</p>" +
      '<div class="readme-compare">' +
      '<div class="readme-compare-card readme-compare-card--ok"><strong>✅ Comando Seguro</strong><br><code>git clone <url></code><br>Apenas cria uma cópia local do repositório remoto sem apagar nada.</div>' +
      '<div class="readme-compare-card readme-compare-card--warn"><strong>⛔ Comando Destrutivo</strong><br><code>git reset --hard</code><br>Apaga alterações locais não salvas. Nunca rode sem ter certeza!</div>' +
      "</div></div>" +
      '<ul class="readme-checklist">' +
      "<li><span>✅</span> <span>Encontrou o repositório e clicou em <strong><> Code</strong> para copiar a URL HTTPS</span></li>" +
      "<li><span>✅</span> <span>Consultou a IA e filtrou o comando seguro (<code>git clone</code>)</span></li>" +
      "<li><span>✅</span> <span>Executou a clonagem no Terminal e validou os arquivos no VS Code</span></li>" +
      "</ul>" +
      '<div style="display:flex; justify-content:flex-end;">' +
      '<button type="button" class="btn btn-primary" id="btn-ir-quiz">Ir para o Quiz →</button>' +
      "</div></div></div>";

    root.innerHTML = html;
    document.getElementById("btn-ir-quiz").onclick = function () { estado.fase = "quiz"; render(); };
  }

  function renderQuiz() {
    var questoes = (fechamento.quiz && fechamento.quiz.questoes) || [];
    var html = '<div class="hq-topbar"><strong>Quiz Complementar</strong><span class="hq-step-pill">Etapa 2 de 3: Quiz</span></div><div class="alura-section">';
    questoes.forEach(function (q, idx) {
      html += '<div class="alura-card"><h4>' + (idx + 1) + ". " + q.pergunta + '</h4><div class="quiz-options" style="margin-top:0.75rem;">';
      q.opcoes.forEach(function (op, opIdx) {
        var checked = estado.respostasQuiz[q.id] === opIdx ? "checked" : "";
        html += '<label class="quiz-option"><input type="radio" name="hq_' + q.id + '" value="' + opIdx + '" ' + checked + "> " + op + "</label>";
      });
      html += "</div>";
      if (estado.quizConferido) {
        var acertou = estado.respostasQuiz[q.id] === q.correta_idx;
        html += '<div class="pc-feedback pc-feedback--' + (acertou ? "sucesso" : "erro") + '" style="margin-top:0.75rem;">' + q.explicacao + "</div>";
      }
      html += "</div>";
    });
    html +=
      '<div style="display:flex; justify-content:space-between; gap:0.75rem; flex-wrap:wrap;">' +
      '<button type="button" class="btn btn-outline" id="btn-conferir-quiz">Conferir explicações</button>' +
      '<button type="button" class="btn btn-primary" id="btn-ir-refs">Avançar para Referências</button></div></div>';
    root.innerHTML = html;

    questoes.forEach(function (q) {
      root.querySelectorAll('input[name="hq_' + q.id + '"]').forEach(function (radio) {
        radio.onchange = function () { estado.respostasQuiz[q.id] = parseInt(radio.value, 10); };
      });
    });
    document.getElementById("btn-conferir-quiz").onclick = function () { estado.quizConferido = true; render(); };
    document.getElementById("btn-ir-refs").onclick = function () {
      if (Object.keys(estado.respostasQuiz).length < questoes.length) {
        alert("Responda todas as perguntas do quiz antes de avançar.");
        return;
      }
      estado.fase = "referencias";
      render();
    };
  }

  function renderReferencias() {
    var refs = fechamento.referencias || [];
    var html =
      '<div class="hq-topbar"><strong>Referências de Estudo</strong><span class="hq-step-pill">Etapa 3 de 3: Referências</span></div>' +
      '<div class="alura-section"><p style="color:var(--muted-foreground);">Quer aprofundar? Salve estes materiais oficiais e gratuitos:</p>' +
      refs.map(function (r) {
        return '<a class="alura-ref-link" href="' + r.url + '" target="_blank" rel="noopener noreferrer"><span><strong>' + r.titulo + '</strong><br><small style="color:var(--muted-foreground);">' + r.fonte + "</small></span><span>Abrir ↗</span></a>";
      }).join("") +
      '<div style="display:flex; justify-content:flex-end; margin-top:0.5rem;"><button type="button" class="btn btn-primary" id="btn-finalizar-hq">Concluir Missão</button></div></div>';
    root.innerHTML = html;
    document.getElementById("btn-finalizar-hq").onclick = function () {
      document.getElementById("resposta-hidden").value = JSON.stringify({
        cenas_concluidas: estado.cenasConcluidas,
        respostas_quiz: estado.respostasQuiz
      });
      document.getElementById("jogo-form").submit();
    };
  }

  function render() {
    if (estado.fase === "cenas") return renderCena();
    if (estado.fase === "leitura") return renderLeitura();
    if (estado.fase === "quiz") return renderQuiz();
    return renderReferencias();
  }

  render();
})();