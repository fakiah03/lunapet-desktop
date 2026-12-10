"""Constants, color palette, speech bubbles, accessories, and Internship Survival Mode definitions."""

from __future__ import annotations

# Official Pastel Purple & Lavender Color Palette
COLORS = {
    "lavender": "#CDB4DB",       # Primary soft purple
    "lilac": "#E0BBE4",          # Secondary pastel pink-purple
    "mist": "#F3E8FF",           # Light lavender surface
    "cloud": "#FAF5FF",          # Softest background / card fill
    "violet": "#9575CD",         # Accent / interactive border & buttons
    "violet_dark": "#7E57C2",    # Hover accent
    "titlebar": "#7B61A6",       # Retro cozy purple window header bar
    "text_primary": "#4A3563",   # Cozy deep plum text
    "text_muted": "#7D6896",     # Soft muted purple text
    "blush": "#F4A6C1",          # Kawaii blush / heart pink
    "outline": "#5E4B7A",        # Pixel-art crisp dark purple outline
    "gold": "#F7D070",           # Crown / star gold
    "mint": "#B8E6D4",           # Subtle positive indicator
}

# Pet States
STATE_IDLE = "idle"
STATE_WALKING = "walking"
STATE_SLEEPING = "sleeping"
STATE_EATING = "eating"
STATE_HAPPY = "happy"
STATE_PLAYING = "playing"
STATE_SAD = "sad"
STATE_LOVE = "love"
STATE_CELEBRATE = "celebrate"
STATE_CODING = "coding"
STATE_STRETCH = "stretch"
STATE_GROOM = "groom"
STATE_WAVE = "wave"
STATE_POUNCE = "pounce"
STATE_YAWN = "yawn"
STATE_CURIOUS = "curious"

ALL_STATES = (
    STATE_IDLE,
    STATE_WALKING,
    STATE_SLEEPING,
    STATE_EATING,
    STATE_HAPPY,
    STATE_PLAYING,
    STATE_SAD,
    STATE_LOVE,
    STATE_CELEBRATE,
    STATE_CODING,
    STATE_STRETCH,
    STATE_GROOM,
    STATE_WAVE,
    STATE_POUNCE,
    STATE_YAWN,
    STATE_CURIOUS,
)

# Personalized owner name
DEFAULT_OWNER_NAME = "Fakiah"

# Motivational & cozy speech bubbles (casual Malay + English, personalized for Fakiah)
SPEECH_BUBBLES = [
    "You got this, Fakiah! ♡",
    "Jangan stress sangat tau!",
    "Another bug? We can fix it!",
    "Jangan lupa minum air dulu, Fakiah! ♡",
    "Rehat kejap, jangan lupa makan!",
    "Proud of you, Fakiah! ♡",
    "Dah lama kerja, minum air dulu!",
    "Coding again? Meow!",
    "Rehat kejap, human!",
    "Sikit lagi tu, intern kuat! 💪💜",
    "Kalau pening, tengok Luna dulu~ 🐾",
    "Surviving internship one kopi at a time ☕",
]

# 8 sweet notes for the "From Fakiah ♡" envelope viewer
FROM_FAKI_NOTES = [
    "A little note for me, from Luna ♡\n\nHi Fakiah! Remember that you are doing way better than you think.",
    "Take a deep breath, Fakiah ♡\n\nEven if a bug takes hours, every error brings you one step closer to fixing it.",
    "Hydration & Makan Reminder ♡\n\nJangan skip makan dan jangan lupa minum air kosong hari ni tau!",
    "Proud of You ♡\n\nShowing up every day during internship already makes you super strong. Luna bangga dengan Fakiah!",
    "Rest Is Productive Too ♡\n\nRehat kejap bila mata penat. Your brain needs cozy breaks to shine.",
    "Small Wins Matter ♡\n\nFinished one task? Fixed one typo? Survived a meeting? That counts! Celebrate it~",
    "You're Never Coding Alone ♡\n\nWhenever stress hits, just click Luna for pastel hearts and a quick smile.",
    "With Love, Luna ♡\n\nThank you for being my favorite human, Fakiah. Let's survive & thrive together! 🐾",
]

FEED_MESSAGES = [
    "Yummy! Thank you~ 💜",
    "Sedapnya! Meow! 🐟",
    "Nom nom nom~ ✨",
    "Macam ni baru ada tenaga nak teman coding! 🐾",
]

PET_MESSAGES = [
    "Purrrrr~ 💜",
    "Hehe that tickles! ✨",
    "Stress hilang sikit tak? 🐾",
    "Sayang human jugak~ 💜",
    "Headpat diterima! Semangat balik okay! ✨",
]

