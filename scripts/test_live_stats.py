import unittest
from datetime import date
from unittest.mock import Mock

from update_profile import activity_fields
from wakatime_stats import load_weekly
from workshop.public_activity import CalendarParser


class LiveStatsTests(unittest.TestCase):
    def test_official_calendar_counts_and_zero_dates(self):
        parser=CalendarParser()
        parser.feed('<td id="c1" data-date="2026-12-07"></td><td id="c2" data-date="2026-12-08"></td>'
                    '<tool-tip for="c1">No contributions on December 7th.</tool-tip>'
                    '<tool-tip for="c2">12 contributions on December 8th.</tool-tip>')
        self.assertEqual(parser.calendar(),{'2026-12-07':0,'2026-12-08':12})
        parser.feed('<td id="c3" data-date="2026-12-09"></td>')
        with self.assertRaises(ValueError): parser.calendar()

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
