'use strict';

const $ = selector => document.querySelector(selector);
const dialog = $('dialog');
const form = $('#editor');
const icons = {
  plane:'M3 10 21 3l-4 18-6-6-4 3 1-5z M8 13l8-6-5 8',
  trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
  refresh:'M20 5v6h-6M4 19v-6h6M4 9a8 8 0 0 1 15-1l1 3M4 13l1 3a8 8 0 0 0 15-1',
  user:'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21a8 8 0 0 1 16 0',
  lock:'M6 10h12v11H6z M8 10V7a4 4 0 0 1 8 0v3m-4 5v2',
  eye:'M2 12Q12 -4 22 12Q12 28 2 12M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  next:'M4 12h16m-7-7 7 7-7 7', plus:'M12 4v16M4 12h16',
  grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  spark:'M10 4q1 8 9 9-8 1-9 9-1-8-9-9 8-1 9-9M19 2v6m-3-3h6',
  close:'M6 6l12 12M6 18 18 6', exit:'M10 4H4v16h6M9 12h12m-5-5 5 5-5 5',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
  file:'M5 2h9l5 5v15H5z M14 2v6h5M9 12h6m-6 4h6',
  edit:'M4 16 17 3l4 4L8 20l-5 1zM14 6l4 4',
  pause:'M8 5v14m8-14v14', play:'M6 4v16l13-8z',
  people:'M15 20v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M12 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M16 4a4 4 0 0 1 0 7m2 3q4 1 4 6',
  chart:'M3 3v18h18M8 16v-4m5 4V6m5 10V9',
  chat:'M3 4h18v13H9l-6 4z M7 9h10M7 13h5',
};
function icon(key) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[key]}"/></svg>`;
}
document.querySelectorAll('[data-icon]').forEach(el => el.innerHTML = icon(el.dataset.icon));
const escapeHTML = value => String(value).replace(/[&<>"']/g, char => `&#${char.charCodeAt(0)};`);
const names = {active:'Faol', paused:'Pauzada', offline:'Ulanmagan'};
const examples = {
  'Do‘kon':'Siz do‘konning savdo yordamchisisiz. Mahsulot tanlashga yordam bering. Narx, mavjudlik va yetkazish shartlarini bazadan tekshiring.',
  'Klinika':'Siz klinika administratorisiz. Xizmatlar, qabul vaqtlari va manzilni tushuntiring. Tashxis qo‘ymang. Qabulni tasdiqlash uchun registraturaga yo‘naltiring.',
  'Xizmat':'Siz mijozlar bilan ishlovchi yordamchisiz. Ehtiyojni aniqlang, mos xizmat va shartlarini tushuntiring. Noma’lum savollarni administratorga yo‘naltiring.'
};
const MAX_BYTES = 2 * 1024 * 1024;
const POLL_MS = 20000;
const NOTICE_MS = 4500;
let state, wizard, timer, busy = false, revision = 0;
function announce(text) {
  clearTimeout(timer);
  $('#notice').textContent = text;
  $('#notice').hidden = false;
  timer = setTimeout(() => $('#notice').hidden = true, NOTICE_MS);
}
function showLogin() {
  revision++;
  state = wizard = null;
  dialog.close();
  if ($('#telegram').open) closeTelegram();
  $('#fields').replaceChildren();
  $('#list').replaceChildren();
  $('#policy').reset();
  $('#models').replaceChildren();
  $('#catalog').replaceChildren();
  $('#catalog').hidden = true;
  $('#password').type = 'password';
  $('#reveal').ariaLabel = 'Parolni ko‘rsatish';
  $('#workspace').hidden = $('#loading').hidden = true;
  $('#login').hidden = false;
  $('#password').focus();
}
async function api(path, data, method = data ? 'POST' : 'GET', ticket = '') {
  const headers = {'X-Panel':'1','Content-Type':'application/json'};
  if (ticket) headers.Ticket = ticket;
  const response = await fetch(path, {method, headers, body:data ? JSON.stringify(data) : undefined});
  if (response.ok && path.endsWith('.xlsx')) return response.blob();
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && path !== '/login') showLogin();
    const error = new Error(result?.detail || 'Server javob bermadi. Qayta urinib ko‘ring.');
    error.status = response.status;
    throw error;
  }
  return result;
}
async function run(container, action) {
  if (busy) return;
  busy = true;
  const error = container.querySelector('.error') || $('#warning');
  error.textContent = '';
  const buttons = [...container.querySelectorAll('button, #leadBook select')];
  const submit = container.querySelector('button:focus') || container.querySelector('.primary');
  const label = submit?.innerHTML;
  buttons.forEach(button => button.disabled = true);
  if (submit && !submit.classList.contains('icon')) submit.textContent = 'Kuting…';
  try {
    await action();
  } catch (e) {
    if (e.status === 410 && wizard) {
      wizard.ticket = '';
      wizard.password = false;
      renderStep(1);
    }
    error.textContent = e instanceof TypeError ? 'Server bilan aloqa uzildi. Qayta urinib ko‘ring.' : e.message;
  } finally {
    buttons.forEach(button => button.disabled = false);
    if (submit?.textContent === 'Kuting…') submit.innerHTML = label;
    busy = false;
  }
}
function changePage(page) {
  $('#projects').hidden = page !== 'projects';
  $('#settings').hidden = page !== 'settings';
  document.querySelectorAll('nav button').forEach(button => {
    button.setAttribute('aria-pressed', String(button.dataset.page === page));
  });
}
function card(project) {
  const {id,name,phone,role,status,filename,answers,warning,model,reconnect} = project;
  const on = status === 'active';
  const action = reconnect ? 'Qayta ulash' : on ? 'Pauza' : 'Yoqish';
  return `<article data-id="${id}">
    <div class="row"><div><h3>${escapeHTML(name)}</h3><p>${escapeHTML(phone)}</p></div>
      <span class="status ${status}">${names[status]}</span></div>
    <p class="role">${escapeHTML(role)}</p>
    ${warning ? `<p class="error">${escapeHTML(warning)}</p>` : ''}
    <div class="info">
      <small>${icon('spark')}${escapeHTML(model || state.policy.model)}</small>
      <small>${icon('file')}${escapeHTML(filename || 'Baza yuklanmagan')}</small>
      <small>${icon('chat')}${answers} ta javob</small>
    </div>
    <button class="telegramLaunch" data-action="telegram" ${on ? '' : 'disabled'}>
      ${icon('plane')}${on ? 'Telegramni boshqarish' : 'Telegram · loyiha faol emas'}
    </button>
    <div class="sales">
      <button data-action="leads">${icon('people')}Lidlar · ${project.leads}</button>
      <button data-action="chats">${icon("chat")}Suhbatlar</button>
      <button data-action="reports">${icon('chart')}Hisobotlar${project.director ? '<span class="enabled" aria-label="Yoqilgan"></span>' : ''}</button>
    </div>
    <div class="actions">
      <button data-action="power">${icon(on ? 'pause':'play')}${action}</button>
      <button data-action="test">Sinash</button>
      <button data-action="edit" aria-label="Tahrirlash" title="Tahrirlash">${icon('edit')}</button>
    </div></article>`;
}
function renderList() {
  const all = state.projects;
  const count = status => all.filter(p => p.status === status).length;
  $('#counts').textContent = all.length
    ? `${all.length} ta loyiha · ${count('active')} ta faol · ${count('paused')} ta pauzada · ${count('offline')} ta ulanmagan`
    : 'Telegram yordamchilaringizni shu yerda boshqaring.';
  $('#empty').hidden = Boolean(all.length);
  $('.filters').hidden = !all.length;
  const query = $('#query').value.trim().toLowerCase();
  const filter = $('#filter').value;
  const shown = all.filter(p => (!filter || p.status === filter) &&
    (p.name.toLowerCase().includes(query) || p.phone.includes(query.replaceAll(' ',''))));
  $('#list').innerHTML = all.length && !shown.length
    ? '<p>Bu so‘rovga mos loyiha topilmadi.</p>' : shown.map(card).join('');
}
async function refresh(initial = false) {
  const request = ++revision;
  const next = await api('/panel/state');
  if (revision !== request) return;
  const changed = JSON.stringify(state) !== JSON.stringify(next);
  state = next;
  $('#login').hidden = $('#loading').hidden = true;
  $('#workspace').hidden = false;
  if (initial) {
    $('#defaultModel').value = state.policy.model;
    $('#prompt').value = state.policy.prompt;
    $('#query').value = $('#filter').value = '';
    changePage('projects');
  }
  $('#warning').textContent = state.ready ? '' :
    'Serverdagi .env faylida API_ID, API_HASH, AI_API_KEY va AI_PROVIDER=openai ni tekshirib, panelni qayta ishga tushiring.';
  $('#add').disabled = $('#start').disabled = !state.ready;
  if (changed || initial) {
    updateModels();
    renderList();
  }
}
function profileFields() {
  return `<label for="name">Loyiha nomi</label>
    <input id="name" required maxlength="64" placeholder="Masalan, Ziyo klinikasi">
    <label for="role">AI kim va qanday yordam beradi?</label>
    <textarea id="role" required rows="4" maxlength="6000" placeholder="Vazifasini yozing yoki quyidagi namunalardan tanlang."></textarea>
    <div class="templates">${Object.keys(examples).map(key => `<button type="button" data-example="${key}">${key}</button>`).join('')}</div>
    <label for="model">AI modeli · ixtiyoriy</label>
    <input id="model" list="models" maxlength="160" autocomplete="off" placeholder="Umumiy · ${escapeHTML(state.policy.model)}">`;
}
function fileFields() {
  const current = wizard.project?.filename;
  return `<label for="file">Bilim bazasi · ixtiyoriy</label>
    ${current ? `<small>Joriy fayl — ${escapeHTML(current)}</small>
    <label class="check"><input type="checkbox" id="remove"> Joriy bazani olib tashlash</label>` : ''}
    <input id="file" type="file" accept=".txt,.md,.csv,.json,.xlsx,.sqlite,.sqlite3,.db">
    <small>TXT, MD, CSV, JSON, XLSX yoki SQLite · 2 MB gacha</small>
    <small>Faqat mijozga ko‘rsatish mumkin bo‘lgan ma’lumotlarni yuklang. Savolga mos matn AI provayderiga yuboriladi.</small>`;
}
function openDialog(title, fields, button, callback) {
  $('#title').textContent = title;
  $('#fields').innerHTML = fields;
  $('#submit').textContent = button;
  $('#submit').classList.remove('red');
  $('#back').textContent = 'Bekor qilish';
  $('#steps').replaceChildren();
  $('#editor .error').textContent = '';
  wizard.submit = callback;
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
  $('#fields input:not([readonly]), #fields textarea')?.focus({preventScroll:true});
}
function loadProfile(project) {
  $('#name').value = project.name || '';
  $('#role').value = project.role || '';
  $('#model').value = project.model || '';
}
function profile() {
  if (!$('#name').value.trim() || !$('#role').value.trim()) throw new Error('Loyiha nomi va vazifasini yozing.');
  if ($('#model').value.trim() && !/^[a-zA-Z0-9_./:@+-]{1,160}$/.test($('#model').value.trim())) {
    throw new Error('Model ID sini tekshiring.');
  }
  return {name:$('#name').value.trim(), role:$('#role').value.trim(), model:$('#model').value.trim() || null};
}
function begin(project = null) {
  wizard = {step:1, project, phone:project?.phone || '', profile:{}, ticket:''};
  renderStep(1);
}
function renderStep(step) {
  wizard.step = step;
  const {project,password,phone} = wizard;
  const pages = [
    [`<label for="phone">Telegram raqami</label>
      <input id="phone" required type="tel" autocomplete="tel" placeholder="+998 90 123 45 67" maxlength="24" ${project?'readonly':''}>
      <small>O‘zingiz boshqaradigan akkaunt raqamini davlat kodi bilan kiriting.</small>`, 'Kod olish', requestCode],
    [password ? `<label for="code">Telegram ikki bosqichli paroli</label>
      <input required id="code" type="password" autocomplete="off" maxlength="256">` :
      `<label for="code">Telegram tasdiqlash kodi</label>
      <input required id="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{4,8}" maxlength="8">
      <small>${escapeHTML(phone)} raqamiga yuborilgan kodni kiriting.</small>`, 'Tasdiqlash', verify],
    [profileFields(), 'Davom etish', () => { wizard.profile = profile(); renderStep(4); }],
    [fileFields(), 'Ishga tushirish', saveProject]
  ];
  openDialog(project ? 'Qayta ulash' : 'Yangi loyiha', ...pages[step-1]);
  const labels = ['Raqam','Kod','Vazifa','Baza'].slice(0,project ? 2 : 4);
  $('#steps').innerHTML = labels.map((label,i) => `<span class="${i<step?'done':''}">${i+1}. ${label}</span>`).join('');
  if (step === 1) $('#phone').value = phone;
  if (step === 3) loadProfile(wizard.profile);
  if (step === 2 || step === 4) $('#back').textContent = 'Orqaga';
}
async function requestCode() {
  wizard.phone = $('#phone').value.replace(/[\s()-]/g,'');
  if (!/^\+[1-9]\d{6,14}$/.test(wizard.phone)) throw new Error('Raqamni +998901234567 shaklida kiriting.');
  const result = await api('/panel/begin', {phone:wizard.phone,project:wizard.project?.id});
  wizard.ticket = result.ticket;
  renderStep(2);
}
async function verify() {
  const value = $('#code').value;
  $('#code').value = '';
  const result = await api('/panel/verify', {value}, 'POST', wizard.ticket);
  wizard.password = result.step === 'password';
  if (wizard.password) return renderStep(2);
  if (result.step === 'done') return finish('Telegram qayta ulandi.');
  wizard.profile.name = result.name;
  renderStep(3);
}
function encode(file) {
  if (file.size > MAX_BYTES) throw new Error('Fayl 2 MB dan oshmasligi kerak.');
  return new Promise((resolve,reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({name:file.name, data:reader.result.split(',')[1]});
    reader.onerror = () => reject(new Error('Faylni ochib bo‘lmadi.'));
    reader.readAsDataURL(file);
  });
}
async function saveProject() {
  const key = wizard.project?.id;
  const file = $('#file').files[0];
  const data = key ? profile() : wizard.profile;
  data.file = file ? await encode(file) : null;
  data.remove = Boolean($('#remove')?.checked);
  await api(key ? `/panel/projects/${key}` : '/panel/projects', data, key?'PUT':'POST', wizard.ticket);
  $('#query').value = $('#filter').value = '';
  await finish(key ? 'O‘zgarishlar saqlandi.' : 'Loyiha ishga tushdi.');
}
async function finish(message) {
  wizard = null;
  dialog.close();
  $('#fields').replaceChildren();
  announce(message);
  await refresh().catch(() => $('#warning').textContent = 'Ro‘yxatni yangilab bo‘lmadi.');
}
function edit(project) {
  wizard = {project};
  openDialog('Loyihani tahrirlash',profileFields() + fileFields() +
    '<button type="button" class="danger" id="delete">Loyihani o‘chirish</button>', 'Saqlash', saveProject);
  loadProfile(project);
  $('#delete').onclick = () => {
    openDialog('Loyiha o‘chirilsinmi?',`<p>“${escapeHTML(project.name)}” loyihasi, sessiyasi, yozishmalari, rejalari, lidlari, Excel fayli va bilim bazasi o‘chiriladi. Bu amalni qaytarib bo‘lmaydi.</p>`,
      'O‘chirish', async () => {
        const result = await api(`/panel/projects/${project.id}`,null,'DELETE');
        await finish(result.revoked ? 'Loyiha o‘chirildi.' : 'Loyiha o‘chirildi. Telegramdagi Qurilmalar bo‘limida sessiyani ham yoping.');
      });
    $('#submit').classList.add('red');
  };
}
function testProject(project) {
  wizard = {project};
  openDialog('AI javobini sinash',`<p>${escapeHTML(project.name)} · Sinov xabari Telegramga yuborilmaydi.</p>
    <label for="question">Mijoz savoli</label><textarea id="question" rows="3" required maxlength="1200"></textarea>
    <p id="answer" aria-live="polite"></p>`, 'Sinash', async () => {
      $('#answer').textContent = '';
      const result = await api(`/panel/projects/${project.id}/test`, {text:$('#question').value});
      $('#answer').textContent = result.answer;
    });
}
async function cancel(back = false) {
  if (back && wizard.step === 4) return renderStep(3);
  if (wizard.ticket) {
    await api('/panel/cancel', {}, 'POST', wizard.ticket).catch(() => {});
    if (!wizard) return;
    wizard.ticket = '';
  }
  if (back && wizard.step === 2) return begin(wizard.project);
  dialog.close();
  $('#fields').replaceChildren();
  wizard = null;
}

