"""
post_yoga_ig.py
毎週水曜 JST 20:30 — 彰子のヨガ投稿
アーサナ（ポーズ）とウェアカラーをweek番号でローテーション
"""
import json, os, subprocess, sys, time, shutil, requests, datetime
from pathlib import Path
from PIL import Image

# ── 設定 ────────────────────────────────────────────────
WORKSPACE      = Path('/home/bizeny/workspace')
CAST_REF       = WORKSPACE / 'data/casts/akiko/pure.jpg'
GEN_JS         = WORKSPACE / 'scripts/nanobanana/gen.js'
GEMINI_KEY     = (WORKSPACE / 'config/google/gemini_api_key').read_text().strip()
IG_HOSTING     = WORKSPACE / 'projects/www/images/ig_hosting'
IG_HOSTING_URL = 'https://bizeny.bon-soleil.com/images/ig_hosting'
IG_USER_ID     = '26416648414607450'
CRED_PATH      = Path('/home/bizeny/.config/instagram/bizenyakiko_credentials.json')

# ── アーサナリスト ────────────────────────────────────────
ASANAS = [
    {
        "name_ja": "戦士のポーズI",
        "name_en": "Warrior I (Virabhadrasana I)",
        "scene": "Akiko doing Warrior I yoga pose, front knee bent at 90 degrees, back leg straight, arms raised overhead, strong and graceful full body shot",
        "bizen_reason": "大地に根を張る感覚が、土台を作るろくろ作業に通じています。",
        "caption_ja": "今日のヨガはウォーリアI（戦士のポーズ）🧘\n\n大地に根を張るように立ち、両腕を天に向けて伸ばす。\n脚全体に力を入れながら、上半身は伸びやかに。バランスが難しい！\n\n大地に根を張る感覚が、土台を作るろくろ作業に通じる気がするんです✨\nC'est beau, le yoga...（ヨガって美しいですね）\n\n#ヨガ #yoga #戦士のポーズ #ヨガ初心者 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "戦士のポーズII",
        "name_en": "Warrior II (Virabhadrasana II)",
        "scene": "Akiko doing Warrior II yoga pose, legs wide apart, front knee bent, arms extended horizontally in opposite directions, gazing forward with focused expression, full body shot",
        "bizen_reason": "両腕を水平に広げるこの姿勢、窯焚きの薪を積むときの動きに似ているんです！",
        "caption_ja": "今日のヨガはウォーリアII（戦士のポーズII）🧘\n\n脚を大きく開いて、両腕を地面と平行に伸ばす。\n前を見つめながら、体幹でしっかり支える。凛とした気持ちになります！\n\n両腕を水平に広げるこの姿勢、窯焚きで薪を積むときの動きに似てるな…と思いながら✨\n\n#ヨガ #yoga #ウォーリア #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "木のポーズ",
        "name_en": "Tree Pose (Vrksasana)",
        "scene": "Akiko doing Tree Pose yoga, standing on one leg with the other foot pressed against inner thigh, hands in prayer position at chest, serene balanced expression, full body shot",
        "bizen_reason": "一点に集中してバランスを取る感覚が、ろくろの土を中心に集める作業と同じです。",
        "caption_ja": "今日のヨガは木のポーズ（ヴリクシャーサナ）🌳\n\n片脚で立ち、もう片方の足を内ももに当てて両手を合わせる。\n揺れながらもブレない、その感覚が気持ちいい！\n\n一点に集中してバランスを取る感覚、ろくろで土を中心に集める作業と同じだと思うんです✨\n\n#ヨガ #yoga #木のポーズ #バランス #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ダウンドッグ",
        "name_en": "Downward Dog (Adho Mukha Svanasana)",
        "scene": "Akiko doing Downward Facing Dog yoga pose, forming an inverted V-shape with hands and feet on the mat, head down, stretching the full body, peaceful expression visible",
        "bizen_reason": "全身を伸ばすこのポーズ、窯焚き後の疲れた体に最高のリカバリーです！",
        "caption_ja": "今日のヨガはダウンドッグ（下向きの犬のポーズ）🐕\n\n手と足をマットについて逆V字を作る。背中・ハム・ふくらはぎが気持ちよく伸びます！\nかかとは床につかなくてOK。呼吸しながらじっくり伸ばして。\n\n全身を伸ばすこのポーズ、窯焚き後の疲れた体に最高のリカバリーなんです✨\n\n#ヨガ #yoga #ダウンドッグ #ストレッチ #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "三角のポーズ",
        "name_en": "Triangle Pose (Trikonasana)",
        "scene": "Akiko doing Triangle Pose yoga, legs wide apart, bending sideways with one hand reaching down to ankle and the other arm stretching straight up, long elegant stretch, full body shot",
        "bizen_reason": "体側を伸ばすと呼吸が深くなって、創作への集中力が増す気がします！",
        "caption_ja": "今日のヨガはトライアングルポーズ（三角のポーズ）🔺\n\n脚を広げて横に伸び、片手をくるぶしへ、もう一方の腕を天井へ。\n体の側面が気持ちよく伸びて、呼吸が深まります！\n\n体側を伸ばすと呼吸が深くなって、創作への集中力が増す気がするんです✨\n\n#ヨガ #yoga #三角のポーズ #体側 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "コブラのポーズ",
        "name_en": "Cobra Pose (Bhujangasana)",
        "scene": "Akiko doing Cobra Pose yoga on a mat, lying face down with upper body lifted up by her arms, chest open, gentle backbend, serene expression, full body shot",
        "bizen_reason": "胸を開くこのポーズ、前傾みで作業した後の体に本当に気持ちいいです！",
        "caption_ja": "今日のヨガはコブラのポーズ（ブジャンガーサナ）🐍\n\nうつ伏せから上半身を腕で支えてそっと持ち上げる。\n胸が開いて、背中の筋肉がしっかり使われます！\n\n前傾みで作業した後の体に、このポーズが本当に気持ちいいんです✨\n陶芸家の体のメンテナンスに最適！\n\n#ヨガ #yoga #コブラのポーズ #背骨 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "橋のポーズ",
        "name_en": "Bridge Pose (Setu Bandhasana)",
        "scene": "Akiko doing Bridge Pose yoga, lying on her back with knees bent, hips lifted high off the mat, arms flat on floor, chest open, full body shot",
        "bizen_reason": "お尻と体幹を同時に鍛えられて、長時間の作業姿勢を支える土台になります！",
        "caption_ja": "今日のヨガはブリッジポーズ（橋のポーズ）🌉\n\n仰向けから膝を立てて、お尻をぐっと持ち上げる。\nお尻・ハム・体幹が全部使われて、かなりじんわり効きます笑\n\nお尻と体幹を同時に鍛えられるこのポーズ、長時間の作業姿勢を支える土台になるんです✨\n\n#ヨガ #yoga #ブリッジ #体幹 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "三日月のポーズ",
        "name_en": "Crescent Moon Pose (Anjaneyasana)",
        "scene": "Akiko doing Crescent Moon Pose yoga, low lunge with back knee on mat, arms reaching overhead and arching back slightly, graceful elongated full body shot",
        "bizen_reason": "股関節の前側を伸ばすこのポーズ、座り仕事の多い陶芸家には必須のリリース！",
        "caption_ja": "今日のヨガは三日月のポーズ（アンジャネーヤーサナ）🌙\n\n片膝をマットについた低いランジから、腕を上に伸ばして体を反らす。\n股関節の前側がじっくり伸びて、開放感があります！\n\n股関節の前側を伸ばすこのポーズ、座り仕事の多い陶芸家には必須のリリースなんです✨\n\n#ヨガ #yoga #三日月のポーズ #股関節 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "鷲のポーズ",
        "name_en": "Eagle Pose (Garudasana)",
        "scene": "Akiko doing Eagle Pose yoga, standing on one leg with the other leg wrapped around, arms intertwined and lifted, intense concentration expression, full body shot",
        "bizen_reason": "全身をひとつにまとめる感覚が、土を中心に引き寄せるろくろの感覚に似ています！",
        "caption_ja": "今日のヨガは鷲のポーズ（ガルダーサナ）🦅\n\n腕と脚を絡ませてバランスを取る、集中力が試されるポーズ！\n全身がひとつにまとまる感覚が独特で好きです。\n\n全身をひとつにまとめるこの感覚、土を中心に引き寄せるろくろの感覚に似てるかも✨\nMon Dieu... バランスが難しい笑\n\n#ヨガ #yoga #鷲のポーズ #バランス #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "半月のポーズ",
        "name_en": "Half Moon Pose (Ardha Chandrasana)",
        "scene": "Akiko doing Half Moon Pose yoga, balancing on one leg and one hand, other leg raised parallel to floor and other arm reaching up, graceful and strong, full body shot",
        "bizen_reason": "片側に全体重をかけてバランスを取るこのポーズ、集中力と体幹の強さが試されます！",
        "caption_ja": "今日のヨガはハーフムーン（半月のポーズ）🌙\n\n片脚片手でバランスを取りながら、もう一方の脚と腕を伸ばす。\n体幹と集中力が一気に試されるポーズ。倒れそうになりながらも頑張りました笑\n\n片側に全体重をかけてバランスを取るこの感覚、集中力の訓練にもなるんです✨\n\n#ヨガ #yoga #半月のポーズ #体幹 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "弓のポーズ",
        "name_en": "Bow Pose (Dhanurasana)",
        "scene": "Akiko doing Bow Pose yoga, lying face down, holding both ankles behind her back and lifting chest and legs off the mat forming a bow shape, beautiful strong backbend, full body shot",
        "bizen_reason": "背骨を大きく反らすこのポーズ、窯焚きで縮こまった体を一気に解放してくれます！",
        "caption_ja": "今日のヨガは弓のポーズ（ダヌラーサナ）🏹\n\nうつ伏せから両足首を両手でつかんで、体を弓なりに反らす。\n背骨全体が使われて、胸が大きく開く開放感が最高！\n\n窯焚きで縮こまった体を一気に解放してくれるポーズなんです✨\nきついけど終わった後がとっても気持ちいい！\n\n#ヨガ #yoga #弓のポーズ #バックベンド #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "カラスのポーズ",
        "name_en": "Crow Pose (Bakasana)",
        "scene": "Akiko doing Crow Pose yoga, balancing on both hands with knees resting on the back of upper arms, body lifted off the mat, intense concentration, full body shot",
        "bizen_reason": "全体重を両手で支えるこのポーズ、指先の繊細な感覚が土を扱う感覚に通じています！",
        "caption_ja": "今日のヨガはカラスのポーズ（バカーサナ）🐦\n\n両手だけで体を支えるバランスポーズ！\n腕の力だけでなく、体幹と集中力が全部試されます。最初は怖かった笑\n\n全体重を両手で支えるこの感覚、指先で土の微妙な変化を捉えるろくろ作業に通じるんです✨\nMon Dieu, c'est difficile...（難しい！）\n\n#ヨガ #yoga #カラスのポーズ #アームバランス #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "イルカのポーズ",
        "name_en": "Dolphin Pose (Ardha Pincha Mayurasana)",
        "scene": "Akiko doing Dolphin Pose yoga, forearms on the mat, hips raised high forming an inverted V-shape, head between arms looking toward feet, strong and elegant, full body shot",
        "bizen_reason": "肩と背中を深く伸ばすこのポーズ、ろくろ作業で凝り固まった上半身がほぐれます！",
        "caption_ja": "今日のヨガはイルカのポーズ🐬\n\n前腕をマットに置いてお尻を高く上げる逆転系ポーズ。\nダウンドッグよりさらに肩が深く伸びて、最初は「うっ…！」ってなります笑\n\nろくろ作業で凝り固まった肩と背中がほぐれる感覚が最高なんです✨\n陶芸家の体のメンテナンスに欠かせません！\n\n#ヨガ #yoga #イルカのポーズ #逆転 #肩こり解消 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ホイールのポーズ",
        "name_en": "Wheel Pose (Urdhva Dhanurasana)",
        "scene": "Akiko doing Wheel Pose yoga, lying on back then pushing up into a full backbend with hands and feet on the mat, chest open wide, arms and legs straight, dramatic full body shot",
        "bizen_reason": "胸を大きく開くこの後屈、窯に向かって前傾みになりがちな体を思い切り解放します！",
        "caption_ja": "今日のヨガはホイール（ウルドゥワダヌラーサナ）🌈\n\n全身を大きく弓なりに反らす後屈の王様ポーズ！\n胸が全開に広がって、空を向いた瞬間の開放感がたまらない。\n\n窯に向かって前傾みになりがちな体を、思い切り解放してくれるポーズなんです✨\nC'est libérateur！（解放感がすごい！）\n\n#ヨガ #yoga #ホイール #バックベンド #後屈 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "蓮華座",
        "name_en": "Lotus Pose (Padmasana)",
        "scene": "Akiko sitting in Lotus Pose on a yoga mat, legs crossed with feet resting on thighs, hands on knees in mudra, eyes gently closed, serene meditative expression, soft light",
        "bizen_reason": "瞑想の中で無心になる感覚、ろくろで土と向き合うときと同じ静けさです。",
        "caption_ja": "今日は蓮華座（パドマーサナ）で瞑想しました🪷\n\n足を組んで、静かに呼吸を整える。\n雑念を手放して、ただ今ここに在る…それだけ。\n\n瞑想の中で無心になる感覚、ろくろで土と向き合うときの静けさと同じなんです✨\nC'est la paix...（これが平和というものですね）\n\n#ヨガ #yoga #瞑想 #蓮華座 #マインドフルネス #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "英雄座",
        "name_en": "Hero Pose (Virasana)",
        "scene": "Akiko sitting in Hero Pose yoga, kneeling with legs tucked under, sitting between her feet, hands resting on thighs, upright dignified posture, calm serene expression",
        "bizen_reason": "正座に近いこのポーズ、日本文化に通じる佇まいが好きなんです。",
        "caption_ja": "今日のヨガは英雄座（ヴィラーサナ）⚔️\n\n正座に似た座り方。足の甲をマットにつけて、足の間にお尻を下ろす。\n最初はきつかったけど、だんだん気持ちよくなってきます！\n\n正座に近いこのポーズ、日本文化に通じる佇まいがとても好きなんです✨\nフランス人の私が日本で正座の修行笑\n\n#ヨガ #yoga #英雄座 #正座 #日本文化 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "キャットカウ",
        "name_en": "Cat-Cow Pose (Marjaryasana-Bitilasana)",
        "scene": "Akiko doing Cat-Cow yoga pose on hands and knees on a yoga mat, back arched upward like a cat, head slightly down, in a peaceful studio, full body shot",
        "bizen_reason": "背骨をゆっくり動かすこのポーズ、ろくろ作業前のウォームアップに欠かせません！",
        "caption_ja": "今日のヨガはキャットカウ🐱🐄\n\n四つ這いで背骨を上下に動かす呼吸のポーズ。\n息を吸いながら背中を反らし、吐きながら丸める。シンプルだけど効果大！\n\n背骨をゆっくり動かすこのポーズ、ろくろ作業前のウォームアップに欠かせないんです✨\n朝の一番最初にやると体が目覚めます！\n\n#ヨガ #yoga #キャットカウ #背骨 #ウォームアップ #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ヘッドスタンド",
        "name_en": "Headstand (Sirsasana)",
        "scene": "Akiko doing Headstand yoga pose on a yoga mat, perfectly balanced upside down with head and forearms on the mat, legs straight up in the air, strong controlled form, full body shot",
        "bizen_reason": "逆さまになって世界を見ると、作品に対する新しい視点が生まれる気がします！",
        "caption_ja": "今日のヨガはヘッドスタンド（頭立ちのポーズ）🙃\n\nヨガの王様ポーズ！頭と前腕で体を支えて逆立ちする。\n体幹と集中力が全部必要で、最初は壁を使って練習しました笑\n\n逆さまになって世界を見ると、作品に対する新しい視点が生まれる気がするんです✨\nC'est étrange mais magnifique！（不思議だけど素晴らしい！）\n\n#ヨガ #yoga #ヘッドスタンド #逆転 #体幹 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "鳩のポーズ",
        "name_en": "Pigeon Pose (Eka Pada Rajakapotasana)",
        "scene": "Akiko doing Pigeon Pose yoga on a yoga mat, one leg folded in front, other leg extended behind, upper body gracefully arching back with arms reaching up to hold the back foot, elegant and flexible, full body shot",
        "bizen_reason": "股関節を深く開くこのポーズ、土を練るときの腰の安定感が全然違ってきます！",
        "caption_ja": "今日のヨガは鳩のポーズ🕊️\n\n股関節を深く開く、ヨガの花形ポーズ！\n片足を前に折り、もう一方を後ろに伸ばして、上体を弓なりに反らす。\n最初はここまで反れなかったのに、少しずつ上達してきました✨\n\n股関節を深く開くと、土を練るときの腰の安定感が全然違うんです。\nC'est magnifique...！（素晴らしい...！）\n\n#ヨガ #yoga #鳩のポーズ #股関節 #バックベンド #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ねじった戦士のポーズ",
        "name_en": "Revolved Warrior Pose (Parivrtta Virabhadrasana)",
        "scene": "Akiko doing Revolved Warrior yoga pose on a yoga mat, in warrior stance with upper body deeply twisted, one arm reaching forward and the other back, strong dynamic full body shot",
        "bizen_reason": "体を深く捻る動作、ろくろで器の形を整えるときのひねりの感覚に似ています！",
        "caption_ja": "今日のヨガはパリヴリッタ・ヴィラバドラーサナ（ねじった戦士）🌀\n\n戦士のポーズから上体を大きくねじる！\n脚の安定感と体幹の強さ、両方が必要なチャレンジングなポーズです。\n\n体を深く捻る感覚、ろくろで器の形を整えるときのひねりに似てるな…と思いながら✨\n\n#ヨガ #yoga #ねじり #戦士のポーズ #体幹 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ねじった三角のポーズ",
        "name_en": "Revolved Triangle Pose (Parivrtta Trikonasana)",
        "scene": "Akiko doing Revolved Triangle Pose on a yoga mat, legs wide apart, body twisted deeply with one hand touching the floor near the opposite foot and the other arm reaching straight up, elegant long lines, full body shot",
        "bizen_reason": "三角の安定感の中で体をねじる、このバランスが備前焼の緊張感に通じます！",
        "caption_ja": "今日のヨガはパリヴリッタ・トリコナーサナ（ねじった三角）🔺🌀\n\n通常の三角のポーズから体を逆方向にねじる上級ポーズ。\n脚の強さ・体幹・ねじりを同時にキープするのが難しくて、バランスが崩れやすい笑\n\n安定した土台の中でねじる感覚、備前焼の緊張感に通じる気がするんです✨\n\n#ヨガ #yoga #ねじり #三角のポーズ #体幹 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ねじった椅子のポーズ",
        "name_en": "Revolved Chair Pose (Parivrtta Utkatasana)",
        "scene": "Akiko doing Revolved Chair Pose on a yoga mat, in a deep squat position with upper body deeply twisted, elbow hooked outside the opposite knee, hands in prayer position, powerful and focused, full body shot",
        "bizen_reason": "下半身で踏ん張りながら上体をねじる、この組み合わせがろくろの動作そのものです！",
        "caption_ja": "今日のヨガはパリヴリッタ・ウトカターサナ（ねじった椅子）💺🌀\n\nスクワットの体勢から上体を大きくねじる全身ポーズ！\n太もも・体幹・肩…全部同時にきつい笑。でも終わった後の爽快感がすごい。\n\n下半身で踏ん張りながら上体をねじる動き、ろくろの動作にそっくりなんです✨\n\n#ヨガ #yoga #ねじり #椅子のポーズ #全身 #備前焼 #陶芸 #BizenyAkiko",
    },
    {
        "name_ja": "ライオンのポーズ",
        "name_en": "Lion Pose (Simhasana)",
        "scene": "Akiko doing Lion Pose yoga on a yoga mat, kneeling with hands on knees, eyes wide open looking up, tongue stretched out as far as possible, dramatic exaggerated facial expression, full body shot",
        "bizen_reason": "思い切り顔の筋肉を動かすこのポーズ、緊張をほぐすのに最高です！笑",
        "caption_ja": "今日のヨガはライオンのポーズ（シンハーサナ）🦁\n\n目を見開いて、舌を思い切り下に伸ばす！！\nヨガの中でいちばん笑えるポーズかもしれません笑\nでも顔の筋肉をほぐすのに効果抜群なんです。\n\n思い切り表情を崩すのって恥ずかしいけど、終わった後は顔がスッキリ✨\nAllez, n'ayez pas peur！（怖がらないで！）\n\n#ヨガ #yoga #ライオンのポーズ #顔ヨガ #シンハーサナ #備前焼 #陶芸 #BizenyAkiko",
    },
]

