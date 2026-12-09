from preprocessing.intent_classifier import (
    classify_rule_based,
    classify_embedding
)

from preprocessing.entity_extractor import (
    extract_entities,
    validate_entities
)


def preprocess_message(text, method="rule"):

    # 1. Detect intent
    if method == "rule":
        intent = classify_rule_based(text)

    elif method == "embedding":
        result = classify_embedding(text)

        if result["intent"] is None:
            return {
                "status": "rephrase",
                "message": "Please rephrase your question."
            }

        intent = result["intent"]

    else:
        raise ValueError(
            "method must be 'rule' or 'embedding'"
        )

    # 2. Out-of-scope questions need no extraction
    if intent == "out_of_scope":
        return {
            "status": "out_of_scope",
            "intent": intent,
            "message": (
                "I do not have the knowledge "
                "to answer that question."
            )
        }

    # 3. Extract entities
    entities = extract_entities(text)

    # Head-to-head uses the multiple-driver result
    # so remove the misleading singular driver field
    if intent == "head_to_head":
        entities.pop("driver", None)

    # 4. Validate required entities
    validation = validate_entities(
        intent,
        entities,
        text
    )

    return {
        "status": validation["status"],
        "intent": intent,
        "entities": entities,
        "validation": validation
    }

if __name__ == "__main__":

    tests = [
        "How many points did Lewis Hamilton score in 2021?",
        "Who finished ahead more often, Norris or Ricciardo at McLaren?",
        "How many wins did Schumacher have?",
        "Who won the Champions League?"
    ]

    for question in tests:

        print("\nQUESTION:")
        print(question)

        print("RESULT:")
        print(
            preprocess_message(question)
        )    