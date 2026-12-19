"""Checks of the status rules. Run: python -m unittest discover updater"""
import os, sys, unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import update as u

NOW = datetime(2026, 12, 19, 6, 0, tzinfo=timezone.utc)
SHAPES = {"a-b": [[84.0, 28.0], [84.1, 28.0]], "b-c": [[84.1, 28.0], [84.2, 28.0]]}


def rep(cond, outlet, hours_ago, seg="a-b"):
    return {"segment": seg, "condition": cond, "reason": "landslide at X", "reopening": "", "confidence": "high",
            "outlet": outlet, "url": "https://example.com/" + outlet, "published": u.iso(NOW - timedelta(hours=hours_ago))}


def dor(start_h=-5, eta_h=5, end_h=None, lat=28.0, kind="CLOSED", **kw):
    f = lambda h: None if h is None else (NOW + timedelta(hours=h)).astimezone(u.NPT).strftime("%Y-%m-%d %H:%M:%S")
    return {"latitude": str(lat), "longitude": "84.05", "closure_type": kind, "closure_reason": "Landslide", "location": "X",
            "contact_person": "Someone 9800000000", "date_roadblock_start": f(start_h),
            "date_roadblock_end_estimated": f(eta_h), "date_roadblock_end": f(end_h), **kw}


class News(unittest.TestCase):
    def state(self, *r):
        return u.news_status(list(r), NOW)[0].get("a-b", {}).get("state")

    def test_rules(self):
        self.assertEqual(self.state(rep("blocked", "A", 2)), "caution")
        self.assertEqual(self.state(rep("blocked", "A", 2), rep("blocked", "A", 1)), "caution")  # same outlet twice
        self.assertEqual(self.state(rep("blocked", "A", 2), rep("blocked", "B", 1)), "closed")
        self.assertEqual(self.state(rep("restricted", "A", 2), rep("restricted", "B", 1)), "caution")
        self.assertEqual(self.state(rep("blocked", "A", 5), rep("blocked", "B", 4), rep("restricted", "C", 1)), "caution")
        self.assertIsNone(self.state(rep("blocked", "A", 5), rep("blocked", "B", 4), rep("reopened", "C", 1)))
        self.assertEqual(self.state(rep("reopened", "C", 5), rep("blocked", "A", 1)), "caution")
        self.assertIsNone(self.state(rep("blocked", "A", 40), rep("blocked", "B", 37)))  # expired

    def test_dated_restrictions(self):
        items = [{"outlet": "A", "url": "https://example.com/1", "published": NOW - timedelta(days=3)}]
        ans = lambda a, b, c="restricted": {"reports": [{"item": 0, "segment": "a-b", "condition": c, "reason": "nightly", "reopening": "",
                                                         "from": a, "until": b, "confidence": "high"}]}
        st = lambda *a: self.state(*u.clean_reports(ans(*a), items, SHAPES))
        self.assertEqual(st("2026-12-18", "2027-01-10"), "caution")
        self.assertIsNone(st("2026-12-22", "2027-01-20"))   # not started yet
        self.assertIsNone(st("2026-12-17", "2026-12-18"))   # over
        self.assertIsNone(st("", ""))                       # undated and 3 days old
        self.assertIsNone(st("rubbish", "2026-13-45"))
        planned, = u.clean_reports(ans("2026-12-18", "2027-01-10"), items, SHAPES)
        self.assertEqual(self.state(planned, rep("blocked", "A", 2), rep("blocked", "B", 1)), "closed")
        self.assertEqual(self.state(planned, rep("reopened", "B", 1)), "caution")

    def test_ai_answer_is_checked(self):
        items = [{"outlet": "A", "url": "https://example.com/1", "published": NOW}]
        good = {"item": 0, "segment": "a-b", "condition": "blocked", "reason": "<b>x</b>", "reopening": "", "confidence": "high"}
        ans = {"reports": [good, {**good, "segment": "b-a"}, {**good, "segment": "zz-b"}, {**good, "item": 7},
                           {**good, "condition": "exploded"}, {**good, "confidence": "low"}]}
        out = u.clean_reports(ans, items, SHAPES)
        self.assertEqual([r["segment"] for r in out], ["a-b", "a-b"])
        self.assertEqual((out[0]["reason"], out[0]["url"]), ("x", "https://example.com/1"))
        self.assertEqual(u.clean_reports([], items, SHAPES), [])


class Official(unittest.TestCase):
    def state(self, row):
        return u.official_status([row], SHAPES, NOW).get("a-b", {}).get("state")

    def test_rules(self):
        self.assertEqual(self.state(dor()), "closed")
        self.assertEqual(self.state(dor(kind="PARTIAL_OPEN")), "caution")
        self.assertIsNone(self.state(dor(kind="OPEN")))
        self.assertIsNone(self.state(dor(end_h=-1)))                       # ended
        self.assertEqual(self.state(dor(start_h=-99, eta_h=-48)), "caution")  # overdue
        self.assertIsNone(self.state(dor(start_h=-999, eta_h=-24 * 20)))   # forgotten entry
        self.assertEqual(self.state(dor(lat=28.005)), "caution")           # ~0.55 km off the road
        self.assertIsNone(self.state(dor(lat=28.02)))                      # another road
        self.assertIsNone(self.state(dor(created_by_user_name="Training User")))

    def test_no_contact_details(self):
        self.assertNotIn("98000", str(u.official_status([dor()], SHAPES, NOW)))

    def test_combine(self):
        o = u.official_status([dor()], SHAPES, NOW)
        self.assertEqual(u.combine(o, {}, {"a-b": u.iso(NOW)})["a-b"]["state"], "caution")
        self.assertEqual(u.combine(o, {}, {})["a-b"]["by"], "dor")


class Feeds(unittest.TestCase):
    def test_broken_xml_and_future_date(self):
        raw = (b"\n<?xml version='1.0'?><rss><item><title><![CDATA[Road blocked by landslide]]></title><link>https://example.com/a</link>"
               b"<media:x/><description>d</description><pubDate>Sat, 19 Dec 2026 11:00:00 +0000</pubDate></item></rss>")
        it, = u.parse_feed(raw, NOW)
        self.assertEqual((it["title"], it["published"]), ("Road blocked by landslide", NOW))
        self.assertTrue(u.relevant(it))

    def test_nepali_keywords(self):
        self.assertTrue(u.relevant({"title": "पहिरोले राजमार्ग अवरुद्ध", "text": ""}))
        self.assertFalse(u.relevant({"title": "Cricket team wins", "text": "final"}))


if __name__ == "__main__":
    unittest.main()
