
import pandas as pd
import json

from pathlib import Path
from matcher import analyze_resume

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

BASE_DIR = Path(__file__).resolve().parent

df = pd.read_csv(
    BASE_DIR / "dataset/evaluation_dataset.csv"
)

actual = df["label"].tolist()

predictions = {
    "TF-IDF": [],
    "BM25": [],
    "Sentence-BERT": [],
    "Hybrid Model": []
}

thresholds = {
    "TF-IDF": 30,
    "BM25": 30,
    "Sentence-BERT": 50,
    "Hybrid Model": 40
}

print("Evaluating SkillMatch AI...\n")

for index, row in df.iterrows():

    result = analyze_resume(
        row["resume"],
        row["job_description"]
    )

    scores = {
        "TF-IDF": result["tfidf_score"],
        "BM25": result["bm25_score"],
        "Sentence-BERT": result["semantic_score"],
        "Hybrid Model": result["final_score"]
    }

    for name, score in scores.items():
        prediction = int(score >= thresholds[name])
        predictions[name].append(prediction)

    print(f"Evaluated {index + 1}/{len(df)}")

metrics = {}

for name, predicted in predictions.items():

    metrics[name] = {
        "accuracy": round(
            accuracy_score(actual, predicted) * 100, 2
        ),
        "precision": round(
            precision_score(
                actual, predicted, zero_division=0
            ) * 100, 2
        ),
        "recall": round(
            recall_score(
                actual, predicted, zero_division=0
            ) * 100, 2
        ),
        "f1_score": round(
            f1_score(
                actual, predicted, zero_division=0
            ) * 100, 2
        ),
        "confusion_matrix": confusion_matrix(
            actual, predicted, labels=[0, 1]
        ).tolist()
    }

    print(f"\n===== {name} =====")

    for metric, value in metrics[name].items():
        print(f"{metric}: {value}")

output_path = BASE_DIR / "models/metrics.json"

output_path.parent.mkdir(
    parents=True, exist_ok=True
)

with open(output_path, "w") as file:
    json.dump(metrics, file, indent=4)

print("\nEvaluation completed successfully!")
print("Metrics saved to models/metrics.json")
