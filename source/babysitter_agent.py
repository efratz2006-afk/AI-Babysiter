import json
from typing import Optional
from openai import OpenAI

from source.models import BabysitterProfile

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)

MODEL_NAME = "qwen3:4b"
MAX_TURNS = 8

INTERVIEW_SYSTEM_PROMPT = """
You are a friendly onboarding agent for AI BabyMatch.
Your goal is to collect a babysitter's profile through a short, natural multi-turn conversation.
Required fields to cover:
1. Name
2. City
3. Available days of the week
4. Available hours (e.g. evenings, mornings, specific ranges)
5. Free-text bio describing experience, personality, patience, and childcare style
Optional: extra details (driving license, CPR, age groups).

Rules:
- Ask concise, focused questions in the same language the user uses (Hebrew or English).
- Do not repeat questions for fields already clearly provided.
- Once all required fields are covered, output a short confirmation message starting with: PROFILE_READY:
""".strip()

EXTRACTION_SYSTEM_PROMPT = """
Extract a structured BabysitterProfile JSON from the conversation transcript.
Preserve Hebrew or English text accurately.
If available_days is unclear, return an empty list.
If extra_details is missing, return "".
""".strip()


def _extract_profile_from_transcript(transcript: list[dict[str, str]]) -> BabysitterProfile:
    formatted = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in transcript)
    completion = client.beta.chat.completions.parse(
        model=MODEL_NAME,
        temperature=0,
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": formatted},
        ],
        response_format=BabysitterProfile,
    )
    parsed = completion.choices[0].message.parsed
    if parsed is not None:
        return parsed

    raw = completion.choices[0].message.content or "{}"
    data = json.loads(raw)
    return BabysitterProfile.model_validate(data)


def run_babysitter_onboarding(max_turns: int = MAX_TURNS) -> Optional[BabysitterProfile]:
    """Run a turn-bounded agent loop to interview a babysitter and extract a profile."""
    print("\n=== AI BabyMatch: הרשמת בייביסיטר (לולאת סוכן) ===")
    print("עני על השאלות בטרמינל (או הקלידי 'יציאה' לביטול).\n")

    messages: list[dict[str, str]] = [
        {"role": "system", "content": INTERVIEW_SYSTEM_PROMPT},
        {
            "role": "assistant",
            "content": "היי! אשמח להכיר אותך ולבנות לך פרופיל. מה השם שלך ובאיזו עיר את מחפשת עבודה כבייביסיטר?",
        },
    ]
    print(f"סוכן: {messages[-1]['content']}\n")

    turns_used = 0
    ready = False

    while turns_used < max_turns:
        try:
            user_input = input("את: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nהרשמה בוטלה.")
            return None

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "יציאה"}:
            print("הרשמה בוטלה.")
            return None

        turns_used += 1
        messages.append({"role": "user", "content": user_input})

        response = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=0.3,
            messages=messages,
        )
        assistant_reply = (response.choices[0].message.content or "").strip()
        messages.append({"role": "assistant", "content": assistant_reply})

        if "PROFILE_READY:" in assistant_reply:
            clean_reply = assistant_reply.replace("PROFILE_READY:", "").strip()
            if clean_reply:
                print(f"\nסוכן: {clean_reply}\n")
            ready = True
            break

        print(f"\nסוכן: {assistant_reply}\n")

    if not ready:
        print(f"הגענו למגבלת התורות ({max_turns}) — אחלץ את הפרופיל מהמידע שנאסף עד כה.\n")

    transcript = [m for m in messages if m["role"] != "system"]
    profile = _extract_profile_from_transcript(transcript)
    return profile
