/* ═══════════════════════════════════════════════
   DEADLINE MAP — Application Frontend Complète
   ════════════════════════════════════════════════

   Ce fichier contient TOUT le JavaScript de l'application :
   1. API         — communication avec le backend Flask
   2. State       — gestion de l'état de l'application
   3. Router      — navigation entre les pages
   4. Auth        — connexion / inscription / déconnexion
   5. Deadlines   — CRUD complet (créer, lire, modifier, supprimer)
   6. Filtres     — recherche et filtrage des deadlines
   7. Modals      — fenêtres pop-up pour créer/modifier/confirmer
   8. Rendu       — affichage HTML de chaque page

   CONCEPT CLÉ : Single Page Application (SPA)
   ─────────────────────────────────────────────
   L'application ne recharge JAMAIS la page. Quand tu navigues
   entre "Dashboard" et "Deadlines", c'est JavaScript qui remplace
   le contenu HTML dans le <div id="app">. C'est plus fluide qu'un
   rechargement complet de la page.
*/

'use strict';

/* ═══════════════════════════════════════════════
   1. API — Communication avec le backend Flask
   ════════════════════════════════════════════════

   Toutes les requêtes HTTP vers le serveur passent par cet objet.

   CONCEPT CLÉ : fetch() et les requêtes HTTP
   ────────────────────────────────────────────
   fetch() est la fonction JavaScript native pour envoyer des requêtes HTTP.
   - GET    → lire des données     (comme consulter une page web)
   - POST   → créer des données    (comme soumettre un formulaire)
   - PUT    → modifier des données (comme mettre à jour un profil)
   - DELETE → supprimer des données

   credentials: 'include' → envoie le cookie de session Flask avec chaque requête.
   Sans ça, le backend ne saurait pas QUI fait la requête.
*/

// En production, le frontend et le backend sont sur le même domaine.
// '' (chaîne vide) = utilise l'URL actuelle du navigateur.
// Exemple : si la page est sur https://deadlinemap.onrender.com,
// les requêtes API iront vers https://deadlinemap.onrender.com/etudiants/...
const API_BASE = '';

// const API_BASE = 'http://127.0.0.1:5002';

const api = {
  /**
   * Méthode centrale : toutes les autres méthodes (get, post, put, delete)
   * passent par ici. Ça évite de répéter le même code partout.
   */
  async request(method, path, body = null) {
    const opts = {
      method,                                          // GET, POST, PUT ou DELETE
      headers: { 'Content-Type': 'application/json' }, // On envoie du JSON
      credentials: 'include',                          // Cookie de session inclus
    };
    // On n'envoie un body que pour POST et PUT (GET et DELETE n'en ont pas)
    if (body) opts.body = JSON.stringify(body);

    const res = await fetch(API_BASE + path, opts);

    // --- Gestion des erreurs HTTP ---
    // Si le serveur répond avec un code d'erreur (4xx ou 5xx),
    // on lance une exception avec le message d'erreur du backend.
    if (!res.ok) {
      const json = await res.json().catch(() => ({}));
      throw new Error(json.erreur || `Erreur ${res.status}: ${res.statusText}`);
    }
    return await res.json();
  },

  // Raccourcis pour chaque méthode HTTP
  get:    (path)       => api.request('GET',    path),
  post:   (path, body) => api.request('POST',   path, body),
  put:    (path, body) => api.request('PUT',    path, body),
  delete: (path)       => api.request('DELETE', path),

  /* ── Endpoints Deadlines ─────────────────────── */

  /** Crée une deadline pour un étudiant donné */
  createDeadline(etudiantId, data) {
    return api.post(`/etudiants/${etudiantId}/deadlines`, data);
  },

  /** Liste toutes les deadlines d'un étudiant */
  listDeadlines(etudiantId) {
    return api.get(`/etudiants/${etudiantId}/deadlines`);
  },

  /** Récupère une deadline par son ID */
  getDeadline(deadlineId) {
    return api.get(`/deadlines/${deadlineId}`);
  },

  /**
   * NOUVEAU : Modifie une deadline existante.
   * Envoie un PUT avec les champs à modifier.
   */
  updateDeadline(deadlineId, data) {
    return api.put(`/deadlines/${deadlineId}`, data);
  },

  /**
   * NOUVEAU : Supprime une deadline.
   * Envoie un DELETE au backend.
   */
  deleteDeadline(deadlineId) {
    return api.delete(`/deadlines/${deadlineId}`);
  },
};


/* ═══════════════════════════════════════════════
   2. STATE — État global de l'application
   ════════════════════════════════════════════════

   CONCEPT CLÉ : l'état (state)
   ─────────────────────────────
   L'état c'est "ce que l'application sait à un instant T".
   Par exemple : qui est connecté ? Quelles deadlines existent ?
   Quelle page est affichée ?

   Tout est centralisé dans un seul objet `state` pour que
   n'importe quelle partie du code puisse y accéder.
*/

const state = {
  // L'étudiant connecté (null si personne n'est connecté).
  // On le lit depuis localStorage au cas où l'utilisateur a rechargé la page.
  etudiant: JSON.parse(localStorage.getItem('etudiant') || 'null'),

  deadlines: [],           // Toutes les deadlines chargées depuis le backend
  filteredDeadlines: [],   // Les deadlines après filtrage (recherche, catégorie...)
  sources: [],             // Les sources iCalendar (pas encore implémenté)
  currentView: 'liste',    // Mode d'affichage : 'liste', 'calendrier' ou 'gantt'
  currentPage: 'dashboard',// Page active dans la sidebar
  authMode: 'login',       // Page d'auth : 'login' ou 'register'
};

/** Sauvegarde l'utilisateur connecté dans le state ET dans localStorage */
function saveUser(etudiant) {
  state.etudiant = etudiant;
  // localStorage persiste même après fermeture du navigateur.
  // Comme ça, l'utilisateur reste "connecté" quand il revient.
  localStorage.setItem('etudiant', JSON.stringify(etudiant));
}

/**
 * Déconnecte l'utilisateur.
 * CORRIGÉ : appelle le backend pour détruire la session côté serveur.
 */
