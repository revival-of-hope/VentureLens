import numpy as np,json,math
from PIL import Image, ImageDraw
G=json.load(open('geometry.json'))
def ease(t):
 t=min(1,max(0,t));return t*t*(3-2*t)
def scene(im,kind,u,txt,cx=1300,cy=500):
 # Perspective projection in a normalized orthogonal coordinate frame
 reg=kind=='ols';lab=kind=='lab';track=kind=='path'
 cloud=kind in ('cloud','path')
 angle=.37+.79*u
 co,si=math.cos(angle),math.sin(angle)
 def project(a):
  x,y,z=np.asarray(a).T-.5
  depth=x*si+y*co
  k=660/(1+.17*depth)
  return np.column_stack((cx+k*(co*x-si*y),cy-k*(.68*z+.345*depth))).round().astype(int).tolist()
 draw=ImageDraw.Draw(im)
 def line(a,col='#274362',w=2):draw.line([tuple(p) for p in project(a)],fill=col,width=w)
 for v in np.linspace(0,1,6):
  line([[v,0,0],[v,1,0],[v,1,1]])
  line([[0,v,0],[1,v,0],[1,v,1]])
  line([[0,1,v],[1,1,v],[1,0,v]])
 line([[1,0,0],[0,0,0],[0,1,0],[0,1,1]],'#85a6cd',3)
 for p,t in zip([[.47,0,-.10],[0,.48,-.10],[0,1,1.10]],['营收','总资产','净利润' if cloud else ('次年营收' if reg else '盈利概率')]):
  x,y=project([p])[0];txt(x,y,t,26,'#d0e5ff','mm')
 if cloud:
  a=np.array(G['cloud']);tr=np.array(G['track']);both=tr if track else np.vstack([a,tr])
  a,tr=[(b-both.min(0))/np.ptp(both,axis=0) for b in (a,tr)]
  if not track:
   for i,(x,y) in enumerate(project(a)[:int(len(a)*(.15+.85*ease(u*3)))]):
    r=4+i%3;draw.ellipse((x-r,y-r,x+r,y+r),fill='#51ead6' if a[i,2]>.52 else '#6398fa')
  else:
   n=1+int(7.999*u);line(tr[:max(n,2)],'#42ded1',5) if n>1 else None
   for x,y in project(tr[:n]):draw.ellipse((x-8,y-8,x+8,y+8),'white')
   txt(110,560,str(G['years'][n-1]),95,'#43e1cd')
  if track or u>.34:
   x,y=project([tr[n-1 if track else -1]])[0];r=18+int(4*math.sin(u*32))
   draw.ellipse((x-r,y-r,x+r,y+r),outline='#ffbf56',width=3);draw.ellipse((x-9,y-9,x+9,y+9),'#ffae39')
   txt(x+30,y-8,'GoSun',27,'#ffcd7c')
  return
 data=G['regression' if reg else 'classification'];dots=np.array(data['dots']);dots[:,:2]/=data['xy']
 zlim=21 if reg else 1
 dots[:,2:4]/=zlim
 surf=np.array(data['grid'])/zlim
 def planes(state):
  layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer)
  th=.2+.19*math.sin(math.pi*ease((u-.4)*1.85))
  if state==2:
   v=project([[0,0,th],[1,0,th],[1,1,th],[0,1,th]])
   d.polygon([tuple(p) for p in v],fill=(255,169,52,60),outline=(255,187,79,245),width=4)
   txt(115,650,'阈值   %.2f'%th,45,'#ffb84a')
  else:
   xs=np.arange(0,55,2);x,y=np.meshgrid(xs,xs);z=surf[state][::2,::2]
   pts=project(np.c_[x.ravel()/54,y.ravel()/54,z.ravel()])
   count=27 if lab else int(27*ease((u-.04-.21*state)*3.9))
   for j in range(26,-1,-1):
    for i in range(count-1,-1,-1):
     q=j*28+i
     col=(45,110+int(z[j,i]*72),255,141) if not state else (22,173+int(z[j,i]*72),183,146)
     d.polygon([tuple(pts[q+l]) for l in [0,1,29,28]],fill=col,outline=(173,246,255,104))
  im.paste(layer,(0,0),layer)
 for state in [0,1]:planes(state)
 if not reg and not lab and u>.41:planes(2)
 if not lab:
  obs=project(dots[:,:3]);fit=project(dots[:,[0,1,3]])
  for i,(x,y) in enumerate(obs):
   if reg and u>.63 and i<len(obs)*ease((u-.63)*4):draw.line([(x,y),tuple(fit[i])],'#ffb05b',2)
   r=4;draw.ellipse((x-r,y-r,x+r,y+r),'#a9fff0' if dots[i,4] else '#eeeaff')
 else:
  for i in range(1+int(u>.31)):
   x,y=project([[*(np.array(data['lab'])/data['xy']),data['result'][i]]])[0]
   c=['#bd9bff','#ffb144'][i];draw.ellipse((x-14,y-14,x+14,y+14),c,outline='white',width=3)
   txt(x+24,y-12,['15.8%','42.9%'][i],32,c)

