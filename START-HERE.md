# Orbit House Studio: shuru yahan se karein

Yeh folder ek chhota animation studio hai. Antigravity topic dhoondhta hai, script likhta hai aur quality check karta hai. Folder ka code characters draw karta hai, awaazein banata hai aur upload karta hai.

**Setup time:** pehli baar lagbhag 1.5-2 ghante, zyada tar YouTube login ki settings mein. Uske baad har episode ke liye ek line ka prompt.

## Kaun kya karta hai

| Kaam | Kaun |
|---|---|
| Competitor data, trending topics, topic chunna | Antigravity |
| Title, hook, script, facts ke sources | Antigravity |
| Awaaz, animation, lip-sync, captions, music, Shorts, thumbnail | Folder ka code (free, aapke computer par) |
| Quality score aur galtiyan theek karna | Antigravity + code ke gates |
| YouTube / Instagram / Facebook par upload | Code |
| Accounts banana, login, keys, public karne ka approval | **Aap** |

Characters aur awaaz har video mein same rahenge, kyunki dono `brand/cast.yaml` mein lock hain. AI video generator har clip mein chehra thoda badal deta hai; yahan aisa nahi hota.

## Step 1: Software

1. **Python 3.12** install karein: python.org. Windows par installer mein "Add python.exe to PATH" zaroor tick karein.
2. **Google Antigravity** install karein: antigravity.google.
3. Is ZIP ko extract karein, jaise `Documents/orbit-studio`. Antigravity mein yahi folder kholein aur "Trust" karein.

FFmpeg alag se install nahi karna; woh Step 2 mein aa jata hai.

## Step 2: Studio chalu karein

Antigravity ke terminal mein:

**Windows**
```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python studio.py setup
```

**Mac**
```
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python studio.py setup
```

`setup` lagbhag 120 MB ki voice files ek baar download karta hai. Ab demo banakar dekhein:

```
python studio.py make E000
```

`episodes/E000-demo/long.mp4` khul jaye to studio chal raha hai. Aakhir mein "QC NOT PASSED" aayega; yeh sahi hai, kyunki demo ka review nahi hua aur demo kabhi upload nahi hota.

## Step 3: Accounts banayein (yeh aapko khud karna hai)

1. Naya Gmail, 2-Step Verification ke saath.
2. Usi se YouTube channel. "Orbit House" sirf working title hai: pehle YouTube, Instagram, Facebook aur Google par dekh lein ki koi aur use to nahi kar raha. Naam badle to `config/channel.yaml` mein badal dein.
3. youtube.com/verify par phone verify karein. Iske bina custom thumbnail nahi lagta.
4. Instagram **professional** account aur ek Facebook **Page**, dono ko aapas mein link karein.

## Step 4: YouTube ko jodein

console.cloud.google.com par, naye Gmail se:

1. Naya project banayein: `orbit-studio`.
2. **APIs & Services > Library** mein do cheezein Enable karein: `YouTube Data API v3` aur `YouTube Analytics API`.
3. **Credentials > Create credentials > API key.** Key ko sirf YouTube Data API v3 tak restrict karein. `.env.example` ki copy banakar naam `.env` rakhein aur key `YOUTUBE_API_KEY=` ke aage daalein.
4. **Google Auth Platform** (OAuth consent) mein app banayein: External, aur apna Gmail test user mein daalein.
5. **Clients > Create client > Desktop app.** JSON download karke `secrets/client_secret.json` naam se rakhein.
6. Terminal mein `python studio.py login-youtube`. Browser khulega; **naya channel** hi chunein, Ganit Kaksha nahi. "Google hasn't verified this app" aayega, kyunki app aapne khud banayi hai.
7. `python studio.py doctor` se check karein.

**7 din wali problem:** app "Testing" mode mein ho to login har 7 din mein expire hota hai. Isse bachne ke liye **Audience > Publish app** se "In production" karein aur phir dobara login karein. Kuch logon ko yeh button band milta hai; tab har hafte Step 6 ka login dobara karna padega.

> `.env` aur `secrets` folder kisi ko na bhejein aur kisi chat mein paste na karein.

## Step 5: Instagram aur Facebook (baad mein bhi chalega)

Pehle YouTube chalne dein. Phir developers.facebook.com par:

1. Business type app banayein aur Instagram + Pages ki content publishing permissions jodein. Apne khud ke accounts ke liye app review ki zaroorat nahi honi chahiye.
2. Page ID, Instagram User ID, Page access token aur app ka API version (jaise app dashboard mein dikhe) `.env` mein daalein.
3. `config/channel.yaml` mein `instagram: true` aur `facebook: true`.

Token expire hota hai; error aaye to naya token daalein. Yahan sirf Shorts jaate hain.

## Step 6: Antigravity ko permission dein

**Settings > Permissions** mein preset **Request Review** ya **Auto** rakhein, **Turbo nahi**. Pehle episode ke dauran jab Antigravity in commands ke liye pooche to allow kar dein:

