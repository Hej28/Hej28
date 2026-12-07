import unittest
from datetime import date
from xml.etree.ElementTree import fromstring

from workshop.calendar_game import game, plan_routes, window_start


class CalendarGameTests(unittest.TestCase):
    def test_window_survives_new_year_and_leap_day(self):
        self.assertEqual(window_start(date(2024,2,29)),date(2023,9,1))
        self.assertEqual(window_start(date(2026,12,8)),date(2026,7,1))

    def test_only_current_window_counts(self):
        calendar={'from':'2025-12-09','to':'2026-12-08',
                  'days':{'2026-06-30':100,'2026-07-01':1,'2026-12-08':4,'2026-12-09':15},
                  'levels':{'2026-07-01':2,'2026-12-08':3}}
        for mobile in (True,False):
            body=fromstring('<svg>'+game(calendar,mobile)[2]+'</svg>')
            cells=body.findall('./g[@class="calendar-grid"]/rect')
            self.assertEqual(len(cells),161)
            self.assertEqual((cells[0].get('data-day'),cells[-1].get('data-day')),('2026-07-01','2026-12-08'))
            self.assertEqual({cell.get('fill') for cell in cells},{'none'})
            pellets=body.findall('.//*[@data-date]')
            self.assertEqual({p.get('data-date'):p.get('data-count') for p in pellets},
                             {'2026-07-01':'1','2026-12-08':'4'})
            self.assertEqual(len(body.findall('.//title')),len(pellets))
            self.assertFalse(body.findall('.//*[@data-level]'))
            labels=[node.text for node in body.findall('.//text')]
            self.assertNotIn('Less',labels)
            self.assertNotIn('More',labels)
            self.assertEqual(len(body.findall('.//*[@data-runner]')),1)
            self.assertIn('2026.07.01 — 2026.12.08',list(body.itertext()))

    def test_empty_calendar_shows_dates_without_pellets_or_players(self):
        for mobile in (True,False):
            calendar={'from':'2025-12-09','to':'2026-12-08','days':{}}
            body=fromstring('<svg>'+game(calendar,mobile)[2]+'</svg>')
            self.assertEqual(len(body.findall('./g[@class="calendar-grid"]/rect')),161)
            self.assertFalse(body.findall('.//*[@data-date]'))
            self.assertFalse(body.findall('.//*[@data-runner]'))
            self.assertIn('2026.07.01 — 2026.12.08',list(body.itertext()))

    def test_runner_boundaries_and_collision_free_paths(self):
        grid={(x,y) for x in range(26) for y in range(7)}
        for count,expected in [(0,0),(1,1),(8,1),(9,2),(16,2),(17,3),(24,3),(25,4),(182,4)]:
            with self.subTest(days=count):
                food=set(sorted(grid)[:count])
                routes=plan_routes(grid,food)
                self.assertEqual(len(routes),expected)
                covered=set()
                seen=set()
                for path,arrivals in routes:
                    self.assertFalse(covered.intersection(path))
                    covered.update(path)
                    self.assertTrue(set(path)<=grid)
                    for a,b in zip(path,path[1:]):
                        self.assertEqual(abs(a[0]-b[0])+abs(a[1]-b[1]),1)
                    for dot,beat in arrivals.items():
                        self.assertEqual(path.index(dot),beat)
                    self.assertFalse(seen.intersection(arrivals))
                    seen.update(arrivals)
                self.assertEqual(seen,food)
