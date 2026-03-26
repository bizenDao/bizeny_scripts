#!/usr/bin/env node
// note.com 下書き保存スクリプト
import fs from 'fs';
import path from 'path';
import { marked } from 'marked';
import sharp from 'sharp';
import FormData from 'form-data';
import fetch from 'node-fetch';

const SESSION = JSON.parse(fs.readFileSync(process.env.HOME + '/.config/note/session.json', 'utf8'));
const COOKIE = `_note_session_v5=${SESSION.cookies._note_session_v5}`;
const HEADERS = {
  'Cookie': COOKIE,
  'Origin': 'https://editor.note.com',
  'X-Requested-With': 'XMLHttpRequest',
  'Content-Type': 'application/json',
};

const [,, mdPath, eyecatchPath] = process.argv;
if (!mdPath) { console.error('Usage: post_note_draft.mjs <markdown_file> [eyecatch_image]'); process.exit(1); }

const md = fs.readFileSync(mdPath, 'utf8');
const lines = md.split('\n');
const titleLine = lines.find(l => l.startsWith('# '));
const title = titleLine ? titleLine.replace(/^# /, '').trim() : '無題';
const body = marked.parse(md);

// STEP 1: 新規記事作成
console.log('📝 記事作成中...');
const createRes = await fetch('https://note.com/api/v1/text_notes', {
  method: 'POST',
  headers: HEADERS,
  body: JSON.stringify({ name: title, status: 'draft' }),
});
const createData = await createRes.json();
if (!createData.data?.id) { console.error('❌ 記事作成失敗:', JSON.stringify(createData)); process.exit(1); }
const { id, key } = createData.data;
console.log(`✅ 記事ID: ${id}, key: ${key}`);

// STEP 2: 本文保存
console.log('💾 本文保存中...');
const saveRes = await fetch('https://note.com/api/v1/text_notes/draft_save', {
  method: 'POST',
  headers: HEADERS,
  body: JSON.stringify({ id, name: title, body, body_length: body.length, status: 'draft' }),
});
const saveData = await saveRes.json();
if (saveData.data?.id) {
  console.log('✅ 本文保存完了');
} else {
  console.error('❌ 本文保存失敗:', JSON.stringify(saveData));
}

// STEP 3: アイキャッチ画像アップロード
if (eyecatchPath && fs.existsSync(eyecatchPath)) {
  console.log('🖼️ アイキャッチアップロード中...');
  const jpegBuf = await sharp(eyecatchPath)
    .resize(1920, 1005, { fit: 'cover' })
    .jpeg({ quality: 90 })
    .toBuffer();

  const form = new FormData();
  form.append('note_id', String(id));
  form.append('file', jpegBuf, { filename: 'eyecatch.jpg', contentType: 'image/jpeg' });
  form.append('width', '1920');
  form.append('height', '1005');

  const eyeRes = await fetch('https://note.com/api/v1/image_upload/note_eyecatch', {
    method: 'POST',
    headers: { 'Cookie': COOKIE, 'Origin': 'https://editor.note.com', 'X-Requested-With': 'XMLHttpRequest', ...form.getHeaders() },
    body: form,
  });
  const eyeData = await eyeRes.json();
  if (eyeData.data?.url) {
    console.log('✅ アイキャッチ設定完了:', eyeData.data.url);
  } else {
    console.error('⚠️ アイキャッチ失敗:', JSON.stringify(eyeData));
  }
}

console.log(`\n🎉 下書き保存完了！`);
console.log(`📎 編集URL: https://note.com/bizenyakiko/n/${key}/edit`);