async function logout() {
  try {
    await api.post('/etudiants/deconnexion');
  } catch (err) {
    // Même si le serveur est down, on déconnecte côté frontend
    console.warn('Erreur déconnexion serveur:', err.message);
  }
  state.etudiant = null;
  state.deadlines = [];
  state.filteredDeadlines = [];
  localStorage.removeItem('etudiant');
  navigate('auth');
}


/* ═══════════════════════════════════════════════
   3. ROUTER — Navigation entre les pages
   ════════════════════════════════════════════════

   CONCEPT CLÉ : le routeur
   ─────────────────────────
   Dans une SPA, il n'y a pas de rechargement de page.
   Le "routeur" décide quoi afficher en fonction de state.currentPage.
   navigate('deadlines') → change la page affichée vers la liste des deadlines.
*/

function navigate(page) {
  state.currentPage = page;
  render();  // Re-dessine toute l'interface
}


/* ═══════════════════════════════════════════════
   4. UTILITAIRES — Fonctions d'aide réutilisables
   ════════════════════════════════════════════════ */

/** Affiche un message temporaire en haut à droite (toast notification) */
function toast(message, type = 'success') {
  const icons = { success: '✓', error: '✕', info: 'ℹ' };
  const container = document.getElementById('toast-container');
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.innerHTML = `<span class="toast-icon">${icons[type] || 'ℹ'}</span><span>${message}</span>`;
  container.appendChild(el);
  // Le toast disparaît progressivement après 3 secondes
  setTimeout(() => el.style.opacity = '0', 3000);
  setTimeout(() => el.remove(), 3300);
}

/** Formate une date ISO en format lisible belge : "05 avr. 2026" */
function formatDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('fr-BE', { day: '2-digit', month: 'short', year: 'numeric' });
}

/** Format court pour les petits espaces : "05 avr." */
function formatDateShort(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('fr-BE', { day: '2-digit', month: 'short' });
}

/** Calcule le nombre de jours restants avant une échéance */
function daysUntil(iso) {
  if (!iso) return Infinity;
  return Math.ceil((new Date(iso) - new Date()) / (1000 * 60 * 60 * 24));
}

/** Convertit un nom de priorité en label avec emoji coloré */
function priorityLabel(cls) {
  const map = { urgent: '🔴 Urgent', eleve: '🟠 Élevée', moyen: '🔵 Moyen', faible: '🟢 Faible' };
  return map[cls] || cls;
}

/** Génère les initiales d'un nom (ex: "Jean Dupont" → "JD") */
function initials(nom, prenom) {
  return ((prenom || '')[0] + (nom || '')[0]).toUpperCase();
}

/**
 * NOUVEAU : Détermine la classe de priorité d'une deadline
 * en fonction du nombre de jours restants.
 *
 * C'est une heuristique simple :
 * - ≤ 1 jour  → urgent (rouge)
 * - ≤ 3 jours → eleve (orange)
 * - ≤ 7 jours → moyen (bleu)
 * - > 7 jours → faible (vert)
 */
function getPriorityClass(dl) {
  const d = daysUntil(dl.date_echeance);
  if (d <= 1) return 'urgent';
  if (d <= 3) return 'eleve';
  if (d <= 7) return 'moyen';
  return 'faible';
}


/* ═══════════════════════════════════════════════
   5. DEADLINES — CRUD complet
   ════════════════════════════════════════════════ */

/** Charge toutes les deadlines depuis le backend */
async function loadDeadlines() {
  if (!state.etudiant) return;
  try {
    const res = await api.listDeadlines(state.etudiant.etudiant_id);
    state.deadlines = res.deadlines || [];
    state.filteredDeadlines = [...state.deadlines];
  } catch (err) {
    toast('Erreur chargement deadlines: ' + err.message, 'error');
  }
}

/**
 * Crée une nouvelle deadline via l'API et met à jour l'affichage.
 * Appelée depuis le formulaire du modal.
 */
async function addDeadline(data) {
  if (!state.etudiant) return;
  try {
    const res = await api.createDeadline(state.etudiant.etudiant_id, data);
    // On ajoute la deadline retournée par le serveur à notre liste locale
    state.deadlines.push(res.deadline);
    state.filteredDeadlines = [...state.deadlines];
    toast('Deadline ajoutée avec succès !');
    render();
  } catch (err) {
    toast('Erreur création: ' + err.message, 'error');
  }
}

/**
 * NOUVEAU : Modifie une deadline existante.
 * Met à jour la liste locale après la réponse du serveur.
 */
async function editDeadline(deadlineId, data) {
  try {
    const res = await api.updateDeadline(deadlineId, data);
    // On remplace la deadline modifiée dans notre liste locale.
    // .findIndex() cherche la position de la deadline dans le tableau.
    const idx = state.deadlines.findIndex(d => d.deadline_id === deadlineId);
    if (idx !== -1) state.deadlines[idx] = res.deadline;
    state.filteredDeadlines = [...state.deadlines];
    toast('Deadline modifiée avec succès !');
    render();
  } catch (err) {
    toast('Erreur modification: ' + err.message, 'error');
  }
}

/**
 * NOUVEAU : Supprime une deadline après confirmation.
 * .filter() crée un nouveau tableau SANS la deadline supprimée.
 */
async function removeDeadline(deadlineId) {
  try {
    await api.deleteDeadline(deadlineId);
    // On retire la deadline de notre liste locale
    state.deadlines = state.deadlines.filter(d => d.deadline_id !== deadlineId);
    state.filteredDeadlines = [...state.deadlines];
    toast('Deadline supprimée.');
    render();
  } catch (err) {
    toast('Erreur suppression: ' + err.message, 'error');
  }
}

/** Charge toutes les données au démarrage (après connexion) */
async function loadAllData() {
  await loadDeadlines();
}


/* ═══════════════════════════════════════════════
   6. FILTRES & RECHERCHE
   ════════════════════════════════════════════════

   Les filtres ne font PAS de requête au serveur.
   On filtre les données déjà chargées côté client (JavaScript).
   C'est plus rapide car on évite un aller-retour réseau.
*/

