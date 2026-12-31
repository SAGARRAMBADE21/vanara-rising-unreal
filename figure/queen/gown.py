"""Tailoring step of make.py. The profiles and ornament dimensions below are in centimetres."""
from geometry import *

# Height, horizontal radius, front, back of the fitted underdress.
profile = PchipInterpolator(
    [0,3,9,23,40,58,78,94,102,110,119,125,130,135,139,144,149,154],
    [[33,-30,36],[30,-27,31],[23,-22,23],[15,-18,16],[13,-16,13],[15,-15,12],
     [18,-15,12],[20,-15,13],[19.5,-15,12],[16,-15,8],[12.6,-15,4],[13,-16.2,4.4],
     [14.5,-17,5],[16.4,-18.5,6],[16.7,-18.4,7],[16.4,-15.6,7.8],[16.6,-12,8.1],[17,-10,7]])

def dress(a,z):
    a,z = np.broadcast_arrays(a,z)
    r, front, back = profile(z).T if z.ndim==1 else np.moveaxis(profile(z),-1,0)
    fold = (.68*cos(19*a + z*.017) + .24*cos(32*a-z*.014))*np.clip((93-z)/66,0,1)**2
    x = (r+fold)*sin(a)
    y = (front+back)/2 - ((back-front)/2+fold)*cos(a)
    y -= 4.35*exp(-((abs(x)-8.55)/5.5)**2 - ((z-137.5)/6.3)**2)*np.clip(cos(a),0,1)
    return np.stack((x,y,z),-1)

def top(a):
    return 144.4+4.6*sin(a*2.15)**2-4*sin(a)**6-1.1*cos(a)

def ribbon(g, mat, surf, first, last, height, n=7):
    f = np.linspace(0,1,n)[None,:]
    a = np.asarray(first)*(1-f)+np.asarray(last)*f
    v = surf(a,height)
    grid(g, mat, v)
    for k in (0,-1):
        tube(g, 'Gilt', v[:,k], .11, 0, 6)

def core():
    a = np.linspace(-pi,pi,144,endpoint=False)[None,:]
    h = np.linspace(.09,1,98)[:,None]
    h = np.vstack([np.linspace(0,.09,18,endpoint=False)[:,None],h])
    v = dress(a,h*top(a))
    grid('Gown','Silk',v,True)
    tube('Gown','Gold',np.vstack((v[-1],v[-1,0])),.27,0,8)
    # A darker corset with the middle inset cut to a point at the waist.
    def shell(a,z):
        return dress(a,z)+np.stack((.45*sin(a),-.45*cos(a),0*a),-1)
    a = np.linspace(-pi,pi,161)[None,:]
    floor = 104.8+8.0*abs(sin(a))**.86+3*sin(a*2)**2
    z = floor+np.linspace(0,1,54)[:,None]*(top(a)-floor)
    v = shell(a,z)
    grid('Bodice','Pine',v)
    for j in (0,-1):
        tube('Bodice','Gold',v[j],.33,0,9)
        tube('Bodice','Gilt',v[j]+[0,-.22,.13],.113,0,6)
    for s in (-1,1):
        def surface(a,z):
            return shell(a,z)+np.stack((.23*sin(a),-.23*cos(a),0*a),-1)
        # The curved cup seams open out from the central brooch.
        for k in range(3):
            az = s*np.linspace(.05,.98+k*.17,34)
            zz = (130.2+2.2*k)+(12.5-1.9*k)*np.linspace(0,1,34)**1.6
            tube('Bodice','Gold',surface(az,zz),[.06,.21,.085],0,7)
        for k in range(3):
            zz = np.linspace(111+k*1.6,132,26)
            az = s*(.16+k*.25+.34*((zz-111)/21)**1.45)
            tube('Bodice','Gold',surface(az,zz),[.12,.18,.065],0,7)
        for k in range(2):
            a = s*np.linspace(0,1.64,42)
            z = 104.8+8*abs(sin(a))**.86+3*sin(a*2)**2 + (k*2-1.7)*abs(sin(1.6*a))
            tube('Bodice','Gold',surface(a,z),[.33,.26,.17],0,8)
        for k in range(3):
            p = np.array([[1.,-18.6,130.8],[4.+k*2,-20.4,131.8+k*1.2],
                          [9.3+k*2,-17.5+k*1.5,134.5+2*k]])
            p[:,0]*=s
            leaf('Bodice',p,.86,'Jade')
        # Raised embroidered gores continue down the skirt.
        z = np.linspace(.2,109.5,85)[:,None]
        edge = .12+.30*sin(z*.016)**2+.12*exp(-((z-3)/11)**2)
        for k in (0.,.095):
            v = dress(s*(edge[:,0]+k),z[:,0])
            tube('Gown','Gold',v+[0,-.14,0],.15 if k==0 else .08,0,6)
    for z in (1.,2.,5.):
        a = np.linspace(-pi,pi,162)
        tube('Gown','Gold',dress(a,z)+np.stack((.22*sin(a),-.22*cos(a),0*a),-1),.17,0,6)

