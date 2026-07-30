/**
 * Workflow server spawning (desktop app only).
 * When packaged: prefers PyInstaller-built executable from extraResources;
 * sets WORKFLOW_DATA_DIR so workflow-server writes under userData.
 * Api-server runs on a remote server and is not part of the installer.
 *
 * Spawn options: no stdio inherit (GUI app has no console; child would crash on write).
 * stderr is piped and logged to userData so startup failures can be diagnosed.
 */

const path = require('path')
const { spawn, execSync } = require('child_process')
const { existsSync, mkdirSync, createWriteStream, readFileSync } = require('fs')
const { app } = require('electron')
const { getAppBasePath } = require('../lib/utils.cjs')

function getApiBaseUrl() {
  if (app.isPackaged) {
    try {
      const p = path.join(app.getAppPath(), 'dist', 'api-base-url.txt')
      if (existsSync(p)) {
        return readFileSync(p, 'utf8').trim() || 'http://localhost:8001'
      }
    } catch (_) {}
  }
  return process.env.VITE_API_BASE_URL || process.env.AI_API_BASE_URL || 'http://localhost:8001'
}

function readEnvKeyFromFile(filePath, key) {
  if (!existsSync(filePath)) return ''
  try {
    const content = readFileSync(filePath, 'utf8')
    for (const line of content.split('\n')) {
      const trimmed = line.trim()
      if (!trimmed || trimmed.startsWith('#') || !trimmed.includes('=')) continue
      const idx = trimmed.indexOf('=')
      const k = trimmed.slice(0, idx).trim()
      if (k !== key) continue
      return trimmed.slice(idx + 1).trim().replace(/^["']|["']$/g, '')
    }
  } catch (_) {}
  return ''
}

/**
 * Matches api-server INTERNAL_SERVICE_TOKEN. Required for desktop -> prod YouTube multipart upload.
 * Resolution: env, packaged dist/internal-service-token.txt (from build), repo .env.local / .env.
 */
function resolveInternalServiceToken() {
  const fromEnv = (process.env.AI_API_INTERNAL_TOKEN || '').trim()
  if (fromEnv) return fromEnv
  if (app.isPackaged) {
    try {
      const p = path.join(app.getAppPath(), 'dist', 'internal-service-token.txt')
      if (existsSync(p)) return readFileSync(p, 'utf8').trim()
    } catch (_) {}
    return ''
  }
  // __dirname is electron/servers, so repo root is two levels up.
  const repoRoot = path.join(__dirname, '..', '..')
  const fromLocal =
    readEnvKeyFromFile(path.join(repoRoot, '.env.local'), 'AI_API_INTERNAL_TOKEN').trim() ||
    readEnvKeyFromFile(path.join(repoRoot, '.env'), 'AI_API_INTERNAL_TOKEN').trim() ||
    readEnvKeyFromFile(path.join(repoRoot, '.env.production'), 'AI_API_INTERNAL_TOKEN').trim()
  return fromLocal
}

let workflowServerProcess = null

const isWin = process.platform === 'win32'
const WORKFLOW_SERVER_URL = 'http://127.0.0.1:8000/health'

function getWorkflowServerExe(appBasePath) {
  const name = isWin ? 'workflow-server.exe' : 'workflow-server'
  return path.join(appBasePath, 'workflow-server', name)
}

async function isWorkflowServerAlreadyRunning() {
  try {
    const res = await fetch(WORKFLOW_SERVER_URL, { method: 'GET' })
    return !!res && res.ok
  } catch (_) {
    return false
  }
}

function getListeningPidOn8000Windows() {
  try {
    const output = execSync('netstat -ano -p tcp', {
      stdio: ['ignore', 'pipe', 'ignore'],
      windowsHide: true,
      shell: true,
      timeout: 3000,
    }).toString()
    const lines = output.split(/\r?\n/).map((l) => l.trim()).filter(Boolean)
    for (const line of lines) {
      // Example: TCP 127.0.0.1:8000 0.0.0.0:0 LISTENING 12345
      if (!line.includes(':8000')) continue
      if (!line.toUpperCase().includes('LISTENING')) continue
      const parts = line.split(/\s+/)
      const pid = parts[parts.length - 1]
      if (pid && /^\d+$/.test(pid)) return pid
    }
  } catch (_) {}
  return null
}

function getWindowsImageNameByPid(pid) {
  try {
    const out = execSync(`tasklist /FI "PID eq ${pid}" /FO CSV /NH`, {
      stdio: ['ignore', 'pipe', 'ignore'],
      windowsHide: true,
      shell: true,
      timeout: 3000,
    }).toString().trim()
    // CSV format starts with "Image Name","PID",...
    const m = out.match(/^"([^"]+)","/)
    return m ? m[1] : null
  } catch (_) {
    return null
  }
}

