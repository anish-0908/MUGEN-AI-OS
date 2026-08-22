/**
 * AGENT MUGEN Core - Frontend Controller
 * Connects to PyQt5 host via QWebChannel for desktop execution.
 */

// ==========================================================================
// APPLICATION STATE
// ==========================================================================
const state = {
  isAgentRunning: false,
  agentName: "MUGEN-01",
  activeTheme: "slate-gray",
  avatarStyle: "full-gauge",
  skills: {
    web: true,
    file: true,
    research: true,
    automation: true,
    generation: true
  },
  animationSpeed: 1.0,
  logs: [],
  workspacePath: "d:\\Far Away\\Mugen Cover",
  agentModel: "gemini-flash"
};

// ==========================================================================
// DOM ELEMENT REFERENCES
// ==========================================================================
const els = {
  // Navigation
  navButtons: document.querySelectorAll('.nav-item'),
  pageSections: document.querySelectorAll('.page-section'),
  pageTitle: document.getElementById('current-page-title'),
  pageSubtitle: document.getElementById('current-page-subtitle'),
  clock: document.getElementById('clock'),
  
  // Dashboard Controls
  btnLaunchAgent: document.getElementById('btn-launch-agent'),
  agentBadge: document.getElementById('agent-badge'),
  agentSvgModel: document.getElementById('agent-svg-model'),
  agentCompactStatusDot: document.querySelector('.agent-compact-status .status-dot'),
  agentCompactStatusLabel: document.querySelector('.agent-compact-status .status-label'),
  dashboardAgentName: document.getElementById('dashboard-agent-name'),
  sidebarAgentName: document.getElementById('sidebar-agent-name'),
  
  // Dashboard Telemetry
  valSysStatus: document.getElementById('val-sys-status'),
  valSysDesc: document.getElementById('val-sys-desc'),
  valActiveSkills: document.getElementById('val-active-skills'),
  valTotalTasks: document.getElementById('val-total-tasks'),
  
  // Dashboard Console
  consoleOutput: document.getElementById('console-output'),
  btnClearConsole: document.getElementById('btn-clear-console'),
  agentCommandInput: document.getElementById('agent-command-input'),
  btnSendCommand: document.getElementById('btn-send-command'),
  btnVoiceCommand: document.getElementById('btn-voice-command'),
  btnApproveAction: document.getElementById('btn-approve-action'),
  btnRejectAction: document.getElementById('btn-reject-action'),
  
  // Activity Page
  logSearch: document.getElementById('log-search'),
  filterTabs: document.querySelectorAll('.filter-tab'),
  logsTableBody: document.getElementById('logs-table-body'),
  btnClearDb: document.getElementById('btn-clear-db'),
  
  // Skills Page
  skillCards: document.querySelectorAll('.skill-card'),
  skillToggles: document.querySelectorAll('.skill-toggle'),
  
  // Customization Page
  agentNameInput: document.getElementById('agent-name-input'),
  agentModelSelect: document.getElementById('agent-model-select'),
  themeButtons: document.querySelectorAll('.theme-btn'),
  avatarStyleSelect: document.getElementById('avatar-style-select'),
  
  // Settings Page
  settingsTabBtns: document.querySelectorAll('.settings-tab-btn'),
  settingsTabPanels: document.querySelectorAll('.settings-tab-panel'),
  animationSpeedSlider: document.getElementById('animation-speed'),
  animationSpeedDisplay: document.querySelector('.range-value-display'),
  defaultWorkspacePath: document.getElementById('default-workspace-path')
};

// ==========================================================================
// SYSTEM CLOCK
// ==========================================================================
function startClock() {
  function updateClock() {
    const now = new Date();
    let hours = now.getHours().toString().padStart(2, '0');
    let minutes = now.getMinutes().toString().padStart(2, '0');
    let seconds = now.getSeconds().toString().padStart(2, '0');
    els.clock.textContent = `${hours}:${minutes}:${seconds}`;
  }
  updateClock();
  setInterval(updateClock, 1000);
}

// ==========================================================================
// CONSOLE LOG WRITER
// ==========================================================================
function printConsoleLine(text, type = 'system') {
  const line = document.createElement('div');
  line.className = `console-line ${type}-msg`;
  line.textContent = text;
  els.consoleOutput.appendChild(line);
  els.consoleOutput.scrollTop = els.consoleOutput.scrollHeight;
}

