"""Santa's workshops: the 24 gift categories of data/gifts.csv grouped into nine."""

WORKSHOPS = {
    "toy_shop": ("Dolls, figures, plush, pretend play, vehicles and collectibles",
                 ["dolls_figures_plush", "pretend_play", "vehicles_rc", "collectibles"]),
    "games_puzzles": ("Building sets, puzzles, board and card games",
                      ["building", "puzzles", "board_card_games"]),
    "electronics": ("Electronics and video games", ["electronics", "video_games"]),
    "books_learning": ("Books, comics, science kits and things for school or the bedroom",
                       ["books_comics", "stem_science", "room_school"]),
    "arts_music": ("Arts, crafts and music", ["arts_crafts", "music"]),
    "outdoor": ("Outdoor toys, sport and ride-ons", ["outdoor_sport", "ride_ons"]),
    "animals": ("Pets and pet supplies", ["pets", "pet_supplies"]),
    "home_family": ("Clothes, treats, gifts for others and family or health wishes",
                    ["clothes_accessories", "food_treats", "family_health", "for_others"]),
    "special": ("Experiences and magical or impossible wishes", ["experiences", "magical_impossible"]),
}

CATEGORY_TO_WORKSHOP = {c: w for w, (_, cats) in WORKSHOPS.items() for c in cats}
