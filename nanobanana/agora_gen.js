#!/usr/bin/env node
// agora_gen.js — 彰子専用 agora image_gen API ラッパー
//
// 【APIキー】
// 環境変数 AGORA_API_KEY を使用（~/workspace/config/agora.env から ~/.bashrc で設定）
// 引数の apiKey が "-" または空の場合は AGORA_API_KEY 環境変数を使用
//
// 【使い方】
// node agora_gen.js <prompt> <outPath> <apiKey> [refsJson] [model] [aspect]
//
// 【refsJson 形式（混在OK）】
// cast指定:  {"id": "akiko", "style": "pure", "label": "A"}
// path指定:  {"path": "/abs/path/to/image.jpg", "label": "W"}  ← base64でAPIに送信
//
// 【apiKey】
// agoraのAPIキーを渡す。"-" を渡すと AGORA_API_KEY 環境変数を使用

const fs            = require('fs');
const http          = require('http');
const path          = require('path');
const { execSync }  = require('child_process');

const [,, prompt, outPath, apiKeyArg, refsJsonArg, modelArg, aspectArg] = process.argv;
if (!prompt || !outPath) {
  console.error('usage: agora_gen.js <prompt> <outPath> [apiKey|-] [refsJson] [model] [aspect]');
  process.exit(1);
}

const apiKey = (!apiKeyArg || apiKeyArg === '-') ? process.env.AGORA_API_KEY : apiKeyArg;
if (!apiKey) {
  console.error('APIキーが見つかりません。引数に渡すか AGORA_API_KEY 環境変数を設定してください。');
  process.exit(1);
}

const AGORA_HOST = 'localhost';
const AGORA_PORT = 8810;
const AGORA_PATH = '/api/image_gen/generate';

const aspect = aspectArg || '1:1';
const model  = modelArg  || 'gemini-2.5-flash-image';

const rawRefs = (() => {
  try { return JSON.parse(refsJsonArg || '[]'); } catch { return []; }
})();

// cast_refs: id指定のもの
const castRefs = rawRefs
  .filter(r => r.id)
  .map(r => ({ id: r.id, style: r.style || 'normal', label: r.label || r.id }));

// image_refs: path指定のもの → リサイズしてbase64に変換（最大512px、~80KB以内）
const imageRefs = rawRefs
  .filter(r => r.path)
  .map(r => {
    const abs = r.path.startsWith('/') ? r.path : path.resolve(r.path);
    const tmp = `/tmp/agora_ref_${Date.now()}_${Math.random().toString(36).slice(2)}.jpg`;
    try {
      // Pillowで512px以下にリサイズしてJPEG圧縮
      execSync(`python3 -c "
from PIL import Image
img = Image.open('${abs}').convert('RGB')
img.thumbnail((512, 512))
img.save('${tmp}', 'JPEG', quality=75)
"`);
      const data = fs.readFileSync(tmp).toString('base64');
      fs.unlinkSync(tmp);
      return { label: r.label || 'R', mimeType: 'image/jpeg', data };
    } catch (e) {
      console.error('image ref resize failed:', e.message);
      process.exit(1);
    }
  });

const payload = JSON.stringify({
  prompt,
  cast_refs:  castRefs.length  > 0 ? castRefs  : undefined,
  image_refs: imageRefs.length > 0 ? imageRefs : undefined,
  gen_model:  model,
  gen_aspect: aspect,
});

console.log('agora_gen: model=%s aspect=%s cast_refs=%d image_refs=%d',
  model, aspect, castRefs.length, imageRefs.length);

const req = http.request({
  hostname: AGORA_HOST,
  port:     AGORA_PORT,
  path:     AGORA_PATH,
  method:   'POST',
  headers: {
    'Content-Type':   'application/json',
    'Content-Length': Buffer.byteLength(payload),
    'X-API-Key':      apiKey,
  },
}, res => {
  let data = '';
  res.on('data', c => data += c);
  res.on('end', () => {
    let d;
    try { d = JSON.parse(data); } catch { console.error('parse error:', data); process.exit(1); }
    if (!d.ok) {
      console.error('agora error:', JSON.stringify(d));
      process.exit(1);
    }
    try {
      fs.copyFileSync(d.path, outPath);
      console.log('OK(agora):', outPath);
    } catch (e) {
      console.error('copy failed:', e.message);
      process.exit(1);
    }
  });
});

req.on('error', e => { console.error('request error:', e.message); process.exit(1); });
req.write(payload);
req.end();
