"""
40 Realistic Multi-Member Dining Conflict Scenarios for Bangalore (Suite 1)

Scenarios cover diverse real-world group trade-offs:
- 2, 3, and 4 member groups.
- Budget constraints (₹300 - ₹2000 per two people).
- Dietary constraints (Vegetarian, Vegan, Jain, Halal).
- Geographical spread across Bangalore (Koramangala, Indiranagar, HSR, Whitefield, Jayanagar, etc.).
- Avoid dealbreakers (seafood, alcohol, pub, meat).
"""

from typing import List, Dict, Any

SCENARIOS: List[Dict[str, Any]] = [
    # ── 1. Budget & Vegetarian Conflicts (Scenarios 1 - 8) ────────
    {
        "id": "scenario_01",
        "description": "2 members: Strict vegetarian vs Budget fast food in Koramangala",
        "users": [
            {"raw_text": "pure vegetarian, craving masala dosa under 400", "cuisines": ["south_indian"], "rest_type": ["quick_bites"], "dish_pref": ["dosa"], "budget": 400, "location": "Koramangala", "dietary": ["vegetarian"], "avoid_list": ["meat"]},
            {"raw_text": "casual quick bites under 500", "cuisines": ["south_indian", "fast_food"], "rest_type": ["quick_bites"], "dish_pref": ["idli", "vada"], "budget": 500, "location": "Koramangala", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 500, "max_distance_km": 8.0, "avoid": ["meat"], "dietary": ["vegetarian"]}
    },
    {
        "id": "scenario_02",
        "description": "3 members: North Indian family dinner with strict budget ceiling ₹600 in Indiranagar",
        "users": [
            {"raw_text": "craving dal makhani and butter naan under 600", "cuisines": ["north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["dal makhani", "naan"], "budget": 600, "location": "Indiranagar", "dietary": ["vegetarian"], "avoid_list": []},
            {"raw_text": "north indian biryani under 700", "cuisines": ["north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["biryani"], "budget": 700, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "casual dining under 500", "cuisines": ["north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["paneer"], "budget": 500, "location": "Indiranagar", "dietary": ["vegetarian"], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 600, "max_distance_km": 8.0, "avoid": [], "dietary": ["vegetarian"]}
    },
    {
        "id": "scenario_03",
        "description": "2 members: College students in BTM craving cheap Chinese under ₹350",
        "users": [
            {"raw_text": "noodles and fried rice under 350", "cuisines": ["chinese"], "rest_type": ["quick_bites"], "dish_pref": ["noodles", "fried rice"], "budget": 350, "location": "BTM", "dietary": [], "avoid_list": []},
            {"raw_text": "momos and chili chicken under 400", "cuisines": ["chinese"], "rest_type": ["quick_bites"], "dish_pref": ["momos", "chili chicken"], "budget": 400, "location": "BTM", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 400, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_04",
        "description": "4 members: Work lunch in Whitefield with split budget and vegetarian member",
        "users": [
            {"raw_text": "pure veg thali under 400", "cuisines": ["north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["thali"], "budget": 400, "location": "Whitefield", "dietary": ["vegetarian"], "avoid_list": ["meat"]},
            {"raw_text": "quick lunch under 500", "cuisines": ["chinese", "north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["roti"], "budget": 500, "location": "Whitefield", "dietary": [], "avoid_list": []},
            {"raw_text": "biryani under 600", "cuisines": ["north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["biryani"], "budget": 600, "location": "Whitefield", "dietary": [], "avoid_list": []},
            {"raw_text": "healthy vegetarian food under 500", "cuisines": ["north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["dal"], "budget": 500, "location": "Whitefield", "dietary": ["vegetarian"], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 500, "max_distance_km": 10.0, "avoid": ["meat"], "dietary": ["vegetarian"]}
    },
    {
        "id": "scenario_05",
        "description": "2 members: Healthy South Indian breakfast in Jayanagar under ₹300",
        "users": [
            {"raw_text": "idli and filter coffee under 250", "cuisines": ["south_indian"], "rest_type": ["quick_bites"], "dish_pref": ["idli", "filter coffee"], "budget": 250, "location": "Jayanagar", "dietary": ["vegetarian"], "avoid_list": ["meat"]},
            {"raw_text": "crispy masala dosa under 300", "cuisines": ["south_indian"], "rest_type": ["quick_bites"], "dish_pref": ["dosa"], "budget": 300, "location": "Jayanagar", "dietary": ["vegetarian"], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 300, "max_distance_km": 6.0, "avoid": ["meat"], "dietary": ["vegetarian"]}
    },
    {
        "id": "scenario_06",
        "description": "3 members: Late night dessert and ice cream in HSR Layout under ₹450",
        "users": [
            {"raw_text": "waffles and ice cream under 400", "cuisines": ["desserts"], "rest_type": ["dessert_parlor"], "dish_pref": ["waffles", "ice cream"], "budget": 400, "location": "HSR", "dietary": [], "avoid_list": []},
            {"raw_text": "brownie and shakes under 450", "cuisines": ["desserts", "beverages"], "rest_type": ["dessert_parlor"], "dish_pref": ["brownie", "shake"], "budget": 450, "location": "HSR", "dietary": [], "avoid_list": []},
            {"raw_text": "sweet parlor under 500", "cuisines": ["desserts"], "rest_type": ["dessert_parlor"], "dish_pref": ["sundae"], "budget": 500, "location": "HSR", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 450, "max_distance_km": 8.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_07",
        "description": "2 members: Strict Jain dining with no onion no garlic under ₹700 in Malleshwaram",
        "users": [
            {"raw_text": "pure veg jain thali under 600", "cuisines": ["gujarati", "rajasthani", "north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["jain thali", "roti"], "budget": 600, "location": "Malleshwaram", "dietary": ["jain", "vegetarian"], "avoid_list": ["meat", "onion", "garlic"]},
            {"raw_text": "pure vegetarian rajasthani under 700", "cuisines": ["rajasthani", "north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["dal baati"], "budget": 700, "location": "Malleshwaram", "dietary": ["vegetarian"], "avoid_list": ["meat"]}
        ],
        "hard_constraints": {"budget_max": 700, "max_distance_km": 8.0, "avoid": ["meat"], "dietary": ["jain", "vegetarian"]}
    },
    {
        "id": "scenario_08",
        "description": "3 members: Fast food burger craving under ₹500 in JP Nagar",
        "users": [
            {"raw_text": "burgers and fries under 450", "cuisines": ["american", "fast_food"], "rest_type": ["fast_food"], "dish_pref": ["burger", "fries"], "budget": 450, "location": "JP Nagar", "dietary": [], "avoid_list": []},
            {"raw_text": "crispy chicken burger under 500", "cuisines": ["fast_food", "american"], "rest_type": ["fast_food"], "dish_pref": ["burger"], "budget": 500, "location": "JP Nagar", "dietary": [], "avoid_list": []},
            {"raw_text": "quick bites under 400", "cuisines": ["fast_food"], "rest_type": ["quick_bites"], "dish_pref": ["sandwich"], "budget": 400, "location": "JP Nagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 500, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },

    # ── 2. Coffee, Work & Cafe Vibe Scenarios (Scenarios 9 - 16) ──
    {
        "id": "scenario_09",
        "description": "2 members: Quiet work cafe with coffee & pasta in Koramangala 5th Block",
        "users": [
            {"raw_text": "quiet work cafe with wifi, coffee and pasta under 800", "cuisines": ["continental", "italian"], "rest_type": ["cafe"], "dish_pref": ["pasta", "coffee"], "budget": 800, "location": "Koramangala 5th Block", "dietary": [], "avoid_list": ["pub", "loud"]},
            {"raw_text": "cozy cafe with cappuccino under 700", "cuisines": ["cafe", "continental"], "rest_type": ["cafe"], "dish_pref": ["cappuccino", "sandwich"], "budget": 700, "location": "Koramangala 5th Block", "dietary": [], "avoid_list": ["alcohol"]}
        ],
        "hard_constraints": {"budget_max": 800, "max_distance_km": 6.0, "avoid": ["pub", "alcohol"], "dietary": []}
    },
    {
        "id": "scenario_10",
        "description": "3 members: Cozy cafe brunch in Indiranagar 100ft Road",
        "users": [
            {"raw_text": "brunch cafe with pancakes and eggs under 900", "cuisines": ["continental"], "rest_type": ["cafe"], "dish_pref": ["pancakes", "eggs"], "budget": 900, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "sandwich and cold brew in a cozy cafe under 800", "cuisines": ["cafe"], "rest_type": ["cafe"], "dish_pref": ["sandwich", "cold brew"], "budget": 800, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "continental cafe under 850", "cuisines": ["continental", "italian"], "rest_type": ["cafe"], "dish_pref": ["pasta"], "budget": 850, "location": "Indiranagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 900, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_11",
        "description": "2 members: Book-reading quiet cafe in Church Street / MG Road",
        "users": [
            {"raw_text": "peaceful cafe with tea and baked goods under 600", "cuisines": ["cafe", "bakery"], "rest_type": ["cafe"], "dish_pref": ["tea", "pastry"], "budget": 600, "location": "Church Street", "dietary": [], "avoid_list": ["pub", "loud"]},
            {"raw_text": "quiet coffee spot under 700", "cuisines": ["cafe"], "rest_type": ["cafe"], "dish_pref": ["latte", "cake"], "budget": 700, "location": "MG Road", "dietary": [], "avoid_list": ["alcohol"]}
        ],
        "hard_constraints": {"budget_max": 700, "max_distance_km": 5.0, "avoid": ["pub", "alcohol"], "dietary": []}
    },
    {
        "id": "scenario_12",
        "description": "4 members: Weekend group hangout in Bellandur cafe",
        "users": [
            {"raw_text": "cafe with pizza and iced tea under 800", "cuisines": ["italian", "cafe"], "rest_type": ["cafe"], "dish_pref": ["pizza", "iced tea"], "budget": 800, "location": "Bellandur", "dietary": [], "avoid_list": []},
            {"raw_text": "burgers and shakes under 750", "cuisines": ["american", "cafe"], "rest_type": ["cafe"], "dish_pref": ["burger", "shake"], "budget": 750, "location": "Bellandur", "dietary": [], "avoid_list": []},
            {"raw_text": "pasta and garlic bread under 900", "cuisines": ["italian"], "rest_type": ["cafe"], "dish_pref": ["pasta", "garlic bread"], "budget": 900, "location": "Bellandur", "dietary": [], "avoid_list": []},
            {"raw_text": "coffee and fries under 700", "cuisines": ["cafe"], "rest_type": ["cafe"], "dish_pref": ["coffee", "fries"], "budget": 700, "location": "Bellandur", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 850, "max_distance_km": 8.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_13",
        "description": "2 members: Artisanal bakery and dessert cafe in Lavelle Road",
        "users": [
            {"raw_text": "croissants and gourmet coffee under 900", "cuisines": ["bakery", "continental"], "rest_type": ["bakery", "cafe"], "dish_pref": ["croissant", "coffee"], "budget": 900, "location": "Lavelle Road", "dietary": [], "avoid_list": []},
            {"raw_text": "fine desserts and hot chocolate under 1000", "cuisines": ["desserts", "cafe"], "rest_type": ["cafe"], "dish_pref": ["hot chocolate", "tarts"], "budget": 1000, "location": "Lavelle Road", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1000, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_14",
        "description": "3 members: Casual tea and snack lounge in Marathahalli",
        "users": [
            {"raw_text": "chai and samosa snacks under 350", "cuisines": ["beverages", "fast_food"], "rest_type": ["quick_bites"], "dish_pref": ["chai", "samosa"], "budget": 350, "location": "Marathahalli", "dietary": [], "avoid_list": []},
            {"raw_text": "tea and bun maska under 400", "cuisines": ["beverages"], "rest_type": ["cafe"], "dish_pref": ["tea", "bun maska"], "budget": 400, "location": "Marathahalli", "dietary": [], "avoid_list": []},
            {"raw_text": "quick evening snacks under 450", "cuisines": ["fast_food"], "rest_type": ["quick_bites"], "dish_pref": ["maggi"], "budget": 450, "location": "Marathahalli", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 400, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_15",
        "description": "2 members: Organic vegan cafe in HSR Sector 4",
        "users": [
            {"raw_text": "vegan smoothie bowl and salad under 700", "cuisines": ["continental", "healthy_food"], "rest_type": ["cafe"], "dish_pref": ["smoothie bowl", "salad"], "budget": 700, "location": "HSR", "dietary": ["vegan"], "avoid_list": ["meat", "dairy"]},
            {"raw_text": "healthy plant based food under 800", "cuisines": ["healthy_food", "continental"], "rest_type": ["cafe"], "dish_pref": ["tofu salad", "juice"], "budget": 800, "location": "HSR", "dietary": ["vegan"], "avoid_list": ["meat"]}
        ],
        "hard_constraints": {"budget_max": 800, "max_distance_km": 7.0, "avoid": ["meat"], "dietary": ["vegan"]}
    },
    {
        "id": "scenario_16",
        "description": "3 members: Irani cafe nostalgia with bun maska and chai in Frazer Town",
        "users": [
            {"raw_text": "irani chai and bun maska under 300", "cuisines": ["cafe", "bakery"], "rest_type": ["irani_cafee", "cafe"], "dish_pref": ["irani chai", "bun maska"], "budget": 300, "location": "Frazer Town", "dietary": [], "avoid_list": []},
            {"raw_text": "keema pav and chai under 400", "cuisines": ["bakery", "mughlai"], "rest_type": ["irani_cafee", "quick_bites"], "dish_pref": ["keema pav", "tea"], "budget": 400, "location": "Frazer Town", "dietary": [], "avoid_list": []},
            {"raw_text": "classic bakery biscuits under 350", "cuisines": ["bakery"], "rest_type": ["bakery"], "dish_pref": ["mutton puff", "chai"], "budget": 350, "location": "Frazer Town", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 400, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },

    # ── 3. Craft Beer, Microbrewery & Pub Scenarios (Scenarios 17 - 24) 
    {
        "id": "scenario_17",
        "description": "3 members: Craft beer and wood-fired pizza in Koramangala",
        "users": [
            {"raw_text": "craft beer and pizza under 1400", "cuisines": ["italian", "continental"], "rest_type": ["microbrewery", "pub"], "dish_pref": ["craft beer", "pizza"], "budget": 1400, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "brewery with wheat beer and nachos under 1200", "cuisines": ["continental", "finger_food"], "rest_type": ["microbrewery"], "dish_pref": ["wheat beer", "nachos"], "budget": 1200, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "pub with good music under 1500", "cuisines": ["continental"], "rest_type": ["pub", "microbrewery"], "dish_pref": ["beer", "wings"], "budget": 1500, "location": "Koramangala", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1400, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_18",
        "description": "4 members: Microbrewery dinner in Indiranagar",
        "users": [
            {"raw_text": "stout beer and burger under 1500", "cuisines": ["american", "continental"], "rest_type": ["microbrewery"], "dish_pref": ["burger", "beer"], "budget": 1500, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "ipa beer and fries under 1300", "cuisines": ["finger_food"], "rest_type": ["microbrewery", "pub"], "dish_pref": ["fries", "beer"], "budget": 1300, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "pizza and drinks under 1600", "cuisines": ["italian"], "rest_type": ["microbrewery"], "dish_pref": ["pizza"], "budget": 1600, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "brewery food under 1400", "cuisines": ["continental"], "rest_type": ["microbrewery"], "dish_pref": ["nachos"], "budget": 1400, "location": "Indiranagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1500, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_19",
        "description": "2 members: Rooftop pub in MG Road with cocktails",
        "users": [
            {"raw_text": "rooftop cocktails and finger food under 1600", "cuisines": ["finger_food", "continental"], "rest_type": ["lounge", "pub"], "dish_pref": ["cocktail", "bruschetta"], "budget": 1600, "location": "MG Road", "dietary": [], "avoid_list": []},
            {"raw_text": "pub with nice skyline view under 1800", "cuisines": ["continental"], "rest_type": ["pub", "lounge"], "dish_pref": ["drinks", "pasta"], "budget": 1800, "location": "MG Road", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1700, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_20",
        "description": "3 members: Pub conflict - 2 want beer, 1 avoids alcohol strictly in Whitefield",
        "users": [
            {"raw_text": "craft beer under 1200", "cuisines": ["continental"], "rest_type": ["microbrewery", "pub"], "dish_pref": ["beer"], "budget": 1200, "location": "Whitefield", "dietary": [], "avoid_list": []},
            {"raw_text": "brewery with good food under 1300", "cuisines": ["finger_food"], "rest_type": ["microbrewery"], "dish_pref": ["pizza"], "budget": 1300, "location": "Whitefield", "dietary": [], "avoid_list": []},
            {"raw_text": "avoid alcohol, need good food and mocktails under 1000", "cuisines": ["continental"], "rest_type": ["casual_dining"], "dish_pref": ["pasta", "mocktail"], "budget": 1000, "location": "Whitefield", "dietary": [], "avoid_list": ["alcohol"]}
        ],
        "hard_constraints": {"budget_max": 1200, "max_distance_km": 8.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_21",
        "description": "2 members: Sports bar watching live cricket in Koramangala",
        "users": [
            {"raw_text": "sports screening with beer and wings under 1100", "cuisines": ["finger_food", "american"], "rest_type": ["pub", "bar"], "dish_pref": ["beer", "wings"], "budget": 1100, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "pub with big screen under 1200", "cuisines": ["continental"], "rest_type": ["pub"], "dish_pref": ["nachos", "fries"], "budget": 1200, "location": "Koramangala", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1200, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_22",
        "description": "3 members: Casual drinks and finger food in Church Street",
        "users": [
            {"raw_text": "budget pub with beer pitchers under 900", "cuisines": ["finger_food"], "rest_type": ["pub", "bar"], "dish_pref": ["beer pitcher"], "budget": 900, "location": "Church Street", "dietary": [], "avoid_list": []},
            {"raw_text": "peanut masala and drinks under 800", "cuisines": ["finger_food", "north_indian"], "rest_type": ["pub", "bar"], "dish_pref": ["peanut masala", "drink"], "budget": 800, "location": "Church Street", "dietary": [], "avoid_list": []},
            {"raw_text": "chilled pub under 1000", "cuisines": ["continental"], "rest_type": ["pub"], "dish_pref": ["fries", "beer"], "budget": 1000, "location": "Church Street", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 900, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_23",
        "description": "4 members: Microbrewery team outing in Sarjapur Road",
        "users": [
            {"raw_text": "fresh craft beer and tandoori under 1500", "cuisines": ["north_indian", "continental"], "rest_type": ["microbrewery"], "dish_pref": ["beer", "tandoori"], "budget": 1500, "location": "Sarjapur Road", "dietary": [], "avoid_list": []},
            {"raw_text": "brewery with wood fired pizza under 1400", "cuisines": ["italian"], "rest_type": ["microbrewery"], "dish_pref": ["pizza"], "budget": 1400, "location": "Sarjapur Road", "dietary": [], "avoid_list": []},
            {"raw_text": "nachos and craft beer under 1300", "cuisines": ["finger_food"], "rest_type": ["microbrewery"], "dish_pref": ["nachos", "beer"], "budget": 1300, "location": "Sarjapur Road", "dietary": [], "avoid_list": []},
            {"raw_text": "casual brewery dinner under 1600", "cuisines": ["continental"], "rest_type": ["microbrewery"], "dish_pref": ["pasta", "beer"], "budget": 1600, "location": "Sarjapur Road", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1500, "max_distance_km": 9.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_24",
        "description": "2 members: Elegant cocktail lounge in Residency Road",
        "users": [
            {"raw_text": "signature cocktails and dim sum under 1800", "cuisines": ["asian", "chinese"], "rest_type": ["lounge", "fine_dining"], "dish_pref": ["dim sum", "cocktail"], "budget": 1800, "location": "Residency Road", "dietary": [], "avoid_list": []},
            {"raw_text": "upscale lounge with music under 2000", "cuisines": ["continental", "finger_food"], "rest_type": ["lounge"], "dish_pref": ["sushi", "drinks"], "budget": 2000, "location": "Residency Road", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1900, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },

    # ── 4. Biryani, Mughlai & Non-Veg Scenarios (Scenarios 25 - 32)
    {
        "id": "scenario_25",
        "description": "3 members: Authentic Hyderabadi / Andhra Biryani craving in BTM",
        "users": [
            {"raw_text": "spicy chicken biryani under 600", "cuisines": ["andhra", "biryani"], "rest_type": ["casual_dining"], "dish_pref": ["chicken biryani"], "budget": 600, "location": "BTM", "dietary": [], "avoid_list": []},
            {"raw_text": "mutton biryani and chili chicken under 700", "cuisines": ["andhra", "hyderabadi"], "rest_type": ["casual_dining"], "dish_pref": ["mutton biryani", "chili chicken"], "budget": 700, "location": "BTM", "dietary": [], "avoid_list": []},
            {"raw_text": "spicy andhra meals under 500", "cuisines": ["andhra"], "rest_type": ["casual_dining"], "dish_pref": ["andhra meals"], "budget": 500, "location": "BTM", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 650, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_26",
        "description": "2 members: Late night kebabs and shawarma in Frazer Town (Halal requirement)",
        "users": [
            {"raw_text": "halal chicken shawarma and roll under 450", "cuisines": ["arabian", "middle_eastern"], "rest_type": ["quick_bites"], "dish_pref": ["shawarma"], "budget": 450, "location": "Frazer Town", "dietary": ["halal"], "avoid_list": []},
            {"raw_text": "tandoori chicken and seekh kebab under 600", "cuisines": ["mughlai", "north_indian"], "rest_type": ["quick_bites"], "dish_pref": ["kebab", "tandoori chicken"], "budget": 600, "location": "Frazer Town", "dietary": ["halal"], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 550, "max_distance_km": 7.0, "avoid": [], "dietary": ["halal"]}
    },
    {
        "id": "scenario_27",
        "description": "4 members: Mughlai buffet craving in Koramangala under ₹900",
        "users": [
            {"raw_text": "mughlai chicken curry and butter naan under 800", "cuisines": ["mughlai", "north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["chicken curry", "naan"], "budget": 800, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "mutton rogan josh under 900", "cuisines": ["mughlai"], "rest_type": ["casual_dining"], "dish_pref": ["mutton"], "budget": 900, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "dal makhani and paneer under 750", "cuisines": ["north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["dal makhani", "paneer"], "budget": 750, "location": "Koramangala", "dietary": ["vegetarian"], "avoid_list": []},
            {"raw_text": "tandoori kebabs under 850", "cuisines": ["north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["kebab"], "budget": 850, "location": "Koramangala", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 850, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_28",
        "description": "2 members: Mangalorean seafood craving in Indiranagar (strictly no vegetarian)",
        "users": [
            {"raw_text": "prawns ghee roast and fish curry under 1100", "cuisines": ["mangalorean", "seafood"], "rest_type": ["casual_dining"], "dish_pref": ["prawns ghee roast", "fish curry"], "budget": 1100, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "neer dosa and crab sukka under 1200", "cuisines": ["mangalorean", "seafood"], "rest_type": ["casual_dining"], "dish_pref": ["neer dosa", "crab"], "budget": 1200, "location": "Indiranagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1200, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_29",
        "description": "3 members: Seafood conflict - 2 crave seafood, 1 allergic (avoid seafood)",
        "users": [
            {"raw_text": "seafood fish fry under 900", "cuisines": ["mangalorean", "seafood"], "rest_type": ["casual_dining"], "dish_pref": ["fish fry"], "budget": 900, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "prawns curry under 1000", "cuisines": ["seafood", "south_indian"], "rest_type": ["casual_dining"], "dish_pref": ["prawns"], "budget": 1000, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "allergic to seafood, avoid seafood strictly, want chicken or veg under 800", "cuisines": ["south_indian", "north_indian"], "rest_type": ["casual_dining"], "dish_pref": ["chicken", "paneer"], "budget": 800, "location": "Koramangala", "dietary": [], "avoid_list": ["seafood"]}
        ],
        "hard_constraints": {"budget_max": 900, "max_distance_km": 7.0, "avoid": ["seafood"], "dietary": []}
    },
    {
        "id": "scenario_30",
        "description": "2 members: Arabian Mandi / Shawarma feast in Kammanahalli",
        "users": [
            {"raw_text": "chicken mandi and hummus under 800", "cuisines": ["arabian", "middle_eastern"], "rest_type": ["casual_dining"], "dish_pref": ["mandi", "hummus"], "budget": 800, "location": "Kammanahalli", "dietary": [], "avoid_list": []},
            {"raw_text": "shawarma platter under 750", "cuisines": ["arabian"], "rest_type": ["casual_dining"], "dish_pref": ["shawarma"], "budget": 750, "location": "Kammanahalli", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 800, "max_distance_km": 8.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_31",
        "description": "3 members: Donne Biryani military hotel in Banashankari under ₹450",
        "users": [
            {"raw_text": "chicken donne biryani under 400", "cuisines": ["south_indian"], "rest_type": ["quick_bites"], "dish_pref": ["donne biryani"], "budget": 400, "location": "Banashankari", "dietary": [], "avoid_list": []},
            {"raw_text": "mutton chopsy and biryani under 500", "cuisines": ["south_indian"], "rest_type": ["quick_bites"], "dish_pref": ["mutton", "biryani"], "budget": 500, "location": "Banashankari", "dietary": [], "avoid_list": []},
            {"raw_text": "military hotel non veg under 450", "cuisines": ["south_indian"], "rest_type": ["quick_bites"], "dish_pref": ["chili chicken"], "budget": 450, "location": "Banashankari", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 450, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_32",
        "description": "2 members: North Indian roadside Dhaba vibe in Bellandur",
        "users": [
            {"raw_text": "tandoori roti and kadai paneer under 550", "cuisines": ["north_indian"], "rest_type": ["dhaba", "casual_dining"], "dish_pref": ["kadai paneer", "roti"], "budget": 550, "location": "Bellandur", "dietary": ["vegetarian"], "avoid_list": []},
            {"raw_text": "butter chicken and lassi under 650", "cuisines": ["north_indian"], "rest_type": ["dhaba", "casual_dining"], "dish_pref": ["butter chicken", "lassi"], "budget": 650, "location": "Bellandur", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 600, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },

    # ── 5. Fine Dining, Asian & Global Scenarios (Scenarios 33 - 40)
    {
        "id": "scenario_33",
        "description": "2 members: Romantic Italian fine dining in Lavelle Road",
        "users": [
            {"raw_text": "romantic fine dining with handmade ravioli and wine under 2000", "cuisines": ["italian"], "rest_type": ["fine_dining"], "dish_pref": ["ravioli", "wine"], "budget": 2000, "location": "Lavelle Road", "dietary": [], "avoid_list": ["fast_food"]},
            {"raw_text": "truffle pasta and tiramisu under 2200", "cuisines": ["italian"], "rest_type": ["fine_dining"], "dish_pref": ["truffle pasta", "tiramisu"], "budget": 2200, "location": "Lavelle Road", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 2200, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_34",
        "description": "3 members: Authentic Japanese Sushi and Ramen in Indiranagar",
        "users": [
            {"raw_text": "tonkotsu ramen and gyoza under 1600", "cuisines": ["japanese"], "rest_type": ["casual_dining"], "dish_pref": ["ramen", "gyoza"], "budget": 1600, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "salmon sushi and miso soup under 1800", "cuisines": ["japanese"], "rest_type": ["casual_dining"], "dish_pref": ["sushi", "miso soup"], "budget": 1800, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "japanese tempura under 1500", "cuisines": ["japanese"], "rest_type": ["casual_dining"], "dish_pref": ["tempura"], "budget": 1500, "location": "Indiranagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1700, "max_distance_km": 7.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_35",
        "description": "2 members: Authentic Thai dining with Green Curry in Koramangala",
        "users": [
            {"raw_text": "pad thai and thai iced tea under 1200", "cuisines": ["thai", "asian"], "rest_type": ["casual_dining"], "dish_pref": ["pad thai", "thai iced tea"], "budget": 1200, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "thai green curry with jasmine rice under 1300", "cuisines": ["thai"], "rest_type": ["casual_dining"], "dish_pref": ["green curry"], "budget": 1300, "location": "Koramangala", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1300, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_36",
        "description": "4 members: Pan-Asian dim sum and bao feast in Whitefield",
        "users": [
            {"raw_text": "steamed dim sum and jasmine tea under 1400", "cuisines": ["asian", "chinese"], "rest_type": ["casual_dining"], "dish_pref": ["dim sum", "tea"], "budget": 1400, "location": "Whitefield", "dietary": [], "avoid_list": []},
            {"raw_text": "bao buns and pad thai under 1300", "cuisines": ["pan_asian", "asian"], "rest_type": ["casual_dining"], "dish_pref": ["bao", "pad thai"], "budget": 1300, "location": "Whitefield", "dietary": [], "avoid_list": []},
            {"raw_text": "asian noodles under 1200", "cuisines": ["chinese", "asian"], "rest_type": ["casual_dining"], "dish_pref": ["noodles"], "budget": 1200, "location": "Whitefield", "dietary": [], "avoid_list": []},
            {"raw_text": "crispy fried dumplings under 1500", "cuisines": ["asian"], "rest_type": ["casual_dining"], "dish_pref": ["dumplings"], "budget": 1500, "location": "Whitefield", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1400, "max_distance_km": 9.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_37",
        "description": "2 members: Mexican Tacos and Burritos in Koramangala",
        "users": [
            {"raw_text": "crispy tacos and guacamole under 800", "cuisines": ["mexican"], "rest_type": ["casual_dining"], "dish_pref": ["tacos", "guacamole"], "budget": 800, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "burrito bowl and salsa under 900", "cuisines": ["mexican"], "rest_type": ["casual_dining"], "dish_pref": ["burrito"], "budget": 900, "location": "Koramangala", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 900, "max_distance_km": 6.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_38",
        "description": "3 members: Korean BBQ / Bibimbap in Kalyan Nagar",
        "users": [
            {"raw_text": "bibimbap and kimchi under 1100", "cuisines": ["korean", "asian"], "rest_type": ["casual_dining"], "dish_pref": ["bibimbap", "kimchi"], "budget": 1100, "location": "Kalyan Nagar", "dietary": [], "avoid_list": []},
            {"raw_text": "korean fried chicken under 1200", "cuisines": ["korean"], "rest_type": ["casual_dining"], "dish_pref": ["korean chicken"], "budget": 1200, "location": "Kalyan Nagar", "dietary": [], "avoid_list": []},
            {"raw_text": "korean spicy ramen under 1000", "cuisines": ["korean", "asian"], "rest_type": ["casual_dining"], "dish_pref": ["ramen"], "budget": 1000, "location": "Kalyan Nagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1150, "max_distance_km": 8.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_39",
        "description": "2 members: Fine dining buffet in Central Bangalore under ₹2500",
        "users": [
            {"raw_text": "luxury buffet dinner with live counters under 2400", "cuisines": ["continental", "north_indian"], "rest_type": ["fine_dining"], "dish_pref": ["buffet", "desserts"], "budget": 2400, "location": "Central Bangalore", "dietary": [], "avoid_list": []},
            {"raw_text": "5-star hotel dining with multi-cuisine under 2500", "cuisines": ["european", "continental"], "rest_type": ["fine_dining"], "dish_pref": ["pasta", "grill"], "budget": 2500, "location": "Central Bangalore", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 2500, "max_distance_km": 8.0, "avoid": [], "dietary": []}
    },
    {
        "id": "scenario_40",
        "description": "4 members: Cross-city meetup (Koramangala, HSR, Indiranagar, BTM) craving Italian pizza under ₹900",
        "users": [
            {"raw_text": "thin crust pizza under 900", "cuisines": ["italian"], "rest_type": ["casual_dining"], "dish_pref": ["pizza"], "budget": 900, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "pasta and garlic bread under 850", "cuisines": ["italian"], "rest_type": ["casual_dining"], "dish_pref": ["pasta", "garlic bread"], "budget": 850, "location": "HSR", "dietary": [], "avoid_list": []},
            {"raw_text": "wood fired pizza under 950", "cuisines": ["italian"], "rest_type": ["casual_dining"], "dish_pref": ["pizza"], "budget": 950, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "italian casual dining under 800", "cuisines": ["italian"], "rest_type": ["casual_dining"], "dish_pref": ["pizza", "tiramisu"], "budget": 800, "location": "BTM", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 900, "max_distance_km": 10.0, "avoid": [], "dietary": []}
    }
]
