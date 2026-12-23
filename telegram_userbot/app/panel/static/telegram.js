'use strict';

let telegramSession = null;
const MINUTES_PER_DAY = 24 * 60;

function dailySummary(times) {
  return 'Kuniga ' + times.length + ' marta · ' + times.slice(0, 4).join(', ') +
    (times.length > 4 ? ' …' : '');
}

function bindPostTimes(plan) {
  const list = $('#tgTimes');
  const count = $('#tgCount');
  const add = $('#tgAddTime');
  const history = new Map(plan.slots.map(slot => [slot.clock, slot]));
  const update = times => {
    count.value = times.length;
    add.disabled = times.length >= MINUTES_PER_DAY;
    list.innerHTML = times.map((time, i) => {
      const slot = history.get(time);
      const result = slot?.attempted ? [slot.attempted, slot.status].join(' · ') : '';
      return `<div class="tgSlot">
        <label>${i + 1}-post<input type="time" required value="${escapeHTML(time)}"></label>
        <button type="button" data-index="${i}" aria-label="${i + 1}-vaqtni olib tashlash"
          ${times.length === 1 ? 'disabled' : ''}>${icon('trash')}</button>
        <small>${escapeHTML(result)}</small></div>`;
    }).join('');
  };
  const values = () => Array.from(list.querySelectorAll('input'), input => input.value);
  count.max = MINUTES_PER_DAY;
  count.onchange = () => {
    if (!count.checkValidity()) return;
    const current = values();
    update(Array.from({length:count.valueAsNumber}, (_, i) => current[i] || ''));
  };
  add.onclick = () => {
    update([...values(), '']);
    list.lastElementChild.querySelector('input').focus();
  };
  list.onclick = event => {
    const button = event.target.closest('[data-index]');
    if (button) update(values().filter((_, i) => i !== Number(button.dataset.index)));
  };
  list.oninput = event => event.target.closest('.tgSlot').querySelector('small').textContent = '';
  update(plan.times);
}

function closeTelegram() {
  telegramSession = null;
  $('#tgConfirm').close();
  $('#telegram').close();
  for (const id of ['tgAccount','tgBody','tgStatus','tgPreview','tgExpiry']) $('#' + id).replaceChildren();
}

function openTelegram(project) {
  const session = new TelegramPanel(project);
  telegramSession = session;
  $('#tgAccount').textContent = project.name + ' · ' + project.phone;
  $('#telegram').showModal();
  session.run(() => session.view('chats'));
}

class TelegramPanel {
  constructor(project) {
    this.endpoint = projectPath(project) + '/telegram';
    this.page = 1;
    this.drafts = new Map();
    this.posts = new Set();
    this.peer = null;
    this.section = '';
    this.pending = false;
  }

  request(action, fields = {}) {
    return api(this.endpoint, {action, ...fields});
  }

  status(text, failure = false) {
    const line = $('#tgStatus');
    line.classList.toggle('error', failure);
    line.textContent = text;
  }

  async run(task) {
    if (this.pending) return;
    this.pending = true;
    const area = $('#tgBody');
    const focused = document.activeElement;
    area.inert = $('#tgTabs').inert = true;
    $('#tgClose').disabled = true;
    $('#telegram').setAttribute('aria-busy','true');
    this.status('Kuting…');
    try {
      const result = await task();
      if (telegramSession === this) this.status(result || '');
    } catch (error) {
      if (telegramSession === this) {
        this.status(error instanceof TypeError ? 'Aloqa uzildi. Takrorlashdan oldin Telegramni tekshiring.' : error.message, true);
      }
    } finally {
      this.pending = false;
      area.inert = $('#tgTabs').inert = false;
      $('#tgClose').disabled = false;
      $('#telegram').removeAttribute('aria-busy');
      if (telegramSession === this) {
        const target = focused?.getClientRects().length ? focused : $('#tgSend textarea') || $('#tgTabs [aria-pressed=true]');
        target?.focus({preventScroll:true});
      }
    }
  }

