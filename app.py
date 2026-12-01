import os
import json
import random
import sqlite3
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "wedding_game.db")
MUSIC_DIR = os.path.join(BASE_DIR, "static", "music")
CLIPS_DIR = os.path.join(BASE_DIR, "static", "clips")


# ---------------- DATABASE ----------------

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            family TEXT NOT NULL,
            score INTEGER DEFAULT 0,
            finished INTEGER DEFAULT 0
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id INTEGER,
            question_no INTEGER,
            selected INTEGER,
            correct INTEGER,
            points INTEGER
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS played_clips (
            filename TEXT PRIMARY KEY
        )
    """)

    conn.commit()
    conn.close()


init_db()


# ---------------- QUESTIONS ----------------

QUESTIONS = [
    {
        "q": "عروس دوماد چند سالشونه",
        "options": ["۲۱ - ۲۷", "۲۰ - ۲۸", "۲۲ - ۲۵", "۲۱ - ۲۶"],
        "correct": [3],
        "points": 25,
        "right": "مهدی: بابا به به گل بودی گلاب شدی ایولا🕺",
        "wrong": "مهدی: دیگه سنمونم نمیدونید خدایی؟"
    },
    {
        "q": "چند دقیقه توی عروسی میرقصی؟",
        "options": ["یک ساعت", "اومدم ک فقط برقصم", "نیم ساعت", "حوصله رقص ندارم"],
        "correct": [1],
        "points": 25,
        "right": "سارا: زیر نظر دارمت نپیچونی حرف زدیا!!!",
        "wrong": "مهدی: بزور بلندت میکنم مگ دست خودته مشتی هه"
    },
    {
        "q": "اولین بار کجا با هم آشنا شدن؟",
        "options": ["مهمونی", "کافه", "پارک", "مجازی"],
        "correct": [3],
        "points": 25,
        "right": "مهدی: تقلب خاستی زنگ بزن ولی هزینه داره ها😂",
        "wrong": "مهدی: تقلب خاستی زنگ بزن ولی هزینه داره ها😂"
    },
    {
        "q": "کدومشون بیشتر لجبازه؟",
        "options": ["عروس", "داماد", "هردو", "بستگی به شرایط داره"],
        "correct": [1],
        "points": 25,
        "right": "مهدی: من کی لجبازی کردم هرجا گیرت بیارم با اجر میزنمت😑",
        "wrong": "سلطان از دست دادن امتیازی"
    },
    {
        "q": "کدومشون بیشتر اهل خرید کردنه؟",
        "options": ["عروس", "داماد", "هردو", "و بازم عروس"],
        "correct": [1],
        "points": 25,
        "right": "مهدی: معلومه من بیشتر اهل خرید کردنم چون رئیس اونه 😫",
        "wrong": "سارا: رئیس منم رئیس خرید نمیره دستور میده🤣🤣🤣"
    },
    {
        "q": "کدومشون زودتر قهر می‌کنه؟",
        "options": ["عروس", "گزینه چهارم", "گزینه اول", "عروس"],
        "correct": [0, 1, 2, 3],
        "points": 30,
        "right": "مهدی: سلطان قهر کردنه عنقد ناز کشیدم نقاش شدم",
        "wrong": "مهدی: سلطان قهر کردنه عنقد ناز کشیدم نقاش شدم"
    },
    {
        "q": "کدومشون بیشتر حرف میزنه؟",
        "options": ["هردو", "عروس", "داماد", "گزینه دوم"],
        "correct": [0],
        "points": 30,
        "right": "کنتور ک نمیدازه حال میده🤣",
        "wrong": "فعععک کنم گشنه برگردی خونه😂"
    },
    {
        "q": "اخلاق داماد بهتره یا عروس؟",
        "options": ["عروس", "هردو", "داماد", "پسر همسایه"],
        "correct": [0],
        "points": 30,
        "right": "مهدی: چون خودم این بازیو طراحی کردم مجبور بودم عروس رو انتخاب کنم دختر به این خوبی والا.",
        "wrong": "مهدی: ناموصن زن من به این خوبی اخلاقش رفتارش شبی ماه میمونه"
    },
    {
        "q": "شب عروسی مجلس رو کدوم فامیل دست میگیره؟",
        "options": ["فامیل داماد", "فامیل عروس", "هردو مساوی", "خوده عروس و داماد"],
        "correct": [3],
        "points": 30,
        "right": "مادوتا شرط بستیم ک هرکدوم فامیلمون امتیاز بیشتری میگیره تلاش کنید",
        "wrong": "مادوتا شرط بستیم ک هرکدوم فامیلمون امتیاز بیشتری میگیره تلاش کنید"
    },
    {
        "q": "کدومشون بیشتر اهل عکس گرفتنه؟",
        "options": ["داماد", "عروس", "هردو", "هیچکدوم"],
        "correct": [0],
        "points": 30,
        "right": "مهدی: دیگه اینم میخاستی اشتباه بگی خدایی؟",
        "wrong": "مهدی: حضرت عباسی ۴ ساله دارم عکاسی میکنم بازم اشتباه جواب میدی؟😑"
    },
    {
        "q": "کدومشون بیشتر خرج می‌کنه؟",
        "options": ["هردو", "داماد", "عروس", "جفتشون ولخرجن"],
        "correct": [3],
        "points": 25,
        "right": "مهدی: پولی ک برا زنت خرج نشه باید خرج کفن و دفنت بشه😂",
        "wrong": "اگه رو گزینه عروس زدی جوابت درست بود ولی مجبور بودم اونو انتخاب نکنم"
    },
    {
        "q": "عروس برای سوال قبل باچی داماد رو تهدید کرد؟",
        "options": ["کمربند", "چاقو", "گاز گرفتن", "مشت لگد"],
        "correct": [2],
        "points": 25,
        "right": "یجوری گاز میگیره اگه زامبی بشه فاتحه یه ملت خوندس😂",
        "wrong": "خدا سر دشمنتونم نیاره امنیت نداریم ک"
    },
    {
        "q": "عروس داماد چقدر خوشحالن ک بهم رسیدن؟",
        "options": ["صدرصد", "پنجاه درصد", "خوشحال نیستن", "زن نگیرید کمککککککک"],
        "correct": [0],
        "points": 25,
        "right": "",
        "wrong": ""
    },
    {
        "q": "عروس داماد با دیدن چی توی مراسم خوشال میشن؟",
        "options": ["شاباش", "رقص", "حضور مهمونا", "شام"],
        "correct": [2],
        "points": 25,
        "right": "دیدن شما توی مراسم برای ما قشنگ ترین سکانس زندگیه",
        "wrong": "نه جواب درست گزینه سه بود"
    },
    {
        "q": "اگه عروس داماد وسط مجلس غیب بشن کجا میرن؟",
        "options": ["شاباش بشمارن", "غذا بخورن", "خلوت کنن", "میرن دعوا کنن"],
        "correct": [1],
        "points": 25,
        "right": "شکم اولویت زندگیمونه تعصبی سنگین داریم روش😂",
        "wrong": "خوبه قاضی نشدی وگرنه یه اُمت الان تو زندان بودن😂"
    }
]


# ---------------- FILES ----------------

def get_music():
    if not os.path.isdir(MUSIC_DIR):
        return []

    files = [
        f for f in os.listdir(MUSIC_DIR)
        if f.lower().endswith((".mp3", ".ogg", ".wav", ".m4a"))
    ]

    return sorted(files)


def get_clips():
    if not os.path.isdir(CLIPS_DIR):
        return []

    files = [
        f for f in os.listdir(CLIPS_DIR)
        if f.lower().endswith((".mp4", ".webm", ".mov"))
    ]

    return sorted(files)


# ---------------- API ----------------

@app.route("/api/join", methods=["POST"])
def join():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    family = str(data.get("family", "")).strip()

    if not name:
        return jsonify({"error": "نام را وارد کن"}), 400

    if family not in ("groom", "bride"):
        return jsonify({"error": "خانواده را انتخاب کن"}), 400

    conn = get_db()

    cur = conn.execute(
        "INSERT INTO players (name, family) VALUES (?, ?)",
        (name, family)
    )

    player_id = cur.lastrowid

    conn.commit()
    conn.close()

    return jsonify({"id": player_id})


@app.route("/api/question/<int:pid>")
def get_question(pid):
    conn = get_db()

    player = conn.execute(
        "SELECT * FROM players WHERE id=?",
        (pid,)
    ).fetchone()

    if not player:
        conn.close()
        return jsonify({"error": "بازیکن پیدا نشد"}), 404

    count = conn.execute(
        "SELECT COUNT(*) FROM answers WHERE player_id=?",
        (pid,)
    ).fetchone()[0]

    conn.close()

    if count >= len(QUESTIONS):
        return jsonify({"finished": True})

    q = QUESTIONS[count]

    return jsonify({
        "number": count + 1,
        "total": len(QUESTIONS),
        "question": q["q"],
        "options": q["options"]
    })


@app.route("/api/answer/<int:pid>", methods=["POST"])
def answer(pid):
    data = request.get_json(silent=True) or {}
    selected = data.get("selected")

    if not isinstance(selected, int):
        return jsonify({"error": "پاسخ نامعتبر است"}), 400

    conn = get_db()

    player = conn.execute(
        "SELECT * FROM players WHERE id=?",
        (pid,)
    ).fetchone()

    if not player:
        conn.close()
        return jsonify({"error": "بازیکن پیدا نشد"}), 404

    count = conn.execute(
        "SELECT COUNT(*) FROM answers WHERE player_id=?",
        (pid,)
    ).fetchone()[0]

    if count >= len(QUESTIONS):
        conn.close()
        return jsonify({"error": "بازی تمام شده"}), 400

    q = QUESTIONS[count]

    if selected < 0 or selected >= len(q["options"]):
        conn.close()
        return jsonify({"error": "گزینه نامعتبر است"}), 400

    correct = selected in q["correct"]
    points = q["points"] if correct else 0

    conn.execute("""
        INSERT INTO answers
        (player_id, question_no, selected, correct, points)
        VALUES (?, ?, ?, ?, ?)
    """, (pid, count, selected, int(correct), points))

    conn.execute(
        "UPDATE players SET score = score + ? WHERE id=?",
        (points, pid)
    )

    conn.commit()
    conn.close()

    return jsonify({
        "correct": correct,
        "points": points,
        "message": q["right"] if correct else q["wrong"],
        "score_added": points
    })


@app.route("/api/next/<int:pid>")
def next_question(pid):
    conn = get_db()

    count = conn.execute(
        "SELECT COUNT(*) FROM answers WHERE player_id=?",
        (pid,)
    ).fetchone()[0]

    if count >= len(QUESTIONS):
        conn.close()
        return jsonify({"finished": True})

    clip = None

    if random.random() < 0.35:
        available = get_clips()

        played = {
            row["filename"]
            for row in conn.execute(
                "SELECT filename FROM played_clips"
            ).fetchall()
        }

        available = [
            f for f in available
            if f not in played
        ]

        if available:
            clip = random.choice(available)

            conn.execute(
                "INSERT INTO played_clips (filename) VALUES (?)",
                (clip,)
            )

            conn.commit()

    conn.close()

    return jsonify({
        "finished": count >= len(QUESTIONS),
        "clip": clip
    })


@app.route("/api/finish/<int:pid>", methods=["POST"])
def finish(pid):
    conn = get_db()

    player = conn.execute(
        "SELECT * FROM players WHERE id=?",
        (pid,)
    ).fetchone()

    if not player:
        conn.close()
        return jsonify({"error": "بازیکن پیدا نشد"}), 404

    conn.execute(
        "UPDATE players SET finished=1 WHERE id=?",
        (pid,)
    )

    conn.commit()
    conn.close()

    return jsonify({"score": player["score"]})


@app.route("/api/results")
def results():
    conn = get_db()

    players = conn.execute("""
        SELECT name, family, score
        FROM players
        WHERE finished=1
        ORDER BY score DESC
    """).fetchall()

    bride = []
    groom = []

    for p in players:
        item = {
            "name": p["name"],
            "score": p["score"]
        }

        if p["family"] == "bride":
            bride.append(item)
        else:
            groom.append(item)

    bride_total = sum(p["score"] for p in bride)
    groom_total = sum(p["score"] for p in groom)

    conn.close()

    return jsonify({
        "bride": bride,
        "groom": groom,
        "bride_total": bride_total,
        "groom_total": groom_total
    })


# ---------------- HTML ----------------

HTML = r"""
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>چالش عروسی</title>

