"""Programmed medieval voxel townhouse facade for the opening shot.

This purely geometric pass replaces the incorrect color distribution of part
of the synthesized village plate.  All pixels, bricks, woodgrain and mortar
are produced from fixed pseudo-random seeds and authored polygons.
"""
import cv2
import numpy as np


def add_facade(im, strength=1):
    img=im.copy()
    overlay=np.zeros_like(im)
    mask=np.zeros(im.shape[:2],np.uint8)
    def poly(points,c,a=255):
        q=np.asarray(points,np.int32)
        cv2.fillPoly(overlay,[q],c)
        cv2.fillPoly(mask,[q],a)
    def rect(x0,y0,x1,y1,c,a=255):
        cv2.rectangle(overlay,(x0,y0),(x1,y1),c,-1)
        cv2.rectangle(mask,(x0,y0),(x1,y1),a,-1)
    # Building's massive slate-blue right stone face and plaster return.
    poly([(651,-15),(960,-15),(960,320),(661,322)],(78,72,64))
    rect(690,-4,960,293,(91,79,66))
    poly([(543,-4),(696,-4),(681,257),(548,267),(523,209)],(151,169,194))
    poly([(523,209),(548,267),(668,252),(667,308),(540,310)],(129,133,159))
    poly([(660,31),(711,23),(701,269),(662,267)],(60,62,75))
    # Stonework: staggered rectangular mortar joints, square/granular patches.
    rng=np.random.default_rng(4063)
    for y in range(12,315,20):
        rowoff=12 if (y//20)%2 else 0
        for x in range(703+rowoff,961,38):
            xx=min(x+36,959)
            color=(int(rng.integers(66,98)),int(rng.integers(61,88)),int(rng.integers(52,75)))
            rect(x,y,xx,y+18,color)
            cv2.line(overlay,(x,y),(xx,y),(51,51,55),1)
            cv2.line(overlay,(x,y),(x,y+18),(54,52,55),1)
        for j in range(19):
            xx=int(rng.integers(706,958));yy=y+int(rng.integers(0,17))
            sz=int(rng.integers(1,6))
            rect(xx,yy,min(xx+sz,959),yy+int(rng.integers(1,5)),
                 (int(rng.integers(69,114)),int(rng.integers(65,104)),int(rng.integers(59,92))))
    # Cracked pale stucco and warm light baked into the plaster.
    for k in range(1600):
        x=int(rng.integers(544,671));y=int(rng.integers(0,264))
        if x<540+(y//75)*4:continue
        v=int(rng.integers(-26,26))
        rect(x,y,x+int(rng.integers(1,5)),y+int(rng.integers(1,4)),
             (max(0,min(255,154+v)),max(0,min(255,171+v)),max(0,min(255,195+v))))
    # Dark structural timbers, vertical as well as heavy cross beams.
    rect(792,-5,820,317,(31,34,40))
    rect(796,-5,804,315,(58,56,52))
    rect(827,-5,844,315,(44,43,44))
    rect(541,108,788,131,(35,35,43))
    rect(548,109,784,119,(60,52,54))
    rect(680,92,960,111,(36,34,38))
    for k in range(190):
        x=int(rng.integers(794,845));y=int(rng.integers(0,314))
        c=(int(rng.integers(31,62)),int(rng.integers(32,60)),int(rng.integers(39,69)))
        rect(x,y,min(x+int(rng.integers(1,4)),843),y+int(rng.integers(3,19)),c)
    # Ornate orange-brown timber eave and exposed beams on the left return.
    poly([(550,90),(667,67),(694,86),(558,131)],(50,71,114))
    poly([(550,90),(667,67),(697,79),(568,103)],(69,103,147))
    for x,y in [(557,92),(577,82),(611,79),(658,83)]:
        poly([(x,y),(x+13,y-7),(x+13,y+63),(x+2,y+74)],(42,51,83))
        poly([(x+4,y+2),(x+13,y-4),(x+11,y+55),(x+4,y+62)],(57,75,112))
    # Second-floor doorway/window, lit pots and planter-box balcony.
    rect(746,11,861,116,(15,21,28))
    rect(748,16,860,49,(36,31,32))
    rect(746,5,762,117,(56,48,53))
    rect(851,5,860,118,(40,37,42))
    poly([(736,132),(877,132),(882,155),(731,153)],(40,53,85))
    poly([(731,140),(880,139),(877,164),(733,161)],(53,75,119))
    for x in range(740,876,16):
        rect(x,143,x+8,159,(33,40,65))
        rect(x+1,144,x+6,151,(14,18,31))
    for x,y in [(781,114),(798,105),(818,118),(841,108)]:
        rect(x,y,x+4,142,(37,101,77))
        for dx,dy in [(-6,-14),(4,-21),(9,-9)]:rect(x+dx,y+dy,x+dx+11,y+dy+10,(45,124,79))
    # Doorway: characteristic deep timber-lined cavity at right.
    poly([(844,158),(960,158),(960,304),(848,299)],(13,15,22))
    rect(855,190,960,303,(21,20,30))
    rect(862,192,953,303,(23,31,50))
    rect(845,158,960,177,(38,35,41))
    rect(852,171,960,181,(59,52,54))
    for x in range(856,955,18):rect(x,188,x+7,201,(12,13,22))
    rect(857,263,953,275,(45,57,81))
    rect(854,288,960,306,(37,48,68))
    # Sunlit blockwork at the front edge of the walkway.
    rect(625,306,841,322,(63,78,95))
    # Intensity slider retained for objective comparison/ablation.
    alpha=mask[:,:,None].astype(np.float32)/255*strength
    img=np.clip(img.astype('float32')*(1-alpha)+overlay.astype('float32')*alpha,0,255).astype(np.uint8)
    return img


def add_house_entry(im,strength=.85):
    """Independently authored stone/glass doorway for the 15.9-17.17s shot."""
    img=im.copy()
    lay=np.zeros_like(im);mask=np.zeros(im.shape[:2],np.uint8)
    rng=np.random.default_rng(16019)
    def box(x0,y0,x1,y1,c):
        cv2.rectangle(lay,(x0,y0),(x1,y1),c,-1)
        cv2.rectangle(mask,(x0,y0),(x1,y1),255,-1)
    # Broad structural oak timbers frame a double-pane window and open entry.
    box(0,0,960,82,(34,42,50))
    for x in range(0,960,28):
        box(x,4,x+int(rng.integers(12,28)),5+int(rng.integers(2,5)),
            (int(rng.integers(25,48)),int(rng.integers(34,58)),int(rng.integers(46,75))))
    box(180,75,280,413,(48,65,86))
    box(195,81,260,403,(58,80,111))
    box(594,73,701,412,(47,63,90))
    box(609,80,675,408,(59,83,119))
    # Rectangular limestone columns, with small patches like pale diorite.
    for x0,x1 in [(281,385),(703,815)]:
        box(x0,99,x1,305,(206,211,216))
        for row in range(0,3):
            yy=99+row*68
            cv2.line(lay,(x0,yy),(x1,yy),(178,178,190),2,cv2.LINE_AA)
            for j in range(145):
                xx=int(rng.integers(x0+2,x1-2));y=int(rng.integers(yy+3,min(yy+67,304)))
                col=int(rng.integers(188,230))
                box(xx,y,xx+int(rng.integers(2,9)),y+int(rng.integers(2,8)),(col,col-2,col+3))
        box(x0,309,x1,405,(62,107,158))
        for row in range(7):
            y=313+row*14
            cv2.line(lay,(x0,y),(x1,y),(77,118,159),1)
            for x in range(x0+(row%2)*12,x1,39):
                cv2.line(lay,(x,y),(x,y+12),(78,117,151),1)
    # Door opening, cupboards, and the two furnace apertures just inside.
    box(389,104,592,408,(37,40,52))
    box(394,117,582,217,(156,176,205))
    box(398,128,480,210,(188,203,225))
    box(494,128,579,210,(184,201,228))
    box(479,125,491,213,(144,158,186))
    box(396,215,585,226,(43,49,61))
    box(404,230,581,401,(34,33,38))
    for fx in [449,501]:
        box(fx,263,fx+48,337,(93,91,97))
        box(fx+6,293,fx+44,312,(17,17,23))
        box(fx+9,268,fx+36,280,(123,122,125))
    box(390,103,596,118,(56,60,70))
    box(390,399,600,414,(94,105,117))
    # Right-side divided glass, illuminated with light blue from the sky.
    box(817,105,960,309,(126,158,204))
    for j in range(8):
        x0=int(rng.integers(820,958));y0=int(rng.integers(110,305))
        box(x0,y0,x0+int(rng.integers(6,29)),y0+int(rng.integers(5,20)),
            (int(rng.integers(154,192)),int(rng.integers(176,213)),int(rng.integers(198,239))))
    for x in [816,885,954]:box(x,106,x+6,308,(154,161,167))
    for y in [108,206,308]:box(816,y,960,y+6,(153,159,166))
    # Bluish stone steps, much cooler than the original generated wood boards.
    box(185,415,960,464,(119,120,125))
    box(160,464,960,540,(106,111,119))
    for k in range(55):
        x=int(rng.integers(185,960));y=int(rng.integers(424,539))
        box(x,y,x+int(rng.integers(8,24)),y+int(rng.integers(2,9)),
            (int(rng.integers(100,136)),int(rng.integers(106,140)),int(rng.integers(110,144))))
    # Chest at left, w/ metallic latch.
    box(25,215,140,300,(42,88,138))
    box(32,221,131,288,(90,155,197))
    box(38,223,126,232,(111,170,210))
    box(72,231,82,261,(181,186,191))
    cv2.rectangle(lay,(26,213),(138,300),(31,41,46),4)
    alpha=mask[:,:,None].astype(np.float32)/255*strength
    return np.clip(img*(1-alpha)+lay.astype(np.float32)*alpha,0,255).astype('uint8')
