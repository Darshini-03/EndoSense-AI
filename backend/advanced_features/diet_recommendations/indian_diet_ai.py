
def get_indian_diet_plan(preference="vegetarian", goal="balanced"):
    """
    Generate general Indian meal suggestions.
    Not a medical diet or disease treatment.
    """

    meals = {
        "vegetarian": {
            "breakfast": "Vegetable oats or idli with sambar",
            "lunch": "Roti, dal, mixed vegetables and curd",
            "snack": "Roasted chana or a seasonal fruit",
            "dinner": "Vegetable khichdi with curd"
        },
        "non_vegetarian": {
            "breakfast": "Vegetable omelette with whole-grain toast",
            "lunch": "Roti, dal, vegetables and grilled chicken",
            "snack": "Fruit or unsweetened yogurt",
            "dinner": "Rice, vegetables and grilled fish"
        },
        "vegan": {
            "breakfast": "Vegetable poha with peanuts",
            "lunch": "Roti, chickpea curry and vegetables",
            "snack": "Roasted chana or fruit",
            "dinner": "Vegetable dal khichdi"
        }
    }

    if preference not in meals:
        raise ValueError(
            "Choose vegetarian, non_vegetarian or vegan."
        )

    general_tips = [
        "Include vegetables and fibre-rich foods.",
        "Choose whole grains regularly.",
        "Include a suitable protein source in meals.",
        "Drink water throughout the day.",
        "Limit frequent sugary drinks."
    ]

    return {
        "diet_preference": preference,
        "goal": goal,
        "meal_plan": meals[preference],
        "general_tips": general_tips,
        "disclaimer": (
            "General educational suggestions only. "
            "Not a personalized medical diet or treatment."
        )
    }


if __name__ == "__main__":
    print(get_indian_diet_plan("vegetarian"))
