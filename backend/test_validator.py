import unittest

from schemas import (
    QuestionAnswerInput,
    RawAnalysisResponse,
    RawClarificationQuestion,
    RawExtractedItem,
    ReviewedItemInput,
)
from validator import (
    compute_post_refinement_score,
    detect_ambiguity_flags,
    evaluate_dimension_coverage,
    validate_and_enrich_analysis,
    verify_evidence_quote,
)


class ValidatorTests(unittest.TestCase):
    def test_evidence_verification_matches_verbatim_quote(self):
        idea = "I need a modern food-delivery app for local restaurants with live tracking."
        self.assertTrue(verify_evidence_quote(idea, "food-delivery app"))
        self.assertTrue(verify_evidence_quote(idea, "local restaurants"))
        self.assertFalse(verify_evidence_quote(idea, "Stripe payment gateway"))

    def test_ungrounded_explicit_item_is_downgraded_to_inferred(self):
        idea = "Build an online learning platform for college courses."
        raw = RawAnalysisResponse(
            project_title="Online Learning Platform",
            summary="A platform for online courses.",
            items=[
                RawExtractedItem(
                    title="Supports online courses",
                    category="Feature",
                    status="explicit",
                    evidence_quote="online learning platform",
                ),
                RawExtractedItem(
                    title="Issues PDF certificates",
                    category="Feature",
                    status="explicit",
                    evidence_quote="downloadable certificates",  # hallucinated!
                ),
            ],
            clarification_questions=[
                RawClarificationQuestion(
                    question="Do you need online payments or paid subscriptions?",
                    linked_gap="Payments",
                    priority="high",
                    why_it_matters="Changes checkout architecture and compliance scope.",
                ),
                RawClarificationQuestion(
                    question="Do you want dark mode in version 1?",
                    linked_gap="UI polish",
                    priority="low",
                    why_it_matters="Minor styling effort.",
                ),
            ],
        )
        result = validate_and_enrich_analysis(idea, raw, model_used="test-model")
        self.assertEqual(len(result.explicit_requirements), 1)
        self.assertEqual(result.explicit_requirements[0].title, "Supports online courses")
        self.assertTrue(result.explicit_requirements[0].evidence_verified)
        self.assertEqual(len(result.inferred_requirements), 1)
        self.assertIn("certificates", result.inferred_requirements[0].title.lower())
        self.assertTrue(len(result.validation_warnings) >= 1)
        # Priority sorting puts high before low
        self.assertEqual(result.clarification_questions[0].priority, "high")

    def test_ambiguity_detector_flags_vague_terms(self):
        idea = "I need a modern, fast, and easy to use clinic booking website like Uber for doctors."
        flags = detect_ambiguity_flags(idea)
        terms = {f.term for f in flags}
        self.assertIn("modern", terms)
        self.assertIn("fast", terms)
        self.assertIn("easy to use", terms)

    def test_dimension_coverage_five_domains(self):
        scenarios = [
            "I need a modern food-delivery app for customers and restaurants.",
            "Build an online learning platform where instructors upload courses for students.",
            "Create a simple clinic appointment booking system for patients and doctors.",
            "An e-commerce website for local artisans with checkout and order tracking.",
            "A campus event registration app with QR tickets and organizer dashboard.",
        ]
        for text in scenarios:
            coverage = evaluate_dimension_coverage(text)
            self.assertEqual(len(coverage), 7)
            self.assertTrue(any(d.covered for d in coverage))

    def test_clarity_score_improves_after_answers(self):
        idea = "I need a modern food-delivery app."
        initial_score = 32
        reviewed = [
            ReviewedItemInput(
                id="req-1",
                title="Food-delivery app",
                category="Goal",
                status="explicit",
                review_state="confirmed",
            )
        ]
        questions = [
            QuestionAnswerInput(
                id="q-1",
                question="Which platforms should v1 support?",
                linked_gap="Platform",
                priority="high",
                answer="Responsive web app and Android app for customers.",
            ),
            QuestionAnswerInput(
                id="q-2",
                question="Which payment methods are required?",
                linked_gap="Payments",
                priority="high",
                answer="UPI and card payments via Razorpay, cash on delivery optional.",
            ),
        ]
        after_score = compute_post_refinement_score(idea, reviewed, questions, initial_score)
        self.assertGreater(after_score, initial_score)


if __name__ == "__main__":
    unittest.main()