/** Filtre par catégorie de temps (urgent, cette semaine, ce mois) */
function applyFilter(filter) {
  if (filter === 'urgent') {
    state.filteredDeadlines = state.deadlines.filter(d => daysUntil(d.date_echeance) <= 1);
  } else if (filter === 'cette-semaine') {
    state.filteredDeadlines = state.deadlines.filter(d => {
      const j = daysUntil(d.date_echeance);
      return j >= 0 && j <= 7;
    });
  } else if (filter === 'ce-mois') {
    const now = new Date();
    state.filteredDeadlines = state.deadlines.filter(d => {
      const dt = new Date(d.date_echeance);
      return dt.getMonth() === now.getMonth() && dt.getFullYear() === now.getFullYear();
    });
  } else {
    // "tous" → on remet toutes les deadlines
    state.filteredDeadlines = [...state.deadlines];
  }
  // On navigue vers la page deadlines pour voir le résultat
  state.currentPage = 'deadlines';
  render();
}

/**
 * Filtre par priorité (basée sur le nombre de jours restants).
 * Appelée quand on clique sur un "chip" de filtre (Urgent, Élevée, etc.)
 */
function applyPriorityFilter(priority) {
  if (priority === 'tous') {
    state.filteredDeadlines = [...state.deadlines];
  } else {
    state.filteredDeadlines = state.deadlines.filter(d => getPriorityClass(d) === priority);
  }
  renderDeadlinesViewContent();
}

/** Recherche textuelle dans les titres et descriptions */
function filterDeadlines(query) {
  const q = query.toLowerCase();
  state.filteredDeadlines = state.deadlines.filter(d =>
    d.titre.toLowerCase().includes(q) ||
    (d.description && d.description.toLowerCase().includes(q))
  );
  renderDeadlinesViewContent();
}

/** Met à jour uniquement la zone de contenu des deadlines (sans re-rendre toute la page) */
function renderDeadlinesViewContent() {
  const container = document.getElementById('deadlines-view-content');
  if (!container) return;
  container.innerHTML = renderDeadlinesView();
  attachDeadlineChipListeners();
}


/* ═══════════════════════════════════════════════
   7. MODALS — Fenêtres pop-up
   ════════════════════════════════════════════════

   CONCEPT CLÉ : une modale (modal)
   ─────────────────────────────────
   C'est une fenêtre qui s'affiche PAR-DESSUS le contenu principal.
   L'arrière-plan est assombri (l'overlay) pour focaliser l'attention.

   On crée le HTML dynamiquement avec JavaScript puis on l'ajoute
   au <body> avec document.body.appendChild().
*/

/**
 * Ouvre le modal de création/modification de deadline.
 * Si `dl` est fourni → mode édition (les champs sont pré-remplis).
 * Si `dl` est null    → mode création (les champs sont vides).
 */
function openDeadlineModal(dl = null) {
  const isEdit = !!dl;  // !! convertit en booléen : null → false, objet → true

  // --- Création du HTML du modal ---
  const overlay = document.createElement('div');
  overlay.className = 'modal-overlay fade-in';
  overlay.id = 'deadline-modal';

  // Fermer le modal en cliquant sur l'arrière-plan sombre
  overlay.addEventListener('click', (e) => {
    // e.target === overlay vérifie qu'on a cliqué sur le fond,
    // pas sur le contenu du modal lui-même
    if (e.target === overlay) closeModal();
  });

  overlay.innerHTML = `
  <div class="modal-box">
    <div class="modal-header">
      <h3>${isEdit ? '✏️ Modifier la' : '➕ Nouvelle'} deadline</h3>
      <button class="modal-close-btn" id="modal-close-x">&times;</button>
    </div>

    <form id="deadline-form">
      <div class="modal-body">

        <!-- Champ Titre (obligatoire) -->
        <div class="form-group">
          <label>Titre <span style="color:var(--urgent)">*</span></label>
          <input type="text" id="dl-titre" class="form-control"
                 value="${dl ? dl.titre : ''}"
                 placeholder="Ex: Rendre le rapport POO" required>
        </div>

        <!-- Champ Description (optionnel) -->
        <div class="form-group">
          <label>Description</label>
          <textarea id="dl-description" class="form-control" rows="3"
                    placeholder="Détails supplémentaires...">${dl ? (dl.description || '') : ''}</textarea>
        </div>

        <!-- Champ Date d'échéance (obligatoire) -->
        <div class="form-row">
          <div class="form-group">
            <label>Date d'échéance <span style="color:var(--urgent)">*</span></label>
            <input type="datetime-local" id="dl-date" class="form-control"
                   value="${dl && dl.date_echeance ? dl.date_echeance.slice(0, 16) : ''}" required>
          </div>

          <!-- Champ Temps estimé (optionnel) -->
          <div class="form-group">
            <label>Temps estimé (heures)</label>
            <input type="number" id="dl-temps" class="form-control"
                   min="0" step="0.5"
                   value="${dl && dl.temps_estime_h ? dl.temps_estime_h : ''}"
                   placeholder="Ex: 4">
          </div>
        </div>

      </div>

      <div class="modal-footer">
        <button type="button" class="btn btn-ghost" onclick="closeModal()">Annuler</button>
        <button type="submit" class="btn btn-primary">${isEdit ? 'Enregistrer' : 'Créer la deadline'}</button>
      </div>
    </form>
  </div>`;

  document.body.appendChild(overlay);

  // Fermer avec le bouton X
  document.getElementById('modal-close-x').addEventListener('click', closeModal);

  // --- Gestion de la soumission du formulaire ---
  document.getElementById('deadline-form').addEventListener('submit', async (e) => {
    e.preventDefault();  // Empêche le rechargement de la page

    // On récupère les valeurs saisies par l'utilisateur
    const data = {
      titre:         document.getElementById('dl-titre').value.trim(),
      description:   document.getElementById('dl-description').value.trim(),
      date_echeance: document.getElementById('dl-date').value,
      temps_estime:  parseFloat(document.getElementById('dl-temps').value) || null,
    };

    // Validation côté frontend (en plus de celle du backend)
    if (!data.titre) return toast('Le titre est obligatoire.', 'error');
    if (!data.date_echeance) return toast("La date d'échéance est obligatoire.", 'error');

    if (isEdit) {
      // Mode édition : on envoie un PUT
      await editDeadline(dl.deadline_id, data);
    } else {
      // Mode création : on envoie un POST
      await addDeadline(data);
    }
    closeModal();
  });
}

