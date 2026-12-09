import re

def select_template(intent, question=""):

    text = question.lower()

    # The brief's driver-at-circuit example must not be answered with whole-season totals.
    if intent == "driver_season_performance" and re.search(r"\bat\b", text):
        if re.search(r"\bbefore\b|\bprior to\b", text):
            return "driver_circuit_before_year"
        return "driver_circuit_in_year"

    if intent == "season_history":

        if any(x in text for x in [
            "changed teams", "switched teams",
            "changed constructors",
            "switched constructors",
            "moved to different constructors"
        ]):
            return "season_history_team_changes"

        if any(x in text for x in [
            "championship leader",
            "most championship points",
            "led the championship"
        ]):
            return "season_history_points_leader"

        if any(x in text for x in [
            "how many drivers",
            "drivers competed",
            "drivers participated",
            "drivers took part"
        ]):
            return "season_history_driver_count"

        if any(x in text for x in [
            "which teams did",
            "which constructors did",
            "compete for",
            "race for", "drive for", "drove for"
        ]):
            return "season_history_driver_teams"

    if intent == "pit_stop_strategy":

        if any(x in text for x in [
            "average number of pit stops",
            "average pit stops",
            "average stops"
        ]):
            return "pit_stop_average"

        if any(x in text for x in [
            "how many stops", "how many pit stops",
            "stops did",
            "number of pit stops"
        ]):
            return "pit_stop_driver_count"

        if any(x in text for x in [
            "most pit stops",
            "stopped the most",
            "most stops"
        ]):
            return "pit_stop_most"

        return "pit_stop_fastest"        

    if intent == "qualifying_grid":

        if any(x in text for x in [
            "q3 appearances",
            "reach q3",
            "reached q3",
            "times did",
            "how many times"
        ]):
            return "qualifying_grid_q3"

        if any(x in text for x in ["gained the most", "most places", "most positions", "improved the most", "greatest gain"]):
            return "qualifying_grid_gains"
        return "qualifying_grid_race"    

    return intent


REQUIRED = {
"driver_season_performance": ["driver", "year"], "circuit_history": ["circuit"],
"driver_circuit_before_year": ["driver", "circuit", "year"],
"driver_circuit_in_year": ["driver", "circuit", "year"],
"constructor_performance": ["constructor"], "head_to_head": ["drivers"],
"race_result": ["race"], "qualifying_grid_race": ["race"], "qualifying_grid_gains": ["race"],
"qualifying_grid_q3": ["driver", "year"], "pit_stop_fastest": ["race"],
"pit_stop_driver_count": ["race", "driver"], "pit_stop_most": ["race"],
"pit_stop_average": ["driver", "year"], "season_history_team_changes": ["start_year", "end_year"],
"season_history_points_leader": ["year"], "season_history_driver_count": ["year"],
"season_history_driver_teams": ["driver", "year"], "podium_prediction": ["driver"]}
