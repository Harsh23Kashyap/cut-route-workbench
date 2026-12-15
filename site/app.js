import { arms, evaluatePartition, reviewRecord } from './math.mjs';

const labels = { literal_seed0: 'Literal source layout', canonical_seed0: 'Source partition',
  exchange: 'Local exchange', best16: 'Best of 16 starts', cut_optimum: 'Exact cut optimum' };
const colors = ['#79543c', '#725169', '#3c5e83'];
const $ = id => document.getElementById(id);
const escape = value => String(value).replace(/[&<>"']/g, ch => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' })[ch]);
const state = { index: null, record: null, id: null, arm: 'exchange', regime: 'tight', search: '', page: 0,
  draft: [], ticket: 0, timer: null, step: 0, motion: true, undo: null, tab: 'bench', note: '' };
const cache = new Map();
const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
const storageKey = 'cut-route-review-v1';
const percent = n => `${(100 * n).toFixed(2)}%`;

function stop() {
  clearInterval(state.timer); state.timer = null;
  $('stop').disabled = true;
}
function showTab(tab) {
  stop(); state.tab = tab;
  for (const name of ['bench', 'cohort', 'source']) $(`${name}-panel`).hidden = tab !== name;
  document.querySelectorAll('[data-tab]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tab === tab)));
}
function download(name, value) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2) + '\n'], { type: 'application/json' }));
  const link = document.createElement('a'); link.href = url; link.download = name; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function list() {
  if (!state.index) return;
  const query = state.search.toLowerCase();
  const matches = state.index.cases.filter(c => c.regime === state.regime && `${c.benchmark} ${c.family} ${c.qubits}`.toLowerCase().includes(query));
  const pages = Math.max(1, Math.ceil(matches.length / 6)); state.page = Math.min(state.page, pages - 1);
  $('case-count').textContent = matches.length ? `${state.page * 6 + 1}–${Math.min((state.page + 1) * 6, matches.length)} of ${matches.length} cases` : 'No matching circuits. Clear the search to see the cohort.';
  $('case-list').innerHTML = matches.slice(state.page * 6, (state.page + 1) * 6).map(c => `<button type="button" data-case="${c.id}" aria-pressed="${c.id === state.id}">${escape(c.benchmark.replace(/\.qasm$/, ''))}<small>${c.qubits} qubits · ${c.capacity} slots per array</small></button>`).join('') || '<button type="button" id="clear-search">Clear search</button>';
  $('previous').disabled = state.page === 0; $('next').disabled = state.page + 1 >= pages;
  document.querySelectorAll('[data-regime]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.regime === state.regime)));
}
async function loadIndex() {
  try {
    $('load-status').textContent = 'Loading the saved cohort…'; $('retry').hidden = true;
    const response = await fetch('index.json'); if (!response.ok) throw new Error(`Study index returned ${response.status}.`);
    const index = await response.json(); if (index.cases.length !== 140) throw new Error('The complete 140-case index is missing.');
    state.index = index; renderCohort(); list(); await loadCase(index.examples.hurts);
  } catch (error) { fail(error); }
}
function fail(error) {
  stop(); state.record = null; $('case-body').hidden = true; $('export').disabled = true;
  $('save').disabled = true; $('load-status').textContent = `${error.message} Results are hidden. Retry the saved data.`; $('retry').hidden = false;
}
async function loadCase(id) {
  stop(); const ticket = ++state.ticket; state.id = id; state.record = null;
  $('case-body').hidden = true; $('export').disabled = true; $('save').disabled = true;
  $('load-status').textContent = 'Loading and checking the saved circuit…'; $('retry').hidden = true; list();
  try {
    const meta = state.index.cases.find(c => c.id === id); if (!meta) throw new Error('The requested case is outside this cohort.');
    state.regime = meta.regime;
    if (!`${meta.benchmark} ${meta.family} ${meta.qubits}`.toLowerCase().includes(state.search.toLowerCase())) { state.search=''; $('search').value=''; }
    const matching = state.index.cases.filter(c => c.regime === state.regime && `${c.benchmark} ${c.family} ${c.qubits}`.toLowerCase().includes(state.search.toLowerCase()));
    state.page = Math.max(0, Math.floor(matching.findIndex(c => c.id === id) / 6));
    list();
    let record = cache.get(id);
    if (!record) {
      const response = await fetch(`cases/${id}.json`); if (!response.ok) throw new Error(`Saved case returned ${response.status}.`);
      const bytes = await response.arrayBuffer();
      const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(n => n.toString(16).padStart(2, '0')).join('');
      if (digest !== meta.sha256) throw new Error('The saved case failed its integrity check.');
      record = JSON.parse(new TextDecoder().decode(bytes)); if (record.id !== id) throw new Error('Saved case identity does not match.');
      cache.set(id, record);
    }
    if (ticket !== state.ticket) return;
    state.record = record; state.regime = record.regime; state.step = 0;
    state.draft = record.arms[state.arm].partition.slice(); $('case-body').hidden = false;
    $('export').disabled = false; $('save').disabled = false;
    $('load-status').textContent = 'Saved case verified · five layouts · independent trace and exact cut checks passed';
    renderCase(); list(); renderCohort();
  } catch (error) { if (ticket === state.ticket) fail(error); }
}
function diagram(partition, highlighted = []) {
  const c = state.record; const max = Math.max(...[0, 1, 2].map(g => partition.filter(p => p === g).length));
  const mobile = window.innerWidth < 720;
  const groupHeight = 64 + Math.ceil(max / 4) * 46;
  const width = mobile ? 360 : 580;
  const height = mobile ? 3 * groupHeight + 16 : 80 + max * 46;
  const positions = {};
  let nodes = ''; let trays = ''; let trayLabels = '';
  for (let group = 0; group < 3; group++) {
    const left = mobile ? 10 : 10 + group * 190;
    const top = mobile ? 8 + group * groupHeight : 8;
    const trayWidth = mobile ? 340 : 178;
    const trayHeight = mobile ? groupHeight - 10 : height - 16;
    trays += `<rect x="${left}" y="${top}" width="${trayWidth}" height="${trayHeight}" rx="14" fill="none" stroke="${colors[group]}" stroke-width="1.5"/>`;
    trayLabels += `<text class="array-label" x="${left + trayWidth / 2}" y="${top + 29}" text-anchor="middle">Array ${group + 1}</text>`;
    partition.forEach((label, q) => {
      if (label !== group) return;
      const rank = partition.slice(0, q).filter(p => p === group).length;
      const x = mobile ? 54 + (rank % 4) * 82 : 99 + group * 190;
      const y = mobile ? top + 66 + Math.floor(rank / 4) * 46 : 76 + rank * 46;
      positions[q] = [x, y];
      nodes += `<g${highlighted.includes(q) ? ' class="changed-node"' : ''}><circle cx="${x}" cy="${y}" r="19" fill="${colors[group]}" stroke="${highlighted.includes(q) ? 'currentColor' : colors[group]}" stroke-width="${highlighted.includes(q) ? 5 : 1}"/><text x="${x}" y="${y + 5}" text-anchor="middle" style="fill:#fff">q${q}</text></g>`;
    });
  }
  const total = c.edges.reduce((sum, [, , w]) => sum + BigInt(w), 0n);
  const edges = c.edges.filter(([a, b]) => partition[a] !== partition[b]).map(([a, b, w]) => {
    const [x1, y1] = positions[a], [x2, y2] = positions[b];
    const weight = Number(BigInt(w) * 1000n / total) / 1000;
    return `<path d="M${x1} ${y1} C${(x1+x2)/2} ${y1},${(x1+x2)/2} ${y2},${x2} ${y2}" fill="none" stroke="currentColor" opacity=".65" stroke-width="${1 + 7 * weight}"/>`;
  }).join('');
  const description = partition.map((group, q) => `q${q} in array ${group + 1}`).join(', ');
  $('trays').innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Abstract partition: ${description}. Curves show discounted cross-array interactions, not physical atom paths.">${trays}${edges}${trayLabels}${nodes}</svg>`;
  if (state.motion && !reduced.matches) $('trays').querySelectorAll('.changed-node').forEach(el => el.animate([{ opacity: .35 }, { opacity: 1 }], { duration: 400, iterations: 1 }));
}
function renderCase() {
  const c = state.record; if (!c) return;
  const a = c.arms[state.arm], evaluation = evaluatePartition(c, a.partition);
  $('case-name').textContent = c.benchmark.split('benchmarks/')[1].replace(/\.qasm$/, '');
  $('case-meta').textContent = `${c.qubits} qubits / ${c.regime} capacity / ${c.capacity} slots per array`;
  $('arm').value = state.arm; diagram(a.partition);
  $('partition-caption').textContent = `${labels[state.arm]}. Abstract array membership and weighted cross-array interactions; slot geometry is illustrative.`;
  $('cut-value').textContent = percent(evaluation.fraction);
  $('gap-value').textContent = evaluation.gap === '0' ? 'Exact cut optimum' : `${percent(Number(BigInt(evaluation.gap) * 100000000n / BigInt(evaluation.total)) / 100000000)} of total weight below optimum`;
  $('route-value').textContent = a.cz_equivalent;
  const difference = c.arms.canonical_seed0.cz_equivalent - a.cz_equivalent;
  $('route-delta').textContent = difference > 0 ? `${difference} fewer` : difference < 0 ? `${-difference} more` : 'Same cost';
  $('route-note').textContent = 'Saved fixed-seed abstract routing';
  $('arm-table').innerHTML = arms.map(name => {
    const row = c.arms[name]; const value = evaluatePartition(c, row.partition);
    return `<tr><th scope="row">${labels[name]}</th><td>${percent(value.fraction)}</td><td>${row.cz_equivalent}</td><td>${row.depth}</td></tr>`;
  }).join('');
  $('exchange-story').textContent = c.exchange_steps.length ? `${c.exchange_steps.length} saved improving exchange ${c.exchange_steps.length === 1 ? 'step' : 'steps'}. Play or step through their array assignments.` : 'No positive single-move or pair-swap improvement exists from this source partition.';
  $('play').disabled = !c.exchange_steps.length; $('step').disabled = !c.exchange_steps.length;
  renderDraft();
}
function renderDraft() {
  const c = state.record; if (!c) return;
  const result = evaluatePartition(c, state.draft);
  $('draft-inputs').innerHTML = state.draft.map((group, q) => `<fieldset><legend>Qubit ${q}</legend>${[0, 1, 2].map(g => `<button type="button" data-draft-q="${q}" data-group="${g}" aria-label="Put qubit ${q} in array ${g + 1}" aria-pressed="${group === g}">${g + 1}</button>`).join('')}</fieldset>`).join('');
  $('draft-status').textContent = result.feasible ? `Capacity fits: ${result.occupancy.join(' / ')}. Cross-array weight ${percent(result.fraction)}. ${result.gap === '0' ? 'This draft reaches the exact cut optimum.' : 'Routing cost remains untested.'}` : `Capacity exceeded: ${result.occupancy.join(' / ')} qubits for ${c.capacity} slots per array. Move a qubit before interpreting an optimum gap.`;
}
function nextStep() {
  if (!state.record) return;
  const c = state.record; state.step = state.step >= c.exchange_steps.length ? 0 : state.step + 1;
  let partition = c.arms.canonical_seed0.partition.slice(); let touched = [];
  for (const row of c.exchange_steps.slice(0, state.step)) {
    const [kind, a, b] = row.operation;
    if (kind === 0) { partition[a] = b; touched = [a]; }
    else { [partition[a], partition[b]] = [partition[b], partition[a]]; touched = [a, b]; }
  }
  diagram(partition, touched);
  $('partition-caption').textContent = `Exchange explanation, step ${state.step} of ${c.exchange_steps.length}. Metrics below still describe the selected saved layout: ${labels[state.arm]}.`;
  $('exchange-story').textContent = state.step === 0 ? 'Start from the source seed-0 partition.' : `Step ${state.step}: ${touched.length === 1 ? `move qubit ${touched[0]}` : `swap qubits ${touched.join(' and ')}`}. The exact weighted cut increases; a routing benefit is not guaranteed.`;
  if (state.step === c.exchange_steps.length) stop();
}
function renderCohort() {
  if (!state.index) return;
  const d = state.index;
  $('cohort-summary').innerHTML = ['tight', 'loose'].map(regime => {
    const s = d.validation.summary[regime]; const count = s.counts;
    return `<div><h3>${regime === 'tight' ? 'Tight capacity' : 'Loose capacity'}</h3><strong>${percent(s.mean_fractional_cz_equivalent_reduction)} lower mean cost</strong><p>${count.improved} improved / ${count.tied} tied / ${count.regressed} regressed</p><small>70 fixed circuits; ${regime === 'tight' ? 'registered primary comparison' : 'secondary capacity comparison'}</small></div>`;
  }).join('');
  const rows = d.cases.filter(c => c.regime === state.regime);
  const xMax = Math.max(.01, ...rows.map(c => c.cut_fraction_gain));
  const yMax = Math.max(1, ...rows.map(c => Math.abs(c.cost_difference)));
  const narrow = window.innerWidth < 720, width = narrow ? 480 : 900, right = width - 50;
  $('scatter').setAttribute('viewBox', `0 0 ${width} 400`);
  $('scatter').classList.toggle('mobile-chart', narrow);
  $('scatter').innerHTML = `<text x="30" y="32">${state.regime === 'tight' ? 'Tight' : 'Loose'} capacity: cut gain vs routing</text><path d="M80 60V340H${right}M80 200H${right}" fill="none" stroke="currentColor" opacity=".65"/><text x="80" y="375">0</text><text x="${right}" y="375" text-anchor="end">${percent(xMax)} cut gain</text><text x="6" y="80">+${yMax}</text><text x="6" y="205">0</text><text x="6" y="335">−${yMax}</text><text x="95" y="85">Less routing work</text><text x="95" y="325">More routing work</text>${rows.map(c => `<circle cx="${80 + c.cut_fraction_gain / xMax * (right - 90)}" cy="${200 - c.cost_difference / yMax * 130}" r="5" style="fill:var(${c.cost_difference > 0 ? '--green' : c.cost_difference < 0 ? '--red' : '--muted'})"><title>${escape(c.benchmark)}: ${percent(c.cut_fraction_gain)} cut gain, ${c.cost_difference} fewer CZ-equivalents</title></circle>`).join('')}`;
  $('all-cases').innerHTML = d.cases.map(c => `<tr><th scope="row">${escape(c.benchmark)}</th><td>${c.regime}</td><td>${c.base_cost}</td><td>${c.exchange_cost}</td><td>${c.cost_difference}</td><td><button type="button" data-open="${c.id}" aria-label="Open ${escape(c.benchmark)} ${c.regime} case">Review</button></td></tr>`).join('');
  $('control-details').innerHTML = ['tight', 'loose'].map(regime => `<h3>${regime} capacity</h3><p class="fine">Exact mean fractional exchange reduction: ${escape(d.validation.summary[regime].exact_mean)}.</p><p>Exchange improves ${d.control_summary[regime].exchange_cut_improved} cut scores. Best-of-16 cuts: ${d.control_summary[regime].best16_versus_exchange_cut.best16_higher} higher / ${d.control_summary[regime].best16_versus_exchange_cut.equal} equal / 0 lower than exchange.</p><div class="table-scroll"><table><thead><tr><th>Control</th><th>Lower routing cost</th><th>Equal</th><th>Higher cost</th></tr></thead><tbody>${['literal_seed0','exchange','best16','cut_optimum'].map(arm => {const row=d.control_summary[regime][arm];return `<tr><th>${labels[arm]}</th><td>${row.lower_routing_cost}</td><td>${row.equal}</td><td>${row.higher_routing_cost}</td></tr>`;}).join('')}</tbody></table></div>`).join('');
}
function snapshot() { return { id: state.id, arm: state.arm, partition: state.draft.slice(), note: $('note').value }; }
async function applyReview(saved) {
  if (!state.index.cases.some(c => c.id === saved.id) || !arms.includes(saved.arm)) throw new Error('Saved review is outside this cohort.');
  state.arm = saved.arm; await loadCase(saved.id); if (!state.record) throw new Error('Saved case could not be restored.');
  evaluatePartition(state.record, saved.partition); state.draft = saved.partition.slice(); state.note = String(saved.note || '').slice(0,4000); $('note').value = state.note; renderDraft();
}

document.addEventListener('click', async event => {
  const button = event.target.closest('button,a'); if (!button) return;
  try {
    if (button.dataset.tab) showTab(button.dataset.tab);
    else if (button.dataset.case || button.dataset.open) { if (button.dataset.open) showTab('bench'); await loadCase(button.dataset.case || button.dataset.open); }
    else if (button.dataset.example) { state.arm = 'exchange'; await loadCase(state.index.examples[button.dataset.example]); }
    else if (button.dataset.regime) { state.regime = button.dataset.regime; state.page = 0; list(); renderCohort(); if (state.id) await loadCase(`${state.id.split('-')[0]}-${state.regime}`); }
    else if (button.dataset.draftQ !== undefined) { const q = Number(button.dataset.draftQ); state.draft[q] = Number(button.dataset.group); renderDraft(); $('draft-inputs').querySelector(`[data-draft-q="${q}"][data-group="${state.draft[q]}"]`).focus(); }
    else if (button.id === 'counterexample-link') { showTab('bench'); state.arm='exchange'; await loadCase(state.index.examples.hurts); }
    else if (button.id === 'retry') { if (state.index) await loadCase(state.id); else await loadIndex(); }
    else if (button.id === 'previous' || button.id === 'next') { state.page += button.id === 'next' ? 1 : -1; list(); }
    else if (button.id === 'clear-search') { state.search=''; $('search').value=''; state.page=0; list(); }
    else if (button.id === 'theme') { const dark = document.documentElement.dataset.theme !== 'dark'; document.documentElement.dataset.theme=dark?'dark':'light'; button.textContent=dark?'Light theme':'Dark theme'; }
    else if (button.id === 'step') { stop(); nextStep(); }
    else if (button.id === 'stop') stop();
    else if (button.id === 'play') { stop(); if (!state.motion || reduced.matches) { $('exchange-story').textContent='Motion is off. Use Next step for the same explanation.'; return; } state.step=0; nextStep(); if (state.step < state.record.exchange_steps.length) { state.timer=setInterval(nextStep,1400); $('stop').disabled=false; } }
    else if (button.id === 'motion') { state.motion=!state.motion; stop(); document.body.classList.toggle('motion-off',!state.motion); button.textContent=state.motion?'Motion off':'Motion on'; $('exchange-story').textContent=state.motion?'Motion enabled. Play is optional.':'Motion disabled. Next step remains available.'; }
    else if (button.id === 'reset-draft') { state.draft=state.record.arms[state.arm].partition.slice(); renderDraft(); }
    else if (button.id === 'save') { localStorage.setItem(storageKey,JSON.stringify(snapshot())); $('save-status').textContent='Comparison saved in this browser.'; }
    else if (button.id === 'restore') { const raw=localStorage.getItem(storageKey); if (!raw) { $('save-status').textContent='No saved comparison in this browser.'; return; } const previous=snapshot(); await applyReview(JSON.parse(raw)); state.undo=previous; $('undo').disabled=false; $('save-status').textContent='Saved comparison restored.'; }
    else if (button.id === 'undo' && state.undo) { const undo=state.undo; await applyReview(undo); state.undo=null; $('undo').disabled=true; $('save-status').textContent='Previous comparison restored.'; }
    else if (button.id === 'clear') { localStorage.removeItem(storageKey); $('save-status').textContent='Saved browser review cleared. Current note remains here.'; }
    else if (button.id === 'export') { download('cut-route-review.json',reviewRecord(state.record,state.arm,state.draft,$('note').value)); $('save-status').textContent='Review exported with saved evidence and an untested draft-routing field.'; }
    else if (button.id === 'export-summary') download('cut-route-summary.json',state.index);
    else if (button.id === 'edit-copy') window.openEditor();
  } catch(error) { $('save-status').textContent=error.message; }
});
document.addEventListener('input', event => { if (event.target.id === 'search') { state.search=event.target.value; state.page=0; list(); } if (event.target.id === 'note') state.note=event.target.value; });
document.addEventListener('change', event => { if (event.target.id === 'arm' && state.record) { stop(); state.arm=event.target.value; state.draft=state.record.arms[state.arm].partition.slice(); state.step=0; renderCase(); } });
document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
new IntersectionObserver(entries => { if (!entries[0].isIntersecting) stop(); }).observe($('trays'));
reduced.addEventListener('change', () => stop());
window.addEventListener('resize', () => { stop(); state.step=0; renderCohort(); if (state.record) renderCase(); });
const content = $('ui-content');
new MutationObserver(records => {
  if (!records.some(record => record.target === content) || !$('trays')) return;
  stop(); $('search').value=state.search; $('note').value=state.note;
  showTab(state.tab); list(); renderCase(); renderCohort();
  new IntersectionObserver(entries => { if (!entries[0].isIntersecting) stop(); }).observe($('trays'));
}).observe(content, { childList: true });
document.body.insertAdjacentHTML('beforeend','<div class="cur-dot" aria-hidden="true"></div><div class="cur-ring" aria-hidden="true"></div>');
let cursorTimeout;
document.addEventListener('pointermove', event => {
  if (event.pointerType === 'touch' || !window.matchMedia('(pointer:fine)').matches) return;
  document.body.classList.add('cursor-active');
  document.querySelectorAll('.cur-dot,.cur-ring').forEach(el => {
    el.style.transform=`translate(${event.clientX}px,${event.clientY}px) translate(-50%,-50%)`;
    el.classList.toggle('hot',Boolean(event.target.closest('button,a,input,select,textarea,summary')));
  });
  clearTimeout(cursorTimeout);
  cursorTimeout=setTimeout(()=>document.body.classList.remove('cursor-active'),2500);
},{passive:true});
document.addEventListener('pointerleave',()=>document.body.classList.remove('cursor-active'));
await loadIndex();
