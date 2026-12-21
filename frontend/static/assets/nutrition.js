/* ==========================================================================
   Étiquette Claire : analyse du tableau nutritionnel
   Appel réel : POST /api/v1/nutrition/analyze (image ou texte).
   Aucune valeur n'est calculée ni estimée ici : tout vient de la réponse.
   ========================================================================== */
(function () {
  "use strict";
  const EC = window.EC;
  const $ = (id) => document.getElementById(id);
  const { esc, icon, safeUrl } = EC;
  const doc = $("nut-doctor");
  const st = { blob: null, url: null, ctrl: null, timer: null, lastText: "" };
  const BASIS = { "100 g": "pour 100 g", "100 ml": "pour 100 ml", portion: "par portion" };

  function say(state, title, text) {
    window.Doctor.setState(doc, state);
    const b = $("nut-bubble"), t = $("nut-bubble-text");
    b.classList.toggle("attention", state === "attention");
    t.classList.remove("swap"); void t.offsetWidth; t.classList.add("swap");
    t.innerHTML = `<strong>${esc(title)}</strong>${esc(text)}`;
  }

  function error(title, msg, actions) {
    const slot = $("nut-error");
    slot.innerHTML = `<div class="alert alert-error" role="alert"><span class="ai">${icon("i-alert")}</span>
      <div><h3>${esc(title)}</h3><p>${esc(msg)}</p>
      ${actions ? `<div class="alert-actions">${actions.map((a, i) =>
        `<button class="btn${i ? "" : " btn-primary"}" type="button" data-i="${i}">${esc(a.label)}</button>`).join("")}</div>` : ""}
      </div></div>`;
    (actions || []).forEach((a, i) => slot.querySelector(`[data-i="${i}"]`).addEventListener("click", a.run));
  }

  // ── Photo ───────────────────────────────────────────────────────────────
  async function accept(file, source) {
    $("nut-error").innerHTML = "";
    if (!file) return;
    let p;
    try { p = await EC.prepareImage(file); }
    catch (e) { error(e.title, e.message); say("attention", "Je ne peux pas utiliser cette image.", e.message); return; }
    if (st.url) URL.revokeObjectURL(st.url);
    st.blob = p.blob; st.url = URL.createObjectURL(p.blob);
    $("nut-img").src = st.url;
    $("nut-meta").innerHTML = [["Source", source], ["Dimensions", `${p.w} × ${p.h} px`],
      ["Taille envoyée", EC.fmtSize(p.blob.size)]]
      .map(([k, v]) => `<li><span>${esc(k)}</span><span>${esc(v)}</span></li>`).join("") +
      (p.note ? `<li><span class="small">${esc(p.note)}</span></li>` : "");
    $("nut-pick").hidden = true; $("nut-manual").hidden = true; $("nut-preview").hidden = false;
    $("nut-results").hidden = true;
    say("welcome", "Tableau reçu.", "Vérifiez que toutes les lignes sont nettes, puis lancez la lecture.");
  }
  function clear() {
    if (st.url) URL.revokeObjectURL(st.url);
    st.blob = null; st.url = null;
    $("nut-preview").hidden = true; $("nut-manual").hidden = true; $("nut-pick").hidden = false;
    $("nut-file").value = ""; $("nut-error").innerHTML = "";
  }

  // ── Appel API ───────────────────────────────────────────────────────────
  function loading(on) {
    $("nut-loading").hidden = !on;
    $("nut-card").classList.toggle("is-loading", on);
    ["nut-analyze", "nut-fix-btn", "nut-manual-btn"].forEach((id) => { $(id).disabled = on; });
    clearInterval(st.timer);
    if (on) {
      const t0 = Date.now();
      $("nut-elapsed").textContent = "0 s écoulée";
      st.timer = setInterval(() => {
        const s = Math.round((Date.now() - t0) / 1000);
        $("nut-elapsed").textContent = `${s} s écoulée${s > 1 ? "s" : ""}`;
      }, 1000);
    }
  }

  async function send(form, mode) {
    $("nut-error").innerHTML = "";
    loading(true);
    say("loading", mode === "image" ? "Je lis le tableau, ligne par ligne…" : "Je relis votre texte…",
      "Je cherche les matières grasses, les sucres, les protéines et le sel.");
    const ctrl = new AbortController(); st.ctrl = ctrl;
    const to = setTimeout(() => ctrl.abort("timeout"), 180000);
    try {
      const r = await fetch(EC.API + "/api/v1/nutrition/analyze", { method: "POST", body: form, signal: ctrl.signal });
      const d = await r.json().catch(() => null);
      if (!r.ok || !d) throw Object.assign(new Error(d && d.detail ? String(d.detail) : `Code ${r.status}`), { http: true });
      render(d, mode);
    } catch (e) {
      if (ctrl.signal.aborted) {
        error(ctrl.signal.reason === "timeout" ? "Délai dépassé" : "Lecture annulée", "Aucune valeur n'a été produite.");
        say("attention", "Lecture interrompue.", "Je n'ai aucune valeur à vous montrer.");
      } else if (e.http) {
        error("Le serveur a refusé la lecture", e.message);
        say("attention", "Je ne peux pas lire cette image.", e.message);
      } else {
        error("Service d'analyse injoignable", "Vérifiez que le serveur est lancé (uvicorn, port 8000), puis réessayez.",
          [{ label: "Réessayer", run: () => (mode === "image" ? analyze() : sendText(st.lastText)) }]);
        say("attention", "Je n'arrive pas à joindre le service.", "Aucune valeur n'a été lue.");
      }
    } finally { clearTimeout(to); st.ctrl = null; loading(false); }
  }
  function analyze() {
    if (!st.blob) { error("Aucune photo", "Importez ou photographiez d'abord le tableau nutritionnel."); return; }
    const fd = new FormData();
    fd.append("file", new File([st.blob], "tableau.jpg", { type: st.blob.type || "image/jpeg" }));
    send(fd, "image");
  }
  function sendText(t) {
    t = (t || "").trim();
    if (!t) { error("Texte vide", "Recopiez les lignes du tableau nutritionnel."); return; }
    st.lastText = t;
    const fd = new FormData(); fd.append("text", t);
    send(fd, "text");
  }

  // ── Rendu ───────────────────────────────────────────────────────────────
  function basisLabel(basis, portion) {
    if (basis === "portion") return portion ? `par portion (${portion})` : "par portion";
    return BASIS[basis] || "base à confirmer";
  }
  const fmt = (v) => String(v).replace(".", ",");

  function noChart(why) {
    return `<div class="ring-wrap"><svg class="ring" viewBox="0 0 140 140" aria-hidden="true">
        <circle cx="70" cy="70" r="52" class="ring-track"/></svg>
        <div class="ring-center"><span class="ring-na">—</span></div></div>
      <p class="ring-caption">${esc(why)}</p>`;
  }

  function chartHtml(chart) {
    if (!chart) return noChart("Pas de graphique : aucune valeur exprimée pour 100 g ou 100 ml n'a été associée de façon fiable à sa colonne. Le graphique n'est jamais construit à partir d'une valeur estimée, d'une borne (« < … ») ou d'une base à confirmer.");
    const g = fmt(chart.grams), name = chart.label.toLowerCase();
    if (chart.type === "bar") {
      const pct = (x) => Math.max(0, Math.min(100, (x / chart.scale_max) * 100)).toFixed(1);
      return `<div class="gbar" role="img" aria-label="${esc(chart.caption)}">
          <div class="gbar-value"><b>${esc(g)}</b> <span>${esc(chart.unit_label)}</span></div>
          <div class="gbar-scale top">
            <span style="left:${pct(chart.low)}%">${esc(fmt(chart.low))} g</span>
            <span style="left:${pct(chart.high)}%">${esc(fmt(chart.high))} g</span></div>
          <div class="gbar-track">
            <div class="gbar-fill" style="--w:${pct(chart.grams)}%"></div>
            <i class="gbar-mark" style="left:${pct(chart.low)}%"></i>
            <i class="gbar-mark" style="left:${pct(chart.high)}%"></i>
          </div>
          <div class="gbar-scale"><span>0 g</span><span class="end">${esc(fmt(chart.scale_max))} g</span></div>
        </div>
        <p class="ring-title">${esc(chart.label)} : ${esc(g)} ${esc(chart.unit_label)}</p>
        <p class="ring-caption">Échelle en grammes. Les deux repères marquent les seuils FSA des boissons
          (faible jusqu'à ${esc(fmt(chart.low))} g, élevée au-delà de ${esc(fmt(chart.high))} g pour 100 ml).
          Pour un liquide, la barre ne représente pas une part du volume. Ce n'est pas un score.</p>`;
    }
    const R = 52, C = 2 * Math.PI * R, frac = Math.max(0, Math.min(1, chart.fraction));
    return `<div class="ring-wrap" role="img" aria-label="${esc(chart.caption)}">
        <svg class="ring" viewBox="0 0 140 140">
          <defs><linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stop-color="#3fa673"/><stop offset="1" stop-color="#1f6b4a"/></linearGradient></defs>
          <circle cx="70" cy="70" r="${R}" class="ring-track"/>
          <circle cx="70" cy="70" r="${R}" class="ring-value" stroke-dasharray="${C.toFixed(1)}"
            stroke-dashoffset="${C.toFixed(1)}" data-target="${(C * (1 - frac)).toFixed(1)}"/>
        </svg>
        <div class="ring-center"><b>${esc(g)} g</b><span>sur 100 g</span></div></div>
      <p class="ring-title">${esc(chart.label)} pour 100 g</p>
      <p class="ring-caption">La partie verte représente les <b>${esc(g)} g de ${esc(name)}</b> contenus
        dans 100 g de produit (part en masse) ; la partie blanche, le reste des 100 g. Ce n'est pas un score.</p>`;
  }

  function levelBadge(ref) {
    if (!ref || !ref.level) return "";
    const cls = ref.level === "élevée" ? "high" : ref.level === "faible" ? "low" : "mid";
    const txt = ref.level === "indéterminée" ? "Catégorie indéterminée · repère FSA" : `Teneur ${ref.level} · repère FSA`;
    return `<span class="lvl lvl-${cls}">${esc(txt)}</span>`;
  }

  function card(n, fromOcr, verified) {
    if (n.status === "non_disponible") {
      return `<article class="ncard na"><div class="ncard-k">${esc(n.label)}</div>
        <div class="ncard-v na">Non disponible</div>
        <p class="ncard-note">${esc(n.note || "Valeur non trouvée dans le texte lu.")} Une photo plus nette du tableau permettrait de la lire.</p></article>`;
    }
    const entries = n.entries || [];
    const confirm = n.status === "a_confirmer";
    const primary = confirm ? null : entries.find((e) => e.basis === n.basis) || entries[0];
    const others = entries.filter((e) => e !== primary);
    const conf = Number.isFinite(n.ocr_confidence) ? ` · confiance OCR ${Math.round(n.ocr_confidence * 100)} %` : "";
    const origin = !fromOcr ? "Saisi par vous" : verified ? "Lu par OCR · vérifié par vous" : "Lu par OCR · à vérifier sur l'emballage";
    const main = confirm
      ? `<div class="ncard-v conf">Valeur ou base à confirmer</div>
         <p class="ncard-note warn">Valeurs repérées : ${entries.map((e) => `${esc(e.value_display)} ${esc(e.unit)}`).join(" · ")}. ${esc(n.note || "")}</p>`
      : `<div class="ncard-v">${esc(primary.value_display)}<small>${esc(primary.unit)}</small></div>
         <div class="ncard-b">${esc(basisLabel(primary.basis, primary.portion))}</div>
         ${others.length ? `<div class="ncard-alt">${others.map((e) => `${esc(e.value_display)} ${esc(e.unit)} ${esc(basisLabel(e.basis, e.portion))}`).join(" · ")}</div>` : ""}
         ${n.status === "suspect" ? `<p class="ncard-note warn">Valeur à vérifier : ${esc(n.note || "")}</p>`
           : (!fromOcr || verified) ? levelBadge(n.reference) : ""}`;
    return `<article class="ncard ${confirm || n.status === "suspect" ? "sus" : ""}">
        <div class="ncard-k">${esc(n.label)}</div>${main}
        <p class="ncard-origin ${fromOcr && !verified ? "pending" : ""}">${esc(origin)}</p>
        <p class="ncard-src">Ligne lue : « ${esc(n.source_line || "")} »${esc(conf)}</p></article>`;
  }

  function refsHtml(ns) {
    const refs = ns.filter((n) => n.status === "lu" && n.reference);
    if (!refs.length) return `<div class="empty">${icon("i-info")}<div><h3>Aucun repère affiché</h3>
        <p>Les repères ne s'appliquent qu'aux valeurs associées de façon fiable à une colonne « pour 100 g » ou « pour 100 ml ».</p></div></div>`;
    return refs.map((n) => {
      const r = n.reference, u = safeUrl(r.source_url), x = r.extra, xu = x && safeUrl(x.url);
      return `<div class="ref"><h4>${esc(n.label)} : ${esc(n.value_display)} ${esc(n.unit)} ${esc(basisLabel(n.basis, n.portion))}</h4>
          <p>${esc(r.text)}</p>
          ${x ? `<p>${esc(x.text)} ${xu ? `<a href="${esc(xu)}" target="_blank" rel="noopener">${esc(x.label)} ${icon("i-ext")}</a>` : ""}</p>` : ""}
          ${u ? `<a class="src" href="${esc(u)}" target="_blank" rel="noopener">Source : ${esc(r.source_label)} ${icon("i-ext")}</a>` : ""}</div>`;
    }).join("");
  }

  // Affiche ou masque ce qui dépend de la vérification des valeurs OCR.
  function paint(d, mode, verified) {
    const ns = d.nutrients || [];
    const fromOcr = d.source === "ocr";
    const unlocked = !fromOcr || verified;
    $("nut-grid").innerHTML = ns.map((n) => card(n, fromOcr, verified)).join("");
    $("nut-ring").innerHTML = unlocked ? chartHtml(d.chart)
      : noChart("Graphique en attente : vérifiez d'abord les valeurs lues automatiquement (bouton ci-dessus).");
    $("nut-refs").innerHTML = unlocked ? refsHtml(ns)
      : `<div class="empty">${icon("i-info")}<div><h3>Repères en attente de vérification</h3>
          <p>Les repères s'afficheront quand vous aurez confirmé que les valeurs lues correspondent à l'emballage.</p></div></div>`;
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const v = document.querySelector("#nut-ring .ring-value");
      if (v) v.style.strokeDashoffset = v.dataset.target;
      const b = document.querySelector("#nut-ring .gbar-fill");
      if (b) b.classList.add("on");
    }));
  }

  function render(d, mode) {
    $("nut-results").hidden = false;
    const ns = d.nutrients || [];
    const read = ns.filter((n) => n.status === "lu");
    const toConfirm = ns.filter((n) => n.status === "a_confirmer" || n.status === "suspect");
    const fromOcr = d.source === "ocr";

    // Alerte qualité + reprise de photo
    const al = $("nut-alert");
    let html = "";
    if (d.quality_note || d.basis_note) {
      html += `<div class="alert alert-warn alert-strong" role="alert"><span class="ai">${icon("i-alert")}</span>
        <div><h3>${read.length || toConfirm.length ? "Lecture incomplète" : "Aucune valeur lue"}</h3>
        <p>${esc(d.quality_note || "")} ${esc(d.basis_note || "")}</p>
        <div class="alert-actions">
          <button class="btn btn-warn" type="button" data-nut-retake>${icon("i-camera")}Reprendre une photo plus nette</button>
          <button class="btn" type="button" data-nut-fix>${icon("i-text")}Corriger le texte</button></div></div></div>`;
    }
    if (fromOcr && read.length) {
      html += `<div class="alert alert-info verify-box" id="nut-verify"><span class="ai">${icon("i-eye")}</span>
        <div><h3>Vérifiez les valeurs lues automatiquement</h3>
        <p>L'OCR peut confondre des chiffres (8 et 6, 0 et O, virgules). Comparez chaque carte avec l'emballage
          avant d'afficher les repères et le graphique.</p>
        <div class="alert-actions">
          <button class="btn btn-primary" type="button" data-nut-ok>${icon("i-shield")}Les valeurs correspondent à l'emballage</button>
          <button class="btn" type="button" data-nut-fix>${icon("i-text")}Non, corriger le texte</button></div></div></div>`;
    }
    al.innerHTML = html;
    const r1 = al.querySelector("[data-nut-retake]");
    if (r1) r1.addEventListener("click", () => { clear(); EC.openCamera((f, s) => accept(f, s), () => $("nut-file").click()); });
    al.querySelectorAll("[data-nut-fix]").forEach((b) => b.addEventListener("click", () => {
      $("nut-correct").open = true; $("nut-fix-text").focus();
      $("nut-correct").scrollIntoView({ behavior: "smooth", block: "center" });
    }));
    const ok = al.querySelector("[data-nut-ok]");
    if (ok) ok.addEventListener("click", () => {
      const box = $("nut-verify");
      box.className = "alert alert-info verify-box done";
      box.innerHTML = `<span class="ai">${icon("i-shield")}</span><div><h3>Valeurs vérifiées par vous</h3>
        <p>Les repères et le graphique ci-dessous reposent sur les valeurs que vous avez confirmées.</p></div>`;
      paint(d, mode, true);
      say("success", "Merci pour la vérification.", "Voici les repères, nutriment par nutriment. Ce n'est pas un avis sur le produit.");
    });

    const cols = (d.columns || []).length ? d.columns.join(" · ") : "aucun en-tête de colonne lu";
    $("nut-basis").innerHTML = `Colonnes lues : <b>${esc(cols)}</b> · ${read.length} valeur${read.length > 1 ? "s" : ""} associée${read.length > 1 ? "s" : ""} sur 4` +
      (toConfirm.length ? ` · ${toConfirm.length} à confirmer` : "");
    const e = d.energy;
    $("nut-energy").innerHTML = e
      ? `Énergie lue : ${[e.kj && esc(e.kj) + " kJ", e.kcal && esc(e.kcal) + " kcal"].filter(Boolean).join(" / ")} (${esc(e.basis ? basisLabel(e.basis) : "base à confirmer")}). Ligne lue : « ${esc(e.source_line)} »`
      : "Énergie : non disponible.";
    paint(d, mode, false);

    const shown = mode === "text" ? st.lastText : d.ocr_text;
    $("nut-ocr").innerHTML = shown ? esc(shown) : `<span class="ocr-empty">Aucun texte n'a pu être extrait.</span>`;
    $("nut-method").textContent = `Méthode : ${d.ocr_method || "non précisée"}. Comparez avec l'emballage.`;
    $("nut-fix-text").value = shown || "";
    $("nut-correct").open = !read.length && mode === "image";
    $("nut-disclaimer").textContent = d.disclaimer || "";

    if (!read.length && !toConfirm.length) say("attention", "Je n'ai lu aucune valeur fiable.", d.blurry
      ? "La photo semble floue. Rapprochez-vous du tableau et stabilisez l'appareil."
      : "Je n'ai pas trouvé de tableau nutritionnel lisible. Une photo plus nette m'aiderait.");
    else if (fromOcr) say("attention", `J'ai lu ${read.length} valeur${read.length > 1 ? "s" : ""} sur 4${toConfirm.length ? `, ${toConfirm.length} à confirmer` : ""}.`,
      "Je peux me tromper sur un chiffre : comparez mes cartes avec l'emballage avant de regarder les repères.");
    else if (read.length < 4 || toConfirm.length) say("attention", `${read.length} valeur${read.length > 1 ? "s" : ""} sur 4 exploitable${read.length > 1 ? "s" : ""}.`,
      "Les autres sont « non disponibles » ou « à confirmer ».");
    else say("success", "Les 4 valeurs sont exploitables.", "Les repères portent sur chaque nutriment, pas sur le produit.");

    $("nut-results").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // ── Évènements ──────────────────────────────────────────────────────────
  $("nut-import").addEventListener("click", () => $("nut-file").click());
  $("nut-change").addEventListener("click", () => $("nut-file").click());
  $("nut-file").addEventListener("change", (e) => accept(e.target.files[0], "Import"));
  $("nut-camera").addEventListener("click", () => EC.openCamera((f, s) => accept(f, s), () => $("nut-file").click()));
  $("nut-clear").addEventListener("click", () => { clear(); say("welcome", "Photo retirée.", "Choisissez une autre photo du tableau."); });
  $("nut-analyze").addEventListener("click", analyze);
  $("nut-cancel").addEventListener("click", () => st.ctrl && st.ctrl.abort("user"));
  $("nut-manual-open").addEventListener("click", () => { $("nut-pick").hidden = true; $("nut-manual").hidden = false; $("nut-manual-text").focus(); });
  $("nut-manual-cancel").addEventListener("click", () => { $("nut-manual").hidden = true; $("nut-pick").hidden = !!st.blob; $("nut-preview").hidden = !st.blob; });
  $("nut-manual-btn").addEventListener("click", () => sendText($("nut-manual-text").value));
  $("nut-fix-btn").addEventListener("click", () => sendText($("nut-fix-text").value));
  const dz = $("nut-pick");
  ["dragenter", "dragover"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.add("drag"); }));
  ["dragleave", "drop"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.remove("drag"); }));
  dz.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) accept(f, "Glisser-déposer"); });

  window.Doctor.mount(doc);
  say("welcome", "Le tableau nutritionnel, maintenant ?",
    "Je recopie uniquement les valeurs que j'arrive à lire. Si une valeur est floue, je vous le dirai.");
})();
