'use strict';

const CUSTOM_TRAIT_STORAGE = 'mtu-pack-editor.custom-traits.v1';
let customTraitLibrary = [];
try {
  const saved = JSON.parse(localStorage.getItem(CUSTOM_TRAIT_STORAGE) || '[]');
  if (Array.isArray(saved)) customTraitLibrary = saved.filter(t => t?.key && t?.name && Array.isArray(t.effects));
} catch (e) { console.warn('커스텀 칭호 복원 실패', e); }
const customTraitDrafts = { edit: [], source: [] };
// Import requested traits once, keeping subsequent user edits and deselections.
function importCustomTraitPresets() {
  const obsolete = 'hby_custom_trait_gogukcheon';
  customTraitLibrary = customTraitLibrary.filter(t => t.key !== obsolete);
  for (const item of state.queue) {
    if (item.payload?.customTraits) item.payload.customTraits = item.payload.customTraits.filter(t => t.key !== obsolete);
  }
  localStorage.setItem(CUSTOM_TRAIT_STORAGE, JSON.stringify(customTraitLibrary));

for (const preset of (typeof CUSTOM_TRAIT_PRESETS === 'undefined' ? [] : CUSTOM_TRAIT_PRESETS)) {
  if (!customTraitLibrary.some(t => t.key === preset.trait.key)) customTraitLibrary.push(structuredClone(preset.trait));
  const marker = CUSTOM_TRAIT_STORAGE+'.assigned.'+preset.template+'.'+preset.trait.key;
  if (localStorage.getItem(marker)) continue;
  let assigned = false;
  state.queue.forEach((item,index) => {
    const p = item.payload;
    if (!p) return;
    const target = item.kind === 'patch_character' ? p.targetKey : item.kind === 'clone_character'
      ? `hby_template_${queueWorkSlug(item,index,p.sourceKeys?.base || p.newName)}_${queueWorkNumber(item,index)}` : '';
    if (target !== preset.template) return;
    p.customTraits ||= [];
    if (!p.customTraits.some(t => t.key === preset.trait.key)) p.customTraits.push(structuredClone(customTraitLibrary.find(t => t.key === preset.trait.key)));
    assigned = true;
  });
  if (assigned && persistWorkQueue()) localStorage.setItem(marker,'1');
}
renderCustomTraits();
}
let customTraitCatalog = [];
let customTraitEditing = null;
let customTraitPrefix = 'edit';
let customTraitEffects = [];

function customTraitSelection(prefix) {
  return JSON.parse(JSON.stringify(customTraitDrafts[prefix] || []));
}

function restoreCustomTraits(prefix, traits) {
  customTraitDrafts[prefix] = JSON.parse(JSON.stringify(traits));
  renderCustomTraits();
}

function renderCustomTraits() {
  for (const prefix of ['edit', 'source']) {
    const box = document.getElementById(prefix+'CustomTraits');
    if (!box) continue;
    box.replaceChildren();
    const options = new Map(customTraitLibrary.map(t => [t.key, t]));
    for (const trait of customTraitDrafts[prefix]) options.set(trait.key, trait);
    if (!options.size) {
      const empty = document.createElement('p'); empty.className = 'trait-empty';
      empty.textContent = '아직 만든 칭호이 없습니다. 칭호을 만들어 이 장수에게 부여해 보세요.'; box.append(empty);
    }
    for (const trait of options.values()) {
      const row = document.createElement('div');
      row.className = 'custom-trait-card';
      const label = document.createElement('label');
      const check = document.createElement('input'); check.type = 'checkbox';
      check.checked = customTraitDrafts[prefix].some(t => t.key === trait.key);
      row.classList.toggle('is-selected', check.checked);
      check.addEventListener('change', () => {
        customTraitDrafts[prefix] = customTraitDrafts[prefix].filter(t => t.key !== trait.key);
        if (check.checked) customTraitDrafts[prefix] = [JSON.parse(JSON.stringify(trait))];
        renderCustomTraits();
        row.classList.toggle('is-selected', check.checked);
      });
      const text = document.createElement('span'); text.className = 'trait-card-text';
      const name = document.createElement('strong'); name.textContent = trait.name;
      const detail = document.createElement('small'); detail.textContent = `효과 ${trait.effects.length}개`+(trait.description ? ' · '+trait.description : '');
      text.append(name,detail); label.append(check,text);
      const edit = document.createElement('button'); edit.type = 'button'; edit.textContent = '편집';
      edit.className = 'trait-secondary-btn'; edit.setAttribute('aria-label', trait.name+' 편집');
      edit.addEventListener('click', () => openCustomTraitEditor(prefix, trait));
      row.append(label, edit); box.append(row);
    }
  }
}

function filterCustomTraitEffects() {
  const query = document.getElementById('customTraitSearch').value.trim().toLowerCase();
  const select = document.getElementById('customTraitEffect');
  select.replaceChildren();
  for (const item of customTraitCatalog) {
    if (query && !`${item.name} ${item.scope} ${item.effectKey}`.toLowerCase().includes(query)) continue;
    const option = document.createElement('option'); option.value = item.id;
    option.textContent = `${item.name} ${item.scope}`; select.append(option);
  }
}