function tryCleanupStaleWorkflowServerOn8000(writeLog) {
  if (!isWin) return false
  const pid = getListeningPidOn8000Windows()
  if (!pid) return false
  const imageName = getWindowsImageNameByPid(pid)
  // Conservative cleanup: only auto-kill known workflow-server executable.
  if (imageName && imageName.toLowerCase() === 'workflow-server.exe') {
    try {
      execSync(`taskkill /pid ${pid} /T /F`, {
        stdio: 'ignore',
        windowsHide: true,
        shell: true,
        timeout: 5000,
      })
      writeLog(`cleaned stale workflow-server.exe on :8000 (pid=${pid})`)
      return true
    } catch (_) {
      writeLog(`failed to kill stale workflow-server.exe on :8000 (pid=${pid})`)
      return false
    }
  }
  writeLog(`port :8000 in use by ${imageName || 'unknown process'} (pid=${pid}); skipping auto-kill`)
  return false
}

async function startWorkflowServer() {
  const appBasePath = getAppBasePath()
  const exe = getWorkflowServerExe(appBasePath)
  const userData = app.getPath('userData')
  const workflowDataDir = path.join(userData, 'workflow-server-data')
  try {
    mkdirSync(workflowDataDir, { recursive: true })
  } catch (_) {}

  const apiBaseUrl = getApiBaseUrl()
  const internalToken = resolveInternalServiceToken()
  const env = {
    ...process.env,
    PYTHONUNBUFFERED: '1',
    WORKFLOW_DATA_DIR: workflowDataDir,
    AI_API_BASE_URL: apiBaseUrl,
    VITE_API_BASE_URL: apiBaseUrl,
    AI_API_INTERNAL_TOKEN: internalToken,
    // Never pass a sub-24h value: parent env may still have 600 from older tooling; Python clamps too.
    WORKFLOW_COMPLETION_TIMEOUT_SECONDS: String(
      Math.max(
        86400,
        parseInt(process.env.WORKFLOW_COMPLETION_TIMEOUT_SECONDS || '86400', 10) || 86400
      )
    ),
  }

  const spawnOpts = {
    env,
    stdio: ['ignore', 'pipe', 'pipe'],
    windowsHide: isWin,
  }

  let logStream
  try {
    const logPath = path.join(userData, 'workflow-server.log')
    logStream = createWriteStream(logPath, { flags: 'a' })
    const ts = new Date().toISOString()
    logStream.write(`\n--- workflow server start ${ts} ---\n`)
    logStream.write(`exe: ${exe}\n`)
    logStream.write(`WORKFLOW_DATA_DIR: ${workflowDataDir}\n`)
    logStream.write(`AI_API_BASE_URL: ${apiBaseUrl}\n`)
    logStream.write(
      `AI_API_INTERNAL_TOKEN: ${internalToken ? 'set (required for prod YouTube upload)' : 'MISSING'}\n`,
    )
  } catch (e) {
    logStream = null
  }

  function writeLog (msg) {
    if (logStream && logStream.writable) logStream.write(msg + '\n')
  }

  // Avoid duplicate spawns during dev reloads or stale process leftovers.
  if (await isWorkflowServerAlreadyRunning()) {
    writeLog('workflow server already running on 127.0.0.1:8000; skipping spawn')
    return
  }
  // Self-heal in dev/reload edge-cases: if port 8000 is occupied but health check failed,
  // try removing only stale workflow-server.exe listeners before spawning.
  tryCleanupStaleWorkflowServerOn8000(writeLog)
  if (await isWorkflowServerAlreadyRunning()) {
    writeLog('workflow server became healthy after cleanup check; skipping spawn')
    return
  }

  if (existsSync(exe)) {
    workflowServerProcess = spawn(exe, [], {
      ...spawnOpts,
      cwd: path.dirname(exe),
    })
  } else {
    const serverPath = path.join(appBasePath, 'workflow-server', 'main.py')
    const pythonCmd = isWin ? 'python' : 'python3'
    workflowServerProcess = spawn(pythonCmd, [serverPath], spawnOpts)
  }

  if (workflowServerProcess.stdout) {
    workflowServerProcess.stdout.on('data', (chunk) => {
      if (logStream && logStream.writable) logStream.write(chunk)
    })
  }
  if (workflowServerProcess.stderr) {
    workflowServerProcess.stderr.on('data', (chunk) => {
      if (logStream && logStream.writable) logStream.write(chunk)
    })
  }

  workflowServerProcess.on('error', (err) => {
    writeLog(`workflow server process error: ${err.message}`)
  })

  workflowServerProcess.on('exit', (code, signal) => {
    if (code != null && code !== 0) {
      writeLog(`workflow server exited with code ${code}${signal ? ` signal ${signal}` : ''}`)
    }
  })
}

function stopPython() {
  if (!workflowServerProcess) return
  const pid = workflowServerProcess.pid
  const proc = workflowServerProcess
  workflowServerProcess = null

  if (isWin && pid) {
    // On Windows, kill the process tree first so uvicorn/worker children die too.
    // Run via shell so taskkill is found (Electron may not have System32 in PATH).
    try {
      execSync(`taskkill /pid ${pid} /T /F`, { stdio: 'ignore', windowsHide: true, shell: true, timeout: 5000 })
    } catch (_) {
      // Fallback: kill the direct process (orphan children may remain; taskkill may have failed).
      try {
        proc.kill('SIGKILL')
      } catch (__) {}
    }
  } else if (pid) {
    try {
      proc.kill('SIGKILL')
    } catch (_) {
      try {
        process.kill(pid, 'SIGKILL')
      } catch (__) {}
    }
  }
}

module.exports = { startWorkflowServer, stopPython }
