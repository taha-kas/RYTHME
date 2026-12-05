(function () {
  // Diagnostic toggle groups (Garder / Modifier)
  document.querySelectorAll('[data-toggle-group]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const group = btn.getAttribute('data-toggle-group');
      const peers = document.querySelectorAll('[data-toggle-group="' + group + '"]');
      peers.forEach(function (peer) {
        const isTarget = peer === btn;
        peer.setAttribute('aria-pressed', isTarget ? 'true' : 'false');
        if (isTarget) {
          peer.classList.remove('bg-transparent', 'text-navy-muted', 'hover:text-navy');
          peer.classList.add('bg-navy', 'text-on-navy');
        } else {
          peer.classList.remove('bg-navy', 'text-on-navy');
          peer.classList.add('bg-transparent', 'text-navy-muted', 'hover:text-navy');
        }
      });
      const decisionInput = document.querySelector('input[name="decision_' + group + '"]');
      if (decisionInput && btn.dataset.decision) decisionInput.value = btn.dataset.decision;
    });
  });

  // Plan view segmented control (Semaine / Mois / Liste)
  const viewButtons = document.querySelectorAll('[data-plan-view]');
  const planViews = document.querySelectorAll('[data-plan-content]');
  viewButtons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      viewButtons.forEach(function (peer) {
        const active = peer === btn;
        peer.setAttribute('aria-pressed', active ? 'true' : 'false');
        if (active) {
          peer.classList.remove('bg-transparent', 'text-navy-muted', 'hover:text-navy');
          peer.classList.add('bg-navy', 'text-on-navy');
        } else {
          peer.classList.remove('bg-navy', 'text-on-navy');
          peer.classList.add('bg-transparent', 'text-navy-muted', 'hover:text-navy');
        }
      });
      planViews.forEach(function (view) {
        const activeView = view.dataset.planContent === btn.dataset.planView;
        view.classList.toggle('hidden', !activeView);
        if (view.dataset.planContent === 'liste') view.classList.toggle('flex', activeView);
      });
    });
  });

  // Course tabs (Ce semestre / Autoformation)
  const courseTabs = document.querySelectorAll('[data-course-tab]');
  const courseCards = document.querySelectorAll('[data-course-category]');
  courseTabs.forEach(function (tab) {
    tab.addEventListener('click', function () {
      const target = tab.getAttribute('data-course-tab');
      courseTabs.forEach(function (t) {
        const active = t === tab;
        t.setAttribute('aria-selected', active ? 'true' : 'false');
        if (active) {
          t.classList.remove('border-transparent', 'text-navy-muted');
          t.classList.add('border-navy', 'text-navy');
        } else {
          t.classList.remove('border-navy', 'text-navy');
          t.classList.add('border-transparent', 'text-navy-muted');
        }
      });

      courseCards.forEach(function (card) {
        const cat = card.getAttribute('data-course-category');
        if (target === 'semestre' || cat === 'autoformation') {
          card.classList.remove('hidden');
        } else {
          card.classList.add('hidden');
        }
      });
    });
  });

  // Course reading text size controls (A- / A+)
  const dec = document.getElementById('font-decrease');
  const inc = document.getElementById('font-increase');
  const copies = document.querySelectorAll('[data-reading-copy]');
  let scale = 0;

  function applyScale() {
    const sizeClass = scale < 0 ? 'text-body-sm' : scale > 0 ? 'text-body-lg' : 'text-body-md';
    copies.forEach(function (el) {
      el.classList.remove('text-body-sm', 'text-body-md', 'text-body-lg');
      el.classList.add(sizeClass);
    });
  }

  if (dec) {
    dec.addEventListener('click', function () {
      scale = Math.max(-1, scale - 1);
      applyScale();
    });
  }
  if (inc) {
    inc.addEventListener('click', function () {
      scale = Math.min(1, scale + 1);
      applyScale();
    });
  }

  // Stages save offer toggle
  document.querySelectorAll('[data-save-offer]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const saved = btn.dataset.saved === 'true';
      btn.dataset.saved = saved ? 'false' : 'true';
      btn.textContent = saved ? 'Enregistrer' : 'Enregistrée';
    });
  });

  // Onboarding step 3: add module without file
  const addBtn = document.getElementById('add-module-btn');
  const addForm = document.getElementById('add-module-form');
  const moduleInput = document.getElementById('new-module-input');
  const coursesList = document.getElementById('courses-list');

  if (addBtn && addForm && moduleInput && coursesList) {
    addBtn.addEventListener('click', function () {
      const isHidden = addForm.classList.contains('hidden');
      if (isHidden) {
        addForm.classList.remove('hidden');
        addForm.classList.add('flex');
        moduleInput.focus();
      } else {
        addForm.classList.add('hidden');
        addForm.classList.remove('flex');
      }
    });

    if (addForm.dataset.persist !== 'true') addForm.addEventListener('submit', function (e) {
      e.preventDefault();
      const name = moduleInput.value.trim();
      if (!name) return;

      const li = document.createElement('li');
      li.className = 'py-sm flex items-center justify-between gap-md';
      li.innerHTML =
        '<div class="flex items-center gap-sm min-w-0">' +
          '<span class="material-symbols-outlined text-[18px] text-navy-muted shrink-0" aria-hidden="true">menu_book</span>' +
          '<div class="flex flex-col gap-xs min-w-0">' +
            '<span data-design-text-token="label-md" class="font-label text-label-md text-ink"></span>' +
            '<span data-design-text-token="body-sm" class="font-body text-body-sm text-navy-muted">Sans fichier</span>' +
          '</div>' +
        '</div>' +
        '<span data-design-text-token="label-sm" class="font-label text-label-sm text-navy-muted shrink-0">En attente</span>';
      li.querySelector('[data-design-text-token="label-md"]').textContent = name;
      coursesList.appendChild(li);

      moduleInput.value = '';
      addForm.classList.add('hidden');
      addForm.classList.remove('flex');
    });
  }

  // Incident drawer open/close & option card selection
  const drawer = document.getElementById('incident-drawer');
  const scrim = document.getElementById('incident-scrim');
  const openBtns = document.querySelectorAll('[data-chat-open]');
  const closeBtns = document.querySelectorAll('[data-chat-close]');

  function openDrawer() {
    if (!drawer || !scrim) return;
    drawer.classList.remove('hidden');
    drawer.classList.add('flex');
    scrim.classList.remove('hidden');
  }

  function closeDrawer() {
    if (!drawer || !scrim) return;
    drawer.classList.add('hidden');
    drawer.classList.remove('flex');
    scrim.classList.add('hidden');
  }

  openBtns.forEach(function (btn) {
    btn.addEventListener('click', openDrawer);
  });
  closeBtns.forEach(function (btn) {
    btn.addEventListener('click', closeDrawer);
  });

  const optionCards = document.querySelectorAll('[data-option-card]');
  optionCards.forEach(function (card) {
    card.addEventListener('click', function () {
      optionCards.forEach(function (peer) {
        peer.classList.remove('border-2', 'border-navy', 'bg-navy-8');
        peer.classList.add('border', 'border-navy-16', 'bg-surface');
      });
      card.classList.remove('border', 'border-navy-16', 'bg-surface');
      card.classList.add('border-2', 'border-navy', 'bg-navy-8');
    });
  });
})();
