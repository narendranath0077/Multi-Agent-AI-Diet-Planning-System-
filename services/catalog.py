from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Food:
    name: str
    portion: str
    calories: int
    protein_g: float
    carbs_g: float
    fats_g: float
    cost_inr: float
    diets: frozenset[str]
    tags: frozenset[str]


MEDICAL_RULES = {
    "diabetes": {
        "avoid_tags": {"high_sugar"},
        "notes": ["Keep fruit portions moderate and pair carbs with protein or fiber."],
    },
    "pcos": {
        "avoid_tags": {"high_sugar"},
        "notes": ["Favor steady protein intake and high-fiber carbohydrates."],
    },
    "hypertension": {
        "avoid_tags": {"high_sodium"},
        "notes": ["Keep sodium lower by preferring home-style meals and yogurt-based sides."],
    },
    "high_cholesterol": {
        "avoid_tags": {"high_cholesterol"},
        "notes": ["Favor legumes, soy, oats, and vegetables over rich fried items."],
    },
}


BREAKFAST_BASES = [
    Food("Rolled oats", "60 g", 230, 8.0, 40.0, 4.5, 18, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Vegetable poha", "1 bowl", 240, 5.0, 42.0, 5.0, 20, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Vegetable upma", "1 bowl", 250, 6.0, 39.0, 7.0, 22, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"gluten"})),
    Food("Ragi dosa", "2 medium", 220, 6.0, 38.0, 5.0, 24, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Besan chilla", "2 medium", 260, 12.0, 28.0, 9.0, 26, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Idli", "3 pieces", 210, 7.0, 41.0, 2.0, 24, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Dalia porridge", "1 bowl", 225, 7.0, 39.0, 4.0, 19, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Moong chilla", "2 medium", 240, 13.0, 24.0, 8.0, 24, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
]

BREAKFAST_PROTEINS = [
    Food("Greek yogurt", "200 g", 140, 18.0, 8.0, 4.0, 35, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
    Food("Paneer bhurji", "100 g", 210, 18.0, 6.0, 12.0, 45, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
    Food("Tofu scramble", "120 g", 160, 15.0, 6.0, 8.0, 36, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"soy"})),
    Food("Boiled eggs", "2 eggs", 140, 12.0, 1.0, 10.0, 18, frozenset({"eggetarian", "non_vegetarian"}), frozenset({"egg", "high_cholesterol"})),
    Food("Sprouts salad", "1 bowl", 150, 11.0, 22.0, 2.0, 18, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
]

FRUITS = [
    Food("Banana", "1 medium", 105, 1.3, 27.0, 0.3, 8, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"high_sugar"})),
    Food("Apple", "1 medium", 95, 0.5, 25.0, 0.3, 12, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Papaya", "150 g", 65, 0.7, 16.0, 0.2, 10, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Guava", "1 large", 68, 2.5, 14.0, 1.0, 12, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Orange", "1 medium", 72, 1.4, 18.0, 0.2, 10, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Pear", "1 medium", 98, 0.6, 26.0, 0.2, 13, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
]

TOPPERS = [
    Food("Chia seeds", "1 tbsp", 60, 2.0, 5.0, 4.0, 10, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Almonds", "15 g", 87, 3.0, 3.0, 7.5, 14, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"tree_nut"})),
    Food("Pumpkin seeds", "15 g", 84, 4.0, 2.0, 7.0, 12, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
]

GRAINS = [
    Food("Brown rice", "1.5 cups", 325, 7.0, 67.0, 2.5, 24, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Whole wheat roti", "3 rotis", 300, 9.0, 58.0, 4.5, 18, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"gluten"})),
    Food("Foxtail millet", "1.5 cups", 300, 8.0, 60.0, 4.0, 26, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Quinoa", "1.5 cups", 290, 10.0, 52.0, 5.0, 40, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Jowar roti", "3 rotis", 285, 8.0, 56.0, 3.5, 20, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
]

PROTEINS = [
    Food("Moong dal", "1 bowl", 210, 14.0, 29.0, 4.0, 20, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Rajma curry", "1 bowl", 240, 15.0, 33.0, 5.0, 26, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Chole masala", "1 bowl", 260, 14.0, 35.0, 6.0, 26, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Paneer tikka", "150 g", 320, 28.0, 10.0, 18.0, 65, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
    Food("Tofu curry", "150 g", 230, 20.0, 11.0, 11.0, 52, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"soy"})),
    Food("Grilled chicken breast", "150 g", 280, 42.0, 0.0, 10.0, 85, frozenset({"non_vegetarian"}), frozenset()),
    Food("Fish curry", "150 g", 260, 32.0, 6.0, 11.0, 90, frozenset({"non_vegetarian"}), frozenset({"fish"})),
    Food("Egg curry", "2 eggs", 210, 14.0, 5.0, 14.0, 28, frozenset({"eggetarian", "non_vegetarian"}), frozenset({"egg", "high_cholesterol"})),
]

VEGGIES = [
    Food("Mixed vegetable sabzi", "1 bowl", 130, 4.0, 18.0, 4.0, 18, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Palak saute", "1 bowl", 110, 5.0, 11.0, 4.0, 20, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Bhindi sabzi", "1 bowl", 120, 4.0, 14.0, 5.0, 22, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Cucumber salad", "1 plate", 45, 2.0, 8.0, 0.5, 12, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Cabbage peas stir-fry", "1 bowl", 115, 4.0, 16.0, 3.5, 16, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Carrot beans poriyal", "1 bowl", 118, 4.0, 15.0, 4.0, 17, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
]

SIDES = [
    Food("Plain curd", "150 g", 100, 6.0, 8.0, 4.0, 15, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
    Food("Sambar", "1 bowl", 110, 5.0, 16.0, 3.0, 14, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Buttermilk", "250 ml", 60, 3.0, 7.0, 2.0, 10, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
    Food("Mint raita", "150 g", 90, 5.0, 7.0, 3.5, 14, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
]

SNACKS = [
    Food("Roasted chana", "40 g", 150, 8.0, 24.0, 2.0, 12, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Fruit chaat", "1 bowl", 120, 2.0, 28.0, 1.0, 18, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"high_sugar"})),
    Food("Greek yogurt cup", "150 g", 105, 14.0, 6.0, 3.0, 28, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
    Food("Boiled egg snack", "2 eggs", 140, 12.0, 1.0, 10.0, 18, frozenset({"eggetarian", "non_vegetarian"}), frozenset({"egg", "high_cholesterol"})),
    Food("Peanut-free trail mix", "30 g", 170, 6.0, 12.0, 11.0, 24, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"tree_nut"})),
    Food("Protein lassi", "250 ml", 170, 14.0, 16.0, 5.0, 28, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
    Food("Roasted makhana", "30 g", 110, 4.0, 18.0, 3.0, 16, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Chana chaat", "1 bowl", 160, 9.0, 22.0, 3.0, 18, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset({"fiber_rich"})),
    Food("Corn chaat", "1 bowl", 145, 5.0, 24.0, 3.0, 16, frozenset({"vegetarian", "eggetarian", "vegan", "non_vegetarian"}), frozenset()),
    Food("Yogurt parfait", "150 g", 135, 11.0, 14.0, 3.0, 24, frozenset({"vegetarian", "eggetarian", "non_vegetarian"}), frozenset({"dairy"})),
]

ALL_FOODS = BREAKFAST_BASES + BREAKFAST_PROTEINS + FRUITS + TOPPERS + GRAINS + PROTEINS + VEGGIES + SIDES + SNACKS
