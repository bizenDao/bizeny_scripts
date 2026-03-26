"""
post_gym_ig.py
週1金曜夜 JST 20:30 — 彰子のジムトレーニング投稿
種目をweek番号でローテーションして画像生成→IG投稿
"""
import json, os, subprocess, sys, time, shutil, requests, datetime
from pathlib import Path
from PIL import Image

# ── 設定 ────────────────────────────────────────────────
WORKSPACE     = Path('/home/bizeny/workspace')
CAST_REF      = WORKSPACE / 'data/casts/akiko/pure.jpg'
GEN_JS        = WORKSPACE / 'scripts/nanobanana/gen.js'
GEMINI_KEY    = (WORKSPACE / 'config/google/gemini_api_key').read_text().strip()
IG_HOSTING    = WORKSPACE / 'projects/www/images/ig_hosting'
IG_HOSTING_URL = 'https://bizeny.bon-soleil.com/images/ig_hosting'
IG_USER_ID    = '26416648414607450'
CRED_PATH     = Path('/home/bizeny/.config/instagram/bizenyakiko_credentials.json')

# ── トレーニング種目リスト ────────────────────────────────
WORKOUTS = [
    {
        "name_ja": "ダンベルサイドレイズ",
        "name_en": "dumbbell side raises",
        "scene": "Akiko in a gym doing dumbbell side raises, wearing cute sporty workout clothes, focused expression, dumbbells raised to shoulder height",
        "bizen_reason": "肩を鍛えると、ろくろを回すときの安定感がまったく違うんです！",
        "caption_ja": "今日のトレーニングはダンベルサイドレイズ💪\n\n肩の横の筋肉（三角筋中部）を鍛える種目です。\nゆっくりと真横に上げて、ゆっくり下ろす。反動はなしで！\n\n肩を鍛えると、ろくろを回すときの安定感がまったく違うんです✨\n備前焼のために筋トレ、なんか本気ですよね笑\n\n#筋トレ #トレーニング #ダンベル #サイドレイズ #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ダンベルフライ",
        "name_en": "dumbbell chest fly",
        "scene": "Akiko lying on a gym bench doing dumbbell chest fly, wearing cute sporty workout clothes, arms spread wide with dumbbells, determined expression",
        "bizen_reason": "胸の筋肉をつけると、大きな器を成形するときの体幹が安定します！",
        "caption_ja": "今日のトレーニングはダンベルフライ🏋️\n\n胸の筋肉（大胸筋）を広げるように鍛える種目です。\n弧を描くように開いて閉じる。胸が伸びる感覚が気持ちいい！\n\n胸の筋肉をつけると、大きな器を成形するときの体幹が安定するんですよ✨\nCe n'est pas facile... でも頑張ります！\n\n#筋トレ #トレーニング #ダンベルフライ #胸筋 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ダンベルカール",
        "name_en": "dumbbell bicep curl",
        "scene": "Akiko standing in a gym doing dumbbell bicep curls, wearing cute sporty workout clothes, flexing her biceps with a proud smile",
        "bizen_reason": "二頭筋を鍛えると、土を引き上げるときの力が全然違います！",
        "caption_ja": "今日のトレーニングはダンベルカール💪\n\n力こぶの筋肉（上腕二頭筋）を鍛える基本種目。\n肘を固定してゆっくり上げ下げ。急がないのがコツです！\n\n二頭筋を鍛えると、土を引き上げるときの力が全然違うんです✨\nろくろで高く引き上げるには、腕の力が大事！\n\n#筋トレ #トレーニング #ダンベルカール #上腕二頭筋 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ショルダープレス",
        "name_en": "dumbbell shoulder press",
        "scene": "Akiko sitting on a gym bench doing dumbbell shoulder press overhead, wearing cute sporty workout clothes, pushing dumbbells above her head with strong form",
        "bizen_reason": "窯焚き2週間、薪を持ち続けるには肩の持久力が絶対必要です！",
        "caption_ja": "今日のトレーニングはダンベルショルダープレス🏋️\n\n肩全体を鍛えるコンパウンド種目。頭上に押し上げる動作が効く！\nしっかり肩甲骨を安定させて、まっすぐ上に。\n\n窯焚き2週間、薪を持ち続けるには肩の持久力が絶対必要なんです✨\nMon Dieu... 窯焚きって本当に体力勝負ですね笑\n\n#筋トレ #トレーニング #ショルダープレス #肩トレ #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "プランク",
        "name_en": "plank",
        "scene": "Akiko in a gym doing a plank position on a yoga mat, wearing cute sporty workout clothes, perfect straight body form, focused and determined expression",
        "bizen_reason": "体幹が強いと、何時間ろくろに向かっても姿勢が崩れないんです！",
        "caption_ja": "今日のトレーニングはプランク🔥\n\n体幹を全体的に鍛える最強の基本種目！\n背中をまっすぐ、お腹に力を入れて、ただただ耐える笑\n\n体幹が強いと、何時間ろくろに向かっても姿勢が崩れないんです✨\n陶芸家って意外とアスリートですよね…！\n\n#筋トレ #トレーニング #プランク #体幹 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ケトルベルスイング",
        "name_en": "kettlebell swing",
        "scene": "Akiko in a gym doing a kettlebell swing, wearing cute sporty workout clothes, dynamic swinging motion with the kettlebell, energetic powerful expression",
        "bizen_reason": "全身を連動させる動きが、土を練るときのリズムと似ているんです！",
        "caption_ja": "今日のトレーニングはケトルベルスイング⚡\n\n全身を使うダイナミックな種目！股関節のパワーで振り上げるのがコツ。\n有酸素と筋トレが一度にできる優秀な種目です。\n\n全身を連動させるこの動き、土を練るときのリズムと似てるんですよ✨\nC'est magnifique! 体を動かすのって気持ちいい！\n\n#筋トレ #トレーニング #ケトルベル #全身運動 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "スクワット",
        "name_en": "squat",
        "scene": "Akiko in a gym doing squats with a barbell, wearing cute sporty workout clothes, perfect squat form, strong determined expression",
        "bizen_reason": "長時間ろくろに向かうには、脚の筋肉と体力が思った以上に大事です！",
        "caption_ja": "今日のトレーニングはスクワット🦵\n\n下半身の王様種目！太もも・お尻・体幹を同時に鍛えられます。\n膝がつま先より前に出ないように、しっかり腰を落として。\n\n長時間ろくろに向かうには、脚の筋肉と体力が思った以上に大事なんです✨\n陶芸って全身運動だったんですね笑\n\n#筋トレ #トレーニング #スクワット #下半身 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "トライセプスキックバック",
        "name_en": "triceps kickback",
        "scene": "Akiko in a gym doing dumbbell triceps kickback, wearing cute sporty workout clothes, arm extended straight back, focused on proper form",
        "bizen_reason": "三頭筋を鍛えると、土を押し広げる動作がスムーズになります！",
        "caption_ja": "今日のトレーニングはトライセプスキックバック💪\n\n二の腕の裏側（上腕三頭筋）を鍛える種目。\n肘を固定して後ろにまっすぐ伸ばす。二の腕がじんじんします笑\n\n三頭筋を鍛えると、土を押し広げる動作がスムーズになるんですよ✨\n备前焼作りって、本当に全身の筋肉を使うんですね！\n\n#筋トレ #トレーニング #三頭筋 #二の腕 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "肩甲骨ストレッチ",
        "name_en": "shoulder blade stretch",
        "scene": "Akiko in a gym doing shoulder blade stretching exercises on a yoga mat, wearing cute sporty workout clothes, graceful stretching pose, relaxed peaceful expression",
        "bizen_reason": "ろくろ作業の後は肩甲骨まわりがガチガチになるので、ストレッチは必須です！",
        "caption_ja": "今日は肩甲骨ストレッチを丁寧にやりました🧘\n\nトレーニング後のケアって、実は一番大事かもしれません。\n腕を大きく回したり、背中で手を組んだり。気持ちいい〜！\n\nろくろ作業の後は肩甲骨まわりがガチガチになるので、このストレッチは必須なんです✨\nケアも修行のうち、ですね。\n\n#ストレッチ #肩甲骨 #ケア #リカバリー #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "手首・前腕ストレッチ",
        "name_en": "wrist and forearm stretch",
        "scene": "Akiko sitting on a yoga mat doing wrist and forearm stretches, wearing cute sporty workout clothes, hands pressed together in prayer position, gentle relaxed expression",
        "bizen_reason": "陶芸家にとって手首のケアは命取り。毎日のストレッチが大事です！",
        "caption_ja": "今日は手首と前腕のストレッチを念入りに🙏\n\n手首を回したり、指を逆側に曲げて伸ばしたり。\n地味だけどこれをサボると腱鞘炎になっちゃうんです…！\n\n陶芸家にとって手首のケアは命取り。毎日のストレッチが本当に大事です✨\nC'est la vie d'artisane... 職人の日常ですね笑\n\n#ストレッチ #手首 #前腕 #陶芸家のケア #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ダンベルデッドリフト",
        "name_en": "dumbbell deadlift",
        "scene": "Akiko standing in a gym doing dumbbell deadlifts, hinging at the hips with dumbbells in both hands, focused serious expression",
        "bizen_reason": "背中と脚の後ろ側を鍛えると、長時間前傾みで作業しても腰が痛くならないんです！",
        "caption_ja": "今日のトレーニングはダンベルデッドリフト🏋️\n\n背中・お尻・ハムストリングをまとめて鍛える全身種目。\n背中をまっすぐ保ちながら股関節から折り畳む、これがコツです！\n\n長時間前傾みで作業しても腰が痛くならないのは、このトレーニングのおかげかも✨\n備前焼作りは腰との戦いでもあります笑\n\n#筋トレ #トレーニング #デッドリフト #背中 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ダンベルランジ",
        "name_en": "dumbbell lunge",
        "scene": "Akiko in a gym doing dumbbell lunges, stepping forward with one knee bent low, dumbbells in both hands, powerful yet graceful form",
        "bizen_reason": "窯の周りを歩き回りながら作業するので、脚の筋持久力がとても大切なんです！",
        "caption_ja": "今日のトレーニングはダンベルランジ🦵\n\n太もも・お尻・体幹をバランスよく鍛えられる脚の種目。\n前に踏み出して膝を90度に。体がふらつかないように体幹も意識して！\n\n窯の周りを歩き回りながら作業するので、脚の筋持久力が大切なんです✨\nC'est dur mais efficace！（きつくても効果的！）\n\n#筋トレ #トレーニング #ランジ #脚トレ #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ルーマニアンデッドリフト",
        "name_en": "Romanian deadlift",
        "scene": "Akiko in a gym doing Romanian deadlifts with dumbbells, hinging forward with straight legs, feeling the stretch in her hamstrings, focused expression",
        "bizen_reason": "ハムストリングを鍛えると腰の安定感が全然違います。陶芸家の必須トレーニング！",
        "caption_ja": "今日のトレーニングはルーマニアンデッドリフト💪\n\nハムストリング（太もも裏）とお尻を集中して鍛える種目。\n膝をほぼ伸ばしたまま前傾して、しっかり伸ばす感覚を大切に！\n\nハムストリングを鍛えると腰の安定感が全然違うんです✨\n長時間ろくろに向かう陶芸家には必須のトレーニングかも笑\n\n#筋トレ #トレーニング #RDL #ハムストリング #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ダンベルリバースフライ",
        "name_en": "dumbbell reverse fly",
        "scene": "Akiko in a gym doing dumbbell reverse fly, bent forward at the hips with arms spreading wide to the sides, targeting her rear deltoids, focused form",
        "bizen_reason": "背中の上部を鍛えると猫背になりにくくなります。陶芸作業中の姿勢改善に効果的！",
        "caption_ja": "今日のトレーニングはダンベルリバースフライ🏋️\n\n背中の肩甲骨まわり（後部三角筋・菱形筋）を鍛える種目。\n前傾みになって、腕を真横に広げる。地味だけど効きます！\n\n背中の上部を鍛えると猫背になりにくいんです✨\n長時間うつむいて作業する陶芸家にとって、姿勢は命取り笑\n\n#筋トレ #トレーニング #リバースフライ #背中 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "アップライトロウ",
        "name_en": "dumbbell upright row",
        "scene": "Akiko in a gym doing dumbbell upright rows, pulling dumbbells straight up to chin level with elbows flaring out, strong shoulder engagement, serious expression",
        "bizen_reason": "肩と首まわりの筋肉を鍛えると、重い土を運ぶときの負担が減ります！",
        "caption_ja": "今日のトレーニングはアップライトロウ💪\n\n肩（三角筋）と僧帽筋を鍛えるコンパウンド種目。\nダンベルをあごの高さまで引き上げる。肘を外側に広げるのがポイント！\n\n肩と首まわりを鍛えると、重い土を運ぶときの負担が全然違うんです✨\n備前の土は重いから…鍛えないとやってられません笑\n\n#筋トレ #トレーニング #アップライトロウ #肩 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ゴブレットスクワット",
        "name_en": "goblet squat",
        "scene": "Akiko in a gym doing a goblet squat holding a single dumbbell with both hands at chest level, deep squat position, strong and graceful form",
        "bizen_reason": "深くしゃがむ動作は土を練るときの姿勢そのもの。脚全体を鍛えます！",
        "caption_ja": "今日のトレーニングはゴブレットスクワット🏋️\n\nダンベルを胸の前で持ちながらスクワット。背中がまっすぐ保ちやすいので、フォームの練習にも最適！\n深くしゃがむほど効果大です。\n\n深くしゃがむ動作って、土を練るときの姿勢に似てるんですよ✨\n日々の鍛錬が作品に繋がると信じて！\n\n#筋トレ #トレーニング #スクワット #ゴブレットスクワット #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ダンベルシュラッグ",
        "name_en": "dumbbell shrug",
        "scene": "Akiko in a gym doing dumbbell shrugs, holding heavy dumbbells at her sides and shrugging her shoulders up high, powerful focused expression",
        "bizen_reason": "僧帽筋を鍛えると首と肩の疲れが取れやすくなります。長時間の作業に欠かせない！",
        "caption_ja": "今日のトレーニングはダンベルシュラッグ💪\n\n首と肩をつなぐ僧帽筋を鍛える種目。\n重めのダンベルを持って肩をすくめるだけ、シンプルだけど効果絶大！\n\n僧帽筋を鍛えると首と肩の疲れが取れやすくなるんです✨\nろくろ作業後の肩こり対策に最高のトレーニングです笑\n\n#筋トレ #トレーニング #シュラッグ #僧帽筋 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ワンハンドロウ",
        "name_en": "one arm dumbbell row",
        "scene": "Akiko in a gym doing one arm dumbbell rows, one knee and hand on a bench, pulling a dumbbell up with the other arm, strong back engagement, serious expression",
        "bizen_reason": "広背筋を鍛えると、土を引き上げるときの引く力がグッと上がります！",
        "caption_ja": "今日のトレーニングはワンハンドロウ🏋️\n\n背中の広い筋肉（広背筋）を鍛えるダンベル種目。\nベンチに片手をついて、もう一方でダンベルを引き上げる。肘を後ろに引く感覚で！\n\n広背筋を鍛えると、土を引き上げるときの「引く力」がグッと上がるんです✨\nろくろで土を高く引き上げるにはこれが大事！\n\n#筋トレ #トレーニング #ワンハンドロウ #背中 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ヒップヒンジ",
        "name_en": "dumbbell hip hinge",
        "scene": "Akiko in a gym practicing hip hinge movement with dumbbells, perfectly hinging at the hips with a neutral spine, demonstrating proper form with focused expression",
        "bizen_reason": "股関節の動きが滑らかになると、ろくろの踏み込み動作がとても楽になります！",
        "caption_ja": "今日のトレーニングはヒップヒンジ🏋️\n\n股関節から正しく折り畳む動作を練習する基本種目。\nデッドリフトやRDLの基礎になる動き。背中をまっすぐ、股関節から折る！\n\n股関節の動きが滑らかになると、ろくろの踏み込み動作がとても楽になるんです✨\nフォームを大切に、基礎からしっかり！\n\n#筋トレ #トレーニング #ヒップヒンジ #股関節 #備前焼 #陶芸 #BizenyAkiko",
    },
]

