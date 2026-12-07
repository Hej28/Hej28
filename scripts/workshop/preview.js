const root = document.documentElement;
const params = new URLSearchParams(location.search);
const systemDark = matchMedia('(prefers-color-scheme: dark)');
const appearance = document.querySelector('.themes');
function syncAppearance() {
  const selected = appearance.querySelector('input:checked').value;
  root.dataset.theme = selected === 'system' ? (systemDark.matches ? 'dark' : 'light') : selected;
}
appearance.addEventListener('change', syncAppearance);
systemDark.addEventListener('change', syncAppearance);
syncAppearance();

const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
for (const charm of document.querySelectorAll('.charm')) {
  const swing = charm.querySelector('.swing');
  const rest = Number(swing.dataset.rest);
  const pendant = charm.querySelector('.pendant');
  const tilt = Number(pendant.dataset.tilt);
  let bob = 0, bobSpeed = 0;
  let angle = rest, speed = 0, pointer = null, startAngle, startPointerAngle;
  let lastInput = 0, lastFrame = 0, frame = 0;
  function draw() {
    swing.setAttribute('transform', 'rotate(' + angle.toFixed(2) + ')');
    pendant.setAttribute('transform', 'rotate(' + (tilt + bob - angle).toFixed(3) + ')');
  }
  function polar(event) {
    const pivot = new DOMPoint(0, 0).matrixTransform(charm.getScreenCTM());
    return Math.atan2(pivot.x - event.clientX, event.clientY - pivot.y) * 180 / Math.PI;
  }
  function settle(time) {
    // Semi-implicit integration in short steps also handles irregular frame times.
    let dt = Math.min((time - lastFrame) / 1000, .05);
    lastFrame = time;
    while (dt > 0) {
      const step = Math.min(dt, 1 / 120);
      const radians = Math.PI / 180;
      const acceleration = -47 * Math.sin(angle * radians) / radians - 4.6 * speed;
      speed += acceleration * step;
      bobSpeed += (-72 * Math.sin(bob * radians) / radians - 5.6 * bobSpeed - .52 * acceleration) * step;
      bob += bobSpeed * step;
      angle += speed * step;
      dt -= step;
    }
    if (Math.abs(angle - rest) < .12 && Math.abs(speed) < .8 && Math.abs(bob) < .15 && Math.abs(bobSpeed) < 1) {
      angle = rest; speed = 0; bob = bobSpeed = 0; frame = 0; draw(); return;
    }
    draw();
    frame = requestAnimationFrame(settle);
  }
  function release() {
    pointer = null;
    cancelAnimationFrame(frame);
    if (reduceMotion.matches) { angle = rest; speed = 0; bob = bobSpeed = 0; draw(); return; }
    lastFrame = performance.now();
    frame = requestAnimationFrame(settle);
  }
  charm.addEventListener('pointerdown', event => {
    if (pointer !== null || event.button !== 0) return;
    event.preventDefault();
    cancelAnimationFrame(frame);
    pointer = event.pointerId;
    charm.setPointerCapture(pointer);
    startPointerAngle = polar(event); startAngle = angle;
    lastInput = performance.now(); speed = 0;
  });
  charm.addEventListener('pointermove', event => {
    if (event.pointerId !== pointer) return;
    const delta = (polar(event) - startPointerAngle + 540) % 360 - 180;
    const next = Math.max(rest - 66, Math.min(rest + 66, startAngle + delta));
    const now = performance.now();
    speed = Math.max(-210, Math.min(210, (next - angle) * 1000 / Math.max(now - lastInput, 8)));
    bob += .80 * (next - angle); bobSpeed = 0;
    angle = next; lastInput = now; draw();
  });
  function endDrag(event) {
    if (event.pointerId !== pointer) return;
    if (performance.now() - lastInput > 70) speed = 0;
    release();
  }
  charm.addEventListener('pointerup', endDrag);
  charm.addEventListener('pointercancel', endDrag);
  charm.addEventListener('lostpointercapture', endDrag);
  charm.addEventListener('keydown', event => {
    if (pointer !== null || !['Enter',' ','ArrowLeft','ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    angle = rest + (event.key === 'ArrowRight' ? -30 : 30); speed = 0; draw(); release();
  });
}

let entries = [...document.querySelectorAll('.entry')];
let slides = [...document.querySelectorAll('.slide')];
const stage = document.querySelector('.projects-frame');
const play = document.querySelector('#play');
const wanted = ({pets:'hej28/hejs-pets', campus:'liyouran0820/nailong-university-domains'})[params.get('project')] || params.get('project');
let current = Math.max(0, entries.findIndex(button => button.dataset.slug === wanted || button.dataset.slug.split('/')[1] === wanted));
let paused = reduceMotion.matches;
let timer;

function schedule() {
  clearTimeout(timer);
  if (entries.length > 1 && !paused && !document.hidden) timer = setTimeout(() => show(current + 1), 4000);
}
function show(index) {
  if (!entries.length) return;
  current = (index + entries.length) % entries.length;
  entries.forEach((entry,i) => {
    entry.setAttribute('aria-pressed', String(i === current));
    slides[i].hidden = i !== current;
  });
  const active=entries[current].getBoundingClientRect(), box=directory.getBoundingClientRect();
  if (active.top<box.top) directory.scrollTop+=active.top-box.top;
  else if (active.bottom>box.bottom) directory.scrollTop+=active.bottom-box.bottom;
  document.querySelector('#position').textContent = [current+1, entries.length].map(n => String(n).padStart(2,'0')).join(' / ');
  schedule();
}
function setPaused(value) {
  paused = value;
  play.setAttribute('aria-pressed', String(paused));
  play.setAttribute('aria-label', paused ? 'Resume slideshow' : 'Pause slideshow');
  play.textContent = paused ? '▶' : 'Ⅱ';
  schedule();
}
const directory = document.querySelector('.directory');
let grab = null, suppressClick = false;
directory.addEventListener('pointerdown', event => {
  if (event.button!==0 || grab || !event.isPrimary) return;
  if (event.target===directory && event.clientX-directory.getBoundingClientRect().left>=directory.clientWidth) return;
  suppressClick=false;
  grab={id:event.pointerId,y:event.clientY,index:current};
  clearTimeout(timer);
});
directory.addEventListener('pointermove', event => {
  if (!grab || event.pointerId!==grab.id) return;
  const distance=grab.y-event.clientY;
  if (!suppressClick && Math.abs(distance)<6) return;
  if (!suppressClick) {
    suppressClick=true;
    directory.setPointerCapture(event.pointerId);
    directory.classList.add('dragging');
  }
  const stride=Math.max(1,directory.scrollHeight/entries.length);
  const index=Math.max(0,Math.min(entries.length-1,grab.index+Math.round(distance/stride)));
  if (index!==current) show(index);
  clearTimeout(timer);
});
function releaseDirectory(event) {
  if (!grab || event.pointerId!==grab.id) return;
  grab=null; directory.classList.remove('dragging'); schedule();
}
window.addEventListener('pointerup',releaseDirectory);
window.addEventListener('pointercancel',releaseDirectory);
directory.addEventListener('lostpointercapture',event=>{
  // Touch transfers implicit capture from the tapped text to the scrolling directory.
  if (event.target===directory) releaseDirectory(event);
});
directory.addEventListener('click', event => {
  if (suppressClick && event.detail>0) { suppressClick=false; return; }
  const index = entries.indexOf(event.target.closest('.entry'));
  if (index !== -1) show(index);
});
document.querySelector('#prev').addEventListener('click', () => show(current-1));
document.querySelector('#next').addEventListener('click', () => show(current+1));
play.addEventListener('click', () => setPaused(!paused));
stage.addEventListener('keydown', event => {
  if (!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(event.key)) return;
  event.preventDefault();
  if (event.key === 'Home') show(0);
  else if (event.key === 'End') show(entries.length-1);
  else show(current + (['ArrowLeft','ArrowUp'].includes(event.key) ? -1 : 1));
  entries[current]?.focus();
});
let lastWheel = -Infinity;
stage.addEventListener('wheel', event => {
  if (event.ctrlKey || (!event.deltaX && !event.deltaY)) return;
  const d = Math.sign(Math.abs(event.deltaX)>Math.abs(event.deltaY) ? event.deltaX : event.deltaY);
  if (current+d < 0 || current+d >= entries.length) return;
  event.preventDefault();
  const t=performance.now();
  if (t-lastWheel>160) { show(current+d); lastWheel=t; }
}, {passive:false});
let touchStart=null;
const scene=document.querySelector('.project-stage');
scene.addEventListener('touchstart',e=>{touchStart=[e.touches[0].clientX,e.touches[0].clientY]}, {passive:true});
scene.addEventListener('touchend',e=>{
  if (!touchStart) return;
  const dx=e.changedTouches[0].clientX-touchStart[0],dy=e.changedTouches[0].clientY-touchStart[1];
  if (Math.abs(dx)>30 && Math.abs(dx)>Math.abs(dy)) show(current+(dx<0?1:-1));
  touchStart=null;
},{passive:true});
document.addEventListener('visibilitychange',schedule);
reduceMotion.addEventListener('change',e=>setPaused(e.matches));
show(current); setPaused(paused);

// Start with the last verified list, including projects the browser cannot look up.
const recentEdits = new Map();
function noteEdit(fullName, date) {
  if (typeof fullName !== 'string' || !/^[\w.-]+\/[\w.-]+$/.test(fullName)) return;
  const time = Date.parse(date);
  if (!Number.isFinite(time)) return;
  const key = fullName.toLowerCase();
  if (!recentEdits.has(key) || recentEdits.get(key).time < time) recentEdits.set(key, {fullName, time});
}
const artwork = new Map();
for (const [i, entry] of entries.entries()) {
  const slide = slides[i];
  noteEdit(new URL(slide.querySelector('.repo').href).pathname.slice(1), entry.dataset.edited);
  artwork.set(entry.dataset.slug, {title:slide.querySelector('h3').textContent,
    description:slide.querySelector('p').textContent, svg:slide.querySelector('.scene svg')});
}
for (const template of document.querySelectorAll('template[data-project]')) {
  artwork.set(template.dataset.project, {title:template.dataset.title,
    description:template.dataset.description, svg:template.content.firstElementChild});
}
const artRules = JSON.parse(document.querySelector('#art-rules').textContent).map(([pattern, source])=>[new RegExp(pattern,'i'),source]);
const tones = ['violet','aqua','gold','mintText','pink','peach'];
function orderedProjects() {
  return [...recentEdits.values()].sort((a,b) => b.time-a.time ||
    (a.fullName.toLowerCase() < b.fullName.toLowerCase() ? -1 : 1));
}
function renderDirectory() {
  const rows = orderedProjects();
  if (!rows.length) return;
  if (rows.length===entries.length && rows.every((r,i)=>entries[i].dataset.slug===r.fullName.toLowerCase())) {
    rows.forEach((row,i)=>{entries[i].dataset.edited=new Date(row.time).toISOString()});
    return;
  }
  const selected = entries[current]?.dataset.slug;
  const controlsInUse = current !== 0 || paused && !reduceMotion.matches;
  const nextEntries = [], nextSlides = [];
  for (const [i, row] of rows.entries()) {
    const key = row.fullName.toLowerCase();
    const art = artwork.get(key);
    const title = art?.title ?? row.fullName.split('/')[1];
    const entry = document.createElement('button');
    entry.className = 'entry'; entry.dataset.slug = key; entry.dataset.edited = new Date(row.time).toISOString();
    entry.style.setProperty('--accent', 'var(--'+tones[i%tones.length]+')');
    const number = document.createElement('span'), name = document.createElement('strong');
    number.textContent = String(i+1).padStart(2,'0'); name.textContent = title; entry.append(number,name);
    const slide = document.createElement('article'); slide.className = 'slide';
    slide.style.setProperty('--accent', 'var(--'+tones[i%tones.length]+')');
    const frame = document.createElement('div'); frame.className = 'scene';
    const matchingScene = art ?? artwork.get(artRules.find(([pattern])=>pattern.test(title))?.[1]);
    const image = (matchingScene?.svg ?? document.querySelector('#generic-project').content.firstElementChild).cloneNode(true);
    if (!matchingScene) {
      const mark = image.querySelector('.repo-mark');
      mark.textContent = title;
      mark.setAttribute('font-size',Math.min(13,250/title.length));
    }
    frame.append(image);
    const caption = document.createElement('div'); caption.className = 'caption';
    const copy = document.createElement('div'), heading = document.createElement('h3'), description = document.createElement('p');
    heading.textContent = title; description.textContent = art?.description ?? row.fullName; copy.append(heading,description);
    const link = document.createElement('a'); link.className = 'repo';
    link.href = 'https://github.com/'+row.fullName; link.textContent = 'GitHub ↗';
    link.setAttribute('aria-label','Open '+title+' on GitHub');
    caption.append(copy,link); slide.append(frame,caption);
    nextEntries.push(entry); nextSlides.push(slide);
  }
  directory.replaceChildren(...nextEntries); scene.replaceChildren(...nextSlides);
  entries = nextEntries; slides = nextSlides;
  show(controlsInUse ? Math.max(0,entries.findIndex(e=>e.dataset.slug===selected)) : 0);
}

async function readJSON(url, signal) {
  const response = await fetch(url, {credentials:'omit',signal,cache:'no-cache'});
  if (!response.ok) throw new Error('Project feed unavailable');
  return response.json();
}
async function syncProjects() {
  const signal = AbortSignal.timeout(15000);
  const api = 'https://api.github.com';
  async function search(resource, query, sort, accept) {
    for (let page=1; page<=10; page++) {
      const params = new URLSearchParams({q:query,sort,order:'desc',per_page:'100',page:String(page)});
      const data = await readJSON(api+'/search/'+resource+'?'+params,signal);
      for (const row of data.items) accept(row);
      if (page*100 >= data.total_count || data.items.length < 100) break;
    }
  }
  async function pushedBranches() {
    const events = await readJSON(api+'/users/Hej28/events?per_page=100',signal);
    const refs = new Map();
    for (const event of events) {
      const ref = event.payload?.ref;
      if (event.type !== 'PushEvent' || event.actor?.login?.toLowerCase() !== 'hej28' ||
          !ref?.startsWith('refs/heads/')) continue;
      const name = event.repo.name, branch = ref.slice(11);
      refs.set(name+'/'+branch,{name,branch});
    }
    await Promise.allSettled([...refs.values()].map(async ({name,branch}) => {
      const params = new URLSearchParams({author:'Hej28',sha:branch,per_page:'100'});
      const commits = await readJSON(api+'/repos/'+name+'/commits?'+params,signal);
      for (const hit of commits) noteEdit(name,hit.commit.author.date);
    }));
  }
  async function releasedSnapshot() {
    const data = await readJSON('https://raw.githubusercontent.com/Hej28/Hej28/main/assets/workshop/projects.json',signal);
    if (Array.isArray(data)) for (const row of data) noteEdit(row.full_name,row.last_edited_at);
  }
  await Promise.allSettled([
    releasedSnapshot(), pushedBranches(),
    search('commits','author:Hej28','author-date',
      row=>noteEdit(row.repository.full_name,row.commit.author.date)),
    search('issues','is:pr author:Hej28','created',
      row=>noteEdit(row.repository_url.split('/repos/')[1],row.created_at))
  ]);
  renderDirectory();
}
