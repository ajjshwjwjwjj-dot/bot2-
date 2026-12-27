import os, json, time, base64, urllib.request
TOKEN = os.environ["BOT_TOKEN"]
GROQ = os.environ["GROQ_API_KEY"]
TG = f"https://api.telegram.org/bot{TOKEN}/"
def post(url, data, headers=None):
    h = {"Content-Type": "application/json"}
    if headers: h.update(headers)
    req = urllib.request.Request(url, data=json.dumps(data).encode(), headers=h)
    with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
def get(url):
    with urllib.request.urlopen(url, timeout=30) as r: return json.load(r)
def prices():
    try:
        btc = get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true")["bitcoin"]
        gold = get("https://api.gold-api.com/price/XAU")
        return f"البيتكوين: {btc['usd']}$ ({btc['usd_24h_change']:.2f}% خلال 24 ساعة)\nالذهب: {gold['price']}$ للأونصة"
    except Exception: return "ما كدرت أجيب الأسعار هسه."
def ask_ai(text, img=None):
    system = "انت بوت ذكي وسريع، جاوب باللهجة العراقية وبوضوح. انت خبير تحليل ذهب وبيتكوين وشارتات، ونبه ان التحليل مو ضمان ربح.\nالأسعار الحالية:\n" + prices()
    if img:
        content = [{"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}}]
        model = "meta-llama/llama-4-scout-17b-16e-instruct"
    else:
        content = text
        model = "openai/gpt-oss-120b"
    res = post("https://api.groq.com/openai/v1/chat/completions", {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}, {"Authorization": "Bearer " + GROQ})
    return res["choices"][0]["message"]["content"]
def send(chat, text):
    for i in range(0, len(text), 4000):
        post(TG + "sendMessage", {"chat_id": chat, "text": text[i:i+4000]})
offset = 0
print("Bot started")
while True:
    try:
        updates = post(TG + "getUpdates", {"offset": offset, "timeout": 30})["result"]
        for u in updates:
            offset = u["update_id"] + 1
            msg = u.get("message", {})
            chat = msg.get("chat", {}).get("id")
            if not chat: continue
            text = msg.get("text") or msg.get("caption") or "حلل هاي الصورة بالتفصيل"
            if text == "/start":
                send(chat, "هلا بيك! اسألني عن الذهب والبيتكوين، أو دز صورة وأحللها الك."); continue
            if text in ["/gold", "/btc", "/price"]:
                send(chat, prices()); continue
            post(TG + "sendChatAction", {"chat_id": chat, "action": "typing"})
            img = None
            if msg.get("photo"):
                fid = msg["photo"][-1]["file_id"]
                path = get(TG + f"getFile?file_id={fid}")["result"]["file_path"]
                with urllib.request.urlopen(f"https://api.telegram.org/file/bot{TOKEN}/{path}") as r:
                    img = base64.b64encode(r.read()).decode()
            send(chat, ask_ai(text, img))
    except Exception as e:
        print("Error:", e); time.sleep(3)
