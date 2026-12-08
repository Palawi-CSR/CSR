"""The donated goods written in gate register remarks ("Rice - 10 kg, Sugar - 5 kg"), split into
items with a standard name, category, quantity and unit."""

import re
from datetime import datetime

from pymongo.asynchronous.database import AsyncDatabase

from app.db import collections

# Visit reasons whose remark lists goods brought in.
GOODS_REMARKS = {"Donation", "Food Meal Donation"}
# A remark on any other visit that names a quantity, e.g. "Only visit, Donation mango-45kg".
QUANTITY = re.compile(r"\d+(?:\.\d+)?\s*(?:kg|kilo|nos?|bags?|units?|ltr|litres?|liters?|l)\b", re.I)

# Standard item name -> words that mean it (English, Marathi in Latin letters, common misspellings).
ITEMS: dict[str, tuple[str, ...]] = {
    "Wheat": ("wheat", "gahu", "gehu", "kahu", "ghagu"),
    "Rice": ("rice", "tandul", "tandool"),
    "Jowar": ("jowar", "jwari", "jvari"),
    "Bajra": ("bajra", "bajari", "bajri"),
    "Flour (atta)": ("flour", "atta", "pith"),
    "Rava": ("rava", "semolina"),
    "Poha": ("poha", "pohe", "flattened rice"),
    "Sabudana": ("sabudana", "sago"),
    "Dal": ("dal", "daal", "turdal", "tur dal"),
    "Pulses": ("matki", "mataki", "moth beans", "chickpeas", "harbhara", "chana", "masur", "masoor", "moog", "moong", "peas", "vatane", "soya", "sopyabean"),
    "Sugar": ("sugar", "suagar", "sakhar", "sakhr"),
    "Jaggery": ("jaggery", "gul"),
    "Cooking oil": ("oil", "tel"),
    "Salt": ("salt", "mith"),
    "Tea & drinks": ("tea powder", "chaha", "rasna", "coffee"),
    "Dry fruits": ("almond", "badam", "cashew", "kaju", "kharik", "dry dates", "gunda", "dry coconut", "khobra"),
    "Spices": ("masala", "jira", "cumin", "mohari", "mustard", "ajwain", "ova", "coriander seeds", "chilli", "chili powder", "tamarind", "chinch", "haldi", "halad", "turmeric", "color"),
    "Groceries (kirana)": ("kirana", "grocer", "grossary", "dhanya", "dhany", "food grain", "grain", "food", "vastu"),
    "Peanuts": ("peanut", "shengadane", "shengdane", "groundnut"),
    "Roasted gram": ("futane", "roasted gram"),
    "Biscuits": ("biscuit", "biskit", "biskuit", "parle", "mari"),
    "Farsan & snacks": ("farsan", "chivda", "chiwada", "khau", "chirmure", "puffed rice", "wafers", "chili mili", "popcorn", "papad", "chakli"),
    "Sweets": ("ladoo", "laddu", "ladu", "chikki", "chakki", "jalebi", "jilebi", "chocolate", "chocklet", "choclet", "soan papdi", "soanpapadi", "tilvadi", "til", "sweet", "pedha", "barfi", "shevai", "vermicelli"),
    "Banana": ("banana", "keli", "kel"),
    "Mango": ("mango", "aamba", "aambe", "amba"),
    "Chikoo": ("chikoo", "chikku", "chikk", "sapota"),
    "Apple": ("apple", "safarchand"),
    "Orange": ("orange", "santri", "santra", "mosambi"),
    "Guava": ("guava", "peru"),
    "Watermelon & melons": ("watermelon", "muskmelon", "kalingad", "tarbuj"),
    "Other fruit": ("fruit", "fhal", "phal", "pomegranate", "dalimb", "custard apple", "ramphal", "jujube", "bor", "lemon", "grapes"),
    "Vegetables": ("vegetable", "bhaji", "potato", "batata", "onion", "kanda", "tomato", "beetroot", "carrot", "ginger", "coriander", "kothimbir", "methi", "fenugreek", "shepu", "dill"),
    "Milk & dairy": ("milk", "dudh", "curd", "dahi", "ghee", "paneer"),
    "Old clothes": ("old cloth", "old clothes", "old colth", "june kapde", "june kapade", "juni kapde"),
    "New clothes": ("new cloth", "new dress", "sadi", "sadya", "saree", "blauj", "blouse", "underpant", "dress", "frock", "kapde", "kapade", "cloth", "colth", "clorth", "madhekapde", "peri koti", "shirt", "pant ", "pants", "maplar", "muffler", "shal ", "shawl", "towel"),
    "Footwear": ("slipper", "chappal", "shoe", "sandal"),
    "Bedsheets & blankets": ("bedsheet", "chadar", "blanket", "ghongadi", "satranji", "sataranji", "mattress", "gadi", "gadagi"),
    "Toys & games": ("toy", "khelni", "game", "cycle", "bicycle"),
    "Books & stationery": ("book", "vahi", "vahya", "pen ", "pens", "pencil", "compass", "color box", "colour", "school bag", "stationery", "stationary", "school", "shaley", "sahitya", "educational", "marker", "katri", "scissor", "calender", "calendar"),
    "Toiletries & hygiene": ("soap", "sabun", "shampoo", "toothpaste", "colgate", "brush", "sanitary", "pad", "diaper", "dyper", "nirma", "detergent", "washing powder", "phenyl", "cream", "powder", "freshener"),
    "Kitchen & household": ("plate", "wati", "vati", "glass", "cup", "thermos", "utensil", "bhandi", "tin", "tiffin", "cupboard", "kapat", "fan", "cradle", "jhula", "ghasarkundi", "bucket", "rack", "bande box", "bag ", "bags", "jhadu", "broom", "supali"),
    "Electronics": ("pc", "computer", "laptop", "tv", "printer", "purifier"),
    "Pooja items": ("agarbatti", "incense", "dhoop", "camphor", "kapur", "pujeche", "pooja", "puja"),
    "Plants & seeds": ("seed", "rose", "parijatak", "plant", "rop"),
    "Medical": ("medicine", "medical", "tablet", "urine bag", "hot water bag", "kamarech patta", "gloves", "goli"),
    "Meal": ("meal", "jevan", "bhojan", "annadan", "sahabhojan", "sabhojan", "sahabhoja"),
    "Cash": ("cash", "denagi", "dengi", "rokh"),
}

