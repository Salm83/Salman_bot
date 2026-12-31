#!/usr/bin/env python3
"""
আতিকুরের Telegram বট
কোনো লাইব্রেরি লাগবে না — শুধু Python 3 থাকলেই চলবে।

চালানোর আগে টোকেন বসাও:
    export TELEGRAM_BOT_TOKEN="তোমার_টোকেন"
    python3 bot.py
"""

import ast
import json
import operator
import os
import random
import sys
import time
import urllib.request
from datetime import datetime

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
API = f"https://api.telegram.org/bot{TOKEN}"

JOKES = [
    "শিক্ষক: বলো তো, পানিতে লেবু দিলে কী হয়?\nছাত্র: লেবু ভিজে যায়, স্যার! 😄",
    "ডাক্তার: আপনার চোখে সমস্যা আছে।\nরোগী: কীভাবে বুঝলেন?\nডাক্তার: আপনি দরজা দিয়ে না ঢুকে জানালা দিয়ে ঢুকেছেন! 😂",
    "এক লোক বাজারে গিয়ে বলল, 'ভাই, এক কেজি আলু দেন।'\nদোকানদার: 'ব্যাগ আনছেন?'\nলোক: 'না, আলুগুলোকে হেঁটে যেতে বলব!' 🤣",
]

HELP_TEXT = """আমি তোমার বট 🤖 এই কমান্ডগুলো ব্যবহার করতে পারো:

/start — শুরু করা
/help — এই তালিকা
/time — এখনকার সময়
/date — আজকের তারিখ
/calc 25*4+10 — হিসাব করা
/joke — একটা মজার কৌতুক
/echo তোমার লেখা — লেখাটা ফেরত পাঠাব

কমান্ড ছাড়া কিছু লিখলেও আমি উত্তর দেব।"""


def api_call(method, params):
    data = json.dumps(params).encode("utf-8")
    req = urllib.request.Request(
        f"{API}/{method}",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=40) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send(chat_id, text):
    api_call("sendMessage", {"chat_id": chat_id, "text": text})


# নিরাপদ হিসাব: শুধু সংখ্যা আর + - * / ( ) চলবে
OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def calc(expr):
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.operand))
        raise ValueError("bad expression")

    return ev(ast.parse(expr, mode="eval"))


def handle(chat_id, text, first_name):
    text = (text or "").strip()
    lower = text.lower()

    if lower.startswith("/start"):
        send(chat_id, f"হ্যালো {first_name}! 👋\n\n{HELP_TEXT}")
    elif lower.startswith("/help"):
        send(chat_id, HELP_TEXT)
    elif lower.startswith("/time"):
        send(chat_id, "🕐 এখন সময়: " + datetime.now().strftime("%I:%M:%S %p"))
    elif lower.startswith("/date"):
        send(chat_id, "📅 আজকের তারিখ: " + datetime.now().strftime("%d-%m-%Y"))
    elif lower.startswith("/calc"):
        expr = text[5:].strip()
        if not expr:
            send(chat_id, "হিসাবটা এভাবে লেখো: /calc 25*4+10")
            return
        try:
            result = calc(expr)
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            send(chat_id, f"🧮 {expr} = {result}")
        except Exception:
            send(chat_id, "হিসাবটা বুঝতে পারলাম না। উদাহরণ: /calc (50+30)/2")
    elif lower.startswith("/joke"):
        send(chat_id, random.choice(JOKES))
    elif lower.startswith("/echo"):
        rest = text[5:].strip()
        send(chat_id, rest if rest else "কিছু লেখো, যেমন: /echo হ্যালো")
    elif "হ্যালো" in text or "hello" in lower or "hi" in lower.split():
        send(chat_id, f"হ্যালো {first_name}! কেমন আছো? 😊 /help লিখলে আমার কাজের তালিকা দেখতে পাবে।")
    elif "ধন্যবাদ" in text or "thanks" in lower:
        send(chat_id, "তোমাকেও ধন্যবাদ! ❤️")
    else:
        send(chat_id, f"তুমি লিখলে: “{text}”\nআমি এখনো শিখছি — /help লিখে দেখো আমি কী কী পারি।")


def main():
    if not TOKEN:
        print("টোকেন পাওয়া যায়নি। আগে চালাও:")
        print('  export TELEGRAM_BOT_TOKEN="তোমার_টোকেন"')
        sys.exit(1)

    me = api_call("getMe", {})
    print("বট চালু হয়েছে:", me.get("result", {}).get("username"))

    offset = 0
    while True:
        try:
            updates = api_call(
                "getUpdates", {"offset": offset, "timeout": 30}
            ).get("result", [])
            for update in updates:
                offset = update["update_id"] + 1
                msg = update.get("message") or {}
                chat_id = (msg.get("chat") or {}).get("id")
                if chat_id is None:
                    continue
                first_name = (msg.get("from") or {}).get("first_name", "বন্ধু")
                handle(chat_id, msg.get("text", ""), first_name)
        except KeyboardInterrupt:
            print("\nবট বন্ধ করা হলো।")
            break
        except Exception as e:
            print("সমস্যা হয়েছে, আবার চেষ্টা করছি:", e)
            time.sleep(3)


if __name__ == "__main__":
    main()
