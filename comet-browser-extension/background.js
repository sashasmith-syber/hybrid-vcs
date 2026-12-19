// Comet VCS service worker. The worker is the only extension-to-VCS network boundary.

import { isAllowedVcsEndpoint } from './security.js';

const DEFAULT_ENDPOINT = 'http://localhost:8081';
const REQUEST_TIMEOUT_MS = 10000;
const MAX_JSON_BYTES = 12 * 1024 * 1024;

async function getEndpoint() {
  const { vcsEndpoint = DEFAULT_ENDPOINT } = await chrome.storage.sync.get('vcsEndpoint');
  if (!isAllowedVcsEndpoint(vcsEndpoint)) throw new Error('VCS endpoint must be localhost:8081');
  return vcsEndpoint;
}

async function request(path, options = {}) {
  const endpoint = await getEndpoint();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(`${endpoint}${path}`, {
      ...options,
      signal: controller.signal,
      headers: { Accept: 'application/json', 'Content-Type': 'application/json', ...(options.headers || {}) }
    });
    if (!response.ok) throw new Error(`VCS returned HTTP ${response.status}`);
    return await response.json();
  } catch (error) {
    if (error.name === 'AbortError') throw new Error('VCS request timed out');
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

async function extract(tabId, action) {
  try {
    return await chrome.tabs.sendMessage(tabId, { action });
  } catch {
    await chrome.scripting.executeScript({ target: { tabId }, files: ['content.js'] });
    return await chrome.tabs.sendMessage(tabId, { action });
  }
}

async function activeTab() {
  const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  if (!tab?.id) throw new Error('No active tab');
  return tab;
}

async function save(kind, data) {
  const serialized = JSON.stringify(data);
  if (new TextEncoder().encode(serialized).byteLength > MAX_JSON_BYTES) {
    throw new Error('Capture exceeds the 12 MB safety limit');
  }
  const result = await request(`/api/save-${kind}`, { method: 'POST', body: serialized });
  return { success: true, commitHash: result.commit_hash, message: result.message };
}

async function notify(title, message) {
  await chrome.notifications.create({
    type: 'basic',
    iconUrl: chrome.runtime.getURL('icons/icon128.png'),
    title,
    message
  });
}

async function handleAction(message) {
  if (message.action === 'checkStatus') {
    const result = await request('/health');
    return { connected: result.status === 'healthy', status: result.status };
  }
  if (message.action === 'getHistory') {
    return { success: true, history: (await request('/api/history')).history || [] };
  }
  if (message.action === 'savePage' || message.action === 'saveSelection') {
    return await save(message.action === 'savePage' ? 'page' : 'selection', message.data);
  }
  if (message.action === 'capturePage' || message.action === 'captureSelection') {
    const tab = await activeTab();
    if (!/^https?:$/.test(new URL(tab.url || '').protocol)) throw new Error('Page is not capturable');
    const action = message.action === 'capturePage' ? 'getPageContent' : 'getSelectedContent';
    const data = await extract(tab.id, action);
    if (!data || data.error) throw new Error(data?.error || 'Nothing selected');
    const result = await save(action === 'getPageContent' ? 'page' : 'selection', data);
    await notify('Comet VCS', action === 'getPageContent' ? 'Page saved' : 'Selection saved');
    return result;
  }
  throw new Error('Unknown action');
}

chrome.runtime.onInstalled.addListener(async () => {
  await chrome.storage.sync.set({ vcsEndpoint: DEFAULT_ENDPOINT });
  for (const item of [
    { id: 'save-page', title: 'Save Page to VCS', contexts: ['page'] },
    { id: 'save-selection', title: 'Save Selection to VCS', contexts: ['selection'] },
    { id: 'save-link', title: 'Save Link to VCS', contexts: ['link'] }
  ]) {
    try { await chrome.contextMenus.create(item); } catch { /* already exists on update */ }
  }
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  (async () => {
    try {
      if (sender.id !== chrome.runtime.id || sender.tab) throw new Error('Unauthorized message source');
      sendResponse(await handleAction(message));
    } catch (error) {
      sendResponse({ error: error.message });
    }
  })();
  return true;
});

chrome.commands.onCommand.addListener(async (command) => {
  try {
    const tab = await activeTab();
    const data = await extract(tab.id, command === 'save-page' ? 'getPageContent' : 'getSelectedContent');
    if (!data || data.error) throw new Error(data?.error || 'Nothing selected');
    await save(command === 'save-page' ? 'page' : 'selection', data);
    await notify('Comet VCS', command === 'save-page' ? 'Page saved' : 'Selection saved');
  } catch (error) {
    console.error('Shortcut capture failed:', error);
  }
});

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  try {
    if (!tab?.id || !/^https?:$/.test(new URL(tab.url || '').protocol)) throw new Error('Page is not capturable');
    if (info.menuItemId === 'save-link') {
      await save('link', { url: info.linkUrl, pageUrl: info.pageUrl, title: tab.title, text: info.selectionText || info.linkUrl, timestamp: new Date().toISOString() });
    } else {
      const action = info.menuItemId === 'save-page' ? 'getPageContent' : 'getSelectedContent';
      const data = await extract(tab.id, action);
      if (!data || data.error) throw new Error(data?.error || 'Nothing selected');
      await save(action === 'getPageContent' ? 'page' : 'selection', data);
    }
    await notify('Comet VCS', 'Capture saved to Hybrid VCS');
  } catch (error) {
    console.error('Context capture failed:', error);
    await notify('Comet VCS', error.message);
  }
});
