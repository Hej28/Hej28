// The live service computes the figures and paths once for all views.
const liveCalendar=document.querySelector('.pacman');
const metricCards=[...document.querySelectorAll('.metric')];
const chartNS='http://www.w3.org/2000/svg';
const knownStatus={live:'Checked directly with the source',published:'Latest published statistics',saved:'Showing the last available statistics',unavailable:'Source unavailable'};
function reportSource(card,state) {
  const heading=card.querySelector('h2');
  if (!heading) return;
  heading.title=knownStatus[state] || knownStatus.saved;
  let label=heading.querySelector('.sync-state');
  if (!label) { label=document.createElement('small'); label.className='sync-state'; heading.append(label); }
  label.textContent=state==='saved'?'Saved':state==='unavailable'?'Unavailable':state==='published' && card===metricCards[0]?'Published':'';
  label.hidden=!label.textContent;
  card.dataset.source=state;
}

function renderStats(bundle) {
  for (const [i, [,rows]] of bundle.cards.entries()) {
    const list=metricCards[i].querySelector('ul');
    const key=JSON.stringify(rows);
    if (list.dataset.rows!==key) {
      list.replaceChildren(...rows.map(([name,value])=>{
        const row=document.createElement('li'), title=document.createElement('span'), count=document.createElement('b');
        if (i===0 && value==='' && ['Languages','Editors','Activity types'].includes(name)) {
          row.className='week-group';row.textContent=name;return row;
        }
        title.textContent=name;count.textContent=String(value);row.append(title,count);return row;
      }));
      list.dataset.rows=key;
    }
    reportSource(metricCards[i],i===0?bundle.states.weekly:bundle.states.account);
  }
  const chart=document.querySelector('.metric.activity svg'), activity=bundle.activity;
  const key=JSON.stringify(activity);
  if (chart.dataset.series!==key) {
    chart.querySelectorAll('rect').forEach(bar=>bar.remove());
    const step=1000/activity.values.length;
    for (const [i,value] of activity.values.entries()) {
      const height=Math.max(2,Math.round(value*80)), bar=document.createElementNS(chartNS,'rect');
      const shade=value===0?'line':value<.34?'mintText':value<.67?'aqua':'violet';
      for (const [name,v] of Object.entries({x:i*step+step*.13,y:80-height,width:step*.74,height,fill:'var(--'+shade+')'})) bar.setAttribute(name,v);
      chart.append(bar);
    }
    const axis=document.querySelector('.metric.activity .axis');
    axis.firstElementChild.textContent=activity.first.slice(5);
    axis.lastElementChild.textContent=activity.last.slice(5);
    chart.dataset.series=key;
  }
  reportSource(chart.closest('article'),bundle.states.calendar);
}

