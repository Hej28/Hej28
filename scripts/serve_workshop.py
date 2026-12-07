"""Serve the workshop and its on-demand statistics feed using only the standard library."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Lock
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

from build_workshop import ROOT, OUT, live_payload, metrics_art, project_strip, themed_svg
from update_profile import activity_fields, authenticated_metrics, metrics_from_account, weekly_metrics
from sync_projects import local_edits
from workshop.calendar_game import game
from workshop.projects import display_project
from workshop.project_activity import latest_projects, refresh_catalog
from workshop.public_activity import public_account, public_calendar

RAW='https://raw.githubusercontent.com/Hej28/Hej28/main/'
RECOVERABLE=(OSError, ValueError, KeyError, RuntimeError, ElementTree.ParseError)


class GitHubReader:
    """Use conditional GitHub reads and respect the service's advertised retry time."""
    def __init__(self, token=None):
        self.token=token
        self.cache={}
        self.limited_until={}
        self.lock=Lock()

    def __call__(self,url):
        resource='search' if '/search/' in url else 'core'
        with self.lock:
            previous=self.cache.get(url)
            if self.limited_until.get(resource,0)>time.time():
                raise RuntimeError('GitHub rate limit')
        headers={'User-Agent':'Hej28-workshop','Accept':'application/vnd.github+json'}
        if self.token: headers['Authorization']='Bearer '+self.token
        if previous and previous[0]: headers['If-None-Match']=previous[0]
        try:
            with urlopen(Request(url,headers=headers),timeout=12) as r:
                data=json.load(r)
                with self.lock:
                    if len(self.cache)>=768 and url not in self.cache:
                        self.cache.pop(next(iter(self.cache)))
                    self.cache[url]=(r.headers.get('ETag'),data)
                return data
        except HTTPError as error:
            if previous and error.code==304:
                error.close()
                return previous[1]
            if error.code in (403,429) and ('Retry-After' in error.headers or error.headers.get('X-RateLimit-Remaining')=='0'):
                until=float(error.headers.get('X-RateLimit-Reset',0)) or time.time()+float(error.headers.get('Retry-After',60))
                with self.lock:self.limited_until[resource]=until
            raise


def published_week():
    # The existing profile publishes aggregate weekly durations, even before this redesign is deployed.
    try:
        with urlopen(RAW+'assets/workshop/metrics.json',timeout=6) as r:
            data=json.load(r)
        result={k:data[k] for k in ('weekly','weekly_state','weekly_source','weekly_details') if k in data}
        result.setdefault('weekly_details',{})
        result['weekly_observed']=data.get('observed',{}).get('weekly')
        return result
    except HTTPError as error:
        if error.code!=404: raise
        error.close()
    with urlopen(RAW+'assets/dashboard/overview.svg',timeout=6) as r:
        svg=ElementTree.fromstring(r.read())
    words=[node.text or '' for node in svg.iter('{http://www.w3.org/2000/svg}text')]
    start=next((i+2 for i,w in enumerate(words) if w.endswith('/ This week')),len(words))
    rows=[]
    for i in range(start,len(words)-2,3):
        if not re.fullmatch(r'[\d.]+%',words[i+2]): break
        rows.append(dict(name=words[i],time=words[i+1],pct=float(words[i+2][:-1])))
    if not rows: raise ValueError('Published weekly totals unavailable')
    return dict(weekly=rows,weekly_state='ready',weekly_details={})


