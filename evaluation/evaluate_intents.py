import pandas as pd
import matplotlib.pyplot as plt

from sklearn.metrics import accuracy_score, ConfusionMatrixDisplay

from preprocessing.intent_classifier import (
    classify_rule_based,
    classify_embedding
)


df = pd.read_csv("evaluation/intent_test_set.csv")


rule_predictions = []
embedding_predictions = []


for question in df["question"]:

    # Rule-based
    rule_predictions.append(
        classify_rule_based(question)
    )

    # Embedding-based
    result = classify_embedding(question)

    if result["intent"] is None:
        embedding_predictions.append("rephrase")
    else:
        embedding_predictions.append(result["intent"])


df["rule_prediction"] = rule_predictions
df["embedding_prediction"] = embedding_predictions


# Accuracy
rule_accuracy = accuracy_score(
    df["label"],
    df["rule_prediction"]
)

embedding_accuracy = accuracy_score(
    df["label"],
    df["embedding_prediction"]
)


print("Rule-based accuracy:", round(rule_accuracy, 3))
print("Embedding accuracy:", round(embedding_accuracy, 3))


# Save predictions
df.to_csv(
    "evaluation/intent_results.csv",
    index=False
)


# Rule-based confusion matrix
ConfusionMatrixDisplay.from_predictions(
    df["label"],
    df["rule_prediction"],
    xticks_rotation=90
)

plt.title("Rule-Based Intent Classifier")
plt.tight_layout()
plt.savefig(
    "evaluation/rule_confusion_matrix.png"
)
plt.close()


# Embedding confusion matrix
ConfusionMatrixDisplay.from_predictions(
    df["label"],
    df["embedding_prediction"],
    xticks_rotation=90
)

plt.title("Embedding Intent Classifier")
plt.tight_layout()
plt.savefig(
    "evaluation/embedding_confusion_matrix.png"
)
plt.close()


print("Evaluation complete.")