'use strict';

const BLOB_TTL_MS = 60000;
const MS_PER_SECOND = 1000;
const projectPath = project => `/panel/projects/${project.id}`;

function openReports(project) {
  wizard = {project};
  const director = project.director;
  const current = director
    ? `<strong>${escapeHTML(director.label)}</strong><br>Telegram ID · ${director.uid}`
    : 'Hisobotlar o‘chirilgan';
  openDialog('Direktor hisoboti', `
    <p>${escapeHTML(project.name)}</p>
    <div class="schedule">${current}
      <small>Har kuni ${escapeHTML(state.cutoff)} · ${escapeHTML(state.zone)}<br>
      Yakshanbada haftalik, oyning oxirgi kunida oylik natijalar ham qo‘shiladi.</small></div>
    <label for="recipient">${director ? 'Yangi direktor' : 'Direktorning Telegram akkaunti'}</label>
    <input id="recipient" placeholder="@username yoki Telegram ID" required maxlength="33" autocomplete="off">
    <small>ID orqali qidirish so‘nggi 200 ta chatda ishlaydi. Direktor boshqa odamlarga xabar yuborishni ham buyura oladi.</small>
    ${director ? '<button class="danger" id="disableReports" type="button">Hisobot va buyruqlarni o‘chirish</button>' : ''}`,
    'Tekshirish', () => checkRecipient(project));
  if (director) $('#disableReports').onclick = () => run(form, async () => {
    await api(projectPath(project) + '/director', null, 'DELETE');
    await finish('Hisobot va buyruqlar o‘chirildi.');
  });
}

async function checkRecipient(project) {
  const path = projectPath(project) + '/director';
  const address = $('#recipient').value.trim();
  const {uid, label} = await api(path, {address}, 'PUT');
  openDialog('Akkauntni tasdiqlang', `
    <p>“${escapeHTML(project.name)}” loyihasining hisobotlari shu akkauntga yuboriladi.</p>
    <div class="schedule"><strong>${escapeHTML(label)}</strong><br>Telegram ID · ${uid}</div>
    <small>Bu akkaunt loyiha nomidan boshqa odamlarga xabar yuborishni buyura oladi. Masalan, @username ga «Buyurtma tayyor» deb ayt.</small>`,
    'Yoqish', async () => {
      await api(path, {address, confirm:uid}, 'PUT');
      await finish('Direktor uchun hisobotlar yoqildi.');
    });
}

function openLeads(project) {
  wizard = {project};
  openDialog('Lidlar', `
    <div id="leadBook">
      <p>${escapeHTML(project.name)} · ${escapeHTML(state.zone)}</p>
      <div class="row leadTools">
        <select id="leadFilter" aria-label="Lid holati"></select>
        <button type="button" id="reloadLeads">Yangilash</button>
      </div>
      <div id="leadRows" aria-live="polite">Yuklanmoqda…</div>
      <div id="pages" class="row" hidden>
        <button type="button" id="previous">Oldingi</button><small id="pageCount"></small>
        <button type="button" id="next">Keyingi</button>
      </div>
    </div>`, 'Excelni yuklash', () => download(project));
  $('#back').textContent = 'Yopish';
  const load = (offset = 0) => run(form, () => loadPage(project, offset));
  $('#leadFilter').onchange = $('#reloadLeads').onclick = () => load();
  $('#leadRows').onchange = event => run(form, () => changeStatus(project, event.target));
  load();
}

async function changeStatus(project, select) {
  const status = select.value;
  try {
    await api(`${projectPath(project)}/leads/${select.dataset.uid}?status=${status}`, {}, 'PUT');
  } catch (error) {
    select.value = select.dataset.saved;
    throw error;
  }
  select.dataset.saved = status;
  await loadPage(project, wizard.offset);
  document.querySelector(`[data-uid="${select.dataset.uid}"]`)?.focus();
}

async function loadPage(project, offset) {
  const filter = $('#leadFilter');
  const status = filter.value;
  const query = `?offset=${offset}${status ? '&status=' + status : ''}`;
  const {items, labels, counts, limit} = await api(projectPath(project) + '/leads' + query)
    .catch(error => {
      if ($('#leadRows')) {
        $('#leadRows').textContent = 'Ro‘yxatni olish uchun “Yangilash” tugmasini bosing.';
        $('#pages').hidden = true;
      }
      throw error;
    });
  const total = Object.values(counts).reduce((sum, n) => sum + n, 0);
  const count = status ? counts[status] || 0 : total;
  if (!items.length && offset) return loadPage(project, Math.max(0, offset - limit));
  wizard.offset = offset;
  filter.replaceChildren(new Option(`Barchasi · ${total}`, ''), ...Object.entries(labels)
    .map(([key,label]) => new Option(`${label} · ${counts[key] || 0}`, key)));
  filter.value = status;
  const empty = total ? 'Bu holatdagi lidlar yo‘q.' :
    'Hozircha lid yo‘q. Mijoz narx, buyurtma yoki qabul haqida yozganda shu yerda ko‘rinadi.';
  const time = new Intl.DateTimeFormat('uz-UZ', {dateStyle:'short',timeStyle:'short',timeZone:state.zone});
  $('#leadRows').innerHTML = items.length ? items.map(row => leadRow(row, labels, time)).join('') : `<p>${empty}</p>`;
  $('#pages').hidden = count <= limit;
  $('#pageCount').textContent = `${offset + 1}–${offset + items.length} / ${count}`;
  $('#previous').hidden = !offset;
  $('#next').hidden = offset + limit >= count;
  $('#previous').onclick = () => run(form, () => loadPage(project, offset - limit));
  $('#next').onclick = () => run(form, () => loadPage(project, offset + limit));
}

function leadRow(row, labels, time) {
  const title = escapeHTML(row.name || 'Telegram ID ' + row.uid);
  const contact = [row.username ? '@' + row.username : 'ID ' + row.uid, row.phone].filter(Boolean).join(' · ');
  const options = Object.entries(labels).map(([key,label]) =>
    `<option value="${key}" ${row.status === key ? 'selected' : ''}>${escapeHTML(label)}</option>`);
  return `<div class="leadRow">
    <div><strong>${title}</strong><small>${escapeHTML(contact)}</small></div>
    <div>${row.hot_since !== null ? '<b class="hot">Yuqori</b>' : ''}${escapeHTML(row.reason)}
      <small>${time.format(row.updated * MS_PER_SECOND)}</small></div>
    <select data-uid="${row.uid}" data-saved="${row.status}" aria-label="${title} holati">${options.join('')}</select>
  </div>`;
}

async function download(project) {
  const file = await api(projectPath(project) + '/leads.xlsx');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(file);
  link.download = `${project.name} — barcha lidlar.xlsx`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), BLOB_TTL_MS);
}
