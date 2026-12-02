from flask import Flask, request, jsonify, render_template_string
import random
import re
import time
import requests

app = Flask(__name__)

PAGE = r"""
<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>صيّاد رباعيات تيك توك</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#10131b;color:#f4f5f8;font-family:Arial,sans-serif}
main{max-width:850px;margin:24px auto;padding:16px}.panel{background:#1b2030;border:1px solid #30384d;border-radius:18px;padding:20px}
h1{font-size:24px;margin:0 0 10px}.muted{color:#aeb7ca;line-height:1.7}.controls{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0}
input,select,button{border:0;border-radius:10px;padding:13px;font-size:15px}
input,select{background:#0f1420;color:white;border:1px solid #3a435a;flex:1;min-width:115px}
button{background:#7c5cff;color:white;font-weight:bold;cursor:pointer}
button:disabled{opacity:.55;cursor:wait}
#results{display:grid;grid-template-columns:repeat(auto-fill,minmax(155px,1fr));gap:9px;margin-top:16px}
.item{background:#111725;border:1px solid #30384d;border-radius:12px;padding:12px;display:flex;align-items:center;justify-content:space-between;gap:7px}
.name{font-family:monospace;font-size:18px;direction:ltr}.status{font-size:12px;padding:6px 8px;border-radius:20px;white-space:nowrap}
.exists{background:#482128;color:#ff9ca8}.maybe{background:#40351b;color:#ffd778}.unknown{background:#30384d;color:#c5cde0}
.small{font-size:12px;color:#9da8bd;line-height:1.7;margin-top:14px}
.progress{height:7px;background:#30384d;border-radius:9px;overflow:hidden}#bar{height:100%;width:0;background:#8b75ff;transition:width .2s}
</style></head>
<body><main><section class="panel">
<h1>🎯 صيّاد رباعيات تيك توك</h1>
<p class="muted">ينشئ أسماء من 4 خانات ويفحص مؤشرات صفحة الحساب العامة. النتائج غير المؤكدة لا تُعرض على أنها متاحة.</p>
<div class="controls">
<select id="mix">
<option value="both">حروف وأرقام (مع حرف واحد على الأقل)</option>
<option value="letters">حروف فقط</option>
</select>
<input id="count" type="number" min="1" max="50" value="10" aria-label="عدد النتائج">
<button id="go">ابدأ الصيد</button>
</div>
<div class="controls">
<input id="custom" maxlength="4" placeholder="يوزر رباعي (حرف واحد على الأقل)">
<button id="check">افحص</button>
</div>
<div class="progress"><div id="bar"></div></div>
<div id="message" class="small">جاهز للصيد.</div><div id="results"></div>
<p class="small">تنبيه: الفحص العام لا يثبت توفر الاسم. «غير محسوم» تعني أن صفحة تيك توك لم تعطِ دليلاً كافياً، ولا تعني أنه متاح. التأكيد النهائي يكون بمحاولة تغيير اسم المستخدم داخل تيك توك. يجب أن يحتوي الاسم الرباعي على حرف إنجليزي واحد على الأقل.</p>
</section></main>
<script>
const results=document.getElementById('results'),msg=document.getElementById('message'),bar=document.getElementById('bar');
const go=document.getElementById('go'),check=document.getElementById('check');
function addCard(x){
 const c=document.createElement('div');c.className='item';
 const n=document.createElement('span');n.className='name';n.textContent=x.username;
 const s=document.createElement('span');s.className='status';
 s.classList.add(x.status==='الحساب موجود'?'exists':'unknown');
 s.textContent=x.status;
 const b=document.createElement('button');b.textContent='نسخ';b.style.padding='6px 8px';b.style.fontSize='12px';b.onclick=()=>navigator.clipboard?.writeText(x.username);
 c.append(n,s,b);results.append(c)
}
async function run(names){
 results.innerHTML='';bar.style.width='0%';go.disabled=true;check.disabled=true;
 try {
  for(let i=0;i<names.length;i++){
   msg.textContent=`جاري فحص ${i+1} من ${names.length}...`;
   try{
    const r=await fetch('/check?username='+encodeURIComponent(names[i]));
    const data=await r.json();addCard(data);
   } catch(e){addCard({username:names[i],status:'تعذّر التحقق'})}
   bar.style.width=((i+1)/names.length*100)+'%';
   if(i<names.length-1) await new Promise(resolve=>setTimeout(resolve,900));
  }
  msg.textContent='انتهى الفحص. افحص الأسماء المرشحة داخل تطبيق تيك توك للتأكيد.';
 } finally {go.disabled=false;check.disabled=false;}
}
go.onclick=async()=>{
 const count=Math.max(1,Math.min(50,Number(document.getElementById('count').value)||10));
 document.getElementById('count').value=count;
 const mix=document.getElementById('mix').value;
 const d=await(await fetch(`/generate?count=${count}&mix=${mix}`)).json();run(d.usernames);
};
check.onclick=()=>{
 const v=document.getElementById('custom').value.trim().toLowerCase();
 if(!/^(?=.*[a-z])[a-z0-9]{4}$/.test(v)){msg.textContent='اكتب 4 خانات، ويجب أن يحتوي الاسم على حرف إنجليزي واحد على الأقل.';return}
 run([v]);
};
</script></body></html>
"""

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.get("/generate")
def generate():
    try:
        count = max(1, min(50, int(request.args.get("count", 10))))
    except (TypeError, ValueError):
        count = 10
    mix = request.args.get("mix", "both")
    letters = "abcdefghijklmnopqrstuvwxyz"
    digits = "0123456789"
    pool = letters if mix == "letters" else letters + digits
    names = set()
    while len(names) < count:
        if mix == "letters":
            candidate = "".join(random.choice(letters) for _ in range(4))
        else:
            # Require at least one letter; digits may fill the remaining positions.
            candidate = random.choice(letters) + "".join(random.choice(pool) for _ in range(3))
            candidate = "".join(random.sample(candidate, len(candidate)))
        names.add(candidate)
    return jsonify(usernames=list(names))