// ==========================================================================
// RESOURCE TELEMETRY (DYNAMIC SPARK METERS)
// ==========================================================================
let resourceInterval = null;
let logPollInterval = null;
function startResourceTelemetry() {
  if (resourceInterval) {
    clearInterval(resourceInterval);
    resourceInterval = null;
  }
  
  const cpuVal = document.getElementById('cpu-load-val');
  const cpuBar = document.getElementById('cpu-bar');
  const ramVal = document.getElementById('ram-usage-val');
  const ramBar = document.getElementById('ram-bar');
  const pidBadge = document.getElementById('daemon-pid-badge');
  
  if (state.isAgentRunning) {
    const pid = Math.floor(Math.random() * (9999 - 1000) + 1000);
    pidBadge.textContent = `PID: ${pid}`;
    pidBadge.style.borderColor = 'var(--success)';
    pidBadge.style.color = 'var(--success)';
  } else {
    pidBadge.textContent = 'PID: OFFLINE';
    pidBadge.style.borderColor = '';
    pidBadge.style.color = '';
  }

  function updateMetrics() {
    if (state.isAgentRunning) {
      const cpu = Math.floor(Math.random() * 15) + 6; // 6% - 20%
      const ram = (120 + Math.random() * 22).toFixed(1); // 120 - 142 MB
      
      cpuVal.textContent = `${cpu}%`;
      cpuBar.style.width = `${cpu}%`;
      
      ramVal.textContent = `${ram} MB`;
      ramBar.style.width = `${(ram / 300) * 100}%`; // Normalized to 300 MB scale
    } else {
      cpuVal.textContent = '0%';
      cpuBar.style.width = '0%';
      ramVal.textContent = '0.0 MB';
      ramBar.style.width = '0%';
    }
  }

  updateMetrics();
  resourceInterval = setInterval(updateMetrics, 2000);
}

