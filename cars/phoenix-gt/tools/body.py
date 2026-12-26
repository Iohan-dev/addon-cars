"""An original 1977 GT design study. No donor geometry or game assets."""
import argparse
from functools import lru_cache
from math import sin, cos, pi, sqrt
import numpy as np
from geometry import Model
from refine import refine
from cabin import cabin
from identity import CAR, ROOT, key

body = CAR['body']
R, W = body['wheel_radius'],body['wheel_width']
A, T = body['wheelbase']/2,body['track']/2


def pchip(xs,ys,x):
    """Monotone cubic through the stations: smooth, and never beyond its neighbours."""
    xs,ys=np.asarray(xs,float),np.asarray(ys,float)
    h=np.diff(xs); delta=np.diff(ys)/h
    slope=np.zeros_like(ys)
    for i in range(1,len(xs)-1):
        if delta[i-1]*delta[i]>0:
            w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]
            slope[i]=(w1+w2)/(w1/delta[i-1]+w2/delta[i])
    slope[0],slope[-1]=delta[0],delta[-1]
    i=int(np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2))
    t=(x-xs[i])/h[i]
    return ((2*t**3-3*t**2+1)*ys[i]+(t**3-2*t**2+t)*h[i]*slope[i]
            +(-2*t**3+3*t**2)*ys[i+1]+(t**3-t**2)*h[i]*slope[i+1])


def bezier(a,c,b,t):
    return (1-t)**2*np.asarray(a)+2*(1-t)*t*np.asarray(c)+t**2*np.asarray(b)


SHOULDER=8  # index of the shoulder line in a side section


def wheel(m,x,d,finish,spokes):
    center = np.array([x,d*T,R])
    m.part('wheel_'+('front' if x>0 else 'rear')+('_left' if d>0 else '_right'),center,'X')
    h = W/2
    m.lathe('rubber',center,1,[(-h,.203),(-h-.003,.255),(-h,.302),(-h+.006,.322),(-h+.019,R),
            (h-.019,R),(h-.006,.322),(h,.302),(h+.003,.255),(h,.203),(-h,.203)],64)
    lip=h+.002
    m.lathe('bright',center,1,[(-lip,.198),(-lip,.214),(lip,.214),(lip,.198),
            (h-.03,.18),(-h+.03,.18),(-lip,.198)],48)
    m.cylinder('steel',center,1,.183,.143)
    face=center+[0,d*(h-.021),0]
    if spokes=="radial":
        for i in range(8):
            t=i*pi/4
            m.box(finish,face+[.115*cos(t),0,-.115*sin(t)],(.156,.025,.039),t)
    else:
        # Five tapered, stepped cast spokes. The lip and tire dimensions stay fixed.
        for i in range(5):
            t=i*2*pi/5+pi/2
            radial=np.array([cos(t),0,sin(t)])
            across=np.array([-sin(t),0,cos(t)])
            ring=[]
            for r,w in ((.049,.042),(.117,.029),(.199,.036)):
                base=face+radial*r
                section=[base+across*w*k+[0,d*h,0] for k,h in
                         ((-1,-.009),(-.83,.01),(0,.018),(.83,.01),(1,-.009))]
                if ring:
                    m.strip(finish,ring,section,(0,d,0))
                    m.strip('steel',[ring[0],ring[-1]],[section[0],section[-1]],(0,-d,0))
                ring=section
        m.lathe('bright',center,1,[(d*.118,.189),(d*.12,.194),(d*.119,.202)],48)
    m.cylinder(finish,face,1,.067,.045)
    m.cylinder('dark',face+[0,d*.024,0],1,.039,.012)
    for i in range(5):
        t=i*2*pi/5
        m.cylinder('bright',face+[.051*cos(t),d*.025,.051*sin(t)],1,.007,.008,8)


def validate_options(options):
    if (options.keys()!=CAR['options'].keys() or
            any(v not in CAR['options'][k] for k,v in options.items())):
        raise ValueError('Invalid combination of GT parts')


