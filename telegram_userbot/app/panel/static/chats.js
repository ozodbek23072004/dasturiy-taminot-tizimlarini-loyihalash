'use strict';

const chatTime = value => new Intl.DateTimeFormat('uz-UZ', {
  dateStyle:'short', timeStyle:'short', timeZone:state.zone
}).format(new Date(value));

function planLabel(chat) {
  if (chat.state === 'sending') return 'Yuborilmoqda…';
  if (chat.state === 'uncertain') return 'Yetkazilgani noma’lum. Telegramni tekshiring.';
  return 'Qayta aloqa · ' + chatTime(chat.due * MS_PER_SECOND);
}

function openChats(project) {
  wizard = {project, offset:0};
  openDialog('Suhbatlar', `
    <div id="archive">
      <p>${escapeHTML(project.name)} · ${escapeHTML(state.zone)}</p>
      <div class="row leadTools">
        <input type="search" id="person" aria-label="Mijozni qidirish" placeholder="Ism, @username yoki ID" maxlength="100">
        <select id="scope" aria-label="Suhbatlarni filtrlash">
          <option value="false">Barchasi</option><option value="true">Rejalangan</option>
        </select>
      </div>
      <div id="chatRows" aria-live="polite">Yuklanmoqda…</div>
    </div>`, 'Qidirish', () => listChats(0));
  $('#back').textContent = 'Yopish';
  $('#scope').onchange = () => run(form, () => listChats(0));
  run(form, () => listChats(0));
}

async function listChats(offset) {
  const query = new URLSearchParams({offset, q:$('#person').value, planned:$('#scope').value});
  const area = $('#chatRows');
  area.textContent = 'Yuklanmoqda…';
  const data = await api(projectPath(wizard.project) + '/chats?' + query)
    .catch(error => { area.textContent = 'Qayta qidirib ko‘ring.'; throw error; });
  wizard.offset = offset;
  const rows = data.items.map(chat => `
    <button type="button" class="person" data-chat="${chat.uid}">
      <span><strong>${escapeHTML(chat.name || chat.uid)}</strong>
      <small>${chat.username ? '@' + escapeHTML(chat.username) + ' · ' : ''}ID ${chat.uid}</small></span>
      <small>${chatTime(chat.sent_at)}</small>
      <span class="preview">${escapeHTML(chat.preview)}</span>
      ${chat.due ? '<b>' + planLabel(chat) + '</b>' : ''}
    </button>`).join('');
  area.innerHTML = (rows || '<p>Suhbat topilmadi.</p>') + `
    <div class="row">
      <button type="button" id="prevChats" ${offset ? '' : 'hidden'}>Oldingi</button>
      <button type="button" id="nextChats" ${data.more ? '' : 'hidden'}>Keyingi</button>
    </div>`;
  $('#prevChats').onclick = () => run(form, () => listChats(Math.max(0, offset - data.limit)));
  $('#nextChats').onclick = () => run(form, () => listChats(offset + data.limit));
  area.querySelectorAll('[data-chat]').forEach(button => {
    button.onclick = () => run(form, () => showThread(button.dataset.chat));
  });
  dialog.scrollTop = 0;
}

async function showThread(uid) {
  const path = projectPath(wizard.project) + '/chats/' + uid;
  const {chat, items, more} = await api(path);
  $('#archive .leadTools').hidden = true;
  $('#submit').textContent = 'Yangilash';
  wizard.submit = () => showThread(uid);
  $('#chatRows').innerHTML = `
    <div class="row chatHeader">
      <button type="button" id="toChats">← Ro‘yxat</button>
      <div><strong>${escapeHTML(chat.name)}</strong>
      <small>${chat.username ? '@' + escapeHTML(chat.username) + ' · ' : ''}ID ${uid}</small></div>
    </div>
    ${chat.due ? planBox(chat) : ''}
    <div id="timeline" tabindex="0" aria-label="Xabarlar">
      <button id="earlier" type="button" ${more ? '' : 'hidden'}>Avvalgi xabarlar</button>
      ${items.map(bubble).join('')}
    </div>`;
  $('#toChats').onclick = () => run(form, () => {
    $('#archive .leadTools').hidden = false;
    $('#submit').textContent = 'Qidirish';
    wizard.submit = () => listChats(0);
    return listChats(wizard.offset);
  });
  if ($('#cancelPlan')) $('#cancelPlan').onclick = () => run(form, async () => {
    await api(path + '/followup', null, 'DELETE');
    await showThread(uid);
  });
  const timeline = $('#timeline');
  timeline.scrollTop = timeline.scrollHeight;
  $('#earlier').onclick = () => run(form, () => loadEarlier(path, timeline));
}

function planBox(chat) {
  const label = chat.state === 'uncertain' ? 'Belgini olib tashlash' : 'Rejani bekor qilish';
  return `<div class="schedule"><strong>${planLabel(chat)}</strong>
    <small>${escapeHTML(chat.planned)}</small>
    ${chat.state === 'sending' ? '' : '<button type="button" id="cancelPlan">' + label + '</button>'}
    </div>`;
}

async function loadEarlier(path, timeline) {
  const cursor = timeline.querySelector('[data-message]').dataset.message;
  const {items, more} = await api(path + '?before=' + cursor);
  const previous = timeline.scrollHeight;
  $('#earlier').insertAdjacentHTML('afterend', items.map(bubble).join(''));
  $('#earlier').hidden = !more;
  timeline.scrollTop += timeline.scrollHeight - previous;
}

function bubble(item) {
  const outgoing = item.role === 'assistant';
  const labels = {voice:'Ovoz', photo:'Rasm', document:'Hujjat', contact:'Kontakt',
    relay:'Direktor topshirig‘i', followup:'Qayta aloqa', error:'Fayl xatosi'};
  const author = outgoing ? 'AI' : item.kind === 'director' ? 'Direktor' : 'Mijoz';
  const title = [author, labels[item.kind], chatTime(item.sent_at)].filter(Boolean).join(' · ');
  return `<div class="bubble ${outgoing ? 'outgoing' : ''}" data-message="${item.id}">
    <small>${title}</small><div dir="auto">${escapeHTML(item.body)}</div></div>`;
}
