"""Read the public contribution calendar and account totals when GraphQL credentials are absent."""
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import unescape
from html.parser import HTMLParser
import re
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .calendar_game import window_start
from .project_activity import API, LOGIN


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dates = {}
        self.counts = {}
        self.levels = {}
        self.tip = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'data-date' in attrs and 'id' in attrs:
            self.dates[attrs['id']] = attrs['data-date']
            if 'data-level' in attrs:
                self.levels[attrs['id']] = int(attrs['data-level'])
        if tag == 'tool-tip':
            self.tip = attrs.get('for')

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.tip = None

    def handle_data(self, data):
        if self.tip:
            match = re.match(r'^\s*(No|[\d,]+) contributions? on ', data)
            if match:
                self.counts[self.tip] = 0 if match[1]=='No' else int(match[1].replace(',',''))

    def calendar(self):
        if not self.dates or not self.dates.keys() <= self.counts.keys():
            raise ValueError('Incomplete GitHub contribution calendar')
        if any(bool(level)!=bool(self.counts[key]) for key,level in self.levels.items()):
            raise ValueError('GitHub contribution cells and counts disagree')
        return {day:self.counts[key] for key,day in self.dates.items()}


def html(url):
    headers = {'User-Agent':'Hej28-workshop', 'Accept-Language':'en-US', 'Accept':'text/html',
               'Cache-Control':'no-cache','X-Requested-With':'XMLHttpRequest'}
    with urlopen(Request(url,headers=headers), timeout=12) as response:
        return response.read().decode()


def public_calendar(today):
    first = min(date(today.year,1,1),window_start(today))
    days = {}
    minute=int(time.time()//60)
    for year in range(first.year,today.year+1):
        params = urlencode({'from':f'{year}-01-01','to':f'{year}-12-31','refresh':minute})
        parser = CalendarParser()
        parser.feed(html(f'https://github.com/users/{LOGIN}/contributions?{params}'))
        days.update(parser.calendar())
    days = {k:n for k,n in days.items() if first.isoformat()<=k<=today.isoformat()}
    if len(days) != (today-first).days+1:
        raise ValueError('Incomplete GitHub date range')
    return {'from':first.isoformat(),'to':today.isoformat(),'days':{d:n for d,n in days.items() if n}}


def monthly_activity(month):
    year, number = map(int,month.split('-'))
    params = urlencode({'tab':'contributions','from':month+'-01','to':f'{month}-{monthrange(year,number)[1]}'})
    page = html(f'https://github.com/{LOGIN}?{params}').partition('id="js-contribution-activity"')[2]
    if not page:
        raise ValueError('Missing GitHub activity timeline')
    words = ' '.join(unescape(re.sub('<[^>]+>',' ',page)).split())
    def total(pattern):
        return sum(int(n.replace(',','')) for n in re.findall(pattern,words,re.I))
    return total(r'Created ([\d,]+) commits? in '), total(r'Reviewed ([\d,]+) pull requests?')


def public_account(board, read, cache):
    year = board['to'][:4]
    active_months = {day[:7] for day in board['days'] if day.startswith(year)}
    def monthly(month):
        signature = tuple(sorted((d,n) for d,n in board['days'].items() if d.startswith(month)))
        key = ('month', month)
        if month==board['to'][:7] or cache.get(key, (None,))[0] != signature:
            cache[key] = (signature,monthly_activity(month))
        return cache[key][1]

    def repository_data():
        repos=[]
        page=1
        while True:
            batch=read(f'{API}/users/{LOGIN}/repos?type=owner&per_page=100&page={page}')
            repos.extend(batch)
            if len(batch)<100: break
            page+=1
        sizes={}
        for repo in repos:
            key=('languages',repo['full_name'])
            if cache.get(key,(None,))[0]!=repo['pushed_at'] or key not in cache:
                cache[key]=(repo['pushed_at'],read(API+'/repos/'+repo['full_name']+'/languages'))
            for name,value in cache[key][1].items():
                sizes[name]=sizes.get(name,0)+value
        return sum(repo['stargazers_count'] for repo in repos),sizes

    def issues(kind):
        query=urlencode({'q':f'author:{LOGIN} is:{kind}','per_page':1})
        result=read(API+'/search/issues?'+query)
        if result.get('incomplete_results'): raise ValueError('Incomplete issue search')
        return result['total_count']

    with ThreadPoolExecutor(max_workers=5) as pool:
        repo_future=pool.submit(repository_data)
        pr_future=pool.submit(issues,'pr')
        issue_future=pool.submit(issues,'issue')
        followers_future=pool.submit(read,API+'/users/'+LOGIN)
        amounts=list(pool.map(monthly,sorted(active_months)))
    stars,sizes=repo_future.result()
    return (stars,sum(c for c,_ in amounts),pr_future.result(),issue_future.result(),
            sum(r for _,r in amounts),followers_future.result()['followers'],sizes)