<style>
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap');

:root {
    --wine: #350b19;
    --wine2: #541326;
    --wine3: #761c36;
    --gold: #d7ad60;
    --gold2: #f3d99b;
    --cream: #fff3dc;
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    min-height: 100vh;
    background:
        radial-gradient(ellipse at 50% 0%, #75233b 0%, transparent 55%),
        radial-gradient(ellipse at 0% 100%, #4a1025 0%, transparent 50%),
        linear-gradient(145deg, #18050d, #350b19 55%, #19050d);
    color: var(--cream);
    font-family: 'Vazirmatn', Tahoma, sans-serif;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 18px;
    overflow-x: hidden;
}

body::before {
    content: "✦     ✧       ✦       ✧      ✦";
    position: fixed;
    top: 5%;
    left: 0;
    width: 100%;
    text-align: center;
    color: rgba(235, 196, 120, .25);
    letter-spacing: 24px;
    pointer-events: none;
    font-size: 19px;
}

#screen {
    width: 100%;
    max-width: 470px;
}

.panel {
    width: 100%;
    min-height: 590px;
    position: relative;
    padding: 12px;
    border: 2px solid #e8c477;
    background:
        linear-gradient(145deg, rgba(91, 23, 45, .98), rgba(35, 6, 17, .99));
    box-shadow:
        0 0 0 3px rgba(215,173,96,.25),
        0 0 0 7px rgba(215,173,96,.5),
        0 0 30px rgba(215,173,96,.18),
        0 25px 70px rgba(0,0,0,.5),
        inset 0 0 35px rgba(215,173,96,.12);
    border-radius: 22px;
    overflow: hidden;
    animation: appear .5s ease;
}

.panel::before {
    content: "";
    position: absolute;
    inset: 10px;
    border: 2px solid #d7ad60;
    border-radius: 15px;
    box-shadow: inset 0 0 12px rgba(215,173,96,.12);
    pointer-events: none;
}

.panel::after {
    content: none;
}

.content {
    min-height: 560px;
    position: relative;
    z-index: 1;
    padding: 38px 23px 28px;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
}

/* حلقه‌های ازدواج طراحی‌شده با CSS */
.panel .content::before {
    content: "";
    position: absolute;
    top: -25px;
    right: 50%;
    transform: translateX(50%);
    width: 68px;
    height: 38px;
    background:
        radial-gradient(
            circle at 20px 19px,
            transparent 9px,
            #f8e5ad 9.5px,
            #c18b3e 11px,
            #f8e5ad 12px,
            transparent 13px
        ),
        radial-gradient(
            circle at 39px 19px,
            transparent 9px,
            #f8e5ad 9.5px,
            #c18b3e 11px,
            #f8e5ad 12px,
            transparent 13px
        );
    filter: drop-shadow(0 0 4px rgba(243,217,155,.7));
    pointer-events: none;
}

.ornament {
    color: var(--gold);
    font-size: 28px;
    margin: 0 0 12px;
    letter-spacing: 8px;
}

.small-title {
    color: var(--gold2);
    font-size: 13px;
    letter-spacing: 2px;
    margin-bottom: 12px;
}

h1 {
    color: var(--gold2);
    font-size: 27px;
    line-height: 1.8;
    margin: 8px 0 18px;
    text-shadow: 0 2px 15px rgba(243,217,155,.2);
}

h2 {
    color: var(--gold2);
    font-size: 21px;
    line-height: 1.8;
    margin: 12px 0;
}

p {
    color: var(--cream);
    line-height: 2.1;
    font-size: 15px;
}

.divider {
    width: 75%;
    height: 1px;
    margin: 17px auto;
    background: linear-gradient(90deg, transparent, var(--gold), transparent);
}

.gold-text {
    color: var(--gold2);
}

/* دکمه‌های طلایی گوگولی */
.gold-btn {
    width: 100%;
    max-width: 320px;
    min-height: 52px;
    margin: 8px auto;
    padding: 12px 16px;
    border-radius: 25px;
    border: 2px solid #fff0c8;
    color: #38101b;
    font-size: 15px;
    font-weight: 800;
    background: linear-gradient(135deg, #ffe9b5, #e6b968, #f9dda0);
    box-shadow:
        0 4px 0 #95632d,
        0 7px 18px rgba(0,0,0,.3),
        inset 0 2px 5px rgba(255,255,255,.7);
    transition: transform .2s, box-shadow .2s;
}

.gold-btn:active {
    transform: scale(.96);
    box-shadow: 0 1px 0 #95632d;
}

/* دکمه‌های زرشکی و صورتی */
.wine-btn {
    width: 100%;
    max-width: 320px;
    min-height: 51px;
    margin: 8px auto;
    padding: 12px;
    color: #fff0dc;
    border: 1.5px solid #e9bd87;
    border-radius: 25px;
    background: linear-gradient(135deg, #963c5b, #5b142e);
    box-shadow:
        0 4px 12px rgba(0,0,0,.3),
        inset 0 1px 5px rgba(255,255,255,.13);
    font-size: 15px;
    font-weight: 700;
    transition: .2s;
}

.wine-btn:active {
    transform: scale(.96);
    background: linear-gradient(135deg, #b45170, #751c3c);
}

.music-choice {
    text-align: right;
    display: flex;
    align-items: center;
    gap: 12px;
}

.music-choice .music-icon {
    font-size: 23px;
}

input {
    width: 100%;
    max-width: 320px;
    min-height: 52px;
    border: 1px solid var(--gold);
    border-radius: 16px;
    background: rgba(20,4,12,.55);
    color: white;
    padding: 12px 16px;
    font: inherit;
    text-align: center;
    outline: none;
    margin: 10px 0;
}

input:focus {
    box-shadow: 0 0 15px rgba(243,217,155,.25);
}

/* دکمه‌های پاسخ */
.option {
    width: 100%;
    max-width: 340px;
    padding: 14px 15px;
    margin: 7px auto;
    border: 1.5px solid #dcb875;
    border-radius: 22px;
    background: linear-gradient(135deg, #76213d, #3c0c20);
    color: var(--cream);
    font-size: 15px;
    font-weight: 600;
    box-shadow:
        0 4px 12px rgba(0,0,0,.25),
        inset 0 1px 4px rgba(255,255,255,.1);
    transition: .2s;
}

.option:active {
    transform: scale(.97);
}

.option:disabled {
    opacity: .85;
}

.option.correct {
    background: linear-gradient(120deg, #176342, #0d392b);
    border: 2px solid #b5edbf;
    color: white;
}

.option.wrong {
    background: linear-gradient(120deg, #9d1c32, #580b1b);
    border: 2px solid #ffabb7;
    color: white;
}

.feedback {
    min-height: 105px;
    width: 100%;
    margin: 14px 0 5px;
    padding: 14px;
    border: 1px solid rgba(215,173,96,.5);
    border-radius: 16px;
    background: rgba(20,4,12,.35);
}

.feedback-icon {
    font-size: 43px;
    margin-bottom: 4px;
}

.progress {
    width: 100%;
    height: 7px;
    border-radius: 20px;
    background: rgba(255,255,255,.13);
    margin: 12px 0 20px;
    overflow: hidden;
}

.progress-inner {
    height: 100%;
    background: linear-gradient(90deg, #b27b32, #f4dfaa);
    border-radius: 20px;
    transition: width .4s;
}

.score-number {
    font-size: 55px;
    font-weight: 800;
    color: var(--gold2);
    text-shadow: 0 0 25px rgba(243,217,155,.3);
    margin: 8px;
}

.family-box {
    width: 100%;
    padding: 15px;
    margin: 8px 0;
    border: 1px solid rgba(215,173,96,.6);
    border-radius: 16px;
    background: rgba(20,4,12,.28);
}

.family-box h3 {
    color: var(--gold2);
    margin: 5px;
}

.player-row {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    border-bottom: 1px solid rgba(215,173,96,.2);
    padding: 8px 3px;
    font-size: 13px;
}

.invitation {
    border: 1px solid var(--gold);
    padding: 17px;
    border-radius: 16px;
    margin-top: 15px;
    background: rgba(15,3,9,.35);
    line-height: 2.2;
}

.signature {
    color: var(--gold2);
    font-weight: 800;
    margin-top: 10px;
}

#clipBox {
    width: 100%;
    margin: 10px 0;
}

#clipBox video {
    width: 100%;
    max-height: 300px;
    border-radius: 15px;
    border: 1px solid var(--gold);
}

#musicPlayer {
    display: none;
}

@media(max-width:380px) {
    .panel {
        min-height: 560px;
    }

    .content {
        padding: 32px 16px 22px;
    }

    h1 {
        font-size: 23px;
    }

    .option {
        font-size: 14px;
    }
}
</style>
</head>

<body>

<audio id="musicPlayer" loop></audio>

<div id="screen"></div>

<script>
const MUSIC = __MUSIC__;

let playerId = null;
let playerName = "";
let family = "";
let score = 0;
let questionNumber = 1;
let busy = false;

const screen = document.getElementById("screen");
const musicPlayer = document.getElementById("musicPlayer");

function panel(type, html) {
    screen.innerHTML = `
        <div class="panel ${type}">
            <div class="content">
                <div class="ornament">✦ ❧ ✦</div>
                ${html}
            </div>
        </div>
    `;
}

function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, function(ch) {
        return {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        }[ch];
    });
}

function typeText(element, text, speed=45) {
    if (!element) return;

    element.textContent = "";
    let i = 0;

    function step() {
        if (i < text.length) {
            element.textContent += text.charAt(i);
            i++;
            setTimeout(step, speed);
        }
    }

    step();
}

function musicPage() {
    let choices = "";

    if (!MUSIC.length) {
        choices = `<p>فایل موسیقی در پوشه music پیدا نشد.</p>`;
    } else {
        MUSIC.forEach((file, i) => {
            choices += `
                <button class="wine-btn music-choice"
                    onclick="selectMusic(${i})">
                    <span class="music-icon">♫</span>
                    <span>${escapeHTML(file.replace(/\.[^.]+$/, ""))}</span>
                </button>
            `;
        });
    }

    panel("music-panel", `
        <div class="small-title">WELCOME TO OUR WEDDING</div>
        <h1>به جشن ما خوش اومدی</h1>
        <div class="divider"></div>
        <p id="musicGreeting"></p>
        <div style="width:100%;margin-top:12px">
            ${choices}
        </div>
        <div id="selectedMusic" class="gold-text"></div>
        <button class="gold-btn" onclick="welcomePage()">
            شروع کنیم ✨
        </button>
    `);

    typeText(
        document.getElementById("musicGreeting"),
        "سلام خوش اومدی اگه دوست داشتی یه آهنگ انتخاب کن ادامه بدیم"
    );
}

function selectMusic(index) {
    const file = MUSIC[index];
    if (!file) return;

    musicPlayer.src = "/static/music/" + encodeURIComponent(file);
    musicPlayer.play().catch(() => {});

    document.getElementById("selectedMusic").textContent =
        "♪ آهنگ انتخاب شد";
}

function welcomePage() {
    panel("welcome-panel", `
        <div class="small-title">A SPECIAL DAY</div>
        <h1>بازم سلام خوش اومدین ❤️</h1>
        <div class="divider"></div>
        <p>بیایید باهم این چالشو تموم کنیم</p>
        <div class="family-box">
            <p class="gold-text">
                مهدی : راسی دقت کنید امتیاز کافی نگیرید شام بهتون نمیدم🤣
            </p>
        </div>
        <div style="flex:1"></div>
        <button class="gold-btn" onclick="playerPage()">
            بزن بریم
        </button>
    `);
}

function playerPage() {
    panel("family-panel", `
        <div class="small-title">LET'S PLAY</div>
        <h1>اول خودتو معرفی کن</h1>
        <div class="divider"></div>
        <input id="playerName" maxlength="40"
            placeholder="اسم و فامیلت رو بنویس">

        <p class="gold-text">عضو کدوم خانواده‌ای؟</p>

        <button class="wine-btn" onclick="chooseFamily('groom')">
            فامیل داماد هستم 🤵
        </button>

        <button class="wine-btn" onclick="chooseFamily('bride')">
            فامیل عروس هستم 👰
        </button>

        <div id="familyMessage"></div>

        <button id="beginButton" class="gold-btn"
            style="display:none" onclick="startGame()">
            شروع مسابقه
        </button>
    `);
}

function chooseFamily(value) {
    const name = document.getElementById("playerName").value.trim();

    if (!name) {
        alert("اول اسمت رو بنویس ❤️");
        return;
    }

    family = value;

    document.getElementById("familyMessage").innerHTML =
        value === "groom"
        ? `<p class="gold-text">حال میکنی فامیل ماییا😂😂</p>`
        : `<p class="gold-text">خوشحالم ک همچین فامیلی دارم ممنون ❤️</p>`;

    document.getElementById("beginButton").style.display = "block";
}

async function startGame() {
    const name = document.getElementById("playerName").value.trim();

    if (!name || !family) {
        alert("نام و خانواده رو انتخاب کن");
        return;
    }

    playerName = name;

    const res = await fetch("/api/join", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({name, family})
    });

    const data = await res.json();

    if (!res.ok) {
        alert(data.error || "خطا در شروع بازی");
        return;
    }

    playerId = data.id;
    score = 0;
    questionNumber = 1;

    loadQuestion();
}

async function loadQuestion() {
    busy = false;

    const res = await fetch("/api/question/" + playerId);
    const data = await res.json();

    if (data.finished) {
        showScore();
        return;
    }

    questionNumber = data.number;

    let options = "";

    data.options.forEach((option, i) => {
        options += `
            <button class="option"
                id="option${i}"
                onclick="submitAnswer(${i})">
                ${escapeHTML(option)}
            </button>
        `;
    });

    const percent = ((data.number - 1) / data.total) * 100;

    panel("question-panel", `
        <div class="small-title">WEDDING CHALLENGE</div>

        <div style="width:100%">
            <div style="display:flex;justify-content:space-between">
                <span class="gold-text">سؤال ${data.number} از ${data.total}</span>
                <span class="gold-text">${score} امتیاز</span>
            </div>

            <div class="progress">
                <div class="progress-inner" style="width:${percent}%"></div>
            </div>
        </div>

        <h2>${escapeHTML(data.question)}</h2>
        <div class="divider"></div>

        <div style="width:100%">
            ${options}
        </div>

        <div id="feedback" class="feedback" style="display:none"></div>

        <button id="nextButton" class="gold-btn"
            style="display:none" onclick="goNext()">
            سؤال بعدی
        </button>
    `);
}

async function submitAnswer(index) {
    if (busy) return;

    busy = true;

    const buttons = document.querySelectorAll(".option");
    buttons.forEach(button => button.disabled = true);

    const res = await fetch("/api/answer/" + playerId, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({selected: index})
    });

    const data = await res.json();

    if (!res.ok) {
        alert(data.error || "خطا در ثبت جواب");
        busy = false;
        return;
    }

    score += data.points;

    const chosen = document.getElementById("option" + index);
    const feedback = document.getElementById("feedback");

    feedback.style.display = "block";

    if (data.correct) {
        chosen.classList.add("correct");

        feedback.innerHTML = `
            <div class="feedback-icon">✓</div>
            <h2 style="color:#a7e8ba">آفرین! درست جواب دادی</h2>
            <p class="gold-text">+${data.points} امتیاز</p>
        `;

        confetti();
    } else {
        chosen.classList.add("wrong");

        feedback.innerHTML = `
            <div class="feedback-icon">✕</div>
            <h2 style="color:#ff9aa6">اشتباهه!</h2>
            <p>این بار امتیازی نگرفتی</p>
        `;
    }

    if (data.message) {
        feedback.innerHTML += `
            <div class="divider"></div>
            <p>${escapeHTML(data.message)}</p>
        `;
    }

    const nextButton = document.getElementById("nextButton");
    nextButton.style.display = "block";

    nextButton.textContent =
        questionNumber === 15 ? "دیدن نتیجه نهایی" : "ادامه مسابقه";
}

async function goNext() {
    if (!busy) return;

    const res = await fetch("/api/next/" + playerId);
    const data = await res.json();

    if (data.clip) {
        playClip(data.clip);
    } else {
        loadQuestion();
    }
}

function playClip(filename) {
    if (musicPlayer && !musicPlayer.paused) {
        musicPlayer.pause();
    }

    panel("clip-panel", `
        <h2>یه سورپرایز کوچولو برات داریم 🎬</h2>
        <div id="clipBox">
            <video id="surpriseVideo" autoplay playsinline>
                <source src="/static/clips/${encodeURIComponent(filename)}">
            </video>
        </div>
        <button class="gold-btn" onclick="continueClip()">
            ادامه بازی
        </button>
    `);

    const video = document.getElementById("surpriseVideo");

    video.play().catch(() => {});

    let continued = false;

    window.continueCurrentClip = function() {
        if (continued) return;
        continued = true;
        continueClip();
    };

    video.addEventListener("ended", () => {
        window.continueCurrentClip();
    });

    video.addEventListener("error", () => {
        window.continueCurrentClip();
    });
}

function continueClip() {
    if (musicPlayer.src) {
        musicPlayer.play().catch(() => {});
    }

    loadQuestion();
}

async function showScore() {
    await fetch("/api/finish/" + playerId, {
        method: "POST"
    });

    let message = "";

    if (family === "bride") {
        message = "حالا با این امتیاز شاهکار بنظرت عروس سربلند میکنی یانه";
    } else if (score < 300) {
        message = "ناموصا امید شهری بود که سوزوندیش";
    } else {
        message = "خودمم خودمو عنقد نمی‌شناختم امار منو ع کجا داری تو";
    }

    panel("score-panel", `
        <div class="small-title">YOUR RESULT</div>
        <h1>مسابقه تموم شد!</h1>
        <div class="divider"></div>
        <p>آفرین ${escapeHTML(playerName)} ❤️</p>
        <div class="score-number">${score}</div>
        <p class="gold-text">امتیاز تو از ۴۰۰</p>
        <div class="family-box">
            <p>${message}</p>
        </div>
        <button class="gold-btn" onclick="finalPage()">
            دیدن نتیجه خانواده‌ها
        </button>
    `);
}

async function finalPage() {
    const res = await fetch("/api/results");
    const data = await res.json();

    const brideList = data.bride.map((p, i) => `
        <div class="player-row">
            <span>${i + 1}. ${escapeHTML(p.name)}</span>
            <span>${p.score}</span>
        </div>
    `).join("");

    const groomList = data.groom.map((p, i) => `
        <div class="player-row">
            <span>${i + 1}. ${escapeHTML(p.name)}</span>
            <span>${p.score}</span>
        </div>
    `).join("");

    panel("final-panel", `
        <div class="small-title">THE FAMILY LEADERBOARD</div>
        <h1>نتیجه رقابت خانواده‌ها</h1>

        <div class="family-box">
            <h3>خانواده داماد 🤵</h3>
            <div class="score-number" style="font-size:34px">
                ${data.groom_total}
            </div>
            ${groomList || "<p>هنوز کسی بازی نکرده</p>"}
        </div>

        <div class="family-box">
            <h3>خانواده عروس 👰</h3>
            <div class="score-number" style="font-size:34px">
                ${data.bride_total}
            </div>
            ${brideList || "<p>هنوز کسی بازی نکرده</p>"}
        </div>

        <div class="invitation">
            بابت شوخی ها معذرت میخاییم ❤️
            <br>
            حضور گرم شما مثل نوری در دل شب به مجلس ما روشنایی میده
            حتما تشریف بیارید.
            <div class="signature">
                ابراهیمی و محمدی
            </div>
        </div>

        <button class="gold-btn" onclick="location.reload()">
            بازگشت به صفحه اول
        </button>
    `);
}

function confetti() {
    const symbols = ["✦", "✧", "❀", "✺", "★"];

    for (let i = 0; i < 24; i++) {
        const item = document.createElement("div");

        item.textContent =
            symbols[Math.floor(Math.random() * symbols.length)];

        item.style.position = "fixed";
        item.style.left = Math.random() * 100 + "vw";
        item.style.top = "-20px";
        item.style.zIndex = "9999";
        item.style.pointerEvents = "none";
        item.style.color = Math.random() > .5 ? "#f3d99b" : "#f7a8b7";
        item.style.fontSize = (12 + Math.random() * 18) + "px";
        item.style.transition = "transform 2.5s linear, opacity 2.5s";

        document.body.appendChild(item);

        setTimeout(() => {
            item.style.transform =
                `translateY(${window.innerHeight + 50}px) rotate(500deg)`;
            item.style.opacity = "0";
        }, 30);

        setTimeout(() => item.remove(), 2700);
    }
}

musicPage();
</script>

</body>
</html>
"""


# ---------------- HOME ----------------

@app.route("/")
def home():
    music_json = json.dumps(get_music(), ensure_ascii=False)
    page = HTML.replace("__MUSIC__", music_json)
    return render_template_string(page)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)