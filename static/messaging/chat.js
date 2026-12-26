/* Plain text only. Polling runs only while this tab is visible. */
(() => {
  'use strict';
  const app = document.getElementById('chat-app');
  if (!app) return;
  const $ = id => document.getElementById(id);
  const list = $('message-list'), scroll = $('chat-scroll'), form = $('message-form');
  const input = form.elements.body, key = form.elements.key, csrf = form.elements.csrfmiddlewaretoken.value;
  let state = JSON.parse($('chat-initial-state').textContent);
  let newest = Number(app.dataset.latest), oldest = Number(app.dataset.oldest), acknowledged = 0;
  let timer, busy = false, sending = false, failures = 0, stopped = false, reading = false;
  const seen = new Set([...list.querySelectorAll('[data-sequence]')].map(el => Number(el.dataset.sequence)));
  const formatter = new Intl.DateTimeFormat('pt-BR', {day:'2-digit', month:'2-digit', hour:'2-digit', minute:'2-digit', timeZone:'America/Porto_Velho'});
  const nearBottom = () => scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 90;
  const bottom = () => { scroll.scrollTop = scroll.scrollHeight; $('new-messages').hidden = true; };
  const notice = text => { $('connection-status').textContent = text; $('connection-status').hidden = !text; };
  const time = el => { const d = new Date(el.dateTime); if (!Number.isNaN(+d)) el.textContent = formatter.format(d); };
  list.querySelectorAll('time').forEach(time);
  function applyState(s) {
    state = s;
    $('send-button').disabled = !s.can_send || sending;
    $('share-form').hidden = s.own_share || !s.can_share;
    $('unshare-form').hidden = !s.own_share;
    $('unblock-form').hidden = !s.own_block;
    $('block-choice').hidden = s.own_block;
    $('chat-response').hidden = !s.needs_response || !s.enabled || s.blocked || !s.ready;
    $('shared-contact').hidden = !s.peer_phone;
    $('peer-phone').textContent = s.peer_phone;
    // A server-built wa.me URL; never accept user-supplied links from message text.
    if (s.peer_whatsapp) $('peer-whatsapp').href = s.peer_whatsapp;
    else $('peer-whatsapp').removeAttribute('href');
    $('peer-status').textContent = s.peer_ready ? 'Participação no piloto confirmada' : 'Participação aguardando confirmação';
    $('chat-status').textContent = !s.enabled ? 'As conversas estão pausadas. Você pode consultar o histórico.' :
      s.blocked ? 'O envio está bloqueado. O histórico continua disponível.' :
      !s.ready ? 'A organização precisa confirmar a participação de vocês antes de liberar o envio.' :
      s.status === 'pending' ? 'Um convite para conversar. A outra pessoa precisa aceitar para vocês continuarem.' :
      s.status === 'declined' ? 'Este pedido de conversa foi recusado.' :
      'Conversa aceita. Combine data, horário e valor antes do serviço.';
  }
  async function request(url, options = {}) {
    const controller = new AbortController(), timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch(url, {...options, signal:controller.signal, credentials:'same-origin', cache:'no-store', headers:{'X-Requested-With':'XMLHttpRequest', ...(options.method ? {'X-CSRFToken':csrf} : {}), ...options.headers}});
      if (response.redirected || response.status === 403) { stopped = true; throw new Error('Sua sessão precisa ser atualizada. Copie sua mensagem antes de entrar novamente.'); }
      if (response.status === 404) { stopped = true; throw new Error('Esta conversa não está mais disponível. Seu texto digitado foi preservado.'); }
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Não foi possível concluir. Tente novamente.');
      return data;
    } catch (error) {
      if (error.name === 'AbortError' || error instanceof TypeError) throw new Error('Sem conexão no momento. Seu texto foi preservado; tente novamente.');
      throw error;
    } finally { clearTimeout(timeout); }
  }
  function render(m) {
    const article = document.createElement('article');
    article.dataset.sequence = m.sequence;
    article.className = 'chat-message ' + (m.kind === 'event' ? 'chat-event' : m.mine ? 'mine' : 'received');
    const bubble = document.createElement('div'); bubble.className = 'message-bubble';
    const body = document.createElement('p'); body.textContent = m.body; bubble.append(body);
    if (m.booking_url) { const a = document.createElement('a'); a.href = m.booking_url; a.textContent = 'Ver agendamento'; bubble.append(a); }
    const meta = document.createElement('div'); meta.className = 'message-meta';
    const stamp = document.createElement('time'); stamp.dateTime = m.created_at; time(stamp); meta.append(stamp);
    if (m.report_url) { const a = document.createElement('a'); a.href = m.report_url; a.textContent = 'Denunciar'; meta.append(a); }
    bubble.append(meta); article.append(bubble); return article;
  }
  function merge(items, prepend = false) {
    const nodes = document.createDocumentFragment(); let added = 0;
    for (const m of items) {
      if (seen.has(m.sequence)) continue;
      seen.add(m.sequence); newest = Math.max(newest, m.sequence); oldest = oldest ? Math.min(oldest, m.sequence) : m.sequence;
      nodes.append(render(m)); added++;
    }
    if (added) { $('empty-chat')?.remove(); if (prepend) list.prepend(nodes); else list.append(nodes); }
    return added;
  }
  async function markRead() {
    if (document.hidden || !nearBottom() || reading || acknowledged >= newest || stopped) return;
    reading = true; const through = newest;
    try {
      const data = await request(app.dataset.read, {method:'POST', body:new URLSearchParams({through})});
      acknowledged = through;
      const badge = document.querySelector('.nav-count');
      if (badge) { badge.textContent = data.unread_total; badge.hidden = !data.unread_total; }
      document.querySelector('.conversation-row.selected .chat-count')?.remove();
    }
    catch (e) { notice(e.message); }
    finally { reading = false; }
  }
  function schedule() {
    clearTimeout(timer);
    if (!document.hidden && navigator.onLine && !stopped) timer = setTimeout(poll, Math.min(60000, 12000 * (failures + 1)));
  }
  async function poll() {
    if (busy || stopped || document.hidden || !navigator.onLine) return;
    busy = true;
    try {
      let more = true, rounds = 0;
      while (more && rounds++ < 4 && !document.hidden) {
        const atBottom = nearBottom(), before = newest;
        const data = await request(app.dataset.feed + '?after=' + newest);
        applyState(data.state); const added = merge(data.messages);
        if (added) { if (atBottom) bottom(); else $('new-messages').hidden = false; }
        more = data.more && newest > before;
      }
      failures = 0;
      if (!sending) notice('');
      await markRead();
    } catch (e) { failures++; notice(e.message); }
    finally { busy = false; schedule(); }
  }
  form.addEventListener('submit', async event => {
    event.preventDefault(); if (sending || !state.can_send || !input.value.trim()) return;
    sending = true; applyState(state); const sentText = input.value;
    try {
      const data = await request(form.action, {method:'POST', body:new FormData(form)});
      // Clear only the text we actually sent; retain edits typed while waiting.
      if (input.value === sentText) input.value = '';
      key.value = data.next_key; notice(''); bottom(); await poll();
    } catch (e) { notice(e.message); }
    finally { sending = false; applyState(state); input.focus(); }
  });
  document.querySelectorAll('form[data-action]').forEach(actionForm => actionForm.addEventListener('submit', async event => {
    event.preventDefault(); const button = actionForm.querySelector('button'); button.disabled = true;
    try { await request(actionForm.action, {method:'POST', body:new FormData(actionForm)}); await poll(); }
    catch (e) { notice(e.message); }
    finally { button.disabled = false; }
  }));
  $('load-older').addEventListener('click', async () => {
    const button = $('load-older'); button.disabled = true;
    try {
      const height = scroll.scrollHeight, top = scroll.scrollTop;
      const data = await request(app.dataset.feed + '?before=' + oldest);
      merge(data.messages, true); button.hidden = !data.more;
      scroll.scrollTop = top + scroll.scrollHeight - height;
    } catch(e) { notice(e.message); }
    finally { button.disabled = false; }
  });
  $('new-messages').addEventListener('click', () => { bottom(); markRead(); });
  scroll.addEventListener('scroll', () => { if (nearBottom()) { $('new-messages').hidden = true; markRead(); } }, {passive:true});
  document.addEventListener('visibilitychange', () => { clearTimeout(timer); if (!document.hidden) poll(); });
  window.addEventListener('online', poll);
  window.addEventListener('offline', () => { notice('Você está sem conexão. Seu texto continuará aqui enquanto esta página estiver aberta.'); clearTimeout(timer); });
  // Don't submit on Enter: mobile keyboards and multiline messages stay predictable.
  applyState(state); bottom(); markRead(); schedule();
})();
