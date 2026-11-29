"""
15 Abstract Vibe & Free-Text Scenarios (Hard Slice for Semantic Search)

These scenarios test semantic understanding where traditional TF-IDF keyword overlap fails:
- Abstract desires ("cozy and light", "romantic date night", "artsy bohemian corner")
- Mood & experiential queries ("rainy day comfort", "clean mindful eating", "zen peaceful quiet")
- Zero explicit cuisine/dish tokens given in user prompts, forcing pure semantic reasoning.
"""

from typing import List, Dict, Any

VIBE_HARD_SCENARIOS: List[Dict[str, Any]] = [
    {
        "id": "vibe_01",
        "description": "2 members: Something cozy, quiet, and light after a heavy week",
        "users": [
            {"raw_text": "something cozy, quiet, and light after a heavy week under 600", "cuisines": [], "rest_type": ["cafe"], "dish_pref": [], "budget": 600, "location": "Koramangala", "dietary": [], "avoid_list": ["loud", "pub"]},
            {"raw_text": "calm peaceful cafe with soothing vibes under 700", "cuisines": [], "rest_type": ["cafe"], "dish_pref": [], "budget": 700, "location": "Koramangala", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 650, "max_distance_km": 6.0, "avoid": ["pub", "bar"], "dietary": []},
        "target_intent": "calm cafe with light snacks and relaxing ambiance"
    },
    {
        "id": "vibe_02",
        "description": "2 members: Intimate romantic anniversary date with dim soft lighting",
        "users": [
            {"raw_text": "intimate romantic spot for an anniversary date with soft lighting under 2000", "cuisines": [], "rest_type": ["fine_dining"], "dish_pref": [], "budget": 2000, "location": "Lavelle Road", "dietary": [], "avoid_list": ["fast_food", "loud"]},
            {"raw_text": "elegant romantic dinner with good ambiance under 2200", "cuisines": [], "rest_type": ["fine_dining"], "dish_pref": [], "budget": 2200, "location": "Lavelle Road", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 2200, "max_distance_km": 6.0, "avoid": ["fast_food"], "dietary": []},
        "target_intent": "candlelight romantic fine dining"
    },
    {
        "id": "vibe_03",
        "description": "2 members: Artsy bohemian corner to read a book and sip slow-drip brew",
        "users": [
            {"raw_text": "artsy aesthetic corner to read a book quietly under 500", "cuisines": [], "rest_type": ["cafe"], "dish_pref": [], "budget": 500, "location": "Church Street", "dietary": [], "avoid_list": ["pub", "loud"]},
            {"raw_text": "cozy book cafe with great coffee under 600", "cuisines": [], "rest_type": ["cafe"], "dish_pref": [], "budget": 600, "location": "Church Street", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 600, "max_distance_km": 5.0, "avoid": ["pub"], "dietary": []},
        "target_intent": "artistic book cafe with slow coffee"
    },
    {
        "id": "vibe_04",
        "description": "3 members: Warm comfort food for a chilly rainy evening",
        "users": [
            {"raw_text": "warm hearty comfort food on a cold rainy evening under 600", "cuisines": [], "rest_type": ["casual_dining"], "dish_pref": [], "budget": 600, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "steaming hot comfort meal under 700", "cuisines": [], "rest_type": ["casual_dining"], "dish_pref": [], "budget": 700, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "comforting soul food under 650", "cuisines": [], "rest_type": ["casual_dining"], "dish_pref": [], "budget": 650, "location": "Indiranagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 650, "max_distance_km": 7.0, "avoid": [], "dietary": []},
        "target_intent": "hot soups, steaming broths, hearty comfort dining"
    },
    {
        "id": "vibe_05",
        "description": "2 members: Healthy clean eating, mindful guilt-free nourishment",
        "users": [
            {"raw_text": "healthy clean eating, organic and guilt-free nourishment under 800", "cuisines": ["healthy_food"], "rest_type": ["cafe"], "dish_pref": [], "budget": 800, "location": "HSR", "dietary": ["vegetarian"], "avoid_list": ["oily", "junk"]},
            {"raw_text": "fresh mindful wholesome nutrition under 900", "cuisines": ["healthy_food"], "rest_type": ["cafe"], "dish_pref": [], "budget": 900, "location": "HSR", "dietary": [], "avoid_list": ["meat"]}
        ],
        "hard_constraints": {"budget_max": 850, "max_distance_km": 7.0, "avoid": ["meat"], "dietary": ["vegetarian"]},
        "target_intent": "organic salads, cold pressed juices, superfood bowls"
    },
    {
        "id": "vibe_06",
        "description": "3 members: Bustling street food energy, lively chaotic evening bites",
        "users": [
            {"raw_text": "bustling street food energy with crowd and local snacks under 300", "cuisines": [], "rest_type": ["quick_bites"], "dish_pref": [], "budget": 300, "location": "Basavanagudi", "dietary": [], "avoid_list": ["fancy"]},
            {"raw_text": "vibrant street vendor bites under 250", "cuisines": [], "rest_type": ["quick_bites"], "dish_pref": [], "budget": 250, "location": "Basavanagudi", "dietary": [], "avoid_list": []},
            {"raw_text": "authentic evening street stalls under 300", "cuisines": [], "rest_type": ["quick_bites"], "dish_pref": [], "budget": 300, "location": "Basavanagudi", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 300, "max_distance_km": 6.0, "avoid": [], "dietary": []},
        "target_intent": "busy food street with hot local snacks"
    },
    {
        "id": "vibe_07",
        "description": "4 members: Unwind with colleagues after grueling sprint, craft drinks and finger bites",
        "users": [
            {"raw_text": "unwind with team after work with fresh chilled brews under 1300", "cuisines": ["finger_food"], "rest_type": ["microbrewery"], "dish_pref": [], "budget": 1300, "location": "Bellandur", "dietary": [], "avoid_list": []},
            {"raw_text": "relaxed brewery patio to vent about work under 1200", "cuisines": [], "rest_type": ["microbrewery"], "dish_pref": [], "budget": 1200, "location": "Bellandur", "dietary": [], "avoid_list": []},
            {"raw_text": "good music and finger food under 1400", "cuisines": ["finger_food"], "rest_type": ["pub"], "dish_pref": [], "budget": 1400, "location": "Bellandur", "dietary": [], "avoid_list": []},
            {"raw_text": "spacious place with drinks under 1250", "cuisines": [], "rest_type": ["microbrewery"], "dish_pref": [], "budget": 1250, "location": "Bellandur", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1350, "max_distance_km": 8.0, "avoid": [], "dietary": []},
        "target_intent": "spacious tech-corridor microbrewery"
    },
    {
        "id": "vibe_08",
        "description": "2 members: Nostalgic heritage old-world Bangalore charm, timeless and humble",
        "users": [
            {"raw_text": "nostalgic old Bangalore heritage joint with history under 250", "cuisines": ["south_indian"], "rest_type": ["quick_bites"], "dish_pref": [], "budget": 250, "location": "Jayanagar", "dietary": ["vegetarian"], "avoid_list": ["western", "modern"]},
            {"raw_text": "humble traditional landmark breakfast under 300", "cuisines": ["south_indian"], "rest_type": ["quick_bites"], "dish_pref": [], "budget": 300, "location": "Jayanagar", "dietary": ["vegetarian"], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 300, "max_distance_km": 6.0, "avoid": [], "dietary": ["vegetarian"]},
        "target_intent": "vintage tiffin room with authentic heritage filter coffee"
    },
    {
        "id": "vibe_09",
        "description": "3 members: Open-air breezy rooftop with sunset view and creative sips",
        "users": [
            {"raw_text": "breezy rooftop with sunset skyline view under 1600", "cuisines": ["continental"], "rest_type": ["lounge", "pub"], "dish_pref": [], "budget": 1600, "location": "MG Road", "dietary": [], "avoid_list": ["basement"]},
            {"raw_text": "open air terrace lounge with cocktails under 1800", "cuisines": ["finger_food"], "rest_type": ["lounge"], "dish_pref": [], "budget": 1800, "location": "MG Road", "dietary": [], "avoid_list": []},
            {"raw_text": "scenic rooftop evening spot under 1500", "cuisines": [], "rest_type": ["pub"], "dish_pref": [], "budget": 1500, "location": "MG Road", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1700, "max_distance_km": 6.0, "avoid": [], "dietary": []},
        "target_intent": "panoramic elevated terrace with evening drinks"
    },
    {
        "id": "vibe_10",
        "description": "2 members: Fiery spicy soulful meal that clears the sinuses",
        "users": [
            {"raw_text": "fiery spicy food that clears the sinuses and hits the soul under 600", "cuisines": ["andhra"], "rest_type": ["casual_dining"], "dish_pref": [], "budget": 600, "location": "BTM", "dietary": [], "avoid_list": ["bland", "sweet"]},
            {"raw_text": "bold spicy flavorful hot curry under 700", "cuisines": ["andhra", "chettinad"], "rest_type": ["casual_dining"], "dish_pref": [], "budget": 700, "location": "BTM", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 650, "max_distance_km": 6.0, "avoid": [], "dietary": []},
        "target_intent": "authentic spicy regional Andhra or Chettinad"
    },
    {
        "id": "vibe_11",
        "description": "3 members: Opulent celebratory feast for a big career milestone",
        "users": [
            {"raw_text": "opulent celebratory banquet dinner for a milestone under 2500", "cuisines": ["fine_dining"], "rest_type": ["fine_dining"], "dish_pref": [], "budget": 2500, "location": "Central Bangalore", "dietary": [], "avoid_list": ["fast_food", "cheap"]},
            {"raw_text": "grand luxury dining experience with five star hospitality under 2800", "cuisines": [], "rest_type": ["fine_dining"], "dish_pref": [], "budget": 2800, "location": "Central Bangalore", "dietary": [], "avoid_list": []},
            {"raw_text": "fancy celebratory spread under 2400", "cuisines": [], "rest_type": ["fine_dining"], "dish_pref": [], "budget": 2400, "location": "Central Bangalore", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 2600, "max_distance_km": 8.0, "avoid": ["fast_food"], "dietary": []},
        "target_intent": "5-star hotel banquet / luxury fine dining"
    },
    {
        "id": "vibe_12",
        "description": "2 members: Unhurried, sunlit Sunday brunch with breezy conversations",
        "users": [
            {"raw_text": "unhurried sunlit brunch with outdoor green garden seating under 1100", "cuisines": ["continental"], "rest_type": ["cafe"], "dish_pref": [], "budget": 1100, "location": "Indiranagar", "dietary": [], "avoid_list": ["dark", "crowded"]},
            {"raw_text": "lazy sunday brunch with fresh baked goods under 1000", "cuisines": ["bakery", "cafe"], "rest_type": ["cafe"], "dish_pref": [], "budget": 1000, "location": "Indiranagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1100, "max_distance_km": 6.0, "avoid": [], "dietary": []},
        "target_intent": "garden brunch cafe with natural daylight"
    },
    {
        "id": "vibe_13",
        "description": "3 members: Late-night nocturnal cravings with casual comfort warmth",
        "users": [
            {"raw_text": "late night midnight food with friends after 11pm under 500", "cuisines": [], "rest_type": ["casual_dining"], "dish_pref": [], "budget": 500, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "midnight comfort meal under 600", "cuisines": [], "rest_type": ["casual_dining"], "dish_pref": [], "budget": 600, "location": "Koramangala", "dietary": [], "avoid_list": []},
            {"raw_text": "satisfying night hunger under 450", "cuisines": [], "rest_type": ["quick_bites"], "dish_pref": [], "budget": 450, "location": "Koramangala", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 550, "max_distance_km": 7.0, "avoid": [], "dietary": []},
        "target_intent": "reliable late-night dining and comfort rolls/curries"
    },
    {
        "id": "vibe_14",
        "description": "2 members: Zen peaceful sanctuary, minimal noise, natural whole foods",
        "users": [
            {"raw_text": "zen peaceful sanctuary with minimal noise and natural whole foods under 800", "cuisines": ["healthy_food"], "rest_type": ["cafe"], "dish_pref": [], "budget": 800, "location": "Whitefield", "dietary": ["vegetarian"], "avoid_list": ["loud", "meat"]},
            {"raw_text": "quiet mindful dining with calming tea under 750", "cuisines": ["beverages"], "rest_type": ["cafe"], "dish_pref": [], "budget": 750, "location": "Whitefield", "dietary": ["vegetarian"], "avoid_list": ["pub"]}
        ],
        "hard_constraints": {"budget_max": 800, "max_distance_km": 8.0, "avoid": ["meat", "pub"], "dietary": ["vegetarian"]},
        "target_intent": "mindful wellness cafe with calming interior"
    },
    {
        "id": "vibe_15",
        "description": "4 members: High-energy electric party crowd with loud DJ music",
        "users": [
            {"raw_text": "high energy party vibe with loud beats and dancing crowd under 1800", "cuisines": ["finger_food"], "rest_type": ["club", "pub"], "dish_pref": [], "budget": 1800, "location": "Indiranagar", "dietary": [], "avoid_list": ["quiet", "boring"]},
            {"raw_text": "packed party venue with drinks under 1600", "cuisines": [], "rest_type": ["club", "lounge"], "dish_pref": [], "budget": 1600, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "loud music and cocktails under 1900", "cuisines": ["continental"], "rest_type": ["club"], "dish_pref": [], "budget": 1900, "location": "Indiranagar", "dietary": [], "avoid_list": []},
            {"raw_text": "vibrant nightlife spot under 1700", "cuisines": [], "rest_type": ["pub"], "dish_pref": [], "budget": 1700, "location": "Indiranagar", "dietary": [], "avoid_list": []}
        ],
        "hard_constraints": {"budget_max": 1850, "max_distance_km": 7.0, "avoid": [], "dietary": []},
        "target_intent": "energetic weekend dance club / high-tempo lounge"
    }
]