CATEGORIES: dict[str, tuple[str, ...]] = {
    "Grains & flour": ("Wheat", "Rice", "Jowar", "Bajra", "Flour (atta)", "Rava", "Poha", "Sabudana", "Groceries (kirana)"),
    "Pulses & dal": ("Dal", "Pulses", "Roasted gram"),
    "Kitchen staples": ("Sugar", "Jaggery", "Cooking oil", "Salt", "Tea & drinks", "Spices", "Peanuts", "Dry fruits", "Milk & dairy"),
    "Fruits & vegetables": ("Banana", "Mango", "Chikoo", "Apple", "Orange", "Guava", "Watermelon & melons", "Other fruit", "Vegetables"),
    "Snacks & sweets": ("Biscuits", "Farsan & snacks", "Sweets"),
    "Meals": ("Meal",),
    "Clothes & bedding": ("Old clothes", "New clothes", "Footwear", "Bedsheets & blankets"),
    "Education & toys": ("Books & stationery", "Toys & games", "Electronics"),
    "Hygiene & medical": ("Toiletries & hygiene", "Medical"),
    "Household": ("Kitchen & household", "Pooja items", "Plants & seeds"),
    "Cash (not goods)": ("Cash",),
    "Not specified": ("Not specified",),
}
CATEGORY_OF = {item: cat for cat, items in CATEGORIES.items() for item in items}

UNITS = {
    "kg": "kg", "kgs": "kg", "kilo": "kg", "kilos": "kg",
    "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
    "l": "litre", "ltr": "litre", "ltrs": "litre", "litre": "litre", "litres": "litre", "liter": "litre", "liters": "litre",
    "no": "nos", "nos": "nos", "unit": "nos", "units": "nos", "pcs": "nos", "pc": "nos", "piece": "nos", "pieces": "nos",
    "bag": "bag", "bags": "bag", "sack": "bag", "sacks": "bag", "pota": "bag",
    "box": "box", "boxes": "box", "packet": "packet", "packets": "packet", "pack": "packet", "packs": "packet",
    "dozen": "dozen", "bunch": "bunch", "bunches": "bunch", "set": "set", "sets": "set", "pair": "pair", "pairs": "pair",
    "tin": "tin", "tins": "tin", "jar": "jar", "bottle": "bottle", "bottles": "bottle",
}
# "Rice - 10 kg", "mango-45kg", "Fan-1", "Old Cloths - 5 Bag", "Bananas - 21.7 kg."
ITEM_QTY = re.compile(r"^(?P<item>.*?[A-Za-zऀ-ॿ)].*?)\s*[-–:=]\s*(?P<qty>\d+(?:\.\d+)?)\s*(?P<unit>[A-Za-z]+)?\.?\s*(?P<rest>.*)$")
# "1 sack", "5 bags old clothes"
ORDINALS = {"st", "nd", "rd", "th"}
QTY_FIRST = re.compile(r"^(?P<qty>\d+(?:\.\d+)?)\s*(?P<unit>[A-Za-z]+)?\s*(?P<item>.*)$")
SPLIT = re.compile(r"\s*(?:,|;|\n|\band\b|\+)\s*", re.I)
# Pieces that are not goods: references, who came along, the visit itself.
NOT_GOODS = re.compile(r"^(ref\b|reference|.*\bcame with\b|.*\bsobat\b|visit$|first visit|test$|etc\b|.*birthday|.*nimitta|.*\bsathi$|.*bhetnyasathi|for\b)", re.I)
FILLER = re.compile(r"\b(donation|denyasathi|denaysathi|dene|dile|dili|dila|given|give|in|aale hote|aali hoti|only visit|saman)\b", re.I)


