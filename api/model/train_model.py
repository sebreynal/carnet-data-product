"""Train the upgrade model of Carnet and save it as a joblib file.

Run it from the carnet-api folder: python model/train_model.py
"""
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

CATEGORIES = ["device", "channel"]
NUMBERS = ["active_days_30d", "notes_30d", "shared_notes_30d"]
TARGET = "upgraded"

# 1. Load the data and split it
users = pd.read_csv("data/carnet_users.csv")
X = users[CATEGORIES + NUMBERS]
y = users[TARGET]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# 2. Build the pipeline: preprocessing, then the classifier
preprocessing = ColumnTransformer(
    [
        ("categories", OneHotEncoder(handle_unknown="ignore"), CATEGORIES),
        ("numbers", StandardScaler(), NUMBERS),
    ]
)
model = Pipeline(
    [
        ("preprocessing", preprocessing),
        ("classifier", LogisticRegression(max_iter=1000)),
    ]
)
model.fit(X_train, y_train)

# 3. Check the model on users it has never seen
probabilities = model.predict_proba(X_test)[:, 1]
results = pd.DataFrame({"upgraded": y_test, "probability": probabilities})
average_probability = results.groupby("upgraded")["probability"].mean()
print("Average upgrade probability on the test set:")
print(average_probability.round(3))

# 4. Save the whole pipeline in one file
joblib.dump(model, "model/carnet_upgrade_model.joblib")
print("Model saved to model/carnet_upgrade_model.joblib")
