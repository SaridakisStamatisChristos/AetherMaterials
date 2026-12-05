"""Small-strain engineering Voigt, SI tensile-positive stress."""
import math
import numpy as np
from .models import Invalid
ORDER=((0,0),(1,1),(2,2),(1,2),(0,2),(0,1))
def finite(a,shape):
    a=np.asarray(a,dtype=float)
    if a.shape!=shape or not np.all(np.isfinite(a)): raise Invalid("invalid tensor shape/value")
    return a
def tensor(v,strain=False):
    v=finite(v,(6,)); m=np.zeros((3,3))
    for k,(i,j) in enumerate(ORDER): m[i,j]=m[j,i]=v[k]/(2 if strain and i!=j else 1)
    return m
def voigt(m,strain=False):
    m=finite(m,(3,3))
    if not np.allclose(m,m.T,rtol=0,atol=1e-12*max(1,np.max(np.abs(m)))): raise Invalid("tensor must be symmetric")
    return np.array([m[i,j]*(2 if strain and i!=j else 1) for i,j in ORDER])
def stable(C):
    C=finite(C,(6,6))
    if not np.allclose(C,C.T,rtol=1e-12,atol=0): raise Invalid("stiffness symmetry")
    w=np.linalg.eigvalsh(C)
    if w[0]<=0 or w[-1]/w[0]>1e10: raise Invalid("unstable or ill-conditioned stiffness")
    return C
def cubic(C11,C12,C44):
    C=np.zeros((6,6)); C[:3,:3]=C12; np.fill_diagonal(C[:3,:3],C11); C[3:,3:]=np.eye(3)*C44
    return stable(C)
def isotropic(E_Pa,nu):
    if not math.isfinite(E_Pa) or E_Pa<=0 or not -1<nu<.5: raise Invalid("invalid isotropic constants")
    mu=E_Pa/(2*(1+nu)); lam=E_Pa*nu/((1+nu)*(1-2*nu))
    return cubic(lam+2*mu,lam,mu)
def directional(C,n):
    C=stable(C); n=finite(n,(3,))
    if not np.isclose(np.linalg.norm(n),1,rtol=0,atol=1e-10): raise Invalid("unit direction required")
    eps=tensor(np.linalg.solve(C,voigt(np.outer(n,n))),True)
    return float(1/(n@eps@n))
def aggregates(C11,C12,C44):
    cubic(C11,C12,C44); d=C11-C12; K=(C11+2*C12)/3
    gv=(d+3*C44)/5; gr=5*d*C44/(4*C44+3*d); gh=(gv+gr)/2
    return {"K_Pa":K,"G_V_Pa":gv,"G_R_Pa":gr,"G_H_Pa":gh,"E_H_Pa":9*K*gh/(3*K+gh),"nu_H":(3*K-2*gh)/(2*(3*K+gh)),"Zener":2*C44/d}
def apply(C,*,strain=None,stress_Pa=None):
    C=stable(C)
    if (strain is None)==(stress_Pa is None): raise Invalid("choose one load condition")
    e=finite(strain,(6,)) if strain is not None else np.linalg.solve(C,finite(stress_Pa,(6,)))
    eps=tensor(e,True)
    if np.linalg.norm(eps)>.02: raise Invalid("small-strain domain exceeded")
    s=C@e; sig=tensor(s); dev=sig-np.eye(3)*np.trace(sig)/3
    F=np.eye(3)+eps
    return {"strain_engineering":e.tolist(),"stress_Pa":s.tolist(),"energy_J_m3":float(e@s/2),"principal_Pa":np.linalg.eigvalsh(sig).tolist(),"von_mises_Pa":float(np.sqrt(1.5*np.sum(dev**2))),"pressure_Pa":float(-np.trace(sig)/3),"F":F.tolist(),"status":"MODEL_COMPUTED","valid_domain":"stable small-strain linear elasticity"}
def rotate(C,R):
    C=stable(C); R=finite(R,(3,3))
    if not np.allclose(R.T@R,np.eye(3),atol=1e-10,rtol=0) or np.linalg.det(R)<0: raise Invalid("proper rotation required")
    out=[]
    for e in np.eye(6):
        old=R.T@tensor(e,True)@R
        sig=R@tensor(C@voigt(old,True))@R.T
        out.append(voigt(sig))
    rotated=np.array(out).T
    # The exact rotated fourth-order tensor has major symmetry. Reconcile
    # floating-point roundoff only after checking a scale-aware backward error.
    err=np.linalg.norm(rotated-rotated.T,ord="fro")
    if err>64*np.finfo(float).eps*np.linalg.norm(rotated,ord="fro"):raise Invalid("rotation violates major symmetry")
    return stable((rotated+rotated.T)/2)

def directional_shear(C,n,m):
    C=stable(C);n=finite(n,(3,));m=finite(m,(3,))
    if not np.isclose(np.linalg.norm(n),1,atol=1e-10,rtol=0) or not np.isclose(np.linalg.norm(m),1,atol=1e-10,rtol=0) or abs(n@m)>1e-10:raise Invalid("orthonormal shear directions required")
    sig=np.outer(n,m)+np.outer(m,n)
    eps=tensor(np.linalg.solve(C,voigt(sig)),True)
    return float(1/(2*m@eps@n))