def _standard_item(text: str) -> str | None:
    low = f" {text.lower()} "
    best: tuple[int, str] | None = None
    for name, words in ITEMS.items():
        for w in words:
            if re.search(rf"(?<![a-z]){re.escape(w)}", low):
                # Prefer the longest (most specific) matching word: "old cloth" over "cloth".
                if best is None or len(w) > best[0]:
                    best = (len(w), name)
    return best[1] if best else None


def _iso(date_text: str) -> str | None:
    for fmt in ("%d-%b-%y", "%d-%b-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_text.strip(), fmt).date().isoformat()
        except (ValueError, AttributeError):
            continue
    return None


def _clean(text: str) -> str:
    text = re.sub(r"\s+", " ", FILLER.sub(" ", text)).strip(" .-,")
    return text[:1].upper() + text[1:] if text else ""


def parse_goods(remark: str) -> list[dict]:
    """Split one remark into items: [{item, written, quantity, unit}]. Pieces without a
    quantity are kept (quantity None) so gifts like "Old clothes" still show in the history."""
    goods: list[dict] = []
    for piece in SPLIT.split(remark or ""):
        piece = piece.strip(" .")
        if not piece:
            continue
        qty = unit = None
        written = piece
        m = ITEM_QTY.match(piece)
        if m and m.group("item").strip():
            written, qty = m.group("item"), float(m.group("qty"))
            unit = UNITS.get((m.group("unit") or "").lower())
            if m.group("rest"):
                written = f"{written} {m.group('rest')}"
        elif (m := QTY_FIRST.match(piece)) and m.group("item").strip():
            unit_word = (m.group("unit") or "").lower()
            unit = UNITS.get(unit_word)
            # A date, not a quantity: "19th Sep ...", "15/03/2026 Sahabhojan".
            if unit_word in ORDINALS or (not unit_word and not m.group("item")[:1].isalpha()):
                unit = None
            else:
                qty = float(m.group("qty"))
                written = m.group("item") if unit or not unit_word else f"{m.group('unit')} {m.group('item')}"
        elif (m := QTY_FIRST.match(piece)) and m.group("unit"):
            # Only a quantity ("1 sack"): attach it to the previous item when that had none.
            if goods and goods[-1]["quantity"] is None:
                goods[-1]["quantity"] = float(m.group("qty"))
                goods[-1]["unit"] = UNITS.get(m.group("unit").lower())
            continue
        written = _clean(written)
        standard = _standard_item(written)
        if not standard and (not written or NOT_GOODS.match(written)):
            continue
        goods.append({"item": standard or written or "Other", "written": written, "quantity": qty, "unit": unit})
    return goods


async def goods_by_entry(db: AsyncDatabase, entries: list[dict] | None = None) -> dict[str, dict]:
    """The goods of every gate entry that brought some: {entry id: {goods, goodsGroup, goodsGroupSize}}.

    Group visitors often all carry the same remark ("Donation mango-45kg" on six entries), but the
    goods came in once. Entries with the same remark on the same day share a goodsGroup (the id of
    the first of them), so totals can count each group once."""
    if entries is None:
        entries = await db[collections.GATE_REGISTER].find(
            {"extraRemark": {"$nin": [None, ""]}},
            {"_id": 0, "id": 1, "srNo": 1, "date": 1, "remarks": 1, "extraRemark": 1},
        ).to_list(None)
    entries = [e for e in entries if e.get("extraRemark")]
    groups: dict[tuple[str, str], list[dict]] = {}
    for e in entries:
        remark = e.get("extraRemark") or ""
        if e.get("remarks") not in GOODS_REMARKS and not QUANTITY.search(remark):
            continue
        key = (e.get("date") or "", re.sub(r"\W+", " ", remark.lower()).strip())
        groups.setdefault(key, []).append(e)
    out: dict[str, dict] = {}
    for group in groups.values():
        first = min(group, key=lambda x: x.get("srNo") or 0)
        parsed = parse_goods(first.get("extraRemark") or "") or [{"item": "Not specified", "written": "", "quantity": None, "unit": None}]
        goods = [{**g, "category": CATEGORY_OF.get(g["item"], "Other")} for g in parsed]
        for e in group:
            out[e["id"]] = {"goods": goods, "goodsGroup": first["id"], "goodsGroupSize": len(group)}
    return out


def goods_catalog(goods: dict[str, dict]) -> dict[str, list[str]]:
    """Categories and the items in them that occur in the register, for the filter lists."""
    catalog: dict[str, set[str]] = {}
    for g in goods.values():
        for item in g["goods"]:
            catalog.setdefault(item["category"], set()).add(item["item"])
    return {cat: sorted(items) for cat, items in sorted(catalog.items())}


def iso_date(date_text: str) -> str | None:
    """The gate register's date ("05-Mar-26") as "2026-03-05"."""
    return _iso(date_text)
