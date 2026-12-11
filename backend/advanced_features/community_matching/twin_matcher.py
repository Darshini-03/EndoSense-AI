
import math

import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity

FEATURES = [
    "sleep_hours",
    "stress_level",
    "cycle_length",
    "acne_score",
    "fatigue_score",
    "cravings_score"
]

def find_similar_profiles(user_profile, other_profiles, top_n=3):
    """
    Match anonymous profiles by symptom similarity.
    Never include names, email addresses or personal identifiers.
    """

    if not other_profiles:
        return []

    all_profiles = [user_profile] + other_profiles

    matrix = np.array([
        [float(profile.get(feature, 0)) for feature in FEATURES]
        for profile in all_profiles
    ])

    scaler = StandardScaler()
    scaled = scaler.fit_transform(matrix)

    similarities = cosine_similarity(
        scaled[0:1], scaled[1:]
    )[0]

    results = []

    for index, score in enumerate(similarities):
        score_value = float(score)

        if not math.isfinite(score_value):
            score_value = 0.0

        results.append({
            "anonymous_profile": f"Twin_{index + 1}",
            "similarity_percentage": round(
                max(0, score_value) * 100, 2
            )
        })

    results.sort(
        key=lambda item: item["similarity_percentage"],
        reverse=True
    )

    return results[:top_n]
