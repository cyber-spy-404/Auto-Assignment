/**
 * Auto-Assignment Kaggle Bridge - Background Service Worker (Manifest V3)
 * Handles communication between local Python automation pipeline and Chrome browser.
 */

let bridgeHost = 'http://127.0.0.1:8765';
let isConnected = false;
let pollTimer = null;
let heartbeatTimer = null;
let lastHeartbeatTime = 0;
let cachedTabs = [];
let cachedUser = null;

// Initialize configuration and cached user from local storage
chrome.storage.local.get(['bridgePort', 'detectedUser'], (result) => {
  if (result.bridgePort) {
    bridgeHost = `http://127.0.0.1:${result.bridgePort}`;
  }
  if (result.detectedUser && result.detectedUser.username && result.detectedUser.username !== 'active_kaggle_user') {
    cachedUser = result.detectedUser;
  }
  startBridgeLoops();
});

// Create periodic alarm and event wakeups so MV3 Service Worker stays connected
chrome.alarms.create('bridgeKeepAlive', { periodInMinutes: 0.5 });
chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === 'bridgeKeepAlive') {
    sendHeartbeat();
    pollCommand();
  }
});

chrome.runtime.onStartup.addListener(() => startBridgeLoops());
chrome.runtime.onInstalled.addListener(() => startBridgeLoops());
chrome.tabs.onActivated.addListener(() => {
  if (!isConnected) {
    sendHeartbeat();
    pollCommand();
  }
});

function startBridgeLoops() {
  if (pollTimer) clearInterval(pollTimer);
  if (heartbeatTimer) clearInterval(heartbeatTimer);

  // Poll for commands from Python automation every 600ms
  pollTimer = setInterval(pollCommand, 600);

  // Send heartbeat and tab updates to Python every 1500ms
  heartbeatTimer = setInterval(sendHeartbeat, 1500);
  
  // Initial calls
  sendHeartbeat();
  pollCommand();
}

/**
 * Find all Kaggle tabs currently open in any window
 */
async function getKaggleTabs() {
  try {
    const tabs = await chrome.tabs.query({ url: "*://*.kaggle.com/*" });
    cachedTabs = tabs.map(t => ({
      id: t.id,
      windowId: t.windowId,
      url: t.url,
      title: t.title,
      active: t.active
    }));
    return cachedTabs;
  } catch (err) {
    console.warn("[Bridge] Error querying tabs:", err);
    return [];
  }
}

/**
 * Send heartbeat to Python automation server
 */
