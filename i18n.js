// Système de traduction pour Disk2Fly
class I18n {
  constructor() {
    this.currentLang = localStorage.getItem('disk2fly_lang') || this.detectLanguage();
    this.translations = {};
    this.loadedLanguages = new Set();
  }

  // Détection automatique de la langue du navigateur
  detectLanguage() {
    const browserLang = navigator.language || navigator.userLanguage;
    const langCode = browserLang.split('-')[0]; // 'fr-FR' -> 'fr'
    return ['fr', 'en', 'ar'].includes(langCode) ? langCode : 'fr';
  }

  // Charger toutes les traductions depuis le serveur
  async load() {
    try {
      const response = await fetch('/api/translations');
      if (!response.ok) {
        console.error('Erreur lors du chargement des traductions');
        return false;
      }
      this.translations = await response.json();
      this.loadedLanguages = new Set(Object.keys(this.translations));
      return true;
    } catch (error) {
      console.error('Erreur réseau lors du chargement des traductions:', error);
      return false;
    }
  }

  // Obtenir une traduction
  t(key, fallback = key) {
    const lang = this.translations[this.currentLang];
    if (!lang) return fallback;
    return lang[key] || fallback;
  }

  // Changer la langue
  setLanguage(langCode) {
    if (!this.loadedLanguages.has(langCode)) {
      console.warn(`Langue non disponible: ${langCode}`);
      return false;
    }
    this.currentLang = langCode;
    localStorage.setItem('disk2fly_lang', langCode);
    
    // Appliquer RTL pour l'arabe
    if (langCode === 'ar') {
      document.documentElement.setAttribute('dir', 'rtl');
      document.documentElement.setAttribute('lang', 'ar');
    } else {
      document.documentElement.setAttribute('dir', 'ltr');
      document.documentElement.setAttribute('lang', langCode);
    }
    
    this.updateDOM();
    return true;
  }

  // Mettre à jour tous les éléments avec data-i18n
  updateDOM() {
    // Mettre à jour le titre de la page
    document.title = this.t('app_title', 'Disk2Fly — Analyseur de disque');

    // Mettre à jour tous les éléments avec data-i18n
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      if (key) {
        el.textContent = this.t(key);
      }
    });

    // Mettre à jour tous les placeholders avec data-i18n-placeholder
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
      const key = el.getAttribute('data-i18n-placeholder');
      if (key) {
        el.placeholder = this.t(key);
      }
    });

    // Mettre à jour tous les attributs title avec data-i18n-title
    document.querySelectorAll('[data-i18n-title]').forEach(el => {
      const key = el.getAttribute('data-i18n-title');
      if (key) {
        el.title = this.t(key);
      }
    });

    // Déclencher un événement personnalisé pour permettre aux autres scripts de réagir
    window.dispatchEvent(new CustomEvent('languageChanged', { 
      detail: { lang: this.currentLang } 
    }));
  }

  // Obtenir la langue actuelle
  getCurrentLanguage() {
    return this.currentLang;
  }

  // Obtenir les langues disponibles
  getAvailableLanguages() {
    return Array.from(this.loadedLanguages);
  }
}

// Instance globale
const i18n = new I18n();

// Initialisation automatique au chargement de la page
document.addEventListener('DOMContentLoaded', async () => {
  const loaded = await i18n.load();
  if (loaded) {
    i18n.setLanguage(i18n.currentLang);
  }
});