  async view(section) {
    this.section = section;
    this.peer = null;
    $('#tgTabs').querySelectorAll('button').forEach(button =>
      button.setAttribute('aria-pressed', String(button.dataset.view === section)));
    const area = $('#tgBody');
    area.replaceChildren();
    if (section === 'create') return this.creation(area);
    if (section === 'profile') return this.profile(area);
    const chats = section === 'chats';
    area.innerHTML = `<div class="tgSplit">
      <section id="tgDirectory">
        ${chats ? `<form id="tgLookup" class="row">
          <input required aria-label="Telegram manzili" maxlength="33" placeholder="@username yoki ID">
          <button aria-label="Chatni ochish">${icon('search')}</button>
        </form>` : '<h3>Kontaktlar</h3>'}
        <div id="tgList"></div><div class="row" id="tgPager"></div>
      </section>
      <section id="tgDetail"></section>
    </div>`;
    if (chats) {
      $('#tgDetail').innerHTML = `<div class="tgBlank">${icon('plane')}<h3>Suhbatni tanlang</h3>
        <p>Shaxsiy chat, guruh yoki kanalni ro‘yxatdan tanlang yoki manzilini yozing.</p></div>`;
      $('#tgLookup').onsubmit = e => {
        e.preventDefault();
        this.run(() => this.history(e.target.querySelector('input').value.trim()));
      };
    } else this.addContact();
    await this.directory(1);
  }

  async directory(page) {
    const {items, more} = await this.request(this.section, {page});
    this.page = page;
    const contacts = this.section === 'contacts';
    const list = $('#tgList');
    list.innerHTML = items.map(item => `<div class="tgEntry">
      <button data-peer="${item.id}" aria-pressed="${item.id === this.peer?.id}">
        <span class="tgAvatar">${icon(item.kind === 'Kanal' ? 'plane' : item.kind === 'Guruh' ? 'people' : 'user')}</span>
        <span><bdi>${escapeHTML(item.name)}</bdi><small>${item.kind} · <span data-ai>${item.ai ? "AI faol" : "AI o‘chiq"}</span> · ${this.handle(item)}</small></span>
      </button>
      ${contacts ? `<button class="icon tgRemove" data-remove="${item.id}" aria-label="${escapeHTML(item.name)} kontaktini o‘chirish">${icon('trash')}</button>` : ''}
    </div>`).join('') || '<p>Bu sahifada yozuv yo‘q.</p>';
    list.onclick = e => {
      const button = e.target.closest('button');
      if (!button) return;
      const {remove, peer} = button.dataset;
      if (remove) this.run(() => this.remove('remove', {peer:remove}));
      else this.run(() => this.history(peer));
    };
    $('#tgPager').innerHTML = `<button data-page="${page-1}" ${page === 1 ? 'disabled' : ''}>Oldingi</button>
      <span>${page}</span><button data-page="${page+1}" ${more ? '' : 'disabled'}>Keyingi</button>`;
    $('#tgPager').onclick = e => {
      if (e.target.dataset.page) this.run(() => this.directory(Number(e.target.dataset.page)));
    };
    list.scrollTop = 0;
  }

  handle(peer) {
    return peer.username ? '@' + escapeHTML(peer.username) : peer.id;
  }

  async history(address, before = 0) {
    const {peer, items, more} = await this.request('messages', {address, before});
    if (!before) this.chat(peer);
    const feed = $('#tgFeed');
    const height = feed.scrollHeight;
    $('#tgOlder')?.remove();
    const rows = items.reverse().map(msg => `<div class="bubble ${msg.out ? 'outgoing' : ''}">
      <div class="row"><small>${msg.out ? 'Siz' : escapeHTML(msg.author || peer.name)} · ${chatTime(msg.date)} · #${msg.id}</small>
        <button class="icon tgRemove" data-delete="${msg.id}" aria-label="${msg.id}-xabarni o‘chirish">${icon('trash')}</button></div>
      <div dir="auto">${escapeHTML(msg.text)}</div></div>`).join('');
    feed.insertAdjacentHTML('afterbegin', rows || (before ? '' : '<p>Hozircha xabar yo‘q.</p>'));
    if (more && items.length) {
      feed.insertAdjacentHTML('afterbegin','<button id="tgOlder">Avvalgi xabarlar</button>');
      $('#tgOlder').onclick = () => this.run(() => this.history(peer.id, items[0].id));
    }
    feed.scrollTop = before ? feed.scrollHeight - height : feed.scrollHeight;
  }

