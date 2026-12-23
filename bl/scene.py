import bpy, bmesh, math, random, sys, json, time, os
import numpy as np, wave
from mathutils import Vector, Matrix, noise
random.seed(4)
T0,DUR,FPS=35.55,15.0,24
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
C=sc.collection
def V(*a): return Vector(a)
ENVF=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'env.json')))
def env(t): return ENVF[max(0,min(len(ENVF)-1,int(round((t-T0)*FPS))))]
# ---------- materials ----------
def mat(name,col,rough=.6,metal=0,sss=0,bump=0,bscale=300,coat=0,emit=None,estr=1,sheen=0,var=0,vscale=6,alpha=1,trans=0,ior=1.45):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    def s(k,v):
        if k in b.inputs: b.inputs[k].default_value=v
    lin=lambda c: tuple(((x/255)/12.92 if x/255<=.04045 else (((x/255)+.055)/1.055)**2.4) for x in c)+(1,)
    c=lin(col); s('Base Color',c); s('Roughness',rough); s('Metallic',metal)
    if sss: s('Subsurface Weight',sss); s('Subsurface Scale',.012); b.inputs['Subsurface Radius'].default_value=(1,.45,.25)
    if coat: s('Coat Weight',coat)
    if sheen: s('Sheen Weight',sheen); s('Sheen Roughness',.5)
    if trans: s('Transmission Weight',trans); s('IOR',ior)
    if emit: s('Emission Color',lin(emit)); s('Emission Strength',estr)
    tc=nt.nodes.new('ShaderNodeTexCoord')
    if var:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=vscale; n.inputs['Detail'].default_value=6
        nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
        r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
        e[0].position=.3; e[1].position=.7
        e[0].color=tuple(x*(1-var) for x in c[:3])+(1,); e[1].color=tuple(min(1,x*(1+var)) for x in c[:3])+(1,)
        nt.links.new(n.outputs['Fac'],r.inputs['Fac']); nt.links.new(r.outputs['Color'],b.inputs['Base Color'])
    if bump:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bscale; n.inputs['Detail'].default_value=3
        nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.004
        nt.links.new(n.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
SKIN=mat('skin',(190,126,88),.48,sss=.55,bump=.12,bscale=190,var=.08,vscale=14)
SKIN2=mat('skinA',(198,140,106),.55,sss=.55,bump=.22,bscale=120,var=.1,vscale=18)
LIP=mat('lip',(150,74,66),.35,sss=.4)
DARK=mat('mouth',(46,14,14),.5); TEETH=mat('teeth',(232,224,208),.25,sss=.2); TONG=mat('tongue',(160,70,70),.45)
HAIR=mat('hair',(26,19,17),.38); GHAIR=mat('ghair',(196,190,182),.4)
EYEW=mat('eyew',(238,234,228),.15,sss=.2,coat=1); IRIS=mat('iris',(82,44,20),.12,coat=1,var=.45,vscale=260)
PUP=mat('pupil',(6,4,3),.05,coat=1); GLINT=mat('glint',(255,255,255),.1,emit=(255,250,240),estr=3)
KURTA=mat('kurta',(30,112,112),.85,bump=.5,bscale=420,sheen=.35,var=.07)
KURTA2=mat('kurtatrim',(232,190,110),.5,metal=.3,bump=.4,bscale=500)
SCARF=mat('scarf',(178,40,34),.85,bump=.5,bscale=380,sheen=.4,var=.1)
PANT=mat('pant',(66,52,46),.9,bump=.4,bscale=380,sheen=.2)
SAREE=mat('saree',(236,226,204),.8,bump=.45,bscale=460,sheen=.45,var=.04)
BORDER=mat('border',(150,28,34),.55,bump=.35,bscale=500,sheen=.3)
ZARI=mat('zari',(214,164,64),.32,metal=1,bump=.5,bscale=700)
GOLD=mat('gold',(255,193,78),.19,metal=1,bump=.05,bscale=250,var=.08,vscale=60)
RUBY=mat('ruby',(170,8,22),.05,coat=1,trans=.35,ior=1.76)
BRASS=mat('brass',(214,158,80),.28,metal=1,var=.18,vscale=12,bump=.08,bscale=60)
STEEL=mat('steel',(190,190,188),.3,metal=1)
WALL=mat('wall',(116,148,120),.92,bump=.6,bscale=70,var=.1,vscale=2.2)
WALL2=mat('wallup',(233,205,160),.93,bump=.6,bscale=70,var=.08,vscale=2)
WOOD=mat('wood',(112,66,36),.42,bump=.2,bscale=90,var=.35,vscale=9)
WOOD2=mat('wood2',(150,92,50),.5,bump=.25,bscale=90,var=.3,vscale=7)
FLOOR=mat('floor',(146,70,48),.34,bump=.18,bscale=40,var=.2,vscale=3)
ROPE=mat('rope',(196,160,108),.9,bump=.8,bscale=300,var=.2,vscale=40)
RED=mat('red',(160,36,30),.75,sheen=.4,bump=.4,bscale=300)
PAPER=mat('paper',(240,232,212),.8,bump=.3,bscale=200)
INK=mat('ink',(70,60,60),.6); GLASSF=mat('frame',(84,48,28),.4)
SKY=mat('sky',(255,214,160),1,emit=(255,206,140),estr=3.2)
LEAF=mat('leaf',(70,124,44),.55,sss=.2,var=.3,vscale=30)
# ---------- geometry ----------
def obj(name,me,m=None,parent=None):
    o=bpy.data.objects.new(name,me); C.objects.link(o)
    if m: o.data.materials.append(m)
    if parent: o.parent=parent
    return o
def smooth(me):
    for p in me.polygons: p.use_smooth=True
def frombm(bm,m,parent=None,sm=True,name='m'):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if sm: smooth(me)
    return obj(name,me,m,parent)
def ell(c,r,m=None,parent=None,rot=None,sub=4):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    M=Matrix.Translation(c)@(rot if rot else Matrix())@Matrix.Diagonal((*r,1))
    bm.transform(M); return frombm(bm,m,parent)
def box(c,s,m,parent=None,bev=.01,rot=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    bm.transform(Matrix.Diagonal((*s,1)))
    o=frombm(bm,m,parent,sm=False); o.location=c
    if rot: o.rotation_euler=rot
    if bev:
        md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=3
        smooth(o.data); o.data.set_sharp_from_angle(angle=math.radians(40))
    return o
def fuse(objs,m,vox,sm=4,parent=None):
    bm=bmesh.new()
    for o in objs:
        t=o.data.copy(); t.transform(o.matrix_basis); bm.from_mesh(t); bpy.data.meshes.remove(t); bpy.data.objects.remove(o)
    o=frombm(bm,m)
    md=o.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=vox; md.use_smooth_shade=True
    if sm:
        s=o.modifiers.new('s','SMOOTH'); s.iterations=sm; s.factor=.6
    dg=bpy.context.evaluated_depsgraph_get()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me; smooth(me)
    if parent: o.parent=parent
    return o
def lathe(prof,m,parent=None,seg=72,sx=1,sy=1,folds=0,nf=11,fz=None,c=(0,0,0)):
    # prof list of (r,z)
    bm=bmesh.new(); rings=[]
    for k,(r,z) in enumerate(prof):
        ring=[]
        f=folds*(fz(k/(len(prof)-1)) if fz else 1)
        for i in range(seg):
            an=i/seg*math.tau
            rr=r*(1+f*(math.sin(an*nf+noise.noise(V(an,z*3,0))*2)*.6+noise.noise(V(math.cos(an)*3,math.sin(an)*3,z*5))*.8))
            ring.append(bm.verts.new((c[0]+rr*math.cos(an)*sx,c[1]+rr*math.sin(an)*sy,c[2]+z)))
        rings.append(ring)
    for A,B in zip(rings,rings[1:]):
        for i in range(seg): bm.faces.new((A[i],A[(i+1)%seg],B[(i+1)%seg],B[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bm.normal_update()
    return frombm(bm,m,parent)
def curve(pts,rad,m,parent=None,res=6,bres=4,caps=True):
    cu=bpy.data.curves.new('c','CURVE'); cu.dimensions='3D'; cu.bevel_depth=1; cu.bevel_resolution=bres; cu.use_fill_caps=caps
    setc(cu,pts,rad); cu.resolution_u=res
    return obj('c',cu,m,parent)
def setc(cu,pts,rad):
    cu.splines.clear(); s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for i,p in enumerate(pts):
        s.points[i].co=(*p,1); s.points[i].radius=rad[i] if isinstance(rad,(list,tuple)) else rad
def multi(strands,m,parent=None,bres=2):
    cu=bpy.data.curves.new('h','CURVE'); cu.dimensions='3D'; cu.bevel_depth=1; cu.bevel_resolution=bres; cu.use_fill_caps=True
    for pts,rad in strands:
        s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
        for i,p in enumerate(pts): s.points[i].co=(*p,1); s.points[i].radius=rad[i]
    return obj('h',cu,m,parent)
def torus(c,R,r,m,parent=None,rot=(0,0,0),n=96,nm=20,twist=0):
    pts=[]
    bm=bmesh.new(); rings=[]
    for i in range(n):
        u=i/n*math.tau; ring=[]
        for j in range(nm):
            v=j/nm*math.tau
            rr=r*(1+.12*math.sin(v*4+u*twist) if twist else 1)
            ring.append(bm.verts.new(((R+rr*math.cos(v))*math.cos(u),(R+rr*math.cos(v))*math.sin(u),rr*math.sin(v))))
        rings.append(ring)
    for i in range(n):
        A,B=rings[i],rings[(i+1)%n]
        for j in range(nm): bm.faces.new((A[j],B[j],B[(j+1)%nm],A[(j+1)%nm]))
    o=frombm(bm,m,parent); o.location=c; o.rotation_euler=rot; return o
def empty(loc,parent=None):
    e=bpy.data.objects.new('e',None); C.objects.link(e); e.location=loc
    if parent: e.parent=parent
    return e
def bangle(parent=None,R=.047,loc=(0,0,0),rot=(0,0,0)):
    e=empty(loc,parent); e.rotation_euler=rot
    torus((0,0,0),R,.0062,GOLD,e,twist=60,n=240)
    for z in (-.0075,.0075): torus((0,0,z),R,.0017,GOLD,e)
    for i in range(18):
        an=i/18*math.tau; p=V(math.cos(an),math.sin(an),0)*(R+.0068)
        ell(p,(.0032,.0032,.0032),RUBY,e,sub=3)
        an2=an+math.pi/18; ell(V(math.cos(an2),math.sin(an2),0)*(R+.0065),(.0018,)*3,GOLD,e,sub=2)
    return e
# ---------- face ----------
def surf_y(head,x,z):
    hit,loc,n,i=head.ray_cast(V(x,-1,z),V(0,1,0))
    return loc.y if hit else -.15
def make_head(parent,old=False,female=False):
    sk=SKIN2 if old else SKIN
    P=[ell((0,0,.035),(.172,.165,.178)),ell((0,-.018,-.045),(.150,.140,.125)),
       ell((0,-.075,-.108),(.072,.062,.052)),ell((-.082,-.092,-.04),(.064,.056,.052)),ell((.082,-.092,-.04),(.064,.056,.052)),
       ell((0,-.172,-.012),(.036 if not female else .031,.038,.031)),ell((0,-.155,.025),(.020,.028,.052)),
       ell((-.024,-.160,-.022),(.022,.022,.018)),ell((.024,-.160,-.022),(.022,.022,.018)),
       ell((-.072,-.130,.072),(.058,.030,.020)),ell((.072,-.130,.072),(.058,.030,.020))]
    h=fuse(P,sk,.0058,sm=7)
    # eye sockets
    me=h.data
    for v in me.vertices:
        for sx in (-.064,.064):
            d=math.hypot((v.co.x-sx)/1.25,v.co.z-.022)
            if d<.05 and v.co.y<-.08: v.co.y+=.03*(1-(d/.05)**2)
        if old:
            z=v.co.z
            if v.co.y<-.07:
                if .085<z<.16 and abs(v.co.x)<.1: v.co.y+=.0022*max(0,math.sin(z*330))**6
                for s in (-1,1):
                    lx=s*(.034+(-.02-z)*.55)
                    if -.085<z<-.01: v.co.y+=.006*math.exp(-((v.co.x-lx)/.005)**2)
    h.parent=parent
    bpy.context.view_layer.update()
    for s in (-1,1):
        ear=fuse([ell((s*.172,.008,.0),(.022,.040,.050)),ell((s*.172,.008,-.035),(.016,.022,.022))],sk,.004,3,parent)
        curve([(s*.190,-.006,.026),(s*.196,.008,.008),(s*.192,.0,-.018)],.006,sk,parent)
    eyes=[];lids=[]
    for s in (-1,1):
        ec=V(s*.064,-.106,.022)
        ell(ec,(.043,.040,.043),EYEW,parent)
        g=empty(ec,parent); eyes.append(g)
        ell((0,-.0375,0),(.0235,.008,.0235),IRIS,g); ell((0,-.0438,0),(.0115,.0035,.0115),PUP,g)
        ell((-.008,-.047,.009),(.0042,.0018,.0042),GLINT,g,sub=2); ell((.008,-.0465,-.007),(.002,.001,.002),GLINT,g,sub=2)
        for up in (1,-1):
            bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=48,radius=1)
            bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<-.02 or v.co.y>.4],context='VERTS')
            bm.transform(Matrix.Diagonal((.0465,.0445,.0465,1)))
            l=frombm(bm,sk,parent); l.location=ec
            if up<0: l.scale.z=-1
            md=l.modifiers.new('s','SOLIDIFY'); md.thickness=.0025
            lids.append((l,up))
            if up>0:
                rim=[(math.sin(a_)*.0468,-math.cos(a_)*.0448,0) for a_ in np.linspace(-1.2,1.2,22)]
                curve(rim,[.0008+.0026*math.sin(math.pi*i/21) for i in range(22)],GHAIR if old else HAIR,l,bres=2)
    brows=[]
    for s in (-1,1):
        b=empty((s*.068,0,.092),parent); brows.append((b,s))
        st=[]
        for i in range(150 if not female else 90):
            u=random.random(); x=(u-.5)*.085; z=.012*math.sin(u*math.pi)+random.uniform(-.006,.006)*(1 if not female else .5)
            X=s*.068+x
            y=surf_y(h,X,.092+z)-.002
            st.append(([(x,y,z),(x+s*.009,y-.004,z+.001),(x+s*.018,y+.001,z-.002)],[.0013,.0011,.0002]))
        multi(st,GHAIR if old else HAIR,b,bres=1)
    # mouth
    mz=-.070; my=surf_y(h,0,mz)
    cav=ell((0,my+.004,mz),(.03,.008,.004),DARK,parent)
    teeth=box((0,my-.001,mz+.006),(.036,.006,.008),TEETH,parent,bev=.002)
    tong=ell((0,my+.0,mz-.01),(.018,.006,.006),TONG,parent)
    up=curve([(0,0,0),(1,0,0)],.001,LIP,parent,bres=5); lo=curve([(0,0,0),(1,0,0)],.001,LIP,parent,bres=5)
    cy={x:surf_y(h,x,mz) for x in np.linspace(-.05,.05,21)}
    ys=lambda x: float(np.interp(x,list(cy.keys()),list(cy.values())))
    def mouth(o,smile,wid=.044):
        W=wid*(1-.18*o+.08*max(0,smile)); op=.030*o
        pu=[];pl=[];r1=[];r2=[]
        for i in range(25):
            u=i/24*2-1; x=u*W; k=1-u*u
            zc=mz+smile*.016*(u*u-.35)
            zu=zc+op*.25*k; zl=zc-op*.75*k
            y=ys(x)-.004
            pu.append((x,y,zu+.0025*k-.0012*math.exp(-(u*5)**2))); pl.append((x,y+.001,zl-.004*k))
            r1.append(.0012+(.0042 if not old else .0030)*k**.6); r2.append(.0012+(.0058 if not old else .0040)*k**.6)
        setc(up.data,pu,r1); setc(lo.data,pl,r2)
        cz=mz+smile*.016*-.35-op*.25
        cav.location=(0,0,0)
        cav.scale=(1,1,1)
        M=cav.data
        if not hasattr(mouth,'base'): pass
        cav.scale=(W*.8/.03,1,max(.15,(op*.5+.001)/.004)); cav.location=(0,my+.004,mz)
        cav.location=((0, (my+.004)*(1-1), cz-mz*max(.15,(op*.5+.001)/.004)))
        cav.location.y=0
        teeth.hide_render=bool(o<.18); teeth.location.z=mz+op*.25-.006-.004*(1-o)
        tong.hide_render=bool(o<.3); tong.location=(0,0,0); tong.location.z=-op*.45
    def blink(c,squint=0):
        for l,u in lids:
            l.rotation_euler.x=(math.radians(-38+18*squint)*(1-c)+math.radians(32)*c) if u>0 else (math.radians(38-14*squint)*(1-c)+math.radians(2)*c)
    def brow(worry,lift=0):
        for b,s in brows:
            b.rotation_euler.y=s*worry*.38
            b.location.z=.092+lift*.014+max(0,worry)*.006
    def look(x,z):
        for g in eyes: g.rotation_euler=(z*.35,0,x*.45)
    return dict(h=h,mouth=mouth,blink=blink,brow=brow,look=look,sk=sk)
def hand(sk,curl=.35,thumb=1,s=1):
    P=[ell((0,0,0),(.047,.041,.021)),ell((-.035,0,0),(.03,.03,.022))]
    for i,(yy,L) in enumerate(zip((-.029,-.0095,.0105,.029),(.062,.072,.069,.054))):
        pts=[V(.028,yy,0)]; d=V(1,yy*.8,0).normalized(); ang=0
        for k in range(3):
            ang+=curl*.62
            pts.append(pts[-1]+V(d.x*math.cos(ang),d.y*math.cos(ang),math.sin(ang))*L/3)
        for a_,b_,r0,r1 in zip(pts,pts[1:],(.0112,.0102,.0093),(.0102,.0093,.0085)):
            for k in range(7):
                u=k/6; P.append(ell(a_.lerp(b_,u),(r0+(r1-r0)*u,)*3,sub=2))
    ty=-s*.034
    pts=[V(-.022,ty*.8,.0),V(.012,ty*1.5,.012),V(.034,ty*1.7,.026),V(.05,ty*1.65,.038)]
    for a_,b_,r0,r1 in zip(pts,pts[1:],(.019,.0135,.0112),(.0135,.0112,.0098)):
        for k in range(8):
            u=k/7; P.append(ell(a_.lerp(b_,u),(r0+(r1-r0)*u,)*3,sub=2))
    return fuse(P,sk,.0032,sm=4)
class Arm:
    def __init__(s,root,sh,side,cloth,sk,r=(.062,.043,.031),sleeve=.93,trim=KURTA2,female=False,bang=False):
        s.sh=V(*sh); s.side=side; s.r=r; s.sl=sleeve
        s.up=curve([(0,0,0),(0,0,1)],.01,cloth,root,bres=8)
        s.fa=curve([(0,0,0),(0,0,1)],.01,sk,root,bres=8)
        s.cuff=torus((0,0,0),(r[2]+.006),.006,trim,root,n=48,nm=12)
        s.hand=hand(sk,.3,s=side); s.hand.parent=root; s.hand.rotation_mode='QUATERNION'
        s.bang=[]
        if bang:
            for i in range(2): s.bang.append(bangle(root,R=.033))
    def pose(s,wrist,fdir,pn,L1=.27,L2=.25):
        W=V(*wrist); d=W-s.sh; D=max(.05,min(d.length,L1+L2-.002)); n=d.normalized(); W=s.sh+n*D
        a_=(L1*L1-L2*L2+D*D)/(2*D); hh=math.sqrt(max(0,L1*L1-a_*a_))
        pole=V(s.side*.8,.35,-.55); pole=(pole-n*pole.dot(n)).normalized()
        E=s.sh+n*a_+pole*hh
        path=[];rad=[]
        N=36
        for i in range(N+1):
            u=i/N
            # smooth elbow
            p=(s.sh.lerp(E,u).lerp(E.lerp(W,u),u))*.45+(s.sh.lerp(E,min(1,u*2)) if u<.5 else E.lerp(W,(u-.5)*2))*.55
            path.append(p)
            r=s.r[0]+(s.r[1]-s.r[0])*min(1,u*2) if u<.5 else s.r[1]+(s.r[2]-s.r[1])*(u-.5)*2
            rad.append(r*(1+.05*math.sin(u*47)*math.exp(-((u-.5)/.2)**2)))
        cut=int(N*s.sl)
        setc(s.up.data,path[:cut+1],[x*1.12 for x in rad[:cut+1]])
        setc(s.fa.data,path[max(0,cut-3):],rad[max(0,cut-3):])
        fd=(path[-1]-path[-4]).normalized()
        s.cuff.location=path[cut]; s.cuff.rotation_mode='QUATERNION'; s.cuff.rotation_quaternion=V(0,0,1).rotation_difference((path[cut]-path[cut-2]).normalized())
        s.cuff.scale=[(rad[cut]*1.12+.001)/(s.r[2]+.006)]*3
        X=V(*fdir).normalized(); Z=V(*pn); Z=(Z-X*Z.dot(X)).normalized(); Y=Z.cross(X)
        s.hand.location=W+X*.04; s.hand.rotation_quaternion=Matrix((X,Y,Z)).transposed().to_quaternion()
        for i,b in enumerate(s.bang):
            b.location=W-fd*(.014+.02*i); b.rotation_mode='QUATERNION'; b.rotation_quaternion=V(0,0,1).rotation_difference(fd)
        return W+X*.05
def hairclumps(parent,head,col,n,region,L=.07,r=.0042,flow=None,lift=.01):
    st=[]; tries=0
    while len(st)<n and tries<n*30:
        tries+=1
        u=random.uniform(-1,1); th=random.uniform(0,math.tau); d=V(math.sqrt(1-u*u)*math.cos(th),math.sqrt(1-u*u)*math.sin(th),u)
        hit,loc,no,i=head.ray_cast(d*1.0+V(0,0,.02),-d)
        if not hit or not region(loc): continue
        t=flow(loc,no); t=(t-no*t.dot(no)).normalized()
        p=loc.copy(); pts=[p-no*.004]; tw=Vector((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-1,1)))*.35
        for k in range(1,7):
            q=k/6
            off=no*(lift*math.sin(q*2.6)+.004)
            curl=no.cross(t)*math.sin(q*5+tries)*.007
            pts.append(p+(t+tw*q)*L*q+off+curl-V(0,0,.02*q*q))
        rr=r*random.uniform(.6,1.2)
        st.append((pts,[rr,rr,rr*.92,rr*.8,rr*.6,rr*.4,rr*.08]))
    multi(st,col,parent,bres=2)
def haircap(parent,head,m,region,th=.014,groove=.0028,freq=260,part=0):
    bm=bmesh.new(); bm.from_mesh(head.data); bm.normal_update()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not region(v.co)],context='VERTS')
    bm.normal_update()
    for v in bm.verts:
        p=v.co; n=v.normal
        edge=.25 if v.is_boundary else 1
        wave_=math.sin((p.x*(1 if p.x>part else -1)*.6+p.z*.9+noise.noise(p*14)*.02)*freq)
        v.co=p+n*(th*edge+groove*wave_*edge+noise.noise(p*30)*.003*edge)
    o=frombm(bm,m,parent)
    md=o.modifiers.new('s','SMOOTH'); md.iterations=1; md.factor=.4
    return o
