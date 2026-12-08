import random
from typing import Any

CARD_TYPES = ("金幣卡", "紅寶石卡", "寶箱卡", "偷竊卡", "防禦卡")
SCORE_CARD_POINTS = {
    "金幣卡": 1,
    "紅寶石卡": 3,
    "寶箱卡": 4,
}
MAX_ROUNDS = 8
STARTING_HAND_SIZE = 3
STEAL_POINTS = 2


def create_deck() -> list[str]:
    """建立並回傳完整牌堆。"""
    deck = (
        ["金幣卡"] * 12
        + ["紅寶石卡"] * 8
        + ["寶箱卡"] * 6
        + ["偷竊卡"] * 8
        + ["防禦卡"] * 8
    )
    return deck


def shuffle_deck(deck: list[str]) -> list[str]:
    """將牌堆隨機洗牌並回傳。"""
    random.shuffle(deck)
    return deck


def init_players(player_configs: list[dict[str, str]]) -> list[dict[str, Any]]:
    """依玩家設定（2～4 人）建立初始玩家狀態資料。"""
    if not (2 <= len(player_configs) <= 4):
        raise ValueError("玩家人數必須介於 2 到 4 人之間。")

    players: list[dict[str, Any]] = []
    for idx, cfg in enumerate(player_configs):
        name = (cfg.get("name") or f"探險家 {idx + 1}").strip()
        role = (cfg.get("role") or "勇敢的探險家").strip()
        players.append(
            {
                "id": idx,
                "name": name,
                "role": role,
                "score": 0,
                "hand": [],
            }
        )
    return players


def reshuffle_discard_if_needed(game_state: dict[str, Any]) -> bool:
    """若牌堆為空且棄牌堆有牌，回收棄牌堆並洗牌；回傳是否成功補牌堆。"""
    if game_state["deck"]:
        return True
    discard = game_state.get("discard_pile", [])
    if not discard:
        return False
    game_state["deck"] = shuffle_deck(list(discard))
    game_state["discard_pile"] = []
    game_state["logs"].append("牌堆已抽完，已將棄牌堆重新洗牌為新牌堆。")
    return True


def deal_starting_cards(game_state: dict[str, Any], count: int = STARTING_HAND_SIZE) -> None:
    """為每位玩家依序發放指定張數起始手牌。"""
    for _ in range(count):
        for player in game_state["players"]:
            draw_card(game_state, player["id"], consume_turn=False)


def determine_turn_order(players: list[dict[str, Any]]) -> list[int]:
    """透過抽籤隨機決定行動順序，回傳玩家 id 順序清單。"""
    order = [p["id"] for p in players]
    random.shuffle(order)
    return order


def get_player_by_id(game_state: dict[str, Any], player_id: int) -> dict[str, Any]:
    """依玩家 id 取得玩家字典。"""
    for player in game_state["players"]:
        if player["id"] == player_id:
            return player
    raise ValueError(f"找不到玩家 ID: {player_id}")


def get_playable_cards(player: dict[str, Any]) -> list[str]:
    """取得玩家可主動打出的手牌（排除被動使用的防禦卡）。"""
    return [card for card in player["hand"] if card != "防禦卡"]


def has_playable_cards(player: dict[str, Any]) -> bool:
    """檢查玩家是否有可主動使用的效果卡牌。"""
    return len(get_playable_cards(player)) > 0


def clamp_score_min_zero(player: dict[str, Any]) -> None:
    """確保玩家分數不低於 0 分。"""
    if player["score"] < 0:
        player["score"] = 0


def advance_turn(game_state: dict[str, Any]) -> None:
    """推進至下一位玩家；若本輪結束則進入下一輪，滿 8 輪則結算遊戲。"""
    game_state["turn_index"] += 1
    if game_state["turn_index"] >= len(game_state["turn_order"]):
        game_state["turn_index"] = 0
        if game_state["round"] >= MAX_ROUNDS:
            game_state["status"] = "finished"
            game_state["winners"] = check_winner(game_state["players"])
            winner_names = "、".join(w["name"] for w in game_state["winners"])
            game_state["logs"].append(f"第 {MAX_ROUNDS} 輪結束！遊戲結算，獲勝者：{winner_names}。")
        else:
            game_state["round"] += 1
            game_state["logs"].append(f"=== 進入第 {game_state['round']} / {MAX_ROUNDS} 輪 ===")


