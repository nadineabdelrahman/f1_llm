INTENT_LABELS = [
    "driver_season_performance",
    "circuit_history",
    "constructor_performance",
    "head_to_head",
    "race_result",
    "qualifying_grid",
    "pit_stop_strategy",
    "season_history",
    "podium_prediction",
    "out_of_scope",
]


INTENT_EXAMPLES = {

    "driver_season_performance": [
        "How many podiums did Leclerc get in 2022?",
        "How many points did Hamilton score in 2021?",
        "How many wins did Verstappen have in 2023?",
        "What was Alonso's average finish in 2012?",
        "How many races did Hamilton win in 2020?",
        "How many victories did Verstappen get in 2021?",
        "What was Norris's points total in 2022?",
        "How many races did Alonso win during a season?",
        "What was Hamilton's season points total?",
        "How often did Vettel reach the podium that year?",
        "What was Button's mean finishing position that season?",
    ],

    "circuit_history": [
        "How many races have been held at Silverstone?",
        "Which races took place at Monza?",
        "Where is the Monaco circuit located?",
        "How many Grand Prix events has Spa hosted?",
        "Which seasons included a race at Suzuka?"
    ],

    "constructor_performance": [
        "How reliable was Williams between 2014 and 2021?",
        "How many points did Ferrari score in 2022?",
        "How many wins did Mercedes have in 2020?",
        "How many classified finishes did McLaren have in 2019?",
        "What percentage of the team's entries were classified?",
        "How many championship points did the constructor score?",
    ],

    "head_to_head": [
        "Who finished ahead more often, Norris or Ricciardo at McLaren?",
        "Compare Hamilton and Bottas when they were teammates.",
        "Who beat Vettel more often, Leclerc or Vettel at Ferrari?",
        "Compare Verstappen and Perez in shared Red Bull races."
    ],

    "race_result": [
        "Who won the 2019 German Grand Prix?",
        "Who finished on the podium at Monaco in 2021?",
        "Where was the 2020 British Grand Prix held?",
        "What circuit hosted the 2018 Italian Grand Prix?"
    ],

    "qualifying_grid": [
        "Who gained the most places from the grid at Monza in 2021?",
        "Who took pole at Monaco in 2019?",
        "How many Q3 appearances did Norris have in 2022?",
        "What grid position did Hamilton start from at Silverstone in 2020?",
        "Where did Leclerc qualify for the race?",
        "Who started on pole at Silverstone?",
        "Which driver gained the most positions from grid to finish?",
        "How often did Hamilton reach Q3 that season?",
    ],

    "pit_stop_strategy": [
        "What was the fastest pit stop at the 2023 Qatar Grand Prix?",
        "How many pit stops did Hamilton make at Monaco in 2021?",
        "What was Verstappen's average number of pit stops in 2022?",
        "Who made the most pit stops at the 2020 Turkish Grand Prix?",
        "How many stops did a driver make during the Grand Prix?",
        "Who made the most stops during the race?",
        "Which driver recorded the quickest pit stop?",
    ],

    "season_history": [
        "Which drivers changed teams between 2020 and 2021?",
        "Who led the championship on points in 2019?",
        "How many drivers competed in 2022?",
        "Which constructors did Alonso drive for in 2014?",
        "Who scored the most championship points that season?",
        "How many drivers took part in the season?",
        "Which teams did a driver race for that year?",
        "Who moved to another constructor between seasons?",
    ],

    "podium_prediction": [
        "Predict Norris at the 2024 Miami Grand Prix.",
        "Will Hamilton finish on the podium?",
        "Predict Verstappen's podium chance at Monaco.",
        "Can Leclerc get a podium in this race?"
    ],

    "out_of_scope": [
        "Who won the Champions League?",
        "What is the weather tomorrow?",
        "Write me a poem.",
        "Who is the president of France?"
    ],
}