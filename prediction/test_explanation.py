
from prediction.predictor import (
    load_data,
    get_driver_race_features,
    predict_podium
)

from prediction.explainer import (
    explain_prediction,
    create_shap_plot
)

from prediction.graph_context import (
    get_prediction_context
)

from retrieval.graph_client import close_driver


driver_id = 1
race_id = 1134

data = load_data()

row = data[
    (data["driverId"] == driver_id)
    & (data["raceId"] == race_id)
].iloc[0]

constructor_id = int(row["constructorId"])

extracted = get_driver_race_features(
    driver_id,
    race_id
)

features = extracted["features"]

prediction = predict_podium(
    features,
    validate=False
)

print("\n===== PREDICTION =====")

print(prediction["prediction"])
print("Probability:", prediction["probability"])

print("\n===== LIVE SHAP =====")

explanation = explain_prediction(features)

print("Base probability:",
      explanation["base_probability"])

print("Positive contributions:")

for item in explanation["positive_features"]:
    print(item)

print("\nNegative contributions:")

for item in explanation["negative_features"]:
    print(item)

print("\nAdditivity passed:",
      explanation["additivity_passed"])

print("Additivity error:",
      explanation["additivity_error"])

print("\n===== GLOBAL SHAP =====")

for item in explanation["global_importance"]:
    print(item)

figure = create_shap_plot(explanation)

figure.savefig(
    "prediction/live_shap.png",
    dpi=150,
    bbox_inches="tight"
)

print("\nSHAP plot saved successfully.")

print("\n===== PRE-RACE KG FACTS =====")

try:

    context = get_prediction_context(
        driver_id,
        race_id,
        constructor_id
    )

    for key, value in context.items():
        print(key, ":", value)

finally:

    close_driver()