  chat(peer) {
    this.peer = peer;
    const contacts = this.section === 'contacts';
    $('#tgBody .tgSplit').classList.add('tgSelected');
    $('#tgList').querySelectorAll('[data-peer]').forEach(button =>
      button.setAttribute('aria-pressed', String(button.dataset.peer === peer.id)));
    $('#tgDetail').innerHTML = `<div class="row tgPeer">
      <button id="tgReturn" ${contacts ? '' : 'class="tgMobile"'}>Orqaga</button>
      <div><h3><bdi>${escapeHTML(peer.name)}</bdi></h3><small>${peer.kind} · ID ${peer.id}</small></div>
      <button class="icon" id="tgRefresh" aria-label="Yangilash">${icon('refresh')}</button>
    </div><div id="tgAI" class="row">
      <button id="tgToggle" type="button"></button>
      <small id="tgHint"></small>
      <button id="tgDraft" type="button" hidden>Post tayyorlash</button>
    </div><details id="tgPlan" hidden></details><div id="tgFeed" tabindex="0" aria-label="Telegram xabarlari"></div>
    <form id="tgSend" class="row">
      <textarea required rows="2" maxlength="4096" aria-label="Xabar matni" placeholder="${peer.kind === 'Kanal' ? 'Kanalga post yozing' : 'Xabar yozing'}"></textarea>
      <button class="primary" aria-label="Yuborish">${icon('plane')}</button>
    </form>`;
    this.aiControls(peer);
    this.bindChat(peer, contacts);
  }

  bindChat(peer, contacts) {
    $('#tgReturn').onclick = () => {
      $('#tgBody .tgSplit').classList.remove('tgSelected');
      const selected = $('#tgList [aria-pressed=true]');
      if (contacts) this.addContact();
      selected?.focus();
    };
    $('#tgRefresh').onclick = () => this.run(() => this.history(peer.id));
    $('#tgFeed').onclick = e => {
      const id = e.target.closest('button')?.dataset.delete;
      if (id) this.run(() => this.remove('delete', {peer:peer.id, message:Number(id)}));
    };
    const input = $('#tgSend textarea');
    input.value = this.drafts.get(peer.id) || '';
    input.oninput = () => {
      this.drafts.set(peer.id, input.value);
      if (!input.value && this.posts.delete(peer.id)) this.aiControls(peer);
    };
    $('#tgSend').onsubmit = e => {
      e.preventDefault();
      this.run(() => this.send(peer, input));
    };
  }

  aiControls(peer) {
    const marker = $('#tgList [aria-pressed=true] [data-ai]');
    if (marker) marker.textContent = peer.ai ? 'AI faol' : 'AI o‘chiq';
    const toggle = $('#tgToggle');
    const channel = peer.kind === 'Kanal';
    toggle.setAttribute('aria-pressed', String(peer.ai));
    toggle.textContent = peer.ai ? 'AI yoqilgan' : 'AI o‘chiq';
    if (channel) this.planControls(peer);
    $('#tgHint').textContent = channel ? 'Qo‘lda yoki jadval bo‘yicha'
      : peer.kind === 'Guruh' ? 'Barcha mos matnlarga javob beradi.' : 'Avtojavob va eslatmalar';
    toggle.onclick = () => this.run(async () => {
      const result = await this.request('permission', {peer:peer.id, enabled:!peer.ai});
      peer.ai = result.enabled;
      if (channel && !peer.ai) peer.plan.active = false;
      this.aiControls(peer);
      return peer.ai ? 'AI yoqildi.' : 'AI o‘chirildi.';
    });
    $('#tgDraft').hidden = !channel || !peer.ai;
    $('#tgDraft').onclick = () => this.run(() => this.draft(peer));
    const input = $('#tgSend textarea');
    input.placeholder = channel && peer.ai ? 'Post mavzusi va faktlarni yozing'
      : channel ? 'Kanalga post yozing' : 'Xabar yozing';
    input.rows = this.posts.has(peer.id) ? 5 : 2;
    $('#tgSend button').disabled = this.posts.has(peer.id) && !peer.ai;
  }

  planControls(peer) {
    const box = $('#tgPlan');
    box.hidden = !peer.ai;
    const plan = peer.plan;
    box.innerHTML = `<summary>Avtopost · ${plan.active ? escapeHTML(dailySummary(plan.times)) : 'o‘chiq'}</summary>
      <form id="tgSchedule">
        <label>Kanal mavzusi<input id="tgTopic" maxlength="240" placeholder="Masalan, robototexnika va yangi ixtirolar"></label>
        <div class="tgWhen"><label>Qidiruv manbasi<select id="tgSource">
          <option value="wiki">Wikipedia</option><option value="general">Internet</option>
          <option value="news">Eng yangi xabarlar</option></select></label>
          <label>Kunlik postlar soni<input type="number" id="tgCount" min="1" required></label></div>
        <div class="row"><b>Post vaqtlari · ${escapeHTML(state.zone)}</b>
          <button type="button" id="tgAddTime">+ Vaqt qo‘shish</button></div>
        <div id="tgTimes" class="tgWhen"></div>
        <small>${peer.web ? 'Tavily limiti tugasa, ochiq RSS manbalari ishlatiladi.' :
          'Internet va yangiliklar ochiq RSS manbalaridan qidiriladi.'} Eng yangi xabarlar uchun oxirgi 7 kun tekshiriladi.</small>
        <small>Avtopost maqola rasmini matn bilan yuboradi. Mos rasm topilmasa, faqat matn chiqadi.</small>
        <label class="check"><input type="checkbox" id="tgAuto"> Har kuni tasdiqsiz joylash</label>
        <div class="row"><button id="tgTrial" type="button">Qidirib sinash</button>
          <button class="primary">Saqlash</button></div>
      </form>`;
    $('#tgTopic').value = plan.topic;
    bindPostTimes(plan);
    $('#tgSource').value = plan.mode;
    $('#tgAuto').checked = plan.active;
    $('#tgTrial').onclick = () => this.run(() => this.schedule(peer, true));
    $('#tgSchedule').onsubmit = event => {
      event.preventDefault();
      this.run(() => this.schedule(peer, false));
    };
  }

