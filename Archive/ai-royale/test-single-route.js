fetch('http://127.0.0.1:8788/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    model: 'opencode/beam-free',
    format: 'opencode-cli',
    messages: [{ role: 'user', content: 'Reply with ONLY this JSON object: {"action":"none","plan":"route test"}' }],
    max_tokens: 100
  })
}).then(async r => {
  console.log('HTTP ' + r.status);
  console.log(await r.text());
}).catch(e => {
  console.error(e);
  process.exit(1);
});
