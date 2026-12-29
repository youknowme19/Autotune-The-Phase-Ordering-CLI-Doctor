"""Regression tests for permanent default<O3> anchor preservation and strict statistical acceptance."""

from autotune.llvm.passes import PassSequence
from autotune.search.genetic import GeneticAlgorithmEngine
from autotune.search.individual import Individual
from autotune.services.doctor import classify_candidate_outcome


def test_ensure_baseline_anchor_preserves_o3_without_displacing_elite():
    elite = Individual(sequence=PassSequence(passes=["mem2reg", "gvn"]), origin="elite")
    weak = Individual(sequence=PassSequence(passes=["dce"]), origin="mutation")
    pop = [elite, weak]

    updated = GeneticAlgorithmEngine.ensure_baseline_anchor(pop)
    assert len(updated) == 2
    assert updated[0].sequence.passes == ["mem2reg", "gvn"]
    assert updated[1].sequence.passes == ["default<O3>"]
    assert updated[1].origin == "baseline_anchor"


def test_ensure_baseline_anchor_does_not_duplicate_existing_o3():
    o3 = Individual(sequence=PassSequence(passes=["default<O3>"]), origin="seed")
    other = Individual(sequence=PassSequence(passes=["sroa"]), origin="mutation")
    updated = GeneticAlgorithmEngine.ensure_baseline_anchor([o3, other])
    assert sum(1 for ind in updated if ind.sequence.passes == ["default<O3>"]) == 1
    assert updated[1].sequence.passes == ["sroa"]


def test_classify_candidate_outcome_all_states():
    assert (
        classify_candidate_outcome(
            correctness_pass=False, confirmed_speedup=1.50, p_value=0.001, candidate_cv_pct=2.0
        )
        == "CORRECTNESS_FAILED"
    )
    assert (
        classify_candidate_outcome(
            correctness_pass=True, confirmed_speedup=0.95, p_value=0.001, candidate_cv_pct=2.0
        )
        == "PERFORMANCE_REGRESSION"
    )
    # High p-value -> inconclusive even if speedup looks high
    assert (
        classify_candidate_outcome(
            correctness_pass=True, confirmed_speedup=1.20, p_value=0.25, candidate_cv_pct=2.0
        )
        == "PERFORMANCE_INCONCLUSIVE"
    )
    # High noise (CV > 15%) -> inconclusive even if p < 0.05
    assert (
        classify_candidate_outcome(
            correctness_pass=True, confirmed_speedup=1.47, p_value=0.01, candidate_cv_pct=22.0
        )
        == "PERFORMANCE_INCONCLUSIVE"
    )
    # Within 2% noise floor -> parity
    assert (
        classify_candidate_outcome(
            correctness_pass=True, confirmed_speedup=1.01, p_value=0.01, candidate_cv_pct=2.0
        )
        == "PERFORMANCE_PARITY"
    )
    # Correct, >= 1.02x, p < 0.05, CV <= 15% -> improved
    assert (
        classify_candidate_outcome(
            correctness_pass=True, confirmed_speedup=1.10, p_value=0.001, candidate_cv_pct=3.0
        )
        == "PERFORMANCE_IMPROVED"
    )