class Workshop:
    def __init__(self, local=True):
        self.data=json.loads((OUT/'metrics.json').read_text())
        self.projects=json.loads((OUT/'projects.json').read_text())
        self.token=os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
        self.project_token=os.getenv('PROJECTS_READ_TOKEN')
        self.read=GitHubReader(self.project_token or self.token)
        self.cache={}
        self.next_check=0
        self.lock=Lock()
        self.local=local
        self.last_catalog=None
        self.last_full=None
        self.bundle=None

    def catalog(self, now):
        full=self.last_full!=now.date()
        since=None if full or not self.last_catalog else (self.last_catalog-timedelta(days=1)).astimezone(ZoneInfo('UTC')).strftime('%Y-%m-%dT00:00:00Z')
        prior=self.projects
        if self.local and not self.project_token:
            try:
                with urlopen(RAW+'assets/workshop/projects.json',timeout=4) as response:
                    remote=json.load(response)
                prior=latest_projects([*prior,*(r for r in remote if 'last_edited_at' in r)])
            except RECOVERABLE:
                pass
        projects=refresh_catalog(prior,self.read,bool(self.project_token),since)
        if self.local:
            roots=[Path.home()/'Desktop',Path.home()/'Documents']
            projects=latest_projects([*projects,*local_edits(roots,self.read)])
        self.last_catalog=now
        self.last_full=now.date()
        return projects

    def weekly(self, now):
        credential=os.getenv('WAKATIME_ACCESS_TOKEN') or os.getenv('WAKATIME_API_KEY')
        if not credential and self.local and sys.platform=='darwin':
            entry=subprocess.run(['/usr/bin/security','find-generic-password','-a','Hej28','-s','Hej28 Workshop WakaTime','-w'],
                                 capture_output=True,text=True,timeout=8)
            if entry.returncode==0: credential=entry.stdout.strip()
        if credential:
            result=weekly_metrics(now,credential)
            if result['weekly_state']=='unavailable': raise ValueError('Weekly totals unavailable')
            return result,'live'
        result=published_week()
        return result,result.get('weekly_source','published' if result['weekly_state']!='unavailable' else 'unavailable')

    def snapshot(self):
        with self.lock:
            if self.bundle and time.monotonic()<self.next_check:
                return self.bundle,self.data,self.bundle['projects']
            now=datetime.now(ZoneInfo('Asia/Shanghai'))
            data=dict(self.data)
            states=dict(weekly='saved',account='saved',calendar='saved',projects='saved')
            with ThreadPoolExecutor(max_workers=3) as pool:
                week=pool.submit(self.weekly,now)
                catalog=pool.submit(self.catalog,now)
                try:
                    board=public_calendar(now.date())
                    data.update(activity_fields(board))
                    states['calendar']='live'
                except RECOVERABLE as exc:
                    print('GitHub calendar:',type(exc).__name__,flush=True)
                try:
                    if self.token:
                        account=authenticated_metrics(self.token,now)
                    elif states['calendar']=='live':
                        account=metrics_from_account(board,*public_account(board,self.read,self.cache))
                    else:
                        raise ValueError('Account totals require a current calendar')
                    data.update({k:account[k] for k in ('stats','rank','languages')})
                    states['account']='live'
                except RECOVERABLE as exc:
                    print('GitHub figures:',type(exc).__name__,flush=True)
                try:
                    result,states['weekly']=week.result()
                    data.update(result)
                except RECOVERABLE as exc:
                    if not data.get('weekly') and data.get('weekly_state')!='ready': states['weekly']='unavailable'
                    print('Weekly figures:',type(exc).__name__,flush=True)
                try:
                    self.projects=catalog.result()
                    states['projects']='live'
                except RECOVERABLE as exc:
                    print('Project discovery:',type(exc).__name__,flush=True)
            observed=dict(self.data.get('observed',{}))
            for source in ('weekly','account','calendar'):
                if states[source]=='live': observed[source]=now.isoformat(timespec='seconds')
            if states['weekly']=='published': observed['weekly']=data.pop('weekly_observed',None)
            data['observed']=observed
            self.data=data
            self.bundle=live_payload(data,self.projects,states=states)
            self.next_check=time.monotonic()+55
            return self.bundle,self.data,self.bundle['projects']


class Handler(BaseHTTPRequestHandler):
    def allowed_client(self):
        if not self.server.workshop.local: return True
        host=self.headers.get('Host','')
        origin=self.headers.get('Origin')
        return host in (f'localhost:{self.server.server_port}',f'127.0.0.1:{self.server.server_port}') and origin in (None,'null','http://'+host)

    def reply(self,body,kind):
        tag='"'+sha256(body).hexdigest()+'"'
        unchanged=self.headers.get('If-None-Match')==tag
        self.send_response(304 if unchanged else 200)
        self.send_header('ETag',tag)
        self.send_header('Cache-Control','no-cache')
        self.send_header('Content-Type',kind)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Access-Control-Allow-Origin','null' if self.server.workshop.local else '*')
        self.send_header('Content-Length',str(0 if unchanged else len(body)))
        self.end_headers()
        if not unchanged and self.command!='HEAD':
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass

    def do_OPTIONS(self):
        if not self.allowed_client(): return self.send_error(403)
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin','null' if self.server.workshop.local else '*')
        self.send_header('Access-Control-Allow-Methods','GET, HEAD, OPTIONS')
        self.send_header('Access-Control-Allow-Private-Network','true')
        self.end_headers()

    def do_GET(self):
        if not self.allowed_client(): return self.send_error(403)
        path=urlsplit(self.path).path
        if path=='/health': return self.reply(b'hej28-workshop-v1','text/plain')
        if path in ('/','/index.html'):
            return self.reply((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        image=re.fullmatch(r'/images/(pacman|metrics|projects)(-mobile)?(-dark)?\.svg',path)
        if path!='/api/live' and not image:
            return self.send_error(404)
        bundle,data,projects=self.server.workshop.snapshot()
        if not image:
            return self.reply(json.dumps(bundle,ensure_ascii=False,separators=(',',':')).encode(),'application/json')
        name,mobile,dark=image.groups()
        if name=='pacman': art=game(data['calendar'],bool(mobile))
        elif name=='metrics': art=metrics_art(data,bool(mobile))
        else: art=project_strip([display_project(row) for row in projects],bool(mobile))
        markup=themed_svg(*art,name.title(),'dark' if dark else 'light')
        self.reply(markup.encode(),'image/svg+xml')

    do_HEAD=do_GET


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host',default='127.0.0.1')
    parser.add_argument('--port',type=int,default=8741)
    parser.add_argument('--open',action='store_true',help='Open the local workshop in a browser')
    args=parser.parse_args()
    server=ThreadingHTTPServer((args.host,args.port),Handler)
    server.workshop=Workshop(local=args.host in ('127.0.0.1','localhost'))
    print(f'Workshop ready at http://{args.host}:{args.port}/',flush=True)
    if args.open:
        import webbrowser
        webbrowser.open(f'http://{args.host}:{args.port}/')
    server.serve_forever()


if __name__=='__main__':
    main()
