"""Sample pages for the store. Usage: watermark.py in.pdf out-folder 1,3,5
Every page gets the same mark: sized to the page's area, same angle, same strength."""
import sys,os,math,pypdfium2
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
SIDE=1300                 # square root of the finished page's area, in pixels: clear on screen, too coarse to print well
COLOR,STRENGTH,ANGLE=(76,108,124),.34,32
def mark():
    big=ImageFont.truetype(f'{HERE}/fonts/jost700.ttf',150); small=ImageFont.truetype(f'{HERE}/fonts/jost500.ttf',58)
    m=Image.new('L',(1500,330),0); d=ImageDraw.Draw(m)
    def line(t,f,y,gap):
        w=sum(f.getlength(c) for c in t)+gap*(len(t)-1); x=(1500-w)/2
        for c in t: d.text((x,y),c,font=f,fill=255); x+=f.getlength(c)+gap
    line('PERUSAL ONLY',big,20,12); line('tylerklinemusic.com',small,215,5)
    m=m.resize((round(SIDE*.86),round(SIDE*.86*330/1500)),Image.LANCZOS)
    return m.rotate(ANGLE,expand=True,resample=Image.BICUBIC)
def page(pdf,n):
    p=pypdfium2.PdfDocument(pdf)[n-1]; w,h=p.get_size(); s=SIDE/math.sqrt(w*h)
    im=p.render(scale=s*2).to_pil().convert('RGB').resize((round(w*s),round(h*s)),Image.LANCZOS)
    layer=Image.new('L',im.size,0); m=mark(); W,H=im.size; step=SIDE*.44
    for x in ([0] if W<SIDE*1.05 else [-.35,.35]):      # wide pages get two columns of the same mark
        for k in range(-3,4):
            layer.paste(255,(round(W/2+x*SIDE-m.width/2),round(H/2+k*step-m.height/2)),m)
    return Image.composite(Image.new('RGB',im.size,COLOR),im,layer.point(lambda v:round(v*STRENGTH)))
if __name__=='__main__':
    pdf,out,nums=sys.argv[1:]; os.makedirs(out,exist_ok=True)
    for n in map(int,nums.split(',')):
        page(pdf,n).save(f'{out}/page-{n:02d}.webp',quality=80,method=6)
