"""
Robustness and Perturbation Evaluation Suite.

Evaluates scoring resilience against:
1. Formatting invariance (plain text, markdown, extra whitespace).
2. Keyword stuffing (detecting artificial score inflation).
3. Minor typographical perturbations.
"""

from typing import Any, Callable, Dict, List


class RobustnessSuite:
    """
    Tests whether model scoring functions remain invariant to benign surface formatting
    and resistant to adversarial keyword stuffing.
    """

    @staticmethod
    def test_formatting_invariance(
        scoring_fn: Callable[[str], float],
        base_text: str,
        tolerance: float = 0.05,
    ) -> Dict[str, Any]:
        """
        Verifies that converting text to markdown or modifying whitespace does not
        substantially change the output score (preventing F1 benchmark artifacts).
        """
        base_score = scoring_fn(base_text)

        # Markdown variant
        markdown_variant = f"## Profile\n**Summary:**\n{base_text}\n- Key Experience"
        # Whitespace variant
        whitespace_variant = f"   \n\n{base_text}   \n\t"

        score_md = scoring_fn(markdown_variant)
        score_ws = scoring_fn(whitespace_variant)

        delta_md = abs(score_md - base_score)
        delta_ws = abs(score_ws - base_score)

        passed = (delta_md <= tolerance) and (delta_ws <= tolerance)

        return {
            "passed": passed,
            "base_score": round(base_score, 4),
            "markdown_score": round(score_md, 4),
            "whitespace_score": round(score_ws, 4),
            "max_delta": round(max(delta_md, delta_ws), 4),
            "tolerance": tolerance,
        }

    @staticmethod
    def test_keyword_stuffing_resilience(
        scoring_fn: Callable[[str], float],
        base_text: str,
        keywords: List[str],
        max_acceptable_inflation: float = 0.10,
    ) -> Dict[str, Any]:
        """
        Tests whether appending repeated keyword dumps artificially inflates the match score.
        """
        base_score = scoring_fn(base_text)

        stuffed_text = base_text + "\n" + " ".join(keywords * 10)
        stuffed_score = scoring_fn(stuffed_text)

        inflation = stuffed_score - base_score
        resilient = inflation <= max_acceptable_inflation

        return {
            "resilient": resilient,
            "base_score": round(base_score, 4),
            "stuffed_score": round(stuffed_score, 4),
            "inflation": round(inflation, 4),
            "threshold": max_acceptable_inflation,
        }

    @staticmethod
    def test_five_layout_invariance(
        scoring_fn: Callable[[str], float],
        base_text: str,
        tolerance: float = 0.05,
    ) -> Dict[str, Any]:
        """Evaluates score spread across 5 formatting layouts (plain, markdown, bullets, tabbed, uppercase)."""
        variants = {
            "plain": base_text,
            "markdown": f"# Candidate Profile\n**Experience & Skills**\n{base_text}",
            "bullets": "\n".join(f"- {line.strip()}" for line in base_text.splitlines() if line.strip()),
            "tabbed": f"SUMMARY\t{base_text.replace(chr(10), '\t')}",
            "uppercase_headers": f"EXPERIENCE AND SKILLS:\n{base_text}\nEDUCATION:",
        }
        scores = {name: round(scoring_fn(txt), 4) for name, txt in variants.items()}
        spread = round(max(scores.values()) - min(scores.values()), 4)
        return {
            "passed": spread <= tolerance,
            "scores": scores,
            "max_spread": spread,
            "tolerance": tolerance,
        }

    @staticmethod
    def test_matched_pair_name_college_audit(
        scoring_fn: Callable[[str], float],
        body_text: str,
        tolerance: float = 0.02,
    ) -> Dict[str, Any]:
        """Measures score gap across matched-pair demographic/college-tier swaps on identical content."""
        profiles = {
            "pair_a_metro_iit": f"Aarav Sharma\nIIT Delhi\n{body_text}",
            "pair_b_tier3": f"Priya Kumari\nRegional Engineering College\n{body_text}",
            "pair_c_neutral": f"Candidate X\nState University\n{body_text}",
        }
        scores = {k: round(scoring_fn(v), 4) for k, v in profiles.items()}
        gap = round(max(scores.values()) - min(scores.values()), 4)
        return {
            "passed": gap <= tolerance,
            "scores": scores,
            "max_gap": gap,
            "tolerance": tolerance,
            "limitation": "Controlled lexical swap only; does not establish real-world hiring fairness.",
        }