  async schedule(peer, preview) {
    const fields = {peer:peer.id, topic:$('#tgTopic').value.trim(), mode:$('#tgSource').value,
      active:$('#tgAuto').checked, times:Array.from(document.querySelectorAll('#tgTimes input'), el => el.value)};
    if (fields.times.some(time => !time)) throw new Error('Har bir post vaqtini kiriting.');
    if (new Set(fields.times).size !== fields.times.length) throw new Error('Post vaqtlari takrorlanmasin.');
    if (preview) {
      const input = $('#tgSend textarea');
      if (input.value && !window.confirm('Hozirgi qoralama almashtirilsinmi?')) return;
      const {text} = await this.request('research', fields);
      this.posts.add(peer.id);
      this.drafts.set(peer.id, text);
      input.value = text;
      input.rows = 5;
      $('#tgPlan').open = false;
      input.scrollIntoView({block:'nearest'});
      return 'Sinov qoralamasi tayyor. Post yuborilmadi. Jadvalni alohida saqlang.';
    }
    peer.plan = await this.request('schedule', fields);
    this.planControls(peer);
    $('#tgPlan').open = false;
    return peer.plan.active ? dailySummary(peer.plan.times) : 'Avtopost o‘chiq.';
  }

  async draft(peer) {
    const input = $('#tgSend textarea');
    const topic = input.value.trim();
    if (!topic) throw new Error('Avval pastga post mavzusini yozing.');
    const {text} = await this.request('draft', {peer:peer.id, text:topic});
    this.posts.add(peer.id);
    this.drafts.set(peer.id, text);
    input.value = text;
    this.aiControls(peer);
    return 'Qoralama tayyor. Matnni tekshiring va yuborish tugmasini bosing.';
  }

  async send(peer, input) {
    const text = input.value.trim();
    if (!text) throw new Error('Xabar matnini yozing.');
    if (text.length > input.maxLength) throw new Error('Matnni 4096 belgigacha qisqartiring.');
    if (peer.kind === 'Kanal' && !window.confirm(peer.name + ' kanaliga joylansinmi?\n\n' + text)) return;
    const action = this.posts.has(peer.id) ? 'publish' : 'send';
    const {notice} = await this.request(action, {peer:peer.id, text});
    this.posts.delete(peer.id);
    input.value = '';
    this.drafts.delete(peer.id);
    return this.updated(notice, () => this.history(peer.id));
  }

  async updated(notice, reload) {
    try { await reload(); }
    catch { return notice + ' · Ro‘yxatni qayta oching.'; }
    return notice;
  }

  async remove(action, fields) {
    const {prompt, token, seconds} = await this.request(action, fields);
    const confirm = $('#tgConfirm');
    $('#tgPreview').textContent = prompt;
    $('#tgExpiry').textContent = $('#tgAccount').textContent + ' · Tasdiqlash uchun ' + seconds + ' soniya';
    const accepted = await new Promise(resolve => {
      confirm.onclose = () => resolve(confirm.returnValue === 'yes');
      confirm.returnValue = '';
      $('#tgCancel').onclick = () => confirm.close('no');
      $('#tgAccept').onclick = () => confirm.close('yes');
      confirm.showModal();
    });
    if (telegramSession !== this) return;
    const {notice} = await this.request(accepted ? 'confirm' : 'cancel', {token});
    if (!accepted) return notice;
    if (action === 'delete') return this.updated(notice, () => this.history(fields.peer));
    if (this.peer?.id === fields.peer) this.addContact();
    return this.updated(notice, () => this.directory(this.page));
  }

