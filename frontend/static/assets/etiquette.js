/* ==========================================================================
   Étiquette Claire : logique de la page
   - Appels réels : GET /health, POST /api/v1/ingredients/analyze,
     POST /api/v1/date/check
   - Aucun résultat n'est inventé : tout ce qui est affiché vient de l'API
     ou d'une saisie de l'utilisateur.
   ========================================================================== */
(function () {
  "use strict";

  // Même origine quand la page est servie par FastAPI (/ui/...),
  // sinon serveur local par défaut (ouverture directe du fichier, Live Server…).
  const API = location.protocol.startsWith("http") && location.pathname.startsWith("/ui")
    ? "" : "http://127.0.0.1:8000";
  const MAX_BYTES = 10 * 1024 * 1024;
  const MAX_SIDE = 4096;          // limite du backend
  const RESIZE_TO = 4000;         // marge de sécurité
  const ACCEPTED = ["image/jpeg", "image/png", "image/webp"];
  const TIMEOUT_MS = 180000;

  const $ = (id) => document.getElementById(id);
  const doctorEl = $("doctor");
  const state = { blob: null, name: "", url: null, controller: null, timer: null, stream: null,
                  devices: [], deviceIdx: 0, lastOcrText: null };

  // ── Utilitaires ─────────────────────────────────────────────────────────
  function esc(s) {
    if (s === null || s === undefined) return "";
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function safeUrl(u) {
    try { const p = new URL(u); return (p.protocol === "https:" || p.protocol === "http:") ? p.href : null; }
    catch (_) { return null; }
  }
  function fmtSize(b) { return b < 1024 * 1024 ? (b / 1024).toFixed(0) + " Ko" : (b / 1024 / 1024).toFixed(1) + " Mo"; }
  function icon(id) { return `<svg aria-hidden="true"><use href="#${id}"/></svg>`; }
  function plural(n, one, many) { return n + " " + (n > 1 ? many : one); }

  // ── Docteur et bulle ────────────────────────────────────────────────────
  function say(docState, title, text) {
    window.Doctor.setState(doctorEl, docState);
    const b = $("bubble"), t = $("bubble-text");
    b.classList.toggle("attention", docState === "attention");
    t.classList.remove("swap"); void t.offsetWidth; t.classList.add("swap");
    t.innerHTML = `<strong>${esc(title)}</strong>${esc(text)}`;
  }

  function setProgress(step) {
    const order = ["photo", "analyse", "resultats"];
    const idx = order.indexOf(step);
    document.querySelectorAll("#progress li").forEach((li) => {
      const i = order.indexOf(li.dataset.step);
      li.classList.toggle("active", i === idx);
      li.classList.toggle("done", i < idx);
    });
  }

  function showError(title, message, actions) {
    const slot = $("error-slot");
    const btns = (actions || []).map((a, i) =>
      `<button class="btn${i === 0 ? " btn-primary" : ""}" type="button" data-err="${i}">${a.icon ? icon(a.icon) : ""}${esc(a.label)}</button>`).join("");
    slot.innerHTML = `<div class="alert alert-error" role="alert">
        <span class="ai">${icon("i-alert")}</span>
        <div><h3>${esc(title)}</h3><p>${esc(message)}</p>
        ${btns ? `<div class="alert-actions">${btns}</div>` : ""}</div></div>`;
    (actions || []).forEach((a, i) => {
      const el = slot.querySelector(`[data-err="${i}"]`);
      if (el) el.addEventListener("click", a.run);
    });
  }
  function clearError() { $("error-slot").innerHTML = ""; }

  // ── Santé du service ────────────────────────────────────────────────────
  async function checkHealth() {
    const pill = $("api-status"), txt = pill.querySelector(".txt");
    try {
      const ctrl = new AbortController();
      const t = setTimeout(() => ctrl.abort(), 5000);
      const r = await fetch(API + "/health", { signal: ctrl.signal });
      clearTimeout(t);
      if (!r.ok) throw new Error();
      pill.className = "status-pill ok"; txt.textContent = "Service d'analyse connecté";
      return true;
    } catch (_) {
      pill.className = "status-pill down"; txt.textContent = "Service indisponible";
      return false;
    }
  }

  // ── Sélection et préparation de l'image ─────────────────────────────────
  function loadImage(url) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error("decode"));
      img.src = url;
    });
  }
  function canvasToBlob(canvas, q) {
    return new Promise((res) => canvas.toBlob((b) => res(b), "image/jpeg", q));
  }

  async function prepareImage(file) {
    // Renvoie { blob, w, h, note } ou lève une erreur avec { title, message }.
    if (file.type && !file.type.startsWith("image/")) {
      throw { title: "Ce fichier n'est pas une image", message: "Choisissez une photo au format JPEG, PNG ou WebP." };
    }
    const url = URL.createObjectURL(file);
    let img;
    try { img = await loadImage(url); }
    catch (_) {
      throw { title: "Image illisible par le navigateur",
        message: "Le format n'a pas pu être ouvert (par exemple HEIC sur iPhone). Exportez la photo en JPEG ou utilisez la caméra depuis cette page." };
    } finally { URL.revokeObjectURL(url); }
    let blob = file, note = "";
    const w = img.naturalWidth, h = img.naturalHeight;
    if (w > MAX_SIDE || h > MAX_SIDE || !ACCEPTED.includes(file.type) || file.size > MAX_BYTES) {
      const scale = Math.min(1, RESIZE_TO / Math.max(w, h));
      const c = $("work-canvas");
      c.width = Math.round(w * scale); c.height = Math.round(h * scale);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      blob = await canvasToBlob(c, 0.92);
      if (!blob || blob.size > MAX_BYTES) blob = await canvasToBlob(c, 0.8);
      note = `Adaptée localement (${w}×${h} → ${c.width}×${c.height} px) pour respecter les limites du serveur.`;
      if (!blob || blob.size > MAX_BYTES) {
        throw { title: "Image trop volumineuse", message: "Même réduite, l'image dépasse 10 Mo. Choisissez une photo plus légère." };
      }
    }
    return { blob, w, h, note };
  }

  async function acceptFile(file, sourceLabel) {
    clearError();
    if (!file) return;
    let prep;
    try { prep = await prepareImage(file); }
    catch (e) {
      showError(e.title, e.message);
      say("attention", "Je n'arrive pas à utiliser cette image.", e.message);
      return;
    }
    const { blob, w, h, note } = prep;
    if (state.url) URL.revokeObjectURL(state.url);
    state.url = URL.createObjectURL(blob);
    state.blob = blob;
    state.name = file.name || "photo-camera.jpg";

    $("preview-img").src = state.url;
    $("file-meta").innerHTML = [
      ["Source", sourceLabel],
      ["Fichier", state.name],
      ["Dimensions", `${w} × ${h} px`],
      ["Taille envoyée", fmtSize(blob.size)],
    ].map(([k, v]) => `<li><span>${esc(k)}</span><span>${esc(v)}</span></li>`).join("") +
      (note ? `<li><span class="small">${esc(note)}</span></li>` : "");

    $("dropzone").hidden = true;
    $("manual-panel").hidden = true;
    $("preview").hidden = false;
    $("results").hidden = true;
    setProgress("photo");
    const small = Math.max(w, h) < 900;
    say(small ? "attention" : "welcome",
      small ? "Photo reçue, mais petite." : "Photo bien reçue.",
      small ? `Elle ne fait que ${w}×${h} px : le texte risque d'être mal lu. Vous pouvez tout de même lancer l'analyse.`
            : "Vérifiez que la liste d'ingrédients est nette, puis lancez l'analyse.");
    $("analyse").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function clearPhoto() {
    if (state.url) URL.revokeObjectURL(state.url);
    Object.assign(state, { blob: null, name: "", url: null });
    $("preview").hidden = true; $("dropzone").hidden = false; $("manual-panel").hidden = true;
    $("file-input").value = ""; $("capture-input").value = "";
    clearError(); setProgress("photo");
  }

  // ── Analyse ─────────────────────────────────────────────────────────────
  function setLoading(on, title, sub) {
    $("loading").hidden = !on;
    $("work-card").classList.toggle("is-loading", on);
    const btn = $("analyze-btn");
    btn.disabled = on;
    btn.innerHTML = on ? `<span class="spinner"></span><span>Analyse en cours…</span>`
                       : `${icon("i-search")}<span>Analyser l'étiquette</span>`;
    ["manual-btn", "manual-only-btn"].forEach((id) => { const b = $(id); if (b) b.disabled = on; });
    clearInterval(state.timer);
    if (on) {
      $("loading-title").textContent = title;
      $("loading-sub").textContent = sub;
      const t0 = Date.now();
      $("loading-elapsed").textContent = "0 s écoulée";
      state.timer = setInterval(() => {
        const s = Math.round((Date.now() - t0) / 1000);
        $("loading-elapsed").textContent = `${s} s écoulée${s > 1 ? "s" : ""}`;
      }, 1000);
    }
  }

  async function post(form, mode) {
    clearError();
    setProgress("analyse");
    setLoading(true,
      mode === "image" ? "Lecture de l'étiquette en cours…" : "Analyse du texte en cours…",
      mode === "image" ? "Sur processeur, la lecture prend souvent entre 15 et 30 secondes. La première analyse peut être plus longue (chargement des modèles OCR)."
                       : "Recherche des additifs dans le texte fourni.");
    say("loading", mode === "image" ? "Je lis l'étiquette…" : "Je parcours votre texte…",
      "Je repère les codes E et les noms d'additifs connus de la base.");

    const ctrl = new AbortController();
    state.controller = ctrl;
    const timeout = setTimeout(() => ctrl.abort("timeout"), TIMEOUT_MS);
    try {
      const r = await fetch(API + "/api/v1/ingredients/analyze", { method: "POST", body: form, signal: ctrl.signal });
      let data = null;
      try { data = await r.json(); } catch (_) { /* réponse non JSON */ }
      if (!r.ok) {
        const detail = data && data.detail
          ? (Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join(" ; ") : data.detail)
          : `Le serveur a répondu avec le code ${r.status}.`;
        throw Object.assign(new Error(detail), { kind: "http", status: r.status });
      }
      if (!data) throw Object.assign(new Error("Réponse du serveur illisible."), { kind: "http" });
      if (mode === "text") data._submitted_text = state.pendingText;
      renderResults(data, mode);
    } catch (err) {
      setProgress("photo");
      if (err.name === "AbortError" || ctrl.signal.aborted) {
        const timedOut = ctrl.signal.reason === "timeout";
        showError(timedOut ? "Délai dépassé" : "Analyse annulée",
          timedOut ? "Le serveur n'a pas répondu à temps. Réessayez, de préférence avec une photo recadrée sur la liste d'ingrédients."
                   : "Aucun résultat n'a été produit.",
          [{ label: "Relancer", icon: "i-refresh", run: () => (mode === "image" ? analyzeImage() : analyzeText(state.pendingText)) }]);
        say("attention", timedOut ? "La lecture a pris trop de temps." : "Analyse interrompue.",
          "Je n'ai aucun résultat à vous montrer pour l'instant.");
      } else if (err.kind === "http") {
        showError("Le serveur a refusé l'analyse", err.message,
          [{ label: "Choisir une autre photo", icon: "i-upload", run: () => $("file-input").click() }]);
        say("attention", "Je ne peux pas analyser cette image.", err.message);
      } else {
        showError("Service d'analyse injoignable",
          "Impossible de contacter le serveur. Vérifiez qu'il est lancé (uvicorn sur le port 8000), puis réessayez.",
          [{ label: "Réessayer", icon: "i-refresh", run: () => (mode === "image" ? analyzeImage() : analyzeText(state.pendingText)) }]);
        say("attention", "Je n'arrive pas à joindre le service.", "Le serveur d'analyse semble arrêté. Aucun résultat n'a été produit.");
        checkHealth();
      }
    } finally {
      clearTimeout(timeout);
      state.controller = null;
      setLoading(false);
    }
  }

  function analyzeImage() {
    if (!state.blob) {
      showError("Aucune photo sélectionnée", "Importez ou prenez d'abord une photo de la liste d'ingrédients.");
      say("attention", "Il me manque une photo.", "Importez-en une ou utilisez la caméra.");
      return;
    }
    const fd = new FormData();
    const type = ACCEPTED.includes(state.blob.type) ? state.blob.type : "image/jpeg";
    const ext = type === "image/png" ? "png" : type === "image/webp" ? "webp" : "jpg";
    fd.append("file", new File([state.blob], `etiquette.${ext}`, { type }));
    post(fd, "image");
  }

  function analyzeText(text) {
    const t = (text || "").trim();
    if (!t) {
      showError("Texte vide", "Saisissez la liste d'ingrédients telle qu'elle figure sur l'emballage.");
      return;
    }
    state.pendingText = t;          // reste affiché après l'analyse manuelle
    const fd = new FormData();
    fd.append("text", t);
    post(fd, "text");
  }

  // ── Rendu des résultats ─────────────────────────────────────────────────
  function renderResults(d, mode) {
    const adds = Array.isArray(d.additives) ? d.additives : [];
    const known = adds.filter((a) => !a.is_unknown);
    const flagged = adds.filter((a) => a.is_negated || a.is_ambiguous || a.is_unknown);
    const uncertain = mode === "image" && !!d.ocr_uncertain;
    const partial = mode === "image" && !uncertain && !!d.quality_note;
    if (mode === "image") state.lastOcrText = d.ocr_text || null;

    $("results").hidden = false;
    setProgress("resultats");
    $("results-sub").textContent = mode === "image"
      ? "Données renvoyées par le service d'analyse à partir de votre photo, sans interprétation ajoutée."
      : "Analyse effectuée sur le texte que vous avez saisi ou corrigé.";

    // Synthèse
    const reading = mode === "text" ? ["ok", "Texte saisi", "Fourni par vous"]
      : uncertain ? ["bad", "Incertaine", "Résultats non fiables"]
      : partial ? ["warn", "Partielle", "Des mots ont pu être manqués"]
      : ["ok", "Exploitable", "À vérifier sur l'étiquette"];
    const dateCell = d.detected_date ? ["warn", "À confirmer", esc(d.detected_date)]
      : ["", "Non trouvée", "Saisie possible ci-dessous"];
    const flagCell = flagged.length ? ["warn", plural(flagged.length, "point", "points"), "demandent vérification"]
      : ["ok", "Aucun", "signalé par l'analyse"];
    const addCell = uncertain ? ["", "Non analysés", "Lecture insuffisante"]
      : [known.length ? "ok" : "", plural(known.length, "additif", "additifs"), "reconnus dans la base"];
    $("summary").innerHTML = [
      ["Lecture", ...reading], ["Additifs", ...addCell], ["Vérifications", ...flagCell], ["Date", ...dateCell],
    ].map(([k, cls, v, s]) => `<div class="chip-card ${cls}"><div class="k">${esc(k)}</div>
        <div class="v"><span class="dot"></span>${esc(v)}</div><div class="s">${s}</div></div>`).join("");

    // Avertissement OCR
    const slot = $("ocr-alert-slot");
    if (uncertain || partial) {
      slot.innerHTML = `<div class="alert alert-warn alert-strong" role="alert">
          <span class="ai">${icon("i-alert")}</span>
          <div><h3>${uncertain ? "Lecture incertaine : résultats incomplets" : "Lecture partielle : analyse possiblement incomplète"}</h3>
          <p>${esc(d.quality_note || "La qualité de lecture est insuffisante.")}</p>
          <p style="margin-top:6px">${uncertain
            ? "Les additifs n'ont pas été recherchés pour éviter un résultat trompeur. Reprenez la photo (plus près, à plat, sans reflet) ou corrigez le texte."
            : "Des additifs présents sur l'étiquette peuvent ne pas apparaître ci-dessous."}</p>
          <div class="alert-actions">
            <button class="btn btn-warn" type="button" data-retake>${icon("i-camera")}Reprendre la photo</button>
            <button class="btn" type="button" data-fix>${icon("i-text")}Corriger le texte</button>
          </div></div></div>`;
      slot.querySelector("[data-retake]").addEventListener("click", retake);
      slot.querySelector("[data-fix]").addEventListener("click", () => {
        $("correct-box").open = true; $("manual-text").focus();
        $("correct-box").scrollIntoView({ behavior: "smooth", block: "center" });
      });
    } else {
      slot.innerHTML = "";
    }

    // Texte lu
    const shown = mode === "text" ? (d._submitted_text || "") : d.ocr_text;
    $("ocr-text").innerHTML = shown ? esc(shown) : `<span class="ocr-empty">Aucun texte n'a pu être extrait de l'image.</span>`;
    $("ocr-method").textContent = mode === "image"
      ? `Méthode : ${d.ocr_method || "non précisée"}. Ce texte peut contenir des erreurs : comparez-le à l'étiquette.`
      : "Texte fourni par vous, analysé tel quel.";
    $("manual-text").value = mode === "image" ? (d.ocr_text || "") : (d._submitted_text || "");
    $("correct-box").open = uncertain || partial;

    // Date
    renderDateBlock(d);

    // Additifs
    const wrap = $("additives");
    wrap.innerHTML = adds.map((a, i) => additiveCard(a, i)).join("");
    const nf = $("not-found");
    if (d.not_found) {
      nf.innerHTML = `<div class="empty" style="margin-top:${adds.length ? 16 : 0}px">${icon("i-info")}
          <div><h3>${uncertain ? "Analyse des additifs non effectuée" : adds.length ? "À noter" : "Aucun additif reconnu"}</h3>
          <p>${esc(d.not_found)}</p></div></div>`;
    } else if (!adds.length) {
      nf.innerHTML = `<div class="empty">${icon("i-info")}<div><h3>Aucun additif reconnu</h3>
          <p>Cela ne prouve pas l'absence d'additifs dans le produit.</p></div></div>`;
    } else nf.innerHTML = "";

    $("disclaimer").textContent = d.disclaimer || "";
    renderIngredients(d.ingredients, mode);

    // Docteur
    if (uncertain) {
      say("attention", "Je ne peux pas bien lire cette photo.",
        "Je préfère ne rien affirmer : reprenez la photo de plus près ou corrigez le texte.");
    } else if (partial) {
      say("attention", "Lecture partielle.",
        `J'ai reconnu ${plural(known.length, "additif", "additifs")}, mais certains mots m'ont peut-être échappé. Vérifiez sur l'étiquette.`);
    } else if (flagged.length) {
      say("attention", "Lecture terminée, avec des points à vérifier.",
        `${plural(flagged.length, "mention demande", "mentions demandent")} une vérification sur l'emballage.`);
    } else if (known.length) {
      say("success", "Lecture terminée !",
        `J'ai reconnu ${plural(known.length, "additif", "additifs")}. Voici leurs fiches et leurs sources. Ce n'est pas un avis sur le produit.`);
    } else {
      say("success", "Lecture terminée.",
        "Je n'ai reconnu aucun additif de ma base, ce qui ne prouve pas leur absence.");
    }
    if (d.detected_date && !uncertain) {
      $("bubble-text").insertAdjacentHTML("beforeend",
        `<br><span class="small">Une date a été repérée : confirmez sa valeur et son type avant de la comparer.</span>`);
    }

    $("results").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // ── Ingrédients ordinaires (taxonomie Open Food Facts) ──────────────────
  function renderIngredients(ing, mode) {
    const card = $("ing-card");
    if (!ing || !Array.isArray(ing.items) || !ing.items.length) {
      card.hidden = false;
      $("ing-warn").innerHTML = "";
      $("ing-summary").innerHTML = "";
      $("ing-groups").innerHTML = `<div class="empty">${icon("i-info")}<div><h3>Aucun ingrédient lu</h3>
          <p>Aucune liste d'ingrédients exploitable n'a été extraite. Reprenez la photo ou saisissez le texte.</p></div></div>`;
      $("ing-attrib").textContent = "";
      return;
    }
    card.hidden = false;
    const items = ing.items;
    $("ing-warn").innerHTML = ing.reading_uncertain && mode === "image"
      ? `<div class="note warn" style="margin-bottom:12px"><b>Lecture incertaine.</b> Cette liste vient d'une lecture
          automatique incomplète : des ingrédients peuvent manquer ou être déformés. Comparez avec l'étiquette.</div>` : "";
    const c = ing.counts || {};
    $("ing-summary").innerHTML = [
      ["reconnu", "reconnus"], ["additif", "additifs"], ["partiel", "partiellement reconnus"], ["inconnu", "non reconnus"],
    ].map(([k, l]) => `<span class="isum ${k}"><b>${c[k] || 0}</b> ${l}</span>`).join("");

    const tag = (i) => (i.negated ? `<span class="itag neg">mention négative (« sans … »)</span>` : "")
      + (i.trace ? `<span class="itag trace">traces possibles</span>` : "");
    const chip = (i) => {
      if (i.status === "reconnu") {
        const same = (i.label || "").toLowerCase() === (i.read || "").toLowerCase();
        return `<li class="ichip ok">${esc(i.label)}${same ? "" : `<small>lu : « ${esc(i.read)} »</small>`}
            ${i.family ? `<small>famille : ${esc(i.family)}</small>` : ""}${tag(i)}${i.note ? `<small>${esc(i.note)}</small>` : ""}</li>`;
      }
      if (i.status === "additif") {
        return `<li class="ichip add"><b>${esc(i.additive_code)}</b> ${esc(i.read)}<small>additif : fiche ci-dessous</small>${tag(i)}</li>`;
      }
      if (i.status === "partiel") {
        return `<li class="ichip part">« ${esc(i.read)} »<small>seul « ${esc(i.label)} » est reconnu ; le reste est absent de la base ou mal lu</small>${tag(i)}</li>`;
      }
      if (i.status === "fonction") {
        return `<li class="ichip fn">${esc(i.read)}<small>fonction d'additif</small></li>`;
      }
      return `<li class="ichip unk">« ${esc(i.read)} »<small>${i.ocr_suspect ? "ressemble à une erreur de lecture" : "absent de la base ou mal lu"}</small>${tag(i)}</li>`;
    };
    const groups = [
      ["Ingrédients reconnus", (i) => i.status === "reconnu"],
      ["Additifs (détail dans les fiches)", (i) => i.status === "additif" || i.status === "fonction"],
      ["À vérifier : partiellement reconnus", (i) => i.status === "partiel"],
      ["Non reconnus : erreur de lecture ou mot absent de la base", (i) => i.status === "inconnu"],
    ];
    $("ing-groups").innerHTML = groups.map(([title, f]) => {
      const list = items.filter(f);
      return list.length ? `<h4 class="igroup">${esc(title)}</h4><ul class="ichips">${list.map(chip).join("")}</ul>` : "";
    }).join("") + `<p class="small" style="margin-top:10px">Reconnaissance par correspondance exacte (accents, pluriels et synonymes
      déclarés gérés). Aucun mot mal lu n'est « corrigé » automatiquement. Aucun avis de santé n'est tiré de cette liste.</p>`;
    const u = safeUrl(ing.attribution_url);
    $("ing-attrib").innerHTML = `${esc(ing.attribution || "")} ${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">Conditions d'utilisation</a>` : ""}`;
  }

  function additiveCard(a, i) {
    const cls = a.is_ambiguous ? "amb" : a.is_negated ? "neg" : a.is_unknown ? "unk" : "";
    const warn = a.ambiguity_warning ? `<div class="note amb"><b>Présence ambiguë.</b> ${esc(a.ambiguity_warning)}</div>`
      : a.negation_warning ? `<div class="note warn"><b>À vérifier.</b> ${esc(a.negation_warning)}</div>`
      : a.is_unknown ? `<div class="note unk">${esc(a.notes || "Code présent dans le texte mais absent de la base de référence.")}</div>` : "";
    const tags = [];
    if (a.category) tags.push(`<span class="tag green">${esc(a.category)}</span>`);
    if (a.is_preservative) tags.push(`<span class="tag">Conservateur</span>`);
    if (a.is_family) tags.push(`<span class="tag">Famille d'additifs</span>`);
    const rows = [];
    if (a.function && a.function !== a.category) rows.push(["Fonction", a.function]);
    if (!a.is_unknown) rows.push(["Évaluation EFSA", a.efsa_note || "Pas de note EFSA vérifiée disponible dans la base pour ce code."]);
    if (a.notes && !a.is_unknown) rows.push(["Limites", a.notes]);
    const url = safeUrl(a.source_url);
    return `<article class="acard ${cls}" style="animation-delay:${Math.min(i, 8) * 60}ms">
        <div class="acard-head"><span class="code">${esc(a.code)}</span>
          <div><h3>${esc(a.display_name)}</h3>
          ${a.matched_as ? `<div class="read-as">Lu dans le texte : <code>${esc(a.matched_as)}</code></div>` : ""}</div></div>
        ${warn}
        ${tags.length ? `<div class="tags">${tags.join("")}</div>` : ""}
        ${rows.map(([k, v]) => `<div class="kv"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span></div>`).join("")}
        ${url ? `<a class="src" href="${esc(url)}" target="_blank" rel="noopener">Source : ${esc(a.source_label || "référence")} ${icon("i-ext")}</a>` : ""}
        ${a.attribution ? `<div class="attrib">${esc(a.attribution)}</div>` : ""}
      </article>`;
  }

  // ── Date ────────────────────────────────────────────────────────────────
  const CTX = {
    production: "Date de production repérée : ce n'est ni une DLC ni une DDM.",
    dlc: "Le contexte suggère une DLC (« à consommer jusqu'au »).",
    ddm: "Le contexte suggère une DDM (« à consommer de préférence avant »).",
    unknown: "Le type de cette date n'a pas pu être déterminé.",
  };
  function renderDateBlock(d) {
    $("date-result").innerHTML = "";
    $("date-confirm").checked = false;
    $("date-type").value = "";      // le type doit toujours être choisi par l'utilisateur
    if (d.detected_date) {
      $("date-detected").innerHTML = `<div class="date-detected">${icon("i-info")}
          <div>Valeur repérée par l'OCR : <b>${esc(d.detected_date)}</b><br>
          <span class="small">${esc(CTX[d.date_context] || "Type non déterminé.")} Vérifiez-la sur l'emballage.</span></div></div>`;
      $("date-val").value = d.detected_date;
    } else {
      $("date-detected").innerHTML = `<p class="small" style="margin:0">Aucune date trouvée sur cette face. Si elle figure ailleurs (couvercle, fond), saisissez-la.</p>`;
      $("date-val").value = "";
    }
    updateDateBtn();
  }
  function updateDateBtn() {
    $("date-btn").disabled = !($("date-val").value.trim() && $("date-type").value && $("date-confirm").checked);
  }

  async function checkDate() {
    const raw = $("date-val").value.trim(), type = $("date-type").value;
    if (!raw || !type || !$("date-confirm").checked) return;
    const btn = $("date-btn");
    btn.disabled = true;
    const out = $("date-result");
    out.innerHTML = `<p class="small">Comparaison en cours…</p>`;
    try {
      const r = await fetch(API + "/api/v1/date/check", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ raw_date: raw, date_type: type }),
      });
      const d = await r.json().catch(() => null);
      if (!r.ok || !d) throw new Error(d && d.detail ? JSON.stringify(d.detail) : `Code ${r.status}`);
      const cls = !d.parsed_date || d.date_type === "UNKNOWN" ? "neutral"
        : !d.is_expired ? "info" : d.date_type === "DLC" ? "alert" : "warn";
      const url = safeUrl(d.source_url);
      const delta = Number.isFinite(d.days_delta)
        ? `<p class="small">Date interprétée : ${esc(d.parsed_date)} · aujourd'hui : ${esc(d.today)} · écart : ${d.days_delta} jour${Math.abs(d.days_delta) > 1 ? "s" : ""}.</p>` : "";
      out.innerHTML = `<div class="date-result ${cls}">
          <h4>${esc(d.status_label)}</h4><p>${esc(d.explanation)}</p>${delta}
          ${url ? `<a class="src" href="${esc(url)}" target="_blank" rel="noopener">${esc(d.source_label || "Source")} ${icon("i-ext")}</a>` : ""}
        </div>`;
      if (!d.parsed_date) say("attention", "Je n'ai pas pu interpréter cette date.", "Vérifiez le format saisi (JJ/MM/AAAA ou MM/AAAA).");
      else say(cls === "alert" || cls === "warn" ? "attention" : "success", "Comparaison faite avec la date du jour.",
        "Je ne connais pas les conditions de conservation du produit : lisez l'explication ci-dessous.");
    } catch (err) {
      out.innerHTML = `<div class="alert alert-error"><span class="ai">${icon("i-alert")}</span>
          <div><h3>Vérification impossible</h3><p>${esc(err.message || "Le service ne répond pas.")}</p></div></div>`;
      say("attention", "La vérification de la date a échoué.", "Le service n'a pas répondu correctement.");
    } finally { updateDateBtn(); }
  }

  // ── Caméra ──────────────────────────────────────────────────────────────
  function camMsg(text, isError) {
    const m = $("cam-msg");
    m.hidden = !text; m.textContent = text || "";
    $("cam-guide").hidden = !!text;
    $("cam-fallback").hidden = !isError;
  }
  async function openCamera(onPhoto, onFallback) {
    clearError();
    state.camCallback = typeof onPhoto === "function" ? onPhoto : null;
    state.camFallback = typeof onFallback === "function" ? onFallback : null;
    if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      // Pas d'accès direct (page non sécurisée, ex. http://IP-locale sur mobile) :
      // on passe par l'appareil photo natif du téléphone.
      $("capture-input").click();
      return;
    }
    $("cam-modal").hidden = false;
    document.body.style.overflow = "hidden";
    $("cam-snap").disabled = true;
    camMsg("Demande d'accès à la caméra…");
    await startStream();
  }
  async function startStream() {
    stopStream();
    const dev = state.devices[state.deviceIdx];
    const constraints = { audio: false, video: dev
      ? { deviceId: { exact: dev.deviceId }, width: { ideal: 1920 }, height: { ideal: 1080 } }
      : { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } } };
    try {
      state.stream = await navigator.mediaDevices.getUserMedia(constraints);
      const v = $("cam-video");
      v.srcObject = state.stream;
      await v.play().catch(() => {});
      camMsg("");
      $("cam-snap").disabled = false;
      if (!state.devices.length) {
        const all = await navigator.mediaDevices.enumerateDevices();
        state.devices = all.filter((d) => d.kind === "videoinput");
      }
      $("cam-switch").hidden = state.devices.length < 2;
      say("welcome", "Je vous regarde cadrer.", "Approchez-vous jusqu'à ce que le texte de la liste soit bien net.");
    } catch (err) {
      $("cam-snap").disabled = true;
      const msgs = {
        NotAllowedError: "L'accès à la caméra a été refusé. Autorisez-le dans les paramètres du navigateur (icône à gauche de l'adresse), ou importez une photo.",
        SecurityError: "Le navigateur bloque la caméra sur cette page. Importez une photo à la place.",
        NotFoundError: "Aucune caméra n'a été détectée sur cet appareil.",
        OverconstrainedError: "La caméra demandée n'est pas disponible.",
        NotReadableError: "La caméra est déjà utilisée par une autre application.",
      };
      camMsg(msgs[err.name] || `Caméra indisponible (${err.name || "erreur inconnue"}).`, true);
      say("attention", err.name === "NotAllowedError" ? "Accès à la caméra refusé." : "Caméra indisponible.",
        "Pas de souci : vous pouvez importer une photo de l'étiquette à la place.");
    }
  }
  function stopStream() {
    if (state.stream) { state.stream.getTracks().forEach((t) => t.stop()); state.stream = null; }
  }
  function closeCamera() {
    stopStream();
    $("cam-modal").hidden = true;
    document.body.style.overflow = "";
  }
  async function snap() {
    const v = $("cam-video");
    if (!v.videoWidth) return;
    const c = $("work-canvas");
    c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d").drawImage(v, 0, 0);
    const blob = await canvasToBlob(c, 0.92);
    closeCamera();
    if (!blob) return;
    const file = new File([blob], "photo-camera.jpg", { type: "image/jpeg" });
    const cb = state.camCallback; state.camCallback = null;
    if (cb) cb(file, "Caméra"); else acceptFile(file, "Caméra");
  }

  function retake() {
    $("results").hidden = true;
    clearPhoto();
    openCamera();
  }
  function newAnalysis() {
    $("results").hidden = true;
    clearPhoto();
    say("welcome", "On recommence ?", "Importez une nouvelle photo ou utilisez la caméra.");
    $("analyse").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // ── Évènements ──────────────────────────────────────────────────────────
  function bind() {
    document.addEventListener("click", (e) => {
      const el = e.target.closest("[data-action]");
      if (!el) return;
      const a = el.dataset.action;
      if (a === "import") $("file-input").click();
      else if (a === "camera") openCamera();
      else if (a === "nutrition") $("nutrition").scrollIntoView({ behavior: "smooth", block: "start" });
      else if (a === "manual") {
        $("dropzone").hidden = true; $("preview").hidden = true; $("manual-panel").hidden = false;
        $("analyse").scrollIntoView({ behavior: "smooth", block: "start" });
        setTimeout(() => $("manual-only").focus(), 400);
        say("welcome", "Saisie manuelle.", "Recopiez la liste d'ingrédients telle qu'elle est imprimée.");
      }
    });
    $("file-input").addEventListener("change", (e) => acceptFile(e.target.files[0], "Import"));
    $("capture-input").addEventListener("change", (e) => {
      const f = e.target.files[0]; const cb = state.camCallback; state.camCallback = null;
      if (f && cb) cb(f, "Appareil photo"); else acceptFile(f, "Appareil photo");
      e.target.value = "";
    });
    $("analyze-btn").addEventListener("click", analyzeImage);
    $("clear-btn").addEventListener("click", () => {
      clearPhoto(); say("welcome", "Photo retirée.", "Choisissez une autre photo quand vous voulez.");
    });
    $("cancel-btn").addEventListener("click", () => state.controller && state.controller.abort("user"));
    $("new-btn").addEventListener("click", newAnalysis);
    $("manual-btn").addEventListener("click", () => analyzeText($("manual-text").value));
    $("manual-only-btn").addEventListener("click", () => analyzeText($("manual-only").value));
    $("manual-cancel").addEventListener("click", () => { $("manual-panel").hidden = true; $("dropzone").hidden = !!state.blob; $("preview").hidden = !state.blob; });
    ["date-val", "date-type", "date-confirm"].forEach((id) => {
      $(id).addEventListener("input", updateDateBtn); $(id).addEventListener("change", updateDateBtn);
    });
    $("date-btn").addEventListener("click", checkDate);

    $("cam-close").addEventListener("click", () => { state.camCallback = null; closeCamera(); });
    $("cam-snap").addEventListener("click", snap);
    $("cam-fallback").addEventListener("click", () => {
      const fb = state.camFallback; state.camCallback = null; closeCamera();
      if (fb) fb(); else $("file-input").click();
    });
    $("cam-switch").addEventListener("click", () => {
      state.deviceIdx = (state.deviceIdx + 1) % state.devices.length; camMsg("Changement de caméra…"); startStream();
    });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("cam-modal").hidden) closeCamera(); });

    // Glisser-déposer
    const dz = $("dropzone");
    ["dragenter", "dragover"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.add("drag"); }));
    ["dragleave", "drop"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.remove("drag"); }));
    dz.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) acceptFile(f, "Glisser-déposer"); });
  }

  // ── Démarrage ───────────────────────────────────────────────────────────
  window.EC = { API, esc, safeUrl, icon, fmtSize, plural, prepareImage, openCamera };
  window.Doctor.mount(doctorEl);
  say("welcome", "Bonjour, je suis le Dr Léo.",
    "Je vous aide à lire la liste d'ingrédients. Importez une photo nette de l'étiquette pour commencer.");
  bind();
  checkHealth().then((ok) => {
    if (!ok) say("attention", "Le service d'analyse ne répond pas.",
      "Lancez le serveur du projet, puis rechargez la page. Je ne peux rien analyser sans lui.");
  });
})();