def draw_card(game_state: dict[str, Any], player_id: int, consume_turn: bool = True) -> dict[str, Any]:
    """執行抽牌動作；若牌堆耗盡則防呆提示。"""
    player = get_player_by_id(game_state, player_id)
    if not reshuffle_discard_if_needed(game_state):
        msg = f"{player['name']} 嘗試抽牌，但牌堆與棄牌堆皆已無牌。"
        game_state["logs"].append(msg)
        if consume_turn:
            advance_turn(game_state)
        return {"ok": True, "drawn_card": None, "message": msg}

    drawn = game_state["deck"].pop()
    player["hand"].append(drawn)
    msg = f"{player['name']} 抽取了 1 張卡牌（{drawn}）。"
    if consume_turn:
        game_state["logs"].append(msg)
        advance_turn(game_state)
    return {"ok": True, "drawn_card": drawn, "message": msg}


def apply_score_card(player: dict[str, Any], card: str) -> int:
    """套用得分卡牌效果並回傳獲得分數。"""
    points = SCORE_CARD_POINTS[card]
    player["score"] += points
    clamp_score_min_zero(player)
    return points


def resolve_steal(
    game_state: dict[str, Any],
    attacker: dict[str, Any],
    defender: dict[str, Any],
    use_defense: bool,
    points: int = STEAL_POINTS,
) -> dict[str, Any]:
    """結算偷竊卡效果（含防禦卡抵擋與 0 分下限保護）。"""
    if use_defense and "防禦卡" in defender["hand"]:
        defender["hand"].remove("防禦卡")
        game_state["discard_pile"].append("防禦卡")
        msg = f"{defender['name']} 使用防禦卡，成功抵擋 {attacker['name']} 的偷竊攻擊！"
        game_state["logs"].append(msg)
        return {"ok": True, "defended": True, "stolen_points": 0, "message": msg}

    actual_stolen = min(defender["score"], points)
    defender["score"] -= actual_stolen
    attacker["score"] += actual_stolen
    clamp_score_min_zero(defender)
    clamp_score_min_zero(attacker)
    msg = f"{attacker['name']} 對 {defender['name']} 發動偷竊，成功偷取 {actual_stolen} 分！"
    game_state["logs"].append(msg)
    return {"ok": True, "defended": False, "stolen_points": actual_stolen, "message": msg}


def play_card(
    game_state: dict[str, Any],
    player_id: int,
    card: str,
    target_id: int | None = None,
) -> dict[str, Any]:
    """執行打出效果卡牌；若遇偷竊卡且目標有防禦卡，則進入待防禦確認狀態。"""
    player = get_player_by_id(game_state, player_id)

    if card == "防禦卡":
        return {"ok": False, "error": "防禦卡用於被偷竊時抵擋，無法於一般回合主動打出。"}

    if card not in player["hand"]:
        return {"ok": False, "error": f"手牌中沒有「{card}」。"}

    if card in SCORE_CARD_POINTS:
        player["hand"].remove(card)
        game_state["discard_pile"].append(card)
        gained = apply_score_card(player, card)
        msg = f"{player['name']} 使用「{card}」，獲得 {gained} 分（目前 {player['score']} 分）。"
        game_state["logs"].append(msg)
        advance_turn(game_state)
        return {"ok": True, "points_gained": gained, "message": msg}

    if card == "偷竊卡":
        if target_id is None or target_id == player_id:
            return {"ok": False, "error": "請選擇一位其他玩家作為偷竊目標。"}
        defender = get_player_by_id(game_state, target_id)
        player["hand"].remove("偷竊卡")
        game_state["discard_pile"].append("偷竊卡")

        if "防禦卡" in defender["hand"]:
            game_state["pending_defense"] = {
                "attacker_id": player["id"],
                "defender_id": defender["id"],
                "points": STEAL_POINTS,
            }
            msg = f"{player['name']} 對 {defender['name']} 使用偷竊卡！等待 {defender['name']} 決定是否使用防禦卡。"
            game_state["logs"].append(msg)
            return {"ok": True, "pending_defense": True, "message": msg}

        result = resolve_steal(game_state, player, defender, use_defense=False, points=STEAL_POINTS)
        advance_turn(game_state)
        return result

    return {"ok": False, "error": f"不支援的卡牌類型：{card}。"}


