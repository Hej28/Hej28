import unittest
from urllib.parse import parse_qs, urlsplit
from urllib.error import HTTPError

from workshop.project_activity import latest_projects, refresh_catalog


def edit(name, stamp):
    return {'full_name': name, 'last_edited_at': stamp}


class TestProjectActivity(unittest.TestCase):
    def test_all_distinct_repositories_in_edit_order(self):
        rows = [edit(f'Team/p{i}', f'2026-11-0{i}T14:00:00Z') for i in range(1,8)]
        rows += [edit('team/P4','2026-11-09T00:30:00+08:00'), edit('Other/p4','2026-11-08T17:00:00Z')]
        self.assertEqual([r['full_name'] for r in latest_projects(rows)],
                         ['Other/p4','team/P4','Team/p7','Team/p6','Team/p5','Team/p3','Team/p2','Team/p1'])

    def test_carousel_update_does_not_bump_its_own_profile(self):
        def read(url):
            path = urlsplit(url).path
            if path == '/search/commits':
                def hit(name, title, day):
                    return {'repository': {'full_name': name}, 'commit': {
                        'message': title, 'author': {'date': f'2026-12-{day}T12:00:00Z'}}}
                return {'total_count': 3, 'items': [
                    hit('Hej28/Hej28', 'chore(carousel): refresh the five projects', 13),
                    hit('Hej28/demo', 'chore(carousel): add a demo', 12),
                    hit('Hej28/Hej28', 'Build a new profile theme', 11)]}
            if path == '/search/issues':
                return {'total_count': 0, 'items': []}
            if path == '/users/Hej28/events':
                return []
            self.fail(path)
        rows = refresh_catalog([], read)
        self.assertEqual(rows, [edit('Hej28/demo', '2026-12-12T12:00:00Z'),
                                edit('Hej28/Hej28', '2026-12-11T12:00:00Z')])

    def test_auto_discovery_includes_team_prs_private_cache_and_feature_branches(self):
        def read(url):
            path, query = urlsplit(url).path, parse_qs(urlsplit(url).query)
            if path.startswith('/search/'):
                self.assertIn('author:Hej28',query['q'][0])
                data = ({'repository':{'full_name':'Org/code'},'commit':{'author':{'date':'2026-12-01T14:00:00Z'}}}
                        if path.endswith('commits') else
                        {'repository_url':'https://api.github.com/repos/Team/PR','created_at':'2026-12-02T11:00:00Z',
                         'updated_at':'2026-12-08T00:00:00Z'})
                return {'items':[data],'total_count':1}
            if path == '/users/Hej28/events':
                return [{'type':'ForkEvent','repo':{'name':'Hej28/Untouched'}},
                        {'type':'PushEvent','actor':{'login':'Hej28'},'created_at':'2026-12-03T11:00:00Z',
                         'repo':{'name':'Org/branch'},'payload':{'ref':'refs/heads/feature'}}]
            if path == '/user/repos':
                return [{'full_name':'School/Lab','fork':False,'pushed_at':'2026-12-08T00:00:00Z'},
                        {'full_name':'School/Hidden','fork':False,'pushed_at':'2026-12-05T00:00:00Z'}]
            if path.endswith('/Hidden/branches'):
                raise HTTPError(url,404,'Not Found',{},None)
            if path.endswith('/Lab/branches'):
                return [{'name':'main'}]
            if path.endswith('/commits'):
                self.assertEqual(query['author'],['Hej28'])
                if path.endswith('/Lab/commits'):
                    return []  # Only other people edited this branch.
                self.assertEqual(query['sha'],['feature'])
                return [{'commit':{'author':{'date':'2026-12-04T00:00:00Z'}}}]
            self.fail(path)
        old = [edit('School/Hidden','2026-12-03T00:00:00Z')]
        self.assertEqual([r['full_name'] for r in refresh_catalog(old, read, True)],
                         ['Org/branch','School/Hidden','Team/PR','Org/code'])


if __name__ == '__main__':
    unittest.main()
