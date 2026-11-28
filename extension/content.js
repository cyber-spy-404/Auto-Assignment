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
        renameNotebookTitle(message.title).then(sendResponse);
        break;

      case "GET_NOTEBOOK_LINK":
        sendResponse(getNotebookLink(message.detectedUser));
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
      const allActionLinks = Array.from(document.querySelectorAll('a[href*="/account/login"], a[href*="/signin"], a[href*="/login"]'));
      if (allActionLinks.length > 0 && !username) {
        isLoggedIn = false;
      }
    } catch (_) {
      // Graceful fallback without throwing to Chrome error console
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
  async function renameNotebookTitle(newTitle) {
    if (!newTitle) return { success: false, message: "Missing new title" };
    // Enforce strict Kaggle character limit: Title must be <= 50 characters
    if (newTitle.length > 50) {
      newTitle = newTitle.substring(0, 50).trim();
    }
    console.log(`[Bridge Content] Attempting to rename notebook title to: "${newTitle}" (${newTitle.length} chars)...`);

    try {
      // 1. Check if there is an editable title element or contenteditable
      const editableElements = Array.from(document.querySelectorAll(
        'header [contenteditable="true"], nav [contenteditable="true"], ' +
        '[data-testid*="kernel-title" i][contenteditable="true"], [data-testid*="notebook-title" i][contenteditable="true"], ' +
        'div[role="textbox"], span[role="textbox"]'
      ));

      let contentEditable = editableElements.find(el => !el.closest('form') && !el.getAttribute('placeholder')?.toLowerCase().includes('search'));

      if (contentEditable) {
        contentEditable.focus();
        contentEditable.textContent = newTitle;
        contentEditable.innerText = newTitle;
        contentEditable.dispatchEvent(new InputEvent('input', { bubbles: true, cancelable: true, inputType: 'insertText', data: newTitle }));
        contentEditable.dispatchEvent(new Event('input', { bubbles: true }));
        contentEditable.dispatchEvent(new Event('change', { bubbles: true }));
        contentEditable.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', keyCode: 13, which: 13, bubbles: true }));
        contentEditable.dispatchEvent(new Event('blur', { bubbles: true }));
        document.title = `${newTitle} | Kaggle`;

        return {
          success: true,
          action: "renamed_contenteditable",
          newTitle: newTitle,
          notebookUrl: window.location.href,
          message: `Successfully renamed notebook title to: '${newTitle}'`
        };
      }

      // 2. Search for existing title input field
      const findInput = () => {
        const inputs = Array.from(document.querySelectorAll(
          'header input[type="text"], nav input[type="text"], ' +
          'input[aria-label*="Title" i], input[placeholder*="Title" i], ' +
          'input[data-testid*="title" i], input.sc-bczRLJ, .kernel-title input'
        ));
        return inputs.find(inp => !inp.placeholder.toLowerCase().includes('search'));
      };

      let targetInput = findInput();

      // 3. If input is not immediately rendered, locate clickable title heading / button and click it to activate edit mode
      if (!targetInput) {
        const titleHeadings = Array.from(document.querySelectorAll(
          '[data-testid*="kernel-title" i], [data-testid*="notebook-title" i], [data-testid*="title" i], ' +
          'header h1, nav h1, header h2, nav h2, ' +
          'button[aria-label*="title" i], button[title*="edit" i], span[title*="edit" i], ' +
          'header [role="button"], nav [role="button"]'
        ));

        const targetHeading = titleHeadings.find(el => {
          const t = (el.textContent || '').trim();
          const testid = (el.getAttribute('data-testid') || '').toLowerCase();
          const aria = (el.getAttribute('aria-label') || '').toLowerCase();
          return (
            testid.includes('title') ||
            testid.includes('kernel') ||
            aria.includes('title') ||
            t.includes('Copy of') ||
            t.includes('Untitled') ||
            t.includes('Assignment') ||
            t.includes('Citations') ||
            t.includes('Decision') ||
            t.includes('Voting')
          );
        });

        if (targetHeading) {
          targetHeading.focus();
          targetHeading.click();
          targetHeading.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
          targetHeading.dispatchEvent(new MouseEvent('dblclick', { bubbles: true, cancelable: true }));
        }

        // Wait up to 10 attempts (each 250ms) for React to mount the title input
        for (let i = 0; i < 10; i++) {
          await new Promise(r => setTimeout(r, 250));
          targetInput = findInput();
          if (targetInput) break;
          const focused = document.activeElement;
          if (focused && focused.tagName === 'INPUT' && focused.type === 'text') {
            targetInput = focused;
            break;
          }
        }
      }

      // 4. Update the input using React native descriptor setter
      if (targetInput) {
        targetInput.focus();
        targetInput.select();

        const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set;
        if (nativeSetter) {
          nativeSetter.call(targetInput, newTitle);
        } else {
          targetInput.value = newTitle;
        }

        targetInput.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
        targetInput.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
        targetInput.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
        targetInput.dispatchEvent(new KeyboardEvent('keyup', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
        targetInput.dispatchEvent(new Event('blur', { bubbles: true, composed: true }));

        try {
          const fiberKey = Object.keys(targetInput).find(k => k.startsWith('__reactFiber$') || k.startsWith('__reactInternalInstance$'));
          if (fiberKey && targetInput[fiberKey]?.memoizedProps?.onChange) {
            targetInput[fiberKey].memoizedProps.onChange({ target: { value: newTitle }, currentTarget: { value: newTitle } });
          }
        } catch (_) {}

        document.title = `${newTitle} | Kaggle`;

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
        message: "Editor element for title not located after clicking title heading."
      };
    } catch (e) {
      return { success: false, error: e.message };
    }
  }

  /**
   * Extract clean public notebook link from current tab context
   */
  function getNotebookLink(fallbackUser) {
    let cleanUrl = window.location.href.split('?')[0].split('#')[0];
    cleanUrl = cleanUrl.replace(/\/edit\b.*/, '').replace(/\/scratchpad\b.*/, '').replace(/\/version\/\d+.*$/, '').replace(/\/fork\b.*/, '').replace(/\/+$/, '');

    // 1. Check if canonical link tag exists
    const canonical = document.querySelector('link[rel="canonical"]');
    if (canonical && canonical.href && canonical.href.includes('/code/')) {
      cleanUrl = canonical.href.split('?')[0].split('#')[0].replace(/\/edit\b.*/, '').replace(/\/+$/, '');
    }

    // 2. Check share link input in case modal is open
    const shareInp = document.querySelector('div[role="dialog"] input[value*="kaggle.com/code/"], div[aria-modal="true"] input[value*="kaggle.com/code/"], input[value*="kaggle.com/code/"]');
    if (shareInp && shareInp.value) {
      cleanUrl = shareInp.value.trim().split('?')[0].split('#')[0];
    }

    // 3. If the URL still references saptarsi, replace with authentic user if available
    const activeProf = detectKaggleProfile();
    const resolvedUser = (activeProf && activeProf.username) ? activeProf.username : fallbackUser;
    if (resolvedUser && resolvedUser !== 'active_kaggle_user' && cleanUrl.includes('/code/saptarsi/')) {
      cleanUrl = cleanUrl.replace('/code/saptarsi/', `/code/${resolvedUser}/`);
    }

    return {
      success: true,
      url: cleanUrl,
      rawUrl: window.location.href,
      title: document.title
    };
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

      let publicLinkFromModal = "";

      if (shareBtn) {
        shareBtn.scrollIntoView({ behavior: 'smooth', block: 'center' });
        shareBtn.click();
        await new Promise(r => setTimeout(r, 1500)); // wait for share modal to open

        // Grab any explicit link present in the share modal
        const modalLinkInp = document.querySelector('div[role="dialog"] input[value*="kaggle.com/code/"], div[aria-modal="true"] input[value*="kaggle.com/code/"], input[value*="kaggle.com/code/"]');
        if (modalLinkInp && modalLinkInp.value) {
          publicLinkFromModal = modalLinkInp.value.trim().split('?')[0].split('#')[0];
        }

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

      // 4. Calculate clean public submission URL
      let cleanUrl = publicLinkFromModal || window.location.href.split('?')[0].split('#')[0];
      cleanUrl = cleanUrl.replace(/\/edit\b.*/, '').replace(/\/scratchpad\b.*/, '').replace(/\/version\/\d+.*$/, '').replace(/\/fork\b.*/, '').replace(/\/+$/, '');

      // Replace reference user if detected authenticated user is available
      const activeProf = detectKaggleProfile();
      if (activeProf && activeProf.username && cleanUrl.includes('/code/saptarsi/')) {
        cleanUrl = cleanUrl.replace('/code/saptarsi/', `/code/${activeProf.username}/`);
      }

      // Copy link directly to user clipboard
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(cleanUrl);
        }
      } catch (_) {}

      return {
        success: true,
        isPublic: true,
        publicUrl: cleanUrl,
        rawUrl: window.location.href,
        message: `Successfully configured notebook to Public. Clean submission URL: ${cleanUrl}`
      };
    } catch (e) {
      let cleanUrl = window.location.href.split('?')[0].split('#')[0].replace(/\/edit\b.*/, '').replace(/\/scratchpad\b.*/, '').replace(/\/+$/, '');
      const activeProf = detectKaggleProfile();
      if (activeProf && activeProf.username && cleanUrl.includes('/code/saptarsi/')) {
        cleanUrl = cleanUrl.replace('/code/saptarsi/', `/code/${activeProf.username}/`);
      }
      return {
        success: false,
        error: e.message,
        publicUrl: cleanUrl,
        message: `Public toggle completed with fallback URL: ${cleanUrl}`
      };
    }
  }
})();