def neck_and(root,z,sk,r=.058):
    curve([(0,.0,z-.09),(0,-.005,z+.07)],r,sk,root,bres=10)
# ---------- Bholaram ----------
def make_bhola():
    R=empty((0,0,0))
    for s in (-1,1):
        curve([(s*.082,0,.80),(s*.088,-.004,.45),(s*.092,0,.09)],[.082,.062,.047],PANT,R,bres=8)
        fuse([ell((s*.096,-.035,.045),(.062,.11,.042)),ell((s*.094,.01,.06),(.05,.055,.045))],WOOD,.006,4,R)
    lathe([(.16,.66),(.178,.70),(.170,.80),(.150,.92),(.158,1.02),(.175,1.12),(.182,1.19),(.168,1.245),(.12,1.285),(.06,1.30)],KURTA,R,sy=.72,folds=.022,nf=9,fz=lambda u:max(0,1-u*1.5))
    torus((0,0,1.295),.066,.011,KURTA2,R)
    curve([(0,-.108,1.26),(0,-.120,1.12),(0,-.111,.95)],.008,KURTA2,R)
    for z in (1.23,1.17,1.11,1.05): ell((0,-.127 if z>1.06 else -.122,z),(.010,.006,.010),ZARI,R)
    # gamchha
    for s in (-1,1):
        pts=[(s*.05,.06,1.315),(s*.115,.0,1.31),(s*.105,-.095,1.24),(s*.082,-.135,1.12),(s*.085,-.132,.98),(s*.09,-.132,.86)]
        P=[Vector(p) for p in pts]
        curve(P,[.03,.035,.036,.033,.031,.033],SCARF,R,bres=8)
        for i in range(14):
            x=s*.09+(i-7)*.0045; curve([(x,-.132,.862),(x+random.uniform(-.004,.004),-.134,.815)],.0018,SCARF,R,bres=1)
    neck_and(R,1.36,SKIN)
    H=empty((0,-.005,1.505),R); F=make_head(H)
    h=F['h']
    def reg(p): return p.z>.14-max(0,p.y+.02)*.9 or (p.y>.04 and p.z>-.06) or (abs(p.x)>.14 and p.z>.02 and p.y>-.04)
    hreg=lambda p:reg(p) and not(p.y<-.06 and p.z<.135) and not(abs(p.x)>.165 and p.z<.075)
    haircap(H,h,HAIR,hreg,th=.016)
    hairclumps(H,h,HAIR,2600,hreg,L=.07,r=.0017,flow=lambda p,n:V(.9,-.2 if p.z>.15 else .1,-.35 if abs(p.x)>.11 else .15),lift=.024)
    st=[]
    for i in range(260):
        x=random.uniform(-.085,.10); z=random.uniform(.135,.17)
        y=surf_y(h,x,z)-.006
        k=random.uniform(.8,1.2)
        st.append(([(x,y+.008,z-.006),(x+.022*k,y-.020*k,z+.020*k),(x+.055*k,y-.012,z+.024*k),(x+.085*k,y+.022,z+.010)],[.0022,.0021,.0015,.0002]))
    multi(st,HAIR,H,bres=1)
    st=[]
    for i in range(700):
        u=random.uniform(-1,1); x=u*.068; z=-.047-.012*abs(u)**1.5+random.uniform(-.006,.008)
        y=surf_y(h,x,z)-.002
        s=1 if u>0 else -1; e=1-abs(u)*.4
        st.append(([(x,y,z),(x+s*.012,y-.009,z-.006*e),(x+s*.026,y-.004,z-.011+.02*max(0,abs(u)-.6))],[.0019,.0015,.0002]))
    multi(st,HAIR,H,bres=1)
    st=[]
    for i in range(2500):
        x=random.uniform(-.13,.13); z=random.uniform(-.16,-.045)
        if abs(x)<.055 and z>-.10: continue
        y=surf_y(h,x,z)
        if y>-.02 or y==-.15: continue
        st.append(([(x,y+.001,z),(x+random.uniform(-.001,.001),y-.0022,z-.0015)],[.00055,.0001]))
    multi(st,HAIR,H,bres=0)
    A=[Arm(R,(-.166,0,1.21),-1,KURTA,SKIN),Arm(R,(.166,0,1.21),1,KURTA,SKIN)]
    for s in (-1,1): ell((s*.162,0,1.207),(.072,.068,.072),KURTA,R,sub=5)
    return dict(R=R,H=H,F=F,A=A)