PLAY_MESSAGES = [
    "Wheee! Again, again! ✨",
    "Got the yarn! Meow! 🧶",
    "So fun! Purr~ 💜",
    "Zoomies time!! Lupa jap pasal bug~ 🐾",
]

SLEEP_MESSAGES = [
    "Zzz... cozy nap time~ 🌙",
    "Power nap jap, jangan kacau~ 💜",
    "Dreaming of pastel fish & zero bugs... 🐟",
]

SAD_MESSAGES = [
    "Meow... I miss you 🥺",
    "Lapar sikit lah human...",
    "Sibuk sangat ke? Bagi headpat sikit~ 💜",
]

BREAK_REMINDER_MESSAGES = [
    "Rehat kejap, human! Look away from the screen for 20s 💜",
    "Break time! Regangkan bahu sikit, jangan bongkok~ ✨",
    "Jangan stress sangat tau! Time for a short break 🐾",
]

HYDRATION_REMINDER_MESSAGES = [
    "Minum air dulu! Stay hydrated, human~ 💧💜",
    "Hydration check! Air kosong tau, bukan kopi je ✨",
    "Meow! Water break time~ 💧🐾",
]

# Internship Survival Mode Dialogues
OVERTIME_MESSAGES = [
    "Eh dah lebih jam kerja ni! Balik la human, esok sambung! 😭💜",
    "Overtime lagi?! Boss bagi bonus tak ni? 👀🐾",
    "Laptop tu pun penat, tutup la kejap human! 🌙",
    "Weh dah OT! Pergi makan & rehat, intern pun manusia tau! 💜",
    "Warning: Intern battery at 5%! Clock out laaa~ 🔋✨",
]

POMODORO_WORK_START_MESSAGES = [
    "Pomodoro start! 25 minit fokus, no TikTok tau~ 🍅💜",
    "Focus mode ON! Luna jaga tepi ni~ 💻✨",
]

POMODORO_BREAK_START_MESSAGES = [
    "25 minit settle! Rehat 5 minit dulu, stretch badan~ 🍅💜",
    "Yay! Break 5 minit! Minum air & jauhkan mata dari skrin ✨",
]

POMODORO_BREAK_END_MESSAGES = [
    "Break habis! Ready untuk round seterusnya? Semangat! 💪💜",
    "Jom sambung sikit lagi, you got this! 🐾",
]

WORK_FINISH_MESSAGES = [
    "Yay!! Kerja hari ni settle! Proud of you, intern! 🎉💜",
    "Clock out berjaya! Survival streak naik, jom rehat~ ✨🐾",
    "Done for today! Esok kita fight lagi, meow! 💜",
]

PAYDAY_MESSAGES = [
    "GAJI / ELAUN MASUK HARI NI!! Treat yourself sikit tau! 💸💜",
    "Payday is here!! Jangan habis sehari je hehe~ ✨🧋",
]

# Daily Mood Options & Luna's supportive responses
MOOD_OPTIONS = [
    {"id": "thriving", "label": "Thriving", "icon": "😄", "reply": "Mantap!! Keep that energy going, superstar! ✨💜"},
    {"id": "okay", "label": "Okay", "icon": "🙂", "reply": "Steady je~ Slow and steady wins the internship! 🐾"},
    {"id": "sleepy", "label": "Sleepy", "icon": "😴", "reply": "Ngantuk ke? Minum air & stretch sikit, jangan tertidur depan PC! ☕💜"},
    {"id": "stressed", "label": "Stressed", "icon": "😵‍💫", "reply": "Jangan stress sangat tau! Klik Luna banyak-banyak untuk healing 💜"},
    {"id": "bug_crisis", "label": "Bug Crisis", "icon": "😭", "reply": "Another bug? We can fix it! Cuba check typo & console log dulu~ 🐛💜"},
]

