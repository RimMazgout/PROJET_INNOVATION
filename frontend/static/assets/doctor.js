/* ==========================================================================
   Docteur « Dr Léo » : personnage 3D en blocs, dessiné en SVG.
   Inspiré du personnage de la capture (cheveux châtain clair, lunettes
   rondes dorées, style voxel), transformé en médecin : blouse blanche,
   stéthoscope, pantalon sombre, chaussures de ville en cuir.

   États (attribut data-state sur le conteneur .doctor) :
     welcome   : accueille, fait un signe de la main
     loading   : lit l'étiquette à la loupe
     success   : souriant, tient le compte rendu
     attention : attentif / inquiet, demande une vérification
   Les animations n'utilisent que transform et opacity (rendu GPU).
   ========================================================================== */
(function () {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";

  function shade(hex, amt) {
    const n = parseInt(hex.slice(1), 16);
    let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
    const f = (c) => Math.max(0, Math.min(255, Math.round(amt < 0 ? c * (1 + amt) : c + (255 - c) * amt)));
    r = f(r); g = f(g); b = f(b);
    return "#" + ((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1);
  }

  // Bloc en relief : face avant + dessus éclairé + côté droit ombré.
  function block(x, y, w, h, d, color, extra) {
    const dy = d * 0.6;
    const top = shade(color, 0.18), side = shade(color, -0.22);
    return (
      `<g${extra ? " " + extra : ""}>` +
      `<polygon points="${x},${y} ${x + d},${y - dy} ${x + w + d},${y - dy} ${x + w},${y}" fill="${top}"/>` +
      `<polygon points="${x + w},${y} ${x + w + d},${y - dy} ${x + w + d},${y + h - dy} ${x + w},${y + h}" fill="${side}"/>` +
      `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${color}"/>` +
      `</g>`
    );
  }
  const r = (x, y, w, h, c, extra) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}"${extra ? " " + extra : ""}/>`;

  const C = {
    skin: "#e2ab80", skinDark: "#c98f66", blush: "#ef8f86",
    hair: "#c08a55", hairLight: "#dcae78", hairDark: "#8c5f34",
    coat: "#f6f9f7", coatShade: "#dfe8e3", coatLine: "#c9d6cf",
    shirt: "#d6efe0", tie: "#1f6b4a",
    pants: "#33414a", shoe: "#4a2c1c", shoeLight: "#7b4b2f", sole: "#1c130d",
    eye: "#ffffff", pupil: "#3a2414", brow: "#7a5230", frame: "#b8862b",
    mouth: "#7a3427", steth: "#36474f", metal: "#cfd8dc",
  };

  function build() {
    let s = "";
    s += `<defs>
      <radialGradient id="docShadow" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#0f3d2e" stop-opacity=".28"/>
        <stop offset="100%" stop-color="#0f3d2e" stop-opacity="0"/>
      </radialGradient>
    </defs>`;
    s += `<ellipse class="doc-shadow" cx="112" cy="350" rx="78" ry="11" fill="url(#docShadow)"/>`;

    s += `<g class="doc-figure">`;

    // ── Jambes et chaussures de ville ───────────────────────────────────
    s += block(68, 262, 32, 64, 12, C.pants);
    s += block(110, 262, 32, 64, 12, C.pants);
    [64, 108].forEach((x) => {
      s += block(x, 324, 38, 15, 12, C.shoe);
      s += r(x - 2, 337, 42, 4, C.sole);                 // semelle
      s += r(x + 3, 327, 11, 4, C.shoeLight, 'opacity=".75"'); // bout fleuri
      s += r(x + 20, 325, 12, 2, "#2a1910");             // lacets
      s += r(x + 20, 329, 12, 2, "#2a1910");
    });

    // ── Bras gauche (côté spectateur) + compte rendu ────────────────────
    s += `<g class="doc-arm-l">`;
    s += block(36, 146, 24, 96, 10, C.coat);
    s += r(36, 232, 24, 8, C.coatShade);
    s += block(38, 240, 20, 20, 8, C.skin);
    s += `<g class="doc-clipboard">
        ${block(14, 214, 34, 44, 6, "#9c6b43")}
        ${r(18, 220, 26, 34, "#ffffff")}
        ${r(25, 211, 12, 6, "#5d4037")}
        ${r(21, 226, 20, 2, "#3fa673")}${r(21, 232, 16, 2, "#9fd8b6")}
        ${r(21, 238, 18, 2, "#9fd8b6")}${r(21, 244, 12, 2, "#9fd8b6")}
      </g>`;
    s += `</g>`;

    // ── Blouse (volume arrière), chemise, cravate ──────────────────────
    s += block(58, 142, 94, 128, 16, C.coat);
    s += r(84, 142, 42, 70, C.shirt);
    s += `<polygon points="100,146 110,146 112,152 108,198 105,204 102,198 98,152" fill="${C.tie}"/>`;
    s += `<polygon points="100,146 110,146 107,153 103,153" fill="#2e8a5f"/>`;

    // Pans de blouse + revers
    s += r(58, 142, 40, 128, C.coat);
    s += r(112, 142, 40, 128, C.coat);
    s += `<polygon points="98,142 84,142 97,186" fill="${C.coatShade}"/>`;
    s += `<polygon points="112,142 126,142 113,186" fill="${C.coatShade}"/>`;
    s += r(97, 186, 2, 84, C.coatLine);
    s += r(111, 186, 2, 84, C.coatLine);
    // Poches, stylo, badge
    s += `<rect x="122" y="170" width="22" height="15" fill="none" stroke="${C.coatLine}" stroke-width="2"/>`;
    s += r(127, 160, 3, 14, "#1f6b4a") + r(133, 162, 3, 12, "#55665d");
    s += r(64, 168, 26, 11, "#1f6b4a", 'rx="2"') + r(68, 172, 14, 2, "#e4f4ea") + r(68, 175, 9, 1.5, "#9fd8b6");
    s += `<rect x="64" y="232" width="26" height="18" fill="none" stroke="${C.coatLine}" stroke-width="2"/>`;
    s += `<rect x="120" y="232" width="26" height="18" fill="none" stroke="${C.coatLine}" stroke-width="2"/>`;
    // Petite croix verte (identité « soin », pas un logo officiel)
    s += r(134, 214, 4, 12, "#3fa673") + r(130, 218, 12, 4, "#3fa673");

    // Stéthoscope
    s += `<g fill="none" stroke="${C.steth}" stroke-width="3.5" stroke-linecap="round">
        <path d="M92 142 C 85 160, 86 180, 97 188"/>
        <path d="M118 142 C 125 160, 122 180, 111 188"/>
        <path d="M97 188 Q 104 193 111 188"/>
        <path d="M104 191 L 104 206"/>
      </g>
      <circle cx="104" cy="212" r="6.5" fill="${C.metal}" stroke="#78909c" stroke-width="2"/>`;

    // ── Bras droit (côté spectateur) + loupe ───────────────────────────
    s += `<g class="doc-arm-r">`;
    s += block(152, 146, 24, 96, 10, C.coat);
    s += r(152, 232, 24, 8, C.coatShade);
    s += block(154, 240, 20, 20, 8, C.skin);
    s += `<g class="doc-magnifier">
        ${r(161, 256, 6, 20, "#5d4037")}
        <circle cx="164" cy="290" r="15" fill="#e4f4ea" fill-opacity=".55" stroke="#8d6e63" stroke-width="5"/>
        <path d="M156 284 q 4 -6 10 -6" stroke="#ffffff" stroke-width="2.5" fill="none" stroke-linecap="round"/>
      </g>`;
    s += `</g>`;

    // ── Cou et tête ─────────────────────────────────────────────────────
    s += r(94, 132, 22, 12, C.skinDark);
    s += `<g class="doc-head">`;
    s += block(68, 62, 74, 70, 14, C.skin);

    // Cheveux (style blocs, mèches irrégulières comme la référence)
    s += block(64, 46, 82, 20, 14, C.hair);
    s += r(64, 64, 8, 30, C.hair) + r(140, 64, 6, 24, C.hairDark);
    s += r(68, 64, 16, 16, C.hair) + r(84, 64, 14, 10, C.hairLight) + r(98, 64, 18, 14, C.hair);
    s += r(116, 64, 12, 9, C.hairLight) + r(128, 64, 12, 15, C.hair);
    s += r(72, 50, 22, 5, C.hairLight, 'opacity=".8"') + r(104, 52, 18, 4, C.hairLight, 'opacity=".7"');
    s += r(64, 46, 82, 3, C.hairDark, 'opacity=".35"');

    // Joues
    s += r(74, 110, 9, 5, C.blush, 'class="doc-blush" opacity=".55"');
    s += r(127, 110, 9, 5, C.blush, 'class="doc-blush" opacity=".55"');
    // Nez
    s += r(101, 104, 8, 6, C.skinDark);

    // Sourcils : normaux / inquiets
    s += `<g class="expr brows-normal">${r(80, 81, 15, 3, C.brow)}${r(115, 81, 15, 3, C.brow)}</g>`;
    s += `<g class="expr brows-worried">
        <polygon points="80,84 95,79 95,82 80,87" fill="${C.brow}"/>
        <polygon points="115,79 130,84 130,87 115,82" fill="${C.brow}"/>
      </g>`;

    // Yeux ouverts (clignement) / yeux rieurs
    s += `<g class="expr eyes-open">
        <g class="doc-eyes-blink">
          ${r(81, 90, 13, 12, C.eye)}${r(116, 90, 13, 12, C.eye)}
          <g class="doc-pupils">${r(86, 92, 6, 9, C.pupil)}${r(118, 92, 6, 9, C.pupil)}
            ${r(88, 93, 2, 2, "#ffffff")}${r(120, 93, 2, 2, "#ffffff")}</g>
        </g>
      </g>`;
    s += `<g class="expr eyes-happy" fill="none" stroke="${C.pupil}" stroke-width="3" stroke-linecap="square">
        <polyline points="81,99 87,93 93,99"/><polyline points="116,99 122,93 128,99"/>
      </g>`;

    // Lunettes rondes dorées (rappel de la référence)
    s += `<g fill="none" stroke="${C.frame}" stroke-width="2.6">
        <rect x="77" y="86" width="21" height="20" rx="6"/>
        <rect x="112" y="86" width="21" height="20" rx="6"/>
        <path d="M98 94 H112"/><path d="M77 93 H70"/><path d="M133 93 H142"/>
      </g>`;

    // Bouches
    s += `<g class="expr mouth-smile">${r(95, 116, 4, 3, C.mouth)}${r(99, 119, 12, 3, C.mouth)}${r(111, 116, 4, 3, C.mouth)}</g>`;
    s += `<g class="expr mouth-big">${r(93, 114, 24, 10, C.mouth)}${r(95, 114, 20, 3, "#ffffff")}${r(99, 120, 12, 3, "#e57373")}</g>`;
    s += `<g class="expr mouth-o">${r(101, 115, 8, 8, C.mouth, 'rx="2"')}</g>`;
    s += `<g class="expr mouth-worried">${r(95, 121, 5, 3, C.mouth)}${r(100, 119, 10, 3, C.mouth)}${r(110, 121, 5, 3, C.mouth)}</g>`;
    s += `</g>`; // tête

    s += `</g>`; // figure
    return s;
  }

  function mount(container) {
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 230 370");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Dr Léo, le médecin qui vous guide");
    svg.classList.add("doctor-svg");
    svg.innerHTML = build();
    container.appendChild(svg);

    // Met les animations en pause quand le docteur n'est pas visible.
    if ("IntersectionObserver" in window) {
      new IntersectionObserver((entries) => {
        entries.forEach((e) => container.classList.toggle("is-paused", !e.isIntersecting));
      }).observe(container);
    }
    document.addEventListener("visibilitychange", () =>
      container.classList.toggle("is-paused", document.hidden));
  }

  window.Doctor = {
    mount,
    setState(container, state) {
      container.dataset.state = state;
    },
  };
})();
