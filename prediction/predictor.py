
from pathlib import Path
from functools import lru_cache

import pickle
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "f1_outputs"


@lru_cache(maxsize=1)
def load_model():
    with open(OUTPUT_DIR / "model_bundle.pkl", "rb") as file:
        return pickle.load(file)


@lru_cache(maxsize=1)
def load_data():
    return pd.read_csv(
        OUTPUT_DIR / "driver_race_modeling_table.csv"
    )


def get_feature_ranges():

    bundle = load_model()
    data = load_data()

    training = data[data["year"] <= 2020]

    ranges = {}

    for feature in bundle["numeric"]:

        values = pd.to_numeric(
            training[feature],
            errors="coerce"
        ).dropna()

        ranges[feature] = {
            "min": float(values.min()),
            "max": float(values.max())
        }

    return ranges


def get_driver_race_features(driver_id, race_id):

    bundle = load_model()
    data = load_data()

    rows = data[
        (data["driverId"] == int(driver_id))
        & (data["raceId"] == int(race_id))
    ]

    if rows.empty:
        return {
            "status": "no_results",
            "message": "No stored pre-race features available."
        }

    row = rows.iloc[0]

    features = {
        feature: row[feature]
        for feature in bundle["features"]
    }

    return {
        "status": "ok",
        "features": features,
        "actual_podium": int(row["podium"])
    }


def validate_features(features):

    bundle = load_model()
    ranges = get_feature_ranges()
    errors = []

    for feature in bundle["features"]:

        if feature not in features:
            errors.append(f"{feature} is missing.")
            continue

        value = features[feature]

        if pd.isna(value):
            errors.append(f"{feature} is missing.")
            continue

        if feature in bundle["numeric"]:

            try:
                value = float(value)

                if not np.isfinite(value):
                    errors.append(
                        f"{feature} must be finite."
                    )
                    continue

            except (TypeError, ValueError):
                errors.append(
                    f"{feature} must be numeric."
                )
                continue

            minimum = ranges[feature]["min"]
            maximum = ranges[feature]["max"]

            if not minimum <= value <= maximum:

                errors.append(
                    f"{feature} must be between "
                    f"{minimum} and {maximum}."
                )

        elif feature in bundle["categorical"]:

            allowed = set(
                load_data()[feature]
                .dropna()
                .astype(str)
            )

            if str(value) not in allowed:
                errors.append(
                    f"{feature} is not a known category."
                )

    return errors


def predict_podium(features, validate=True):

    bundle = load_model()

    if validate:

        errors = validate_features(features)

        if errors:
            return {
                "status": "invalid_input",
                "errors": errors
            }

    model = bundle["model"]

    row = pd.DataFrame(
        [features],
        columns=bundle["features"]
    )

    for feature in bundle["numeric"]:
        row[feature] = pd.to_numeric(
            row[feature],
            errors="raise"
        )

    for feature in bundle["categorical"]:
        row[feature] = row[feature].astype(str)

    probability = float(
        model.predict_proba(row)[0, 1]
    )

    threshold = float(bundle["threshold"])

    predicted_class = int(
        probability >= threshold
    )

    return {
        "status": "ok",
        "model": bundle["model_name"],
        "probability": probability,
        "percentage": round(probability * 100, 2),
        "threshold": threshold,
        "predicted_class": predicted_class,
        "prediction": (
            "Podium"
            if predicted_class == 1
            else "Not Podium"
        ),
        "features": features
    }
