import asyncio
import logging
import os
import sqlite3
from pathlib import Path
from urllib.parse import quote_plus

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
TOKEN = os.getenv("BOT_TOKEN", "").strip()
DB_PATH = BASE_DIR / "progress.sqlite3"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("yoshkar_bot")

# Detective story: each stop reveals one clue in the mystery of the city's six symbols.
STOPS = [
    {
        "name": {"en": "The Ferris wheel", "fr": "La grande roue"},
        "map": "Колесо обозрения Центральный парк Йошкар-Ола",
        "kind": "photo",
        "chapter": {
            "en": "🕵️ <b>CASE FILE 01 — THE FIRST CLUE</b>\n\nA mysterious postcard has appeared in your case file. It shows six symbols of Yoshkar-Ola, but the final message is missing. Your investigation begins at the Ferris wheel: look around, take in the view, and collect your first field photograph.",
            "fr": "🕵️ <b>DOSSIER 01 — LE PREMIER INDICE</b>\n\nUne carte postale mystérieuse est apparue dans votre dossier. Elle montre six symboles de Yoshkar-Ola, mais le message final a disparu. Votre enquête commence près de la grande roue : observez les environs et prenez votre première photo."
        },
        "task": {
            "en": "📸 <b>Field task</b>\nTake a photo of the Ferris wheel, or include it in the background. Your first clue is recorded when you send the photo.",
            "fr": "📸 <b>Mission photo</b>\nPhotographiez la grande roue, ou faites-la apparaître en arrière-plan. Votre premier indice sera enregistré lorsque vous enverrez la photo."
        },
        "success": {"en": "Clue collected! The postcard's first symbol is now clear.", "fr": "Indice recueilli ! Le premier symbole de la carte postale est maintenant identifié."}
    },
    {
        "name": {"en": "Chavain National Library", "fr": "Bibliothèque nationale Chavaïn"},
        "map": "Национальная библиотека имени Чавайна Йошкар-Ола",
        "kind": "quiz",
        "chapter": {
            "en": "📚 <b>CASE FILE 02 — THE VOICE OF WORDS</b>\n\nThe next clue points to the National Library. The postcard mentions a person whose words helped shape Mari literature. Find out who the library commemorates.",
            "fr": "📚 <b>DOSSIER 02 — LA VOIX DES MOTS</b>\n\nLe prochain indice vous mène à la Bibliothèque nationale. La carte postale évoque une personne dont les écrits ont marqué la littérature mari. Découvrez qui la bibliothèque honore."
        },
        "question": {"en": "Who was Sergey Chavain?", "fr": "Qui était Sergueï Chavaïn ?"},
        "options": {
            "en": [("A poet and writer", "A"), ("An architect", "B"), ("An explorer", "C")],
            "fr": [("Un poète et écrivain", "A"), ("Un architecte", "B"), ("Un explorateur", "C")]
        },
        "answer": "A",
        "hint": {
            "en": "Look at the name of the place: libraries are closely connected with books, language and literature.",
            "fr": "Pensez au lieu où vous vous trouvez : les bibliothèques sont liées aux livres, à la langue et à la littérature."
        },
        "success": {"en": "Correct! The second clue is linked to Mari literature.", "fr": "Exactement ! Le deuxième indice est lié à la littérature mari."},
        "retry": {"en": "Not quite. Re-read the clue and try again.", "fr": "Pas tout à fait. Relisez l'indice et réessayez."}
    },
    {
        "name": {"en": "Erik Sapaev Opera and Ballet Theatre", "fr": "Théâtre d'opéra et de ballet Erik Sapaev"},
        "map": "Театр оперы и балета Эрика Сапаева Йошкар-Ола",
        "kind": "photo",
        "chapter": {
            "en": "🎭 <b>CASE FILE 03 — A CLUE IN THE ARTS</b>\n\nThe postcard now contains a musical note. This theatre is named after Mari composer Erik Sapaev. Nearby, look for the small Businka kitten sculpture in ballet shoes, if it is accessible. The theatre itself is also a perfect subject for your report.",
            "fr": "🎭 <b>DOSSIER 03 — UN INDICE ARTISTIQUE</b>\n\nLa carte postale révèle maintenant une note de musique. Ce théâtre porte le nom du compositeur mari Erik Sapaev. À proximité, cherchez la petite sculpture de la chatte Bousinka en chaussons de danse, si elle est accessible. Le théâtre lui-même est aussi un excellent sujet pour votre reportage."
        },
        "task": {
            "en": "📸 <b>Field task</b>\nIf you can find Businka, photograph the sculpture. Otherwise, send a photo of the theatre. Please stay in public areas.",
            "fr": "📸 <b>Mission photo</b>\nSi vous trouvez Bousinka, photographiez la sculpture. Sinon, envoyez une photo du théâtre. Restez dans les espaces publics."
        },
        "success": {"en": "Evidence logged! Your case file is filling up with culture and creativity.", "fr": "Preuve enregistrée ! Votre dossier se remplit de culture et de créativité."}
    },
    {
        "name": {"en": "Yoshkin Cat", "fr": "Le Chat de Yoshka"},
        "map": "Йошкин кот Йошкар-Ола",
        "kind": "quizphoto",
        "chapter": {
            "en": "🐈 <b>CASE FILE 04 — THE BRONZE WITNESS</b>\n\nA cheerful witness appears in the postcard: Yoshkin Cat, one of the city's best-known playful symbols. The bronze sculpture shows a cat relaxing with a newspaper. First answer the question, then take a photo nearby. Please do not climb on the sculpture.",
            "fr": "🐈 <b>DOSSIER 04 — LE TÉMOIN DE BRONZE</b>\n\nUn témoin souriant apparaît sur la carte postale : le Chat de Yoshka, l'un des symboles les plus amusants de la ville. La sculpture en bronze représente un chat installé avec un journal. Répondez d'abord à la question, puis prenez une photo à proximité. Ne grimpez pas sur la sculpture."
        },
        "question": {"en": "What is Yoshkin Cat sitting on?", "fr": "Sur quoi le Chat de Yoshka est-il assis ?"},
        "options": {
            "en": [("A bench", "A"), ("A bicycle", "B"), ("A suitcase", "C")],
            "fr": [("Un banc", "A"), ("Un vélo", "B"), ("Une valise", "C")]
        },
        "answer": "A",
        "hint": {
            "en": "Look at the sculpture's shape: it is a place where a person could sit in a park.",
            "fr": "Observez la forme de la sculpture : c'est un objet sur lequel on peut s'asseoir dans un parc."
        },
        "task": {
            "en": "📸 <b>Field task</b>\nTake a fun photo with Yoshkin Cat. Keep the sculpture accessible to everyone.",
            "fr": "📸 <b>Mission photo</b>\nPrenez une photo amusante avec le Chat de Yoshka. Laissez la sculpture accessible à tous."
        },
        "success": {"en": "The bronze witness has confirmed the next part of your investigation!", "fr": "Le témoin de bronze a confirmé la prochaine étape de votre enquête !"},
        "retry": {"en": "Look closely at the sculpture and try again.", "fr": "Observez bien la sculpture et réessayez."}
    },
    {
        "name": {"en": "Lenin Square", "fr": "Place Lénine"},
        "map": "Площадь Ленина Йошкар-Ола",
        "kind": "quiz",
        "chapter": {
            "en": "🏛️ <b>CASE FILE 05 — THE CITY'S HEART</b>\n\nThe fifth symbol leads to Lenin Square, one of the city's central public spaces. The postcard's note asks you to identify a detail from the square's history. Take a moment to notice the buildings around you.",
            "fr": "🏛️ <b>DOSSIER 05 — LE CŒUR DE LA VILLE</b>\n\nLe cinquième symbole vous conduit à la place Lénine, l'un des espaces publics centraux de la ville. La note de la carte postale vous invite à retrouver un détail de son histoire. Prenez un moment pour observer les bâtiments autour de vous."
        },
        "question": {"en": "In which year was the Lenin monument on the square installed?", "fr": "En quelle année le monument à Lénine sur cette place a-t-il été installé ?"},
        "options": {
            "en": [("1945", "A"), ("1966", "B"), ("1991", "C")],
            "fr": [("1945", "A"), ("1966", "B"), ("1991", "C")]
        },
        "answer": "B",
        "hint": {
            "en": "The date is from the Soviet period, after the Second World War and before the end of the 20th century.",
            "fr": "La date se situe à l'époque soviétique, après la Seconde Guerre mondiale et avant la fin du XXe siècle."
        },
        "success": {"en": "Good work! Only one symbol remains before the postcard can be completed.", "fr": "Bravo ! Il ne reste qu'un symbole avant de compléter la carte postale."},
        "retry": {"en": "That date does not match the clue. Try another option.", "fr": "Cette date ne correspond pas à l'indice. Essayez une autre réponse."}
    },
    {
        "name": {"en": "Shketan National Drama Theatre", "fr": "Théâtre national dramatique Shketan"},
        "map": "Марийский национальный театр драмы имени Шкетана Йошкар-Ола",
        "kind": "quizphoto",
        "chapter": {
            "en": "🎬 <b>CASE FILE 06 — THE FINAL SCENE</b>\n\nYou have reached the final location. The Shketan National Drama Theatre is closely connected with the history of Mari-language theatre. Solve the last question and photograph the building to complete your investigation.",
            "fr": "🎬 <b>DOSSIER 06 — LA SCÈNE FINALE</b>\n\nVous êtes arrivé au dernier lieu. Le Théâtre national dramatique Shketan est étroitement lié à l'histoire du théâtre en langue mari. Répondez à la dernière question et photographiez le bâtiment pour terminer votre enquête."
        },
        "question": {"en": "In which year did the history of Mari theatre begin?", "fr": "En quelle année l'histoire du théâtre mari a-t-elle commencé ?"},
        "options": {
            "en": [("1890", "A"), ("1919", "B"), ("1950", "C")],
            "fr": [("1890", "A"), ("1919", "B"), ("1950", "C")]
        },
        "answer": "B",
        "hint": {
            "en": "Think of the early 20th century, around the period when many national theatre traditions were being established.",
            "fr": "Pensez au début du XXe siècle, à une époque où de nombreuses traditions théâtrales nationales se structuraient."
        },
        "task": {
            "en": "📸 <b>Final field task</b>\nTake a photo of the theatre. You can add a short creative caption.",
            "fr": "📸 <b>Dernière mission photo</b>\nPhotographiez le théâtre. Vous pouvez ajouter une courte légende originale."
        },
        "success": {"en": "Final evidence received. The six symbols now form a complete story!", "fr": "Dernière preuve reçue. Les six symboles forment maintenant une histoire complète !"},
        "retry": {"en": "Not quite. Check the clue and give it another try.", "fr": "Pas tout à fait. Relisez l'indice et réessayez."}
    }
]

