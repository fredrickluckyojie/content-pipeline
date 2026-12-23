import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from content_pipeline.pipeline import (  # noqa: E402
    Idea, dedupe, load_ideas, make_hashtags, run_pipeline, score_hook, to_csv, to_json,
)


class LoadTests(unittest.TestCase):
    def test_load_json_objects_and_strings(self):
        ideas = load_ideas('[{"title": "A", "topic": "fitness"}, "B"]')
        self.assertEqual([i.title for i in ideas], ["A", "B"])
        self.assertEqual(ideas[0].topic, "fitness")

    def test_load_text_lines(self):
        ideas = load_ideas("First idea\n\nSecond idea\n", "text")
        self.assertEqual(len(ideas), 2)

    def test_load_rejects_missing_title(self):
        with self.assertRaises(ValueError):
            load_ideas('[{"topic": "x"}]')


class PipelineTests(unittest.TestCase):
    def test_dedupe_is_case_and_punctuation_insensitive(self):
        ideas = [Idea("Hello, World!"), Idea("hello world"), Idea("Other")]
        self.assertEqual(len(dedupe(ideas)), 2)

    def test_hook_scoring_rewards_curiosity_and_numbers(self):
        strong = score_hook("Why nobody tells you these 3 mistakes?")
        weak = score_hook("Video")
        self.assertGreater(strong, weak)
        self.assertTrue(0 <= weak <= 100)

    def test_hashtags_include_platform_tag(self):
        tags = make_hashtags(Idea("Morning workout routine", topic="fitness", platform="youtube"))
        self.assertIn("#shorts", tags)
        self.assertTrue(all(t.startswith("#") for t in tags))

    def test_run_pipeline_schedules_best_first(self):
        ideas = [Idea("Video"), Idea("How to learn anything fast: 5 proven steps?")]
        plan = run_pipeline(ideas, date(2026, 12, 24), per_day=1)
        self.assertEqual(plan[0].scheduled_for, "2026-12-24")
        self.assertEqual(plan[1].scheduled_for, "2026-12-25")
        self.assertGreater(plan[0].score, plan[1].score)
        self.assertIn("#", plan[0].caption)

    def test_exports(self):
        plan = run_pipeline([Idea("Test title here")], date(2026, 12, 24))
        self.assertIn("Test title here", to_json(plan))
        self.assertIn("scheduled_for", to_csv(plan).splitlines()[0])


if __name__ == "__main__":
    unittest.main()
