from PIL import Image,ImageDraw
import sys,glob
files=sorted(glob.glob(sys.argv[1]))
out=Image.new('RGB',(960,160*((len(files)+2)//3)))
for i,f in enumerate(files):
 a=Image.open(f);a.thumbnail((318,139));x=i%3*320;y=i//3*160;out.paste(a,(x,y));ImageDraw.Draw(out).text((x,y+139),f)
out.save('../../../tmp/contact.jpg',quality=88)