# Unlockable Accessories (for the cat)
ACCESSORIES = [
    {
        "id": "none",
        "name": "Natural Cat",
        "description": "Just pure pastel fluff!",
        "unlock_at": 0,
        "icon": "🐾",
    },
    {
        "id": "ribbon",
        "name": "Pastel Ribbon",
        "description": "A sweet lilac-pink bow on the ear.",
        "unlock_at": 3,
        "icon": "🎀",
    },
    {
        "id": "flower",
        "name": "Lavender Blossom",
        "description": "A tiny cozy flower clipped behind the ear.",
        "unlock_at": 6,
        "icon": "🌸",
    },
    {
        "id": "glasses",
        "name": "Cozy Glasses",
        "description": "Round lavender glasses for coding sessions.",
        "unlock_at": 10,
        "icon": "👓",
    },
    {
        "id": "wizard_hat",
        "name": "Starlight Hat",
        "description": "A magical pastel witch hat with a golden star.",
        "unlock_at": 15,
        "icon": "🧙",
    },
    {
        "id": "crown",
        "name": "Royal Crown",
        "description": "A tiny golden crown for the cutest desktop royalty.",
        "unlock_at": 22,
        "icon": "👑",
    },
    {"id": "lavender_bow", "name": "Lavender Ribbon", "description": "A lavender bow clipped to Luna's ear.", "unlock_at": 27, "icon": "🎀"},
    {"id": "flower_crown", "name": "Flower Crown", "description": "A little crown of lavender blossoms.", "unlock_at": 32, "icon": "🌸"},
    {"id": "graduation_cap", "name": "Graduation Cap", "description": "A purple cap with a gold tassel.", "unlock_at": 38, "icon": "🎓"},
    {"id": "headphones", "name": "Developer Headphones", "description": "Lavender headphones for quiet focus.", "unlock_at": 45, "icon": "🎧"},
    {"id": "star_glasses", "name": "Star Glasses", "description": "Gold stars over Luna's sparkling eyes.", "unlock_at": 55, "icon": "⭐"},
]

# Mini Achievements for Internship Survival Mode
ACHIEVEMENTS = [
    {"id": "first_friend", "name": "First Friend", "description": "Pet Luna for the first time.", "icon": "♡"},
    {"id": "focus_queen", "name": "Focus Queen", "description": "Finish five focus sessions.", "icon": "★"},
    {"id": "coding_princess", "name": "Coding Princess", "description": "Finish ten focus sessions.", "icon": "♛"},
    {"id": "hydration_hero", "name": "Hydration Hero", "description": "Reach five hydration reminders.", "icon": "💧"},
    {"id": "task_master", "name": "Task Master", "description": "Complete five tasks.", "icon": "★"},
    {"id": "internship_survivor", "name": "Internship Survivor", "description": "Reach a three-day survival streak.", "icon": "★"},
    {
        "id": "bug_slayer",
        "name": "Bug Slayer",
        "description": "Complete 1 Pomodoro focus session.",
        "icon": "🐛",
    },
    {
        "id": "deadline_survivor",
        "name": "Deadline Survivor",
        "description": "Finish your first daily work session.",
        "icon": "⏳",
    },
    {
        "id": "database_warrior",
        "name": "Database Warrior",
        "description": "Log 3 daily moods or complete 3 Pomodoros.",
        "icon": "🗄️",
    },
    {
        "id": "intern_legend",
        "name": "Intern Legend",
        "description": "Reach a 7-day survival streak (or finish 5 work sessions).",
        "icon": "👑",
    },
    {
        "id": "stress_buster",
        "name": "Stress Buster",
        "description": "Pet Luna 10 times for stress relief hearts.",
        "icon": "💜",
    },
    {
        "id": "overtime_warrior",
        "name": "Overtime Warrior",
        "description": "Trigger overtime detection during a work session.",
        "icon": "🌙",
    },
]

# Default settings & pet configuration
DEFAULT_PET_NAME = "Luna"
DEFAULT_BREAK_MINUTES = 45
DEFAULT_HYDRATION_MINUTES = 30
DEFAULT_WORK_HOURS_LIMIT = 8.0
DEFAULT_PAYDAY_DAY = 28

DEFAULT_SCHEDULED_MESSAGES = [
    {"time": "09:00", "message": "Selamat pagi, Fakiah! Jom mulakan hari dengan semangat~ ☀️💜", "enabled": True},
    {"time": "13:00", "message": "Dah tengah hari! Pergi lunch & rehat kejap, Fakiah~ 🍱💜", "enabled": True},
    {"time": "17:30", "message": "Dah nak habis waktu kerja! Jangan lupa save kerja tau~ ✨🐾", "enabled": True},
    {"time": "22:30", "message": "Dah lewat malam ni, Fakiah! Rehat & tidur cukup-cukup~ 🌙💜", "enabled": True},
]
POMODORO_FOCUS_MINUTES = 25
POMODORO_BREAK_MINUTES = 5

# Compact & crisp desktop cat size (32 * 4 = 128x128 px canvas)
SPRITE_LOGICAL_SIZE = 32
SPRITE_SCALE = 4
