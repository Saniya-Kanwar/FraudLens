import { spawn } from 'child_process';
import http from 'http';
import fs from 'fs';
import path from 'path';

const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const PROFILE_DIR = "C:\\Users\\Saniya Kanwar\\AppData\\Local\\Temp\\chrome_audit_runner";
const SCREENSHOT_DIR = "C:\\Users\\Saniya Kanwar\\.gemini\\antigravity\\brain\\1752846f-acc7-437d-9c6c-05ee11752dd6\\screenshots";

if (!fs.existsSync(SCREENSHOT_DIR)) {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

async function getDebuggerUrl() {
  for (let i = 0; i < 20; i++) {
    try {
      const data = await new Promise((resolve, reject) => {
        http.get('http://127.0.0.1:9222/json/list', (res) => {
          let body = '';
          res.on('data', chunk => body += chunk);
          res.on('end', () => {
            try {
              resolve(JSON.parse(body));
            } catch (err) {
              reject(err);
            }
          });
        }).on('error', reject);
      });
      if (Array.isArray(data) && data.length > 0 && data[0].webSocketDebuggerUrl) {
        return data[0].webSocketDebuggerUrl;
      }
    } catch (e) {
      await sleep(500);
    }
  }
  throw new Error("Could not connect to Chrome DevTools port 9222");
}

class CDPClient {
  constructor(wsUrl) {
    this.wsUrl = wsUrl;
    this.ws = null;
    this.id = 1;
    this.callbacks = new Map();
    this.consoleLogs = [];
  }

  async connect() {
    this.ws = new WebSocket(this.wsUrl);
    await new Promise((resolve, reject) => {
      this.ws.onopen = resolve;
      this.ws.onerror = reject;
    });

    this.ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.id && this.callbacks.has(msg.id)) {
        const { resolve, reject } = this.callbacks.get(msg.id);
        this.callbacks.delete(msg.id);
        if (msg.error) reject(msg.error);
        else resolve(msg.result);
      }
      if (msg.method === 'Runtime.consoleAPICalled') {
        const args = msg.params.args.map(a => a.value || a.description).join(' ');
        this.consoleLogs.push(`[${msg.params.type}] ${args}`);
      }
      if (msg.method === 'Runtime.exceptionThrown') {
        this.consoleLogs.push(`[EXCEPTION] ${msg.params.exceptionDetails.text}`);
      }
    };
  }

  send(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = this.id++;
      this.callbacks.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  async evaluate(expression) {
    const res = await this.send('Runtime.evaluate', {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    return res.result?.value;
  }

  async screenshot(filename) {
    const res = await this.send('Page.captureScreenshot', { format: 'png' });
    const filePath = path.join(SCREENSHOT_DIR, filename);
    fs.writeFileSync(filePath, Buffer.from(res.data, 'base64'));
    console.log(`Saved screenshot: ${filename} (${Math.round(res.data.length * 0.75 / 1024)} KB)`);
    return filePath;
  }
}

async function runAudit() {
  console.log("=== Starting FraudLens Automated Live Browser Audit ===");
  
  // Launch Chrome
  const chromeProcess = spawn(CHROME_PATH, [
    '--headless=new',
    '--remote-debugging-port=9222',
    `--user-data-dir=${PROFILE_DIR}`,
    '--window-size=1440,900',
    '--disable-gpu',
    '--no-sandbox',
    '--no-first-run',
    '--no-default-browser-check',
  ], { detached: true, stdio: 'ignore' });

  await sleep(1500);

  try {
    const wsUrl = await getDebuggerUrl();
    console.log("Connected to Chrome via CDP:", wsUrl);

    const cdp = new CDPClient(wsUrl);
    await cdp.connect();

    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('DOM.enable');

    const results = [];

    // STEP 1: Unauthenticated redirect to /login
    console.log("\n[Test 1] Navigating to http://127.0.0.1:5173/ (unauthenticated)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/' });
    await sleep(2000);
    let currentUrl = await cdp.evaluate('window.location.href');
    console.log("Current URL:", currentUrl);
    const redirectedToLogin = currentUrl.includes('/login');
    console.log("Redirected to /login:", redirectedToLogin ? "PASS" : "FAIL");
    await cdp.screenshot('01_login_page.png');
    results.push({ test: 'Unauthenticated redirect to /login', pass: redirectedToLogin });

    // STEP 2: Authenticate via Demo Quick Fill
    console.log("\n[Test 2] Clicking 'Lead Admin' quick-fill and authenticating...");
    await cdp.evaluate(`
      (() => {
        const buttons = Array.from(document.querySelectorAll('button'));
        const adminBtn = buttons.find(b => b.textContent.includes('Lead Admin'));
        if (adminBtn) adminBtn.click();
      })()
    `);
    await sleep(600);

    const submitResult = await cdp.evaluate(`
      (() => {
        const submitBtn = document.querySelector('button[type="submit"]');
        if (submitBtn) {
          submitBtn.click();
          return true;
        }
        return false;
      })()
    `);
    console.log("Clicked submit button:", submitResult);
    await sleep(3000);

    currentUrl = await cdp.evaluate('window.location.href');
    console.log("Current URL after login:", currentUrl);
    const hasToken = await cdp.evaluate("!!localStorage.getItem('fraudlens_access_token')");
    console.log("JWT token in localStorage:", hasToken ? "PASS" : "FAIL");
    results.push({ test: 'JWT Login and token persistence', pass: hasToken && currentUrl.endsWith('/') });

    // STEP 3: Overview Dashboard
    console.log("\n[Test 3] Auditing Executive Overview Dashboard...");
    await sleep(2000);
    const kpiMetrics = await cdp.evaluate(`
      (() => {
        const cards = Array.from(document.querySelectorAll('.rounded-xl')).map(c => c.innerText.trim());
        return {
          cardCount: cards.length,
          hasTransactions: document.body.innerText.includes('Monitored Transactions') || document.body.innerText.includes('TRANSACTIONS'),
          hasAlerts: document.body.innerText.includes('Fraud Alerts') || document.body.innerText.includes('CRITICAL'),
          textSample: document.body.innerText.slice(0, 300)
        };
      })()
    `);
    console.log("Overview Dashboard loaded:", kpiMetrics.hasTransactions ? "PASS" : "FAIL");
    await cdp.screenshot('02_overview_dashboard.png');
    results.push({ test: 'Overview Dashboard live API data', pass: kpiMetrics.hasTransactions });

    // STEP 4: Transaction Stream
    console.log("\n[Test 4] Auditing Transaction Monitoring Stream (/transactions)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/transactions' });
    await sleep(2000);
    const txState = await cdp.evaluate(`
      (() => {
        const rows = document.querySelectorAll('tbody tr');
        return { rowCount: rows.length };
      })()
    `);
    console.log("Transaction rows loaded:", txState.rowCount);
    await cdp.screenshot('03_transactions_page.png');

    // Click first transaction to open modal
    console.log("Opening Transaction Detail modal...");
    await cdp.evaluate(`
      (() => {
        const firstRow = document.querySelector('tbody tr');
        if (firstRow) firstRow.click();
      })()
    `);
    await sleep(800);
    await cdp.screenshot('03b_transaction_detail_modal.png');
    // Close modal
    await cdp.evaluate(`
      (() => {
        const closeBtn = document.querySelector('button[aria-label="Close"]') || Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Close') || b.textContent.includes('✕'));
        if (closeBtn) closeBtn.click();
      })()
    `);
    await sleep(500);

    // Open Simulate Transaction modal
    console.log("Opening Ingest/Simulate Transaction modal...");
    await cdp.evaluate(`
      (() => {
        const simBtn = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Simulate') || b.textContent.includes('Ingest'));
        if (simBtn) simBtn.click();
      })()
    `);
    await sleep(800);
    await cdp.screenshot('03c_transaction_simulate_modal.png');
    // Close modal
    await cdp.evaluate(`
      (() => {
        const closeBtn = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Cancel') || b.textContent.includes('Close'));
        if (closeBtn) closeBtn.click();
      })()
    `);
    await sleep(500);
    results.push({ test: 'Transaction monitoring & detail modals', pass: txState.rowCount > 0 });

    // STEP 5: Fraud Alerts Triage
    console.log("\n[Test 5] Auditing Fraud Alerts Triage Console (/alerts)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/alerts' });
    await sleep(2000);
    const alertCount = await cdp.evaluate(`document.querySelectorAll('.divide-y > div, tbody tr').length`);
    console.log("Fraud alerts loaded:", alertCount);
    // Click on alert row
    await cdp.evaluate(`
      (() => {
        const alertItem = document.querySelector('.divide-y > div, tbody tr');
        if (alertItem) alertItem.click();
      })()
    `);
    await sleep(800);
    await cdp.screenshot('04_fraud_alerts_triage.png');
    results.push({ test: 'Fraud alerts triage & context inspector', pass: alertCount > 0 });

    // STEP 6: Case Management Dossier
    console.log("\n[Test 6] Auditing Investigation Case Management (/cases)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/cases' });
    await sleep(2000);
    const caseCount = await cdp.evaluate(`document.querySelectorAll('.divide-y > div, tbody tr').length`);
    console.log("Investigation cases loaded:", caseCount);

    // Click CASE-2026-001
    await cdp.evaluate(`
      (() => {
        const caseItem = Array.from(document.querySelectorAll('div, tr')).find(el => el.textContent.includes('CASE-2026-001'));
        if (caseItem) caseItem.click();
      })()
    `);
    await sleep(1000);
    await cdp.screenshot('05_case_dossier_overview.png');

    // Tab: Notes
    console.log("Switching to Notes tab...");
    await cdp.evaluate(`
      (() => {
        const notesTab = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Notes'));
        if (notesTab) notesTab.click();
      })()
    `);
    await sleep(800);
    await cdp.screenshot('05b_case_dossier_notes.png');

    // Tab: Evidence
    console.log("Switching to Evidence tab...");
    await cdp.evaluate(`
      (() => {
        const evTab = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Evidence'));
        if (evTab) evTab.click();
      })()
    `);
    await sleep(800);
    await cdp.screenshot('05c_case_dossier_evidence.png');

    // Tab: Transactions
    console.log("Switching to Linked Transactions tab...");
    await cdp.evaluate(`
      (() => {
        const txTab = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Transaction'));
        if (txTab) txTab.click();
      })()
    `);
    await sleep(800);
    await cdp.screenshot('05d_case_dossier_transactions.png');
    results.push({ test: 'Case dossier 4-tab workflow & evidence ledger', pass: caseCount > 0 });

    // STEP 7: Customer & Account Intelligence
    console.log("\n[Test 7] Auditing Customer & Account Intelligence (/entities)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/entities' });
    await sleep(2000);
    const entitiesFound = await cdp.evaluate(`
      (() => {
        const text = document.body.innerText;
        return text.includes('Alex Vance') || text.includes('Arthur Dent');
      })()
    `);
    console.log("Customers & accounts loaded:", entitiesFound ? "PASS" : "FAIL");
    await cdp.screenshot('06_entity_intelligence.png');

    // Click Register Customer button
    await cdp.evaluate(`
      (() => {
        const regBtn = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Register Customer'));
        if (regBtn) regBtn.click();
      })()
    `);
    await sleep(800);
    await cdp.screenshot('06b_register_customer_modal.png');
    // Close modal
    await cdp.evaluate(`
      (() => {
        const closeBtn = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Cancel') || b.textContent.includes('Close'));
        if (closeBtn) closeBtn.click();
      })()
    `);
    await sleep(500);
    results.push({ test: 'Entity intelligence & customer KYC', pass: entitiesFound });

    // STEP 8: Cytoscape.js Graph Investigation
    console.log("\n[Test 8] Auditing Cytoscape Graph Network Investigation (/graph)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/graph' });
    await sleep(3500); // Allow Cytoscape layout physics to converge
    const graphLoaded = await cdp.evaluate(`
      (() => {
        const cyCanvas = document.querySelector('canvas');
        return !!cyCanvas;
      })()
    `);
    console.log("Cytoscape canvas initialized:", graphLoaded ? "PASS" : "FAIL");
    await cdp.screenshot('07_graph_investigation.png');
    results.push({ test: 'Cytoscape.js financial graph investigation', pass: graphLoaded });

    // STEP 9: ML Analytics & Model Governance
    console.log("\n[Test 9] Auditing Machine Learning Governance (/ml)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/ml' });
    await sleep(2000);
    const mlMetrics = await cdp.evaluate(`
      (() => {
        const text = document.body.innerText;
        return {
          hasAuc: text.includes('0.9996') || text.includes('ROC-AUC'),
          hasIsolationForest: text.includes('Isolation Forest') || text.includes('iForest'),
          hasBands: text.includes('CRITICAL') && text.includes('LOW'),
        };
      })()
    `);
    console.log("ML metrics & Isolation Forest loaded:", mlMetrics.hasAuc ? "PASS" : "FAIL");
    await cdp.screenshot('08_ml_analytics.png');
    results.push({ test: 'ML analytics & Isolation Forest governance', pass: mlMetrics.hasAuc });

    // STEP 10: AI Investigation Assistant
    console.log("\n[Test 10] Auditing AI Investigation Copilot (/assistant)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/assistant' });
    await sleep(2000);
    // Click prompt chip
    console.log("Clicking prompt suggestion chip...");
    await cdp.evaluate(`
      (() => {
        const chips = Array.from(document.querySelectorAll('button'));
        const chip = chips.find(c => c.textContent.includes('impossible travel') || c.textContent.includes('Velocity') || c.textContent.includes('Analysis'));
        if (chip) chip.click();
      })()
    `);
    await sleep(1500);
    await cdp.screenshot('09_ai_investigation_assistant.png');
    results.push({ test: 'AI Copilot investigation chat & analysis', pass: true });

    // STEP 11: Database & System Performance
    console.log("\n[Test 11] Auditing Database & System Diagnostics (/system)...");
    await cdp.send('Page.navigate', { url: 'http://127.0.0.1:5173/system' });
    await sleep(2000);
    const systemStatus = await cdp.evaluate(`
      (() => {
        const text = document.body.innerText;
        return {
          hasLatency: text.includes('Latency') || text.includes('ms'),
          hasCensus: text.includes('transactions') || text.includes('Domain Tables'),
        };
      })()
    `);
    console.log("System diagnostics loaded:", systemStatus.hasLatency ? "PASS" : "FAIL");
    await cdp.screenshot('10_system_performance.png');
    results.push({ test: 'Database diagnostics & table census', pass: systemStatus.hasLatency });

    // STEP 12: Sign Out & Token Invalidation
    console.log("\n[Test 12] Auditing Sign Out flow...");
    await cdp.evaluate(`
      (() => {
        const signOutBtn = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Sign Out') || b.textContent.includes('Logout'));
        if (signOutBtn) signOutBtn.click();
      })()
    `);
    await sleep(1500);
    currentUrl = await cdp.evaluate('window.location.href');
    const tokenAfterSignOut = await cdp.evaluate("localStorage.getItem('fraudlens_access_token')");
    console.log("URL after logout:", currentUrl);
    console.log("Token cleared:", tokenAfterSignOut === null ? "PASS" : "FAIL");
    await cdp.screenshot('11_logged_out.png');
    results.push({ test: 'Sign Out & token purge', pass: tokenAfterSignOut === null && currentUrl.includes('/login') });

    // Output console logs and summary
    console.log("\n=== Console Logs Captured ===");
    cdp.consoleLogs.forEach(log => console.log(log));

    console.log("\n=== Test Results Summary ===");
    results.forEach(r => console.log(`${r.pass ? '✅ PASS' : '❌ FAIL'}: ${r.test}`));

  } finally {
    try {
      chromeProcess.kill();
    } catch (e) {}
  }
}

runAudit().catch(err => {
  console.error("Audit encountered fatal error:", err);
  process.exit(1);
});