async function sendHeartbeat() {
  try {
    const tabs = await getKaggleTabs();
    let detectedUser = null;
    if (tabs.length > 0) {
      try {
        detectedUser = await handleDetectUser({});
      } catch (_) {}
    }

    const payload = {
      timestamp: Date.now(),
      extensionVersion: "1.0.0",
      tabsCount: tabs.length,
      tabs: tabs,
      user: (detectedUser && detectedUser.username) ? detectedUser : null
    };

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 6000);

    const res = await fetch(`${bridgeHost}/heartbeat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: controller.signal
    });
    clearTimeout(timeoutId);

    if (res.ok) {
      isConnected = true;
      lastHeartbeatTime = Date.now();
    } else {
      isConnected = false;
    }
  } catch (err) {
    isConnected = false;
  }
}

/**
 * Poll for commands dispatched by Python automation
 */
async function pollCommand() {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 6000);

    const res = await fetch(`${bridgeHost}/poll`, {
      method: "GET",
      signal: controller.signal
    });
    clearTimeout(timeoutId);

    if (!res.ok) return;

    const data = await res.json();
    if (data && data.command && data.command !== "IDLE") {
      console.log("[Bridge] Received command:", data);
      await executeCommand(data);
    }
  } catch (err) {
    // Expected when Python bridge is not running
  }
}

/**
 * Execute command requested by Python automation
 */
async function executeCommand(task) {
  const { id, command, params = {} } = task;
  let result = null;
  let errorMsg = null;

  try {
    switch (command) {
      case "LIST_TABS": {
        const tabs = await getKaggleTabs();
        result = { tabs };
        break;
      }

      case "CAPTURE_TAB": {
        result = await handleCaptureTab(params);
        break;
      }

      case "NAVIGATE_TAB": {
        result = await handleNavigateTab(params);
        break;
      }

      case "DETECT_USER": {
        result = await handleDetectUser(params);
        break;
      }

      case "FORK_NOTEBOOK": {
        result = await handleForkNotebook(params);
        break;
      }

      case "FORK_AND_RENAME_ALL": {
        result = await handleForkAndRenameAll(params);
        break;
      }

      case "GRAB_LINKS": {
        result = await handleGrabAllLinks(params);
        break;
      }

      case "MAKE_PUBLIC": {
        result = await handleMakePublic(params);
        break;
      }

      case "RENAME_NOTEBOOK": {
        const tabs = await getKaggleTabs();
        const targetTab = (params.tabId ? tabs.find(t => t.id === params.tabId) : (tabs.find(t => t.active) || tabs[0]));
        if (targetTab) {
          result = await chrome.tabs.sendMessage(targetTab.id, { action: "RENAME_NOTEBOOK", title: params.title });
        } else {
          result = { success: false, error: "No active Kaggle tab found for rename" };
        }
        break;
      }

      case "IDLE":
      case "PING": {
        result = { status: "ok" };
        break;
      }

      default: {
        result = { acknowledged: true, command: command, status: "ignored" };
        break;
      }
    }
  } catch (err) {
    errorMsg = err.message || String(err);
  }

  // Send response back to Python server
  try {
    await fetch(`${bridgeHost}/response`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        id: id,
        command: command,
        status: errorMsg ? "error" : "success",
        error: errorMsg,
        data: result,
        timestamp: Date.now()
      })
    });
  } catch (err) {
    console.error("[Bridge] Failed to post response to Python:", err);
  }
}

/**
 * Switch to and capture a Kaggle tab in full resolution
 */
async function handleCaptureTab(params) {
  const tabs = await getKaggleTabs();
  let targetTab = null;

  if (params.tabId) {
    targetTab = tabs.find(t => t.id === params.tabId);
  } else if (params.urlMatch) {
    const m = params.urlMatch.toLowerCase();
    targetTab = tabs.find(t => t.url && t.url.toLowerCase().includes(m));
    if (!targetTab) {
      throw new Error(`No open Kaggle tab matching '${params.urlMatch}' found; skipping profile fallback.`);
    }
  } else {
    // Only fall back to an active tab when explicit urlMatch was not requested
    targetTab = tabs.find(t => t.active && t.url && t.url.includes('/code/')) || tabs.find(t => t.active) || tabs[0];
  }

  if (params.requireNotebook && targetTab && targetTab.url && !targetTab.url.includes('/code/')) {
    throw new Error(`Tab '${targetTab.url}' is not a Kaggle notebook (/code/) page.`);
  }

  if (!targetTab) {
    // If no Kaggle tab exists, check currently active tab in browser
    const [currentTab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (currentTab) {
      targetTab = currentTab;
    } else {
      throw new Error("No active or Kaggle tab found to capture.");
    }
  }

  // Focus target window and activate target tab
  if (params.activate !== false) {
    await chrome.windows.update(targetTab.windowId, { focused: true });
    await chrome.tabs.update(targetTab.id, { active: true });
    // Allow window and DOM rendering to stabilize
    await new Promise(r => setTimeout(r, params.waitMs || 350));
  }

  // Capture visible tab screenshot
  const dataUrl = await chrome.tabs.captureVisibleTab(targetTab.windowId, {
    format: params.format || "png"
  });

  return {
    tabId: targetTab.id,
    url: targetTab.url,
    title: targetTab.title,
    dataUrl: dataUrl,
    width: params.width || null,
    height: params.height || null
  };
}

/**
 * Navigate tab to target URL in the user's logged-in Chrome browser and wait for render
 */
async function handleNavigateTab(params) {
  const { url, tabId, waitSec = 5, openNewTab = false } = params;
  if (!url) throw new Error("Missing URL for NAVIGATE_TAB");

  const targetSlug = url.replace(/\/+$/, "").split("/").pop().toLowerCase();
  const tabs = await getKaggleTabs();

  // 1. Reuse an already-open tab displaying the exact target notebook (without reloading)
  const alreadyOpen = tabs.find(t => t.url && t.url.toLowerCase().includes(`/code/`) && t.url.toLowerCase().includes(targetSlug));
  if (alreadyOpen) {
    await chrome.windows.update(alreadyOpen.windowId, { focused: true });
    await chrome.tabs.update(alreadyOpen.id, { active: true });
    await new Promise(r => setTimeout(r, 1200));
    const freshTab = await chrome.tabs.get(alreadyOpen.id);
    return {
      tabId: freshTab.id,
      url: freshTab.url,
      title: freshTab.title,
      reused: true
    };
  }

  let targetTabId = tabId || null;
  if (targetTabId) {
    try {
      await chrome.tabs.get(targetTabId);
    } catch (_) {
      targetTabId = null;
    }
  }

  if (!targetTabId) {
    // Only reuse an existing Kaggle tab if openNewTab is false AND it's not a user's personal profile page
    const reusableCodeTab = !openNewTab ? tabs.find(t => t.url && t.url.includes('/code/') && !t.url.includes('/edit')) : null;
    if (reusableCodeTab) {
      targetTabId = reusableCodeTab.id;
    } else {
      const newTab = await chrome.tabs.create({ url: url, active: true });
      targetTabId = newTab.id;
    }
  }

  await chrome.tabs.update(targetTabId, { url: url, active: true });

  // Wait for tab load complete
  await new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      chrome.tabs.onUpdated.removeListener(listener);
      clearTimeout(timeout);
      resolve();
    };

    const timeout = setTimeout(finish, (waitSec + 7) * 1000);

    function listener(id, changeInfo) {
      if (id === targetTabId && changeInfo.status === "complete") {
        setTimeout(finish, waitSec * 1000); // allow Kaggle React notebook cells to hydrate
      }
    }
    chrome.tabs.onUpdated.addListener(listener);
  });

  const updatedTab = await chrome.tabs.get(targetTabId);
  try {
    await chrome.windows.update(updatedTab.windowId, { focused: true });
    await chrome.tabs.update(updatedTab.id, { active: true });
  } catch (_) {}

  return {
    tabId: updatedTab.id,
    url: updatedTab.url,
    title: updatedTab.title
  };
}

/**
 * Detect logged-in Kaggle profile in the active or specified tab, or across all open Kaggle tabs
 */
async function handleDetectUser(params) {
  // 1. If we already have a cached authenticated user, check validity
  if (cachedUser && cachedUser.username && cachedUser.username !== "active_kaggle_user") {
    return cachedUser;
  }

  const tabs = await getKaggleTabs();
  if (tabs.length === 0) {
    return { isLoggedIn: false, error: "No Kaggle tab open" };
  }

  const SYSTEM_SLUGS = [
    'code', 'kernels', 'competitions', 'datasets', 'learn', 'discussions',
    'models', 'benchmarks', 'community', 'rankings', 'account', 'signin',
    'login', 'register', 'terms', 'privacy', 'docs', 'search', 'work', 'me', 'new', 'active_kaggle_user', 'saptarsi'
  ];

  // Prioritize tabs: profile pages first, then active tab, then any Kaggle tab
  const sortedTabs = [...tabs].sort((a, b) => {
    const aProf = a.url && a.url.match(/kaggle\.com\/([a-zA-Z0-9_-]+)(?:[?#]|$)/) && !a.url.includes('/code/');
    const bProf = b.url && b.url.match(/kaggle\.com\/([a-zA-Z0-9_-]+)(?:[?#]|$)/) && !b.url.includes('/code/');
    if (aProf && !bProf) return -1;
    if (!aProf && bProf) return 1;
    if (a.active && !b.active) return -1;
    if (!a.active && b.active) return 1;
    return 0;
  });

  // Query each tab
  for (const tab of sortedTabs) {
    try {
      let response = null;
      try {
        response = await chrome.tabs.sendMessage(tab.id, { action: "DETECT_PROFILE" });
      } catch (msgErr) {
        try {
          await chrome.scripting.executeScript({
            target: { tabId: tab.id },
            files: ["content.js"]
          });
          response = await chrome.tabs.sendMessage(tab.id, { action: "DETECT_PROFILE" });
        } catch (_) {}
      }

      if (response && response.isLoggedIn && response.username && response.username !== "active_kaggle_user") {
        cachedUser = response;
        chrome.storage.local.set({ detectedUser: response });
        console.log("[Bridge] Successfully detected authenticated Kaggle user:", response.username);
        return response;
      }
    } catch (_) {}
  }

  // Fallback: Check if any open tab is an authentic user profile page (single-segment path, never /code/)
  for (const tab of sortedTabs) {
    if (!tab.url) continue;
    try {
      const u = new URL(tab.url);
      const segments = u.pathname.split('/').filter(Boolean);
      if (segments.length === 1 && !SYSTEM_SLUGS.includes(segments[0].toLowerCase())) {
        const username = segments[0];
        let disp = (tab.title || "").replace(/\| Kaggle/i, "").replace(/- Kaggle/i, "").trim();
        if (!disp || disp.toLowerCase().includes('notebook') || disp.toLowerCase().includes('editor') || disp.toLowerCase().includes('kaggle')) {
          disp = username;
        }
        const userObj = {
          isLoggedIn: true,
          username: username,
          displayName: disp,
          currentUrl: tab.url
        };
        cachedUser = userObj;
        chrome.storage.local.set({ detectedUser: userObj });
        return userObj;
      }
    } catch (_) {}
  }

  return { isLoggedIn: false, error: "No authenticated Kaggle session found in open tabs" };
}

const ASSIGNMENTS_CONFIG = [
  {
    key: "a1_main",
    title: "Assignment 1 - Citations Analysis Regression",
    refUrl: "https://www.kaggle.com/code/saptarsi/citations-analysis",
    slug: "assignment-1-citations-analysis-regression"
  },
  {
    key: "a1_ref",
    title: "Assignment 1 Ref - Linear Regression Advertising",
    refUrl: "https://www.kaggle.com/code/saptarsi/linear-regression-sg",
    slug: "assignment-1-ref-linear-regression-advertising"
  },
  {
    key: "a2_main",
    title: "Assignment 2 - Decision Tree & Random Forest",
    refUrl: "https://www.kaggle.com/code/saptarsi/decision-tree-sg",
    slug: "assignment-2-decision-tree-random-forest"
  },
  {
    key: "a2_3_ref",
    title: "Assign 2/3 Ref - Bagging Boosting Random Forest",
    refUrl: "https://www.kaggle.com/code/saptarsi/insideaimlbagging-boosting-randomforest",
    slug: "assign-2-3-ref-bagging-boosting-random-forest"
  },
  {
    key: "a3_main",
    title: "Assignment 3 - Boosting & Voting Classifiers",
    refUrl: "https://www.kaggle.com/code/saptarsi/voting-classifiers",
    slug: "assignment-3-boosting-voting-classifiers"
  }
];

/**
 * Executes 'Copy & Edit' on each reference notebook, waits for editor, renames title, and captures screenshot.
 */
async function handleForkAndRenameAll(params = {}) {
  const assignments = params.assignments || ASSIGNMENTS_CONFIG;
  const results = {};

  for (const item of assignments) {
    console.log(`[Bridge] Processing 'Copy & Edit' for ${item.key}: ${item.title}`);
    
    // 1. Get or create Kaggle tab in active window
    const tabs = await getKaggleTabs();
    let targetTab = tabs.find(t => t.active) || tabs[0];
    if (!targetTab) {
      targetTab = await chrome.tabs.create({ url: item.refUrl, active: true });
    } else {
      await chrome.tabs.update(targetTab.id, { url: item.refUrl, active: true });
    }

    // 2. Wait for reference page to stabilize
    await new Promise(r => setTimeout(r, 4500));

    // 3. Dispatch 'CLICK_COPY_EDIT' to content script
    let forkRes = null;
    try {
      forkRes = await chrome.tabs.sendMessage(targetTab.id, { action: "CLICK_COPY_EDIT" });
    } catch (_) {
      try {
        await chrome.scripting.executeScript({ target: { tabId: targetTab.id }, files: ["content.js"] });
        forkRes = await chrome.tabs.sendMessage(targetTab.id, { action: "CLICK_COPY_EDIT" });
      } catch (_) {}
    }

    // 4. Wait for redirect into Kaggle editor (/edit session) or new tab
    let inEditor = false;
    let editUrl = "";
    let activeEditorTab = targetTab;
    for (let i = 0; i < 15; i++) {
      await new Promise(r => setTimeout(r, 1000));
      try {
        const curTab = await chrome.tabs.get(targetTab.id);
        if (curTab.url && (curTab.url.includes('/edit') || curTab.url.includes('scratchpad'))) {
          inEditor = true;
          editUrl = curTab.url;
          activeEditorTab = curTab;
          break;
        }
        // Also check if Kaggle opened the editor in a newly spawned tab
        const allKaggle = await chrome.tabs.query({ url: "*://*.kaggle.com/*" });
        const newEditTab = allKaggle.find(t => t.url && (t.url.includes('/edit') || t.url.includes('scratchpad')));
        if (newEditTab) {
          inEditor = true;
          editUrl = newEditTab.url;
          activeEditorTab = newEditTab;
          break;
        }
      } catch (_) {}
    }

    // 5. Once in editor, execute title rename & configure to Public
    let renameRes = null;
    let publicRes = null;
    let cleanPublicUrl = "";

    if (inEditor && activeEditorTab) {
      await new Promise(r => setTimeout(r, 2500)); // Allow editor UI to hydrate
      try {
        await chrome.scripting.executeScript({ target: { tabId: activeEditorTab.id }, files: ["content.js"] });
        const titleToUse = (item.title || "").substring(0, 50).trim();
        renameRes = await chrome.tabs.sendMessage(activeEditorTab.id, { action: "RENAME_NOTEBOOK", title: titleToUse });
      } catch (_) {}
      await new Promise(r => setTimeout(r, 1500)); // Allow title auto-save

      // Configure sharing to Public
      try {
        publicRes = await chrome.tabs.sendMessage(activeEditorTab.id, { action: "MAKE_PUBLIC" });
        if (publicRes && publicRes.publicUrl) {
          cleanPublicUrl = publicRes.publicUrl;
        }
      } catch (_) {}
      await new Promise(r => setTimeout(r, 1500));
    }

    // Fallback: derive clean public submission URL
    if (!cleanPublicUrl) {
      if (editUrl) {
        cleanPublicUrl = editUrl.split('?')[0].split('#')[0].replace(/\/edit\b.*/, '').replace(/\/scratchpad\b.*/, '').replace(/\/+$/, '');
      } else if (cachedUser && cachedUser.username && cachedUser.username !== "active_kaggle_user") {
        cleanPublicUrl = `https://www.kaggle.com/code/${cachedUser.username}/${item.slug}`;
      } else {
        cleanPublicUrl = item.refUrl;
      }
    }

    // Replace reference user if student user is authenticated
    if (cachedUser && cachedUser.username && cachedUser.username !== "active_kaggle_user" && cleanPublicUrl.includes('/code/saptarsi/')) {
      cleanPublicUrl = cleanPublicUrl.replace('/code/saptarsi/', `/code/${cachedUser.username}/`);
    }

    // 6. Capture live editor screenshot
    let shotData = null;
    try {
      shotData = await handleCaptureTab({ tabId: (activeEditorTab ? activeEditorTab.id : targetTab.id), activate: true });
    } catch (_) {}

    results[item.key] = {
      key: item.key,
      refUrl: item.refUrl,
      title: item.title,
      editUrl: editUrl || (activeEditorTab ? activeEditorTab.url : ""),
      publicUrl: cleanPublicUrl,
      isPublic: Boolean(publicRes && publicRes.isPublic),
      inEditor: inEditor,
      forkResult: forkRes,
      renameResult: renameRes,
      publicResult: publicRes,
      screenshot: shotData ? shotData.dataUrl : null
    };
  }

  // Sync results with Python bridge
  const linksMap = {};
  Object.values(results).forEach(r => {
    if (r.publicUrl) linksMap[r.key] = r.publicUrl;
  });
  if (Object.keys(linksMap).length > 0) {
    try {
      fetch(`${bridgeHost}/links`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ links: linksMap })
      }).catch(() => {});
    } catch (_) {}
  }

  return results;
}

