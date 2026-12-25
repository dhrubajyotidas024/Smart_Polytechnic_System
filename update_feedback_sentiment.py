import joblib
import re

from pathlib import Path
from collections import Counter

from db import get_db_connection

ROOT = Path(__file__).resolve().parent

model = joblib.load(
    ROOT / "models" / "sentiment_model.joblib"
)

connection = get_db_connection()
cursor = connection.cursor()

try:

    cursor.execute(
        """
        SELECT feedback_id, comment
        FROM feedback
        """
    )

    feedback_records = cursor.fetchall()

    if not feedback_records:
        raise RuntimeError("No feedback records found.")

    cleaned_comments = [
        re.sub(r"\s+", " ", comment.lower().strip())
        for feedback_id, comment in feedback_records
    ]

    predictions = model.predict(cleaned_comments)

    updates = [
        (str(sentiment), record[0])
        for record, sentiment in zip(
            feedback_records,
            predictions
        )
    ]

    cursor.executemany(
        """
        UPDATE feedback
        SET sentiment = %s
        WHERE feedback_id = %s
        """,
        updates
    )

    connection.commit()

    print("Feedback sentiments updated successfully!")
    print("Total feedback processed:", len(updates))

    print("\nUpdated Sentiment Distribution:")

    distribution = Counter(predictions)

    for sentiment in ["Positive", "Neutral", "Negative"]:
        print(sentiment, ":", distribution.get(sentiment, 0))

except Exception as error:

    connection.rollback()
    print("Error:", error)

finally:

    cursor.close()
    connection.close()