function renderCustomTraitEffects() {
  const box = document.getElementById('customTraitEffects'); box.replaceChildren();
  if (!customTraitEffects.length) { const empty=document.createElement('p'); empty.className='trait-empty'; empty.textContent='위에서 효과를 검색하고 수치를 추가하세요.'; box.append(empty); }
  customTraitEffects.forEach((effect, index) => {
    const item = customTraitCatalog.find(e => e.effectKey === effect.effectKey && e.scopeKey === effect.scopeKey);
    const row = document.createElement('p');
    row.className = 'trait-effect-row';
    const text = document.createElement('span'); text.className='trait-card-text';
    const name = document.createElement('strong'); name.textContent=item?.name || effect.effectKey;
    const scope = document.createElement('small'); scope.textContent=item?.scope || effect.scopeKey;
    const value = document.createElement('b'); value.className='trait-effect-value'; value.textContent=`${effect.value > 0 ? '+' : ''}${effect.value}`;
    text.append(name,scope); row.append(text,value);
    const remove = document.createElement('button'); remove.type = 'button'; remove.textContent = '삭제';
    remove.className='trait-remove-btn'; remove.setAttribute('aria-label',(item?.name || '효과')+' 삭제');
    remove.addEventListener('click', () => { customTraitEffects.splice(index, 1); renderCustomTraitEffects(); });
    row.append(remove); box.append(row);
  });
}

async function openCustomTraitEditor(prefix, trait = null) {
  const error = document.getElementById('customTraitError'); error.textContent = '';
  customTraitPrefix = prefix; customTraitEditing = trait?.key || null;
  document.getElementById('customTraitHeading').textContent = trait ? '커스텀 칭호 편집' : '커스텀 칭호 만들기';
  customTraitEffects = JSON.parse(JSON.stringify(trait?.effects || []));
  document.getElementById('customTraitName').value = trait?.name || '';
  document.getElementById('customTraitDescription').value = trait?.description || '';
  document.getElementById('customTraitSearch').value = '';
  document.getElementById('customTraitDialog').showModal();
  try {
    if (!customTraitCatalog.length) {
      const response = await fetch('/api/custom-trait-catalog');
      if (!response.ok) throw new Error('효과 목록을 읽지 못했습니다. 생성기 서버를 확인하세요.');
      customTraitCatalog = (await response.json()).effects;
    }
    filterCustomTraitEffects(); renderCustomTraitEffects();
  } catch (e) { error.textContent = e.message; }
}

document.querySelectorAll('[data-create-custom-trait]').forEach(button => {
  button.addEventListener('click', () => openCustomTraitEditor(button.dataset.createCustomTrait));
});
document.getElementById('customTraitSearch').addEventListener('input', filterCustomTraitEffects);
document.getElementById('customTraitCancel').addEventListener('click', () => document.getElementById('customTraitDialog').close());
document.getElementById('customTraitAddEffect').addEventListener('click', () => {
  const item = customTraitCatalog.find(e => e.id === document.getElementById('customTraitEffect').value);
  const value = Number(document.getElementById('customTraitValue').value);
  const error = document.getElementById('customTraitError'); error.textContent = '';
  if (!item || !Number.isFinite(value) || !value || Math.abs(value) > 10000 || customTraitEffects.length >= 24) {
    error.textContent = '효과와 0이 아닌 수치를 입력하세요. 효과는 최대 24개입니다.'; return;
  }
  if (customTraitEffects.some(e => e.effectKey === item.effectKey && e.scopeKey === item.scopeKey)) {
    error.textContent = '같은 효과·적용 범위가 이미 있습니다. 삭제 후 원하는 수치로 추가하세요.'; return;
  }
  customTraitEffects.push({effectKey: item.effectKey, scopeKey: item.scopeKey, value}); renderCustomTraitEffects();
});
document.getElementById('customTraitForm').addEventListener('submit', event => {
  event.preventDefault();
  const error = document.getElementById('customTraitError'); error.textContent = '';
  const name = document.getElementById('customTraitName').value.trim();
  if (!name || !customTraitEffects.length) { error.textContent = '이름과 효과를 하나 이상 입력하세요.'; return; }
  const trait = { kind: 'title', key: customTraitEditing || 'hby_custom_ceo_career_'+crypto.randomUUID().replaceAll('-', ''), name,
    description: document.getElementById('customTraitDescription').value.trim(), effects: customTraitEffects };
  const updated = [...customTraitLibrary.filter(t => t.key !== trait.key), trait];
  if (updated.length > 64) { error.textContent = '커스텀 칭호은 최대 64개입니다.'; return; }
  try { localStorage.setItem(CUSTOM_TRAIT_STORAGE, JSON.stringify(updated)); }
  catch (e) { error.textContent = '칭호을 저장하지 못했습니다: '+e.message; return; }
  customTraitLibrary = updated;
  for (const prefix of ['edit', 'source']) {
    customTraitDrafts[prefix] = customTraitDrafts[prefix].map(t => t.key === trait.key ? structuredClone(trait) : t);
  }
  if (!customTraitDrafts[customTraitPrefix].some(t => t.key === trait.key)) customTraitDrafts[customTraitPrefix] = [structuredClone(trait)];
  for (const item of state.queue) {
    if (item.payload?.customTraits) item.payload.customTraits = item.payload.customTraits.map(t => t.key === trait.key ? structuredClone(trait) : t);
  }
  persistWorkQueue(); renderCustomTraits(); renderQueue();
  document.getElementById('customTraitDialog').close();
});
renderCustomTraits();