/**
 * NOUVEAU : Ouvre le détail d'une deadline avec option de modification/suppression.
 */
function openDeadlineDetail(deadlineId) {
  const dl = state.deadlines.find(d => d.deadline_id === deadlineId);
  if (!dl) return toast('Deadline introuvable', 'error');

  const pclass = getPriorityClass(dl);
  const d = daysUntil(dl.date_echeance);

  const overlay = document.createElement('div');
  overlay.className = 'modal-overlay fade-in';
  overlay.id = 'detail-modal';
  overlay.addEventListener('click', (e) => { if (e.target === overlay) closeModal(); });

  overlay.innerHTML = `
  <div class="modal-box">
    <div class="modal-header">
      <h3>📋 Détail de la deadline</h3>
      <button class="modal-close-btn" id="detail-close-x">&times;</button>
    </div>

    <div class="modal-body">
      <!-- Titre avec badge de priorité -->
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:16px">
        <h2 style="flex:1;font-size:1.3rem">${dl.titre}</h2>
        <span class="priority-badge ${pclass}">${priorityLabel(pclass)}</span>
      </div>

      <!-- Description -->
      ${dl.description
        ? `<p style="color:var(--text-secondary);margin-bottom:16px;line-height:1.6">${dl.description}</p>`
        : `<p style="color:var(--text-muted);font-style:italic;margin-bottom:16px">Aucune description</p>`
      }

      <!-- Informations -->
      <div class="detail-grid">
        <div class="detail-item">
          <span class="detail-label">📅 Échéance</span>
          <span class="detail-value">${formatDate(dl.date_echeance)}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">⏳ Temps restant</span>
          <span class="detail-value ${d <= 1 ? 'text-urgent' : ''}">${
            d <= 0 ? '⚠️ Passée !' : d === 1 ? '⚠️ Demain !' : d + ' jours'
          }</span>
        </div>
        ${dl.temps_estime_h ? `
        <div class="detail-item">
          <span class="detail-label">🕐 Temps estimé</span>
          <span class="detail-value">${dl.temps_estime_h}h</span>
        </div>` : ''}
        ${dl.created_at ? `
        <div class="detail-item">
          <span class="detail-label">📝 Créée le</span>
          <span class="detail-value">${formatDate(dl.created_at)}</span>
        </div>` : ''}
      </div>
    </div>

    <div class="modal-footer">
      <button class="btn btn-danger" id="detail-delete-btn">🗑 Supprimer</button>
      <button class="btn btn-ghost" onclick="closeModal()">Fermer</button>
      <button class="btn btn-primary" id="detail-edit-btn">✏️ Modifier</button>
    </div>
  </div>`;

  document.body.appendChild(overlay);

  document.getElementById('detail-close-x').addEventListener('click', closeModal);

  // Bouton Modifier → ferme ce modal et ouvre le modal d'édition
  document.getElementById('detail-edit-btn').addEventListener('click', () => {
    closeModal();
    openDeadlineModal(dl);
  });

  // Bouton Supprimer → demande confirmation puis supprime
  document.getElementById('detail-delete-btn').addEventListener('click', () => {
    closeModal();
    openConfirmModal(
      'Supprimer cette deadline ?',
      `Êtes-vous sûr de vouloir supprimer "${dl.titre}" ? Cette action est irréversible.`,
      () => removeDeadline(dl.deadline_id)
    );
  });
}

/**
 * NOUVEAU : Modal de confirmation pour les actions destructrices.
 *
 * Pourquoi ? Supprimer une deadline par accident serait frustrant.
 * Ce modal force l'utilisateur à confirmer son choix.
 *
 * @param {string} title    - Le titre du modal ("Supprimer ?")
 * @param {string} message  - Le message explicatif
 * @param {function} onConfirm - La fonction à exécuter si l'utilisateur confirme
 */
function openConfirmModal(title, message, onConfirm) {
  const overlay = document.createElement('div');
  overlay.className = 'modal-overlay fade-in';
  overlay.id = 'confirm-modal';

  overlay.innerHTML = `
  <div class="modal-box modal-sm">
    <div class="modal-header">
      <h3>⚠️ ${title}</h3>
    </div>
    <div class="modal-body">
      <p style="color:var(--text-secondary);line-height:1.6">${message}</p>
    </div>
    <div class="modal-footer">
      <button class="btn btn-ghost" id="confirm-cancel">Annuler</button>
      <button class="btn btn-danger" id="confirm-ok">Confirmer la suppression</button>
    </div>
  </div>`;

  document.body.appendChild(overlay);

  document.getElementById('confirm-cancel').addEventListener('click', closeModal);
  document.getElementById('confirm-ok').addEventListener('click', () => {
    closeModal();
    onConfirm();  // Exécute l'action confirmée (ex: suppression)
  });
}

/** Ferme n'importe quel modal ouvert */
function closeModal() {
  document.getElementById('deadline-modal')?.remove();
  document.getElementById('detail-modal')?.remove();
  document.getElementById('confirm-modal')?.remove();
}


/* ═══════════════════════════════════════════════
   8. RENDU — Affichage HTML
   ════════════════════════════════════════════════

   CONCEPT CLÉ : template literals (backticks)
   ────────────────────────────────────────────
   En JavaScript, les backticks ` ` permettent d'écrire du HTML
   avec des variables intégrées via ${...}.

   Exemple : `<h1>Bonjour ${prenom}</h1>`
   Si prenom = "Alice" → "<h1>Bonjour Alice</h1>"
*/

/** Point d'entrée du rendu : décide quoi afficher */
function render() {
  const app = document.getElementById('app');
  if (!state.etudiant) {
    // Pas connecté → page d'authentification
    app.innerHTML = renderAuthPage();
    attachAuthListeners();
    return;
  }
  // Connecté → shell de l'application (sidebar + header + contenu)
  app.innerHTML = renderShell(state.currentPage);
  attachShellListeners();
}


/* ── PAGE D'AUTHENTIFICATION ─────────────────── */