def embroidery():
    for z, scale in [(132,1.),(125,.85),(118,.66),(112,.5),(103,1.),(95,.94),(87,.9),
                     (79,.82),(71,.75),(63,.69),(55,.63),(47,.57),(39,.52),(31,.44),(23,.38),(15,.33)]:
        def at(x,dz):
            h = z+dz
            a = np.arcsin(x/profile(h)[0])
            return dress(a,h)+[0, -(.97 if h>104 else .37), 0]
        for s in (-1,1):
            def path(l):
                return [at(s*x*scale,dz) for x,dz in l]
            tube('Vines','Gold',path([(0,-5),(1.15,-2),(2.3,.6),(2.,2.8),(.12,4.8)]),[.06,.21,.14,.055],17,6)
            leaf('Vines',path([(1.45,-1.4),(3.75,.9),(4.65,4.55)]),.92*scale,'Moss' if z>104 else 'Jade',n=10)
            if z in (132,125,103,95,87):
                leaf('Vines',path([(2,1),(4.4,4.1),(6.3,4.9)]),.58,'Gilt',False,n=9)
        if z in (132,118,103,87,71,55,39,23):
            jewel('Vines',at(0,0),[1.24*scale,.94*scale,2.55*scale],'Beryl')
        else:
            leaf('Vines',[at(0,-2.8),at(0,.1),at(0,3.1)],.92*scale,'Gold',False,n=10)

def train():
    # The pleats flatten and spread out on the floor. Both sides meet at centre back.
    u = np.linspace(-1,1,205)[None,:]
    t = np.linspace(0,1,112)[:,None]
    a = pi+u*(2.54-.29*sin(pi*t))
    phase = 13*pi*u+.3*sin(18*u+4*t)+.29*sin(10*t+8*u)
    fall = sin(pi/2*t)**1.55
    h = (110+2.5*cos(u*5))*(1-t)**1.37
    spread = 1/(1+exp((h-6)*.27)) + np.maximum(0,t-.90)*4
    pleat = (1.6*cos(phase)+.48*cos(2*phase+.8)+.4*sin(5*phase+.3))*(.4+fall)
    r = 21-3*(1-exp(-((h-96)/27)**2)) + 17*fall**3+spread*38+pleat
    depth = 14+fall*12+32*spread
    x = r*sin(a)*(1+.032*sin(6*a))
    y = 2+spread*18-(depth+pleat)*cos(a) - 4*abs(u)**7
    z = h + (1.15+.59*cos(phase)+.17*cos(2*phase+.8)+.22*sin(17*u))*fall
    v = np.stack((x,y,z),-1)
    for k, (i,j) in enumerate([(0,3),(3,14),(14,23),(23,52),(52,152),(152,181),(181,190),(190,201),(201,204)]):
        grid('Mantle', ['Satin','Pine','Jade','Pine','Velvet','Pine','Jade','Pine','Satin'][k],v[:,i:j+1],flip=True)
    for i in (0,3,5,14,23,52,152,181,190,199,201,204):
        tube('Mantle','Gold',v[:,i],.19 if i in (0,3,201,204) else .115,0,6)
    for i in (-1,-3,-6):
        tube('Mantle','Gold',v[i]+[0,0,.15],.22 if i==-1 else .11,0,7)
    for s in (-1,1):
        for k in range(4):
            leaf('Hip',np.array([[9,-11.8,111],[15.4+1.6*k,-13,107-k*.72],
                                 [22.3+1.6*k,-8.5+k*2.3,90+k*4.65]])*[s,1,1],2.9-k*.25,
                 ['Pine','Jade','Moss','Gold'][k],n=22)
        jewel('Hip',[s*10.2,-12.7,112],[1.48,.9,2.65])

def sleeves():
    t = np.linspace(0,1,94)[:,None]
    u = np.linspace(0,1,46)[None,:]
    for s in (-1,1):
        wave = sin(8.7*pi*u+.74*sin(8*t+4*u)+.9*t)
        edge = u**3
        x = (23+17*u+6*t+t**3*15 + 4.2*sin(4.8*pi*t)*edge*t**.6 +
             (1+1.2*t)*wave*edge + t*4.1*sin(3*pi*t+3*u))
        y = (1+5*u + t*(20-10*u) + (1.44+t*2)*wave + 6*t*sin(4*pi*t+5*u) +
             4*cos(5*pi*t)*edge)
        z = (145-18*u)*(1-t)**1.36 + (.95+.58*wave)*t
        v = np.stack((s*x,y,z),-1)
        for i,j,m in ((0,3,'Pine'),(3,34,'Satin'),(34,40,'Silk'),(40,44,'Jade'),(44,45,'Gold')):
            grid('Sleeves',m,v[:,i:j+1],flip=s>0)
        for i in (0,3,34,39,40,45):
            tube('Sleeves','Gold',v[:,i],.155,0,6)
        for i in range(8,81,8):
            path = v[i:i+6,42,:]+[0,-.32,0]
            leaf('Sleeves',path,.86,'Pine',n=10)