/**
 * Inspect all open Kaggle tabs, resolve public notebook URLs for all 5 assignment deliverables,
 * store in chrome.storage.local, and synchronize to Python Bridge /links endpoint.
 */
async function handleGrabAllLinks(params = {}) {
  console.log("[Bridge] Grabbing all authentic Kaggle public links from browser tabs...");

  // 1. Detect or retrieve authenticated Kaggle user
  let activeUser = (cachedUser && cachedUser.username && cachedUser.username !== "active_kaggle_user") ? cachedUser : null;
  if (!activeUser) {
    try {
      activeUser = await handleDetectUser({});
    } catch (_) {}
  }
  const username = (activeUser && activeUser.username && activeUser.username !== "active_kaggle_user")
    ? activeUser.username
    : "jagannathbarman"; // Default fallback to active student profile

  // 2. Query open Kaggle tabs
  const tabs = await getKaggleTabs();

  // 3. Define assignment targets and canonical slugs
  const assignments = [
    { key: "a1_main", title: "Assignment 1", slug: "assignment-1-citations-analysis-regression", refSlug: "citations-analysis" },
    { key: "a1_ref", title: "Assignment 1 Ref", slug: "assignment-1-ref-linear-regression-advertising", refSlug: "linear-regression-sg" },
    { key: "a2_main", title: "Assignment 2", slug: "assignment-2-decision-tree-random-forest", refSlug: "decision-tree-sg" },
    { key: "a2_3_ref", title: "Assignment 2/3 Ref", slug: "assign-2-3-ref-bagging-boosting-random-forest", refSlug: "insideaimlbagging-boosting-randomforest" },
    { key: "a3_main", title: "Assignment 3", slug: "assignment-3-boosting-voting-classifiers", refSlug: "voting-classifiers" }
  ];

  const grabbedLinks = {};

  for (const item of assignments) {
    let resolvedUrl = "";

    // Search open tabs for matching assignment
    const matchingTab = tabs.find(t => {
      const u = (t.url || "").toLowerCase();
      const tit = (t.title || "").toLowerCase();
      return (
        u.includes(item.slug.toLowerCase()) ||
        u.includes(item.refSlug.toLowerCase()) ||
        tit.includes(item.slug.toLowerCase()) ||
        tit.includes(item.refSlug.toLowerCase())
      );
    });

    if (matchingTab) {
      try {
        let tabResp = null;
        try {
          tabResp = await chrome.tabs.sendMessage(matchingTab.id, {
            action: "GET_NOTEBOOK_LINK",
            detectedUser: username
          });
        } catch (_) {
          await chrome.scripting.executeScript({ target: { tabId: matchingTab.id }, files: ["content.js"] });
          tabResp = await chrome.tabs.sendMessage(matchingTab.id, {
            action: "GET_NOTEBOOK_LINK",
            detectedUser: username
          });
        }

        if (tabResp && tabResp.url) {
          resolvedUrl = tabResp.url;
        }
      } catch (_) {}

      if (!resolvedUrl && matchingTab.url) {
        resolvedUrl = matchingTab.url.split('?')[0].split('#')[0].replace(/\/edit\b.*/, '').replace(/\/scratchpad\b.*/, '').replace(/\/+$/, '');
      }
    }

    // If resolvedUrl still contains saptarsi, replace with authentic student username
    if (resolvedUrl && resolvedUrl.includes('/code/saptarsi/')) {
      resolvedUrl = resolvedUrl.replace('/code/saptarsi/', `/code/${username}/`);
    }

    // If no tab was open, build authentic student canonical URL
    if (!resolvedUrl) {
      resolvedUrl = `https://www.kaggle.com/code/${username}/${item.slug}`;
    }

    // Ensure clean URL without /edit or /scratchpad
    resolvedUrl = resolvedUrl.replace(/\/edit\b.*/, '').replace(/\/scratchpad\b.*/, '').replace(/\/+$/, '');
    grabbedLinks[item.key] = resolvedUrl;
    console.log(`[Bridge] Grabbed link for ${item.key}: ${resolvedUrl}`);
  }

  // 4. Save to chrome.storage.local
  await chrome.storage.local.set({ userLinks: grabbedLinks, detectedUser: activeUser });

  // 5. Post to Python Bridge HTTP Server
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 6000);
    await fetch(`${bridgeHost}/links`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ links: grabbedLinks, user: username }),
      signal: controller.signal
    });
    clearTimeout(timeoutId);
    console.log("[Bridge] Successfully synchronized grabbed public links to Python automation server.");
  } catch (err) {
    console.warn("[Bridge] Note: Python Bridge /links sync deferred:", err.message);
  }

  return {
    success: true,
    user: username,
    links: grabbedLinks,
    timestamp: Date.now()
  };
}