def build(options):
    validate_options(options)
    m=Model()
    # Cache unpainted component geometry only. Every build owns its material table.
    for component in (shell(options['stripe']), axles(options['wheels'],options['spokes']),
                      equipment(options['hood'],options['deck'],options['exhaust'])):
        for name,groups in component.faces.items():
            pivot,axis=component.pivots[name]
            if name in m.pivots:
                previous,old_axis=m.pivots[name]
                if old_axis!=axis or not np.array_equal(previous,pivot):
                    raise ValueError("Part has an inconsistent pivot: "+name)
            m.part(name,pivot,axis)
            for material,faces in groups.items():
                m.faces[name][material].extend(faces)
                m.tags[name][material].extend(component.tags[name][material])
    graphite=options['paint']=='graphite'
    for name,color,metal,rough in [
        ('paint',CAR['finish'][options['paint']],.46,.24),('accent',CAR['finish']['accent'],.35,.31),
        ('upholstery',CAR['finish'][options['interior']],0,.7),('dark','#212128',.23,.41),
        ('engine_enamel',CAR['finish']['ember'],.4,.34),
        ('mirror_caps','#000000' if graphite else CAR['finish']['ember'],.46,.10 if graphite else .24),
        ('pinstripe',CAR['finish']['accent'],.35,.31),('stripe','#181B20',.31,.36),
        ('rubber','#1B1C20',0,.89),('bright','#D8D5C9',.78,.23),
        ('steel','#555360',.66,.4),('glass','#344854',.31,.13),('lens','#E6EDF0',.1,.05),
        ('bronze','#B88444',.58,.35),('plate','#F6EED4',.05,.44)]:
        m.material(name,color,metal,rough)
    m.materials['glass']['alphaMode']='BLEND'
    m.materials['glass']['pbrMetallicRoughness']['baseColorFactor'][3]=.38
    m.materials['lens']['alphaMode']='BLEND'
    m.materials['lens']['pbrMetallicRoughness']['baseColorFactor'][3]=.16
    for side_name in ('left','right'):
        # Full-colour emission with per-role strength; the lamp shader gates it by lamp
        # state. Tail 2 and brake 8 are Vehicle Forge's own defaults (light_assignments.py).
        for name,color,strength in [('low_beam','#FFF2CA',3),('high_beam','#F0EAD7',3),
                           ('brake_light','#E21721',24),('tail_light','#A81318',10),
                           ('reverse','#FFF7DE',3),('indicator_front','#F89018',4),
                           ('indicator_rear','#F65318',4)]:
            m.material(name+'_'+side_name,color,.08,.22,1,strength)
    return m


@lru_cache(maxsize=4)
def axles(finish,spokes):
    m=Model()
    for d in (1,-1):
        for x in [-A,A]:
            wheel(m,x,d,finish,spokes)
    return m