// Only the calendar renderer's shapes, numeric geometry and Pac-Man keyframes are accepted.
function calendarSVG(markup) {
  const svg=new DOMParser().parseFromString(markup,'image/svg+xml').documentElement;
  const tags=new Set(['svg','title','style','g','rect','text','circle','path']);
  const attrs=new Set('xmlns viewBox role aria-label aria-hidden x y width height fill stroke stroke-width rx class transform d cx cy r opacity font-family font-size text-anchor'.split(' '));
  if (svg.localName!=='svg' || svg.namespaceURI!==chartNS) throw Error('Invalid calendar');
  for (const node of [svg,...svg.querySelectorAll('*')]) {
    if (node.namespaceURI!==chartNS || !tags.has(node.localName)) throw Error('Invalid calendar element');
    for (const {name,value} of node.attributes) {
      if (!attrs.has(name) && !/^data-(day|date|count|owner|runner)$/.test(name)) throw Error('Invalid calendar attribute');
      if ((name==='fill'||name==='stroke') && !/^(none|#[\da-f]{3,8}|var\(--[a-zA-Z\d]+\))$/i.test(value)) throw Error('Invalid paint');
    }
    if (node.localName==='style' && /url\s*\(/i.test(node.textContent)) throw Error('Invalid resource');
    if (node.localName==='style' && !/^[\w\s.{}%():,;\[\]-]+$/.test(node.textContent.replace(/@keyframes pm-(small|wide)-|@media\(prefers-reduced-motion:reduce\)/g,''))) throw Error('Invalid animation');
  }
  return document.importNode(svg,true);
}
const lastFigures=new Map();
function visibleCardRows(rows,index) {
  const visible=rows.filter(([label])=>typeof label==='string' && publicLabel(label));
  if (index!==0) return visible;
  const isGroup=([name,value])=>value==='' && ['Languages','Editors','Activity types'].includes(name);
  return visible.filter((row,i)=>!isGroup(row) || (i+1<visible.length && !isGroup(visible[i+1])));
}
function acceptObservation(section,value,bundle) {
  const status=bundle.states[section], date=Date.parse(bundle.observed?.[section])||0;
  const last=lastFigures.get(section);
  if (last && status!=='live' && (status==='saved' || status==='unavailable' ||
      date<last.date || (!date && last.status==='live'))) {
    bundle.states[section]='saved';
    return last.value;
  }
  lastFigures.set(section,{status,date,value});
  return value;
}
function applyBundle(bundle) {
  if (bundle?.version!==1 || !Array.isArray(bundle.projects) || bundle.cards?.length!==3 ||
      !bundle.cards.every(c=>Array.isArray(c?.[1]) && c[1].every(r=>Array.isArray(r) && r.length===2)) ||
      !Array.isArray(bundle.activity?.values) || !bundle.activity.values.every(v=>Number.isFinite(v)&&v>=0&&v<=1) ||
      !bundle.states || bundle.games?.length!==2 || !bundle.calendarRevision) throw Error('Incomplete statistics');
  bundle.cards=bundle.cards.map(([name,rows],i)=>[name,visibleCardRows(rows,i)]);
  bundle.cards[0]=acceptObservation('weekly',bundle.cards[0],bundle);
  [bundle.cards[1],bundle.cards[2]]=acceptObservation('account',bundle.cards.slice(1),bundle);
  [bundle.calendarRevision,bundle.games,bundle.activity]=acceptObservation('calendar',
      [bundle.calendarRevision,bundle.games,bundle.activity],bundle);
  if (liveCalendar.dataset.revision!==bundle.calendarRevision) {
    const [wide,small]=bundle.games.map(calendarSVG);
    liveCalendar.querySelector('.wide').replaceChildren(wide);liveCalendar.querySelector('.small').replaceChildren(small);
    liveCalendar.dataset.revision=bundle.calendarRevision;
  }
  liveCalendar.dataset.source=bundle.states.calendar;
  renderStats(bundle);
  for (const row of bundle.projects) noteEdit(row.full_name,row.last_edited_at);
  renderProjects();
  projectSection.dataset.source=bundle.states.projects;
}

const publishedFeed='https://raw.githubusercontent.com/Hej28/Hej28/main/assets/workshop/live.json';
const localFile=location.protocol==='file:';
let lastCheck=0,checking=false,lastPublicSearch=0;
async function refreshWorkshop() {
  if (checking || document.hidden || Date.now()-lastCheck<55000) return;
  lastCheck=Date.now();checking=true;
  try {
    const urls=[];
    if (root.dataset.liveBase) urls.push(root.dataset.liveBase+'/api/live');
    else if (localFile) urls.push('http://127.0.0.1:8741/api/live');
    else if (!location.hostname.endsWith('.github.io')) urls.push(new URL('api/live',location.href).href);
    if (!localFile) urls.push(new URL('assets/workshop/live.json',location.href).href);
    urls.push(publishedFeed);
    let loaded=false;
    for (const [i,url] of urls.entries()) {
      try { applyBundle(await readJSON(url,AbortSignal.timeout(i===0?30000:6000))); loaded=true;break; }
      catch { /* Try the next available source. */ }
    }
    if (!loaded) {
      metricCards.filter((_,i)=>i!==3).forEach(card=>reportSource(card,'saved'));
      liveCalendar.dataset.source='saved';
    }
    if ((!loaded || projectSection.dataset.source!=='live') && Date.now()-lastPublicSearch>=300000) {
      lastPublicSearch=Date.now();await syncProjects();
    }
  } finally { checking=false; }
}
refreshWorkshop();
setInterval(refreshWorkshop,60000);
window.addEventListener('focus',refreshWorkshop);
window.addEventListener('online',()=>{lastCheck=0;refreshWorkshop()});
document.addEventListener('visibilitychange',refreshWorkshop);
