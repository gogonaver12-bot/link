"""쇼츠 화면 가림 틀 겹치기 확인용: 위 12%, 아래 25%, 오른쪽 12%(아래 60%) 빨간 칸."""
import sys
from PIL import Image, ImageDraw
def overlay(src, dst):
    im = Image.open(src).convert("RGBA"); W, H = im.size
    o = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.rectangle([0, 0, W, int(H * 0.12)], fill=(255, 0, 0, 90))
    d.rectangle([0, int(H * 0.75), W, H], fill=(255, 0, 0, 90))
    d.rectangle([int(W * 0.88), int(H * 0.40), W, int(H * 0.75)], fill=(255, 0, 0, 90))
    Image.alpha_composite(im, o).convert("RGB").save(dst)
if __name__ == "__main__":
    overlay(sys.argv[1], sys.argv[2])
