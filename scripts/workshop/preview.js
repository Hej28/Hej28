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

const recentEdits = new Map();
function noteEdit(fullName, date) {
  if (typeof fullName !== 'string' || !/^[\w.-]+\/[\w.-]+$/.test(fullName)) return;
  const time = Date.parse(date);
  if (!Number.isFinite(time)) return;
  const key = fullName.toLowerCase();
  if (!recentEdits.has(key) || recentEdits.get(key).time < time) recentEdits.set(key, {fullName, time});
}
const projectSection=document.querySelector('.projects');
const original=projectSection.querySelector('.latest-project');
if (original.href) noteEdit(new URL(original.href).pathname.slice(1),original.dataset.edited);
const artwork=new Map([...document.querySelectorAll('template[data-project]')].map(t=>[t.dataset.project,t]));
function renderLatestProject() {
  const newest=[...recentEdits.values()].sort((a,b)=>b.time-a.time ||
    a.fullName.toLowerCase().localeCompare(b.fullName.toLowerCase(),'en'))[0];
  if (!newest) return;
  const key=newest.fullName.toLowerCase();
  const old=projectSection.querySelector('.latest-project');
  if (old.dataset.slug===key) {
    old.dataset.edited=new Date(newest.time).toISOString();
    return;
  }
  const card=document.createElement('a');
  card.className='latest-project';card.href='https://github.com/'+newest.fullName;
  card.dataset.slug=key;card.dataset.edited=new Date(newest.time).toISOString();
  const template=artwork.get(key);
  if (template) card.append(template.content.cloneNode(true));
  else {
    const caption=document.createElement('div'),title=document.createElement('h3'),name=document.createElement('p');
    caption.className='caption';title.textContent=newest.fullName.split('/')[1];name.textContent=newest.fullName;
    caption.append(title,name);card.append(caption);
  }
  old.replaceWith(card);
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
  renderLatestProject();
}