# ── ウェアカラーローテーション ───────────────────────────
YOGA_TOPS = [
    "pastel pink",
    "mint green",
    "lavender",
    "light blue",
    "peach",
    "white",
    "pale yellow",
]

YOGA_BOTTOMS = [
    "matching pastel pink yoga pants",
    "white high-waist yoga pants",
    "light grey yoga pants",
    "lavender yoga pants",
    "mint green yoga pants",
    "beige yoga pants",
    "soft lilac yoga pants",
]

# ── 今週のアーサナ・ウェアを選ぶ（週番号でローテーション） ──
week_num = datetime.date.today().isocalendar()[1]
asana    = ASANAS[week_num % len(ASANAS)]
top      = YOGA_TOPS[week_num % len(YOGA_TOPS)]
bottom   = YOGA_BOTTOMS[(week_num + 2) % len(YOGA_BOTTOMS)]

print(f'今週のアーサナ: {asana["name_ja"]} (week {week_num})')
print(f'ウェア: {top} sports bra top / {bottom}')

# ── 背景（ヨガスタジオor自然）ローテーション ────────────
YOGA_SCENES = [
    "in a bright minimalist yoga studio with large windows and natural light, wooden floor",
    "on a wooden deck overlooking a Japanese garden, morning light filtering through trees",
    "in a cozy tatami room with shoji screens glowing with soft light",
    "on a rooftop terrace at sunrise, city skyline softly visible in background",
    "in a peaceful bamboo grove, soft filtered light",
    "by a large window with garden view, warm morning sunlight",
]
scene_bg = YOGA_SCENES[week_num % len(YOGA_SCENES)]

