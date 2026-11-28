// Local CORS bridge for AI Royale. Provider keys are supplied per request and are
// never written by this process. OpenCode models run through the signed-in CLI.
const http = require('http');
const https = require('https');
const path = require('path');
const os = require('os');
const fs = require('fs');
const { URL } = require('url');
const { spawn } = require('child_process');

const PORT = Number(process.env.AIROYALE_PROXY_PORT || 8787);
const MAX_BODY = 5e6;
const MAX_OPEN_CODE_OUTPUT = 2e6;
const OPEN_CODE_TIMEOUT_MS = 120000;

function openCodeExecutable() {
  if (process.env.OPENCODE_EXE) return process.env.OPENCODE_EXE;
  const appData = process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming');
  const installed = path.join(appData, 'npm', 'node_modules', '@opencode', 'cli', 'bin', 'opencode.exe');
  return fs.existsSync(installed) ? installed : 'opencode.exe';
}

function cliErrorStatus(message) {
  const s = String(message || '').toLowerCase();
  if (/\b429\b|rate.?limit|quota/.test(s)) return 429;
  if (/\b401\b|unauthori[sz]ed|invalid api key/.test(s)) return 401;
  if (/\b403\b|forbidden/.test(s)) return 403;
  if (/\b402\b|payment required|insufficient credit/.test(s)) return 402;
  return 502;
}

function openCodePrompt(messages) {
  return messages.map(m => {
    const role = m && m.role === 'system' ? 'SYSTEM' : m && m.role === 'assistant' ? 'ASSISTANT' : 'USER';
    return role + ':\n' + String(m && m.content != null ? m.content : '');
  }).join('\n\n');
}

function openCodeText(output) {
  const events = [];
  for (const line of String(output || '').split(/\r?\n/)) {
    if (!line.trim()) continue;
    try { events.push(JSON.parse(line)); } catch (_) {}
  }
  return events
    .filter(event => event && event.type === 'text' && event.part)
    .map(event => typeof event.part.text === 'string' ? event.part.text : '')
    .join('');
}

function openCodeFailure(output) {
  for (const line of String(output || '').split(/\r?\n/)) {
    if (!line.trim()) continue;
    try {
      const event = JSON.parse(line);
      if (event && event.type === 'error') return event.error && event.error.message ? event.error.message : 'OpenCode returned an error';
    } catch (_) {}
  }
  return '';
}

