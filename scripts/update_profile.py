"""Refresh the public metrics snapshot and rebuild the pixel profile."""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.request import Request, urlopen

from build_workshop import build
from workshop.project_activity import refresh_catalog
from wakatime_stats import load_weekly

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'assets/workshop/metrics.json'
QUERY = """
query($user: String!, $year: DateTime!, $start: DateTime!, $cursor: String) {
  user(login: $user) {
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, privacy: PUBLIC) {
      pageInfo { hasNextPage endCursor }
      nodes {
        nameWithOwner stargazerCount
        languages(first: 100, orderBy: {field: SIZE, direction: DESC}) {
          pageInfo { hasNextPage }
          edges { size node { name } }
        }
      }
    }
    year: contributionsCollection(from: $year) {
      totalCommitContributions totalPullRequestReviewContributions
    }
    recent: contributionsCollection(from: $start) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""

def api(url, payload=None, headers=None):
    request_headers = {'User-Agent': 'Hej28-profile', 'Accept': 'application/json'}
    request_headers.update(headers or {})
    body = json.dumps(payload).encode() if payload is not None else None
    if body:
        request_headers['Content-Type'] = 'application/json'
    request = Request(url, body, headers=request_headers)
    with urlopen(request, timeout=45) as response:
        return json.load(response)

def github_metrics(user, now):
    repos = user['repositories']['nodes']
    commits = user['year']['totalCommitContributions']
    reviews = user['year']['totalPullRequestReviewContributions']
    prs = user['pullRequests']['totalCount']
    issues = user['issues']['totalCount']
    stars = sum(repo['stargazerCount'] for repo in repos)
    followers = user['followers']['totalCount']
    sizes = {}
    for repo in repos:
        for edge in repo['languages']['edges']:
            name = edge['node']['name']
            sizes[name] = sizes.get(name,0) + edge['size']
    calendar = user['recent']['contributionCalendar']['weeks']
    last = now.date().isoformat()
    first_year_day=(now.date()-timedelta(days=364)).isoformat()
    year_days=[day for week in calendar for day in week['contributionDays'] if first_year_day<=day['date']<=last]
    board={'from':first_year_day, 'to':last,
           'days':{d['date']:d['contributionCount'] for d in year_days if d['contributionCount']>0}}
    return metrics_from_account(board,stars,commits,prs,issues,reviews,followers,sizes)

def activity_fields(board):
    end=datetime.fromisoformat(board['to']).date()
    start=max(datetime.fromisoformat(board['from']).date(),end-timedelta(days=30))
    values=[board['days'].get((start+timedelta(days=i)).isoformat(),0) for i in range((end-start).days+1)]
    peak=max([1]+values)
    return dict(calendar=board,first=start.isoformat(),last=end.isoformat(),activity=[round(v/peak,4) for v in values])

def metrics_from_account(board,stars,commits,prs,issues,reviews,followers,sizes):
    total=sum(sizes.values())
    langs=[{'name':name,'pct':round(100*value/total,1)} for name,value in
           sorted(sizes.items(), key=lambda row:(-row[1],row[0]))[:6] if total]
    stats=[['Stars',stars],[f"Commits ({board['to'][:4]})",commits],['PRs',prs],['Issues',issues]]
    return dict(stats=stats,languages=langs,rank=account_rank(stars,commits,prs,issues,reviews,followers),**activity_fields(board))

def account_rank(stars,commits,prs,issues,reviews,followers):
    # Existing github-readme-stats ranking formula. See scripts/rank-LICENSE.txt.
    def cdf(v):
        return 1 - 2**(-v)
    score = (2*cdf(commits/250) + 3*cdf(prs/50) + cdf(issues/25) + cdf(reviews/2)
             + 4*stars/(50+stars) + followers/(10+followers)) / 12
    levels = zip([1,12.5,25,37.5,50,62.5,75,87.5,100], ['S','A+','A','A-','B+','B','B-','C+','C'])
    return next(name for limit,name in levels if (1-score)*100 <= limit)


def authenticated_metrics(token,now):
    year=datetime(now.year,1,1,tzinfo=now.tzinfo)
    variables={'user':'Hej28','year':year.isoformat(),'start':(now-timedelta(days=364)).replace(hour=0,minute=0,second=0,microsecond=0).isoformat()}
    headers={'Authorization':'Bearer '+token}
    repositories={}
    while True:
        response=api('https://api.github.com/graphql',{'query':QUERY,'variables':variables},headers)
        if response.get('errors'): raise RuntimeError('GitHub statistics query failed')
        user=response['data']['user']
        for repo in user['repositories']['nodes']:
            name=repo['nameWithOwner']
            if repo['languages']['pageInfo']['hasNextPage']:
                sizes=api('https://api.github.com/repos/'+name+'/languages',headers=headers)
                repo['languages']['edges']=[{'node':{'name':lang},'size':size} for lang,size in sizes.items()]
            repositories[name]=repo
        page=user['repositories']['pageInfo']
        if not page['hasNextPage']: break
        variables['cursor']=page['endCursor']
    user['repositories']['nodes']=list(repositories.values())
    return github_metrics(user,now)

def weekly_metrics(now,credential=None):
    weekly, _, _ = load_weekly(api, credential or os.getenv('WAKATIME_ACCESS_TOKEN',''), os.getenv('WAKATIME_API_KEY',''), end=now.date())
    if weekly is None: return {'weekly':[], 'weekly_state':'unavailable'}
    rows=(weekly.get('languages') or [])[:5]
    state='updating' if weekly.get('is_up_to_date') is False else 'ready' if rows else 'empty'
    return dict(weekly=[dict(name=r['name'],time=r['text'],pct=r['percent']) for r in rows],weekly_state=state)

def refresh():
    now=datetime.now(ZoneInfo('Asia/Shanghai'))
    token=os.environ['GH_TOKEN']
    data=authenticated_metrics(token,now)
    week=weekly_metrics(now)
    if week['weekly_state']=='unavailable' and SNAPSHOT.exists():
        previous=json.loads(SNAPSHOT.read_text())
        if previous.get('weekly'):
            week=dict(weekly=previous['weekly'],weekly_state='ready',weekly_source='saved')
    data.update(week)
    previous=json.loads(SNAPSHOT.read_text()) if SNAPSHOT.exists() else {}
    observed=dict(previous.get('observed',{}))
    for source,fields in {'weekly':('weekly','weekly_state','weekly_source'),'account':('stats','rank','languages'),
                          'calendar':('calendar','first','last','activity')}.items():
        if source=='weekly' and week.get('weekly_source')=='saved': continue
        if source not in observed or any(data.get(k)!=previous.get(k) for k in fields):
            observed[source]=now.isoformat(timespec='seconds')
    data['observed']=observed
    catalog_file = SNAPSHOT.parent / 'projects.json'
    project_token = os.getenv('PROJECTS_READ_TOKEN')
    def read_projects(url):
        return api(url, headers={'Authorization': 'Bearer ' + (project_token or token)})
    projects = refresh_catalog(json.loads(catalog_file.read_text()), read_projects,
                               include_affiliations=bool(project_token))
    catalog_file.write_text(json.dumps(projects, ensure_ascii=False, indent=2) + '\n')
    SNAPSHOT.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    build()

if __name__=='__main__':
    refresh()
