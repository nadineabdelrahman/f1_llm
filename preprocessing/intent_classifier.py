import re
import numpy as np

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from preprocessing.intent_examples import INTENT_LABELS, INTENT_EXAMPLES


def classify_rule_based(text):
    text = text.lower().strip()

    # Podium prediction
    if (
        ("predict" in text and any(x in text for x in ["podium", "race", "grand prix", " at "]))
        or ("prediction" in text and "podium" in text)
        or ("estimate" in text and "podium" in text)
        or "podium chance" in text
        or "podium probability" in text
        or ("will" in text and "top three" in text)
        or ("will" in text and "top 3" in text)
        or re.search(r"\bwill\b.*\bpodium\b", text)
    ):
        return "podium_prediction"

    # Pit stops - BEFORE general race rules
    if any(x in text for x in [
        "pit stop",
        "pitstop",
        "pit stops",
        "fastest stop",
        "quickest pit",
        "shortest pit",
        "stops did",
        "stopped the most",
        "number of stops"
    ]):
        return "pit_stop_strategy"

    # Qualifying / grid - BEFORE race rules
    if any(x in text for x in [
        "qualifying",
        "qualify",
        "q3",
        "grid",
        "pole",
        "starting position",
        "started from",
        "start to finish"
    ]):
        return "qualifying_grid"

    # Head-to-head
    if any(x in text for x in [
        "finished ahead",
        "came out ahead",
        "head to head",
        "compare",
        "beat more often",
        "ahead more often",
        "teammates",
        "shared races"
    ]):
        return "head_to_head"

    # Constructor performance
    constructors = [
        "ferrari", "mercedes", "red bull", "mclaren",
        "williams", "renault", "sauber", "haas",
        "alpine", "aston martin", "toro rosso"
    ]

    if any(team in text for team in constructors) and any(x in text for x in [
        "points",
        "classified",
        "reliable",
        "reliability",
        "entries",
        "wins"
    ]):
        return "constructor_performance"

    if any(x in text for x in [
        "reliable",
        "reliability",
        "classified finishes",
        "constructor points",
        "team points",
        "percentage of",
        "entries were classified"
    ]):
        return "constructor_performance"

    # Season/history
    if any(x in text for x in [
        "changed teams",
        "changed constructors",
        "moved to different constructors",
        "switched constructors",
        "drivers participated",
        "drivers competed",
        "championship leader",
        "most championship points",
        "which teams did",
        "which constructors did", "most championship points", "led the championship", "drivers took part", "how many drivers", "switched teams",
        "compete for"
    ]):
        return "season_history"

    # Circuit history / facts
    if any(x in text for x in [
        "races have been held",
        "races took place",
        "grand prix events", "races has",
        "seasons included",
        "circuit located",
        "where is the",
        "hosted at"
    ]):
        return "circuit_history"

    if "who" in text and any(x in text for x in ["finished on the podium", "finished in the top three", "who won"] ) and "championship" not in text:
        if any(x in text for x in ["podium", "grand prix", "monaco", "monza", "silverstone", "race"]):
            return "race_result"

    # Driver season performance
    if any(x in text for x in [
        "how many podiums",
        "how many points",
        "how many wins",
        "how many victories",
        "points total",
        "finish on the podium",
        "mean finishing position",
        "average finish",
        "average finishing position",
        "races did"
    ]):
        return "driver_season_performance"

    # Race result
    if any(x in text for x in [
        "grand prix",
        "race winner",
        "podium finishers",
        "grand prix held",
        "what circuit hosted", "finished on the podium", "who was on the podium", "finished in the top three"
    ]):
        return "race_result"

    if "who won" in text and any(x in text for x in [
        "grand prix",
        "gp",
        "race"
    ]):
        return "race_result"

    return "out_of_scope"

embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

intent_embeddings = {}

for intent, examples in INTENT_EXAMPLES.items():

    if intent == "out_of_scope":
        continue

    embeddings = embedding_model.encode(
        examples,
        normalize_embeddings=True
    )

    # Average representation of the whole intent
    intent_embeddings[intent] = np.mean(
        embeddings,
        axis=0
    )

def is_clearly_out_of_scope(text):
    text = text.lower()

    out_of_scope_patterns = [
        "champions league",
        "fifa",
        "world cup",
        "capital of",
        "movie",
        "chocolate cake",
        "bitcoin",
        "weather",
        "president"
    ]

    return any(
        pattern in text
        for pattern in out_of_scope_patterns
    )

def classify_embedding(text, min_score=0.30, min_margin=0.02):

    if is_clearly_out_of_scope(text):
            return {
                "intent": "out_of_scope",
                "status": "ok",
                "score": None,
                "margin": None
            }        

    query_embedding = embedding_model.encode(
        [text],
        normalize_embeddings=True
    )

    scores = {}

    for intent, intent_embedding in intent_embeddings.items():

        similarity = cosine_similarity(
            query_embedding,
            intent_embedding.reshape(1, -1)
        )[0][0]

        scores[intent] = float(similarity)

    ranked = sorted(
        scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    best_intent, best_score = ranked[0]
    second_intent, second_score = ranked[1]

    margin = best_score - second_score

    if best_score < min_score or margin < min_margin:
        return {
            "intent": None,
            "status": "rephrase",
            "score": best_score,
            "margin": margin
        }

    return {
        "intent": best_intent,
        "status": "ok",
        "score": best_score,
        "margin": margin
    }    

if __name__ == "__main__":

    tests = [
        "How many podiums did Leclerc get in 2022?",
        "How reliable was Williams between 2014 and 2021?",
        "Who finished ahead more often, Norris or Ricciardo?",
        "Who won the 2019 German Grand Prix?",
        "Who took pole at Monaco in 2019?",
        "What was the fastest pit stop at Qatar?",
        "Which drivers changed teams between 2020 and 2021?",
        "Predict Norris at Miami",
        "Who won the Champions League?"
    ]

    for question in tests:
        print(question)
        print("->", classify_rule_based(question))
        print()    

      