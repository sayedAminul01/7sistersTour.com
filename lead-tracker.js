(function () {
  var STORAGE_KEY = '7st_traffic_source';
  // Optional later: paste a Google Apps Script Web App URL here to log every lead to a Google Sheet
  var SHEET_WEBHOOK_URL = '';

  function detectSource() {
    var params = new URLSearchParams(window.location.search);
    if (params.get('utm_source')) {
      return params.get('utm_source') + (params.get('utm_medium') ? '-' + params.get('utm_medium') : '');
    }
    var ref = (document.referrer || '').toLowerCase();
    if (!ref || ref.indexOf(window.location.hostname) !== -1) return null;
    if (ref.indexOf('google.') !== -1) return 'Google-Organic';
    if (ref.indexOf('bing.') !== -1 || ref.indexOf('yahoo.') !== -1) return 'Search-Organic';
    if (ref.indexOf('instagram.') !== -1 || ref.indexOf('facebook.') !== -1 || ref.indexOf('youtube.') !== -1) return 'Social';
    return 'Referral';
  }

  try {
    var detected = detectSource();
    if (detected && !localStorage.getItem(STORAGE_KEY)) {
      localStorage.setItem(STORAGE_KEY, detected);
    }
  } catch (e) {}

  function getSavedSource() {
    try {
      return localStorage.getItem(STORAGE_KEY) || 'Direct-Web';
    } catch (e) {
      return 'Direct-Web';
    }
  }

  function recordLead(type, detail) {
    var source = getSavedSource();
    var payload = {
      lead_type: type,
      traffic_source: source,
      page_path: window.location.pathname,
      detail: (detail || '').slice(0, 200),
      timestamp: new Date().toISOString()
    };

    if (typeof window.gtag === 'function') {
      window.gtag('event', 'generate_lead', {
        event_category: type,
        traffic_source: source,
        page_location: window.location.href
      });
    }

    if (SHEET_WEBHOOK_URL) {
      try {
        fetch(SHEET_WEBHOOK_URL, {
          method: 'POST',
          mode: 'no-cors',
          keepalive: true,
          body: JSON.stringify(payload)
        });
      } catch (e) {}
    }
  }

  function tagWhatsAppUrl(rawUrl, triggerType) {
    try {
      var u = new URL(rawUrl, window.location.origin);
      var source = getSavedSource();
      var tag = '[Ref: ' + source + ' | ' + (window.location.pathname || '/') + ']';
      var text = u.searchParams.get('text') || 'Hi, I would like to enquire about a tour package.';
      if (text.indexOf('[Ref:') === -1) {
        u.searchParams.set('text', text + '\n\n' + tag);
      }
      recordLead(triggerType, text);
      return u.toString();
    } catch (e) {
      recordLead(triggerType, rawUrl);
      return rawUrl;
    }
  }

  // 1. Track & tag multi-step JS forms calling window.open("https://wa.me/...")
  var origOpen = window.open;
  window.open = function (url, target, features) {
    if (typeof url === 'string' && (url.indexOf('wa.me/') !== -1 || url.indexOf('whatsapp.com/') !== -1)) {
      url = tagWhatsAppUrl(url, 'whatsapp_form');
    }
    return origOpen.apply(window, arguments);
  };

  // 2. Track & tag direct <a href="https://wa.me/..."> and <a href="tel:..."> clicks
  document.addEventListener('click', function (e) {
    var link = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!link) return;
    var href = link.getAttribute('href') || '';
    if (href.indexOf('wa.me/') !== -1 || href.indexOf('whatsapp.com/') !== -1) {
      link.href = tagWhatsAppUrl(link.href, 'whatsapp_button');
    } else if (href.indexOf('tel:') === 0) {
      recordLead('phone_call', href);
    }
  });
})();