
from prediction.predictor import (
    load_model,
    load_data,
    get_driver_race_features,
    predict_podium
)


bundle = load_model()
data = load_data()

print("\n===== MODEL INFORMATION =====")

print("Model:", bundle["model_name"])
print("Threshold:", bundle["threshold"])
print("Features:", len(bundle["features"]))


test_data = data[
    data["year"].between(2023, 2024)
].copy()


positive = test_data[
    test_data["podium"] == 1
].sample(n=3, random_state=42)


negative = test_data[
    test_data["podium"] == 0
].sample(n=2, random_state=42)


examples = __import__("pandas").concat(
    [positive, negative]
)


correct = 0


for index, (_, row) in enumerate(
    examples.iterrows(),
    start=1
):

    print("\n" + "=" * 60)
    print("PREDICTION TEST", index)

    driver_id = int(row["driverId"])
    race_id = int(row["raceId"])

    print("Driver ID:", driver_id)
    print("Race ID:", race_id)
    print("Year:", row["year"])

    extracted = get_driver_race_features(
        driver_id,
        race_id
    )

    if extracted["status"] != "ok":
        print(extracted)
        continue

    result = predict_podium(
        extracted["features"],
        validate=False
    )

    actual = extracted["actual_podium"]

    print("Model:", result["model"])
    print("Probability:", result["percentage"], "%")
    print("Prediction:", result["prediction"])
    print("Actual podium:", actual)

    if result["predicted_class"] == actual:
        correct += 1
        print("Correct prediction: YES")
    else:
        print("Correct prediction: NO")


print("\n===== FINAL SUMMARY =====")
print("Total examples:", len(examples))
print("Correct predictions:", correct)
print("Accuracy:", correct / len(examples))
