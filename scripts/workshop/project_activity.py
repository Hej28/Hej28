"""Rank repositories by Hej's own edits across owners, retaining confirmed private activity."""
from datetime import datetime, timedelta, timezone
import re
from urllib.error import HTTPError
from urllib.parse import urlencode

LOGIN = 'Hej28'
API = 'https://api.github.com'
REPO_NAME = re.compile(r'[\w.-]+/[\w.-]+', re.ASCII)


# Updating the carousel itself should not move this profile ahead of the
# projects it features. Other edits to the workshop still count as usual.
CAROUSEL_PREFIX = 'chore(carousel):'


def is_project_edit(name, subject):
    return not (name.lower() == f'{LOGIN}/{LOGIN}'.lower() and subject.startswith(CAROUSEL_PREFIX))


def latest_projects(records):
    latest = {}
    for row in records:
        name = row['full_name']
        if not REPO_NAME.fullmatch(name):
            raise ValueError('Unexpected GitHub repository name')
        stamp = datetime.fromisoformat(row['last_edited_at'].replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            raise ValueError('Edit time must include its time zone')
        utc = stamp.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
        key = name.lower()
        if key not in latest or utc > latest[key]['last_edited_at']:
            latest[key] = {'full_name': name, 'last_edited_at': utc}
    # Stable ordering for simultaneous commits, including mirrors.
    return sorted(sorted(latest.values(), key=lambda r: r['full_name'].lower()),
                  key=lambda r: r['last_edited_at'], reverse=True)


def pages(read, path, query, optional=False):
    page = 1
    while True:
        url = API + path + '?' + urlencode({**query, 'per_page': 100, 'page': page})
        try:
            data = read(url)
        except HTTPError as exc:
            if optional and (exc.code in (404, 409, 422) or
                             (exc.code == 403 and exc.headers.get('X-RateLimit-Remaining') != '0')):
                exc.close()
                return
            raise
        yield from data
        if len(data) < 100:
            return
        page += 1


def search_edits(read, resource, query, sort, date_key, since=None):
    # The search API exposes at most 1,000 results per query. Split busy periods before paging.
    start=datetime.fromisoformat(since.replace('Z','+00:00')) if since else datetime(2008,1,1,tzinfo=timezone.utc)
    until=datetime.now(timezone.utc).replace(hour=23,minute=59,second=59,microsecond=0)
    def window(begin,end):
        def stamp(d):
            return d.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        filters=f'{query} {date_key}:{stamp(begin)}..{stamp(end)}'
        page=1
        while True:
            params=urlencode({'q':filters,'sort':sort,'order':'desc','per_page':100,'page':page})
            data=read(f'{API}/search/{resource}?{params}')
            if data.get('incomplete_results'):
                raise RuntimeError('GitHub returned an incomplete project search')
            if data['total_count']>1000:
                span=int((end-begin).total_seconds())
                if span<1: raise RuntimeError('GitHub search limit for a single second')
                mid=begin+timedelta(seconds=span//2)
                yield from window(mid+timedelta(seconds=1),end)
                yield from window(begin,mid)
                return
            yield from data['items']
            if len(data['items'])<100 or page*100>=data['total_count']: return
            page+=1
    yield from window(start,until)


def refresh_catalog(previous, read, include_affiliations=False, since=None):
    records = list(previous)
    def record(name, when):
        records.append({'full_name': name, 'last_edited_at': when})

    for hit in search_edits(read,'commits',f'author:{LOGIN}','author-date','author-date',since):
        name = hit['repository']['full_name']
        if is_project_edit(name, hit['commit'].get('message', '')):
            record(name, hit['commit']['author']['date'])

    for hit in search_edits(read,'issues',f'is:pr author:{LOGIN}','created','created',since):
        record(hit['repository_url'].split('/repos/', 1)[1], hit['created_at'])

    # Commit search indexes default branches. Check the branches Hej pushed to as well.
    branches = set()
    for event in pages(read, f'/users/{LOGIN}/events', {}):
        if event['type'] == 'PushEvent' and event['actor']['login'].lower() == LOGIN.lower():
            name = event['repo']['name']
            ref = event['payload'].get('ref', '')
            if ref.startswith('refs/heads/') and (not since or event['created_at'] >= since):
                branches.add((name, ref[len('refs/heads/'):]))

    if include_affiliations:
        query = {'affiliation': 'owner,collaborator,organization_member', 'sort': 'pushed', 'direction': 'desc'}
        for repo in pages(read, '/user/repos', query):
            if since and repo['pushed_at'] and repo['pushed_at'] < since:
                break
            # A fork inherits upstream commits. Only inspect its personally pushed branches above.
            if repo['fork']:
                continue
            repo_name = repo['full_name']
            for branch in pages(read, f'/repos/{repo_name}/branches', {}, optional=True):
                branches.add((repo_name, branch['name']))

    for name, branch in sorted(branches):
        query = {'author': LOGIN, 'sha': branch}
        if since:
            query['since'] = since
        for hit in pages(read, f'/repos/{name}/commits', query, optional=True):
            if is_project_edit(name, hit['commit'].get('message', '')):
                record(name, hit['commit']['author']['date'])

    return latest_projects(records)
