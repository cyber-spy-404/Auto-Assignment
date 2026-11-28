/**
 * Auto-Assignment Kaggle Bridge - Popup Controller
 * Manages tab rendering, bridge health status, and live capture triggers.
 */

document.addEventListener('DOMContentLoaded', () => {
  const statusPill = document.getElementById('statusPill');
  const statusText = document.getElementById('statusText');
  const pingLatency = document.getElementById('pingLatency');
  const bridgePortInput = document.getElementById('bridgePortInput');
  const savePortBtn = document.getElementById('savePortBtn');
  const tabList = document.getElementById('tabList');
  const tabCountBadge = document.getElementById('tabCountBadge');
  const emptyTabsHint = document.getElementById('emptyTabsHint');
  const captureActiveBtn = document.getElementById('captureActiveBtn');
  const detectUserBtn = document.getElementById('detectUserBtn');
  const refreshBtn = document.getElementById('refreshBtn');
  const previewCard = document.getElementById('previewCard');
  const previewImg = document.getElementById('previewImg');
  const previewDimensions = document.getElementById('previewDimensions');
  const previewTimestamp = document.getElementById('previewTimestamp');
  const copyDataUrlBtn = document.getElementById('copyDataUrlBtn');
  const userCard = document.getElementById('userCard');
  const detectedUserName = document.getElementById('detectedUserName');
  const detectedDisplayName = document.getElementById('detectedDisplayName');

  let currentTabs = [];
  let selectedTabId = null;
  let lastCapturedDataUrl = "";

  function renderUserInfo(user) {
    if (user && user.username && user.username !== 'active_kaggle_user') {
      if (userCard) userCard.style.display = "block";
      if (detectedUserName) detectedUserName.textContent = `@${user.username}`;
      if (detectedDisplayName) detectedDisplayName.textContent = user.displayName || user.username;
    }
  }

  // Load saved port, cached user, and cached links
  chrome.storage.local.get(['bridgePort', 'detectedUser', 'userLinks'], (result) => {
    if (result.bridgePort) {
      bridgePortInput.value = result.bridgePort;
      pingLatency.textContent = `PORT ${result.bridgePort}`;
    }
    if (result.detectedUser) {
      renderUserInfo(result.detectedUser);
    }
    if (result.userLinks) {
      renderGrabbedLinks(result.userLinks);
    }
  });

  // Query background status
  function updateStatus() {
    chrome.runtime.sendMessage({ action: "GET_STATUS" }, (response) => {
      if (chrome.runtime.lastError || !response) {
        statusPill.className = "status-pill";
        statusText.textContent = "Offline";
        return;
      }

      if (response.isConnected) {
        statusPill.className = "status-pill connected";
        statusText.textContent = "Connected";
      } else {
        statusPill.className = "status-pill";
        statusText.textContent = "Listening";
      }

      if (response.cachedUser) {
        renderUserInfo(response.cachedUser);
      }

      currentTabs = response.tabs || [];
      renderTabs(currentTabs);
    });
  }

  // Render open Kaggle tabs
  function renderTabs(tabs) {
    tabCountBadge.textContent = `${tabs.length} TAB${tabs.length === 1 ? '' : 'S'}`;

    if (tabs.length === 0) {
      emptyTabsHint.style.display = "block";
      tabList.innerHTML = "";
      tabList.appendChild(emptyTabsHint);
      return;
    }

    emptyTabsHint.style.display = "none";
    tabList.innerHTML = "";

    tabs.forEach((tab) => {
      const item = document.createElement('div');
      item.className = `tab-item ${tab.active ? 'active' : ''} ${selectedTabId === tab.id ? 'selected' : ''}`;
      item.setAttribute('role', 'listitem');
      item.setAttribute('tabindex', '0');

      const header = document.createElement('div');
      header.className = 'tab-header';

      const title = document.createElement('span');
      title.className = 'tab-title';
      title.textContent = tab.title || "Kaggle Notebook / Session";
      title.title = tab.title || "";

      header.appendChild(title);

      if (tab.active) {
        const badge = document.createElement('span');
        badge.className = 'tab-badge';
        badge.textContent = "ACTIVE";
        header.appendChild(badge);
      }

      const url = document.createElement('span');
      url.className = 'tab-url';
      url.textContent = tab.url || "https://www.kaggle.com";
      url.title = tab.url || "";

      item.appendChild(header);
      item.appendChild(url);

      item.addEventListener('click', () => {
        selectedTabId = tab.id;
        document.querySelectorAll('.tab-item').forEach(el => el.classList.remove('selected'));
        item.classList.add('selected');
        // Focus this tab in Chrome
        chrome.windows.update(tab.windowId, { focused: true });
        chrome.tabs.update(tab.id, { active: true });
      });

      tabList.appendChild(item);
    });
  }

  // Handle Capture Tab Click
  captureActiveBtn.addEventListener('click', () => {
    captureActiveBtn.disabled = true;
    captureActiveBtn.textContent = "Capturing...";

    chrome.runtime.sendMessage({
      action: "TRIGGER_CAPTURE",
      tabId: selectedTabId
    }, (res) => {
      captureActiveBtn.disabled = false;
      captureActiveBtn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path><circle cx="12" cy="13" r="4"></circle></svg> Capture Tab`;

      if (res && res.success && res.data && res.data.dataUrl) {
        lastCapturedDataUrl = res.data.dataUrl;
        previewImg.src = res.data.dataUrl;
        previewCard.classList.add('visible');
        previewTimestamp.textContent = new Date().toLocaleTimeString();

        // Calculate image size
        const img = new Image();
        img.onload = () => {
          previewDimensions.textContent = `${img.naturalWidth}x${img.naturalHeight}px`;
        };
        img.src = res.data.dataUrl;
      } else {
        alert("Capture failed: " + (res ? res.error : "Unknown error"));
      }
    });
  });

  // Handle Detect User Profile
  detectUserBtn.addEventListener('click', () => {
    detectUserBtn.disabled = true;
    detectUserBtn.textContent = "Detecting...";

    const targetTab = currentTabs.find(t => selectedTabId ? t.id === selectedTabId : t.active) || currentTabs[0];
    if (!targetTab) {
      alert("No open Kaggle tab found. Please open kaggle.com first.");
      detectUserBtn.disabled = false;
      detectUserBtn.textContent = "Detect User";
      return;
    }

    chrome.tabs.sendMessage(targetTab.id, { action: "DETECT_PROFILE" }, (response) => {
      detectUserBtn.disabled = false;
      detectUserBtn.textContent = "Detect User";

      if (chrome.runtime.lastError || !response) {
        // Fallback: try asking background worker to detect across all tabs
        chrome.runtime.sendMessage({ action: "GET_STATUS" }, (statusResp) => {
          if (statusResp && statusResp.cachedUser) {
            renderUserInfo(statusResp.cachedUser);
            alert(`Logged in Kaggle User:\nUsername: ${statusResp.cachedUser.username}\nDisplay Name: ${statusResp.cachedUser.displayName}`);
          } else {
            alert("Could not reach Kaggle page script. Make sure the tab is completely loaded.");
          }
        });
        return;
      }

      if (response.isLoggedIn && response.username && response.username !== "active_kaggle_user") {
        renderUserInfo(response);
        // Persist to storage
        chrome.storage.local.set({ detectedUser: response });
        // Notify background service worker
        chrome.runtime.sendMessage({ action: "USER_DETECTED", user: response });

        // Forward immediately to Python Bridge HTTP server
        const port = bridgePortInput.value.trim() || "8765";
        fetch(`http://127.0.0.1:${port}/user`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(response)
        }).catch(() => {});

        alert(`Logged in Kaggle User Detected & Synced with Automation:\nUsername: @${response.username}\nDisplay Name: ${response.displayName}\nURL: ${response.currentUrl}`);
      } else {
        alert(`Kaggle page loaded, but no active logged-in user session found.\nURL: ${response.currentUrl}`);
      }
    });
  });

  // Handle Save Port
  savePortBtn.addEventListener('click', () => {
    const port = parseInt(bridgePortInput.value.trim(), 10);
    if (isNaN(port) || port < 1024 || port > 65535) {
      alert("Invalid port number. Enter a number between 1024 and 65535.");
      return;
    }

    chrome.runtime.sendMessage({ action: "SET_PORT", port: port }, (res) => {
      if (res && res.success) {
        pingLatency.textContent = `PORT ${port}`;
        updateStatus();
      }
    });
  });

  // Handle Copy & Edit All Assignments
  const forkAllBtn = document.getElementById('forkAllBtn');
  const makePublicBtn = document.getElementById('makePublicBtn');
  const forkActiveBtn = document.getElementById('forkActiveBtn');
  const grabLinksBtn = document.getElementById('grabLinksBtn');
  const renameActiveBtn = document.getElementById('renameActiveBtn');
  const copyAllLinksBtn = document.getElementById('copyAllLinksBtn');
  const linksCard = document.getElementById('linksCard');
  const linksList = document.getElementById('linksList');
  const forkLogBox = document.getElementById('forkLogBox');

  function logFork(msg) {
    if (forkLogBox) {
      forkLogBox.style.display = "block";
      const line = document.createElement('div');
      line.textContent = `[${new Date().toLocaleTimeString()}] ${msg}`;
      forkLogBox.appendChild(line);
      forkLogBox.scrollTop = forkLogBox.scrollHeight;
    }
  }

  function renderGrabbedLinks(links) {
    if (!links || Object.keys(links).length === 0) return;
    if (linksCard) linksCard.style.display = "block";
    if (!linksList) return;
    linksList.innerHTML = "";

    const labels = {
      a1_main: "Assignment 1 (Main Citations OLS)",
      a1_ref: "Assignment 1 Ref (Linear Regression)",
      a2_main: "Assignment 2 (Decision Tree & RF)",
      a2_3_ref: "Assignment 2/3 Ref (Bagging/Boosting)",
      a3_main: "Assignment 3 (Boosting & Voting)"
    };

    Object.entries(links).forEach(([k, url]) => {
      const row = document.createElement('div');
      row.style.display = 'flex';
      row.style.alignItems = 'center';
      row.style.justifyContent = 'space-between';
      row.style.padding = '6px 8px';
      row.style.background = 'rgba(0,0,0,0.03)';
      row.style.borderRadius = '6px';
      row.style.gap = '8px';

      const info = document.createElement('div');
      info.style.overflow = 'hidden';

      const title = document.createElement('div');
      title.style.fontSize = '11px';
      title.style.fontWeight = '600';
      title.style.color = '#0284c7';
      title.textContent = labels[k] || k;

      const urlSpan = document.createElement('div');
      urlSpan.style.fontSize = '10px';
      urlSpan.style.color = '#64748b';
      urlSpan.style.whiteSpace = 'nowrap';
      urlSpan.style.overflow = 'hidden';
      urlSpan.style.textOverflow = 'ellipsis';
      urlSpan.style.maxWidth = '210px';
      urlSpan.style.fontFamily = 'monospace';
      urlSpan.textContent = url;
      urlSpan.title = url;

      info.appendChild(title);
      info.appendChild(urlSpan);

      const copyBtn = document.createElement('button');
      copyBtn.className = 'btn btn-secondary';
      copyBtn.style.minHeight = '24px';
      copyBtn.style.padding = '0 8px';
      copyBtn.style.fontSize = '10px';
      copyBtn.textContent = 'Copy';
      copyBtn.addEventListener('click', () => {
        navigator.clipboard.writeText(url).then(() => {
          copyBtn.textContent = 'Copied!';
          setTimeout(() => { copyBtn.textContent = 'Copy'; }, 1500);
        });
      });

      row.appendChild(info);
      row.appendChild(copyBtn);
      linksList.appendChild(row);
    });
  }

  // Handle Grab & Sync Public Links Button
  if (grabLinksBtn) {
    grabLinksBtn.addEventListener('click', () => {
      grabLinksBtn.disabled = true;
      grabLinksBtn.textContent = "Grabbing Links from Chrome...";
      logFork("Inspecting open Kaggle tabs to resolve and sync authentic public submission links...");

      chrome.runtime.sendMessage({ action: "TRIGGER_GRAB_LINKS" }, (res) => {
        grabLinksBtn.disabled = false;
        grabLinksBtn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path></svg> ⚡ Grab & Sync Public Links to Word`;

        if (res && res.links) {
          renderGrabbedLinks(res.links);
          logFork("✓ Successfully grabbed and synchronized all authentic Kaggle links!");
          alert(`✓ Public Kaggle links grabbed & synchronized with Word Report Automation:\n\nUser: @${res.user || 'detected_user'}\n\nAll 5 assignment links are ready and synced to Word!`);
        } else {
          logFork("Notice: " + (res ? res.error : "Could not grab links"));
          alert("Could not grab links from open tabs: " + (res ? res.error : "Check Kaggle tabs"));
        }
      });
    });
  }

  // Handle Rename Active Notebook to Own Version
  if (renameActiveBtn) {
    renameActiveBtn.addEventListener('click', () => {
      const targetTab = currentTabs.find(t => selectedTabId ? t.id === selectedTabId : t.active) || currentTabs[0];
      if (!targetTab) {
        alert("No active Kaggle tab found. Please open your notebook editor first.");
        return;
      }

      renameActiveBtn.disabled = true;
      renameActiveBtn.textContent = "Renaming to Own Version...";
      logFork(`Detecting assignment and renaming active tab: ${targetTab.title || targetTab.url}`);

      const u = (targetTab.url || "").toLowerCase();
      const tit = (targetTab.title || "").toLowerCase();

      let targetTitle = "Assignment 1 - Citations Analysis Regression";
      if (u.includes('decision') || u.includes('tree') || u.includes('forest') || u.includes('bagging') || tit.includes('decision')) {
        targetTitle = "Assignment 2 - Decision Tree & Random Forest";
      } else if (u.includes('voting') || u.includes('boost') || u.includes('adaboost') || tit.includes('voting') || tit.includes('boost')) {
        targetTitle = "Assignment 3 - Boosting & Voting Classifiers";
      }

      let chosenTitle = prompt("Confirm Own Version Title (Kaggle max 50 chars):", targetTitle);
      if (!chosenTitle) {
        renameActiveBtn.disabled = false;
        renameActiveBtn.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg> ✏️ Rename Active Notebook to Own Version`;
        return;
      }

      if (chosenTitle.length > 50) {
        chosenTitle = chosenTitle.substring(0, 50).trim();
      }

      chrome.tabs.sendMessage(targetTab.id, { action: "RENAME_NOTEBOOK", title: chosenTitle }, (res) => {
        renameActiveBtn.disabled = false;
        renameActiveBtn.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg> ✏️ Rename Active Notebook to Own Version`;

        if (res && res.success) {
          logFork(`✓ Successfully renamed to: "${chosenTitle}"`);
          alert(`Successfully renamed notebook to:\n"${chosenTitle}"\n\nSynchronizing updated links...`);
          chrome.runtime.sendMessage({ action: "TRIGGER_GRAB_LINKS" }, (grabRes) => {
            if (grabRes && grabRes.links) {
              renderGrabbedLinks(grabRes.links);
            }
          });
        } else {
          logFork(`Notice: ${res ? res.message || res.error : "Rename failed"}`);
          alert(`Rename status:\n${res ? res.message || res.error : "Could not find title element in editor"}`);
        }
      });
    });
  }

  // Handle Copy All Links Button
  if (copyAllLinksBtn) {
    copyAllLinksBtn.addEventListener('click', () => {
      chrome.storage.local.get(['userLinks', 'detectedUser'], (res) => {
        const links = res.userLinks || {};
        const u = res.detectedUser?.username || "jagannathbarman";
        const text = [
          `Kaggle Deliverable Submission Links (@${u}):`,
          `1. Assignment 1 (Main Citations OLS): ${links.a1_main || `https://www.kaggle.com/code/${u}/assignment-1-citations-analysis-regression`}`,
          `2. Assignment 1 (Ref Advertising): ${links.a1_ref || `https://www.kaggle.com/code/${u}/assignment-1-ref-linear-regression-advertising`}`,
          `3. Assignment 2 (Decision Trees & RF): ${links.a2_main || `https://www.kaggle.com/code/${u}/assignment-2-decision-tree-random-forest`}`,
          `4. Assignment 2/3 Ref (Bagging & Boosting): ${links.a2_3_ref || `https://www.kaggle.com/code/${u}/assign-2-3-ref-bagging-boosting-random-forest`}`,
          `5. Assignment 3 (Boosting & Voting): ${links.a3_main || `https://www.kaggle.com/code/${u}/assignment-3-boosting-voting-classifiers`}`,
        ].join('\n');

        navigator.clipboard.writeText(text).then(() => {
          copyAllLinksBtn.textContent = "Copied All 5 Links to Clipboard!";
          setTimeout(() => { copyAllLinksBtn.textContent = "Copy All 5 Submission Links"; }, 2000);
        });
      });
    });
  }

  if (forkAllBtn) {
    forkAllBtn.addEventListener('click', () => {
      forkAllBtn.disabled = true;
      forkAllBtn.textContent = "Processing & Publishing in Chrome...";
      logFork("Starting Copy & Edit and Public configuration for all 3 reference notebooks...");

      chrome.runtime.sendMessage({ action: "TRIGGER_FORK_ALL" }, (res) => {
        forkAllBtn.disabled = false;
        forkAllBtn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg> Copy, Edit & Make Public (All 3)`;

        if (res && res.success && res.results) {
          logFork("✓ All assignments processed successfully in browser!");
          Object.values(res.results).forEach(item => {
            if (item.publicUrl) {
              logFork(`✓ ${item.key}: ${item.publicUrl} (Public)`);
            }
          });
          alert("All 3 assignment notebooks have been Copied & Edited, configured to Public, and verified with clean submission URLs!");
        } else {
          logFork("Notice: " + (res ? res.error : "Failed"));
        }
      });
    });
  }

  if (makePublicBtn) {
    makePublicBtn.addEventListener('click', () => {
      makePublicBtn.disabled = true;
      makePublicBtn.textContent = "Configuring Public Sharing...";
      const targetTab = currentTabs.find(t => selectedTabId ? t.id === selectedTabId : t.active) || currentTabs[0];
      if (!targetTab) {
        alert("No active Kaggle tab found. Please open kaggle.com first.");
        makePublicBtn.disabled = false;
        makePublicBtn.textContent = "Make Active Notebook Public & Grab Link";
        return;
      }

      chrome.runtime.sendMessage({ action: "TRIGGER_MAKE_PUBLIC", params: { tabId: targetTab.id } }, (res) => {
        makePublicBtn.disabled = false;
        makePublicBtn.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="2" y1="12" x2="22" y2="12"></line><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path></svg> Make Active Notebook Public & Grab Link`;

        if (res && res.success && res.data) {
          const pubUrl = res.data.publicUrl || targetTab.url;
          logFork(`✓ Active notebook made Public: ${pubUrl}`);
          navigator.clipboard.writeText(pubUrl).then(() => {
            alert(`Notebook successfully configured to Public!\n\nSubmission Link copied to clipboard:\n${pubUrl}`);
          }).catch(() => {
            alert(`Notebook successfully configured to Public!\n\nSubmission Link:\n${pubUrl}`);
          });
        } else {
          alert("Notice: " + (res ? res.error || "Could not configure public sharing" : "Operation failed"));
        }
      });
    });
  }

  if (forkActiveBtn) {
    forkActiveBtn.addEventListener('click', () => {
      forkActiveBtn.disabled = true;
      forkActiveBtn.textContent = "Triggering Copy & Edit...";
      const targetTab = currentTabs.find(t => selectedTabId ? t.id === selectedTabId : t.active) || currentTabs[0];
      if (!targetTab) {
        alert("No active Kaggle tab found. Please open kaggle.com first.");
        forkActiveBtn.disabled = false;
        forkActiveBtn.textContent = "Copy & Edit Active Notebook";
        return;
      }

      chrome.tabs.sendMessage(targetTab.id, { action: "CLICK_COPY_EDIT" }, (res) => {
        forkActiveBtn.disabled = false;
        forkActiveBtn.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg> Copy & Edit Active Notebook`;
        if (res && res.success) {
          alert("Copy & Edit triggered on active notebook! Redirecting to editor...");
        } else {
          alert("Notice: " + (res ? res.message || res.error : "Could not trigger Copy & Edit"));
        }
      });
    });
  }

  // Copy Data URL
  copyDataUrlBtn.addEventListener('click', () => {
    if (!lastCapturedDataUrl) return;
    navigator.clipboard.writeText(lastCapturedDataUrl).then(() => {
      copyDataUrlBtn.textContent = "Copied!";
      setTimeout(() => { copyDataUrlBtn.textContent = "Copy Base64"; }, 1500);
    });
  });

  // Refresh button
  refreshBtn.addEventListener('click', updateStatus);

  // Poll status every 1.5 seconds while popup is open
  updateStatus();
  const interval = setInterval(updateStatus, 1500);
  window.addEventListener('unload', () => clearInterval(interval));
});