@lru_cache(maxsize=2)
def shell(stripe):
    m=Model()
    p,b,q='paint','bright','dark'
    m.part('chassis')
    m.box(q,(0,0,.222),(4.55,1.25,.077))
    m.box(q,(-.14,0,.249),(2.16,1.63,.054))
    # Longitudinal stations give the coupe a high rear hip and low front fender.
    stations=np.array([(-2.36,.84,.786),(-2.16,.89,.812),(-1.41,.951,.858),
        (-.86,.919,.805),(-.1,.894,.788),(.82,.914,.811),(1.38,.944,.799),
        (2.06,.91,.744),(2.36,.835,.681)])
    def contour(x):
        return [pchip(stations[:,0],a,x) for a in stations.T[1:]]
    def edge(x,d):
        width,z=contour(x)
        return np.array([x,d*(width-.092),z])
    door_a,door_b=-.77,.79
    def lid(x,y):
        # Hood and trunk crown: 20 mm camber at the centre line.
        return contour(x)[1]+.015+.02*(1-(min(abs(y),.52)/.52)**2)
    def door(d):
        m.part('door_'+('left' if d==1 else 'right'),(door_b,d*.918,.50),'Y')
    def side(x,d):
        w,z=contour(x)
        offset=abs(abs(x)-A)
        low=R+sqrt(max(0,.387**2-offset**2)) if offset<=.387 else .199
        # Rocker tuck, gently convex flank, shoulder line, then a rounded fillet onto
        # the top surfaces. Control points are the original section.
        p0,p1=(w-.046,low),(w,low+.38*(z-low))
        p2,p3=(w-.008,z-.043),(w-.092,z)
        pts=[]
        for a,c,b in ((p0,(w-.004,low+.08*(z-low)),p1),(p1,(w+.002,(p1[1]+p2[1])/2),p2),
                      (p2,(w-.02,z-.004),p3)):
            pts+= [bezier(a,c,b,t) for t in (0,.25,.5,.75)]
        pts.append(np.array(p3))
        return [(x,d*y,z) for y,z in pts]
    xs=sorted(set([*stations[:,0],door_a,door_b,-1.58,.94,-1.555,-1.21,-.717,.782,.89,
            *[j*A+k for j in [-1,1] for k in [-.412,-.39,.39,.412]],
            *[j*A+.38699*cos(i*pi/24) for j in [-1,1] for i in range(25)]]))
    # Extra stations so the plan and profile curves read smooth between the originals.
    xs=sorted(set(xs+[x for x in np.round(np.arange(-2.32,2.33,.08),4)
                      if min(abs(x-v) for v in xs)>.02]))
    for d in (1,-1):
        label='left' if d==1 else 'right'
        for a,c in zip(xs,xs[1:]):
            on_door=door_a<=a and c<=door_b
            if on_door:
                door(d)
            else:
                m.part('chassis')
            sa,sb=side(a,d),side(c,d)
            m.strip(p,sa,sb,(0,d,0))
            if -1.555<=a and c<=.89:
                def sill(x):
                    u=[-1.555,-1.21,-.717,.782,.89]
                    return (x,d*np.interp(x,u,[.791,.838,.82,.814,.782]),
                            np.interp(x,u,[.856,.854,.811,.813,.814]))
                m.strip(p,[sa[-1],sb[-1]],[sill(a),sill(c)],(0,d,0))
            if abs(abs((a+c)/2)-A)<.412:
                m.beam('steel',sa[0],sb[0],.008)
                m.strip(q,[sa[0],sb[0]],[(a,d*.617,sa[0][2]),(c,d*.617,sb[0][2])])
            if stripe=='gold':
                def line(x,side):
                    pt=np.array(side[SHOULDER])+[0,d*.005,0]
                    return [pt,pt+[0,d*.003,-.021]]
                m.strip('pinstripe',line(a,sa),line(c,sb),(0,d,0))
        door(d)
        for x in (door_a,door_b):
            pts=side(x,d)
            for a,c in zip(pts,pts[1:]):
                m.beam(q,a,c,.005)
        m.box(b,(-.583,d*.915,.684),(.156,.027,.024))
        m.box(q,(.565,d*.893,.843),(.068,.175,.03))
        m.box('mirror_caps',(.59,d*.985,.875),(.12,.13,.079),round=.03)
        m.box(b,(.527,d*.985,.875),(.011,.115,.069))
        # Carry the inner trim, latch and armrest with the outer door skin.
        m.box('upholstery',(-.002,d*.803,.576),(1.498,.060,.384))
        m.box(q,(-.002,d*.778,.738),(1.494,.037,.051))
        m.box('upholstery',(-.063,d*.736,.566),(.62,.092,.057))
        m.box(b,(.144,d*.748,.672),(.164,.027,.022))
        for x in (door_a,door_b):
            lip=side(x,d)
            m.strip(p,lip,[(x,d*.787,pt[2]) for pt in lip])
        m.box(p,(0,d*.807,.341),(1.509,.09,.088))
        m.box('upholstery',(0,d*.798,.772),(1.487,.085,.038))
        m.part('chassis')
        for end,mat in [(1,'indicator_front_'+label),(-1,'tail_light_'+label)]:
            w,z=contour(2.08*end)
            a=-d*.22*end
            m.box(q,(end*2.08,d*(w-.002),.489),(.186,.027,.057),a,2)
            m.box(mat,(end*2.08,d*(w+.011),.489),(.158,.012,.038),a,2)
        for x in (.855,.903,.951):
            m.box(q,(x,d*(contour(x)[0]-.001),.571),(.022,.014,.151),-.17)
        m.box(q,(0,d*.877,.214),(1.94,.055,.061))
        m.box(q,(0,d*.824,.268),(1.584,.129,.077))
        m.box(b,(0,d*.901,.241),(1.88,.014,.012))
    cabin(m)
    # Structural tubs and simplified V8 for the open-panel study.
    m.part('chassis')
    m.box(q,(1.577,0,.418),(1.375,1.194,.082))
    m.box(q,(.938,0,.607),(.067,1.548,.373))
    m.box(q,(2.106,0,.548),(.091,1.122,.285))
    for i in range(-9,10):
        m.box('steel',(2.052,i*.051,.564),(.017,.016,.246))
    m.box('steel',(1.507,0,.546),(.788,.451,.19))
    for d in (-1,1):
        m.box(q,(1.596,d*.625,.54),(1.339,.065,.312))
        m.box(q,(1.585,d*.696,.716),(1.341,.175,.03),.071)
        m.box('engine_enamel',(1.498,d*.23,.626),(.646,.207,.139),-.33*d,0)
        for i in range(4):
            x=1.252+.163*i
            m.beam('bright',(x,d*.312,.614),(x+.1,d*.439,.46),.031)
        for i in range(3):
            m.box('bright',(1.495,d*(.187+.036*i),.698+i*.012),(.597,.018,.018))
    m.cylinder('bright',(1.504,0,.728),2,.203,.058)
    m.cylinder(q,(1.504,0,.76),2,.185,.018)
    m.cylinder('accent',(1.504,0,.772),2,.069,.012)
    m.box(q,(-1.914,0,.474),(.763,1.23,.067))
    m.box(q,(-1.564,0,.662),(.036,1.55,.345))
    for d in (-1,1):
        m.box(q,(-1.92,d*.606,.638),(.744,.043,.322))
        m.box(q,(-1.92,d*.682,.792),(.715,.18,.033),-.061)
    for i in range(-5,6):
        m.box('rubber',(-1.918,i*.101,.515),(.626,.016,.02))
    # Independent hood and trunk, including their own trim.
    for a,c in zip(xs,xs[1:]):
        if a>=.94:
            m.part('hood',(.94,0,.81),'X')
        elif c<=-1.58:
            m.part('trunk',(-1.58,0,.842),'X')
        else:
            m.part('chassis')
        def crown(x):
            # Right fender rise, cambered lid, left fender rise; shared end points.
            w,h=contour(x)
            z=h+.015 if .94<=x or x<=-1.58 else .748
            ey=w-.092
            rise=[(ey+(.52-ey)*t,h+(z-h)*sin(pi/2*t)) for t in (0,.25,.5,.75,1)]
            mid=[(x,y,lid(x,y)) for y in np.linspace(-.52,.52,9)]
            return ([(x,-y,zz) for y,zz in rise],mid,[(x,y,zz) for y,zz in rise[::-1]])
        if a>=.94 or c<=-1.58:
            # The front fenders stay in place as the hood lifts off the latch.
            (ra,ma,la),(rc,mc,lc)=crown(a),crown(c)
            if a>=.94:
                m.part('chassis')
                m.strip(p,ra,rc,(0,0,1))
                m.strip(p,la,lc,(0,0,1))
                m.part('hood',(.94,0,.81),'X')
                ca,cc=ma,mc
            else:
                ca,cc=ra+ma[1:]+la[1:],rc+mc[1:]+lc[1:]
            m.strip(p,ca,cc,(0,0,1))
            lower_a,lower_c=np.array(ca)-[0,0,.014],np.array(cc)-[0,0,.014]
            m.strip(q,lower_a,lower_c,(0,0,-1))
            for k in (0,-1):
                m.strip(p,[ca[k],cc[k]],[lower_a[k],lower_c[k]])
            if a in (.94,-2.36):
                m.strip(p,ca,lower_a)
            if c in (2.36,-1.58):
                m.strip(p,cc,lower_c)
            for d in [-1,1]:
                def pin(x,lo,hi):
                    return [(x,d*y,lid(x,y)+.002) for y in np.linspace(lo,hi,5)]
                if stripe=='gold':
                    m.strip('stripe',pin(a,0,.316),pin(c,0,.316),(0,0,1))
                    m.strip('pinstripe',pin(a,.327,.343),pin(c,.327,.343),(0,0,1))
                m.strip(q,pin(a,.511,.519),pin(c,.511,.519),(0,0,1))
        elif a>=door_b or c<=-1.31:
            m.strip(p,[edge(a,-1),edge(a,1)],[edge(c,-1),edge(c,1)],(0,0,1))
    m.part('trunk',(-1.58,0,.842),'X')
    for d in (-1,1):
        m.beam(p,(-1.62,d*.454,.825),(-2.30,d*.454,.78),.018)
        m.beam(p,(-1.66,d*.445,.811),(-2.28,d*.065,.779),.017)
    m.part('hood',(.94,0,.81),'X')
    for d in (-1,1):
        for j,k in ((.974,1.38),(1.38,2.06),(2.06,2.329)):
            m.beam(p,(j,d*.47,contour(j)[1]-.014),(k,d*.47,contour(k)[1]-.014),.017)
    # Smoked glazing divided by A pillars, wide sail panels and waist trim.
    m.part('greenhouse')
    for d in [-1,1]:
        front=(.89,d*.782,.814)
        top=(.184,d*.628,1.232)
        back=(-.735,d*.619,1.261)
        tail=(-1.555,d*.791,.856)
        sidefront=(.782,d*.814,.813)
        doorpost=(-.717,d*.82,.811)
        rear=(-1.21,d*.838,.854)
        roofside=(-.674,d*.667,1.245)
        m.panel(p,[back,roofside,rear,tail],(0,d,1))
        m.panel(p,[front,top,sidefront],(0,d,1))
        m.panel(p,[roofside,back,top],(0,0,1))
        m.panel('glass',[roofside,doorpost,rear],(0,d,0))
        m.slab(p,top,front,.085,.036,(0,d,.8))
        m.slab(p,roofside,rear,.05,.03,(0,d,.3))
        m.slab(p,tail,back,.085,.04,(0,d,1))
        m.beam(b,doorpost,rear,.014)
        m.beam(b,roofside,top,.014)
        door(d)
        m.panel('glass',[doorpost,roofside,top,sidefront],(0,d,0))
        m.beam(b,sidefront,doorpost,.014)
        m.beam(q,doorpost,roofside,.021)
        m.beam(b,top,sidefront,.014)
        m.part('greenhouse')
    for f,zf,wf,r,zr,wr,mat in [(.89,.814,.782,.184,1.232,.628,'glass'),
            (.184,1.232,.628,-.735,1.261,.619,p),
            (-.735,1.261,.619,-1.555,.856,.791,'glass')]:
        def span(x,z,w):
            return [(x,w*i/8,z+.036*(1-(i/8)**2)) for i in range(-8,9)]
        m.strip(mat,span(f,zf,wf),span(r,zr,wr),(0,0,1))
        if mat=='glass':
            for at in [span(f,zf,wf),span(r,zr,wr)]:
                for start,end in zip(at,at[1:]):
                    m.beam(q,start,end,.012)
            x,z,w=(f,zf,wf) if f>0 else (r,zr,wr)
            m.strip(p,span(x,z,w),[(x,w*i/8,.75) for i in range(-8,9)])
        if mat==p:
            for d in (-1,1):
                m.slab(p,(f,d*wf,zf+.004),(r,d*wr,zr+.004),.075,.032,(0,d*.4,1))
            m.strip('upholstery',[(x,y,z-.012) for x,y,z in span(f,zf,wf)],
                    [(x,y,z-.012) for x,y,z in span(r,zr,wr)],(0,0,-1))
    # Recessed split grille, four round lamps, split tails and clean plate planes.
    m.part('chassis')
    for d in [-1,1]:
        suffix='_left' if d==1 else '_right'
        m.box(p,(d*2.314,0,.434 if d==1 else .485),(.095,1.661,.488 if d==1 else .59),round=.035)
        bumper(m,d)
        m.box(q,(d*2.36,0,.239),(.073,1.575,.061),round=.02)
        m.box('plate',(d*2.447,0,.342),(.017,.322,.146))
        m.box(q,(2.37,d*.421,.558),(.034,.782,.21))
        for j in range(5):
            m.box('steel',(2.391,d*.238,.488+j*.034),(.012,.354,.01))
        for y in [.512,.708]:
            lamp=np.array([2.40,d*y,.565])
            m.lathe(b,lamp,0,[(-.022,.093),(.012,.094),(.021,.092),(.026,.086),(.026,.079),
                              (.02,.076),(.012,.076)],48)
            # Sealed beam: chrome reflector bowl, small bulb, clear domed lens.
            m.lathe(b,lamp,0,[(.012,.076),(.002,.07),(-.008,.058),(-.014,.042),
                              (-.017,.026),(-.018,.016)],48)
            m.lathe(('low_beam' if y>.6 else 'high_beam')+suffix,lamp,0,
                    [(-.018,.016),(-.006,.017),(.004,.012),(.009,.0)],24)
            m.lathe('lens',lamp,0,[(.012,.075),(.019,.07),(.025,.058),(.029,.04),(.031,.0)],48)
        m.box('indicator_front'+suffix,(2.398,d*.682,.275),(.023,.215,.046))
        m.box(q,(-2.38,d*.442,.603),(.051,.735,.186))
        m.box(b,(-2.372,d*.442,.603),(.05,.751,.202))
        for i,role in enumerate(('tail_light','brake_light','indicator_rear')):
            m.box(role+suffix,(-2.412,d*(.389+i*.158),.603),(.022,.144,.117))
        m.box('reverse'+suffix,(-2.412,d*.231,.602),(.025,.128,.116))
    m.box('accent',(2.402,0,.556),(.029,.031,.211))
    m.box(q,(-2.378,0,.603),(.05,.187,.186))
    m.cylinder(b,(-2.413,0,.603),0,.061,.025)
    m.cylinder(q,(-2.429,0,.603),0,.046,.012)
    return m


