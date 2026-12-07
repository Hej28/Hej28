import contextlib
from datetime import date,datetime
import io
import unittest
from unittest.mock import Mock,patch
from urllib.error import HTTPError, URLError

from build_workshop import get_cards,metrics_art
from update_profile import weekly_metrics
from wakatime_stats import load_weekly
from workshop.projects import public_projects
from workshop.visibility import public_label,public_metrics


class WeeklyStatsTests(unittest.TestCase):
    def test_private_labels_stay_out_of_saved_and_live_breakdowns(self):
        old=dict(weekly=[dict(name='Mail',time='2 mins'),dict(name='AI Prompt',time='4 mins')],
                 weekly_state='ready',stats=[],rank='C',languages=[],
                 weekly_details=dict(total='6 mins',project_count=2,
                     editors=[dict(name='Codex Vscode',text='4 mins'),dict(name='VS Code',text='2 mins')],
                     categories=[dict(name='AI Coding',text='6 mins')]))
        filtered=public_metrics(old)
        self.assertEqual(filtered['weekly_details']['total'],'6 mins')
        self.assertEqual(filtered['weekly_details']['project_count'],2)
        self.assertEqual(filtered['weekly_details']['editors'],[{'name':'VS Code','text':'2 mins'}])
        self.assertEqual(filtered['weekly_details']['categories'],[])
        self.assertEqual(len(old['weekly_details']['editors']),2)
        self.assertEqual(get_cards(old)[0][1],[
            ('Tracked time','6 mins'),('Tracked projects','2'),('Languages',''),('Mail','2 mins'),
            ('Editors',''),('VS Code','2 mins')])
        for name in ['Codex CLI','GitHub Copilot','AICoding','ChatGPT','Claude Code','Cursor','人工智能编程']:
            self.assertFalse(public_label(name),name)
        names=['org/MyAIProject','Feion2/Chess-Bot_AI-Homework','org/EmailClient']
        self.assertEqual([p['full_name'] for p in public_projects([{'full_name':n} for n in names])],names[1:])

    def test_every_language_and_separate_editor_breakdown_reach_the_card(self):
        languages=[{'name':f'Lang{i}','total_seconds':60*(i+1)} for i in range(9)]
        day={'languages':languages,'projects':[{'name':'hidden/example','total_seconds':60},
             {'name':'Unknown Project','total_seconds':120}], 'grand_total':{'total_seconds':2700},
             'editors':[{'name':'Editor','total_seconds':2700}],'categories':[{'name':'Coding','total_seconds':2700}]}
        weekly,_,_=load_weekly(Mock(return_value={'data':[day,day]}),'token',end=date(2026,12,8))
        with patch('update_profile.load_weekly',return_value=(weekly,'','')):
            data=weekly_metrics(datetime(2026,12,8))
        self.assertEqual(len(data['weekly']),9)
        self.assertEqual(data['weekly_details']['project_count'],1)
        self.assertNotIn('hidden/example',str(data))
        self.assertEqual(data['weekly_details']['total'],'1 hr 30 mins')
        data.update(stats=[],rank='C',languages=[],activity=[],first='2026-11-08',last='2026-12-08')
        rows=get_cards(data)[0][1]
        self.assertIn(('Editor','1 hr 30 mins'),rows)
        for mobile in (True,False):
            _,height,art=metrics_art(data,mobile)
            self.assertIn('Lang0',art)
            self.assertGreater(height,740)

    def test_oauth_header_and_precedence(self):
        data = {'languages': [{'name': 'Python', 'text': '1 hr', 'percent': 100}], 'is_up_to_date': True}
        fetch = Mock(return_value={'data': data})
        weekly, status, _ = load_weekly(fetch, ' personal-token\n', 'old-plugin-key')
        self.assertEqual(weekly, data)
        self.assertEqual(status, '最近 7 天 · WakaTime')
        self.assertEqual(fetch.call_args.kwargs['headers']['Authorization'], 'Bearer personal-token')
        self.assertNotIn('personal-token', fetch.call_args.args[0])

    def test_legacy_secret_can_contain_oauth_token(self):
        fetch = Mock(return_value={'data': {'languages': []}})
        load_weekly(fetch, legacy_key='personal-token')
        self.assertEqual(fetch.call_args.kwargs['headers']['Authorization'], 'Bearer personal-token')

    def test_missing_credentials_does_not_request(self):
        fetch = Mock()
        weekly, status, _ = load_weekly(fetch)
        self.assertIsNone(weekly)
        self.assertEqual(status, 'WakaTime 尚未連接')
        fetch.assert_not_called()

    def test_auth_errors_are_actionable_and_do_not_log_secrets(self):
        for code in (401, 403):
            with self.subTest(code=code):
                fetch = Mock(side_effect=HTTPError('https://example.invalid/secret-token', code, 'secret-token', {}, io.BytesIO(b'secret-token')))
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    weekly, status, _ = load_weekly(fetch, 'secret-token')
                self.assertIsNone(weekly)
                self.assertEqual(status, 'WakaTime 需要更新授權')
                self.assertIn(str(code), output.getvalue())
                self.assertNotIn('secret-token', output.getvalue())

    def test_empty_stats_and_calculating_stats_are_distinct(self):
        ready = load_weekly(Mock(return_value={'data': {'languages': [], 'is_up_to_date': True}}), 'token')
        pending = load_weekly(Mock(return_value={'data': {'languages': [], 'is_up_to_date': False}}), 'token')
        self.assertIsNotNone(ready[0])
        self.assertNotEqual(ready[1], pending[1])

    def test_transient_failures_and_invalid_payloads(self):
        for failure in (URLError('secret-token'), TimeoutError('secret-token'), HTTPError('https://example.invalid', 503, 'secret-token', {}, None)):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = load_weekly(Mock(side_effect=failure), 'secret-token')
            self.assertEqual(result[1], 'WakaTime 暫時無法更新')
            self.assertNotIn('secret-token', output.getvalue())
        for payload in ({}, {'data': None}, {'data': {'languages': 'invalid'}}):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertIsNone(load_weekly(Mock(return_value=payload), 'token')[0])
        with contextlib.redirect_stdout(io.StringIO()):
            limited = load_weekly(Mock(side_effect=HTTPError('https://example.invalid', 429, '', {}, None)), 'token')
        self.assertEqual(limited[1], 'WakaTime 稍後重試')


if __name__ == '__main__':
    unittest.main()
