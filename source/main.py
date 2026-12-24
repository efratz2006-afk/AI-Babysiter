"""Terminal UI for AI BabyMatch: Babysitter onboarding agent, Parent RAG search, and Crisis Evaluation."""

import sys
from pathlib import Path

# Ensure root directory is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from source.babysitter_agent import run_babysitter_onboarding
from source.parent_match import run_parent_search
from source.personality_evaluation import evaluate_response
from source.rag_store import save_profile


def run_crisis_evaluation() -> None:
    print("\n=== AI Babysitter: Crisis Response Evaluation ===")
    print("Enter a babysitter's response (or press Enter on an empty line to return):\n")
    while True:
        try:
            response = input("Babysitter response: ")
        except (EOFError, KeyboardInterrupt):
            print("\nReturning to menu...")
            break

        if not response.strip():
            break

        result = evaluate_response(response)
        print(f"Patience Level: {result.patience_level}")
        print(f"Approach: {result.approach}\n")


def main() -> None:
    while True:
        print("=== AI BabyMatch ===")
        print("1. הרשמת בייביסיטר (לולאת סוכן)")
        print("2. חיפוש בייביסיטר להורה (סינון + RAG)")
        print("3. הערכת תרחיש משבר (קיים)")
        print("0. יציאה")

        choice = input("בחרי אפשרות: ").strip()
        if choice == "1":
            profile = run_babysitter_onboarding()
            if profile is not None:
                pid = save_profile(profile)
                print(f"\nהפרופיל נשמר בהצלחה! (id={pid})\n")
                print(profile.model_dump_json(indent=2))
                print()
        elif choice == "2":
            run_parent_search()
        elif choice == "3":
            run_crisis_evaluation()
        elif choice == "0":
            print("להתראות!")
            break
        else:
            print("בחירה לא תקינה, נסי שוב.\n")


if __name__ == "__main__":
    main()