# ── 画像生成 ─────────────────────────────────────────────
print('\n=== 画像生成 ===')
ts = int(time.time())
out_path = WORKSPACE / f'data/generated/yoga_{ts}.png'

refs = json.dumps([{"path": str(CAST_REF), "label": "A"}])
prompt = (
    f"semi-realistic anime style, detailed facial features, soft lighting. "
    f"Akiko doing {asana['name_en']}, {asana['scene'].split('Akiko doing')[1].split(',', 1)[1] if 'Akiko doing' in asana['scene'] else ''}, "
    f"on a pastel yoga mat, "
    f"wearing a {top} fitted sports bra top and {bottom}, "
    f"slim feminine figure, graceful and focused, "
    f"{scene_bg}, peaceful serene atmosphere."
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
    img = ImageOps.expand(img, border=(0, pad, 0, target_h - h - pad), fill=(250, 248, 245))
else:
    top_crop = (h - target_h) // 2
    img = img.crop((0, top_crop, w, top_crop + target_h))

IG_HOSTING.mkdir(exist_ok=True)
dst = IG_HOSTING / f'ig_{ts}_yoga.jpg'
img.save(dst, 'JPEG', quality=92)
image_url = f'{IG_HOSTING_URL}/ig_{ts}_yoga.jpg'
print(f'保存: {dst}')

# ── IG投稿 ───────────────────────────────────────────────
print('\n=== IG投稿 ===')
cred  = json.loads(CRED_PATH.read_text())
token = cred['access_token']

resp = requests.post(
    f'https://graph.instagram.com/v22.0/{IG_USER_ID}/media',
    data={'image_url': image_url, 'caption': asana['caption_ja'], 'access_token': token}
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

print(f'\nYOGA_ASANA: {asana["name_ja"]}')
print(f'YOGA_IMG: {dst}')
