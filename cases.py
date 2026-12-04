import random

PITY_THRESHOLD = 40

CASES = {
    "cheap": {
        "name": "Дешевый кейс 📦",
        "price": 50,
        "emoji": "🟢",
        "drops": [
            {"name": "Пепе-новичок", "rarity": "common", "chance": 70, "reward": 20},
            {"name": "Пепе-боец", "rarity": "rare", "chance": 25, "reward": 100},
            {"name": "Пепе-маг", "rarity": "epic", "chance": 4, "reward": 300},
            {"name": "Пепе-бог", "rarity": "legendary", "chance": 1, "reward": 1000},
        ]
    },
    "premium": {
        "name": "Премиум кейс 💎",
        "price": 200,
        "emoji": "🔵",
        "drops": [
            {"name": "Пепе-воин", "rarity": "common", "chance": 50, "reward": 80},
            {"name": "Пепе-рыцарь", "rarity": "rare", "chance": 35, "reward": 250},
            {"name": "Пепе-король", "rarity": "epic", "chance": 12, "reward": 600},
            {"name": "Пепе-император", "rarity": "legendary", "chance": 3, "reward": 2500},
        ]
    },
    "legendary": {
        "name": "Легендарный кейс 👑",
        "price": 500,
        "emoji": "🟡",
        "drops": [
            {"name": "Пепе-тень", "rarity": "rare", "chance": 60, "reward": 200},
            {"name": "Пепе-дух", "rarity": "epic", "chance": 30, "reward": 800},
            {"name": "Золотой Пепе", "rarity": "legendary", "chance": 9, "reward": 3000},
            {"name": "🔥 НАСТОЯЩИЙ NFT ПЕПЕ 🔥", "rarity": "mythic", "chance": 1, "reward": 10000},
        ]
    }
}

RARITY_EMOJI = {
    "common": "⚪",
    "rare": "🔵",
    "epic": "🟣",
    "legendary": "🟡",
    "mythic": "🔴✨"
}

HIGH_RARITIES = {"legendary", "mythic"}

def roll_case(case_key: str, pity_count: int) -> tuple:
    case = CASES[case_key]
    if pity_count + 1 >= PITY_THRESHOLD:
        high_drops = [d for d in case["drops"] if d["rarity"] in HIGH_RARITIES]
        if high_drops:
            weights = [d["chance"] for d in high_drops]
            guaranteed = random.choices(high_drops, weights=weights, k=1)[0]
            return guaranteed, 0, True
    rand = random.randint(1, 100)
    cumulative = 0
    drop = case["drops"][-1]
    for d in case["drops"]:
        cumulative += d["chance"]
        if rand <= cumulative:
            drop = d
            break
    if drop["rarity"] in HIGH_RARITIES:
        new_pity = 0
    else:
        new_pity = pity_count + 1
    return drop, new_pity, False