# ---------- Amma ----------
def sheet(fn,nu,nv,m,parent,th=.006):
    bm=bmesh.new(); g=[[bm.verts.new(fn(i/nu,j/nv)) for j in range(nv+1)] for i in range(nu+1)]
    for i in range(nu):
        for j in range(nv): bm.faces.new((g[i][j],g[i+1][j],g[i+1][j+1],g[i][j+1]))
    bm.normal_update(); o=frombm(bm,m,parent)
    md=o.modifiers.new('so','SOLIDIFY'); md.thickness=th; md.offset=0
    return o
def make_amma():
    R=empty((0,0,0))
    for s in (-1,1):
        fuse([ell((s*.07,-.06,.035),(.048,.095,.032))],SKIN2,.006,3,R); curve([(s*.07,-.09,.062),(s*.07,-.13,.038)],.008,RED,R)
    lathe([(.215,.05),(.212,.12),(.192,.3),(.172,.5),(.158,.68),(.140,.82),(.122,.92)],SAREE,R,sy=.8,folds=.05,nf=14,fz=lambda u:1-u*.7)
    lathe([(.219,.052),(.217,.10)],BORDER,R,sy=.8,folds=.05,nf=14,fz=lambda u:1-u*.1,seg=72)
    torus((0,0,.108),.213,.003,ZARI,R).scale=(1,.8,1)
    lathe([(.122,.90),(.128,1.0),(.146,1.09),(.150,1.14),(.126,1.19),(.085,1.215),(.05,1.225)],BORDER,R,sy=.72)
    # pallu across torso
    def pl(u,v):
        z=.80+v*.43-u*.02
        x=-.17+u*.20+v*.20
        r=np.interp(z,[.8,.92,1.0,1.09,1.14,1.19,1.23],[.145,.128,.134,.152,.156,.134,.08])
        q=max(-.98,min(.98,x/(r+.008)))
        y=-math.sqrt(1-q*q)*(r+.012)*.74-.006*math.sin(u*19+v*3)-.004
        return (x,y,z)
    sheet(pl,30,30,SAREE,R)
    for uu in (0,1):
        curve([Vector(pl(uu,j/30))+V(0,-.005,0) for j in range(31)],.009,BORDER,R)
        curve([Vector(pl(uu,j/30))+V(.012 if uu==0 else -.012,-.009,0) for j in range(31)],.0028,ZARI,R)
    neck_and(R,1.26,SKIN2,.046)
    torus((0,-.012,1.235),.062,.004,GOLD,R,rot=(math.radians(18),0,0))
    H=empty((0,-.008,1.385),R); H.scale=(.95,.95,.95); F=make_head(H,old=True,female=True)
    h=F['h']
    def reg(p): return (p.z>.125 or (abs(p.x)>.125 and p.z>.02 and p.y>-.09)) and p.y<.05
    haircap(H,h,GHAIR,reg,th=.007,groove=.0016,freq=420)
    hairclumps(H,h,GHAIR,1800,reg,L=.07,r=.0008,flow=lambda p,n:V(1 if p.x>0 else -1,.55,-.45),lift=.005)
    # glasses
    for s in (-1,1):
        torus((s*.066,-.168,.018),.048,.0032,GOLD,H,rot=(math.pi/2,0,0),n=64,nm=10)
        curve([(s*.113,-.165,.028),(s*.168,-.11,.032),(s*.19,.0,.022),(s*.186,.02,-.01)],.0028,GOLD,H)
    curve([(-.019,-.170,.03),(0,-.186,.04),(.019,-.170,.03)],.003,GOLD,H)
    ell((0,surf_y(h,0,.115)-.001,.115),(.011,.004,.011),RED,H)
    for s in (-1,1): ell((s*.182,-.012,-.058),(.012,)*3,GOLD,H)
    ell((.028,surf_y(h,.028,-.022)-.002,-.022),(.0045,)*3,GOLD,H)
    # ghoonghat: head drape
    def gh(u,v):
        an=(u-.5)*math.radians(316)  # 0 = back
        k=v
        # path from front rim (v=0) over skull to shoulders (v=1)
        front=abs(u-.5)*2
        sa=math.sin(an); ca=math.cos(an)
        el=(u-.5)*math.pi*1.62
        x0=.202*math.sin(el); z0=.045+.190*math.cos(el); y0=-.085+.02*abs(math.sin(el))
        if k<.5:
            q=k/.5
            x=x0*(1+.06*math.sin(q*math.pi)); y=y0+q*.245; z=.045+(z0-.045)*(1-.32*q*q)
            y+=.0
        else:
            q=(k-.5)/.5
            x=x0*(1-.32*q)*(1+.04*math.sin(u*40)*q); y=.16+.02*math.sin(q*3); z=.045+(z0-.045)*.68*(1-q)-q*.30
        if z0<-.02: z-= (-.02-z0)*.6*(1-k)
        wr=.004*math.sin(u*55+v*6)*(.3+v)
        return (x*(1+wr*2),y+wr,z)
    sheet(gh,64,30,SAREE,H,th=.005)
    curve([Vector(gh(i/80,0))+V(0,-.004,0) for i in range(81)],.011,BORDER,H,bres=6)
    curve([Vector(gh(i/80,0.03))+V(0,-.008,.001) for i in range(81)],.0028,ZARI,H)
    A=[Arm(R,(-.135,0,1.14),-1,BORDER,SKIN2,r=(.05,.033,.024),sleeve=.45,trim=ZARI,bang=True),
       Arm(R,(.135,0,1.14),1,BORDER,SKIN2,r=(.05,.033,.024),sleeve=.45,trim=ZARI,bang=True)]
    for s in (-1,1): ell((s*.13,0,1.14),(.058,.058,.058),BORDER,R)
    return dict(R=R,H=H,F=F,A=A)