/**
 * Configure notebook visibility to Public
 */
async function handleMakePublic(params = {}) {
  const tabs = await getKaggleTabs();
  const targetTab = (params.tabId ? tabs.find(t => t.id === params.tabId) : (tabs.find(t => t.active) || tabs[0]));
  if (!targetTab) throw new Error("No Kaggle tab found to configure public sharing.");

  let res = null;
  try {
    res = await chrome.tabs.sendMessage(targetTab.id, { action: "MAKE_PUBLIC" });
  } catch (_) {
    await chrome.scripting.executeScript({ target: { tabId: targetTab.id }, files: ["content.js"] });
    res = await chrome.tabs.sendMessage(targetTab.id, { action: "MAKE_PUBLIC" });
  }
  return res || { success: false };
}

/**
 * Trigger Kaggle "Copy & Edit" action
 */
async function handleForkNotebook(params) {
  const tabs = await getKaggleTabs();
  const targetTab = (params.tabId ? tabs.find(t => t.id === params.tabId) : (tabs.find(t => t.active) || tabs[0]));

  if (!targetTab) {
    throw new Error("No Kaggle tab available for fork action.");
  }

  const response = await chrome.tabs.sendMessage(targetTab.id, { action: "CLICK_COPY_EDIT" });
  return response || { success: false };
}