- `python studio.py check / make / render / shorts / thumb / qc / new / doctor`
- `python studio.py research / stats / publish`: inhe internet chahiye, isliye sandbox ke bahar chalane ki permission maangega

`python studio.py approve` ko **kabhi allow na karein**. Woh aapka button hai.

## Step 7: Pehla episode

Antigravity ki nayi chat mein yeh paste karein:

```
AGENTS.md aur brand/series_bible.md padho. Phir episode-autopilot skill se pehla
episode banao. Topic final karne se pehle mujhe top 3 topics table mein dikhao.
Script ke baad bhi ruk kar mujhe dikhao. Render ke baad quality-check imandari se karo.
```

Do-teen episode ke baad jab output par bharosa ho:

```
episode-autopilot skill chalao. Is hafte ka episode poora karo aur report do.
```

## Step 8: Har hafte apne aap

Antigravity mein do schedule banayein:

```
/schedule every Friday 7 PM: run the episode-autopilot skill for one episode
/schedule every Sunday 10 AM: run the growth-review skill
```

Dhyan dein:

- `/schedule` ke liye **computer on aur woh chat khuli** rehni chahiye.
- Jis command ki permission pehle se nahi di, wahan yeh rukega. Isliye Step 7 ek baar poora khud chala kar dekh lein.
- `/automation` cloud mein chalta hai, jahan aapke computer ka login aur voice files nahi hain. Is studio ke liye `/schedule` use karein.

## Review mode aur auto mode

| | `review` (abhi yahi on hai) | `auto` |
|---|---|---|
| Upload | Private | Seedha public |
| Aapka kaam | Video dekhna, phir `python studio.py approve E001` aur YES | Kuch nahi |
| Kab | Pehle 8-10 videos | Jab 5 videos lagataar bina badlav ke approve hon |

`config/channel.yaml` mein `mode: auto` karne se sab automatic ho jata hai. Meri salah hai ki auto ke baad bhi har video ek baar dekhein. Science ki ek galti ya "mass-produced" ka tag channel ki monetization rok sakta hai, aur woh nuksan 10 minute ki review se bahut bada hai.

## Quality kaise bani rehti hai

Upload tabhi hota hai jab yeh sab pass ho:

- Har fact ka source, kam se kam 2
- Title kisi competitor se bahut milta-julta nahi
- Script purane episode ki copy nahi
- Doosre brands ke naam nahi
- Length, loudness, black ya atki hui screen
- 7 cheezon mein 8/10 ya zyada: hook, clarity, humour, character voice, visuals, facts, originality
- Hafte mein 1 long + 2 Shorts se zyada nahi, aur do uploads ke beech 20 ghante

## Kids ya general audience: yeh samajhna zaroori hai

Upload par YouTube poochta hai ki video bachchon ke liye bani hai ya nahi. Yeh **kanooni declaration** hai.

- "Made for kids" videos par personalised ads nahi aate, isliye kamai bahut kam hoti hai.
- Cartoon characters hona ek factor hai, lekin sabke liye bani animation general audience ho sakti hai.
- Isliye scripts 13+ ke liye likhi jaati hain. Setting abhi `made_for_kids: false` hai. Agar content sach mein chhote bachchon ke liye ho jaye to ise `true` karna padega; sirf kamai ke liye false rakhna galat hai.

## Apne hisaab se badalna

| Kya | Kahan |
|---|---|
| Hindi videos | `config/channel.yaml` mein `language: hi` |
| Competitors | `config/competitors.yaml` |
| Character ka rang, awaaz, swabhav | `brand/cast.yaml`, pehla episode public hone se **pehle** |
| Cast ki photo | `python studio.py castsheet` |

Hindi awaazein chalti hain lekin English se thodi plain hain. Ek hi channel par dono bhasha mix na karein.

## GitHub ke kaunse tools use hue

| Tool | Kaam | Licence |
|---|---|---|
| kokoro-onnx + Kokoro model | Awaazein | MIT + Apache 2.0 |
| skia-python | Drawing | BSD |
| imageio-ffmpeg | Video banana | BSD (FFmpeg ka apna GPL/LGPL) |
| Baloo 2 | Font | SIL Open Font License |

Aur koi skill download karne ki zaroorat nahi. GitHub par video skills ke bahut pack hain, lekin unki scripts aapke computer par chalti hain, jahan YouTube ka login bhi hai. Kuch add karna ho to pehle Antigravity se uska code padhwayein.

## Kuch atak jaye to

| Problem | Solution |
|---|---|
| `python` nahi mila | Python dobara install karein, PATH tick ke saath |
| `(.venv)` nahi dikh raha | Step 2 ki activate wali line dobara chalayein |
| `YouTube login expired` | Step 4 ka "7 din wali problem" |
| `weekly limit` ya `wait 20 hours` | Yeh error nahi, spam se bachane wali limit hai |
| Render slow | Normal hai; 6 minute ki video mein 10-30 minute lagte hain |
| Baaki sab | Antigravity mein likhein: "doctor chalao aur mujhe simple Hinglish mein batao kya theek karna hai" |
