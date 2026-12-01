(() => {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  // ---------- 1. Selector de esquema de color (2 estados: sistema vs anulación) ----------
  const themeBtn = document.getElementById('theme-toggle');
  const schemeMeta = document.querySelector('meta[name="color-scheme"]');
  if (themeBtn && schemeMeta) {
    const mqDark = window.matchMedia('(prefers-color-scheme: dark)');
    themeBtn.addEventListener('click', () => {
      const system = mqDark.matches ? 'dark' : 'light';
      const current = schemeMeta.content === 'dark' || schemeMeta.content === 'light' ? schemeMeta.content : system;
      const target = current === 'dark' ? 'light' : 'dark';
      try {
        if (target !== system) {
          localStorage.setItem('color-scheme', target);
          schemeMeta.content = target;
        } else {
          localStorage.removeItem('color-scheme');
          schemeMeta.content = 'light dark';
        }
      } catch {
        schemeMeta.content = target;
      }
    });
    window.addEventListener('storage', (e) => {
      if (e.key !== 'color-scheme') return;
      schemeMeta.content = e.newValue === 'light' || e.newValue === 'dark' ? e.newValue : 'light dark';
    });
  }

  // ---------- 2. Menú móvil con inert + submenús accesibles ----------
  const burger = document.querySelector('.burger');
  const nav = document.getElementById('nav');
  const overlay = document.getElementById('nav-ov');
  const inertTargets = () => document.querySelectorAll('main, .ctap, footer, #m-bar');

  const closeSubmenus = (except) => {
    document.querySelectorAll('.has-sub.open').forEach((item) => {
      if (item === except) return;
      item.classList.remove('open');
      const toggle = item.querySelector('.sub-t');
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
    });
  };

  const setMenuOpen = (open, restoreFocus = false, viaKeyboard = false) => {
    if (!nav || !burger) return;
    nav.classList.toggle('open', open);
    if (overlay) overlay.classList.toggle('open', open);
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
    inertTargets().forEach((el) => { el.inert = open; });
    if (open) {
      if (viaKeyboard) {
        const firstLink = nav.querySelector('a, button');
        if (firstLink) firstLink.focus();
      }
    } else {
      closeSubmenus();
      if (restoreFocus) burger.focus();
    }
  };

  if (burger && nav) {
    burger.addEventListener('click', (e) => {
      setMenuOpen(!nav.classList.contains('open'), false, e.detail === 0);
    });
    if (overlay) overlay.addEventListener('click', () => setMenuOpen(false, true));
    nav.addEventListener('click', (e) => {
      if (e.target.closest('a') && nav.classList.contains('open')) setMenuOpen(false);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      if (nav.classList.contains('open')) {
        setMenuOpen(false, true);
        return;
      }
      const openSub = document.activeElement?.closest?.('.has-sub');
      if (openSub) {
        // El foco vuelve al enlace del menú (no se pierde) y la clase oculta el submenú aunque siga :focus-within.
        // Se añade después de focus() porque el focusin de abajo la retira.
        const trigger = openSub.querySelector(':scope > a');
        if (trigger) trigger.focus();
        openSub.classList.add('sub-dismissed');
      }
    });
  }

  document.querySelectorAll('.has-sub').forEach((item) => {
    item.addEventListener('mouseleave', () => item.classList.remove('sub-dismissed'));
    item.addEventListener('focusin', () => item.classList.remove('sub-dismissed'));
    item.addEventListener('focusout', (e) => {
      if (!item.contains(e.relatedTarget)) item.classList.remove('sub-dismissed');
    });
  });

  document.querySelectorAll('.sub-t').forEach((toggle) => {
    toggle.addEventListener('click', () => {
      const li = toggle.parentElement;
      const open = li.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
      if (open) closeSubmenus(li);
    });
  });

  const isMobile = window.matchMedia('(max-width: 960px)');
  document.querySelectorAll('.has-sub > a').forEach((link) => {
    link.addEventListener('click', (e) => {
      if (!isMobile.matches) return;
      const toggle = link.parentElement.querySelector('.sub-t');
      if (!toggle) return;
      e.preventDefault();
      e.stopPropagation();
      toggle.click();
    });
  });

  // ---------- 3. Catálogo PC Gaming: filtros, búsqueda, orden, URL como estado + View Transitions ----------
  const grid = document.getElementById('grid');
  if (grid) {
    const cards = Array.from(grid.children);
    const countEl = document.getElementById('count');
    const filtersEl = document.getElementById('filters');
    const queryEl = document.getElementById('q');
    const sortEl = document.getElementById('orden');
    const sortRow = document.getElementById('sortrow');
    const emptyEl = document.getElementById('grid-empty');
    const resetBtn = document.getElementById('grid-reset');
    let brandFilter = 'all';
    let query = '';
    let statusTimer = 0;

    const announceCount = (visibleCount, immediate = false) => {
      if (!countEl) return;
      const sortNote = sortEl?.value
        ? (sortEl.value === 'asc' ? ' · de menor a mayor precio' : ' · de mayor a menor precio')
        : '';
      const msg = `${visibleCount}${visibleCount === 1 ? ' resultado' : ' resultados'}${sortNote}`;
      clearTimeout(statusTimer);
      if (immediate) {
        countEl.textContent = msg;
      } else {
        statusTimer = window.setTimeout(() => { countEl.textContent = msg; }, 160);
      }
    };

    const withTransition = (fn) => {
      if (reducedMotion.matches) {
        fn();
        return;
      }
      if (typeof grid.startViewTransition === 'function') {
        const t = grid.startViewTransition(fn);
        t?.ready?.catch(() => {});
      } else {
        fn();
      }
    };

    const syncUrl = () => {
      const url = new URL(location.href);
      if (brandFilter && brandFilter !== 'all') url.searchParams.set('marca', brandFilter);
      else url.searchParams.delete('marca');
      if (query) url.searchParams.set('q', queryEl?.value.trim() || query);
      else url.searchParams.delete('q');
      if (sortEl?.value) url.searchParams.set('orden', sortEl.value);
      else url.searchParams.delete('orden');
      if (url.href !== location.href) history.replaceState(null, '', url);
    };

    const syncFilterButtons = () => {
      if (!filtersEl) return;
      for (const btn of filtersEl.children) {
        const active = btn.dataset.f === brandFilter;
        btn.classList.toggle('on', active);
        btn.setAttribute('aria-pressed', String(active));
      }
    };

    const applyFilter = (immediateAnnounce = false) => {
      let visible = 0;
      for (const card of cards) {
        const ok = (brandFilter === 'all' || card.dataset.brand === brandFilter) && card.dataset.t.includes(query);
        card.hidden = !ok;
        if (ok) visible += 1;
      }
      if (emptyEl) emptyEl.hidden = visible > 0;
      announceCount(visible, immediateAnnounce);
      syncUrl();
    };

    const reorderNodes = (ordered) => {
      const move = Object.hasOwn(Element.prototype, 'moveBefore')
        ? (node) => grid.moveBefore(node, null)
        : (node) => grid.append(node);
      for (const node of ordered) move(node);
    };

    const applySort = (dir) => {
      const ordered = cards.slice();
      if (dir) {
        ordered.sort((a, b) => (Number(a.dataset.price) - Number(b.dataset.price)) * (dir === 'asc' ? 1 : -1));
      }
      reorderNodes(ordered);
    };

    if (filtersEl) {
      filtersEl.addEventListener('click', (e) => {
        const chip = e.target.closest('.chip');
        if (!chip) return;
        brandFilter = chip.dataset.f;
        syncFilterButtons();
        withTransition(() => applyFilter(true));
      });
    }

    if (queryEl) {
      queryEl.addEventListener('input', () => {
        query = queryEl.value.trim().toLowerCase();
        applyFilter(false);
      });
    }

    if (sortEl) {
      sortEl.addEventListener('change', () => {
        withTransition(() => {
          applySort(sortEl.value);
          applyFilter(true);
        });
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener('click', () => {
        brandFilter = 'all';
        query = '';
        if (queryEl) queryEl.value = '';
        if (sortEl) sortEl.value = '';
        syncFilterButtons();
        withTransition(() => {
          applySort('');
          applyFilter(true);
        });
        if (queryEl) queryEl.focus();
      });
    }

    if (sortRow) sortRow.hidden = false;

    const params = new URLSearchParams(location.search);
    const paramBrand = params.get('marca');
    const hashMap = { todos: 'all', amd: 'AMD', intel: 'Intel' };
    if (paramBrand === 'AMD' || paramBrand === 'Intel' || paramBrand === 'all') {
      brandFilter = paramBrand;
    } else if (hashMap[location.hash.slice(1).toLowerCase()]) {
      brandFilter = hashMap[location.hash.slice(1).toLowerCase()];
    }
    syncFilterButtons();

    if (queryEl) {
      const paramQ = params.get('q');
      if (paramQ !== null) queryEl.value = paramQ;
      query = queryEl.value.trim().toLowerCase();
    }
    if (sortEl) {
      const paramSort = params.get('orden');
      if (paramSort === 'asc' || paramSort === 'desc') sortEl.value = paramSort;
      if (sortEl.value) applySort(sortEl.value);
    }
    if (brandFilter !== 'all' || query || sortEl?.value) {
      applyFilter(true);
    }

    window.addEventListener('hashchange', () => {
      const target = hashMap[location.hash.slice(1).toLowerCase()];
      if (!target) return;
      brandFilter = target;
      syncFilterButtons();
      applyFilter(true);
    });
  }

  // ---------- 4. Helpers compartidos <dialog> Top Layer + Lightbox ----------
  let supportsDisplayTransition;
  const canTransitionDisplay = () => {
    if (supportsDisplayTransition !== undefined) return supportsDisplayTransition;
    if (!window.CSS?.supports?.('transition-behavior', 'allow-discrete') || !document.body) return false;
    const probe = document.createElement('div');
    probe.style.cssText = 'transition: display 1s allow-discrete !important; display: block;';
    document.body.appendChild(probe);
    getComputedStyle(probe).display;
    probe.style.display = 'none';
    supportsDisplayTransition = getComputedStyle(probe).display === 'block';
    probe.remove();
    return supportsDisplayTransition;
  };

  const supportsTopLayerExit = () => Boolean(window.CSS?.supports?.('overlay', 'auto') && canTransitionDisplay());

  const closeTopLayer = async (dialogEl) => {
    if (!dialogEl?.open) return;
    if (!supportsTopLayerExit()) {
      dialogEl.setAttribute('data-closing', '');
      const animations = dialogEl.getAnimations({ subtree: true });
      if (animations.length > 0) {
        await Promise.race([
          Promise.allSettled(animations.map((a) => a.finished)),
          new Promise((r) => setTimeout(r, 400)),
        ]);
      }
      if (!dialogEl.hasAttribute('data-closing')) return;
      dialogEl.removeAttribute('data-closing');
    }
    dialogEl.close();
  };

  const bindDialogClose = (dialogEl, closeBtn) => {
    if (!dialogEl) return;
    if (closeBtn) closeBtn.addEventListener('click', () => closeTopLayer(dialogEl));
    dialogEl.addEventListener('cancel', (e) => {
      e.preventDefault();
      closeTopLayer(dialogEl);
    });
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      const isOutside = (e) => {
        const r = dialogEl.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      let pressedOutside = false;
      dialogEl.addEventListener('pointerdown', (e) => { pressedOutside = isOutside(e); });
      dialogEl.addEventListener('pointerup', (e) => {
        if (pressedOutside && isOutside(e)) closeTopLayer(dialogEl);
      });
    }
  };

  const lb = document.getElementById('lb');
  if (lb) {
    const lbCap = lb.querySelector('figcaption');
    bindDialogClose(lb, lb.querySelector('.lb-close'));

    document.addEventListener('click', (e) => {
      const btn = e.target.closest('.zoom-btn');
      if (!btn) return;
      const lbFig = lb.querySelector('figure');
      let lbImg = lb.querySelector('img');
      if (!lbImg && lbFig) {
        lbImg = document.createElement('img');
        lbFig.prepend(lbImg);
      }
      if (!lbImg) return;
      const img = btn.querySelector('img');
      lb.removeAttribute('data-closing');
      lbImg.src = img?.currentSrc || btn.dataset.zoomSrc || '';
      lbImg.alt = btn.dataset.zoomAlt || img?.alt || '';
      if (lbCap) lbCap.textContent = lbImg.alt;
      lb.showModal();
    });
  }

  // ---------- 5. Sticky header (.top-sentinel -> .top.is-scrolled) ----------
  const topBar = document.querySelector('.top');
  const sentinel = document.querySelector('.top-sentinel');
  if (topBar && sentinel && 'IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      topBar.classList.toggle('is-scrolled', !entry.isIntersecting);
    }).observe(sentinel);
  }

  // ---------- 6. Barra flotante inferior móvil ----------
  const mBar = document.getElementById('m-bar');
  const mUp = document.getElementById('m-up');
  if (mBar) {
    // Sin lecturas de scrollY al arrancar (forzaban un recálculo de maquetación): la barra parte oculta y
    // se actualiza con el primer evento scroll (también llega al abrir con #ancla o al restaurar el scroll).
    let lastY = null;
    let raf = false;
    if (mUp) {
      mUp.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: reducedMotion.matches ? 'auto' : 'smooth' });
      });
    }
    const updateBar = () => {
      const y = window.scrollY;
      if (lastY === null) lastY = y;
      if (y > 380) {
        mBar.classList.add('visible');
        if (y - lastY > 10 && y > 500) mBar.classList.add('away');
        else if (lastY - y > 10) mBar.classList.remove('away');
      } else {
        mBar.classList.remove('visible', 'away');
      }
      lastY = y;
      raf = false;
    };
    window.addEventListener('scroll', () => {
      if (!raf) {
        raf = true;
        requestAnimationFrame(updateBar);
      }
    }, { passive: true });
  }

  // ---------- 7. Marquee de reseñas en 2 filas opuestas (pausa en hover/focus) ----------
  const marquee = document.querySelector('[data-marquee]');
  if (marquee) {
    const rvGrid = marquee.querySelector('.rv-grid');
    const cards = rvGrid ? Array.from(rvGrid.children) : [];
    if (cards.length >= 3) {
      const makeEl = (cls, attrs) => {
        const d = document.createElement('div');
        d.className = cls;
        if (attrs) {
          for (const [k, v] of Object.entries(attrs)) d.setAttribute(k, v);
        }
        return d;
      };
      const buildRow = (list, reverse, duration) => {
        const row = makeEl(`rv-row${reverse ? ' rv-rev' : ''}`);
        const track = makeEl('rv-track');
        track.style.setProperty('--d', duration);
        for (let i = 0; i < 2; i += 1) {
          const set = makeEl('rv-set', i ? { 'aria-hidden': 'true' } : null);
          for (const c of list) set.appendChild(c.cloneNode(true));
          track.appendChild(set);
        }
        row.appendChild(track);
        return row;
      };
      const half = Math.ceil(cards.length / 2);
      const topList = cards.slice(0, half);
      const botList = cards.slice(half);
      marquee.classList.add('is-live');
      marquee.replaceChildren(
        buildRow(topList, false, `${topList.length * 11}s`),
        buildRow(botList, true, `${botList.length * 11}s`),
      );
    }
  }

  // ---------- 8. Difuminado en tarjetas de reseña truncadas ----------
  // ResizeObserver mide tras la maquetación del navegador (sin recálculos forzados al cargar) y vuelve a
  // medir cuando cambia el tamaño de cada cita (ventana, fuentes, imágenes). Va después del marquee para incluir sus copias.
  const rvQuotes = document.querySelectorAll('.rv-card blockquote');
  if (rvQuotes.length) {
    const markCut = (el) => el.classList.toggle('is-cut', el.scrollHeight > el.clientHeight + 1);
    if ('ResizeObserver' in window) {
      const ro = new ResizeObserver((entries) => entries.forEach((entry) => markCut(entry.target)));
      rvQuotes.forEach((el) => ro.observe(el));
    } else {
      window.addEventListener('load', () => rvQuotes.forEach(markCut));
    }
  }

  // ---------- 9. Fallback de acordeón exclusivo (<details name="faq">) ----------
  if (!Object.hasOwn(HTMLDetailsElement.prototype, 'name')) {
    document.addEventListener('toggle', (e) => {
      const details = e.target;
      if (!(details instanceof HTMLDetailsElement) || !details.open || !details.hasAttribute('name')) return;
      const name = CSS.escape(details.getAttribute('name'));
      for (const other of document.querySelectorAll(`details[name="${name}"]`)) {
        if (other !== details) other.open = false;
      }
    }, { capture: true });
  }

  // ---------- 10. Modal de contacto nativo (Opción A estática + validación accesible) ----------
  const contactDialog = document.getElementById('contact-dialog');
  const contactForm = document.getElementById('contact-form');
  if (contactDialog && contactForm) {
    bindDialogClose(contactDialog, contactDialog.querySelector('.dlg-close'));
    const liveEl = document.getElementById('cf-live');
    const resultEl = document.getElementById('cf-result');
    const summaryEl = document.getElementById('cf-summary');
    const mailtoLink = document.getElementById('cf-mailto');
    const waLink = document.getElementById('cf-wa');
    const validatedFields = Array.from(contactForm.querySelectorAll('input[data-error], textarea[data-error]'));
    let lastLiveMsg = '';

    const announceLive = (msg) => {
      if (!liveEl || !msg) return;
      let text = msg;
      if (text === lastLiveMsg) text += '\u00A0';
      lastLiveMsg = text;
      liveEl.textContent = text;
    };

    const getErrorMessage = (field) => {
      if (field.validity.valueMissing) {
        if (field.id === 'cf-name') return 'Escribe tu nombre.';
        if (field.id === 'cf-email') return 'Escribe tu correo electrónico.';
        if (field.id === 'cf-msg') return 'Cuéntanos brevemente tu equipo y qué necesitas.';
        return 'Este campo es obligatorio.';
      }
      if (field.validity.typeMismatch && field.type === 'email') {
        return 'Introduce un correo electrónico válido (por ejemplo, nombre@correo.com).';
      }
      return field.validationMessage || 'Revisa este campo.';
    };

    const linkDescribedBy = (field, errId, add) => {
      const tokens = (field.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
      const has = tokens.includes(errId);
      if (add && !has) tokens.push(errId);
      if (!add && has) tokens.splice(tokens.indexOf(errId), 1);
      if (tokens.length) field.setAttribute('aria-describedby', tokens.join(' '));
      else field.removeAttribute('aria-describedby');
    };

    const syncField = (field, { forceShow = false, announce = false } = {}) => {
      const errId = field.dataset.error;
      const errEl = errId ? document.getElementById(errId) : null;
      const valid = field.checkValidity();
      const userInvalid = field.matches(':user-invalid') || field.classList.contains('user-invalid-fallback');
      const showError = !valid && (forceShow || userInvalid);
      if (showError) {
        field.classList.add('user-invalid-fallback');
        field.setAttribute('aria-invalid', 'true');
        const msg = getErrorMessage(field);
        if (errEl) {
          const span = errEl.querySelector('span:last-child');
          if (span) span.textContent = msg;
          errEl.hidden = false;
          linkDescribedBy(field, errId, true);
        }
        if (announce) announceLive(msg);
      } else {
        field.classList.remove('user-invalid-fallback');
        field.setAttribute('aria-invalid', 'false');
        if (errEl) {
          errEl.hidden = true;
          linkDescribedBy(field, errId, false);
        }
      }
      return valid;
    };

    document.addEventListener('click', (e) => {
      const trigger = e.target.closest('[data-open-contact]');
      if (!trigger) return;
      e.preventDefault();
      contactDialog.removeAttribute('data-closing');
      const topic = trigger.dataset.contactTopic;
      if (topic) {
        const radio = contactForm.querySelector(`input[name="motivo"][value="${CSS.escape(topic)}"]`);
        if (radio) radio.checked = true;
      }
      contactDialog.showModal();
    });

    for (const field of validatedFields) {
      field.addEventListener('blur', () => syncField(field, { forceShow: true, announce: true }));
      field.addEventListener('input', () => {
        if (resultEl && !resultEl.hidden) resultEl.hidden = true;
        if (field.getAttribute('aria-invalid') === 'true' || field.validity.valid) {
          syncField(field, { forceShow: field.getAttribute('aria-invalid') === 'true' });
        }
      });
    }

    contactForm.addEventListener('change', () => {
      if (resultEl && !resultEl.hidden) resultEl.hidden = true;
    });

    contactForm.addEventListener('reset', () => {
      window.setTimeout(() => {
        for (const field of validatedFields) syncField(field, { forceShow: false });
        if (resultEl) resultEl.hidden = true;
        if (liveEl) liveEl.textContent = '';
      }, 0);
    });

    contactForm.addEventListener('submit', (e) => {
      e.preventDefault();
      let firstInvalid = null;
      for (const field of validatedFields) {
        const ok = syncField(field, { forceShow: true });
        if (!ok && !firstInvalid) firstInvalid = field;
      }
      if (firstInvalid) {
        firstInvalid.focus();
        announceLive(getErrorMessage(firstInvalid));
        return;
      }
      const data = new FormData(contactForm);
      const nombre = String(data.get('nombre') || '').trim();
      const email = String(data.get('email') || '').trim();
      const tel = String(data.get('telefono') || '').trim();
      const motivo = String(data.get('motivo') || 'Consulta').trim();
      const msg = String(data.get('mensaje') || '').trim();

      const lines = [
        `Motivo: ${motivo}`,
        `Nombre: ${nombre}`,
        `Correo: ${email}`,
        ...(tel ? [`Teléfono: ${tel}`] : []),
        '',
        'Detalle:',
        msg,
      ];
      const summaryText = lines.join('\n');
      if (summaryEl) summaryEl.textContent = summaryText;

      // data-mail y data-wa los genera build.py desde sus constantes de contacto
      const mail = contactForm.dataset.mail;
      const waBase = contactForm.dataset.wa;
      if (mailtoLink && mail) {
        mailtoLink.href = `mailto:${mail}?subject=${encodeURIComponent(`Consulta VRPC: ${motivo}`)}&body=${encodeURIComponent(summaryText)}`;
      }
      if (waLink && waBase) {
        waLink.href = `${waBase}?text=${encodeURIComponent(summaryText)}`;
      }
      if (resultEl) {
        resultEl.hidden = false;
        resultEl.scrollIntoView({ behavior: reducedMotion.matches ? 'auto' : 'smooth', block: 'nearest' });
      }
      announceLive('Consulta lista para enviar por correo, WhatsApp o copiar.');
    });
  }

  // ---------- 11. Botones de copiar (Invoker Commands + fallback) ----------
  const copyTimers = new WeakMap();
  let lastCopyMsg = '';

  const reportCopy = (button, ok) => {
    const tip = button.nextElementSibling;
    clearTimeout(copyTimers.get(button));
    button.removeAttribute('data-copied');
    button.removeAttribute('data-failed');
    let message = ok ? 'Copiado' : 'No se pudo copiar';
    if (message === lastCopyMsg) message += '\u00A0';
    lastCopyMsg = message;
    if (tip) tip.textContent = '';
    void button.offsetWidth;
    button.setAttribute(ok ? 'data-copied' : 'data-failed', '');
    if (tip) requestAnimationFrame(() => { tip.textContent = message; });
    copyTimers.set(button, window.setTimeout(() => {
      button.removeAttribute('data-copied');
      button.removeAttribute('data-failed');
      if (tip) tip.textContent = '';
    }, 2000));
  };

  const copyTarget = async (button, target) => {
    if (!target) return;
    const text = target.matches('input, textarea') ? target.value : target.innerText.trim();
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      reportCopy(button, true);
    } catch {
      reportCopy(button, false);
    }
  };

  document.addEventListener('command', (event) => {
    if (event.command?.startsWith('--copy')) copyTarget(event.source, event.target);
  }, true);

  if (!('CommandEvent' in window)) {
    document.addEventListener('click', (event) => {
      if (event.defaultPrevented) return;
      const button = event.target.closest('button[command^="--copy"]');
      if (!button) return;
      const target = document.getElementById(button.getAttribute('commandfor'));
      if (target) copyTarget(button, target);
    });
  }

  // ---------- 12. Comparador interactivo Antes / Después (<input type="range">) ----------
  document.querySelectorAll('[data-ba-compare]').forEach((cmp) => {
    const range = cmp.querySelector('.ba-range');
    if (!range) return;
    const syncCompare = () => {
      const val = Number(range.value);
      cmp.style.setProperty('--pos', `${val}%`);
      cmp.style.setProperty('--p', String(val / 100));
      range.style.setProperty('--attr-min', range.min || '0');
      range.style.setProperty('--attr-max', range.max || '100');
      range.style.setProperty('--control-value', String(val));
      range.setAttribute('aria-valuetext', `${val} % después, ${100 - val} % antes`);
    };
    syncCompare();
    range.addEventListener('input', syncCompare);
  });
})();
