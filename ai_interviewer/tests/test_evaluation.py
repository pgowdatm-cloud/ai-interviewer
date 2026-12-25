from app.services.evaluation_service import EvaluationService


def test_weighted_score_calculation():
    scores = {
        "technical_knowledge": 4,
        "communication": 4,
        "problem_solving": 3,
        "resume_project_understanding": 4,
        "professionalism": 4,
    }
    assert EvaluationService().calculate_weighted_score(scores) == 76.0


def test_score_calculation_is_bounded():
    minimum = EvaluationService().calculate_weighted_score({
        "technical_knowledge": 0,
        "communication": 0,
        "problem_solving": 0,
        "resume_project_understanding": 0,
        "professionalism": 0,
    })
    maximum = EvaluationService().calculate_weighted_score({
        "technical_knowledge": 5,
        "communication": 5,
        "problem_solving": 5,
        "resume_project_understanding": 5,
        "professionalism": 5,
    })
    assert minimum == 0
    assert maximum == 100
