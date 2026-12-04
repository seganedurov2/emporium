from flask import Flask, render_template, request, redirect, url_for, jsonify, send_from_directory
from datetime import datetime
import os

from app.services.game_service import game_service
from app.models.game_state import GameState
from app.engines.game_engine import REGIONS
from app.engines.notions import get_notions
from app.engines.portraits import PORTRAITS_DIR


app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'emporium-dev-secret-key')


@app.route("/portraits/<path:filename>")
def portraits(filename):
    return send_from_directory(PORTRAITS_DIR, filename)


@app.context_processor
def inject_notions():
    return {"notions": get_notions()}


@app.route("/")
def index():
    state = game_service.get_state()
    return render_template("index.html", state=state)


@app.route("/new-game", methods=["GET", "POST"])
def new_game():
    if request.method == "GET":
        return render_template("new_game.html", now=datetime.now())
    
    campaign_name = request.form.get("campaign_name", "New Campaign")
    difficulty = request.form.get("difficulty", "medium")
    game_service.new_game(campaign_name, difficulty)
    return redirect(url_for("dashboard"))


@app.route("/load-game", methods=["GET"])
def load_game_page():
    saves = game_service.list_saves()
    return render_template("load_game.html", saves=saves)


@app.route("/load-game/<int:slot>", methods=["POST"])
def load_game(slot):
    state = game_service.load_game(slot)
    if not state:
        return "Save not found", 404
    return redirect(url_for("dashboard"))


@app.route("/save-game", methods=["POST"])
def save_game():
    slot = request.form.get("slot", type=int)
    success = game_service.save_game(slot)
    if not success:
        return "Failed to save", 400
    return jsonify({"success": True})


@app.route("/dashboard")
def dashboard():
    state = game_service.get_state()
    if not state:
        return redirect(url_for("index"))
    return render_template("dashboard.html", state=state)


@app.route("/advance-week", methods=["POST"])
def advance_week():
    result = game_service.advance_week()
    if "error" in result:
        return jsonify({"error": result["error"]}), 400
    if request.accept_mimetypes.best == "application/json":
        return jsonify(result)
    return redirect(url_for("dashboard"))


@app.route("/venues")
def venues():
    state = game_service.get_state()
    if not state:
        return redirect(url_for("index"))
    return render_template("venues.html", state=state)


@app.route("/venues/<venue>")
def venue_detail(venue):
    state = game_service.get_state()
    if not state:
        return redirect(url_for("index"))
    venue_data = state.model_dump().get(venue, {})
    return render_template("venue_detail.html", state=state, venue=venue, venue_data=venue_data)


@app.route("/venues/<venue>/add-character", methods=["POST"])
def add_character_to_venue(venue):
    state = game_service.get_state()
    if not state:
        return "No active game", 400
    character_id = request.form.get("character_id")
    character = next((c for c in state.characters if c["id"] == character_id), None)
    if not character:
        return "Character not found", 404
    result = game_service.add_character_to_venue(venue, character)
    if "error" in result:
        return result["error"], 400
    return redirect(url_for("venue_detail", venue=venue))


@app.route("/venues/<venue>/upgrade", methods=["POST"])
def upgrade_venue(venue):
    result = game_service.upgrade_venue(venue)
    if "error" in result:
        return result["error"], 400
    return redirect(url_for("venue_detail", venue=venue))


@app.route("/market")
def market():
    state = game_service.get_state()
    if not state:
        return redirect(url_for("index"))
    game_service.ensure_market_candidates()
    return render_template("market.html", state=state)


@app.route("/employees")
def employees():
    state = game_service.get_state()
    if not state:
        return redirect(url_for("index"))
    return render_template("employees.html", state=state)


@app.route("/employees/hire/<int:candidate_index>", methods=["POST"])
def hire_employee(candidate_index):
    result = game_service.hire_employee(candidate_index)
    if "error" in result:
        return result["error"], 400
    return redirect(url_for("employees"))


@app.route("/employees/buy-slot", methods=["POST"])
def buy_hiring_slot():
    result = game_service.buy_hiring_slot()
    if "error" in result:
        return result["error"], 400
    return redirect(url_for("employees"))


@app.route("/market/buy/<character_id>", methods=["POST"])
def buy_character(character_id):
    result = game_service.buy_character(character_id)
    if "error" in result:
        return jsonify({"error": result["error"]}), 400
    return redirect(url_for("market"))


@app.route("/character-pool")
def character_pool():
    state = game_service.get_state()
    if not state:
        return redirect(url_for("index"))
    return render_template("character_pool.html", state=state, regions=REGIONS, now=datetime.now())


@app.route("/character-pool/generate", methods=["POST"])
def generate_character():
    region_id = request.form.get("region_id") or None
    char = game_service.generate_character(region_id)
    state = game_service.get_state()
    if state:
        state.characters.append(char)
    return redirect(url_for("character_pool"))


SECTION_TITLES = {
    "finances": "Финансы и займы",
    "regions": "Глобальные регионы",
    "buildings": "Здания",
    "slave_market": "Рынок пленных",
    "supply_contracts": "Поставки рабов",
    "auction_house": "Аукционный дом",
    "caravans": "Торговые караваны",
    "security_service": "Служба безопасности",
    "hospital": "Больница",
    "school": "Школа обучения",
    "building_materials_store": "Гипермаркет",
    "bdsm_shop": "БДСМ-магазин",
    "warehouse": "Склад",
    "boiler_room": "Котельная (автоматическая)",
    "plastering_robot": "Робот-штукатур (гусеничный)",
    "construction_robot": "Робот-строитель (гусеничный)",
}


@app.route("/section/<section_id>")
def section(section_id):
    state = game_service.get_state()
    if not state:
        return redirect(url_for("index"))
    from app.services.sections import build_section
    tab = request.args.get("tab", "materials")
    view = build_section(section_id, state, tab)
    return render_template("section.html", state=state, view=view, section_id=section_id, tab=tab)


@app.route("/materials/buy/<material_id>", methods=["POST"])
def buy_materials(material_id):
    """Store purchase: goods go to the warehouse and unlock construction."""
    if not game_service.get_state():
        return redirect(url_for("index"))
    qty = request.args.get("qty", type=int) or request.form.get("qty", type=int) or 1
    result = game_service.buy_materials(material_id, max(1, qty))
    if "error" in result:
        return result["error"], 400
    return redirect(url_for("section", section_id="building_materials_store"))


@app.route("/build/<building_id>", methods=["POST"])
def start_building(building_id):
    """Construction is gated by the warehouse stock."""
    if not game_service.get_state():
        return redirect(url_for("index"))
    result = game_service.start_building(building_id)
    if "error" in result:
        return result["error"], 400
    return redirect(url_for("section", section_id="warehouse"))


@app.route("/saves")
def saves_page():
    saves = game_service.list_saves()
    return render_template("saves.html", saves=saves)


@app.route("/saves/delete/<int:slot>", methods=["POST"])
def delete_save(slot):
    game_service.delete_game(slot)
    return redirect(url_for("saves_page"))


@app.route("/api/state")
def api_state():
    state = game_service.get_state()
    if not state:
        return jsonify({"error": "No active game"})
    return jsonify(state.model_dump())


@app.route("/api/market-price")
def api_market_price():
    base_price = request.args.get("base_price", type=float)
    region_id = request.args.get("region_id")
    if base_price is None or not region_id:
        return jsonify({"error": "Missing parameters"}), 400
    price = game_service.calculate_market_price(base_price, region_id)
    return jsonify({"price": price})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=1443, debug=True)