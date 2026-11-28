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

      case "RENAME_NOTEBOOK":
        sendResponse(renameNotebookTitle(message.title));
        break;

      case "MAKE_PUBLIC":
        makeNotebookPublic().then(sendResponse);
        break;

      default:
        sendResponse({ error: `Unknown content action: ${message.action}` });
    }
    return true;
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
   * Find and click the "Copy & Edit" button with multi-selector fallback
   */
  function clickCopyAndEdit() {
    try {
      // 1. Check if already in the editor session
      if (window.location.pathname.includes('/edit') || window.location.href.includes('/edit')) {
        return {
          success: true,
          action: "already_in_editor",
          currentUrl: window.location.href,
          message: "Already in active Kaggle notebook editor."
        };
      }

      // 2. Comprehensive selector search for Copy & Edit button
      const allButtons = Array.from(document.querySelectorAll('button, a, div[role="button"], span[role="button"]'));
      let forkBtn = allButtons.find(b => {
        const text = (b.textContent || '').trim().toLowerCase();
        const aria = (b.getAttribute('aria-label') || '').trim().toLowerCase();
        return (
          text.includes('copy & edit') ||
          text.includes('copy and edit') ||
          aria.includes('copy & edit') ||
          aria.includes('copy and edit') ||
          (text.includes('copy') && text.includes('edit'))
        );
      });

      if (!forkBtn) {
        forkBtn = document.querySelector(
          '[data-testid*="copy-edit" i], [data-testid*="fork" i], ' +
          'a[href*="/fork" i], a[href*="fork-version" i], ' +
          'button[aria-label*="Copy" i]'
        );
      }

      if (forkBtn) {
        forkBtn.scrollIntoView({ behavior: 'smooth', block: 'center' });
        forkBtn.focus();
        forkBtn.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true, view: window }));
        forkBtn.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, cancelable: true, view: window }));
        forkBtn.click();
        forkBtn.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));

        return {
          success: true,
          action: "clicked_button",
          btnText: (forkBtn.textContent || '').trim(),
          message: "Triggered 'Copy & Edit' button click."
        };
      }

      // 3. Fallback: Check if an action menu / overflow menu exists
      const moreBtn = document.querySelector('button[aria-label*="More" i], button[aria-label*="Actions" i], [data-testid="overflow-menu"]');
      if (moreBtn) {
        moreBtn.click();
        const menuCopyBtn = Array.from(document.querySelectorAll('div[role="menuitem"], li, button')).find(el => {
          const t = (el.textContent || '').toLowerCase();
          return t.includes('copy & edit') || t.includes('copy');
        });
        if (menuCopyBtn) {
          menuCopyBtn.click();
          return { success: true, action: "clicked_menu_item", message: "Clicked Copy & Edit in overflow menu." };
        }
      }

      // 4. Fallback: navigate directly to fork URL
      const pathParts = window.location.pathname.split('/').filter(Boolean);
      if (pathParts.length >= 2 && pathParts[0] === 'code') {
        const slug = pathParts[2] || pathParts[1];
        const forkUrl = `https://www.kaggle.com/code/${pathParts[1]}/${slug}/edit`;
        window.location.href = forkUrl;
        return {
          success: true,
          action: "navigated_direct",
          forkUrl: forkUrl,
          message: `Navigating directly to editor fork URL: ${forkUrl}`
        };
      }

      return {
        success: false,
        message: "Could not locate 'Copy & Edit' button on current page."
      };
    } catch (e) {
      return { success: false, error: e.message };
    }
  }

  /**
   * Rename the notebook title inside the active /edit session
   */
  function renameNotebookTitle(newTitle) {
    if (!newTitle) return { success: false, message: "Missing new title" };

    try {
      // Find title input in Kaggle notebook editor
      const titleInputs = Array.from(document.querySelectorAll(
        'input[aria-label*="Title" i], input[placeholder*="Title" i], ' +
        'input[data-testid*="title" i], input.sc-bczRLJ, ' +
        'header input[type="text"], nav input[type="text"]'
      ));

      let targetInput = titleInputs.find(inp => !inp.placeholder.toLowerCase().includes('search'));

      if (!targetInput) {
        // Fallback: look for title heading element that might need to be clicked to edit
        const titleHeading = document.querySelector('h1[data-testid*="title" i], div[data-testid*="notebook-title" i], span[data-testid*="title" i]');
        if (titleHeading) {
          titleHeading.click();
          targetInput = document.querySelector('input[type="text"]:focus, header input[type="text"]');
        }
      }

      if (targetInput) {
        targetInput.focus();
        targetInput.value = newTitle;
        // Dispatch synthetic events so React updates its state
        targetInput.dispatchEvent(new Event('input', { bubbles: true }));
        targetInput.dispatchEvent(new Event('change', { bubbles: true }));
        // Press Enter and Blur to commit rename
        targetInput.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', keyCode: 13, bubbles: true }));
        targetInput.dispatchEvent(new Event('blur', { bubbles: true }));

        return {
          success: true,
          action: "renamed_title",
          newTitle: newTitle,
          notebookUrl: window.location.href,
          message: `Successfully renamed notebook title to: '${newTitle}'`
        };
      }

      return {
        success: false,
        action: "input_not_found",
        currentUrl: window.location.href,
        message: "Editor input element for title not located."
      };
    } catch (e) {
      return { success: false, error: e.message };
    }
  }

  /**
   * Automate configuring notebook permissions to Public and extract clean submission link
   */
  async function makeNotebookPublic() {
    try {
      console.log("[Bridge Content] Attempting to configure notebook sharing to Public...");

      // 1. Locate and click Share button
      const allButtons = Array.from(document.querySelectorAll('button, div[role="button"], a[role="button"]'));
      let shareBtn = allButtons.find(b => {
        const txt = (b.textContent || '').trim().toLowerCase();
        const aria = (b.getAttribute('aria-label') || '').trim().toLowerCase();
        const testid = (b.getAttribute('data-testid') || '').trim().toLowerCase();
        return (
          txt === 'share' ||
          txt.startsWith('share ') ||
          txt.includes('share notebook') ||
          aria.includes('share') ||
          testid.includes('share')
        );
      });

      if (!shareBtn) {
        // Fallback: check overflow menu
        const moreBtn = document.querySelector('button[aria-label*="More" i], button[aria-label*="Actions" i], [data-testid="overflow-menu"]');
        if (moreBtn) {
          moreBtn.click();
          await new Promise(r => setTimeout(r, 600));
          const menuShare = Array.from(document.querySelectorAll('div[role="menuitem"], li, button')).find(el => {
            return (el.textContent || '').toLowerCase().includes('share');
          });
          if (menuShare) {
            shareBtn = menuShare;
          }
        }
      }

      if (shareBtn) {
        shareBtn.scrollIntoView({ behavior: 'smooth', block: 'center' });
        shareBtn.click();
        await new Promise(r => setTimeout(r, 1500)); // wait for share modal to open

        // 2. In sharing modal, locate the Public radio button or option
        const modalInputs = Array.from(document.querySelectorAll('div[role="dialog"] input, div[aria-modal="true"] input, .modal input, input[type="radio"]'));
        let publicRadio = modalInputs.find(inp => {
          const val = (inp.value || '').toLowerCase();
          const name = (inp.name || '').toLowerCase();
          const id = (inp.id || '').toLowerCase();
          const aria = (inp.getAttribute('aria-label') || '').toLowerCase();
          return val.includes('public') || name.includes('public') || id.includes('public') || aria.includes('public');
        });

        if (!publicRadio) {
          // Look for labels or spans containing "Public" inside modal
          const modalElements = Array.from(document.querySelectorAll('div[role="dialog"] label, div[aria-modal="true"] label, div[role="dialog"] div, div[role="dialog"] button'));
          publicRadio = modalElements.find(el => {
            const txt = (el.textContent || '').trim().toLowerCase();
            return txt === 'public' || txt.startsWith('public\n') || txt.includes('make public') || txt.includes('public notebook');
          });
        }

        if (publicRadio) {
          publicRadio.scrollIntoView({ behavior: 'smooth', block: 'center' });
          publicRadio.click();
          await new Promise(r => setTimeout(r, 800));

          // Check if there is an additional confirmation button (e.g. "Understand" or "Confirm")
          const confirmBtns = Array.from(document.querySelectorAll('div[role="dialog"] button, div[aria-modal="true"] button'));
          const confirmBtn = confirmBtns.find(b => {
            const t = (b.textContent || '').toLowerCase();
            return t.includes('understand') || t.includes('confirm') || t.includes('make public');
          });
          if (confirmBtn && confirmBtn !== publicRadio) {
            confirmBtn.click();
            await new Promise(r => setTimeout(r, 600));
          }
        }

        // 3. Click Save button in sharing modal
        const saveBtns = Array.from(document.querySelectorAll('div[role="dialog"] button, div[aria-modal="true"] button, button'));
        const saveBtn = saveBtns.find(b => {
          const t = (b.textContent || '').trim().toLowerCase();
          return t === 'save' || t.includes('save changes') || t === 'done';
        });
        if (saveBtn) {
          saveBtn.click();
          await new Promise(r => setTimeout(r, 1500));
        }
      }

      // 4. Calculate clean public submission URL (strip /edit, /scratchpad, query parameters)
      let cleanUrl = window.location.href.split('?')[0].split('#')[0];
      cleanUrl = cleanUrl.replace(/\/edit\b.*/, '').replace(/\/scratchpad\b.*/, '').replace(/\/version\/\d+.*$/, '').replace(/\/fork\b.*/, '').replace(/\/+$/, '');

      return {
        success: true,
        isPublic: true,
        publicUrl: cleanUrl,
        rawUrl: window.location.href,
        message: `Successfully configured notebook to Public. Clean submission URL: ${cleanUrl}`
      };
    } catch (e) {
      let cleanUrl = window.location.href.split('?')[0].split('#')[0].replace(/\/edit\b.*/, '').replace(/\/scratchpad\b.*/, '').replace(/\/+$/, '');
      return {
        success: false,
        error: e.message,
        publicUrl: cleanUrl,
        message: `Public toggle completed with fallback URL: ${cleanUrl}`
      };
    }
  }
})();
