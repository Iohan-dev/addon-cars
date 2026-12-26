"""Original period cockpit, in the same X-forward metre frame as the body."""
from math import pi, cos, sin
import numpy as np
from identity import CAR

CUSHION = np.array(CAR["cabin"]["front_cushion"])
HUB = np.array(CAR["cabin"]["steering_hub"])
EYE = np.array(CAR["cabin"]["driver_eye"])
TILT = np.radians(CAR["cabin"]["steering_tilt"])
# Axis from the wheel towards the dash: forward and down, like the stock steering joint.
COLUMN = np.array([np.cos(TILT), 0, -np.sin(TILT)])
SETBACK = CAR["cabin"]["seat_setback"]
BACKREST = CAR["cabin"]["backrest_setback"]


def cabin(m):
    q, b, leather = 'dark', 'bright', 'upholstery'
    m.part('interior')
    for d in (1,-1):
        # Front seat behind its anchor, rear bench unchanged.
        for x,y,z,back in ((CUSHION[0]-SETBACK,*CUSHION[1:],BACKREST),(-.703,.392,.374,0)):
            y*=d
            height=.525 if x>-.5 else .424
            m.box(leather,(x,y,z-.047),(.46,.50,.094),round=.02,soft=True)
            m.box(q,(x,y,(z-.094+.276)/2),(.36,.43,z-.094-.276))
            m.box(leather,(x-.212-back,y,z+height/2-.046),(.114,.498,height),-.20,round=.02,soft=True)
            m.box(leather,(x-.272-back,y,z+height+.011),(.13,.314,.136),-.2,round=.014,soft=True)
            for offset in (-.20,.20):
                m.box(leather,(x,y+offset,z-.004),(.443,.08,.092),round=.018,soft=True)
                m.box(leather,(x-.155-back,y+offset,z+height/2-.031),(.08,.08,height*.9),-.2,round=.018,soft=True)
            for i in range(-3,4):
                m.box(leather,(x-.15-back,y+.044*i,z+height/2-.021),(.027,.038,height*.77),-.20)
                m.box(leather,(x+.041,y+.044*i,z+.001),(.33,.038,.008))
        m.box(leather,(-.969,d*.718,.554),(.377,.13,.476),round=.03,soft=True)
        m.box(q,(-.82,d*.784,.517),(.093,.113,.512))
        m.box(q,(.83,d*.782,.512),(.08,.094,.49))
    m.box(q,(-1.246,0,.745),(.402,1.465,.085))
    m.box(q,(-1.036,0,.498),(.057,1.51,.481))
    m.box(q,(.8,0,.485),(.09,1.53,.429))
    # Transmission tunnel, shift boot and ball.
    m.box(q,(-.02,0,.368),(1.22,.223,.184))
    m.box(leather,(-.215,0,.486),(.407,.211,.064))
    m.box('steel',(.149,0,.461),(.213,.14,.025))
    m.lathe('rubber',(.157,0,.469),2,[(0,.059),(.02,.045),(.025,.051),(.06,.022)])
    m.beam(b,(.16,0,.52),(.104,0,.624),.012)
    m.cylinder(q,(.104,0,.625),2,.03,.043)
    m.cylinder('accent',(.104,0,.648),2,.015,.003)
    # Dash pad, glove box, radio and vents.
    m.box(q,(.633,0,.713),(.347,1.50,.216))
    m.box(leather,(.482,0,.706),(.065,1.471,.176),round=.02,soft=True)
    m.box(q,(.448,-.419,.709),(.009,.483,.129))
    m.box(leather,(.44,-.419,.709),(.011,.469,.115))
    m.box(b,(.429,-.419,.733),(.015,.101,.016))
    m.box(q,(.45,0,.623),(.065,.276,.357))
    m.box('steel',(.414,0,.677),(.012,.248,.077))
    m.box('rubber',(.404,0,.678),(.012,.169,.054))
    for i in range(-7,8):
        m.box('accent',(.396,i*.01,.68),(.003,.002,.018 if i%2 else .01))
    for i in range(5):
        m.box('steel',(.414,0,.74+i*.011),(.014,.228,.005))
    for d in (-1,1):
        m.cylinder(b,(.399,.104*d,.678),0,.014,.023,16)
        for j in range(4):
            m.box('steel',(.441,d*.677,.737+j*.013),(.018,.081,.005))
    # Fixed instruments and pedals remain on the interior node.
    m.box('steel',(.437,HUB[1],.723),(.035,.48,.187))
    for y,r,angle in [(.299,.082,2.71),(.485,.082,2.32),(.193,.036,.82),(.591,.036,1.91)]:
        m.cylinder(b,(.413,y,.727),0,r,.021)
        m.cylinder('rubber',(.401,y,.727),0,r*.916,.009)
        def face(t,dist):
            return (.393,y+cos(t)*r*dist,.727+sin(t)*r*dist)
        for i in range(19 if r>.04 else 7):
            t=pi*(-.24+1.48*i/(18 if r>.04 else 6))
            m.beam('plate',face(t,.61 if i%3==0 else .72),face(t,.82),.0018)
        m.beam('accent',(.391,y,.727),face(angle,.72),.0031)
    for y,width in ((.26,.048),(.39,.078),(.53,.067)):
        m.beam('steel',(.82,y,.61),(.74,y,.396),.012)
        m.box('rubber',(.728,y,.396),(.027,width,.089),-.25)
    m.beam('steel',HUB+COLUMN*.03,HUB+COLUMN*.30,.028)
    # Unique transform so the horn, spokes and rim turn without moving the dash.
    m.part('steering_wheel',HUB,'Z')
    m.lathe(q,HUB,0,[(-.012,.149),(-.016,.161),(-.01,.174),(.01,.174),
                      (.016,.161),(.012,.149),(-.012,.149)],48)
    for t in (.04,pi-.04,-pi/2):
        m.box(b,HUB+[0,.094*cos(t),.094*sin(t)],(.016,.129,.031),t,0)
        for delta in (.071,.097,.123):
            m.cylinder(q,HUB+[-.009,delta*cos(t),delta*sin(t)],0,.008,.005,12)
    m.cylinder(b,HUB,0,.056,.041)
    m.cylinder(q,HUB+[-.019,0,0],0,.05,.022)
    m.cylinder('accent',HUB+[-.031,0,0],0,.023,.006)
    m.cylinder(q,HUB+[-.035,0,0],0,.018,.004)
    m.panel('accent',[HUB+[-.038,y,z] for y,z in ((-.015,.009),(0,-.014),(.015,.009),(0,.002))])
    # Tilt the finished wheel about its hub so its axis follows the column.
    c, s = np.cos(TILT), np.sin(TILT)
    turn = np.array([[c,0,-s],[0,1,0],[s,0,c]])
    for mat, faces in m.faces['steering_wheel'].items():
        m.faces['steering_wheel'][mat] = [(np.asarray(f)-HUB)@turn+HUB for f in faces]