def bumper(m,end):
    """Chrome blade that wraps round the corners, with a rubber rub strip."""
    b=np.radians(np.linspace(-84,84,43))
    def plan(out):
        x=2.10+(.30+out)*np.abs(np.cos(b))**.5
        y=(.87+out)*np.sign(np.sin(b))*np.abs(np.sin(b))**.5
        return np.stack([end*x,y,np.full_like(x,.372)],1)
    def section(dn,dz,n=16):
        t=np.linspace(0,2*pi,n,endpoint=False)
        return [(-end*dn*np.sign(cos(a))*abs(cos(a))**.5,dz*np.sign(sin(a))*abs(sin(a))**.5) for a in t]
    m.sweep('bright',plan(0),section(.032,.05))
    m.sweep('rubber',plan(.03),section(.008,.013,12))


@lru_cache(maxsize=8)
def equipment(hood,deck,exhaust):
    m=Model()
    p,b,q='paint','bright','dark'
    m.part('hood',(.94,0,.81),'X')
    if hood=='induction':
        m.box(q,(1.47,0,.846),(.72,.49,.106),.047)
        m.box(q,(1.834,0,.839),(.014,.416,.043))
        m.box(b,(1.844,0,.839),(.015,.018,.046))
    if deck=='lip':
        m.part('trunk',(-1.58,0,.842),'X')
        m.box(p,(-2.276,0,.867),(.132,1.717,.075),.22)
        m.box(q,(-2.344,0,.865),(.015,1.677,.024))
    m.part('chassis')
    for d in (-1,1):
        for offset in ((0,) if exhaust=='dual' else (-.051,.051)):
            y=d*(.619+offset)
            r=.046 if exhaust=='dual' else .039
            m.lathe(b,(-2.309,y,.169),0,[(-.156,r-.007),(-.154,r),(.142,r),
                                           (.142,r-.007),(-.156,r-.007)])
            m.cylinder(q,(-2.448,y,.169),0,r-.006,.008)
    return m


def export(variant, options, inspect=False, directory=ROOT/'art'):
    model=CAR['model']
    car=refine(build(options))
    info=dict(model=model,modelKey=f"0x{key(model):016X}",trim=variant,options=options)
    car.export(directory/f'{variant}.glb',info)
    if inspect:
        car.export(directory/'inspection.glb',info,
                   dict(door_left=-53,door_right=53,hood=-56,trunk=59))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description='Generate the GT models or configure a custom build')
    for slot,parts in CAR['options'].items():
        cli.add_argument('--'+slot,choices=parts)
    selected={k:v for k,v in vars(cli.parse_args()).items() if v is not None}
    if selected:
        export('custom',CAR['factory'] | selected)
    else:
        for variant in CAR['presets']:
            export(variant,CAR[variant],inspect=variant=='club')
