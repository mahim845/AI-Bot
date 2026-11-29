"""
Game content banks for BMT ULTIMATE AI (questions, words, riddles).

All content is bilingual (English / Bangla) so the bot can serve both
languages without external dependencies.
"""

from __future__ import annotations

QUIZ_QUESTIONS: list[dict] = [
    {
        "q_en": "Which planet is known as the Red Planet?",
        "q_bn": "লাল গ্রহ হিসেবে পরিচিত কোন গ্রহ?",
        "o_en": ["Venus", "Mars", "Jupiter", "Mercury"],
        "o_bn": ["বেনাস", "মঙ্গল", "বৃহস্পতি", "বুধ"],
        "a": 1,
    },
    {
        "q_en": "What is the capital of Bangladesh?",
        "q_bn": "বাংলাদেশের রাজধানী কী?",
        "o_en": ["Dhaka", "Chittagong", "Sylhet", "Khulna"],
        "o_bn": ["ঢাকা", "চট্টগ্রাম", "সিলেট", "খুলনা"],
        "a": 0,
    },
    {
        "q_en": "Who wrote the novel 'Gitanjali'?",
        "q_bn": "'গীতাঞ্জলি' কবিতাগ্রন্থের রচয়িতা কে?",
        "o_en": ["Rabindranath Tagore", "Kazi Nazrul Islam", "Satyajit Ray", "Jasimuddin"],
        "o_bn": ["রবীন্দ্রনাথ ঠাকুর", "কাজী নজরুল ইসলাম", "সত্যজিৎ রায়", "জসিমউদ্দীন"],
        "a": 0,
    },
    {
        "q_en": "How many bits are in a byte?",
        "q_bn": "এক বাইটে কত বিট থাকে?",
        "o_en": ["4", "8", "16", "32"],
        "o_bn": ["৪", "৮", "১৬", "৩২"],
        "a": 1,
    },
    {
        "q_en": "Which is the largest ocean on Earth?",
        "q_bn": "পৃথিবীর বৃহত্তম মহাসাগর কোনটি?",
        "o_en": ["Atlantic", "Indian", "Arctic", "Pacific"],
        "o_bn": ["আটলান্টিক", "ভারতীয়", "আর্কটিক", "প্রশান্ত"],
        "a": 3,
    },
    {
        "q_en": "What does CPU stand for?",
        "q_bn": "CPU-এর পূর্ণরূপ কী?",
        "o_en": [
            "Central Processing Unit",
            "Central Program Unit",
            "Computer Personal Unit",
            "Central Power Unit",
        ],
        "o_bn": [
            "সেন্ট্রাল প্রসেসিং ইউনিট",
            "সেন্ট্রাল প্রোগ্রাম ইউনিট",
            "কম্পিউটার পার্সোনাল ইউনিট",
            "সেন্ট্রাল পাওয়ার ইউনিট",
        ],
        "a": 0,
    },
    {
        "q_en": "Which river flows through Egypt?",
        "q_bn": "মিশরের মধ্য দিয়ে কোন নদী প্রবাহিত?",
        "o_en": ["Amazon", "Nile", "Ganges", "Danube"],
        "o_bn": ["আমাজন", "নীল", "গঙ্গা", "ডানুব"],
        "a": 1,
    },
    {
        "q_en": "Who invented the telephone?",
        "q_bn": "টেলিফোন কে আবিষ্কার করেছেন?",
        "o_en": ["Thomas Edison", "Alexander Graham Bell", "Nikola Tesla", "Marie Curie"],
        "o_bn": ["থমাস এডিসন", "আলেকজান্ডার গ্রাহাম বেল", "নিকোলা টেসলা", "মারি কুরি"],
        "a": 1,
    },
    {
        "q_en": "Which gas do plants absorb for photosynthesis?",
        "q_bn": "সালোকসংশ্লেষণে গাছরা কোন গ্যাস শোষণ করে?",
        "o_en": ["Oxygen", "Carbon dioxide", "Nitrogen", "Hydrogen"],
        "o_bn": ["অক্সিজেন", "কার্বন ডাই-অক্সাইড", "নাইট্রোজেন", "হাইড্রোজেন"],
        "a": 1,
    },
    {
        "q_en": "How many continents are there?",
        "q_bn": "পৃথিবীতে কতটি মহাদেশ আছে?",
        "o_en": ["5", "6", "7", "8"],
        "o_bn": ["৫", "৬", "৭", "৮"],
        "a": 2,
    },
    {
        "q_en": "Which language is primarily spoken in Brazil?",
        "q_bn": "ব্রাজিলে প্রধানত কোন ভাষায় কথা হয়?",
        "o_en": ["Spanish", "Portuguese", "French", "Italian"],
        "o_bn": ["স্প্যানিশ", "পর্তুগিজ", "ফরাসি", "ইতালীয়"],
        "a": 1,
    },
    {
        "q_en": "What is the chemical symbol for gold?",
        "q_bn": "সোনার রাসায়নিক প্রতীক কী?",
        "o_en": ["Ag", "Au", "Gd", "Go"],
        "o_bn": ["Ag", "Au", "Gd", "Go"],
        "a": 1,
    },
    {
        "q_en": "Which programming language powers the Linux kernel?",
        "q_bn": "লিনাক্স কার্নেল কোন প্রোগ্রামিং ভাষায় লেখা?",
        "o_en": ["C", "Java", "Python", "Rust"],
        "o_bn": ["C", "Java", "Python", "Rust"],
        "a": 0,
    },
    {
        "q_en": "The Taj Mahal is located in which city?",
        "q_bn": "তাজমহল কোন শহরে অবস্থিত?",
        "o_en": ["Delhi", "Mumbai", "Agra", "Jaipur"],
        "o_bn": ["দিল্লি", "মুম্বাই", "আগ্রা", "জয়পুর"],
        "a": 2,
    },
    {
        "q_en": "Which data structure works on First-In-First-Out?",
        "q_bn": "কোন ডেটা স্ট্রাকচার FIFO নীতিতে কাজ করে?",
        "o_en": ["Stack", "Queue", "Tree", "Graph"],
        "o_bn": ["স্ট্যাক", "কিউ", "ট্রি", "গ্রাফ"],
        "a": 1,
    },
]