# ---------- room ----------
def room():
    box((0,1.45,.60),(7,.1,1.2),WALL,bev=0)
    box((0,1.45,2.35),(7,.1,2.3),WALL2,bev=0)
    box((0,1.385,1.21),(7,.04,.045),WOOD)
    for i in range(16):
        for j in range(6):
            box((-3.6+j*1.2+(i%3)*.4,1.3-i*.25,-.05),(1.19,.242,.1),FLOOR,bev=.006)
    # window
    wx,wz=-1.25,1.78
    box((wx,1.39,wz),(.72,.02,.82),SKY,bev=0)
    for dx in (-.39,0,.39): box((wx+dx,1.36,wz),(.055,.06,.88),WOOD2,bev=.008)
    for dz in (-.43,0,.43): box((wx,1.36,wz+dz),(.83,.06,.055),WOOD2,bev=.008)
    box((wx,1.33,wz-.47),(.94,.14,.04),WOOD2)
    for i in range(5): curve([(wx-.3+i*.15,1.365,wz-.4),(wx-.3+i*.15,1.365,wz+.4)],.007,STEEL)
    # plant on sill
    lathe([(.04,0),(.062,.09),(.07,.095)],RED,c=(wx+.25,1.3,wz-.45))
    for i in range(70):
        d=V(random.uniform(-1,1),random.uniform(-.6,.2),random.uniform(0,1.4)).normalized()
        p=V(wx+.25,1.3,wz-.35)+d*random.uniform(.03,.1)
        ell(p,(.026,.012,.005),LEAF,rot=d.to_track_quat('X','Z').to_matrix().to_4x4(),sub=2)
    # shelf with vessels
    box((.62,1.32,1.86),(1.15,.2,.035),WOOD2)
    for x in (.14,1.1): box((x,1.36,1.80),(.035,.11,.09),WOOD2)
    x=.14
    for i in range(6):
        k=i%3
        if k==0: lathe([(.03,0),(.075,.03),(.085,.08),(.06,.135),(.038,.155),(.052,.19)],BRASS,c=(x,1.3,1.878))
        elif k==1:
            lathe([(.05,0),(.055,.01),(.055,.17),(.045,.19),(.05,.21)],STEEL,c=(x,1.31,1.878))
        else: lathe([(.045,0),(.05,.13),(.038,.15),(.04,.19)],mat('j%d'%i,(176,96,40),.12,coat=1,trans=.5),c=(x,1.31,1.878))
        x+=.19
    # clock
    cx,cz=1.42,2.2
    ell((cx,1.385,cz),(.17,.012,.17),PAPER); torus((cx,1.375,cz),.17,.018,WOOD,rot=(math.pi/2,0,0))
    for i in range(12):
        an=i/12*math.tau; box((cx+.14*math.sin(an),1.368,cz+.14*math.cos(an)),(.007,.004,.022),INK,bev=0,rot=(0,an,0))
    curve([(cx,1.362,cz),(cx+.06,1.362,cz+.04)],.007,INK); curve([(cx,1.36,cz),(cx-.02,1.36,cz+.115)],.005,INK)
    # framed calendar
    box((-.25,1.385,2.05),(.36,.02,.46),PAPER)
    box((-.25,1.372,2.17),(.32,.008,.16),mat('cal',(226,120,40),.6,var=.3,vscale=20))
    ell((-.25,1.36,2.17),(.05,.006,.05),mat('sun',(255,200,80),.5,emit=(255,190,70),estr=.6))
    for i in range(6):
        for j in range(4): box((-.37+i*.048,1.372,2.02-j*.048),(.022,.004,.018),INK,bev=0)
    # charpai
    ox,oy=1.28,.82
    for dx in (-.55,.55):
        for dy in (-.25,.25):
            lathe([(.028,0),(.04,.05),(.028,.1),(.045,.25),(.03,.3),(.042,.42),(.042,.5)],WOOD,c=(ox+dx,oy+dy,0))
    for dy in (-.25,.25): curve([(ox-.55,oy+dy,.45),(ox+.55,oy+dy,.45)],.032,WOOD)
    for dx in (-.55,.55): curve([(ox+dx,oy-.25,.45),(ox+dx,oy+.25,.45)],.032,WOOD)
    st=[]
    for i in range(44):
        x=ox-.52+i*.0242; st.append(([(x,oy-.25,.475),(x+.0,oy,.462),(x,oy+.25,.475)],[.0065]*3))
    for j in range(20):
        y=oy-.23+j*.0242; st.append(([(ox-.55,y,.477),(ox,y,.465),(ox+.55,y,.477)],[.0065]*3))
    multi(st,ROPE)
    fuse([ell((ox+.3,oy,.55),(.2,.17,.085))],RED,.012,2)
    # trunk and pot, left
    box((-1.45,1.05,.22),(.75,.42,.44),mat('trunk',(52,92,112),.35,metal=.6,var=.25,vscale=8),bev=.03)
    for dx in (-.25,.25): box((-1.45+dx,.835,.22),(.04,.012,.45),BRASS)
    lathe([(.09,0),(.19,.09),(.205,.19),(.14,.30),(.08,.34),(.11,.40),(.115,.41)],BRASS,c=(-1.62,1.02,.44))