const server = http.createServer((req, res) => {
  let sent = false;
  let upstream = null;
  const finish = (status, obj) => {
    if (sent || res.destroyed) return;
    sent = true;
    const body = typeof obj === 'string' ? obj : JSON.stringify(obj);
    res.writeHead(status, {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization'
    });
    res.end(body);
  };
  const cancel = () => {
    if (!upstream) return;
    if (typeof upstream.kill === 'function' && !upstream.killed) upstream.kill();
    else if (typeof upstream.destroy === 'function' && !upstream.destroyed) upstream.destroy();
  };

  req.on('aborted', cancel);
  res.on('close', () => { if (!res.writableEnded) cancel(); });

  if (req.method === 'OPTIONS') {
    res.writeHead(204, {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization'
    });
    sent = true;
    return res.end();
  }
  if (req.method === 'GET' && req.url === '/health') return finish(200, { ok: true, service: 'ai-royale-proxy' });
  if (req.method !== 'POST' || req.url !== '/chat') return finish(404, { error: 'not found' });

  let data = '';
  req.on('data', chunk => {
    data += chunk;
    if (data.length > MAX_BODY) { finish(413, { error: 'request too large' }); req.destroy(); }
  });
  req.on('error', () => finish(400, { error: 'request error' }));
  req.on('end', () => {
    let p;
    try { p = JSON.parse(data); } catch (_) { return finish(400, { error: 'invalid JSON body' }); }
    const { baseUrl, apiKey, model, messages, temperature, max_tokens, format, path: requestPath, jsonMode } = p || {};
    const isOpenCode = format === 'opencode-cli';
    if (!model || !Array.isArray(messages) || (!isOpenCode && !baseUrl)) {
      return finish(400, { error: 'model, messages and (except for OpenCode) baseUrl are required' });
    }

    if (isOpenCode) {
      const prompt = openCodePrompt(messages);
      if (prompt.length > 30000) return finish(413, { error: 'OpenCode prompt exceeds the Windows command-line limit' });
      const args = ['run', '--model', model, '--format', 'json', prompt];
      let child;
      try {
        child = spawn(openCodeExecutable(), args, { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
      } catch (error) {
        return finish(502, { error: { message: 'could not start local OpenCode CLI: ' + error.message } });
      }
      upstream = child;
      let stdout = '';
      let stderr = '';
      let timedOut = false;
      const timer = setTimeout(() => {
        timedOut = true;
        cancel();
        finish(504, { error: { message: 'OpenCode CLI timed out after ' + Math.round(OPEN_CODE_TIMEOUT_MS / 1000) + ' seconds' } });
      }, OPEN_CODE_TIMEOUT_MS);
      child.stdout.on('data', chunk => {
        stdout += chunk.toString('utf8');
        if (stdout.length > MAX_OPEN_CODE_OUTPUT) {
          clearTimeout(timer);
          cancel();
          finish(502, { error: { message: 'OpenCode CLI response exceeded size limit' } });
        }
      });
      child.stderr.on('data', chunk => { stderr = (stderr + chunk.toString('utf8')).slice(-6000); });
      child.on('error', error => {
        clearTimeout(timer);
        finish(502, { error: { message: 'could not start local OpenCode CLI: ' + error.message } });
      });
      child.on('close', code => {
        clearTimeout(timer);
        if (sent || res.destroyed || timedOut) return;
        const content = openCodeText(stdout);
        if (code !== 0 || !content.trim()) {
          const detail = stderr.trim() || openCodeFailure(stdout) || (content.trim() ? 'OpenCode exited with code ' + code : 'OpenCode returned no text');
          return finish(cliErrorStatus(detail), { error: { message: detail.slice(-1200) } });
        }
        return finish(200, {
          choices: [{ index: 0, message: { role: 'assistant', content }, finish_reason: 'stop' }],
          model,
          provider: 'OpenCode'
        });
      });
      return;
    }

    let target;
    let payload;
    try {
      target = baseUrl.replace(/\/+$/, '') + (requestPath || '/chat/completions');
      payload = {
        model,
        messages,
        temperature: temperature == null ? 0.7 : temperature,
        max_tokens: max_tokens == null ? 8192 : max_tokens,
        stream: false
      };
      if (jsonMode) payload.response_format = { type: 'json_object' };
      const u = new URL(target);
      const body = JSON.stringify(payload);
      const lib = u.protocol === 'https:' ? https : http;
      upstream = lib.request(u, {
        method: 'POST',
        agent: false,
        timeout: 90000,
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + (apiKey || ''),
          'Connection': 'close',
          'Content-Length': Buffer.byteLength(body)
        }
      }, upstreamRes => {
        let response = '';
        upstreamRes.on('data', chunk => { response += chunk; });
        upstreamRes.on('end', () => {
          let parsed;
          try { parsed = JSON.parse(response); } catch (_) { parsed = { raw: response.slice(0, 500) }; }
          finish(upstreamRes.statusCode || 500, parsed);
        });
        upstreamRes.on('error', () => finish(502, { error: 'upstream read error' }));
      });
      upstream.on('error', error => finish(502, { error: { message: 'upstream error: ' + error.message } }));
      upstream.on('timeout', () => { cancel(); finish(504, { error: { message: 'upstream timeout' } }); });
      upstream.write(body);
      upstream.end();
    } catch (error) {
      finish(400, { error: { message: 'bad request: ' + error.message } });
    }
  });
});

server.listen(PORT, '127.0.0.1', () => {
  console.log('AI Royale proxy listening on http://127.0.0.1:' + PORT);
  console.log('Endpoints: GET /health  POST /chat');
});