TEXT = {
    "en": {
        "welcome": "<b>🕵️ THE YOSHKAR-OLA MYSTERY</b>\n\nA postcard with six city symbols has lost its final message. Visit six places, solve the clues and rebuild the story. Choose your language to open the case file.",
        "language": "Choose your language / Choisissez votre langue :",
        "rules": "<b>📂 CASE RULES</b>\n\n• Visit 6 public city locations.\n• Solve short quizzes and complete photo tasks.\n• Each completed stop earns up to 10 points.\n• A hint helps you, but reduces that stop's score by 2 points.\n• Your progress is saved on this computer.\n\nTravel safely, use pedestrian crossings and follow local signs. Do not enter restricted areas or climb on monuments. Ask permission before photographing other people. You can pause and return with /progress.",
        "begin": "Open the case ▶️", "next": "Continue investigation ➜", "map": "📍 Open map",
        "hint": "💡 Show hint", "photo_received": "📷 Evidence received! The bot records that a photo was sent; it does not automatically verify what is shown.",
        "finish": "<b>🏆 CASE CLOSED — WELL DONE!</b>\n\nYou completed all six stops and rebuilt the postcard's story. You explored places connected with Yoshkar-Ola's culture, arts and city life.\n\n<b>Final score: {points}/60</b>\n<b>Completed stops: {done}/6</b>\n\n{award}\n\nYou can use /start to begin a new investigation.",
        "award_gold": "🌟 <b>Master Detective</b> — 54–60 points!",
        "award_silver": "🔎 <b>Skilled Investigator</b> — 42–52 points!",
        "award_bronze": "🗺️ <b>City Explorer</b> — every journey starts with curiosity!",
        "help": "Commands:\n/start — start a new game (resets progress)\n/progress — see your progress\n/language — change language\n/help — show this help\n/skip — skip the current photo task (testing only)",
        "progress": "<b>YOUR CASE FILE</b>\nCompleted: <b>{done}/6</b>\nCurrent location: <b>{current}</b>\nPoints: <b>{points}/60</b>\nHints used: <b>{hints}</b>",
        "need_photo": "Send a photo to complete this field task. During testing, use /skip if needed.",
        "skip": "Skip photo (test)", "skipped": "Photo task skipped for this test run.",
        "bad": "Use the buttons shown for the current task, or send the requested photo.",
        "intro_footer": "\n\n📍 Open the map to find the location. When you are there, complete the task to collect the clue.",
        "choose_first": "Please choose a language first with /start.",
        "hint_used": "You have already used the hint for this stop.",
        "hint_alert": "Hint shown. This stop will be worth 8 instead of 10 points.",
        "not_active": "This button is no longer active.",
        "language_changed": "Language changed. Your current progress has been kept."
    },
    "fr": {
        "welcome": "<b>🕵️ LE MYSTÈRE DE YOSHKAR-OLA</b>\n\nUne carte postale représentant six symboles de la ville a perdu son message final. Visitez six lieux, résolvez les énigmes et reconstituez l'histoire. Choisissez votre langue pour ouvrir le dossier.",
        "language": "Choisissez votre langue :",
        "rules": "<b>📂 RÈGLES DE L'ENQUÊTE</b>\n\n• Visitez 6 lieux publics de la ville.\n• Répondez à de courts quiz et réalisez des défis photo.\n• Chaque étape terminée rapporte jusqu'à 10 points.\n• Un indice vous aide, mais réduit le score de cette étape de 2 points.\n• Votre progression est enregistrée sur cet ordinateur.\n\nDéplacez-vous prudemment, utilisez les passages piétons et respectez les panneaux. N'entrez pas dans les zones interdites et ne grimpez pas sur les monuments. Demandez l'autorisation avant de photographier d'autres personnes. Vous pouvez faire une pause et revenir avec /progress.",
        "begin": "Ouvrir le dossier ▶️", "next": "Poursuivre l'enquête ➜", "map": "📍 Ouvrir la carte",
        "hint": "💡 Voir l'indice", "photo_received": "📷 Preuve reçue ! Le bot enregistre l'envoi, mais ne vérifie pas automatiquement le contenu de la photo.",
        "finish": "<b>🏆 ENQUÊTE TERMINÉE — BRAVO !</b>\n\nVous avez terminé les six étapes et reconstitué l'histoire de la carte postale. Vous avez découvert des lieux liés à la culture, aux arts et à la vie de Yoshkar-Ola.\n\n<b>Score final : {points}/60</b>\n<b>Étapes terminées : {done}/6</b>\n\n{award}\n\nUtilisez /start pour commencer une nouvelle enquête.",
        "award_gold": "🌟 <b>Détective hors pair</b> — 54 à 60 points !",
        "award_silver": "🔎 <b>Enquêteur expérimenté</b> — 42 à 52 points !",
        "award_bronze": "🗺️ <b>Explorateur de la ville</b> — chaque voyage commence par la curiosité !",
        "help": "Commandes :\n/start — commencer une nouvelle partie (réinitialise la progression)\n/progress — voir votre progression\n/language — changer de langue\n/help — afficher cette aide\n/skip — passer la mission photo (tests uniquement)",
        "progress": "<b>VOTRE DOSSIER</b>\nÉtapes terminées : <b>{done}/6</b>\nLieu actuel : <b>{current}</b>\nPoints : <b>{points}/60</b>\nIndices utilisés : <b>{hints}</b>",
        "need_photo": "Envoyez une photo pour terminer cette mission. Pendant les tests, utilisez /skip si nécessaire.",
        "skip": "Passer la photo (test)", "skipped": "Mission photo ignorée pour ce test.",
        "bad": "Utilisez les boutons de la mission en cours ou envoyez la photo demandée.",
        "intro_footer": "\n\n📍 Ouvrez la carte pour trouver le lieu. Une fois sur place, accomplissez la mission pour recueillir l'indice.",
        "choose_first": "Veuillez d'abord choisir une langue avec /start.",
        "hint_used": "Vous avez déjà utilisé l'indice pour cette étape.",
        "hint_alert": "Indice affiché. Cette étape rapportera 8 points au lieu de 10.",
        "not_active": "Ce bouton n'est plus actif.",
        "language_changed": "La langue a changé. Votre progression actuelle a été conservée."
    }
}


