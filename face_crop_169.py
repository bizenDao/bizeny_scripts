#!/usr/bin/env python3
"""
face_crop_169.py - 顔検出して16:9クロップ画像を生成する
Usage: python3 face_crop_169.py <input_image> [output_image]
  output_image を省略すると <basename>_169.<ext> で保存
"""
import sys
import cv2
import numpy as np
from pathlib import Path
from PIL import Image

def face_crop_169(input_path: str, output_path: str = None):
    src = Path(input_path)
    if output_path is None:
        output_path = str(src.parent / f"{src.stem}_169{src.suffix}")

    # 画像読み込み
    img_pil = Image.open(input_path).convert("RGB")
    img_np = np.array(img_pil)
    img_cv = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
    h, w = img_cv.shape[:2]

    # 顔検出
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))

    if len(faces) > 0:
        # 最大の顔を使用
        fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
        face_cx = fx + fw // 2
        face_cy = fy + fh // 2
        print(f"顔検出: 中心=({face_cx}, {face_cy}), サイズ=({fw}x{fh})")
    else:
        # 顔が検出できない場合は上部1/3を顔エリアとみなす
        face_cx = w // 2
        face_cy = h // 4
        print(f"顔検出失敗: フォールバック 中心=({face_cx}, {face_cy})")

    # 16:9のクロップサイズを計算（幅を元画像の幅に合わせる）
    crop_w = w
    crop_h = int(w * 9 / 16)

    # 顔を中心にY位置を決定（顔が少し上目になるよう調整）
    face_offset_ratio = 0.35  # クロップ内で顔が上から35%の位置
    crop_y = int(face_cy - crop_h * face_offset_ratio)

    # 範囲チェック
    crop_y = max(0, min(crop_y, h - crop_h))
    crop_x = 0

    print(f"クロップ: ({crop_x}, {crop_y}) - ({crop_x + crop_w}, {crop_y + crop_h})")

    # クロップして保存
    cropped = img_pil.crop((crop_x, crop_y, crop_x + crop_w, crop_y + crop_h))
    cropped.save(output_path)
    print(f"保存: {output_path} ({cropped.size[0]}x{cropped.size[1]})")
    return output_path

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 face_crop_169.py <input> [output]")
        sys.exit(1)
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    face_crop_169(inp, out)