def respond_defense(game_state: dict[str, Any], use_defense: bool) -> dict[str, Any]:
    """處理被偷竊者是否使用防禦卡的回應，並推進回合。"""
    pending = game_state.get("pending_defense")
    if not pending:
        return {"ok": False, "error": "目前沒有待處理的防禦判定。"}

    attacker = get_player_by_id(game_state, pending["attacker_id"])
    defender = get_player_by_id(game_state, pending["defender_id"])
    points = pending["points"]
    game_state["pending_defense"] = None

    result = resolve_steal(game_state, attacker, defender, use_defense=use_defense, points=points)
    advance_turn(game_state)
    return result


def check_winner(players: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """比對所有玩家分數，回傳最高分獲勝者清單（支援平手並列）。"""
    if not players:
        return []
    max_score = max(p["score"] for p in players)
    return [p for p in players if p["score"] == max_score]


def create_new_game(player_configs: list[dict[str, str]]) -> dict[str, Any]:
    """建立並初始化一場全新的《尋寶大作戰》遊戲狀態。"""
    players = init_players(player_configs)
    deck = shuffle_deck(create_deck())
    turn_order = determine_turn_order(players)

    state: dict[str, Any] = {
        "status": "playing",
        "round": 1,
        "max_rounds": MAX_ROUNDS,
        "players": players,
        "turn_order": turn_order,
        "turn_index": 0,
        "deck": deck,
        "discard_pile": [],
        "pending_defense": None,
        "winners": [],
        "logs": ["遊戲開始！已隨機決定行動順序並發放每位玩家 3 張起始手牌。"],
    }
    deal_starting_cards(state, STARTING_HAND_SIZE)
    order_names = " -> ".join(get_player_by_id(state, pid)["name"] for pid in turn_order)
    state["logs"].append(f"抽籤順序：{order_names}")
    state["logs"].append("=== 第 1 / 8 輪 ===")
    return state


def serialize_state(game_state: dict[str, Any]) -> dict[str, Any]:
    """將內部遊戲狀態轉為前端 JSON API 可用的安全格式。"""
    current_player_id = game_state["turn_order"][game_state["turn_index"]] if game_state["turn_order"] else None
    current_player = get_player_by_id(game_state, current_player_id) if current_player_id is not None else None

    pending_info = None
    if game_state.get("pending_defense"):
        p = game_state["pending_defense"]
        att = get_player_by_id(game_state, p["attacker_id"])
        dfd = get_player_by_id(game_state, p["defender_id"])
        pending_info = {
            "attacker_id": att["id"],
            "attacker_name": att["name"],
            "defender_id": dfd["id"],
            "defender_name": dfd["name"],
            "points": p["points"],
        }

    return {
        "status": game_state["status"],
        "round": game_state["round"],
        "max_rounds": game_state["max_rounds"],
        "players": game_state["players"],
        "turn_order": game_state["turn_order"],
        "turn_index": game_state["turn_index"],
        "current_player_id": current_player_id,
        "current_player_name": current_player["name"] if current_player else "",
        "deck_count": len(game_state["deck"]),
        "discard_count": len(game_state["discard_pile"]),
        "pending_defense": pending_info,
        "winners": game_state["winners"],
        "logs": game_state["logs"][-30:],
    }