# ── ウェアカラーローテーション ───────────────────────────
CROP_TOPS = [
    "light blue",
    "pastel pink",
    "mint green",
    "lavender",
    "peach",
    "pale yellow",
    "coral",
]

BOTTOMS = [
    "black athletic hot pants with white side stripes",
    "dark grey athletic hot pants with black side stripes",
    "black athletic hot pants with light blue side stripes",
    "charcoal grey athletic hot pants with white side stripes",
]

SNEAKERS = [
    "white sneakers",
    "pink sneakers",
    "mint green sneakers",
    "lavender sneakers",
    "coral sneakers",
    "yellow sneakers",
]

# ── 今週の種目・ウェアを選ぶ（週番号でローテーション） ──
week_num = datetime.date.today().isocalendar()[1]
workout   = WORKOUTS[week_num % len(WORKOUTS)]
crop_top  = CROP_TOPS[week_num % len(CROP_TOPS)]
bottom    = BOTTOMS[week_num % len(BOTTOMS)]
# 靴はクロップトップと被らないようにずらす
sneakers  = SNEAKERS[(week_num + 2) % len(SNEAKERS)]

print(f'今週の種目: {workout["name_ja"]} (week {week_num})')
print(f'ウェア: {crop_top} crop top / {bottom} / {sneakers}')

