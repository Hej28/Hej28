"""Refresh just Projects from GitHub and locally available remote-tracking branches."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from build_workshop import build
from update_profile import api, SNAPSHOT
from workshop.project_activity import API, LOGIN, is_project_edit, latest_projects, refresh_catalog


def github_git():
    candidates = [shutil.which('git'), '/Applications/GitHub Desktop.app/Contents/Resources/app/git/bin/git']
    for program in candidates:
        if program and Path(program).is_file():
            if subprocess.run([program, '--version'], capture_output=True).returncode == 0:
                return program
    raise RuntimeError('Git is required to read locally cloned projects')


def clone_roots(roots):
    skip = {'.git','node_modules','__pycache__','vendor','Pods','build','dist','.build','.venv'}
    for root in roots:
        if not root.is_dir():
            continue
        for current, dirs, files in os.walk(root):
            if '.git' in dirs or '.git' in files:
                yield Path(current)
            dirs[:] = [d for d in dirs if d not in skip and not d.startswith('.') and not d.endswith('.app')]


def local_edits(roots, read):
    # Use email identities attributed to this GitHub account, including commits signed as Saelin.
    data = read(API + '/search/commits?q=author%3A' + LOGIN + '&sort=author-date&order=desc&per_page=100')
    emails = {hit['commit']['author']['email'].casefold() for hit in data['items']
              if (hit.get('author') or {}).get('login','').casefold() == LOGIN.casefold()}
    github_email = re.compile(r'(?:\d+\+)?' + re.escape(LOGIN) + r'@users\.noreply\.github\.com', re.I)
    git = github_git()
    for root in clone_roots(roots):
        def run(*args):
            return subprocess.run([git, '-C', str(root), *args], capture_output=True, text=True,
                                  errors='replace', check=False).stdout
        remotes = run('remote', 'get-url', 'origin').strip()
        match = re.fullmatch(r'(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+/[\w.-]+?)(?:\.git)?/?',remotes,re.I)
        if not match:
            continue
        # --remotes excludes unpushed local work. Reduce the matches to one record per clone.
        rows = []
        for line in run('log', '--remotes=origin', '--format=%aI%x09%ae%x09%s').splitlines():
            date, email, subject = line.split('\t',2)
            if not is_project_edit(match[1],subject):
                continue
            if email.casefold() in emails or github_email.fullmatch(email):
                rows.append({'full_name':match[1], 'last_edited_at':date})
        if rows:
            yield latest_projects(rows)[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-root', action='append', type=Path,
                        help='Search this directory for GitHub clones (defaults to Desktop and Documents)')
    args = parser.parse_args()
    project_token = os.getenv('PROJECTS_READ_TOKEN')
    token = project_token or os.getenv('GH_TOKEN')
    def read(url):
        return api(url, headers={'Authorization':'Bearer '+token} if token else {})
    catalog_file = SNAPSHOT.with_name('projects.json')
    saved = json.loads(catalog_file.read_text()) if catalog_file.exists() else []
    saved = [r for r in saved if 'last_edited_at' in r and 'full_name' in r]
    roots = args.local_root or [Path.home()/'Desktop',Path.home()/'Documents']
    verified = latest_projects([*saved, *local_edits(roots, read)])
    projects = refresh_catalog(verified, read, include_affiliations=bool(project_token))
    catalog_file.write_text(json.dumps(projects, ensure_ascii=False, indent=2)+'\n')
    build()
    for project in projects:
        print(project['last_edited_at'], project['full_name'])


if __name__ == '__main__':
    main()
