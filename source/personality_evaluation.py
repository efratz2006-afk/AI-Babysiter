from typing import Literal
from openai import OpenAI
from pydantic import BaseModel, Field


class EvaluationResult(BaseModel):
    patience_level: Literal["High", "Medium", "Low"] = Field(
        description="The babysitter's patience level based on their response."
    )
    approach: str = Field(
        description="Short 1-3 word label of the babysitter's childcare approach (e.g., Comforting, Distraction, Strict / Independent)."
    )


SYSTEM_PROMPT = """
You are an expert babysitter recruiter for BabyMatch AI.
Analyze a babysitter's response to a childcare scenario (such as a crying child) and classify their patience level and approach.
You may receive responses in Hebrew or English; always output the classification fields in English matching the schema.

Criteria:
- patience_level="High": Empathetic, calm, listens to the child, offers comfort or gentle soothing.
- patience_level="Medium": Practical or technical solution (e.g., offering a toy, screen, or distraction) with moderate warmth.
- patience_level="Low": Impatient, strict, leaves the child alone to cry, threatens, or ignores emotional needs.

Examples:
Response: "I will take a deep breath, get down to the child's eye level, and sing a quiet song until they calm down."
Evaluation: patience_level="High", approach="Comforting"

Response: "I'll hand them a colorful toy or put on a short cartoon to distract them."
Evaluation: patience_level="Medium", approach="Distraction"

Response: "I'll put them in the crib and leave the room so they learn to self-soothe."
Evaluation: patience_level="Low", approach="Strict / Independent"
"""

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)


def evaluate_babysitter_response(response: str) -> EvaluationResult:
    """Evaluate a babysitter's text response using the local LLM."""
    return evaluate_response(response)


def evaluate_response(response: str) -> EvaluationResult:
    """Evaluate a babysitter's text response to a crisis scenario using Ollama + Pydantic."""
    if not response or not response.strip():
        raise ValueError("Cannot evaluate an empty response.")

    completion = client.beta.chat.completions.parse(
        model="qwen3:4b",
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Babysitter response: {response}"},
        ],
        response_format=EvaluationResult,
    )

    return completion.choices[0].message.parsed