function renderAuthPage() {
  const isLogin = state.authMode !== 'register';
  return `
  <div class="auth-page fade-in">
    <div class="auth-visual">
      <div class="deco-blob" style="width:300px;height:300px;background:var(--accent);top:-50px;left:-80px;"></div>
      <div class="deco-blob" style="width:200px;height:200px;background:var(--moyen);bottom:-30px;right:-40px;"></div>
      <div style="position:relative;z-index:1;text-align:center">
        <div class="auth-headline">
          Toutes vos<br><em>deadlines,</em><br>un seul endroit.
        </div>
        <p style="margin-top:24px;color:var(--text-secondary);font-size:0.95rem;max-width:320px">
          Centralisez, priorisez et ne manquez plus jamais une échéance importante.
        </p>
      </div>
    </div>

    <div class="auth-form-area">
      <div class="auth-card">
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:40px">
          <div class="logo-mark" style="width:36px;height:36px;background:var(--accent);border-radius:8px;display:grid;place-items:center;font-weight:800;font-size:18px;color:#080a0f">D</div>
          <span style="font-size:1.1rem;font-weight:700">Deadline<span style="color:var(--accent)">Map</span></span>
        </div>

        <div class="tabs mb-24" id="auth-tabs">
          <div class="tab ${isLogin ? 'active' : ''}" data-mode="login">Connexion</div>
          <div class="tab ${!isLogin ? 'active' : ''}" data-mode="register">Inscription</div>
        </div>

        ${isLogin ? `
        <form id="login-form" style="display:flex;flex-direction:column;gap:18px">
          <div class="form-group">
            <label>Email</label>
            <input type="email" id="l-email" class="form-control" placeholder="alice@univ.be" required>
          </div>
          <div class="form-group">
            <label>Mot de passe</label>
            <input type="password" id="l-pwd" class="form-control" placeholder="Min. 8 caractères" required>
          </div>
          <button type="submit" class="btn btn-primary w-full" style="margin-top:4px">Se connecter →</button>
        </form>
        ` : `
        <form id="register-form" style="display:flex;flex-direction:column;gap:18px">
          <div class="form-row">
            <div class="form-group">
              <label>Prénom</label>
              <input type="text" id="r-prenom" class="form-control" placeholder="Alice" required>
            </div>
            <div class="form-group">
              <label>Nom</label>
              <input type="text" id="r-nom" class="form-control" placeholder="Dupont" required>
            </div>
          </div>
          <div class="form-group">
            <label>Email</label>
            <input type="email" id="r-email" class="form-control" placeholder="alice@univ.be" required>
          </div>
          <div class="form-group">
            <label>Mot de passe</label>
            <input type="password" id="r-pwd" class="form-control" placeholder="Min. 8 caractères" required>
          </div>
          <button type="submit" class="btn btn-primary w-full" style="margin-top:4px">Créer mon compte →</button>
        </form>
        `}
      </div>
    </div>
  </div>`;
}

function attachAuthListeners() {
  // Onglets Connexion / Inscription
  document.querySelectorAll('#auth-tabs .tab').forEach(tab => {
    tab.addEventListener('click', () => {
      state.authMode = tab.dataset.mode;
      render();
    });
  });

  // Formulaire de connexion
  const loginForm = document.getElementById('login-form');
  if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = loginForm.querySelector('button[type=submit]');
      btn.textContent = 'Connexion…'; btn.disabled = true;
      try {
        const res = await api.post('/etudiants/connexion', {
          email: document.getElementById('l-email').value,
          mot_de_passe: document.getElementById('l-pwd').value,
        });
        saveUser(res.etudiant);
        await loadAllData();
        navigate('dashboard');
        toast('Bienvenue ' + res.etudiant.prenom + ' !');
      } catch (err) {
        toast(err.message, 'error');
        btn.textContent = 'Se connecter →'; btn.disabled = false;
      }
    });
  }

  // Formulaire d'inscription
  const registerForm = document.getElementById('register-form');
  if (registerForm) {
    registerForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = registerForm.querySelector('button[type=submit]');
      btn.textContent = 'Création…'; btn.disabled = true;
      try {
        await api.post('/etudiants/inscription', {
          prenom: document.getElementById('r-prenom').value,
          nom:    document.getElementById('r-nom').value,
          email:  document.getElementById('r-email').value,
          mot_de_passe: document.getElementById('r-pwd').value,
        });
        toast('Compte créé ! Connectez-vous maintenant.', 'success');
        state.authMode = 'login';
        render();
      } catch (err) {
        toast(err.message, 'error');
        btn.textContent = 'Créer mon compte →'; btn.disabled = false;
      }
    });
  }
}


/* ── SHELL (sidebar + header + contenu) ──────── */

function renderShell(page) {
  const nav = [
    { id: 'dashboard', icon: '⊞', label: 'Tableau de bord' },
    { id: 'deadlines', icon: '◷', label: 'Deadlines', badge: state.deadlines.filter(d => daysUntil(d.date_echeance) <= 3).length || null },
    { id: 'sources',   icon: '⟳', label: 'Sources & Calendriers' },
    { id: 'rappels',   icon: '🔔', label: 'Rappels' },
  ];

  return `
  <div class="app-shell">
    <aside class="sidebar">
      <div class="sidebar-logo">
        <div class="logo-mark" style="width:32px;height:32px;background:var(--accent);border-radius:8px;display:grid;place-items:center;font-weight:800;color:#080a0f">D</div>
        <div style="font-weight:700">Deadline<span style="color:var(--accent)">Map</span></div>
      </div>

      <div class="sidebar-section-title" style="margin-top:24px;font-size:.7rem;color:var(--text-muted);text-transform:uppercase;letter-spacing:1px;padding:0 12px">Navigation</div>
      ${nav.map(item => `
        <div class="nav-item ${page === item.id ? 'active' : ''}" data-page="${item.id}">
          <span class="nav-icon">${item.icon}</span>
          <span>${item.label}</span>
          ${item.badge ? `<span class="nav-badge">${item.badge}</span>` : ''}
        </div>
      `).join('')}

      <div class="sidebar-section-title" style="margin-top:24px;font-size:.7rem;color:var(--text-muted);text-transform:uppercase;letter-spacing:1px;padding:0 12px">Filtres rapides</div>
      <div class="nav-item" data-filter="urgent"><span class="nav-icon" style="color:var(--urgent)">●</span><span>Urgent</span></div>
      <div class="nav-item" data-filter="cette-semaine"><span class="nav-icon" style="color:var(--eleve)">●</span><span>Cette semaine</span></div>
      <div class="nav-item" data-filter="ce-mois"><span class="nav-icon" style="color:var(--moyen)">●</span><span>Ce mois</span></div>

      <div style="margin-top:auto;padding-top:24px">
        <div class="user-card">
          <div class="avatar" style="width:36px;height:36px;background:var(--accent);border-radius:50%;display:grid;place-items:center;font-weight:700;color:#080a0f;font-size:.85rem">${initials(state.etudiant.nom, state.etudiant.prenom)}</div>
          <div style="flex:1;min-width:0">
            <div style="font-weight:600;font-size:.9rem">${state.etudiant.prenom} ${state.etudiant.nom}</div>
            <div style="font-size:.75rem;color:var(--text-muted)">Étudiant</div>
          </div>
          <button class="btn-icon" id="logout-btn" title="Déconnexion" style="background:none;border:none;color:var(--text-muted);cursor:pointer;font-size:1rem">↩</button>
        </div>
      </div>
    </aside>

    <div style="flex:1;display:flex;flex-direction:column">
      <header class="header">
        <div class="header-left">
          <span style="color:var(--text-muted);font-size:.85rem">DeadlineMap</span>
          <span style="color:var(--text-muted);margin:0 6px">/</span>
          <span style="font-weight:600">${pageName(page)}</span>
        </div>
        <div class="header-right">
          <div class="search-bar">
            <span style="color:var(--text-muted)">⌕</span>
            <input type="text" placeholder="Rechercher une deadline…" id="global-search" style="min-width:180px">
          </div>
          <button class="btn btn-primary" style="padding:8px 16px;font-size:.85rem" id="new-deadline-btn">+ Nouvelle deadline</button>
        </div>
      </header>

      <main class="main-content" id="main-content">
        ${renderPage(page)}
      </main>
    </div>
  </div>`;
}