def classify_profile_response(response, username):
    """
    Conservative classification:
    - Only call it existing when TikTok's returned page contains an exact
      uniqueId match.
    - A 404, empty page, challenge page, or missing payload is NOT proof
      that a username is available.
    """
    body = response.text or ""
    escaped = re.escape(username)

    if response.status_code in (401, 403, 404, 429) or response.status_code >= 500:
        return "تعذّر التحقق"

    patterns = [
        rf'"uniqueId"\s*:\s*"{escaped}"',
        rf'"unique_id"\s*:\s*"{escaped}"',
        rf'"uniqueid"\s*:\s*"{escaped}"',
    ]
    if any(re.search(pattern, body, re.IGNORECASE) for pattern in patterns):
        return "الحساب موجود"

    # Never infer availability from missing profile HTML.
    return "غير محسوم — افحص داخل التطبيق"

@app.get("/check")
def check():
    username = request.args.get("username", "").lower().strip()
    if not re.fullmatch(r"(?=.*[a-z])[a-z0-9]{4}", username):
        return jsonify(username=username, status="تعذّر التحقق"), 400

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        # Retry only transient server/network failures; do not retry access blocks or rate limits.
        response = None
        for attempt in range(2):
            try:
                response = requests.get(
                    f"https://www.tiktok.com/@{username}",
                    headers=headers,
                    timeout=10,
                    allow_redirects=True,
                )
                if response.status_code >= 500 and attempt == 0:
                    time.sleep(1)
                    continue
                break
            except requests.Timeout:
                if attempt == 0:
                    time.sleep(1)
                    continue
                raise

        status = classify_profile_response(response, username)
        return jsonify(username=username, status=status)
    except requests.RequestException:
        return jsonify(username=username, status="تعذّر التحقق")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