$('#access').onsubmit = event => {
  event.preventDefault();
  run(event.target, async () => {
    const input = $('#password');
    const value = input.value;
    input.value = '';
    await api('/login', {value});
    await refresh(true);
  });
};
$('#reveal').onclick = () => {
  const input = $('#password');
  input.type = input.type === 'password' ? 'text':'password';
  $('#reveal').ariaLabel = input.type === 'text' ? 'Parolni yashirish':'Parolni ko‘rsatish';
};
$('#logout').onclick = () => run($('header'),async () => {
  await api('/logout',{});
  showLogin();
});
$('nav').onclick = event => {
  const button = event.target.closest('button');
  if (button) changePage(button.dataset.page);
};
function updateModels() {
  const ids = new Set([...state.models, ...Array.from($('#catalog').options, option => option.value)]);
  $('#models').replaceChildren(...Array.from(ids).filter(Boolean).map(id => new Option(id, id)));
}
$('#discover').onclick = () => run($('#policy'), async () => {
  const {models} = await api('/panel/models');
  const catalog = $('#catalog');
  catalog.replaceChildren(new Option('Modelni tanlang', ''), ...models.map(id => new Option(id, id)));
  catalog.hidden = false;
  updateModels();
  catalog.focus();
});
$('#catalog').onchange = event => {
  if (event.target.value) $('#defaultModel').value = event.target.value;
};
$('#policy').onsubmit = event => {
  event.preventDefault();
  run(event.target,async () => {
    await api('/panel/policy',{prompt:$('#prompt').value, model:$('#defaultModel').value},'PUT');
    await refresh();
    announce('AI sozlamalari saqlandi.');
  });
};
$('#add').onclick = $('#start').onclick = () => begin();
$('#query').oninput = $('#filter').onchange = renderList;
$('#list').onclick = event => {
  const button = event.target.closest('button');
  if (!button || busy) return;
  const project = state.projects.find(p => p.id === button.closest('article').dataset.id);
  if (button.dataset.action === 'telegram') return openTelegram(project);
  if (button.dataset.action === 'leads') return openLeads(project);
  if (button.dataset.action === 'chats') return openChats(project);
  if (button.dataset.action === 'reports') return openReports(project);
  if (button.dataset.action === 'edit') return edit(project);
  if (button.dataset.action === 'test') return testProject(project);
  if (project.reconnect) return begin(project);
  run($('header'),async () => {
    button.disabled = true;
    button.textContent = 'Kuting…';
    try {
      await api('/panel/projects/' + project.id + '/power?enabled=' + (project.status !== 'active'), {});
      await refresh();
    } finally { if (state) renderList(); }
  });
};
$('#fields').onclick = event => {
  const key = event.target.dataset.example;
  if (key) $('#role').value = examples[key];
};
$('#fields').onchange = event => {
  if (event.target.id === 'remove') $('#file').disabled = $('#remove').checked;
  if ($('#remove')?.checked) $('#file').value = '';
};
form.onsubmit = event => {
  event.preventDefault();
  run(form, wizard.submit);
};
$('#close').onclick = () => run(form, () => cancel());
$('#back').onclick = () => run(form, () => cancel(true));
dialog.oncancel = event => { event.preventDefault(); $('#close').click(); };
refresh(true).catch(error => {
  showLogin();
  if (error.status !== 401) $('#access .error').textContent = 'Serverga ulanib bo‘lmadi.';
});
setInterval(() => {
  if (state && !busy && !document.querySelector('dialog[open]') && !document.hidden) {
    refresh().catch(() => $('#warning').textContent = 'Serverga ulanib bo‘lmadi. Qayta urinilmoqda.');
  }
}, POLL_MS);