// ==========================================================================
// THEME & GRAPHICS UPDATERS
// ==========================================================================
function applyTheme(themeName, save = true) {
  state.activeTheme = themeName;
  document.documentElement.setAttribute('data-theme', themeName);
  
  els.themeButtons.forEach(btn => {
    if (btn.getAttribute('data-theme') === themeName) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  if (save) {
    saveConfigToDisk();
  }
}

function updateAgentName(newName, save = true) {
  newName = newName.trim() || "MUGEN-01";
  state.agentName = newName;
  
  els.dashboardAgentName.textContent = newName;
  els.sidebarAgentName.textContent = newName;
  els.agentNameInput.value = newName;

  if (save) {
    saveConfigToDisk();
  }
}

function applyAnimationSpeed(val, save = true) {
  state.animationSpeed = val;
  els.animationSpeedSlider.value = val;
  els.animationSpeedDisplay.textContent = `${val.toFixed(1)}x`;
  
  const outer1 = els.agentSvgModel.querySelector('.ring-outer-web-1');
  const outer2 = els.agentSvgModel.querySelector('.ring-outer-web-2');
  const inner2 = els.agentSvgModel.querySelector('.ring-inner-2');

  if (outer1) outer1.style.animationDuration = `${25 / val}s`;
  if (outer2) outer2.style.animationDuration = `${32 / val}s`;
  if (inner2) inner2.style.animationDuration = `${5 / val}s`;

  if (save) {
    saveConfigToDisk();
  }
}

// ==========================================================================
// STATE MANAGEMENT & DATA SYNC
// ==========================================================================
function updateActiveSkillsCount() {
  let count = 0;
  let total = 0;
  for (const key in state.skills) {
    total++;
    if (state.skills[key]) count++;
  }
  els.valActiveSkills.textContent = `${count} / ${total}`;
}

function renderLogsTable() {
  const searchQuery = els.logSearch.value.toLowerCase();
  
  let activeFilter = 'all';
  els.filterTabs.forEach(tab => {
    if (tab.classList.contains('active')) {
      activeFilter = tab.getAttribute('data-filter');
    }
  });

  const filtered = state.logs.filter(log => {
    const matchesCategory = (activeFilter === 'all') || (log.type === activeFilter);
    const matchesSearch = 
      log.action.toLowerCase().includes(searchQuery) ||
      (log.details && log.details.toLowerCase().includes(searchQuery)) ||
      log.module.toLowerCase().includes(searchQuery);
    return matchesCategory && matchesSearch;
  });

  els.logsTableBody.innerHTML = '';
  
  if (filtered.length === 0) {
    els.logsTableBody.innerHTML = `
      <tr>
        <td colspan="5" style="text-align: center; color: var(--text-muted); padding: 32px 0;">
          No execution traces found in this category.
        </td>
      </tr>
    `;
    els.valTotalTasks.textContent = 0;
    return;
  }

  filtered.forEach(log => {
    const tr = document.createElement('tr');
    
    let statusClass = 'success';
    if (log.status === 'danger') statusClass = 'danger';
    if (log.status === 'warning') statusClass = 'warning';
    
    tr.innerHTML = `
      <td class="cell-mono">${log.timestamp}</td>
      <td style="font-weight: 500;">${log.module}</td>
      <td class="cell-mono" style="color: var(--text-primary); font-weight: 500;">${log.action}</td>
      <td>${log.details || ""}</td>
      <td>
        <span class="status-chip ${statusClass}">${log.status}</span>
      </td>
    `;
    els.logsTableBody.appendChild(tr);
  });

  els.valTotalTasks.textContent = state.logs.length;
}

// Load configurations and log files from Disk/Bridge
function refreshLogs() {
  if (typeof pybridge !== 'undefined') {
    pybridge.getLogs(function (res) {
      try {
        const fresh = JSON.parse((res || "[]").trim() || "[]");
        if (!Array.isArray(fresh)) return;
        // Only re-render if data actually changed
        if (JSON.stringify(fresh) !== JSON.stringify(state.logs)) {
          state.logs = fresh;
          renderLogsTable();
        }
      } catch (e) {
        console.error("Failed parsing execution logs:", e);
      }
    });
  } else {
    renderLogsTable();
  }
}

function startLogPolling() {
  if (logPollInterval) clearInterval(logPollInterval);
  refreshLogs(); // immediate fetch
  logPollInterval = setInterval(refreshLogs, 5000);
}

function stopLogPolling() {
  if (logPollInterval) {
    clearInterval(logPollInterval);
    logPollInterval = null;
  }
}

function loadConfigFromDisk() {
  if (typeof pybridge !== 'undefined') {
    pybridge.loadConfig(JSON.stringify(state), function (res) {
      try {
        const saved = JSON.parse(res);
        // Sync local settings state variables
        state.agentName = saved.agentName || state.agentName;
        state.activeTheme = saved.activeTheme || state.activeTheme;
        state.avatarStyle = saved.avatarStyle || state.avatarStyle;
        state.skills = saved.skills || state.skills;
        state.animationSpeed = saved.animationSpeed || state.animationSpeed;
        state.workspacePath = saved.workspacePath || state.workspacePath;
        state.agentModel = saved.agentModel || state.agentModel;
        
        // Sync UI widgets without writing config changes back
        updateAgentName(state.agentName, false);
        applyTheme(state.activeTheme, false);
        applyAnimationSpeed(state.animationSpeed, false);
        
        els.defaultWorkspacePath.value = state.workspacePath;
        els.agentModelSelect.value = state.agentModel;
        
        // Sync skills checkboxes
        els.skillToggles.forEach(toggle => {
          const card = toggle.closest('.skill-card');
          const skillKey = card.getAttribute('data-skill');
          if (state.skills[skillKey] !== undefined) {
            toggle.checked = state.skills[skillKey];
            if (state.skills[skillKey]) {
              card.classList.remove('disabled');
            } else {
              card.classList.add('disabled');
            }
          }
        });
        updateActiveSkillsCount();
        
      } catch (e) {
        console.error("Failed loading configuration:", e);
      }
    });
  } else {
    // Standalone fallback: empty log array + default skills count
    state.logs = [
      {
        timestamp: new Date().toISOString().replace('T', ' ').substring(0, 19),
        module: "System",
        type: "system",
        action: "Daemon Initialized",
        details: "MUGEN-01 standalone web mode operational.",
        status: "success"
      }
    ];
    updateActiveSkillsCount();
    renderLogsTable();
  }
}

function saveConfigToDisk() {
  if (typeof pybridge !== 'undefined') {
    const configData = {
      agentName: state.agentName,
      activeTheme: state.activeTheme,
      avatarStyle: state.avatarStyle,
      skills: state.skills,
      animationSpeed: state.animationSpeed,
      workspacePath: els.defaultWorkspacePath.value,
      agentModel: els.agentModelSelect.value
    };
    pybridge.saveConfig(JSON.stringify(configData));
  }
}

function updateBackendConnection(isConnected, endpoint = "127.0.0.1") {
  const dot = document.querySelector('.connection-status .status-indicator-dot');
  const text = document.querySelector('.connection-status .connection-text');
  if (!dot || !text) return;

  dot.classList.toggle('online', isConnected);
  dot.classList.toggle('offline', !isConnected);
  text.textContent = isConnected ? endpoint.replace(/^https?:\/\//, '') : 'backend offline';
}

function sendAgentCommand() {
  const command = (els.agentCommandInput?.value || '').trim();
  if (!command) return;

  if (typeof pybridge !== 'undefined') {
    pybridge.sendCommand(command);
  } else {
    printConsoleLine(`[COMMAND] ${command}`, "prompt");
    printConsoleLine("[SYSTEM] Standalone preview cannot reach the Python backend.", "warning");
  }
  els.agentCommandInput.value = '';
}

// ==========================================================================
// CORE AGENT STATE-MACHINE BRIDGE BINDINGS
// ==========================================================================
function updateAgentRunningState(isRunning) {
  state.isAgentRunning = isRunning;
  
  if (isRunning) {
    els.btnLaunchAgent.className = "btn btn-stop";
    els.btnLaunchAgent.querySelector('span').textContent = "Stop Agent";
    els.btnLaunchAgent.querySelector('svg').innerHTML = `
      <rect x="5" y="5" width="14" height="14" rx="1" ry="1" stroke="currentColor" stroke-width="2" fill="none" />
    `;
    
    els.agentBadge.className = "badge active";
    els.agentBadge.textContent = "Running";
    els.agentCompactStatusDot.className = "status-dot running";
    els.agentCompactStatusLabel.textContent = "Running";
    
    els.valSysStatus.textContent = "Active";
    els.valSysStatus.style.color = "var(--success)";
    els.valSysDesc.textContent = "Daemon listening for tasks";
    
    els.agentSvgModel.classList.remove('dormant');
    els.agentSvgModel.classList.add('running');
  } else {
    els.btnLaunchAgent.className = "btn btn-primary btn-launch";
    els.btnLaunchAgent.querySelector('span').textContent = "Launch Agent";
    els.btnLaunchAgent.querySelector('svg').innerHTML = `
      <polygon points="5 3 19 12 5 21 5 3" />
    `;
    
    els.agentBadge.className = "badge";
    els.agentBadge.textContent = "Inactive";
    els.agentCompactStatusDot.className = "status-dot dormant";
    els.agentCompactStatusLabel.textContent = "Dormant";
    
    els.valSysStatus.textContent = "Dormant";
    els.valSysStatus.style.color = "";
    els.valSysDesc.textContent = "Awaiting initialization";
    
    els.agentSvgModel.classList.remove('running');
    els.agentSvgModel.classList.add('dormant');
  }
  
  startResourceTelemetry();
}

function triggerAgentLaunchToggle() {
  if (typeof pybridge !== 'undefined') {
    if (state.isAgentRunning) {
      pybridge.stopAgent();
    } else {
      pybridge.launchAgent();
    }
  } else {
    // Web Fallback Simulator
    updateAgentRunningState(!state.isAgentRunning);
    if (state.isAgentRunning) {
      printConsoleLine("[SYSTEM] Initializing mock daemon process...", "system");
      setTimeout(() => {
        printConsoleLine("[SYSTEM] MUGEN-01 daemon initialized successfully.", "success");
        printConsoleLine("MUGEN-01 // ACTIVE > Diagnostics streaming active.", "prompt");
      }, 500);
    } else {
      printConsoleLine("[SYSTEM] Suspending daemon process...", "system");
      setTimeout(() => {
        printConsoleLine("[SYSTEM] MUGEN-01 core daemon suspended.", "system");
        printConsoleLine("MUGEN-01 // OFFLINE > Click 'Launch Agent' to start.", "prompt");
      }, 500);
    }
  }
}

// ==========================================================================
// PYQT BRIDGE BINDINGS
// ==========================================================================
function initBridgeConnection() {
  console.log("PyQt WebChannel bridge connected for AGENT MUGEN.");
  
  pybridge.agentStateChanged.connect(function (isRunning) {
    updateAgentRunningState(isRunning);
  });
  
  pybridge.logAdded.connect(function (timestamp, type, text, status) {
    let classType = 'system';
    if (text.toLowerCase().includes('open') || text.toLowerCase().includes('online')) classType = 'success';
    if (text.toLowerCase().includes('close') || text.toLowerCase().includes('offline')) classType = 'system';
    if (text.toLowerCase().includes('failure') || text.toLowerCase().includes('error')) classType = 'danger';
    if (text.toLowerCase().includes('warning') || text.toLowerCase().includes('shift')) classType = 'warning';
    
    printConsoleLine(text, classType);
    refreshLogs();
  });

  if (pybridge.backendConnectionChanged) {
    pybridge.backendConnectionChanged.connect(function (isConnected, endpoint) {
      updateBackendConnection(isConnected, endpoint);
    });
  }
  
  pybridge.isAgentRunning(function (running) {
    updateAgentRunningState(running);
  });

  if (pybridge.getBackendStatus) {
    pybridge.getBackendStatus(function () {});
    setInterval(() => pybridge.getBackendStatus(function () {}), 5000);
  }
  
  loadConfigFromDisk();
  refreshLogs();

  // Auto-poll logs every 5s regardless of active page so console stays live
  setInterval(refreshLogs, 5000);
}

// ==========================================================================
// INTERFACE NAV & EVENT ATTACHMENTS
// ==========================================================================
function initNavigation() {
  const pageMeta = {
    dashboard: {
      title: "Dashboard",
      subtitle: "Agent execution details, performance diagnostics, and system control."
    },
    activity: {
      title: "Activity Logs",
      subtitle: "Historical database trace of executed operations and system anomalies."
    },
    skills: {
      title: "System Modules",
      subtitle: "Enable, disable, or configure API integrations and subsystem modules."
    },
    customization: {
      title: "Core Configuration",
      subtitle: "Alter the daemon moniker, target LLM models, and interface parameters."
    },
    settings: {
      title: "Preferences",
      subtitle: "Set directory pathways, execution boundaries, and connection keys."
    }
  };

  els.navButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const pageId = btn.getAttribute('data-page');
      
      els.navButtons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      
      els.pageSections.forEach(sec => {
        sec.classList.remove('active');
        if (sec.id === pageId) {
          sec.classList.add('active');
        }
      });
      
      if (pageMeta[pageId]) {
        els.pageTitle.textContent = pageMeta[pageId].title;
        els.pageSubtitle.textContent = pageMeta[pageId].subtitle;
      }

      if (pageId === 'activity') {
        startLogPolling();
      } else {
        stopLogPolling();
      }
    });
  });

  els.settingsTabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const targetPanelId = `settings-${btn.getAttribute('data-settings-tab')}`;
      els.settingsTabBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      
      els.settingsTabPanels.forEach(panel => {
        panel.classList.remove('active');
        if (panel.id === targetPanelId) {
          panel.classList.add('active');
        }
      });
    });
  });
}