function pageName(p) {
  return { dashboard: 'Tableau de bord', deadlines: 'Deadlines', sources: 'Sources', rappels: 'Rappels' }[p] || p;
}

function attachShellListeners() {
  // Navigation sidebar
  document.querySelectorAll('.nav-item[data-page]').forEach(el => {
    el.addEventListener('click', () => navigate(el.dataset.page));
  });

  // Déconnexion
  document.getElementById('logout-btn')?.addEventListener('click', (e) => {
    e.stopPropagation();
    logout();
  });

  // Bouton nouvelle deadline
  document.getElementById('new-deadline-btn')?.addEventListener('click', () => openDeadlineModal());

  // Recherche globale
  document.getElementById('global-search')?.addEventListener('input', (e) => {
    filterDeadlines(e.target.value);
  });

  // Filtres rapides sidebar
  document.querySelectorAll('.nav-item[data-filter]').forEach(el => {
    el.addEventListener('click', () => applyFilter(el.dataset.filter));
  });

  // Toggle de vue (liste/calendrier/gantt) — spécifique à la page deadlines
  document.querySelectorAll('.view-btn[data-view]').forEach(btn => {
    btn.addEventListener('click', () => {
      state.currentView = btn.dataset.view;
      renderDeadlinesViewContent();
      // Mettre à jour les boutons actifs
      document.querySelectorAll('.view-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    });
  });

  // Chips de filtre par priorité
  attachDeadlineChipListeners();
}

/** Attache les listeners sur les chips de filtre (Toutes, Urgent, Élevée...) */
function attachDeadlineChipListeners() {
  document.querySelectorAll('#filter-chips .chip').forEach(chip => {
    chip.addEventListener('click', () => {
      // Retirer "active" de tous les chips, puis l'ajouter au cliqué
      document.querySelectorAll('#filter-chips .chip').forEach(c => c.classList.remove('active'));
      chip.classList.add('active');
      applyPriorityFilter(chip.dataset.cat);
    });
  });
}


/* ── PAGES ───────────────────────────────────── */

function renderPage(page) {
  switch (page) {
    case 'dashboard':  return renderDashboard();
    case 'deadlines':  return renderDeadlinesPage();
    case 'sources':    return renderSourcesPage();
    case 'rappels':    return renderRappelsPage();
    default:           return renderDashboard();
  }
}

/* ── DASHBOARD ───────────────────────────────── */
function renderDashboard() {
  const total   = state.deadlines.length;
  const urgent  = state.deadlines.filter(d => daysUntil(d.date_echeance) <= 1).length;
  const semaine = state.deadlines.filter(d => { const j = daysUntil(d.date_echeance); return j > 1 && j <= 7; }).length;

  const upcoming = [...state.deadlines]
    .sort((a, b) => new Date(a.date_echeance) - new Date(b.date_echeance))
    .slice(0, 8);

  return `
  <div class="fade-in">
    <div class="page-header">
      <div>
        <h1 style="font-size:1.5rem;font-weight:700">Bonjour, ${state.etudiant.prenom} 👋</h1>
        <p style="color:var(--text-secondary);margin-top:4px">Voici un aperçu de vos échéances</p>
      </div>
      <span style="font-family:var(--font-mono);font-size:0.8rem;color:var(--text-muted)">
        ${new Date().toLocaleDateString('fr-BE', { weekday: 'long', day: 'numeric', month: 'long' })}
      </span>
    </div>

    <!-- Cartes statistiques -->
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:24px">
      <div class="card" style="border-left:4px solid var(--accent)">
        <div style="font-size:.8rem;color:var(--text-muted)">Total deadlines</div>
        <div style="font-size:2rem;font-weight:800;margin:4px 0">${total}</div>
      </div>
      <div class="card" style="border-left:4px solid var(--urgent)">
        <div style="font-size:.8rem;color:var(--text-muted)">Urgentes (24h)</div>
        <div style="font-size:2rem;font-weight:800;color:var(--urgent);margin:4px 0">${urgent}</div>
      </div>
      <div class="card" style="border-left:4px solid var(--moyen)">
        <div style="font-size:.8rem;color:var(--text-muted)">Cette semaine</div>
        <div style="font-size:2rem;font-weight:800;color:var(--moyen);margin:4px 0">${semaine}</div>
      </div>
    </div>

    <!-- Prochaines échéances + actions rapides -->
    <div style="display:grid;grid-template-columns:1fr 300px;gap:20px">
      <div class="card">
        <div class="card-header" style="margin-bottom:12px">
          <h3>Prochaines échéances</h3>
          <button class="btn btn-ghost" style="font-size:.8rem" onclick="navigate('deadlines')">Tout voir →</button>
        </div>
        ${upcoming.length === 0 ? `
          <div style="text-align:center;padding:40px 0;color:var(--text-muted)">
            <div style="font-size:2rem;margin-bottom:8px">🎉</div>
            <p>Aucune deadline ! Profitez-en.</p>
          </div>
        ` : `
          <div style="display:flex;flex-direction:column;gap:4px">
            ${upcoming.map(dl => renderDeadlineItem(dl)).join('')}
          </div>
        `}
      </div>

      <div style="display:flex;flex-direction:column;gap:16px">
        <div class="card">
          <h3 style="margin-bottom:12px;font-size:.95rem">Action rapide</h3>
          <button class="btn btn-primary w-full" onclick="openDeadlineModal()">+ Nouvelle deadline</button>
        </div>

        ${urgent > 0 ? `
        <div class="card" style="border-color:var(--urgent);background:rgba(255,77,77,0.08)">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px">
            <span style="font-size:1.2rem">⚠️</span>
            <strong style="color:var(--urgent)">${urgent} urgente${urgent > 1 ? 's' : ''}</strong>
          </div>
          <p style="font-size:.85rem;color:var(--text-secondary)">À traiter dans les 24h</p>
          <button class="btn btn-danger w-full" style="margin-top:12px;font-size:.85rem" onclick="applyFilter('urgent')">Voir les urgentes</button>
        </div>
        ` : `
        <div class="card" style="text-align:center;border-color:var(--faible)">
          <div style="font-size:2rem">✅</div>
          <p style="color:var(--faible);font-weight:600;margin-top:8px">Rien d'urgent !</p>
        </div>
        `}
      </div>
    </div>
  </div>`;
}


/* ── PAGE DEADLINES ──────────────────────────── */

function renderDeadlinesPage() {
  return `
  <div class="fade-in">
    <div class="page-header">
      <div>
        <h1 style="font-size:1.5rem;font-weight:700">Deadlines</h1>
        <p style="color:var(--text-secondary);margin-top:4px">${state.deadlines.length} deadline${state.deadlines.length !== 1 ? 's' : ''} au total</p>
      </div>
      <div style="display:flex;align-items:center;gap:12px">
        <div class="view-toggle" style="display:flex;background:var(--panel-2);border-radius:10px;padding:3px">
          <button class="view-btn ${state.currentView === 'liste' ? 'active' : ''}" data-view="liste">☰ Liste</button>
          <button class="view-btn ${state.currentView === 'calendrier' ? 'active' : ''}" data-view="calendrier">⊞ Calendrier</button>
          <button class="view-btn ${state.currentView === 'gantt' ? 'active' : ''}" data-view="gantt">▬ Gantt</button>
        </div>
        <button class="btn btn-primary" style="padding:8px 16px" onclick="openDeadlineModal()">+ Ajouter</button>
      </div>
    </div>

    <!-- Chips de filtre par priorité -->
    <div style="display:flex;gap:8px;margin-bottom:24px;flex-wrap:wrap" id="filter-chips">
      <div class="chip active" data-cat="tous">Toutes</div>
      <div class="chip" data-cat="urgent" style="--chip-color:var(--urgent)">🔴 Urgent</div>
      <div class="chip" data-cat="eleve" style="--chip-color:var(--eleve)">🟠 Élevée</div>
      <div class="chip" data-cat="moyen" style="--chip-color:var(--moyen)">🔵 Moyen</div>
      <div class="chip" data-cat="faible" style="--chip-color:var(--faible)">🟢 Faible</div>
    </div>

    <div id="deadlines-view-content">
      ${renderDeadlinesView()}
    </div>
  </div>`;
}

function renderDeadlinesView() {
  const dls = state.filteredDeadlines || state.deadlines;
  if (state.currentView === 'gantt') return renderGanttView(dls);
  if (state.currentView === 'calendrier') return renderCalendarView(dls);
  return renderListView(dls);
}

function renderListView(dls) {
  if (dls.length === 0) return `
    <div class="card" style="text-align:center;padding:40px">
      <div style="font-size:2rem;margin-bottom:8px">◷</div>
      <h3>Aucune deadline</h3>
      <p style="color:var(--text-muted);margin:8px 0 16px">Ajoutez votre première deadline pour commencer.</p>
      <button class="btn btn-primary" style="display:inline-block" onclick="openDeadlineModal()">+ Ajouter</button>
    </div>`;

  return `
  <div class="card">
    <div style="display:flex;flex-direction:column;gap:4px;padding:8px">
      ${dls.map(dl => renderDeadlineItem(dl, true)).join('')}
    </div>
  </div>`;
}

/** Affiche une ligne de deadline (utilisée dans la liste et le dashboard) */
function renderDeadlineItem(dl, detailed = false) {
  const d = daysUntil(dl.date_echeance);
  const pclass = getPriorityClass(dl);
  const urgClass = d <= 1 ? 'text-urgent' : '';

  return `
  <div class="deadline-item" onclick="openDeadlineDetail(${dl.deadline_id})" style="cursor:pointer;border-radius:10px">
    <div style="width:4px;border-radius:2px;background:var(--${pclass});align-self:stretch"></div>
    <div style="flex:1;min-width:0">
      <div style="font-weight:600">${dl.titre}</div>
      <div style="font-size:.8rem;color:var(--text-muted);margin-top:2px">
        ${dl.description ? dl.description.substring(0, 50) + (dl.description.length > 50 ? '…' : '') : ''}
        ${dl.temps_estime_h ? ` · ~${dl.temps_estime_h}h` : ''}
      </div>
    </div>
    ${detailed ? `<span class="priority-badge ${pclass}">${priorityLabel(pclass)}</span>` : ''}
    <div style="text-align:right;font-size:.85rem;min-width:80px" class="${urgClass}">
      ${d <= 0 ? '<span style="color:var(--urgent)">⚠ Passée</span>' : d === 1 ? '<span style="color:var(--urgent)">⚠ Demain</span>' : `Dans ${d}j`}
      <br><span style="opacity:0.5;font-size:.75rem">${formatDateShort(dl.date_echeance)}</span>
    </div>
  </div>`;
}


/* ── VUE GANTT ───────────────────────────────── */

function renderGanttView(dls) {
  if (dls.length === 0) return `<div class="card" style="text-align:center;padding:40px"><div style="font-size:2rem">▬</div><h3>Aucune deadline</h3></div>`;

  const now   = new Date();
  const dates = dls.map(d => new Date(d.date_echeance));
  const start = new Date(Math.min(...dates));
  const end   = new Date(Math.max(...dates));
  start.setDate(start.getDate() - 2);
  end.setDate(end.getDate() + 2);
  const totalDays = Math.max((end - start) / (86400000), 14);

  function pct(date) { return Math.max(0, Math.min(100, ((new Date(date) - start) / (end - start)) * 100)); }

  return `
  <div class="card">
    <div class="card-header" style="margin-bottom:16px"><h3>Vue Gantt</h3><span style="color:var(--text-muted);font-size:.8rem">${Math.round(totalDays)} jours</span></div>
    <div style="padding:0 16px 16px">
      ${dls.map(dl => {
        const w = Math.max(3, 100 / totalDays);
        const left = pct(dl.date_echeance);
        const pc = getPriorityClass(dl);
        return `
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:8px">
          <div style="width:140px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:.85rem">${dl.titre}</div>
          <div style="flex:1;height:28px;background:var(--panel-2);border-radius:6px;position:relative;overflow:hidden">
            <div style="position:absolute;left:${pct(now)}%;width:2px;height:100%;background:var(--accent);opacity:.5"></div>
            <div style="position:absolute;left:${Math.max(0, left - w)}%;width:${w * 2}%;min-width:60px;height:100%;background:var(--${pc});border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:.7rem;font-weight:600;color:#080a0f" title="${dl.titre}">${formatDateShort(dl.date_echeance)}</div>
          </div>
        </div>`;
      }).join('')}
      <div style="margin-top:8px;display:flex;align-items:center;gap:6px;font-size:.7rem;color:var(--text-muted)">
        <div style="width:12px;height:2px;background:var(--accent)"></div> Aujourd'hui
      </div>
    </div>
  </div>`;
}


/* ── VUE CALENDRIER ──────────────────────────── */

function renderCalendarView(dls) {
  const now    = new Date();
  const year   = now.getFullYear();
  const month  = now.getMonth();
  const first  = new Date(year, month, 1);
  const last   = new Date(year, month + 1, 0);
  const startDay = first.getDay() === 0 ? 6 : first.getDay() - 1;

  const dlsByDay = {};
  dls.forEach(dl => {
    const key = new Date(dl.date_echeance).toDateString();
    if (!dlsByDay[key]) dlsByDay[key] = [];
    dlsByDay[key].push(dl);
  });

  const days = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'];
  let cells = '';
  for (let i = 0; i < startDay; i++) cells += `<div class="cal-cell other-month"></div>`;

  for (let d = 1; d <= last.getDate(); d++) {
    const date  = new Date(year, month, d);
    const isToday = date.toDateString() === now.toDateString();
    const evs   = dlsByDay[date.toDateString()] || [];
    cells += `
    <div class="cal-cell ${isToday ? 'cal-today' : ''}">
      <div style="font-size:.8rem;font-weight:${isToday ? '700' : '400'};color:${isToday ? 'var(--accent)' : 'var(--text-secondary)'}">${d}</div>
      ${evs.slice(0, 3).map(dl => `
        <div class="cal-event ${getPriorityClass(dl)}" onclick="openDeadlineDetail(${dl.deadline_id})" style="cursor:pointer">${dl.titre}</div>
      `).join('')}
      ${evs.length > 3 ? `<div style="font-size:.6rem;color:var(--text-muted)">+${evs.length - 3}</div>` : ''}
    </div>`;
  }

  return `
  <div class="card">
    <div class="card-header" style="margin-bottom:12px"><h3>${now.toLocaleDateString('fr-BE', { month: 'long', year: 'numeric' })}</h3></div>
    <div style="display:grid;grid-template-columns:repeat(7,1fr);gap:1px;padding:0 16px 16px">
      ${days.map(d => `<div style="text-align:center;font-size:.75rem;color:var(--text-muted);padding:8px 0;font-weight:600">${d}</div>`).join('')}
      ${cells}
    </div>
  </div>`;
}


/* ── PAGE SOURCES ────────────────────────────── */

function renderSourcesPage() {
  return `
  <div class="fade-in">
    <div class="page-header">
      <div>
        <h1 style="font-size:1.5rem;font-weight:700">Sources & Calendriers</h1>
        <p style="color:var(--text-secondary);margin-top:4px">Gérez vos abonnements iCalendar</p>
      </div>
    </div>
    <div class="card" style="text-align:center;padding:40px">
      <div style="font-size:2rem;margin-bottom:8px">📅</div>
      <h3>Fonctionnalité à venir</h3>
      <p style="color:var(--text-muted);margin-top:8px">L'importation de sources iCalendar sera disponible prochainement.</p>
    </div>
  </div>`;
}


/* ── PAGE RAPPELS ────────────────────────────── */

function renderRappelsPage() {
  return `
  <div class="fade-in">
    <div class="page-header">
      <div>
        <h1 style="font-size:1.5rem;font-weight:700">Rappels</h1>
        <p style="color:var(--text-secondary);margin-top:4px">Gérez vos notifications</p>
      </div>
    </div>
    <div class="card" style="text-align:center;padding:40px">
      <div style="font-size:2rem;margin-bottom:8px">🔔</div>
      <h3>Fonctionnalité à venir</h3>
      <p style="color:var(--text-muted);margin-top:8px">Les rappels personnalisables seront disponibles prochainement.</p>
    </div>
  </div>`;
}


/* ═══════════════════════════════════════════════
   DÉMARRAGE DE L'APPLICATION
   ════════════════════════════════════════════════

   Si un utilisateur est déjà dans localStorage (= il était connecté
   avant de recharger la page), on charge ses données et on affiche
   le dashboard. Sinon, render() affichera la page de connexion.
*/

if (state.etudiant) {
  loadAllData().then(() => render());
} else {
  render();
}