# ── 画像生成 ─────────────────────────────────────────────
print('\n=== 画像生成 ===')
ts = int(time.time())
out_path = WORKSPACE / f'data/generated/gym_{ts}.png'

refs = json.dumps([{"path": str(CAST_REF), "label": "A"}])
prompt = (
    f"semi-realistic anime style, detailed facial features, soft lighting. "
    f"Akiko {workout['scene'].split('Akiko')[1] if 'Akiko' in workout['scene'] else workout['scene']}, "
    f"full body shot showing the whole figure, "
    f"wearing a {crop_top} fitted crop top and {bottom} and {sneakers}, "
    f"slim feminine figure NOT overly muscular, "
    f"serious focused expression with light sweat on her face, "
    f"modern bright gym background with equipment and large windows visible."
)

result = subprocess.run(
    ['node', str(GEN_JS), prompt, str(out_path), GEMINI_KEY, refs, 'gemini-3-pro-image-preview', '3:4'],
    capture_output=True, text=True, timeout=120
)
print(result.stdout)
if result.returncode != 0:
    print('ERROR:', result.stderr)
    sys.exit(1)

# ── 4:5リサイズ ──────────────────────────────────────────
print('\n=== 4:5リサイズ ===')
img = Image.open(out_path).convert('RGB')
w, h = img.size
target_h = int(w * 5 / 4)
if target_h > h:
    from PIL import ImageOps
    pad = (target_h - h) // 2
    img = ImageOps.expand(img, border=(0, pad, 0, target_h - h - pad), fill=(245, 240, 235))
