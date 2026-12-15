const root = document.documentElement;
const systemDark = matchMedia('(prefers-color-scheme: dark)');
const appearance = document.querySelector('.themes');
function syncAppearance() {
  const selected = appearance.querySelector('input:checked').value;
  root.dataset.theme = selected === 'system' ? (systemDark.matches ? 'dark' : 'light') : selected;
}
appearance.addEventListener('change', syncAppearance);
systemDark.addEventListener('change', syncAppearance);
syncAppearance();

const hiddenLabel=new RegExp({{HIDDEN_LABEL_PATTERN}},'i');
function publicLabel(name) {
  const words=name.replace(/([A-Z])([A-Z][a-z])/g,'$1 $2').replace(/([a-z0-9])([A-Z])/g,'$1 $2');
  return !(hiddenLabel.test(name) || hiddenLabel.test(words));
}
const artwork=new Map([...document.querySelectorAll('template[data-project]')].map(t=>[t.dataset.project,t]));
const recentEdits = new Map();
function noteEdit(fullName, date, message='') {
  if (typeof fullName !== 'string' || !/^[\w.-]+\/[\w.-]+$/.test(fullName)) return;
  const time = Date.parse(date);
  if (!Number.isFinite(time)) return;
  const key = fullName.toLowerCase();
  if (key==='hej28/hej28' && message.startsWith({{CAROUSEL_PREFIX}})) return;
  if (!publicLabel(artwork.get(key)?.content.querySelector('.caption')?.textContent || fullName)) return;
  if (!recentEdits.has(key) || recentEdits.get(key).time < time) recentEdits.set(key, {fullName, time});
}
const projectSection=document.querySelector('.projects');
const directory=projectSection.querySelector('.directory');
const projectLimit=Number(projectSection.dataset.limit);
for (const entry of directory.children) noteEdit(entry.dataset.name,entry.dataset.edited);
const tones=['violet','aqua','gold','mintText','pink','peach'];
const motion=matchMedia('(prefers-reduced-motion: reduce)');
let ordered=[], current=0, timer;
function scheduleProject() {
  clearTimeout(timer);
  if (ordered.length>1 && !motion.matches && !document.hidden && !projectSection.matches(':focus-within, :hover')) {
    timer=setTimeout(()=>showProject((current+1)%ordered.length),4000);
  }
}
function showProject(index) {
  const next=ordered[index];
  if (!next) return;
  current=index;
  const key=next.fullName.toLowerCase();
  const entries=Array.from(directory.children);
  entries.forEach((el,i)=>el.setAttribute('aria-pressed',String(i===index)));
  const active=entries[index].getBoundingClientRect(),box=directory.getBoundingClientRect();
  if (active.bottom>box.bottom) directory.scrollTop+=active.bottom-box.bottom;
  else if (active.top<box.top) directory.scrollTop+=active.top-box.top;
  projectSection.querySelector('.project-position').textContent=[index+1,ordered.length].map(n=>String(n).padStart(2,'0')).join(' / ');
  const old=projectSection.querySelector('.latest-project');
  if (old.dataset.slug===key) {
    old.dataset.edited=new Date(next.time).toISOString();
    scheduleProject();
    return;
  }
  const card=document.createElement('a');
  card.className='latest-project';card.href='https://github.com/'+next.fullName;
  card.dataset.slug=key;card.dataset.edited=new Date(next.time).toISOString();
  const template=artwork.get(key);
  if (template) card.append(template.content.cloneNode(true));
  else {
    const caption=document.createElement('div'),title=document.createElement('h3'),name=document.createElement('p');
    caption.className='caption';title.textContent=next.fullName.split('/')[1];name.textContent=next.fullName;
    caption.append(title,name);card.append(caption);
  }
  old.replaceWith(card);
  scheduleProject();
}
function renderProjects() {
  const rows=[...recentEdits.values()].sort((a,b)=>b.time-a.time ||
    (a.fullName.toLowerCase()<b.fullName.toLowerCase()?-1:1)).slice(0,projectLimit);
  const same=ordered.length===rows.length && rows.every((r,i)=>r.fullName===ordered[i].fullName);
  ordered=rows;
  if (same) {
    Array.from(directory.children).forEach((entry,i)=>{entry.dataset.edited=new Date(rows[i].time).toISOString()});
    const card=projectSection.querySelector('.latest-project');
    if (rows[current]) card.dataset.edited=new Date(rows[current].time).toISOString();
    return;
  }
  directory.replaceChildren(...rows.map((r,i)=>{
    const button=document.createElement('button'),number=document.createElement('span'),title=document.createElement('strong');
    button.type='button';button.className='project-entry';button.dataset.name=r.fullName;
    button.dataset.edited=new Date(r.time).toISOString();button.style.setProperty('--accent','var(--'+tones[i%tones.length]+')');
    number.textContent=String(i+1).padStart(2,'0');
    title.textContent=artwork.get(r.fullName.toLowerCase())?.content.querySelector('h3')?.textContent || r.fullName.split('/')[1];
    button.append(number,title);return button;
  }));
  showProject(0);
}
directory.addEventListener('click',event=>{
  const entry=event.target.closest('.project-entry');
  if (entry) showProject(Array.from(directory.children).indexOf(entry));
});
projectSection.addEventListener('mouseenter',()=>clearTimeout(timer));
projectSection.addEventListener('mouseleave',scheduleProject);
projectSection.addEventListener('focusin',()=>clearTimeout(timer));
projectSection.addEventListener('focusout',()=>queueMicrotask(scheduleProject));
motion.addEventListener('change',scheduleProject);
document.addEventListener('visibilitychange',scheduleProject);
renderProjects();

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
      for (const hit of commits) noteEdit(name,hit.commit.author.date,hit.commit.message);
    }));
  }
  async function releasedSnapshot() {
    const data = await readJSON('https://raw.githubusercontent.com/Hej28/Hej28/main/assets/workshop/projects.json',signal);
    if (Array.isArray(data)) for (const row of data) noteEdit(row.full_name,row.last_edited_at);
  }
  await Promise.allSettled([
    releasedSnapshot(), pushedBranches(),
    search('commits','author:Hej28','author-date',
      row=>noteEdit(row.repository.full_name,row.commit.author.date,row.commit.message)),
    search('issues','is:pr author:Hej28','created',
      row=>noteEdit(row.repository_url.split('/repos/')[1],row.created_at))
  ]);
  renderProjects();
}
