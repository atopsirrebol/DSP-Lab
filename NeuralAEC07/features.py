import numpy as np
def power(z):
    return (np.abs(z[...,:512])**2).reshape(*z.shape[:-1],32,16).mean(-1).astype('f')
def bands(x,d,e):
    return power(np.stack([x,d,e,d-e]))
def features(p):
    return (np.log10(p+1e-6)*.25).reshape(*p.shape[:-2],128)
