
from preprocessing.pipeline import preprocess_message
from retrieval.retriever import retrieve
from retrieval.graph_client import close_driver


QUESTIONS = [

    # Driver performance
    "How many wins did Hamilton have in 2020?",
    "How many podiums did Leclerc get in 2022?",

    # Circuit history
    "How many races have been held at Silverstone?",
    "Where is the Monaco circuit located?",

    # Constructor performance
    "How reliable was Mercedes between 2014 and 2020?",
    "How many points did Ferrari score in 2022?",

    # Head-to-head
    "Compare Hamilton and Bottas when they were teammates.",

    # Race results
    "Who won the 2019 German Grand Prix?",
    "Who finished on the podium at Monaco in 2021?",

    # Qualifying
    "Who took pole at Monaco in 2019?",
    "How many Q3 appearances did Hamilton have in 2020?",

    # Pit stops
    "What was the fastest pit stop at the 2023 Qatar Grand Prix?",
    "What was Hamilton's average number of pit stops during 2020?",

    # Season history
    "Which drivers changed teams between 2020 and 2021?",
    "How many drivers competed in 2022?",
    "Which constructors did Alonso drive for in 2014?",

    # Ambiguous entity
    "How many wins did Schumacher have in 2000?",

    # No available data
    "How many points did Hamilton score in 1950?",

    # Out of scope
    "Who won the Champions League?",

    # Prediction
    "Predict Norris at the 2024 Miami Grand Prix."
]


summary = {}


def record(status):

    summary[status] = summary.get(status, 0) + 1


try:

    for index, question in enumerate(QUESTIONS, start=1):

        print("\n" + "=" * 70)
        print("QUESTION", index)
        print(question)

        try:

            # Step 1: Person 1
            processed = preprocess_message(
                question,
                method="rule"
            )

            status = processed.get("status")
            intent = processed.get("intent")
            entities = processed.get("entities", {})

            print("Intent:", intent)
            print("Entities:", entities)
            print("Preprocessing status:", status)

            if status != "ok":

                print("Validation:",
                      processed.get("validation", {}))

                print("FINAL STATUS:", status)

                record(status)
                continue

            # Step 2: Prediction routing
            if intent == "podium_prediction":

                print("FINAL STATUS: prediction_route")

                record("prediction_route")
                continue

            # Step 3: Person 2
            result = retrieve(
                intent,
                entities,
                question
            )

            print("Parameters:",
                  result.get("parameters", {}))

            print("Retrieval status:",
                  result.get("status"))

            print("Results:",
                  result.get("results", [])[:5])

            final_status = result.get(
                "status", "unknown"
            )

            print("FINAL STATUS:", final_status)

            record(final_status)

        except Exception as error:

            print("FINAL STATUS: error")
            print("ERROR:", str(error))

            record("error")


    print("\n" + "=" * 70)
    print("FINAL PIPELINE SUMMARY")
    print("Total questions:", len(QUESTIONS))

    for status, count in summary.items():

        print(status, ":", count)


finally:

    close_driver()
