def generate_questions(role):
    return [
        f"Tell me about yourself and your experience as a {role}.",
        f"What are the important skills required for a {role}?",
        "Explain a challenging project you have worked on.",
        "How do you solve problems under pressure?",
        "What are your strengths and weaknesses?",
        "How do you work in a team?",
        "Where do you see yourself in five years?",
        "Why should we hire you?"
    ]


def evaluate_answer(answer):
    if len(answer.strip()) < 20:
        return {
            "score": 4,
            "feedback": "Try providing a more detailed answer."
        }

    return {
        "score": 8,
        "feedback": "Good answer! Try adding practical examples."
    }