  addContact() {
    this.peer = null;
    $('#tgList [aria-pressed=true]')?.setAttribute('aria-pressed','false');
    $('#tgDetail').innerHTML = `<form class="tgForm" id="tgNewContact">
      <h3>Kontakt qo‘shish</h3><p>Kontaktni tanlab, unga xabar yozishingiz mumkin.</p>
      <label for="tgAddress">Telegram manzili</label>
      <input id="tgAddress" required maxlength="33" placeholder="@username yoki ID">
      <label for="tgName">Kontakt ismi</label><input id="tgName" required maxlength="64">
      <button class="primary wide">${icon('plus')}Qo‘shish</button>
    </form>`;
    $('#tgNewContact').onsubmit = e => {
      e.preventDefault();
      this.run(async () => {
        const {notice} = await this.request('add', {address:$('#tgAddress').value, name:$('#tgName').value});
        e.target.reset();
        return this.updated(notice, () => this.directory(1));
      });
    };
  }

  creation(area) {
    area.innerHTML = `<form class="tgForm" id="tgNew">
      <h3>Guruh yoki kanal yaratish</h3>
      <p>Yangi guruh yoki kanal yopiq bo‘ladi.</p>
      <label for="tgKind">Turi</label>
      <select id="tgKind"><option value="group">Guruh</option><option value="channel">Kanal</option></select>
      <label for="tgName">Nomi</label><input id="tgName" required maxlength="128">
      <button class="primary wide">${icon('plus')}Yaratish</button>
    </form>`;
    $('#tgNew').onsubmit = e => {
      e.preventDefault();
      this.run(async () => {
        const {notice} = await this.request($('#tgKind').value, {title:$('#tgName').value});
        $('#tgName').value = '';
        return notice;
      });
    };
  }

  async profile(area) {
    const data = await this.request('profile');
    area.innerHTML = `<div class="tgProfile">
      <form class="tgForm" id="tgRename"><h3>Profil nomi</h3>
        <p>${data.username ? '@'+escapeHTML(data.username) : 'Telegram akkaunti'}</p>
        <label for="tgFirst">Ism</label><input id="tgFirst" required maxlength="64">
        <label for="tgLast">Familiya · ixtiyoriy</label><input id="tgLast" maxlength="64">
        <button class="primary wide">Saqlash</button>
      </form>
      <form class="tgForm" id="tgPhoto"><h3>Profil rasmi</h3>
        <p>JPEG yoki PNG · 2 MB gacha. Markazidan kvadrat qilib kesiladi.</p>
        <canvas hidden width="144" height="144" aria-label="Yangi profil rasmi"></canvas>
        <label for="tgFile">Yangi rasm</label>
        <input type="file" id="tgFile" required accept="image/jpeg,image/png">
        <button class="primary wide">Rasmni o‘rnatish</button>
      </form></div>`;
    $('#tgFirst').value = data.first;
    $('#tgLast').value = data.last;
    $('#tgRename').onsubmit = e => {
      e.preventDefault();
      this.run(async () => (await this.request('name', {first:$('#tgFirst').value, last:$('#tgLast').value})).notice);
    };
    $('#tgFile').onchange = e => this.run(() => this.preview(e.target));
    $('#tgPhoto').onsubmit = e => {
      e.preventDefault();
      this.run(async () => {
        const {data} = await encode($('#tgFile').files[0]);
        const {notice} = await this.request('photo', {data});
        e.target.reset();
        $('#tgPhoto canvas').hidden = true;
        return notice;
      });
    };
  }

  async preview(input) {
    const canvas = $('#tgPhoto canvas');
    canvas.hidden = true;
    const file = input.files[0];
    if (!file) return;
    if (file.size > MAX_BYTES || !['image/png','image/jpeg'].includes(file.type)) {
      input.value = '';
      throw new Error('2 MB gacha JPEG yoki PNG fayl tanlang.');
    }
    try {
      const image = await createImageBitmap(file);
      const side = Math.min(image.width, image.height);
      const context = canvas.getContext('2d');
      context.clearRect(0, 0, canvas.width, canvas.height);
      context.drawImage(image, (image.width-side)/2, (image.height-side)/2,
        side, side, 0, 0, canvas.width, canvas.height);
      image.close();
      canvas.hidden = false;
    } catch {
      input.value = '';
      throw new Error('Rasmni ochib bo‘lmadi.');
    }
  }
}

$('#tgTabs').onclick = e => {
  const section = e.target.closest('button')?.dataset.view;
  if (section) telegramSession.run(() => telegramSession.view(section));
};
$('#tgClose').onclick = () => { if (!telegramSession?.pending) closeTelegram(); };
$('#telegram').oncancel = e => { e.preventDefault(); $('#tgClose').click(); };