# ---------- lights ----------
def light(kind,loc,power,color,size=1,target=(0,0,1.1),spread=None):
    l=bpy.data.lights.new('l',kind); l.energy=power; l.color=color
    if kind=='AREA': l.size=size
    if kind=='SPOT': l.spot_size=spread; l.spot_blend=.8; l.shadow_soft_size=size
    o=obj('l',l); o.location=loc; o.rotation_euler=(V(*target)-V(*loc)).to_track_quat('-Z','Y').to_euler(); return o
room()
B=make_bhola(); M=make_amma()
light('AREA',(-1.9,-1.5,2.6),62,(1,.83,.62),1.1)
light('AREA',(2.4,-1.8,1.5),17,(.62,.74,1),1.8)
light('AREA',(-1.25,1.22,1.85),22,(1,.62,.30),.6,target=(.3,-.2,1.0))
light('SPOT',(1.3,.95,2.75),90,(1,.74,.45),.07,target=(0,-.1,1.35),spread=math.radians(48))
light('AREA',(0,.3,3.0),14,(1,.9,.78),2.0,target=(0,.6,0))
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True
bg=wd.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(.09,.075,.07,1); bg.inputs['Strength'].default_value=1
cam=bpy.data.cameras.new('cam'); co=obj('cam',cam); sc.camera=co
cam.sensor_width=36; cam.dof.use_dof=True
pair=[bangle(None,R=.052),bangle(None,R=.052)]
# ---------- animation ----------
def sm(a_,b_,t):
    x=min(1,max(0,(t-a_)/(b_-a_))); return x*x*(3-2*x)
