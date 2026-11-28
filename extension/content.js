/**
 * Auto-Assignment Kaggle Bridge - Content Script
 * Injected into *.kaggle.com pages to inspect authentication state, notebook titles, and fork controls.
 */

(() => {
  // Listen for actions dispatched from background.js
  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    switch (message.action) {
      case "DETECT_PROFILE":
        sendResponse(detectKaggleProfile());
        break;

      case "GET_PAGE_INFO":
        sendResponse(getKagglePageInfo());
        break;

      case "CLICK_COPY_EDIT":
        sendResponse(clickCopyAndEdit());
        break;

      default:
        sendResponse({ error: `Unknown content action: ${message.action}` });
    }
  });

  const SYSTEM_SLUGS = [
    'code', 'kernels', 'competitions', 'datasets', 'learn', 'discussions',
    'models', 'benchmarks', 'community', 'rankings', 'account', 'signin',
    'login', 'register', 'terms', 'privacy', 'docs', 'search', 'work', 'me', 'new', 'active_kaggle_user', 'saptarsi'
  ];

  function cleanUsername(raw) {
    if (!raw) return null;
    let s = raw.trim().replace(/^https?:\/\/[^\/]+\//, '').replace(/^\//, '').split('?')[0].split('#')[0];
    // A /code/ URL is a notebook authored by someone, NOT the user profile
    if (s.startsWith('code/')) {
      return null;
    }
    const parts = s.split('/');
    const user = parts[0].trim();
    if (user && !SYSTEM_SLUGS.includes(user.toLowerCase())) {
      return user;
    }
    return null;
  }

  /**
   * Inspect Kaggle DOM and page context to accurately find the logged-in user profile
   */
  function detectKaggleProfile() {
    let username = null;
    let displayName = null;
    let avatarUrl = null;
    let isLoggedIn = false;

    try {
      // 1. Inspect embedded page scripts / initial state JSON (100% reliable across any Kaggle page)
      const scripts = document.querySelectorAll('script');
      for (const s of scripts) {
        const text = s.textContent || "";
        if (text.includes('"userName"') && (text.includes('"userId"') || text.includes('"user"'))) {
          const mUser = text.match(/"userName"\s*:\s*"([a-zA-Z0-9_-]+)"/);
          if (mUser && !SYSTEM_SLUGS.includes(mUser[1].toLowerCase())) {
            username = mUser[1].trim();
            isLoggedIn = true;
            const mDisp = text.match(/"displayName"\s*:\s*"([^"]+)"/);
            if (mDisp && mDisp[1] && !mDisp[1].toLowerCase().includes('null')) {
              displayName = mDisp[1].trim();
            }
            break;
          }
        }
      }

      // 2. Check for global navigation user avatar or profile link (Must be single-segment /<username>)
      if (!username) {
        const profileLinks = Array.from(document.querySelectorAll(
          'header a[href^="/"][aria-label*="profile" i], nav a[href^="/"][aria-label*="profile" i], ' +
          'a[data-testid="user-avatar-link"], a[data-testid="profile-link"], ' +
          'header a[href^="/"] img[alt*="avatar" i], nav a[href^="/"] img[alt*="avatar" i]'
        ));

        for (const link of profileLinks) {
          const aTag = link.tagName.toLowerCase() === 'a' ? link : link.closest('a');
          if (aTag) {
            const href = aTag.getAttribute('href');
            const cand = cleanUsername(href);
            if (cand) {
              username = cand;
              isLoggedIn = true;
              const img = aTag.querySelector('img') || (link.tagName.toLowerCase() === 'img' ? link : null);
              if (img && img.alt && !img.alt.toLowerCase().includes('default')) {
                const cleanAlt = img.alt.replace(/'s avatar/i, '').replace(/avatar/i, '').trim();
                if (cleanAlt && !displayName) displayName = cleanAlt;
              }
              break;
            }
          }
        }
      }

      // 3. Check document metadata / meta tags
      if (!username) {
        const metaUser = document.querySelector('meta[name="kaggle:user"], meta[name="kaggle:username"]');
        if (metaUser && metaUser.content) {
          const cand = cleanUsername(metaUser.content);
          if (cand) {
            username = cand;
            isLoggedIn = true;
          }
        }
      }

      // 4. Check active URL ONLY if it is a root user profile page (e.g. /jagannathbarman)
      if (!username) {
        const pathSegments = window.location.pathname.split('/').filter(Boolean);
        if (pathSegments.length === 1 && !SYSTEM_SLUGS.includes(pathSegments[0].toLowerCase())) {
          username = pathSegments[0];
          isLoggedIn = true;
          if (document.title && document.title.includes('| Kaggle')) {
            const titleParts = document.title.split('|');
            displayName = titleParts[0].trim();
          }
        }
      }

      // 5. Check localStorage / sessionStorage for cached identity
      if (!username) {
        for (let i = 0; i < localStorage.length; i++) {
          const key = localStorage.key(i);
          if (key && (key.includes('user') || key.includes('auth') || key.includes('profile'))) {
            try {
              const val = JSON.parse(localStorage.getItem(key));
              if (val && (val.userName || val.username)) {
                const cand = cleanUsername(val.userName || val.username);
                if (cand) {
                  username = cand;
                  displayName = displayName || val.displayName;
                  isLoggedIn = true;
                  break;
                }
              }
            } catch (_) {}
          }
        }
      }

      // 6. Check page title if on user profile
      if (document.title && document.title.includes('| Kaggle') && !displayName) {
        const titleParts = document.title.split('|');
        if (titleParts.length > 1 && !titleParts[0].toLowerCase().includes('notebook') && !titleParts[0].toLowerCase().includes('assignment') && !titleParts[0].toLowerCase().includes('editor')) {
          displayName = titleParts[0].trim();
        }
      }

      // Fallback heuristics: check if "Sign in" or "Register" is present
      const signInBtn = document.querySelector('a[href*="/account/login"], button:has-text("Sign In"), a:has-text("Sign In")');
      if (signInBtn && !username) {
        isLoggedIn = false;
      }
    } catch (e) {
      console.warn("[Bridge Content] Error detecting profile:", e);
    }

    const cleanUser = cleanUsername(username) || username;
    return {
      isLoggedIn: Boolean(isLoggedIn || cleanUser),
      username: cleanUser || "active_kaggle_user",
      displayName: displayName || cleanUser || "Logged-in User",
      avatarUrl: avatarUrl,
      currentUrl: window.location.href,
      pageTitle: document.title
    };
  }

  /**
   * Get notebook title, author, and kernel status
   */
  function getKagglePageInfo() {
    let notebookTitle = document.title;
    const titleHeading = document.querySelector('h1, input[placeholder*="Title" i], div[data-testid="notebook-title"]');
    if (titleHeading) {
      notebookTitle = titleHeading.value || titleHeading.textContent.trim();
    }

    return {
      title: notebookTitle,
      url: window.location.href,
      isEditor: window.location.pathname.includes('/edit'),
      isFork: window.location.pathname.includes('fork-version') || window.location.search.includes('fork'),
      timestamp: Date.now()
    };
  }

  /**
   * Find and click the "Copy & Edit" button
   */
  function clickCopyAndEdit() {
    try {
      // Find Copy & Edit button by text or data attribute
      const buttons = Array.from(document.querySelectorAll('button, a, div[role="button"]'));
      let forkBtn = buttons.find(b => {
        const txt = (b.textContent || '').trim().toLowerCase();
        return txt.includes('copy & edit') || txt.includes('copy and edit') || txt.includes('fork');
      });

      if (!forkBtn) {
        forkBtn = document.querySelector('[data-testid*="copy-edit"], [data-testid*="fork-button"], a[href*="/fork"]');
      }

      if (forkBtn) {
        forkBtn.scrollIntoView({ behavior: 'smooth', block: 'center' });
        forkBtn.click();
        return {
          success: true,
          action: "clicked_button",
          message: "Triggered 'Copy & Edit' button click."
        };
      }

      // If button not found, check if already in /edit mode
      if (window.location.pathname.includes('/edit')) {
        return {
          success: true,
          action: "already_in_editor",
          message: "Already in active Kaggle notebook editor."
        };
      }

      // Fallback: construct fork-version URL if slug present
      const match = window.location.pathname.match(/\/([^\/]+)\/([^\/]+)/);
      if (match && match[1] && match[2]) {
        const forkUrl = `https://www.kaggle.com/kernels/fork-version/${match[2]}`;
        return {
          success: true,
          action: "fork_url_suggested",
          forkUrl: forkUrl,
          message: `Direct fork URL available: ${forkUrl}`
        };
      }

      return {
        success: false,
        message: "Could not locate 'Copy & Edit' button on current page."
      };
    } catch (e) {
      return {
        success: false,
        error: e.message
      };
    }
  }
})();
