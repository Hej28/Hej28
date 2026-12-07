import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
from unittest.mock import Mock, patch

import update_profile
from update_profile import activity_fields
from wakatime_stats import load_weekly
from workshop.public_activity import CalendarParser


class LiveStatsTests(unittest.TestCase):
    def test_small_repository_languages_reach_the_profile(self):
        from build_workshop import get_cards
        sizes={'A':100000,**{f'Lang{i}':i for i in range(1,9)},'Empty':0}
        board={'from':'2026-12-01','to':'2026-12-08','days':{}}
        account=update_profile.metrics_from_account(board,0,0,0,0,0,0,sizes)
        rows=get_cards(dict(weekly=[],weekly_state='empty',**account))[2][1]
        self.assertEqual(len(rows),9)
        self.assertEqual(rows[-1],('Lang1','<0.1%'))

    def test_official_calendar_counts_and_zero_dates(self):
        parser=CalendarParser()
        parser.feed('<td id="c1" data-date="2026-12-07"></td><td id="c2" data-date="2026-12-08"></td>'
                    '<tool-tip for="c1">No contributions on December 7th.</tool-tip>'
                    '<tool-tip for="c2">12 contributions on December 8th.</tool-tip>')
        self.assertEqual(parser.calendar(),{'2026-12-07':0,'2026-12-08':12})
        parser.feed('<td id="c3" data-date="2026-12-09"></td>')
        with self.assertRaises(ValueError): parser.calendar()

    def test_private_calendar_uses_counts_and_rejects_a_mismatched_level(self):
        parser=CalendarParser()
        parser.feed('<td id="day" data-date="2026-12-06" data-level="4"></td>'
                    '<tool-tip for="day">34 contributions on December 6th.</tool-tip>')
        self.assertEqual(parser.calendar(),{'2026-12-06':34})
        parser.feed('<tool-tip for="day">No contributions on December 6th.</tool-tip>')
        with self.assertRaises(ValueError): parser.calendar()

    def test_scheduled_refresh_uses_shared_dates_even_if_project_discovery_fails(self):
        public={'from':'2026-01-01','to':'2026-12-08','days':{'2026-12-06':34,'2026-12-07':8}}
        limited={**public,'days':{'2026-12-07':1}}
        account=dict(stats=[['Stars',1]],rank='C',languages=[],**activity_fields(limited))
        with TemporaryDirectory() as directory:
            metrics=Path(directory)/'metrics.json'
            metrics.write_text(json.dumps(account))
            metrics.with_name('projects.json').write_text('[{"full_name":"example/demo","last_edited_at":"2026-12-07T00:00:00Z"}]')
            with patch.object(update_profile,'SNAPSHOT',metrics), patch.dict('os.environ',{'GH_TOKEN':'test'}), \
                 patch.object(update_profile,'authenticated_metrics',return_value=account), \
                 patch.object(update_profile,'weekly_metrics',return_value={'weekly':[],'weekly_state':'empty'}), \
                 patch.object(update_profile,'refresh_catalog',side_effect=OSError('offline')), \
                 patch.object(update_profile,'public_calendar',side_effect=[public,OSError('offline')]), \
                 patch.object(update_profile,'build'):
                update_profile.refresh()
                saved=json.loads(metrics.read_text())
                self.assertEqual(saved['calendar'],public)
                self.assertEqual(saved['projects_source'],'saved')
                update_profile.refresh()
                retained=json.loads(metrics.read_text())
                self.assertEqual(retained['calendar'],public)
                self.assertEqual(retained['calendar_source'],'saved')

    def test_current_day_enters_both_the_calendar_and_activity_series(self):
        board={'from':'2026-07-01','to':'2026-12-08','days':{'2026-12-07':8}}
        before=activity_fields(board)
        after=activity_fields({**board,'days':{**board['days'],'2026-12-08':4}})
        self.assertEqual(before['activity'][-2:],[1.0,0.0])
        self.assertEqual(after['activity'][-2:],[1.0,0.5])
        self.assertEqual(after['calendar']['days']['2026-12-08'],4)

    def test_seven_daily_summaries_include_todays_time(self):
        fetch=Mock(return_value={'data':[{'languages':[{'name':'Swift','total_seconds':1800}]},
                                         {'languages':[{'name':'Swift','total_seconds':1800},
                                                       {'name':'Python','total_seconds':1200}]}]})
        weekly,_,_=load_weekly(fetch,'example',end=date(2026,12,8))
        self.assertEqual(weekly['languages'],[dict(name='Swift',text='1 hr',percent=75),
                                              dict(name='Python',text='20 mins',percent=25)])
        self.assertIn('summaries?start=2026-12-02&end=2026-12-08',fetch.call_args.args[0])
        self.assertEqual(fetch.call_args.kwargs['headers']['Authorization'],'Bearer example')
