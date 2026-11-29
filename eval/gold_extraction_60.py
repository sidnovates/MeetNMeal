"""
60 Ground-Truth Natural Language Extraction Queries & Gold Annotations (Suite 2)

Covers diverse real-world dining expressions:
- Single & multi-cuisine cravings
- Dietary restrictions (vegetarian, vegan, halal, jain)
- Slang & atmospheric vibes (chill, romantic, quiet, pub, brewery, rooftop)
- Budget expressions (under 600, max 1000, 400-800, cheap, luxury)
- Explicit avoid lists (no seafood, avoid alcohol, no meat, not crowded)
- Specific Bangalore localities (Koramangala, Indiranagar, HSR, Whitefield, etc.)
"""

from typing import List, Dict, Any

EXTRACTION_GOLD_CASES: List[Dict[str, Any]] = [
    # ── 1. Simple Direct Cravings (1 - 10) ────────
    {
        "id": "ext_01",
        "input": "craving thin crust pizza under 600 in Koramangala",
        "gold": {
            "cuisines": ["italian"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 600,
            "avoid_list": [],
            "location": "Koramangala",
            "dishes": ["pizza", "thin crust pizza"]
        }
    },
    {
        "id": "ext_02",
        "input": "pure vegetarian south indian dosa under 300 in Jayanagar",
        "gold": {
            "cuisines": ["south_indian"],
            "vibe_terms": ["quick_bites"],
            "dietary": ["vegetarian"],
            "budget_max": 300,
            "avoid_list": [],
            "location": "Jayanagar",
            "dishes": ["dosa"]
        }
    },
    {
        "id": "ext_03",
        "input": "spicy chicken biryani under 500 in BTM",
        "gold": {
            "cuisines": ["andhra", "north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 500,
            "avoid_list": [],
            "location": "BTM",
            "dishes": ["biryani", "chicken biryani"]
        }
    },
    {
        "id": "ext_04",
        "input": "sushi and ramen in Indiranagar under 1500",
        "gold": {
            "cuisines": ["japanese"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 1500,
            "avoid_list": [],
            "location": "Indiranagar",
            "dishes": ["sushi", "ramen"]
        }
    },
    {
        "id": "ext_05",
        "input": "steamed momos and dim sum under 400 in Whitefield",
        "gold": {
            "cuisines": ["chinese", "asian"],
            "vibe_terms": ["quick_bites"],
            "dietary": [],
            "budget_max": 400,
            "avoid_list": [],
            "location": "Whitefield",
            "dishes": ["momos", "dim sum"]
        }
    },
    {
        "id": "ext_06",
        "input": "mexican tacos and burritos under 700 in Koramangala",
        "gold": {
            "cuisines": ["mexican"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 700,
            "avoid_list": [],
            "location": "Koramangala",
            "dishes": ["tacos", "burritos"]
        }
    },
    {
        "id": "ext_07",
        "input": "fresh craft beer and wood fired pizza under 1400 in HSR",
        "gold": {
            "cuisines": ["italian", "continental"],
            "vibe_terms": ["microbrewery"],
            "dietary": [],
            "budget_max": 1400,
            "avoid_list": [],
            "location": "HSR",
            "dishes": ["beer", "pizza"]
        }
    },
    {
        "id": "ext_08",
        "input": "butter chicken and garlic naan under 800 in Bellandur",
        "gold": {
            "cuisines": ["north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 800,
            "avoid_list": [],
            "location": "Bellandur",
            "dishes": ["butter chicken", "garlic naan"]
        }
    },
    {
        "id": "ext_09",
        "input": "burgers, fries and thick shakes under 500 in JP Nagar",
        "gold": {
            "cuisines": ["american", "fast_food"],
            "vibe_terms": ["fast_food", "quick_bites"],
            "dietary": [],
            "budget_max": 500,
            "avoid_list": [],
            "location": "JP Nagar",
            "dishes": ["burgers", "fries", "shakes"]
        }
    },
    {
        "id": "ext_10",
        "input": "waffles and Belgian chocolate ice cream under 400 in MG Road",
        "gold": {
            "cuisines": ["desserts"],
            "vibe_terms": ["dessert_parlor"],
            "dietary": [],
            "budget_max": 400,
            "avoid_list": [],
            "location": "MG Road",
            "dishes": ["waffles", "ice cream"]
        }
    },

    # ── 2. Dietary & Restriction Specific (11 - 22) ────────
    {
        "id": "ext_11",
        "input": "strict vegetarian, quiet cafe, craving noodles under 600, avoid seafood",
        "gold": {
            "cuisines": ["chinese"],
            "vibe_terms": ["cafe"],
            "dietary": ["vegetarian"],
            "budget_max": 600,
            "avoid_list": ["seafood"],
            "location": None,
            "dishes": ["noodles"]
        }
    },
    {
        "id": "ext_12",
        "input": "pure veg jain food with no onion no garlic under 700 in Malleshwaram",
        "gold": {
            "cuisines": ["gujarati", "rajasthani", "north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["jain", "vegetarian"],
            "budget_max": 700,
            "avoid_list": ["onion", "garlic"],
            "location": "Malleshwaram",
            "dishes": []
        }
    },
    {
        "id": "ext_13",
        "input": "halal chicken shawarma and kebabs under 450 in Frazer Town",
        "gold": {
            "cuisines": ["arabian", "middle_eastern", "mughlai"],
            "vibe_terms": ["quick_bites"],
            "dietary": ["halal"],
            "budget_max": 450,
            "avoid_list": [],
            "location": "Frazer Town",
            "dishes": ["shawarma", "kebabs"]
        }
    },
    {
        "id": "ext_14",
        "input": "plant based vegan smoothie bowl and salad under 650 in Indiranagar",
        "gold": {
            "cuisines": ["healthy_food", "continental"],
            "vibe_terms": ["cafe"],
            "dietary": ["vegan"],
            "budget_max": 650,
            "avoid_list": [],
            "location": "Indiranagar",
            "dishes": ["smoothie bowl", "salad"]
        }
    },
    {
        "id": "ext_15",
        "input": "strictly no alcohol and no pubs, nice family north indian dinner under 900 in Marathahalli",
        "gold": {
            "cuisines": ["north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 900,
            "avoid_list": ["alcohol", "pub"],
            "location": "Marathahalli",
            "dishes": []
        }
    },
    {
        "id": "ext_16",
        "input": "severe seafood allergy, avoid fish and prawns, craving chicken biryani under 600",
        "gold": {
            "cuisines": ["north_indian", "andhra"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 600,
            "avoid_list": ["seafood", "fish", "prawns"],
            "location": None,
            "dishes": ["chicken biryani"]
        }
    },
    {
        "id": "ext_17",
        "input": "pure veg udipi breakfast with idli vada and filter coffee under 200 in Basavanagudi",
        "gold": {
            "cuisines": ["south_indian"],
            "vibe_terms": ["quick_bites"],
            "dietary": ["vegetarian"],
            "budget_max": 200,
            "avoid_list": [],
            "location": "Basavanagudi",
            "dishes": ["idli", "vada", "filter coffee"]
        }
    },
    {
        "id": "ext_18",
        "input": "halal arabian mandi platter for group under 1200 in Kammanahalli",
        "gold": {
            "cuisines": ["arabian", "middle_eastern"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["halal"],
            "budget_max": 1200,
            "avoid_list": [],
            "location": "Kammanahalli",
            "dishes": ["mandi"]
        }
    },
    {
        "id": "ext_19",
        "input": "vegan gluten free bowls under 800 in Koramangala 4th Block",
        "gold": {
            "cuisines": ["healthy_food", "continental"],
            "vibe_terms": ["cafe"],
            "dietary": ["vegan"],
            "budget_max": 800,
            "avoid_list": [],
            "location": "Koramangala 4th Block",
            "dishes": ["bowls"]
        }
    },
    {
        "id": "ext_20",
        "input": "pure vegetarian thali with paneer and dal baati under 550 in Rajajinagar",
        "gold": {
            "cuisines": ["rajasthani", "north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["vegetarian"],
            "budget_max": 550,
            "avoid_list": [],
            "location": "Rajajinagar",
            "dishes": ["thali", "paneer", "dal baati"]
        }
    },
    {
        "id": "ext_21",
        "input": "no pork, no beef, halal chicken tandoori under 700 in Commercial Street",
        "gold": {
            "cuisines": ["mughlai", "north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["halal"],
            "budget_max": 700,
            "avoid_list": ["pork", "beef"],
            "location": "Commercial Street",
            "dishes": ["tandoori"]
        }
    },
    {
        "id": "ext_22",
        "input": "strictly avoid meat, looking for pure veg Italian pasta under 800 in Lavelle Road",
        "gold": {
            "cuisines": ["italian"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["vegetarian"],
            "budget_max": 800,
            "avoid_list": ["meat"],
            "location": "Lavelle Road",
            "dishes": ["pasta"]
        }
    },

    # ── 3. Atmosphere & Vibe Requests (23 - 35) ────────
    {
        "id": "ext_23",
        "input": "quiet work cafe with fast wifi and cappuccino under 500 in Koramangala 5th Block",
        "gold": {
            "cuisines": ["continental"],
            "vibe_terms": ["cafe"],
            "dietary": [],
            "budget_max": 500,
            "avoid_list": [],
            "location": "Koramangala 5th Block",
            "dishes": ["cappuccino"]
        }
    },
    {
        "id": "ext_24",
        "input": "romantic rooftop fine dining for anniversary dinner under 2500 in Lavelle Road",
        "gold": {
            "cuisines": ["italian", "continental"],
            "vibe_terms": ["fine_dining"],
            "dietary": [],
            "budget_max": 2500,
            "avoid_list": [],
            "location": "Lavelle Road",
            "dishes": []
        }
    },
    {
        "id": "ext_25",
        "input": "lively microbrewery with outdoor seating and wheat beer under 1600 in Indiranagar",
        "gold": {
            "cuisines": ["continental", "finger_food"],
            "vibe_terms": ["microbrewery"],
            "dietary": [],
            "budget_max": 1600,
            "avoid_list": [],
            "location": "Indiranagar",
            "dishes": ["beer", "wheat beer"]
        }
    },
    {
        "id": "ext_26",
        "input": "sports bar with live screening, cheap beer and chicken wings under 1000 in Church Street",
        "gold": {
            "cuisines": ["american", "finger_food"],
            "vibe_terms": ["pub", "bar"],
            "dietary": [],
            "budget_max": 1000,
            "avoid_list": [],
            "location": "Church Street",
            "dishes": ["beer", "wings"]
        }
    },
    {
        "id": "ext_27",
        "input": "cozy aesthetic cafe with books, hot chocolate and brownies under 600 in HSR",
        "gold": {
            "cuisines": ["desserts", "continental"],
            "vibe_terms": ["cafe"],
            "dietary": [],
            "budget_max": 600,
            "avoid_list": [],
            "location": "HSR",
            "dishes": ["hot chocolate", "brownies"]
        }
    },
    {
        "id": "ext_28",
        "input": "highway style dhaba with butter chicken and lassi under 600 in Electronic City",
        "gold": {
            "cuisines": ["north_indian"],
            "vibe_terms": ["dhaba", "casual_dining"],
            "dietary": [],
            "budget_max": 600,
            "avoid_list": [],
            "location": "Electronic City",
            "dishes": ["butter chicken", "lassi"]
        }
    },
    {
        "id": "ext_29",
        "input": "fancy cocktail lounge with techno music and finger food under 2000 in Residency Road",
        "gold": {
            "cuisines": ["finger_food", "continental"],
            "vibe_terms": ["lounge", "club"],
            "dietary": [],
            "budget_max": 2000,
            "avoid_list": [],
            "location": "Residency Road",
            "dishes": ["cocktail", "finger food"]
        }
    },
    {
        "id": "ext_30",
        "input": "family friendly casual dining with multi cuisine under 1100 in Bannerghatta Road",
        "gold": {
            "cuisines": ["north_indian", "chinese"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 1100,
            "avoid_list": [],
            "location": "Bannerghatta Road",
            "dishes": []
        }
    },
    {
        "id": "ext_31",
        "input": "authentic irani cafe with chai and bun maska under 250 in Frazer Town",
        "gold": {
            "cuisines": ["bakery"],
            "vibe_terms": ["irani_cafee", "cafe"],
            "dietary": [],
            "budget_max": 250,
            "avoid_list": [],
            "location": "Frazer Town",
            "dishes": ["chai", "bun maska"]
        }
    },
    {
        "id": "ext_32",
        "input": "street food chaat counter with pani puri and pav bhaji under 200 in VV Puram",
        "gold": {
            "cuisines": ["street_food", "fast_food"],
            "vibe_terms": ["quick_bites"],
            "dietary": [],
            "budget_max": 200,
            "avoid_list": [],
            "location": None,
            "dishes": ["pani puri", "pav bhaji", "chaat"]
        }
    },
    {
        "id": "ext_33",
        "input": "quiet breakfast cafe with eggs benedict and iced latte under 750 in Ulsoor",
        "gold": {
            "cuisines": ["continental"],
            "vibe_terms": ["cafe"],
            "dietary": [],
            "budget_max": 750,
            "avoid_list": [],
            "location": "Ulsoor",
            "dishes": ["eggs benedict", "iced latte"]
        }
    },
    {
        "id": "ext_34",
        "input": "rooftop microbrewery with stout beer and nachos under 1500 in Whitefield",
        "gold": {
            "cuisines": ["finger_food", "continental"],
            "vibe_terms": ["microbrewery"],
            "dietary": [],
            "budget_max": 1500,
            "avoid_list": [],
            "location": "Whitefield",
            "dishes": ["beer", "nachos"]
        }
    },
    {
        "id": "ext_35",
        "input": "peaceful tea lounge with herbal infusions under 400 in Cunningham Road",
        "gold": {
            "cuisines": ["beverages"],
            "vibe_terms": ["cafe", "lounge"],
            "dietary": [],
            "budget_max": 400,
            "avoid_list": [],
            "location": "Cunningham Road",
            "dishes": ["tea"]
        }
    },

    # ── 4. Complex Multi-Constraint Cravings (36 - 50) ────────
    {
        "id": "ext_36",
        "input": "vegetarian, craving spicy thai red curry and spring rolls under 900 in Indiranagar, no mushrooms",
        "gold": {
            "cuisines": ["thai", "asian"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["vegetarian"],
            "budget_max": 900,
            "avoid_list": ["mushrooms"],
            "location": "Indiranagar",
            "dishes": ["red curry", "spring rolls"]
        }
    },
    {
        "id": "ext_37",
        "input": "cheap student lunch under 300 in BTM, craving egg fried rice and chilly chicken, avoid fancy restaurants",
        "gold": {
            "cuisines": ["chinese"],
            "vibe_terms": ["quick_bites"],
            "dietary": [],
            "budget_max": 300,
            "avoid_list": ["fancy restaurants"],
            "location": "BTM",
            "dishes": ["egg fried rice", "chilly chicken"]
        }
    },
    {
        "id": "ext_38",
        "input": "date night in Koramangala under 1800, craving handmade gnocchi and red wine, quiet atmosphere avoid loud pubs",
        "gold": {
            "cuisines": ["italian"],
            "vibe_terms": ["fine_dining", "casual_dining"],
            "dietary": [],
            "budget_max": 1800,
            "avoid_list": ["loud pubs", "pub"],
            "location": "Koramangala",
            "dishes": ["gnocchi", "wine"]
        }
    },
    {
        "id": "ext_39",
        "input": "mangalorean seafood feast with neer dosa and fish curry under 1200 in Indiranagar",
        "gold": {
            "cuisines": ["mangalorean", "seafood"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 1200,
            "avoid_list": [],
            "location": "Indiranagar",
            "dishes": ["neer dosa", "fish curry"]
        }
    },
    {
        "id": "ext_40",
        "input": "quick evening snacks in Bellandur under 250, tea and samosa, avoid oily fast food",
        "gold": {
            "cuisines": ["fast_food", "beverages"],
            "vibe_terms": ["quick_bites"],
            "dietary": [],
            "budget_max": 250,
            "avoid_list": ["oily fast food"],
            "location": "Bellandur",
            "dishes": ["tea", "samosa"]
        }
    },
    {
        "id": "ext_41",
        "input": "korean bbq bibimbap and fried chicken under 1300 in Kalyan Nagar",
        "gold": {
            "cuisines": ["korean", "asian"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 1300,
            "avoid_list": [],
            "location": "Kalyan Nagar",
            "dishes": ["bibimbap", "fried chicken"]
        }
    },
    {
        "id": "ext_42",
        "input": "andhra spicy meals and chicken 65 under 450 in Marathahalli",
        "gold": {
            "cuisines": ["andhra", "south_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 450,
            "avoid_list": [],
            "location": "Marathahalli",
            "dishes": ["andhra meals", "chicken 65"]
        }
    },
    {
        "id": "ext_43",
        "input": "lebanese mezze platter, falafel and hummus under 850 in Richmond Road",
        "gold": {
            "cuisines": ["lebanese", "middle_eastern"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 850,
            "avoid_list": [],
            "location": "Richmond Road",
            "dishes": ["mezze platter", "falafel", "hummus"]
        }
    },
    {
        "id": "ext_44",
        "input": "pure vegetarian south indian meals with thali under 350 in Vijayanagar",
        "gold": {
            "cuisines": ["south_indian"],
            "vibe_terms": ["quick_bites", "casual_dining"],
            "dietary": ["vegetarian"],
            "budget_max": 350,
            "avoid_list": [],
            "location": "Vijay Nagar",
            "dishes": ["thali", "meals"]
        }
    },
    {
        "id": "ext_45",
        "input": "continental sizzler and soup under 900 in Brigade Road",
        "gold": {
            "cuisines": ["continental"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 900,
            "avoid_list": [],
            "location": "Brigade Road",
            "dishes": ["sizzler", "soup"]
        }
    },
    {
        "id": "ext_46",
        "input": "tandoori momos and thukpa under 400 in Koramangala 7th Block",
        "gold": {
            "cuisines": ["tibetan", "chinese"],
            "vibe_terms": ["quick_bites"],
            "dietary": [],
            "budget_max": 400,
            "avoid_list": [],
            "location": "Koramangala 7th Block",
            "dishes": ["momos", "thukpa"]
        }
    },
    {
        "id": "ext_47",
        "input": "cheesy garlic bread and loaded pepperoni pizza under 1100 in Sarjapur Road",
        "gold": {
            "cuisines": ["italian"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 1100,
            "avoid_list": [],
            "location": "Sarjapur Road",
            "dishes": ["garlic bread", "pizza"]
        }
    },
    {
        "id": "ext_48",
        "input": "mutton donne biryani and chicken chopsy under 500 in Banashankari",
        "gold": {
            "cuisines": ["south_indian"],
            "vibe_terms": ["quick_bites"],
            "dietary": [],
            "budget_max": 500,
            "avoid_list": [],
            "location": "Banashankari",
            "dishes": ["donne biryani", "chicken chopsy"]
        }
    },
    {
        "id": "ext_49",
        "input": "croissant sandwich and cold brew coffee under 600 in Indiranagar",
        "gold": {
            "cuisines": ["bakery", "continental"],
            "vibe_terms": ["cafe"],
            "dietary": [],
            "budget_max": 600,
            "avoid_list": [],
            "location": "Indiranagar",
            "dishes": ["croissant", "sandwich", "cold brew"]
        }
    },
    {
        "id": "ext_50",
        "input": "cozy dinner with pasta and red sauce under 800 in JP Nagar, avoid non-veg",
        "gold": {
            "cuisines": ["italian"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["vegetarian"],
            "budget_max": 800,
            "avoid_list": ["non-veg"],
            "location": "JP Nagar",
            "dishes": ["pasta"]
        }
    },

    # ── 5. Conversational, Slang & Edge Cases (51 - 60) ────────
    {
        "id": "ext_51",
        "input": "looking for a nice spot to hang out with friends, cheap beer and fries under 800 in Koramangala",
        "gold": {
            "cuisines": ["finger_food"],
            "vibe_terms": ["pub", "microbrewery"],
            "dietary": [],
            "budget_max": 800,
            "avoid_list": [],
            "location": "Koramangala",
            "dishes": ["beer", "fries"]
        }
    },
    {
        "id": "ext_52",
        "input": "need a place with good paneer tikka and naan, budget around 600 for two, veg only please",
        "gold": {
            "cuisines": ["north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["vegetarian"],
            "budget_max": 600,
            "avoid_list": [],
            "location": None,
            "dishes": ["paneer tikka", "naan"]
        }
    },
    {
        "id": "ext_53",
        "input": "want some spicy andhra chili chicken and biryani under 500, no pubs",
        "gold": {
            "cuisines": ["andhra"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 500,
            "avoid_list": ["pubs"],
            "location": None,
            "dishes": ["chili chicken", "biryani"]
        }
    },
    {
        "id": "ext_54",
        "input": "craving sushi roll and edamame, budget max 2000 in Lavelle Road",
        "gold": {
            "cuisines": ["japanese"],
            "vibe_terms": ["fine_dining", "casual_dining"],
            "dietary": [],
            "budget_max": 2000,
            "avoid_list": [],
            "location": "Lavelle Road",
            "dishes": ["sushi", "edamame"]
        }
    },
    {
        "id": "ext_55",
        "input": "healthy lunch spot with salads and smoothies under 600 in HSR Layout",
        "gold": {
            "cuisines": ["healthy_food", "continental"],
            "vibe_terms": ["cafe"],
            "dietary": [],
            "budget_max": 600,
            "avoid_list": [],
            "location": "HSR",
            "dishes": ["salads", "smoothies"]
        }
    },
    {
        "id": "ext_56",
        "input": "family dinner in Whitefield, north indian curry and roti under 1000, no loud music",
        "gold": {
            "cuisines": ["north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": [],
            "budget_max": 1000,
            "avoid_list": ["loud music"],
            "location": "Whitefield",
            "dishes": ["curry", "roti"]
        }
    },
    {
        "id": "ext_57",
        "input": "midnight craving for mutton roll and shawarma under 350 in Frazer Town",
        "gold": {
            "cuisines": ["arabian", "mughlai"],
            "vibe_terms": ["quick_bites"],
            "dietary": [],
            "budget_max": 350,
            "avoid_list": [],
            "location": "Frazer Town",
            "dishes": ["mutton roll", "shawarma"]
        }
    },
    {
        "id": "ext_58",
        "input": "pure veg jain thali without garlic or onion under 500 in Jayanagar",
        "gold": {
            "cuisines": ["gujarati", "rajasthani", "north_indian"],
            "vibe_terms": ["casual_dining"],
            "dietary": ["jain", "vegetarian"],
            "budget_max": 500,
            "avoid_list": ["garlic", "onion"],
            "location": "Jayanagar",
            "dishes": ["thali"]
        }
    },
    {
        "id": "ext_59",
        "input": "cafe with hot churros and chocolate sauce under 450 in Church Street",
        "gold": {
            "cuisines": ["desserts", "continental"],
            "vibe_terms": ["cafe"],
            "dietary": [],
            "budget_max": 450,
            "avoid_list": [],
            "location": "Church Street",
            "dishes": ["churros", "chocolate sauce"]
        }
    },
    {
        "id": "ext_60",
        "input": "rooftop dinner with cocktail and woodfired margherita pizza under 1700 in Indiranagar",
        "gold": {
            "cuisines": ["italian"],
            "vibe_terms": ["lounge", "casual_dining"],
            "dietary": [],
            "budget_max": 1700,
            "avoid_list": [],
            "location": "Indiranagar",
            "dishes": ["cocktail", "pizza"]
        }
    }
]
