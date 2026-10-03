(function () {
  'use strict';

  var key = 'zuowen_theme';
  var root = document.documentElement;
  var system = window.matchMedia('(prefers-color-scheme: dark)');
  var preference = readPreference();
  var button;
  var icon;
  var label;

  function readPreference() {
    try {
      var value = localStorage.getItem(key);
      return value === 'light' || value === 'dark' ? value : null;
    } catch (error) {
      return null;
    }
  }

  function applyTheme() {
    var theme = preference || (system.matches ? 'dark' : 'light');
    root.setAttribute('data-theme', theme);
    document.querySelectorAll('meta[name="theme-color"]').forEach(function (meta) {
      meta.content = theme === 'dark' ? '#12171F' : '#F5F6F2';
    });
    if (button) {
      var nextLabel = theme === 'dark' ? '白天模式' : '夜间模式';
      icon.textContent = theme === 'dark' ? '☀' : '☾';
      label.textContent = nextLabel;
      button.setAttribute('aria-label', '切换到' + nextLabel);
      button.title = '切换到' + nextLabel;
    }
  }

  // Run in the head so the saved theme is applied before the page is painted.
  applyTheme();

  function mountToggle() {
    var header = document.querySelector('.top-in');
    if (!header) return;

    button = document.createElement('button');
    button.type = 'button';
    button.className = 'theme-toggle';
    icon = document.createElement('span');
    icon.className = 'theme-toggle-icon';
    icon.setAttribute('aria-hidden', 'true');
    label = document.createElement('span');
    button.appendChild(icon);
    button.appendChild(label);
    button.addEventListener('click', function () {
      preference = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(key, preference); } catch (error) {}
      applyTheme();
    });
    header.appendChild(button);
    applyTheme();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountToggle, { once: true });
  } else {
    mountToggle();
  }

  // Follow the system until the reader chooses a mode, and sync open pages.
  if (system.addEventListener) system.addEventListener('change', applyTheme);
  else system.addListener(applyTheme);
  window.addEventListener('storage', function (event) {
    if (event.key !== key && event.key !== null) return;
    preference = readPreference();
    applyTheme();
  });
  window.addEventListener('pageshow', function (event) {
    if (!event.persisted) return;
    preference = readPreference();
    applyTheme();
  });
}());
