"""Categorized Unicode emoji catalog and keyword search for AirType."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EmojiEntry:
    """Represents a single Unicode emoji with readable name and search keywords."""

    char: str
    name: str
    category: str
    keywords: tuple[str, ...]


CATEGORY_ORDER: tuple[tuple[str, str, str], ...] = (
    ("recent", "🕒", "Recently Used"),
    ("frequent", "⭐", "Frequently Used"),
    ("smileys", "😊", "Smileys & Emotions"),
    ("people", "👋", "People & Gestures"),
    ("animals", "🌿", "Animals & Nature"),
    ("food", "☕", "Food & Drinks"),
    ("travel", "✈️", "Travel & Places"),
    ("activities", "🎯", "Activities"),
    ("objects", "💡", "Objects"),
    ("symbols", "✨", "Symbols"),
    ("hearts", "❤️", "Hearts & Celebrations"),
)


EMOJI_CATALOG: tuple[EmojiEntry, ...] = (
    # Smileys & Emotions
    EmojiEntry("😀", "Grinning Face", "smileys", ("happy", "smile", "grin", "joy")),
    EmojiEntry("😃", "Grinning Face with Big Eyes", "smileys", ("happy", "smile", "cheerful")),
    EmojiEntry("😄", "Grinning Face with Smiling Eyes", "smileys", ("happy", "laugh", "smile")),
    EmojiEntry("😁", "Beaming Face", "smileys", ("grin", "smile", "proud")),
    EmojiEntry("😊", "Smiling Face with Smiling Eyes", "smileys", ("warm", "blush", "happy")),
    EmojiEntry("🙂", "Slightly Smiling Face", "smileys", ("calm", "mild", "polite")),
    EmojiEntry("😉", "Winking Face", "smileys", ("wink", "playful", "hint")),
    EmojiEntry("😌", "Relieved Face", "smileys", ("calm", "peace", "relieved")),
    EmojiEntry("😍", "Smiling Face with Heart-Eyes", "smileys", ("love", "adore", "heart")),
    EmojiEntry("🥰", "Smiling Face with Hearts", "smileys", ("love", "affection", "warm")),
    EmojiEntry("🤩", "Star-Struck", "smileys", ("wow", "excited", "star")),
    EmojiEntry("😎", "Smiling Face with Sunglasses", "smileys", ("cool", "confident", "sunglasses")),
    EmojiEntry("🤓", "Nerd Face", "smileys", ("glasses", "smart", "study")),
    EmojiEntry("🤔", "Thinking Face", "smileys", ("think", "hmm", "ponder", "idea")),
    EmojiEntry("🤨", "Face with Raised Eyebrow", "smileys", ("skeptical", "curious")),
    EmojiEntry("😐", "Neutral Face", "smileys", ("neutral", "blank", "meh")),
    EmojiEntry("😑", "Expressionless Face", "smileys", ("blank", "flat")),
    EmojiEntry("😴", "Sleeping Face", "smileys", ("sleep", "tired", "zzz")),
    EmojiEntry("😮", "Face with Open Mouth", "smileys", ("surprise", "wow", "amazed")),
    EmojiEntry("😢", "Crying Face", "smileys", ("sad", "tear", "cry")),
    EmojiEntry("😭", "Loudly Crying Face", "smileys", ("sad", "sob", "tears")),
    EmojiEntry("😅", "Grinning Face with Sweat", "smileys", ("nervous", "phew", "relief")),
    EmojiEntry("😂", "Face with Tears of Joy", "smileys", ("laugh", "funny", "lol")),
    EmojiEntry("🥳", "Partying Face", "smileys", ("party", "celebrate", "fun")),

    # People & Gestures
    EmojiEntry("👋", "Waving Hand", "people", ("wave", "hello", "hi", "bye")),
    EmojiEntry("🤚", "Raised Back of Hand", "people", ("hand", "stop")),
    EmojiEntry("✋", "Raised Hand", "people", ("hand", "high five", "stop")),
    EmojiEntry("👌", "OK Hand", "people", ("ok", "perfect", "pinch")),
    EmojiEntry("🤏", "Pinching Hand", "people", ("pinch", "small", "gesture")),
    EmojiEntry("✌️", "Victory Hand", "people", ("peace", "victory", "two")),
    EmojiEntry("🤞", "Crossed Fingers", "people", ("luck", "hope", "wish")),
    EmojiEntry("👍", "Thumbs Up", "people", ("like", "approve", "good", "yes")),
    EmojiEntry("👎", "Thumbs Down", "people", ("dislike", "no", "bad")),
    EmojiEntry("👏", "Clapping Hands", "people", ("clap", "applause", "bravo")),
    EmojiEntry("🙌", "Raising Hands", "people", ("celebrate", "hooray", "praise")),
    EmojiEntry("🙏", "Folded Hands", "people", ("please", "thanks", "grateful")),
    EmojiEntry("🤝", "Handshake", "people", ("deal", "agree", "meeting")),
    EmojiEntry("✍️", "Writing Hand", "people", ("write", "note", "pen")),
    EmojiEntry("☝️", "Index Pointing Up", "people", ("point", "one", "index")),
    EmojiEntry("👆", "Backhand Index Pointing Up", "people", ("up", "point", "finger")),
    EmojiEntry("💪", "Flexed Biceps", "people", ("strong", "power", "fitness")),
    EmojiEntry("🧠", "Brain", "people", ("mind", "think", "smart")),

    # Animals & Nature
    EmojiEntry("🐶", "Dog Face", "animals", ("dog", "puppy", "pet")),
    EmojiEntry("🐱", "Cat Face", "animals", ("cat", "kitty", "pet")),
    EmojiEntry("🦊", "Fox", "animals", ("fox", "clever", "wildlife")),
    EmojiEntry("🐼", "Panda", "animals", ("panda", "bear", "cute")),
    EmojiEntry("🦁", "Lion", "animals", ("lion", "king", "cat")),
    EmojiEntry("🦋", "Butterfly", "animals", ("butterfly", "nature", "insect")),
    EmojiEntry("🐝", "Honeybee", "animals", ("bee", "honey", "nature")),
    EmojiEntry("🐢", "Turtle", "animals", ("turtle", "slow", "nature")),
    EmojiEntry("🦉", "Owl", "animals", ("owl", "bird", "wisdom")),
    EmojiEntry("🌿", "Herb", "animals", ("leaf", "plant", "green", "nature")),
    EmojiEntry("🌱", "Seedling", "animals", ("sprout", "grow", "plant")),
    EmojiEntry("🌳", "Deciduous Tree", "animals", ("tree", "forest", "nature")),
    EmojiEntry("🌸", "Cherry Blossom", "animals", ("flower", "spring", "pink")),
    EmojiEntry("🌻", "Sunflower", "animals", ("flower", "sun", "yellow")),
    EmojiEntry("☀️", "Sun", "animals", ("sun", "bright", "weather")),
    EmojiEntry("🌙", "Crescent Moon", "animals", ("moon", "night", "dark")),
    EmojiEntry("🌈", "Rainbow", "animals", ("rainbow", "color", "sky")),
    EmojiEntry("🔥", "Fire", "animals", ("fire", "hot", "flame")),

    # Food & Drinks
    EmojiEntry("☕", "Hot Beverage", "food", ("coffee", "tea", "cafe", "warm")),
    EmojiEntry("🍵", "Teacup Without Handle", "food", ("tea", "green tea", "matcha")),
    EmojiEntry("🥤", "Cup with Straw", "food", ("drink", "soda", "juice")),
    EmojiEntry("🍎", "Red Apple", "food", ("apple", "fruit", "healthy")),
    EmojiEntry("🍊", "Tangerine", "food", ("orange", "citrus", "fruit")),
    EmojiEntry("🍋", "Lemon", "food", ("lemon", "citrus", "sour")),
    EmojiEntry("🍓", "Strawberry", "food", ("berry", "fruit", "sweet")),
    EmojiEntry("🥑", "Avocado", "food", ("avocado", "green", "healthy")),
    EmojiEntry("🍞", "Bread", "food", ("bread", "loaf", "toast")),
    EmojiEntry("🥐", "Croissant", "food", ("bakery", "pastry", "breakfast")),
    EmojiEntry("🍕", "Pizza", "food", ("pizza", "slice", "dinner")),
    EmojiEntry("🍔", "Hamburger", "food", ("burger", "lunch", "food")),
    EmojiEntry("🌮", "Taco", "food", ("taco", "mexican", "lunch")),
    EmojiEntry("🍜", "Steaming Bowl", "food", ("noodles", "ramen", "soup")),
    EmojiEntry("🍰", "Shortcake", "food", ("cake", "dessert", "sweet")),
    EmojiEntry("🍪", "Cookie", "food", ("cookie", "snack", "sweet")),
    EmojiEntry("🍫", "Chocolate Bar", "food", ("chocolate", "candy", "sweet")),
    EmojiEntry("🍿", "Popcorn", "food", ("popcorn", "movie", "snack")),

    # Travel & Places
    EmojiEntry("✈️", "Airplane", "travel", ("flight", "plane", "travel", "trip")),
    EmojiEntry("🚀", "Rocket", "travel", ("rocket", "launch", "space", "fast")),
    EmojiEntry("🚗", "Automobile", "travel", ("car", "drive", "road")),
    EmojiEntry("🚆", "Train", "travel", ("train", "rail", "commute")),
    EmojiEntry("🚲", "Bicycle", "travel", ("bike", "cycle", "ride")),
    EmojiEntry("⛵", "Sailboat", "travel", ("boat", "sea", "sail")),
    EmojiEntry("🏠", "House", "travel", ("home", "house", "building")),
    EmojiEntry("🏢", "Office Building", "travel", ("office", "work", "city")),
    EmojiEntry("🏔️", "Snow-Capped Mountain", "travel", ("mountain", "hike", "nature")),
    EmojiEntry("🏖️", "Beach with Umbrella", "travel", ("beach", "vacation", "sea")),
    EmojiEntry("🌆", "Cityscape at Dusk", "travel", ("city", "sunset", "skyline")),
    EmojiEntry("🗺️", "World Map", "travel", ("map", "explore", "geography")),
    EmojiEntry("🧭", "Compass", "travel", ("compass", "navigate", "direction")),
    EmojiEntry("🌍", "Globe Showing Europe-Africa", "travel", ("earth", "world", "global")),

    # Activities
    EmojiEntry("🎯", "Bullseye", "activities", ("target", "goal", "focus")),
    EmojiEntry("🎨", "Artist Palette", "activities", ("art", "design", "paint")),
    EmojiEntry("🎵", "Musical Note", "activities", ("music", "song", "audio")),
    EmojiEntry("🎧", "Headphone", "activities", ("music", "listen", "focus")),
    EmojiEntry("🎮", "Video Game", "activities", ("game", "controller", "play")),
    EmojiEntry("⚽", "Soccer Ball", "activities", ("soccer", "football", "sport")),
    EmojiEntry("🏀", "Basketball", "activities", ("basketball", "sport", "ball")),
    EmojiEntry("🎾", "Tennis", "activities", ("tennis", "sport", "ball")),
    EmojiEntry("🏆", "Trophy", "activities", ("win", "award", "prize")),
    EmojiEntry("🥇", "1st Place Medal", "activities", ("first", "gold", "winner")),
    EmojiEntry("🎬", "Clapper Board", "activities", ("movie", "film", "video")),
    EmojiEntry("📷", "Camera", "activities", ("photo", "camera", "picture")),
    EmojiEntry("🧩", "Puzzle Piece", "activities", ("puzzle", "logic", "solve")),
    EmojiEntry("🏃", "Person Running", "activities", ("run", "exercise", "fast")),

    # Objects
    EmojiEntry("💡", "Light Bulb", "objects", ("idea", "bulb", "bright", "tip")),
    EmojiEntry("📝", "Memo", "objects", ("note", "write", "document", "notepad")),
    EmojiEntry("📄", "Page Facing Up", "objects", ("document", "file", "page")),
    EmojiEntry("📁", "File Folder", "objects", ("folder", "directory", "files")),
    EmojiEntry("📌", "Pushpin", "objects", ("pin", "mark", "note")),
    EmojiEntry("📎", "Paperclip", "objects", ("attach", "clip", "office")),
    EmojiEntry("✏️", "Pencil", "objects", ("edit", "write", "draw")),
    EmojiEntry("✒️", "Black Nib", "objects", ("pen", "write", "ink")),
    EmojiEntry("💻", "Laptop", "objects", ("computer", "laptop", "code", "work")),
    EmojiEntry("⌨️", "Keyboard", "objects", ("keyboard", "type", "input")),
    EmojiEntry("📱", "Mobile Phone", "objects", ("phone", "mobile", "device")),
    EmojiEntry("⏰", "Alarm Clock", "objects", ("time", "clock", "reminder")),
    EmojiEntry("📅", "Calendar", "objects", ("date", "schedule", "plan")),
    EmojiEntry("🔒", "Locked", "objects", ("lock", "security", "private")),
    EmojiEntry("🔑", "Key", "objects", ("key", "access", "unlock")),
    EmojiEntry("🔍", "Magnifying Glass", "objects", ("search", "find", "zoom")),
    EmojiEntry("⚙️", "Gear", "objects", ("settings", "config", "gear")),
    EmojiEntry("📚", "Books", "objects", ("book", "read", "study")),

    # Symbols
    EmojiEntry("✨", "Sparkles", "symbols", ("sparkle", "magic", "clean", "new")),
    EmojiEntry("⭐", "Star", "symbols", ("star", "favorite", "rate")),
    EmojiEntry("✅", "Check Mark Button", "symbols", ("done", "check", "yes", "complete")),
    EmojiEntry("❌", "Cross Mark", "symbols", ("no", "close", "error", "cancel")),
    EmojiEntry("⚠️", "Warning", "symbols", ("alert", "caution", "warning")),
    EmojiEntry("ℹ️", "Information", "symbols", ("info", "help", "details")),
    EmojiEntry("❓", "Red Question Mark", "symbols", ("question", "help", "ask")),
    EmojiEntry("❗", "Red Exclamation Mark", "symbols", ("important", "alert")),
    EmojiEntry("➕", "Plus", "symbols", ("add", "plus", "new")),
    EmojiEntry("➖", "Minus", "symbols", ("minus", "subtract", "remove")),
    EmojiEntry("➡️", "Right Arrow", "symbols", ("arrow", "right", "next")),
    EmojiEntry("⬅️", "Left Arrow", "symbols", ("arrow", "left", "back")),
    EmojiEntry("🔄", "Counterclockwise Arrows", "symbols", ("refresh", "sync", "reload")),
    EmojiEntry("🔔", "Bell", "symbols", ("notify", "bell", "alert")),
    EmojiEntry("💬", "Speech Balloon", "symbols", ("chat", "comment", "message")),
    EmojiEntry("⚡", "High Voltage", "symbols", ("fast", "lightning", "energy")),
    EmojiEntry("♾️", "Infinity", "symbols", ("infinity", "loop", "forever")),
    EmojiEntry("©️", "Copyright", "symbols", ("copyright", "legal")),

    # Hearts & Celebrations
    EmojiEntry("❤️", "Red Heart", "hearts", ("heart", "love", "red")),
    EmojiEntry("🧡", "Orange Heart", "hearts", ("heart", "orange", "warm")),
    EmojiEntry("💛", "Yellow Heart", "hearts", ("heart", "yellow", "friend")),
    EmojiEntry("💚", "Green Heart", "hearts", ("heart", "green", "nature")),
    EmojiEntry("💙", "Blue Heart", "hearts", ("heart", "blue", "trust")),
    EmojiEntry("💜", "Purple Heart", "hearts", ("heart", "purple")),
    EmojiEntry("🤍", "White Heart", "hearts", ("heart", "white", "pure")),
    EmojiEntry("💖", "Sparkling Heart", "hearts", ("heart", "sparkle", "love")),
    EmojiEntry("💝", "Heart with Ribbon", "hearts", ("gift", "heart", "love")),
    EmojiEntry("🎉", "Party Popper", "hearts", ("celebrate", "party", "congrats")),
    EmojiEntry("🎊", "Confetti Ball", "hearts", ("celebrate", "confetti", "party")),
    EmojiEntry("🎈", "Balloon", "hearts", ("balloon", "birthday", "party")),
    EmojiEntry("🎁", "Wrapped Gift", "hearts", ("gift", "present", "birthday")),
    EmojiEntry("🎂", "Birthday Cake", "hearts", ("birthday", "cake", "celebrate")),
    EmojiEntry("🥂", "Clinking Glasses", "hearts", ("toast", "cheers", "celebrate")),
    EmojiEntry("🎆", "Fireworks", "hearts", ("fireworks", "new year", "celebrate")),
    EmojiEntry("🌟", "Glowing Star", "hearts", ("star", "shine", "celebrate")),
    EmojiEntry("💐", "Bouquet", "hearts", ("flowers", "congrats", "gift")),
)


EMOJI_BY_CHAR: dict[str, EmojiEntry] = {entry.char: entry for entry in EMOJI_CATALOG}


def search_emojis(query: str) -> list[EmojiEntry]:
    """Return emojis matching name, category, or keywords."""
    q = query.strip().lower()
    if not q:
        return list(EMOJI_CATALOG)
    return [
        entry
        for entry in EMOJI_CATALOG
        if q in entry.name.lower()
        or q in entry.category.lower()
        or any(q in kw for kw in entry.keywords)
    ]


def emojis_for_category(
    category: str,
    recent: list[str] | None = None,
    usage: dict[str, int] | None = None,
) -> list[EmojiEntry]:
    """Return entries for a given category ID, including dynamic recent/frequent views."""
    if category == "recent":
        result: list[EmojiEntry] = []
        for ch in recent or []:
            entry = EMOJI_BY_CHAR.get(ch)
            if entry is not None:
                result.append(entry)
        return result

    if category == "frequent":
        counts = usage or {}
        ranked = sorted(
            ((ch, count) for ch, count in counts.items() if count > 0 and ch in EMOJI_BY_CHAR),
            key=lambda item: (-item[1], item[0]),
        )
        return [EMOJI_BY_CHAR[ch] for ch, _ in ranked[:24]]

    return [entry for entry in EMOJI_CATALOG if entry.category == category]