def db():
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        lang TEXT NOT NULL DEFAULT 'en',
        stop INTEGER NOT NULL DEFAULT 0,
        mode TEXT NOT NULL DEFAULT 'idle',
        score INTEGER NOT NULL DEFAULT 0
    )""")
    # Additive migration keeps databases created by version 0.2 usable.
    columns = {row[1] for row in con.execute("PRAGMA table_info(users)")}
    is_v02_database = "points" not in columns
    for name, declaration in (
        ("points", "INTEGER NOT NULL DEFAULT 0"),
        ("completed", "INTEGER NOT NULL DEFAULT 0"),
        ("hint_used", "INTEGER NOT NULL DEFAULT 0"),
        ("hints", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if name not in columns:
            con.execute(f"ALTER TABLE users ADD COLUMN {name} {declaration}")
    if is_v02_database:
        # In v0.2, score counted completed stops (0–6). Convert it to the
        # new 10-points-per-stop scale while retaining the current stop/mode.
        con.execute("UPDATE users SET points=score*10, completed=score")
    con.commit()
    return con


def get_user(uid):
    with db() as con:
        row = con.execute(
            "SELECT lang, stop, mode, points, completed, hint_used, hints FROM users WHERE user_id=?",
            (uid,)
        ).fetchone()
        if row is None:
            con.execute("INSERT INTO users(user_id) VALUES(?)", (uid,))
            con.commit()
            return {"lang": "en", "stop": 0, "mode": "idle", "points": 0,
                    "completed": 0, "hint_used": 0, "hints": 0}
        return dict(zip(("lang", "stop", "mode", "points", "completed", "hint_used", "hints"), row))


def set_user(uid, **kwargs):
    allowed = {"lang", "stop", "mode", "points", "completed", "hint_used", "hints"}
    pairs = [(k, v) for k, v in kwargs.items() if k in allowed]
    if pairs:
        sql = ", ".join(f"{k}=?" for k, _ in pairs)
        with db() as con:
            con.execute(f"UPDATE users SET {sql} WHERE user_id=?", [v for _, v in pairs] + [uid])
            con.commit()


def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)


def language_kb():
    return kb([[InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
                InlineKeyboardButton(text="🇫🇷 Français", callback_data="lang:fr")]])


def map_url(query):
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(query)


def stop_keyboard(stop_idx, lang):
    s = STOPS[stop_idx]
    rows = [[InlineKeyboardButton(text=TEXT[lang]["map"], url=map_url(s["map"]))]]
    if s["kind"] in ("photo", "quizphoto"):
        rows.append([InlineKeyboardButton(text=TEXT[lang]["skip"], callback_data=f"skip:{stop_idx}")])
    return kb(rows)


def quiz_keyboard(stop_idx, lang):
    s = STOPS[stop_idx]
    rows = [[InlineKeyboardButton(text=label, callback_data=f"answer:{stop_idx}:{value}")]
            for label, value in s["options"][lang]]
    rows.append([InlineKeyboardButton(text=TEXT[lang]["hint"], callback_data=f"hint:{stop_idx}")])
    return kb(rows)


async def send_stop(message, uid, stop_idx):
    user = get_user(uid)
    lang = user["lang"]
    stop = STOPS[stop_idx]
    mode = "photo" if stop["kind"] == "photo" else ("quizphoto_wait" if stop["kind"] == "quizphoto" else "quiz")
    set_user(uid, stop=stop_idx, mode=mode, hint_used=0)
    await message.answer(stop["chapter"][lang] + TEXT[lang]["intro_footer"],
                         reply_markup=stop_keyboard(stop_idx, lang), disable_web_page_preview=True)
    if stop["kind"] in ("quiz", "quizphoto"):
        await message.answer("❓ " + stop["question"][lang],
                             reply_markup=quiz_keyboard(stop_idx, lang))
    if stop["kind"] in ("photo", "quizphoto"):
        await message.answer(stop["task"][lang])


async def advance(message, uid):
    user = get_user(uid)
    next_idx = user["stop"] + 1
    if next_idx >= len(STOPS):
        set_user(uid, stop=len(STOPS), mode="done")
        user = get_user(uid)
        points = min(user["points"], 60)
        if points >= 54:
            award = TEXT[user["lang"]]["award_gold"]
        elif points >= 42:
            award = TEXT[user["lang"]]["award_silver"]
        else:
            award = TEXT[user["lang"]]["award_bronze"]
        await message.answer(TEXT[user["lang"]]["finish"].format(
            points=points, done=min(user["completed"], 6), award=award
        ))
        return
    await send_stop(message, uid, next_idx)


async def complete_current_stop(message, uid):
    user = get_user(uid)
    if user["mode"] != "moving":
        return
    award = 8 if user["hint_used"] else 10
    set_user(uid, points=min(user["points"] + award, 60),
             completed=min(user["completed"] + 1, 6), mode="ready")
    await advance(message, uid)


async def main():
    if not TOKEN or TOKEN == "PASTE_YOUR_TOKEN_HERE":
        raise SystemExit("BOT_TOKEN is missing. Open .env and paste your Telegram bot token.")
    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def start(message: Message):
        uid = message.from_user.id
        user = get_user(uid)
        lang = user["lang"]
        set_user(uid, stop=0, mode="language", points=0, completed=0, hint_used=0, hints=0)
        await message.answer(TEXT[lang]["welcome"])
        await message.answer(TEXT[lang]["language"], reply_markup=language_kb())

    @dp.message(Command("help"))
    async def help_cmd(message: Message):
        user = get_user(message.from_user.id)
        await message.answer(TEXT[user["lang"]]["help"])

    @dp.message(Command("language"))
    async def language_cmd(message: Message):
        await message.answer("Choose your language / Choisissez votre langue :",
                             reply_markup=language_kb())

    @dp.message(Command("progress"))
    async def progress(message: Message):
        user = get_user(message.from_user.id)
        lang = user["lang"]
        if user["mode"] == "idle":
            current = "—"
        elif user["mode"] == "done":
            current = "Finished / Terminé"
        else:
            current = STOPS[min(user["stop"], len(STOPS)-1)]["name"][lang]
        await message.answer(TEXT[lang]["progress"].format(
            done=min(user["completed"], 6), current=current,
            points=min(user["points"], 60), hints=user["hints"]
        ))

    @dp.message(Command("skip"))
    async def skip_cmd(message: Message):
        uid = message.from_user.id
        user = get_user(uid)
        if user["mode"] not in ("photo",):
            await message.answer(TEXT[user["lang"]]["bad"])
            return
        set_user(uid, mode="moving")
        await message.answer(TEXT[user["lang"]]["skipped"])
        await complete_current_stop(message, uid)

    @dp.callback_query(F.data.startswith("lang:"))
    async def choose_lang(call: CallbackQuery):
        lang = call.data.split(":", 1)[1]
        if lang not in ("en", "fr"):
            await call.answer()
            return
        user = get_user(call.from_user.id)
        await call.answer()
        if user["mode"] == "language":
            # /start has already initialized a fresh game.
            set_user(call.from_user.id, lang=lang, mode="rules")
            await call.message.answer(
                TEXT[lang]["rules"],
                reply_markup=kb([[InlineKeyboardButton(
                    text=TEXT[lang]["begin"], callback_data="begin"
                )]])
            )
        else:
            # Changing language mid-game must not erase the player's progress.
            set_user(call.from_user.id, lang=lang)
            await call.message.answer(TEXT[lang]["language_changed"])

    @dp.callback_query(F.data == "begin")
    async def begin(call: CallbackQuery):
        user = get_user(call.from_user.id)
        if user["mode"] != "rules":
            await call.answer(TEXT[user["lang"]]["not_active"], show_alert=True)
            return
        await call.answer()
        await send_stop(call.message, call.from_user.id, 0)

    @dp.callback_query(F.data.startswith("hint:"))
    async def hint(call: CallbackQuery):
        uid = call.from_user.id
        try:
            stop_idx = int(call.data.split(":", 1)[1])
        except (ValueError, IndexError):
            await call.answer()
            return
        user = get_user(uid)
        if stop_idx != user["stop"] or user["mode"] not in ("quiz", "quizphoto_wait"):
            await call.answer(TEXT[user["lang"]]["not_active"], show_alert=True)
            return
        stop = STOPS[stop_idx]
        if user["hint_used"]:
            await call.answer(TEXT[user["lang"]]["hint_used"], show_alert=True)
            return
        set_user(uid, hint_used=1, hints=user["hints"] + 1)
        await call.answer(stop["hint"][user["lang"]], show_alert=True)

    @dp.callback_query(F.data.startswith("answer:"))
    async def answer(call: CallbackQuery):
        uid = call.from_user.id
        parts = call.data.split(":")
        if len(parts) != 3:
            await call.answer()
            return
        try:
            stop_idx = int(parts[1])
        except ValueError:
            await call.answer()
            return
        user = get_user(uid)
        if (stop_idx < 0 or stop_idx >= len(STOPS) or stop_idx != user["stop"]
                or user["mode"] not in ("quiz", "quizphoto_wait")):
            await call.answer(TEXT[user["lang"]]["not_active"], show_alert=True)
            return
        stop = STOPS[stop_idx]
        if parts[2] != stop["answer"]:
            await call.answer("Try again" if user["lang"] == "en" else "Réessayez")
            await call.message.answer(stop["retry"][user["lang"]],
                                      reply_markup=quiz_keyboard(stop_idx, user["lang"]))
            return
        await call.answer("Correct!" if user["lang"] == "en" else "Bonne réponse !")
        await call.message.answer(stop["success"][user["lang"]])
        if stop["kind"] == "quizphoto":
            set_user(uid, mode="photo")
            await call.message.answer(stop["task"][user["lang"]])
        else:
            set_user(uid, mode="moving")
            await complete_current_stop(call.message, uid)

    @dp.callback_query(F.data.startswith("skip:"))
    async def skip_button(call: CallbackQuery):
        uid = call.from_user.id
        try:
            stop_idx = int(call.data.split(":", 1)[1])
        except (ValueError, IndexError):
            await call.answer()
            return
        user = get_user(uid)
        if stop_idx != user["stop"] or user["mode"] != "photo":
            await call.answer(TEXT[user["lang"]]["not_active"], show_alert=True)
            return
        await call.answer()
        set_user(uid, mode="moving")
        await call.message.answer(TEXT[user["lang"]]["skipped"])
        await complete_current_stop(call.message, uid)

    @dp.message(F.photo)
    async def photo(message: Message):
        uid = message.from_user.id
        user = get_user(uid)
        if user["mode"] != "photo" or user["stop"] >= len(STOPS):
            await message.answer(TEXT[user["lang"]]["bad"])
            return
        stop = STOPS[user["stop"]]
        set_user(uid, mode="moving")
        await message.answer(TEXT[user["lang"]]["photo_received"])
        await message.answer(stop["success"][user["lang"]])
        await complete_current_stop(message, uid)

    @dp.message()
    async def fallback(message: Message):
        user = get_user(message.from_user.id)
        if user["mode"] == "photo":
            await message.answer(TEXT[user["lang"]]["need_photo"])
        elif user["mode"] in ("quiz", "quizphoto_wait"):
            await message.answer(TEXT[user["lang"]]["bad"])
        elif user["mode"] == "done":
            await message.answer(TEXT[user["lang"]]["finish"].format(
                points=min(user["points"], 60), done=min(user["completed"], 6),
                award=TEXT[user["lang"]]["award_bronze"]
            ))
        else:
            await message.answer(TEXT[user["lang"]]["choose_first"])

    log.info("Discover Yoshkar-Ola bot v0.3 started. Database: %s", DB_PATH)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
