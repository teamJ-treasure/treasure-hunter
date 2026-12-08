from flask import Flask, jsonify, render_template, request

from game_logic import (
    create_new_game,
    draw_card,
    play_card,
    respond_defense,
    serialize_state,
)

app = Flask(__name__)

DEFAULT_PLAYERS = [
    {"name": "探險家 1", "role": "勇敢的探險家"},
    {"name": "探險家 2", "role": "聰明的考古學家"},
]

GAME_STATE = create_new_game(DEFAULT_PLAYERS)


@app.get("/")
def index():
    """渲染遊戲主頁。"""
    return render_template("index.html")


@app.get("/api/health")
def health():
    """健康檢查端點（供本機與 Render 部署驗證）。"""
    return jsonify({"status": "ok", "game": "尋寶大作戰", "stage": "V1.0"})


@app.get("/api/state")
def get_state():
    """取得目前遊戲狀態。"""
    return jsonify(serialize_state(GAME_STATE))


@app.post("/api/game/start")
def start_game():
    """以指定 2～4 位玩家重新開始遊戲。"""
    global GAME_STATE
    payload = request.get_json(silent=True) or {}
    raw_players = payload.get("players")

    if not isinstance(raw_players, list) or not (2 <= len(raw_players) <= 4):
        return jsonify({"ok": False, "error": "請提供 2 到 4 位玩家資料。"}), 400

    try:
        GAME_STATE = create_new_game(raw_players)
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

    return jsonify({"ok": True, "state": serialize_state(GAME_STATE)})


@app.post("/api/turn/draw")
def api_draw_card():
    """目前行動玩家抽取一張卡牌。"""
    if GAME_STATE["status"] != "playing":
        return jsonify({"ok": False, "error": "遊戲已結束，請重新開始。"}), 400
    if GAME_STATE.get("pending_defense"):
        return jsonify({"ok": False, "error": "請先完成防禦判定。"}), 400

    current_player_id = GAME_STATE["turn_order"][GAME_STATE["turn_index"]]
    result = draw_card(GAME_STATE, current_player_id, consume_turn=True)
    return jsonify({"ok": result["ok"], "result": result, "state": serialize_state(GAME_STATE)})


@app.post("/api/turn/play")
def api_play_card():
    """目前行動玩家打出一張效果卡牌。"""
    if GAME_STATE["status"] != "playing":
        return jsonify({"ok": False, "error": "遊戲已結束，請重新開始。"}), 400
    if GAME_STATE.get("pending_defense"):
        return jsonify({"ok": False, "error": "請先完成防禦判定。"}), 400

    payload = request.get_json(silent=True) or {}
    card = payload.get("card")
    target_id = payload.get("target_id")

    if not isinstance(card, str) or not card:
        return jsonify({"ok": False, "error": "請指定要使用的卡牌。"}), 400

    current_player_id = GAME_STATE["turn_order"][GAME_STATE["turn_index"]]
    parsed_target_id = int(target_id) if target_id is not None and str(target_id).isdigit() else None
    result = play_card(GAME_STATE, current_player_id, card, target_id=parsed_target_id)

    status_code = 200 if result.get("ok") else 400
    return jsonify({"ok": result.get("ok", False), "result": result, "state": serialize_state(GAME_STATE)}), status_code


@app.post("/api/turn/defense")
def api_respond_defense():
    """回應是否使用防禦卡抵擋偷竊。"""
    payload = request.get_json(silent=True) or {}
    use_defense = bool(payload.get("use_defense", False))
    result = respond_defense(GAME_STATE, use_defense=use_defense)
    status_code = 200 if result.get("ok") else 400
    return jsonify({"ok": result.get("ok", False), "result": result, "state": serialize_state(GAME_STATE)}), status_code


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)