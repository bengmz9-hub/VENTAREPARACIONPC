(() => {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const desktop = window.matchMedia('(min-width: 961px)');
  const s2 = document.getElementById('pantalla-2');
  const cue = document.getElementById('scrollCue');
  const sentinel = document.querySelector('.top-sentinel');

  // ---------- 1. Indicador de scroll en el Hero (sin listener scroll) ----------
  if (cue && sentinel && 'IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      cue.classList.toggle('is-hidden', !entry.isIntersecting);
    }).observe(sentinel);
  }

  // ---------- 2. Reflejo especular 2D en tarjetas Liquid Glass ----------
  document.querySelectorAll('[data-glass]').forEach((card) => {
    card.addEventListener('pointermove', (e) => {
      const r = card.getBoundingClientRect();
      card.style.setProperty('--mouse-x', `${(e.clientX - r.left).toFixed(1)}px`);
      card.style.setProperty('--mouse-y', `${(e.clientY - r.top).toFixed(1)}px`);
    }, { passive: true });
  });

  // ---------- 3. Pantalla 2: fallback JS solo si falta Scroll-Driven Animations ----------
  const supportsScrollDriven = Boolean(
    window.CSS?.supports?.('(animation-timeline: view()) and (animation-range: entry)')
  );
  if (s2 && !supportsScrollDriven && !reducedMotion.matches) {
    const curtains = Array.from(s2.querySelectorAll('[data-reveal="curtain"]'));
    const cards = Array.from(s2.querySelectorAll('[data-reveal="left"]'));
    const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
    const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);
    let userScrolled = false;
    let rafId = 0;

    const clearInline = () => {
      document.documentElement.classList.remove('js-scroll');
      cards.forEach((el) => ['--p-o', '--p-x', '--p-y', '--p-s'].forEach((k) => el.style.removeProperty(k)));
      curtains.forEach((el) => ['--c-o', '--c-x', '--c-clip'].forEach((k) => el.style.removeProperty(k)));
    };

    const update = () => {
      rafId = 0;
      if (!desktop.matches || !userScrolled || reducedMotion.matches) {
        clearInline();
        return;
      }
      const vh = window.innerHeight || 1;
      const scrollY = window.scrollY || window.pageYOffset;
      const maxScroll = Math.max(1, document.documentElement.scrollHeight - vh);
      const s2Rect = s2.getBoundingClientRect();
      const s2Top = s2Rect.top;
      const s2Bottom = s2Rect.bottom + scrollY;
      const limitScroll = Math.min(maxScroll, Math.max(0, s2Bottom - vh));
      const curtainTops = curtains.map((el) => el.getBoundingClientRect().top);

      document.documentElement.classList.add('js-scroll');
      curtains.forEach((el, idx) => {
        const rectTop = curtainTops[idx];
        const absTop = rectTop + scrollY;
        const topAtBottom = absTop - limitScroll;
        const finishY = Math.min(vh, Math.max(vh * 0.42, topAtBottom + 36));
        const startY = Math.min(vh * 1.02, finishY + vh * 0.34);
        const t = clamp((startY - rectTop) / Math.max(40, startY - finishY), 0, 1);
        const e = easeOutCubic(t);
        el.style.setProperty('--c-o', (0.05 + e * 0.95).toFixed(3));
        el.style.setProperty('--c-x', `${(-(1 - e) * 32).toFixed(1)}px`);
        el.style.setProperty('--c-clip', `${((1 - e) * 100).toFixed(1)}%`);
      });

      const panelProg = clamp((vh * 0.92 - s2Top) / (vh * 0.82), 0, 1);
      cards.forEach((el) => {
        const idx = parseInt(el.dataset.order || '0', 10);
        const st = idx * 0.14;
        const en = Math.min(1, st + 0.56);
        const t = clamp((panelProg - st) / Math.max(0.01, en - st), 0, 1);
        const e = easeOutCubic(t);
        el.style.setProperty('--p-o', e.toFixed(3));
        el.style.setProperty('--p-x', `${((1 - e) * 44).toFixed(1)}px`);
        el.style.setProperty('--p-y', `${((1 - e) * 16).toFixed(1)}px`);
        el.style.setProperty('--p-s', (0.96 + e * 0.04).toFixed(4));
      });
    };

    const onEvent = (e) => {
      if (e?.type === 'scroll') userScrolled = true;
      if (!rafId) rafId = window.requestAnimationFrame(update);
    };
    window.addEventListener('scroll', onEvent, { passive: true });
    window.addEventListener('resize', onEvent, { passive: true });
    desktop.addEventListener('change', onEvent);
    reducedMotion.addEventListener('change', onEvent);
    update();
  }

  // ---------- 4. Pantalla 3: ventiladores SVG y montaje animado ----------
  const sec3 = document.getElementById('pantalla-3');
  const rig = document.getElementById('rig');
  const pct = document.getElementById('rigPct');
  const againBtn = document.getElementById('again');

  if (sec3 && rig) {
    const NS = 'http://www.w3.org/2000/svg';
    const svgEl = (tag, attrs, parent) => {
      const node = document.createElementNS(NS, tag);
      for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
      parent.appendChild(node);
      return node;
    };

    document.querySelectorAll('#fans .fan').forEach((g) => {
      const cx = Number(g.dataset.cx);
      const cy = Number(g.dataset.cy);
      const r = Number(g.dataset.r);
      const s = r / 50;
      svgEl('rect', { x: cx - r, y: cy - r, width: r * 2, height: r * 2, rx: r * 0.22, fill: '#0c1018', stroke: '#2a3141', 'stroke-width': 2 }, g);
      svgEl('circle', { class: 'glow argbc', cx, cy, r: r * 0.86, fill: 'none', stroke: 'currentColor', 'stroke-width': 12, filter: 'url(#fGlow)' }, g);
      svgEl('circle', { class: 'argbc', cx, cy, r: r * 0.86, fill: '#06080c', stroke: 'currentColor', 'stroke-width': 3.5 }, g);
      const blades = svgEl('g', { class: 'fan-blade' }, g);
      for (let i = 0; i < 9; i += 1) {
        svgEl('path', {
          d: 'M0 -9 C 14 -44, 40 -40, 42 -14 C 30 -18, 16 -16, 0 -9 Z',
          fill: '#1d2330',
          stroke: '#3a4458',
          'stroke-width': 0.8,
          transform: `translate(${cx} ${cy}) rotate(${i * 40}) scale(${s})`,
        }, blades);
      }
      svgEl('circle', { cx, cy, r: r * 0.2, fill: '#141922', stroke: '#3a4255' }, g);
      svgEl('circle', { class: 'argbc', cx, cy, r: r * 0.08, fill: 'currentColor' }, g);
      [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([dx, dy]) => {
        svgEl('circle', { cx: cx + dx * r * 0.8, cy: cy + dy * r * 0.8, r: 2.4, fill: '#3a4255' }, g);
      });
    });

    const parts = Array.from(sec3.querySelectorAll('.part'));
    const items = Array.from(document.querySelectorAll('#steps3 li'));
    const N = items.length;
    const DURATION = 1500;
    let raf = 0;
    let played = false;

    const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
    const ease = (t) => 1 - Math.pow(1 - t, 3);

    const assembled = () => {
      document.documentElement.classList.remove('js-anim');
      parts.forEach((p) => ['--o', '--x', '--y', '--r', '--s'].forEach((k) => p.style.removeProperty(k)));
      items.forEach((li) => li.classList.remove('act', 'done'));
      rig.classList.add('on');
      if (pct) pct.textContent = '';
    };

    const render = (prog) => {
      document.documentElement.classList.add('js-anim');
      const seg = 0.9 / N;
      parts.forEach((p) => {
        const i = Number(p.dataset.step);
        const t = ease(clamp((prog - i * seg) / seg, 0, 1));
        const [fx, fy] = p.dataset.from.split(',').map(Number);
        p.style.setProperty('--o', (t < 0.02 ? 0 : 0.25 + t * 0.75).toFixed(3));
        p.style.setProperty('--x', `${((1 - t) * fx).toFixed(1)}px`);
        p.style.setProperty('--y', `${((1 - t) * fy).toFixed(1)}px`);
        p.style.setProperty('--r', `${((1 - t) * (i % 2 ? 8 : -8)).toFixed(2)}deg`);
        p.style.setProperty('--s', (0.9 + t * 0.1).toFixed(3));
      });
      const act = Math.min(N - 1, Math.floor(prog / seg));
      items.forEach((li, i) => {
        li.classList.toggle('act', i === act && prog < 0.9);
        li.classList.toggle('done', i < act || prog >= 0.9);
      });
      rig.classList.toggle('on', prog >= 0.9);
      if (pct) pct.textContent = `${Math.round(prog * 100)}%`;
    };

    const play = () => {
      cancelAnimationFrame(raf);
      played = true;
      const t0 = performance.now();
      render(0);
      const tick = (now) => {
        const prog = clamp((now - t0) / DURATION, 0, 1);
        render(prog);
        if (prog < 1) {
          raf = requestAnimationFrame(tick);
        } else {
          setTimeout(() => { if (pct) pct.textContent = ''; }, 900);
        }
      };
      raf = requestAnimationFrame(tick);
    };

    if ('IntersectionObserver' in window && !reducedMotion.matches) {
      new IntersectionObserver((entries, obs) => {
        for (const entry of entries) {
          if (entry.isIntersecting && !played) {
            play();
            obs.disconnect();
            break;
          }
        }
      }, { threshold: 0.35 }).observe(rig);
    }
    if (againBtn) againBtn.addEventListener('click', play);
    assembled();

    // Resaltado interactivo de cada pieza (hover, focus y click/tap en móvil)
    const buttons = Array.from(document.querySelectorAll('#steps3 .step-btn'));
    let pinnedStep = null;

    const highlight = (stepIdx) => {
      if (stepIdx === null) {
        rig.classList.remove('focus');
        parts.forEach((p) => p.classList.remove('hl'));
        items.forEach((li) => li.classList.remove('hov'));
        return;
      }
      rig.classList.add('focus');
      parts.forEach((p) => p.classList.toggle('hl', Number(p.dataset.step) === stepIdx));
      items.forEach((li, k) => li.classList.toggle('hov', k === stepIdx));
    };

    buttons.forEach((btn, idx) => {
      btn.addEventListener('mouseenter', () => highlight(idx));
      btn.addEventListener('focus', () => highlight(idx));
      btn.addEventListener('mouseleave', () => highlight(pinnedStep));
      btn.addEventListener('blur', () => highlight(pinnedStep));
      btn.addEventListener('click', () => {
        pinnedStep = pinnedStep === idx ? null : idx;
        buttons.forEach((b, k) => b.setAttribute('aria-pressed', String(k === pinnedStep)));
        highlight(pinnedStep);
      });
    });

    // Centrado vertical de la caja en escritorio respecto al título
    const title = document.getElementById('s3-title');
    const row = document.querySelector('.s3-top');
    if (title && row) {
      const fit = () => {
        if (!desktop.matches) {
          rig.style.removeProperty('--rig-dy');
          return;
        }
        const dy = (title.getBoundingClientRect().top - row.getBoundingClientRect().top) / 2;
        rig.style.setProperty('--rig-dy', `${Math.max(0, Math.round(dy))}px`);
      };
      // ResizeObserver mide tras la maquetación (sin recálculo forzado al cargar) y repite al cambiar el tamaño.
      // --rig-dy solo mueve la caja con transform, así que no provoca nuevos cambios de tamaño (sin bucles).
      if ('ResizeObserver' in window) {
        const ro = new ResizeObserver(fit);
        ro.observe(row);
        ro.observe(title);
      } else {
        fit();
        window.addEventListener('resize', fit, { passive: true });
        window.addEventListener('load', fit);
      }
    }
  }

  // ---------- 5. Selector por síntoma (#diagnostico) ----------
  const diagButtons = Array.from(document.querySelectorAll('#diagnostico .diag-btn'));
  const diagPanel = document.getElementById('diag-panel');
  if (diagButtons.length && diagPanel) {
    const DIAG_DATA = [
      {
        title: 'Revisión de arranque, placa base y fuente',
        points: [
          'Revisamos el equipo delante de ti para localizar el origen real del fallo.',
          'Comprobamos placa base, fuente de alimentación, BIOS y componentes críticos.',
          'Te explicamos las soluciones disponibles y el presupuesto sin compromiso antes de empezar.'
        ],
        topic: 'Reparación de PC',
        msg: 'Hola, mi PC no enciende o da pantalla negra y quiero consultar cita.',
        href: 'servicio/reparacion-pc.html',
        linkText: 'Ver servicio de reparación'
      },
      {
        title: 'Limpieza interna, pasta térmica y refrigeración',
        points: [
          'Limpieza profunda de polvo en ventiladores, disipadores y refrigeración líquida o por aire.',
          'Cambio de pasta térmica en CPU y gráfica (y thermal pads si procede), sin volcar tus datos.',
          'Puesta a punto de drivers y Windows para recuperar temperaturas estables y menos ruido.'
        ],
        topic: 'Mantenimiento / limpieza',
        msg: 'Hola, mi PC se calienta o hace ruido y quiero consultar para mantenimiento.',
        href: 'servicio/mantenimiento-pc-gaming.html',
        linkText: 'Ver servicio de mantenimiento'
      },
      {
        title: 'Diagnóstico de sistema, disco y estabilidad',
        points: [
          'Detectamos fallos de sistema operativo, errores críticos, virus o discos degradados.',
          'Valoramos si basta con optimización y limpieza o conviene migrar a un SSD/NVMe.',
          'Confirmamos qué necesita tu equipo antes de hacer ninguna intervención.'
        ],
        topic: 'Reparación de PC',
        msg: 'Hola, mi PC va lento o se bloquea y quiero pedir cita para revisarlo.',
        href: 'servicio/reparacion-pc.html',
        linkText: 'Ver servicio de reparación'
      },
      {
        title: 'Ampliación con compatibilidad comprobada',
        points: [
          'Verificamos placa base, fuente y espacio en caja antes de comprar ninguna pieza.',
          'Te orientamos sobre qué componente merece la pena actualizar primero según tu uso.',
          'Instalamos, configuramos y probamos el rendimiento final del equipo.'
        ],
        topic: 'Actualización de componentes',
        msg: 'Hola, quiero actualizar componentes de mi PC y comprobar compatibilidad.',
        href: 'servicio/actualizacion-pc-gaming.html',
        linkText: 'Ver servicio de actualización'
      },
      {
        title: 'Asistencia remota segura paso a paso',
        points: [
          'Si el ordenador enciende y tiene Internet, valoramos resolver la incidencia a distancia.',
          'Conexión cifrada con AnyDesk mientras ves en pantalla todo lo que hacemos.',
          'Tú mantienes el control en todo momento y puedes cerrar la sesión cuando quieras.'
        ],
        topic: 'Otra consulta',
        msg: 'Hola, quiero consultar si mi incidencia se puede resolver por asistencia remota.',
        href: 'servicio/asistencia-remota.html',
        linkText: 'Ver asistencia remota'
      },
      {
        title: 'Configuración equilibrada pieza a pieza',
        points: [
          'Diseñamos el equipo según tus juegos, programas y objetivo sin cuellos de botella.',
          'Primeras marcas, cableado ordenado, BIOS ajustada y test de estrés antes de entregarlo.',
          'Te preparamos una propuesta personalizada sin compromiso al contactar.'
        ],
        topic: 'PC Gaming a medida',
        msg: 'Hola, quiero pedir orientación para montar un PC Gaming a medida.',
        href: 'pc-gaming.html',
        linkText: 'Ver configuraciones de referencia'
      }
    ];

    const diagStage = document.getElementById('diag-stage');
    const diagStep = document.getElementById('diag-step');
    const headingEl = document.getElementById('diag-h');
    const ptsEl = document.getElementById('diag-pts');
    const contactBtn = document.getElementById('diag-contact');
    const waLink = document.getElementById('diag-wa');
    const moreLink = document.getElementById('diag-link');

    const renderDiag = (idx) => {
      const item = DIAG_DATA[idx];
      if (!item) return;
      diagButtons.forEach((btn, i) => btn.setAttribute('aria-pressed', String(i === idx)));
      if (diagStage) diagStage.dataset.diagTone = String(idx);
      if (diagStep) diagStep.textContent = `Caso ${idx + 1} de ${DIAG_DATA.length} · Diagnóstico en taller`;
      if (headingEl) headingEl.textContent = item.title;
      if (ptsEl) {
        const listItems = item.points.map((txt) => {
          const li = document.createElement('li');
          li.textContent = txt;
          return li;
        });
        ptsEl.replaceChildren(...listItems);
      }
      if (contactBtn) contactBtn.dataset.contactTopic = item.topic;
      if (waLink && diagPanel.dataset.wa) waLink.href = `${diagPanel.dataset.wa}?text=${encodeURIComponent(item.msg)}`;
      if (moreLink) {
        moreLink.href = item.href;
        const textNode = Array.from(moreLink.childNodes).find((n) => n.nodeType === Node.TEXT_NODE);
        if (textNode) textNode.textContent = `${item.linkText} `;
      }
    };

    diagButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        const idx = Number(btn.dataset.diagIdx);
        if (Number.isInteger(idx)) renderDiag(idx);
      });
    });
  }

  // ---------- 6. Botón discreto «Subir» en escritorio ----------
  const deskUp = document.getElementById('desk-up');
  if (deskUp) {
    if (sentinel && 'IntersectionObserver' in window) {
      new IntersectionObserver(([entry]) => {
        document.documentElement.classList.toggle('is-scrolled', !entry.isIntersecting);
      }).observe(sentinel);
    }
    deskUp.addEventListener('click', (e) => {
      window.scrollTo({ top: 0, behavior: reducedMotion.matches ? 'auto' : 'smooth' });
      const topTarget = document.querySelector('.brand');
      if (topTarget && e.detail === 0) topTarget.focus({ preventScroll: true });
      else deskUp.blur();
    });
    deskUp.addEventListener('focusout', (e) => {
      if (!e.relatedTarget && window.scrollY < 40) {
        const topTarget = document.querySelector('.brand');
        if (topTarget) topTarget.focus({ preventScroll: true });
      }
    });
  }
})();