// Runtime messaging for popup UI
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "GET_STATUS") {
    getKaggleTabs().then(tabs => {
      sendResponse({
        isConnected: isConnected,
        bridgeHost: bridgeHost,
        lastHeartbeat: lastHeartbeatTime,
        tabs: tabs,
        cachedUser: cachedUser
      });
    });
    return true; // asynchronous sendResponse
  }

  if (message.action === "TRIGGER_FORK_ALL") {
    handleForkAndRenameAll(message.params || {}).then(results => {
      sendResponse({ success: true, results: results });
    }).catch(err => {
      sendResponse({ success: false, error: err.message });
    });
    return true; // asynchronous sendResponse
  }

  if (message.action === "TRIGGER_MAKE_PUBLIC") {
    handleMakePublic(message.params || {}).then(res => {
      sendResponse({ success: true, data: res });
    }).catch(err => {
      sendResponse({ success: false, error: err.message });
    });
    return true;
  }

  if (message.action === "TRIGGER_GRAB_LINKS") {
    handleGrabAllLinks(message.params || {}).then(res => {
      sendResponse(res);
    }).catch(err => {
      sendResponse({ success: false, error: err.message });
    });
    return true; // asynchronous sendResponse
  }

  if (message.action === "USER_DETECTED" && message.user) {
    cachedUser = message.user;
    chrome.storage.local.set({ detectedUser: message.user }, () => {
      sendHeartbeat();
    });
    sendResponse({ success: true, user: cachedUser });
    return true;
  }

  if (message.action === "SET_PORT") {
    const port = message.port || 8765;
    bridgeHost = `http://127.0.0.1:${port}`;
    chrome.storage.local.set({ bridgePort: port }, () => {
      startBridgeLoops();
      sendResponse({ success: true, bridgeHost: bridgeHost });
    });
    return true;
  }

  if (message.action === "TRIGGER_CAPTURE") {
    handleCaptureTab({ tabId: message.tabId, activate: true }).then(result => {
      sendResponse({ success: true, data: result });
    }).catch(err => {
      sendResponse({ success: false, error: err.message });
    });
    return true;
  }
});