def lerp(a_,b_,u): return tuple(x+(y-x)*u for x,y in zip(a_,b_))
def keys(t,K):
    if t<=K[0][0]: return K[0][1]
    for (t0,v0),(t1,v1) in zip(K,K[1:]):
        if t<=t1: return lerp(v0,v1,sm(t0,t1,t))
    return K[-1][1]
BL=[1.3,3.9,6.1,8.4,11.2,13.6]
def blinkv(t,off=0):
    return max([max(0,1-abs(t-b-off)/.11) for b in BL])
def setcam(loc,tgt,lens,fstop,focus):
    co.location=loc; co.rotation_euler=(V(*tgt)-V(*loc)).to_track_quat('-Z','Y').to_euler()
    cam.lens=lens; cam.dof.aperture_fstop=fstop; cam.dof.focus_distance=(V(*focus)-V(*loc)).length
def frame(t):
    at=T0+t
    shot = 0 if t<4.75 else (1 if t<9.95 else (2 if t<12.6 else 3))
    br=math.sin(t*2.1)*.004
    B['R'].location=(-.36,0,0); B['R'].rotation_euler=(0,0,math.radians(20))
    M['R'].location=(.37,-.02,0); M['R'].rotation_euler=(0,0,math.radians(-22))
    b,m=B,M
    bA,mA=b['A'],m['A']
    give=sm(6.0,8.6,t)      # bangles travel
    # Bholaram
    worry=keys(t,[(0,(1,)),(4.8,(1,)),(6.6,(.25,)),(9.8,(.45,)),(11.8,(.7,)),(13.4,(.2,))])[0]
    smile_b=keys(t,[(0,(-.55,)),(4.8,(-.45,)),(8.8,(.15,)),(11.0,(0,)),(13.2,(.55,))])[0]
    hrot=keys(t,[(0,(.22,.0,-.05)),(2.2,(.24,.06,.08)),(4.4,(.10,0,.20)),(6.0,(.02,0,.30)),(8.6,(.24,0,.24)),(10.0,(.05,0,.34)),(13.2,(.0,0,.30)),(13.6,(.16,0,.30)),(14.1,(.0,0,.30)),(14.5,(.10,0,.30)),(15,(.04,0,.30))])
    b['H'].rotation_euler=(hrot[0],hrot[1],hrot[2]); b['H'].location.z=1.505+br
    restL=((-.215,-.05,.80),(0,-.05,-1),(1,0,0)); restR=((.215,-.05,.80),(0,-.05,-1),(-1,0,0))
    headL=((-.19,-.14,1.50),(.45,.1,.9),(.9,.3,0))
    recvL=((-.07,-.335,1.04),(.55,-.83,.05),(.1,0,1)); recvR=((.15,-.315,1.04),(-.35,-.93,.05),(-.1,0,1))
    holdL=((-.075,-.20,1.13),(.85,-.45,.25),(.1,-.2,1)); holdR=((.085,-.20,1.13),(-.85,-.45,.25),(-.1,-.2,1))
    def ph(t,K):
        return tuple(keys(t,[(k,v[i]) for k,v in K]) for i in range(3))
    bl=ph(t,[(0,restL),(.6,restL),(1.6,headL),(3.3,headL),(4.3,restL),(5.2,restL),(6.6,recvL),(9.2,recvL),(10.6,holdL)])
    brr=ph(t,[(0,restR),(5.2,restR),(6.6,recvR),(9.2,recvR),(10.6,holdR)])
    if 1.6<t<3.3: bl=((bl[0][0],bl[0][1],bl[0][2]+.012*math.sin(t*9)),bl[1],bl[2])
    wl=bA[0].pose(*bl); wr=bA[1].pose(*brr)
    fb=b['F']; fb['mouth'](0,smile_b,.042); fb['blink'](blinkv(t,.0))
    fb['brow'](worry)
    lx=keys(t,[(0,(0,-.5)),(2.2,(-.4,-.6)),(3.6,(.1,-.3)),(4.6,(.7,0)),(6.2,(.7,-.15)),(8.0,(.45,-.8)),(9.6,(.45,-.8)),(10.3,(.75,-.05)),(13,(.75,-.05)),(13.6,(.35,-.6))])
    fb['look'](*lx)
    # Amma
    talk = 10.22<=t<13.75
    op=float(env(at)) if talk else 0
    mh=keys(t,[(0,(.06,0,-.10)),(4.6,(.04,0,-.30)),(6.4,(.14,0,-.34)),(8.8,(.10,-.04,-.34)),(10.2,(-.02,-.06,-.36)),(13,(.04,-.08,-.34)),(15,(.02,-.06,-.34))])
    m['H'].rotation_euler=(mh[0]+op*.05,mh[1],mh[2]); m['H'].location.z=1.385+br*.8
    mrL=((-.17,-.09,.77),(0,-.08,-1),(1,0,0)); mrR=((.17,-.09,.77),(0,-.08,-1),(-1,0,0))
    offL=((-.085,-.27,1.06),(.15,-.98,.05),(0,0,1)); offR=((.05,-.27,1.06),(-.15,-.98,.05),(0,0,1))
    giveL=((-.10,-.37,1.085),(.1,-1,-.12),(0,0,1)); giveR=((.04,-.37,1.085),(-.1,-1,-.12),(0,0,1))
    blessR=((.15,-.34,1.25),(-.45,-.75,.45),(-.3,-.3,-.9))
    ml=ph(t,[(0,mrL),(4.2,mrL),(5.6,offL),(6.4,offL),(8.0,giveL),(9.2,giveL),(10.4,mrL)])
    mr=ph(t,[(0,mrR),(4.2,mrR),(5.6,offR),(6.4,offR),(8.0,giveR),(9.2,giveR),(10.5,blessR),(13.4,blessR),(14.6,mrR)])
    ml_w=mA[0].pose(*ml); mr_w=mA[1].pose(*mr)
    fm=m['F']
    sm_m=keys(t,[(0,(.1,)),(5.5,(.55,)),(9.6,(.6,)),(10.2,(.25,)),(13.4,(.7,))])[0]
    fm['mouth'](min(1,op*1.15),sm_m,.040); fm['blink'](blinkv(t,.45),squint=.25)
    fm['brow'](keys(t,[(0,(.35,)),(9.8,(.15,)),(11.8,(.55,)),(13.6,(.1,))])[0],lift=op*.4)
    fm['look'](*keys(t,[(0,(-.2,-.3)),(5,(-.7,0)),(6.8,(-.55,-.7)),(9,(-.55,-.6)),(10.1,(-.75,.1))]))
    # the pair of bangles
    bpy.context.view_layer.update()
    mw=M['R'].matrix_world; bw=B['R'].matrix_world
    pm=mw@((ml_w+mr_w)/2+V(0,0,.033)); pb=bw@((wl+wr)/2+V(0,0,.036))
    u=sm(8.0,8.8,t)
    vis=t>=4.6
    p=pm.lerp(pb,u)
    for i,g in enumerate(pair):
        g.location=p+V((i-.5)*.07,(i-.5)*-.02,(i)*.006)
        g.rotation_euler=(math.radians(62+8*math.sin(t*.8+i)),math.radians((i-.5)*24),math.radians(12*math.sin(t*.6)+i*20))
        for c in [g]+list(g.children): c.hide_render=not vis
    # camera
    bz=V(-.36,0,1.47)
    if shot==0:
        u=sm(0,4.75,t); setcam(lerp((.42,-2.25,1.50),(.22,-1.80,1.49),u),(-.22,0,1.33),lerp((55,),(62,),u)[0],1.0,(-.36,-.15,1.5))
    elif shot==1:
        u=sm(4.75,9.95,t); P=p
        setcam(lerp((-.10,-2.55,1.62),(-.05,-2.12,1.55),u),lerp((0,-.15,1.37),(tuple(p)[0]*.5,-.2,1.35),u),lerp((55,),(61,),u)[0],1.4,tuple(p))
    elif shot==2:
        u=sm(9.95,12.6,t); setcam(lerp((-.30,-1.72,1.46),(-.24,-1.50,1.44),u),(.30,-.04,1.35),72,1.1,(.33,-.18,1.39))
    else:
        u=sm(12.6,15,t); setcam(lerp((0,-2.55,1.45),(0,-2.95,1.48),u),(0,0,1.18),48,1.6,(0,-.15,1.35))