SCRAMBLE_WORDS: list[dict] = [
    {"en": "telegram", "bn": "টেলিগ্রাম"},
    {"en": "matrix", "bn": "ম্যাট্রিক্স"},
    {"en": "python", "bn": "পাইথন"},
    {"en": "keyboard", "bn": "কীবোর্ড"},
    {"en": "computer", "bn": "কম্পিউটার"},
    {"en": "internet", "bn": "ইন্টারনেট"},
    {"en": "database", "bn": "ডেটাবেস"},
    {"en": "network", "bn": "নেটওয়ার্ক"},
    {"en": "security", "bn": "সিকিউরিটি"},
    {"en": "tribunal", "bn": "ট্রিবুনাল"},
    {"en": "premium", "bn": "প্রিমিয়াম"},
    {"en": "realtime", "bn": "রিয়েলটাইম"},
    {"en": "developer", "bn": "ডেভেলপার"},
    {"en": "automation", "bn": "অটোমেশন"},
    {"en": "challenge", "bn": "চ্যালেঞ্জ"},
]

RIDDLES: list[dict] = [
    {
        "q_en": "I have keys but open no locks. What am I?",
        "q_bn": "আমার চাবি আছে কিন্তু কোনো তালা খুলি না। আমি কী?",
        "a_en": "piano",
        "a_bn": "পিয়ানো",
        "h_en": "It has 88 of them.",
        "h_bn": "এতে ৮৮টি আছে।",
    },
    {
        "q_en": "The more you take, the more you leave behind. What am I?",
        "q_bn": "যত বেশি নেবেন, তত বেশি পেছনে রেখে যাবেন। আমি কী?",
        "a_en": "footsteps",
        "a_bn": "পদক্ষেপ",
        "h_en": "You make them while walking.",
        "h_bn": "হাঁটার সময় আপনি এগুলি করেন।",
    },
    {
        "q_en": "I have a face and two hands but cannot see or move. What am I?",
        "q_bn": "আমার মুখ আছে আর দুটি হাত, কিন্তু দেখতে বা নড়তে পারি না। আমি কী?",
        "a_en": "clock",
        "a_bn": "ঘড়ি",
        "h_en": "It has two arms.",
        "h_bn": "এর দুটি বাহু আছে।",
    },
    {
        "q_en": "What has many teeth but cannot bite?",
        "q_bn": "অনেক দাঁত আছে কিন্তু কামড়াতে পারে না — কী?",
        "a_en": "comb",
        "a_bn": "চিরু",
        "h_en": "It is used on your hair.",
        "h_bn": "এটি চুলে ব্যবহার করা হয়।",
    },
    {
        "q_en": "What gets wetter the more it dries?",
        "q_bn": "যা শুকাতে থাকে তা আরও ভেজা হয় — কী?",
        "a_en": "towel",
        "a_bn": "তোয়ালে",
        "h_en": "You use it after a bath.",
        "h_bn": "গোসলের পরে এটি ব্যবহার করেন।",
    },
    {
        "q_en": "I am full of keys but open no doors. What am I?",
        "q_bn": "আমি চাবিতে ভর্তি কিন্তু কোনো দরজা খোলি না — কী?",
        "a_en": "keyboard",
        "a_bn": "কীবোর্ড",
        "h_en": "You type on it.",
        "h_bn": "আপনি এর উপর টাইপ করেন।",
    },
    {
        "q_en": "What can you catch but not throw?",
        "q_bn": "কী ধরতে পারেন কিন্তু ছুড়তে পারেন না?",
        "a_en": "cold",
        "a_bn": "ঠান্ডা",
        "h_en": "You caught a cold.",
        "h_bn": "আপনি ঠান্ডা ধরেছেন।",
    },
    {
        "q_en": "What goes up but never comes down?",
        "q_bn": "কী উপরে যায় কিন্তু কখনো নামে না?",
        "a_en": "age",
        "a_bn": "বয়স",
        "h_en": "It happens every birthday.",
        "h_bn": "প্রতি জন্মদিনে এটি ঘটে।",
    },
]

MATH_OPERATIONS = ("add", "sub", "mul")