function initEventHandlers() {
  els.btnLaunchAgent.addEventListener('click', triggerAgentLaunchToggle);

  els.btnSendCommand.addEventListener('click', sendAgentCommand);
  els.agentCommandInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      sendAgentCommand();
    }
  });

  els.btnVoiceCommand.addEventListener('click', () => {
    if (typeof pybridge !== 'undefined') {
      pybridge.transcribeVoice(5.0);
    } else {
      printConsoleLine("[VOICE] Standalone preview cannot access backend voice capture.", "warning");
    }
  });

  els.btnApproveAction.addEventListener('click', () => {
    if (typeof pybridge !== 'undefined') {
      pybridge.approveAction();
    }
  });

  els.btnRejectAction.addEventListener('click', () => {
    if (typeof pybridge !== 'undefined') {
      pybridge.rejectAction();
    }
  });
  
  els.btnClearConsole.addEventListener('click', () => {
    els.consoleOutput.innerHTML = '';
    if (state.isAgentRunning) {
      printConsoleLine("MUGEN-01 // ACTIVE > Diagnostics console cleared.", "system");
    } else {
      printConsoleLine("MUGEN-01 // OFFLINE > Diagnostics console cleared.", "system");
    }
  });

  els.logSearch.addEventListener('input', renderLogsTable);
  els.filterTabs.forEach(tab => {
    tab.addEventListener('click', () => {
      els.filterTabs.forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      renderLogsTable();
    });
  });

  // Flush Database Button
  if (els.btnClearDb) {
    els.btnClearDb.addEventListener('click', () => {
      if (confirm("Are you sure you want to flush the execution log database? This action is permanent.")) {
        if (typeof pybridge !== 'undefined') {
          pybridge.clearLogs();
        } else {
          state.logs = [];
          printConsoleLine("[SYSTEM] Local web session database flushed.", "warning");
          renderLogsTable();
        }
      }
    });
  }

  els.skillToggles.forEach(toggle => {
    toggle.addEventListener('change', (e) => {
      const card = toggle.closest('.skill-card');
      const skillKey = card.getAttribute('data-skill');
      const isChecked = e.target.checked;
      
      state.skills[skillKey] = isChecked;
      
      if (isChecked) {
        card.classList.remove('disabled');
        if (typeof pybridge !== 'undefined') {
          pybridge.write_log("System", "system", `Module Activated // Subsystem '${card.querySelector('.skill-title').textContent}' went online.`, "success");
        } else {
          printConsoleLine(`[SYSTEM] Subsystem '${card.querySelector('.skill-title').textContent}' enabled.`, "success");
        }
      } else {
        card.classList.add('disabled');
        if (typeof pybridge !== 'undefined') {
          pybridge.write_log("System", "system", `Module Suspended // Subsystem '${card.querySelector('.skill-title').textContent}' went offline.`, "warning");
        } else {
          printConsoleLine(`[SYSTEM] Subsystem '${card.querySelector('.skill-title').textContent}' disabled and isolated.`, "warning");
        }
      }
      
      updateActiveSkillsCount();
      saveConfigToDisk();
    });
  });

  els.agentNameInput.addEventListener('input', (e) => {
    updateAgentName(e.target.value);
  });

  els.agentModelSelect.addEventListener('change', (e) => {
    state.agentModel = e.target.value;
    const selectedText = e.target.options[e.target.selectedIndex].text;
    if (typeof pybridge !== 'undefined') {
      pybridge.write_log("System", "system", `Config Overwrite // LLM binding target set to '${selectedText}'`, "warning");
    } else {
      printConsoleLine(`[CONFIG] Cognitive model target set to: ${selectedText}`, "warning");
    }
    saveConfigToDisk();
  });

  els.themeButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      applyTheme(btn.getAttribute('data-theme'));
    });
  });

  els.animationSpeedSlider.addEventListener('input', (e) => {
    applyAnimationSpeed(parseFloat(e.target.value));
  });

  els.defaultWorkspacePath.addEventListener('change', (e) => {
    state.workspacePath = e.target.value.trim();
    if (typeof pybridge !== 'undefined') {
      pybridge.write_log("System", "system", `Path Modified // Default root workspace set to '${state.workspacePath}'`, "warning");
    } else {
      printConsoleLine(`[SYSTEM] Workspace path updated to: '${state.workspacePath}'`, "warning");
    }
    saveConfigToDisk();
  });
}

// ==========================================================================
// SYSTEM BOOTSTRAP
// ==========================================================================
function init() {
  initNavigation();
  startClock();
  initEventHandlers();
  
  applyTheme('slate-gray', false);
  updateAgentName('MUGEN-01', false);
  applyAnimationSpeed(1.0, false);
  startResourceTelemetry();
  
  if (typeof QWebChannel !== 'undefined') {
    new QWebChannel(qt.webChannelTransport, function (channel) {
      window.pybridge = channel.objects.pybridge;
      initBridgeConnection();
    });
  } else {
    console.warn("QWebChannel connection not found. Standalone web preview enabled.");
    loadConfigFromDisk();
  }
}

window.addEventListener('DOMContentLoaded', init);