# ---------- render settings ----------
sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'
cy.use_adaptive_sampling=True; cy.adaptive_threshold=.03; cy.adaptive_min_samples=8
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
cy.max_bounces=6; cy.diffuse_bounces=3; cy.glossy_bounces=4; cy.transmission_bounces=6; cy.sample_clamp_indirect=6
cy.caustics_reflective=False; cy.caustics_refractive=False
sc.render.use_persistent_data=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.25
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.compression=15
def render(t,path,res=100,samples=48):
    sc.render.resolution_x,sc.render.resolution_y=1920,1080; sc.render.resolution_percentage=res
    cy.samples=samples; frame(t); sc.render.filepath=path; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='still':
        res=int(sys.argv[2]); spp=int(sys.argv[3])
        for t in sys.argv[4:]:
            t0=time.time(); render(float(t),os.path.abspath(f's_{t}.png'),res,spp); print('STILL',t,time.time()-t0,flush=True)
    else:
        spp=int(sys.argv[2]); shard,n=int(sys.argv[3]),int(sys.argv[4])
        os.makedirs('frames',exist_ok=True)
        cy.adaptive_threshold=.02
        sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=98
        for f in range(shard,int(DUR*FPS),n):
            t0=time.time(); render(f/FPS,os.path.abspath(f'frames/{f:04d}.jpg'),100,spp); print('F',f,round(time.time()-t0,1),flush=True)
