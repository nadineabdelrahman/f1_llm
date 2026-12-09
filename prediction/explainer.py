
import numpy as np
import pandas as pd
import shap
import matplotlib.pyplot as plt

from prediction.predictor import (
    load_model,
    load_data,
    OUTPUT_DIR
)


def explain_prediction(features):

    bundle = load_model()
    data = load_data()

    model = bundle["model"]
    feature_names = bundle["features"]
    numeric = bundle["numeric"]
    categorical = bundle["categorical"]

    train = data[
        data["year"].between(2014, 2020)
    ][feature_names].copy()

    valid = data[
        data["year"].between(2021, 2022)
    ][feature_names].copy()

    category_levels = {
        c: sorted(
            set(train[c].astype(str))
            | set(valid[c].astype(str))
        )
        for c in categorical
    }

    def encode(frame):

        result = frame[feature_names].copy()

        for c in categorical:

            result[c] = pd.Categorical(
                result[c].astype(str),
                categories=category_levels[c]
            ).codes

        return result.to_numpy(dtype=float)

    def decode(values):

        frame = pd.DataFrame(
            np.asarray(values),
            columns=feature_names
        )

        for c in categorical:

            codes = np.rint(
                frame[c]
            ).astype(int).to_numpy()

            frame[c] = [
                category_levels[c][v]
                if 0 <= v < len(category_levels[c])
                else "unknown"
                for v in codes
            ]

        return frame

    def shap_predict(values):

        return model.predict_proba(
            decode(values)
        )[:, 1]

    background = train.sample(
        min(40, len(train)),
        random_state=42
    )

    row = pd.DataFrame(
        [features],
        columns=feature_names
    )

    for c in categorical:

        value = str(row.iloc[0][c])

        if value not in category_levels[c]:
            category_levels[c].append(value)

    explainer = shap.PermutationExplainer(
        shap_predict,
        shap.maskers.Independent(
            encode(background)
        ),
        feature_names=feature_names,
        seed=42
    )

    explanation = explainer(
        encode(row),
        max_evals=(2 * len(feature_names) + 1) * 12
    )

    values = explanation.values[0]

    base = float(
        np.asarray(
            explanation.base_values
        ).reshape(-1)[0]
    )

    probability = float(
        shap_predict(encode(row))[0]
    )
    contributions = []

    for feature, contribution in zip(
        feature_names,
        values
    ):

        contributions.append({
            "feature": feature,
            "value": features[feature],
            "shap_value": float(contribution),
            "percentage_points": round(
                float(contribution) * 100,
                3
            )
        })

    positive = sorted(
        [
            c for c in contributions
            if c["shap_value"] > 0
        ],
        key=lambda c: c["shap_value"],
        reverse=True
    )

    negative = sorted(
        [
            c for c in contributions
            if c["shap_value"] < 0
        ],
        key=lambda c: c["shap_value"]
    )

    reconstructed = base + float(
        np.sum(values)
    )

    additivity_error = abs(
        probability - reconstructed
    )

    global_importance = pd.read_csv(
        OUTPUT_DIR / "global_shap.csv"
    ).head(5).to_dict("records")

    return {
        "status": "ok",
        "probability": probability,
        "base_probability": base,
        "positive_features": positive[:5],
        "negative_features": negative[:5],
        "all_contributions": contributions,
        "global_importance": global_importance,
        "additivity_error": additivity_error,
        "additivity_passed": bool(
            additivity_error < 1e-6
        ),
        "explanation": explanation,
        "disclaimer": (
            "SHAP contributions describe model "
            "associations, not causal effects."
        )
    }


def create_shap_plot(result):

    plt.figure()

    display = result["explanation"][0]
    # The masker works with reversible numeric codes. Show the original feature
    # values in the plot, not the ordinal codes used internally by the masker.
    raw_values = {item["feature"]: item["value"] for item in result["all_contributions"]}
    display.display_data = np.array([
        str(raw_values[name]) if name.endswith("_category") else raw_values[name]
        for name in display.feature_names
    ], dtype=object)
    shap.plots.waterfall(display, max_display=13, show=False)

    return plt.gcf()