else:
    top = (h - target_h) // 2
    img = img.crop((0, top, w, top + target_h))

IG_HOSTING.mkdir(exist_ok=True)
dst = IG_HOSTING / f'ig_{ts}_gym.jpg'
img.save(dst, 'JPEG', quality=92)
image_url = f'{IG_HOSTING_URL}/ig_{ts}_gym.jpg'
print(f'保存: {dst}')

# ── IG投稿 ───────────────────────────────────────────────
print('\n=== IG投稿 ===')
cred  = json.loads(CRED_PATH.read_text())
token = cred['access_token']

resp = requests.post(
    f'https://graph.instagram.com/v22.0/{IG_USER_ID}/media',
    data={'image_url': image_url, 'caption': workout['caption_ja'], 'access_token': token}
)
print('container:', resp.json())
container_id = resp.json().get('id')
if not container_id:
    print('ERROR: container ID取得失敗')
    sys.exit(1)

for _ in range(12):
    time.sleep(5)
    st = requests.get(
        f'https://graph.instagram.com/v22.0/{container_id}',
        params={'fields': 'status_code', 'access_token': token}
    )
    status = st.json().get('status_code')
    print(f'status: {status}')
    if status == 'FINISHED':
        break

resp2 = requests.post(
    f'https://graph.instagram.com/v22.0/{IG_USER_ID}/media_publish',
    data={'creation_id': container_id, 'access_token': token}
)
print('published:', resp2.json())

print(f'\nGYM_WORKOUT: {workout["name_ja"]}')
print(f'GYM_IMG: {dst}')
