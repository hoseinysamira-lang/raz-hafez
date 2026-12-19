# -*- coding: utf-8 -*-
"""راز حافظ | Python 3.9+ | python raz_hafez_final.py
Online source: https://github.com/ganjoor/ganjoor-data
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import json, random, os, threading

BASE = 'https://raw.githubusercontent.com/ganjoor/ganjoor-data/main/poets/hafez/ghazal/sh{}.json'
CACHE = Path(__file__).resolve().parent / 'hafez_cache'
# A complete offline sample; all other poems are fetched on demand.
SEED = {'id': 1, 'poem': '''الا یا ایها الساقی ادر کاسا و ناولها
که عشق آسان نمود اول ولی افتاد مشکل‌ها
به بوی نافه‌ای کاخر صبا زآن طره بگشاید
ز تاب جعد مشکینش چه خون افتاد در دل‌ها
مرا در منزل جانان چه امن عیش چون هر دم
جرس فریاد می‌دارد که بربندید محمل‌ها
به می سجاده رنگین کن گرت پیر مغان گوید
که سالک بی‌خبر نبود ز راه و رسم منزل‌ها
شب تاریک و بیم موج و گردابی چنین هایل
کجا دانند حال ما سبک‌باران ساحل‌ها
همه کارم ز خودکامی به بدنامی کشید آخر
نهان کی ماند آن رازی کز او سازند محفل‌ها
حضوری گر همی خواهی از او غایب مشو حافظ
متی ما تلق من تهوی دع الدنیا و اهملها''', 'meaning': 'حافظ از دشواری‌های راه عشق و لزوم پایداری در آن می‌گوید. در راه خواسته‌ات با آگاهی و صبوری قدم بردار.'}

# تعبیرهای نمادین: انتخاب بر اساس کلیدواژه‌های خلاصه ادبی گنجور
THEMES = [
    (("عشق", "عاشق", "معشوق", "محبت", "مهر"), "در نیت تو نشانی از مهر و دلبستگی دیده می‌شود. با صداقت و مهربانی پیش برو و برای رسیدن به خواسته‌ات شتاب نکن."),
    (("صبر", "شکیب", "تحمل", "پایداری", "استقامت"), "راه نیتت ممکن است با دشواری همراه باشد. صبور بمان و با امید و پشتکار قدم بردار."),
    (("امید", "نوید", "مژده", "بشارت", "گشایش"), "نشانه‌ای از امید و گشایش در این فال دیده می‌شود. دل قوی دار و فرصت‌های پیش رو را از دست نده."),
    (("جدایی", "فراق", "دوری", "هجر", "دلتنگ"), "اگر از دوری یا انتظار خسته شده‌ای، امیدت را نگه دار. با آرامش و صبر برای نزدیک شدن به خواسته‌ات تلاش کن."),
    (("رند", "ریا", "زاهد", "واعظ", "تزویر"), "در راه نیتت فریب ظاهر و حرف دیگران را نخور. با صداقت، آگاهی و دوری از ریا تصمیم بگیر."),
    (("توبه", "گناه", "بخشش", "آمرزش", "رحمت"), "فرصت بازنگری و شروعی تازه را غنیمت بدان. اگر اشتباهی کرده‌ای، برای جبران قدم بردار و ناامید نشو."),
    (("بهار", "گل", "بلبل", "شادی", "طرب", "خوشی"), "فال تو یادآور شادی و تازگی است. با دلی روشن به فرصت‌های تازه نگاه کن و قدر لحظه‌های خوب را بدان."),
    (("سفر", "راه", "منزل", "مقصد", "رهرو"), "برای رسیدن به نیتت باید راه را با دقت انتخاب کنی. قدم‌به‌قدم پیش برو و از تجربه دیگران بهره بگیر."),
    (("غم", "اندوه", "رنج", "درد", "ماتم"), "اگر این روزها دلت نگران است، خودت را نباز. دشواری‌ها را با صبر و امید پشت سر بگذار و از یاری دیگران غافل نشو."),
    (("دوست", "یار", "وفا", "رفیق"), "در نیت تو همراهی و دوستی اهمیت دارد. با وفاداری و خوش‌رفتاری دل‌ها را به دست آور و از مشورت با فردی قابل اعتماد بهره ببر."),
    (("دنیا", "مال", "ثروت", "زر", "طمع"), "در پی خواسته‌ات باش، اما دل‌بسته ظاهر و سود زودگذر نشو. با قناعت و سنجیدگی تصمیم بگیر."),
    (("عقل", "خرد", "پیر", "پند", "نصیحت"), "پیش از تصمیمی مهم، با خرد و تجربه مشورت کن. راهنمایی فردی دانا می‌تواند به روشن شدن مسیرت کمک کند."),
]
def fortune_meaning(poem, summary):
    # Only the source summary is used to avoid matching unrelated verses.
    text = summary or ''
    scores = [sum(text.count(word) for word in words) for words, _ in THEMES]
    if max(scores, default=0):
        return THEMES[scores.index(max(scores))][1]
    return "این فال تو را به اندیشیدن در نیتت دعوت می‌کند. با آرامش و صداقت تصمیم بگیر و برای رسیدن به خواسته‌ات قدمی سنجیده بردار."


lock = threading.Lock()
def load_poem(n):
    if n == 1: return dict(SEED, meaning=fortune_meaning(SEED['poem'], SEED['meaning']))
    file = CACHE / (str(n)+'.json')
    try:
        data = json.loads(file.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        req = Request(BASE.format(n), headers={'User-Agent':'RazHafez/1.0'})
        with urlopen(req, timeout=15) as response:
            data = json.load(response)
        if data.get('FullUrl') != '/hafez/ghazal/sh'+str(n):
            raise ValueError('Unexpected poem')
        try:
            CACHE.mkdir(exist_ok=True)
            with lock: file.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        except OSError: pass
    poem = next(s['PlainText'] for s in data['Sections'] if s.get('SectionType') == 'WholePoem')
    meaning = (data.get('PoemSummary') or '').strip()
    return {'id':n, 'poem':poem, 'meaning':fortune_meaning(poem, meaning)}

PAGE = r'''<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>راز حافظ | فال یلدا</title><style>
*{box-sizing:border-box}body{margin:0;background-color:#210d20;background-image:radial-gradient(ellipse at 50% 0%,#813044 0%,transparent 55%),repeating-linear-gradient(45deg,#ffffff06 0 1px,transparent 1px 24px);color:#fff3dc;font-family:Tahoma,Arial,sans-serif;min-height:100vh;padding:18px 10px;display:grid;place-items:center}main{width:min(100%,620px);border:1px solid #d5ab68;border-radius:26px;padding:20px;background:linear-gradient(155deg,#641c35,#301426 55%,#173b35);box-shadow:0 12px 40px #100710aa}header{text-align:center;border-bottom:1px solid #b98c57;padding-bottom:14px}h1{color:#ffda8b;font-size:clamp(32px,8vw,48px);margin:0}p{line-height:1.9;margin:6px 0}.art{width:100%;height:100px}.sub{color:#f3c9b0;font-size:14px}.chat{display:flex;flex-direction:column;gap:12px;margin:16px 0;max-height:52vh;overflow:auto;scrollbar-width:thin}.msg{padding:12px 15px;border-radius:16px;background:#ffffff13;line-height:2;white-space:pre-line;overflow-wrap:anywhere;border:1px solid #ffffff20}.poem{background:#f8e9c9;color:#472237;border:1px solid #d9b36b;text-align:center;font-size:18px}.meaning{background:#173f39;color:#fff1ce}.controls{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:12px}button{font:inherit;font-weight:bold;cursor:pointer;border:1px solid #d5ab68;border-radius:13px;padding:12px 8px;min-height:46px;color:#ffe4a8;background:#482239}button.primary{background:#e8bc70;color:#301323;grid-column:1/-1}button:disabled{opacity:.55;cursor:wait}input{width:100%;padding:12px;border:1px solid #c99c68;border-radius:12px;background:#fff8e9;color:#351c2b;font:inherit;text-align:right}footer{font-size:12px;color:#d9bcae;margin-top:16px;line-height:1.8;text-align:center}.step{color:#f5ce85;font-size:14px;text-align:center;margin:10px 0}[hidden]{display:none!important}a{color:#ffda8b}button:focus-visible,input:focus-visible{outline:3px solid white;outline-offset:2px}
</style></head><body><main><header><svg class="art" viewBox="0 0 360 100" role="img" aria-label="کتاب و انار یلدا"><g stroke="#e9bb73" stroke-width="2"><path d="M118 36 Q149 23 180 42 Q211 23 242 36 L242 78 Q211 68 180 88 Q149 68 118 78Z" fill="#8b3b4a"/><path d="M125 30 Q153 21 180 39 Q207 21 235 30 L235 70 Q205 62 180 81 Q155 62 125 70Z" fill="#f5dfb4"/><path d="M180 39v42 M135 40q20-4 36 8m-36 1q20-4 36 8m18-9q16-12 36-8m-36 17q16-12 36-8" fill="none"/><path d="M65 47l-7-10 11 3 6-10 5 10 11-3-7 11c30 17 18 42-9 42S35 65 65 47Z M275 47l-7-10 11 3 6-10 5 10 11-3-7 11c30 17 18 42-9 42s-40-26-10-42Z" fill="#a52243"/><path d="M30 50 Q90 10 140 50 M220 50 Q270 10 330 50" fill="none"/></g></svg><h1>راز حافظ</h1><p class="sub">فال حافظ • ویژه شب یلدا</p></header>
<div class="chat" id="chat" aria-live="polite"></div><section id="start"><p class="step">مرحله ۱ | شروع گفت‌وگو</p><input id="name" maxlength="40" placeholder="نام شما (اختیاری)" aria-label="نام شما"><div class="controls"><button class="primary" id="begin">🌹 شروع فال حافظ</button><button id="guide">راهنمای فال</button><button id="clear">پاک کردن نام</button></div><p id="help" hidden>نامت را بنویس یا بدون نام شروع کن. نیت کن و دکمه فال بگیر را بزن. برای فال تازه از دکمه فال دوباره استفاده کن.</p></section>
<section id="actions" hidden><p class="step" id="step">مرحله ۲ | نیت کن</p><div class="controls"><button class="primary" id="draw">✨ نیت کردم، فال بگیر</button><button class="primary" id="again" hidden>🔄 فال دوباره</button><button id="home">🏠 بازگشت به آغاز</button></div></section>
<footer>متن غزل: <a href="https://ganjoor.net/hafez" target="_blank" rel="noopener">گنجور</a> | تعبیر، پیش‌بینی قطعی آینده نیست.</footer></main>
<script>
const $=id=>document.getElementById(id);let used=new Set(),busy=false;
function msg(t,cls=''){let d=document.createElement('div');d.className='msg '+cls;d.textContent=t;$('chat').appendChild(d);$('chat').scrollTop=$('chat').scrollHeight;}
function welcome(){$('chat').replaceChildren();msg('سلام! به راز حافظ خوش آمدی. 🌹');}
welcome();$('guide').onclick=()=>{$('help').hidden=!$('help').hidden;};$('clear').onclick=()=>{$('name').value='';$('name').focus();};
$('begin').onclick=()=>{let name=$('name').value.trim();$('start').hidden=true;$('actions').hidden=false;$('help').hidden=true;$('draw').hidden=false;$('again').hidden=true;$('step').textContent='مرحله ۲ | نیت کن';msg((name?name+' عزیز، ':'')+'چشم‌هایت را ببند، نیت کن و وقتی آماده شدی فال بگیر.');};
$('draw').onclick=async()=>{if(busy)return;busy=true;$('draw').disabled=true;$('home').disabled=true;$('step').textContent='در حال دریافت غزل...';try{let r=await fetch('/fal?used='+[...used].join(','));if(!r.ok)throw Error();let f=await r.json();used.add(f.id);msg('نیت کردم 🌿','user');msg('غزل شماره '+f.id+'\n\n'+f.poem,'poem');msg('تعبیر نمادین فال شما:\n'+f.meaning,'meaning');$('draw').hidden=true;$('again').hidden=false;$('step').textContent='مرحله ۳ | فال تو آماده است';}catch(e){msg('دریافت غزل ممکن نشد. اینترنت را بررسی کن و دوباره تلاش کن.');$('step').textContent='مرحله ۲ | نیت کن';}finally{busy=false;$('draw').disabled=false;$('home').disabled=false;}};
$('again').onclick=()=>{if(used.size>=495)used.clear();msg('برای فال تازه دوباره نیت کن. 🌿');$('draw').hidden=false;$('again').hidden=true;$('step').textContent='مرحله ۲ | نیت کن';};
$('home').onclick=()=>{$('actions').hidden=true;$('start').hidden=false;$('help').hidden=true;welcome();};
</script></body></html>'''
class Handler(BaseHTTPRequestHandler):
    def send(self, status, content, typ):
        body = content.encode('utf-8')
        self.send_response(status); self.send_header('Content-Type',typ+'; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u=urlparse(self.path)
        if u.path=='/': return self.send(200,PAGE,'text/html')
        if u.path!='/fal': return self.send(404,'Not found','text/plain')
        raw=parse_qs(u.query).get('used',[''])[0]
        if len(raw)>2500: return self.send(400,'Bad request','text/plain')
        used={int(x) for x in raw.split(',') if x.isdigit() and len(x)<=3}
        choices=list(set(range(1,496))-used)
        if not choices: choices=list(range(1,496))
        n=random.choice(choices)
        try: result=load_poem(n)
        except Exception:
            return self.send(503,json.dumps({'error':'source unavailable'}),'application/json')
        self.send(200,json.dumps(result,ensure_ascii=False),'application/json')
if __name__=='__main__':
    port=int(os.environ.get('PORT','8000'))
    print('Raz Hafez: http://localhost:'+str(port),flush=True)
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
