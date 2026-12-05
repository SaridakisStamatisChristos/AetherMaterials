"""Bounded Gemmi small-structure CIF import, explicit occupancy and original hash."""
from pathlib import Path
import hashlib, math
import gemmi
import numpy as np
from .models import Structure,Site,Invalid,ResourceLimit,Unsupported

def load_cif(path,block=None):
    with open(path,"rb") as f: raw=f.read(20*1024**2+1)
    return parse_cif(raw,block)
def parse_cif(raw,block=None):
    if len(raw)>20*1024**2: raise ResourceLimit("CIF bytes")
    doc=gemmi.cif.read_string(raw.decode("utf-8"))
    if block is None and len(doc)!=1: raise Invalid("choose explicit CIF block")
    b=doc.sole_block() if block is None else doc.find_block(block)
    if b is None: raise Invalid("CIF block not found")
    required=["_cell_length_a","_cell_length_b","_cell_length_c","_cell_angle_alpha","_cell_angle_beta","_cell_angle_gamma"]
    tokens={k:b.find_value(k) for k in required}
    if any(v is None or v in (".","?","") for v in tokens.values()):raise Invalid("missing CIF cell parameter")
    for k in ("_atom_site_fract_x","_atom_site_fract_y","_atom_site_fract_z","_atom_site_type_symbol"):
        v=list(b.find_values(k))
        if not v or any(x in (".","?","") for x in v):raise Invalid("missing required site field "+k)
        tokens[k]=v
    tokens["_atom_site_occupancy"]=list(b.find_values("_atom_site_occupancy"))
    small=gemmi.make_small_structure_from_block(b)
    cell=small.cell
    a=np.array([list(cell.orthogonalize(gemmi.Fractional(*v))) for v in [(1,0,0),(0,1,0),(0,0,1)]])
    if not np.all(np.isfinite(a)) or np.linalg.det(a)<=0 or np.linalg.cond(a)>1e8:raise Invalid("invalid CIF cell")
    ops=list(b.find_values("_space_group_symop_operation_xyz")) or list(b.find_values("_symmetry_equiv_pos_as_xyz"))
    if ops: operations=[gemmi.Op(str(x).strip("'\x22")) for x in ops]
    elif small.spacegroup_hm:
        sg=gemmi.find_spacegroup_by_name(small.spacegroup_hm)
        if sg is None: raise Invalid("unrecognized declared space group")
        operations=list(sg.operations())
    else:
        number=b.find_value("_space_group_IT_number") or b.find_value("_symmetry_Int_Tables_number")
        hall=b.find_value("_space_group_name_Hall")
        sg=None
        if hall:
            name=hall.strip("'\x22")
            sg=next((x for x in gemmi.spacegroup_table() if x.hall==name),None)
            if sg is None:raise Invalid("unknown Hall space group")
        elif number:
            sg=gemmi.find_spacegroup_by_number(int(number))
            if sg is None:raise Invalid("unknown space group number")
        operations=list(sg.operations()) if sg is not None else [gemmi.Op("x,y,z")]
    if not 1<=len(operations)<=384 or len(operations)*len(small.sites)>100000: raise ResourceLimit("CIF expansion bound")
    # Integer rotations and translations on Gemmi's fixed denominator. Verify
    # identity, uniqueness, closure, and the lattice metric before expansion.
    den=gemmi.Op.DEN
    def key(op):
        R=np.asarray(op.rot,dtype=np.int64);t=np.asarray(op.tran,dtype=np.int64)%den
        if np.any(R%den):raise Invalid("nonintegral crystallographic rotation")
        R=R//den
        if abs(round(np.linalg.det(R)))!=1:raise Invalid("nonunimodular symmetry")
        return tuple(R.ravel()),tuple(t)
    keys={key(op) for op in operations}
    if len(keys)!=len(operations) or (tuple(np.eye(3,dtype=int).ravel()),(0,0,0)) not in keys:raise Invalid("invalid symmetry group identity or duplicate")
    metric=a@a.T
    for Rv,tv in keys:
        R=np.array(Rv).reshape(3,3);t=np.array(tv)
        if not np.allclose(R.T@metric@R,metric,rtol=1e-5,atol=1e-5*np.max(np.abs(metric))):raise Invalid("symmetry incompatible with cell metric")
        for Sv,uv in keys:
            S=np.array(Sv).reshape(3,3);u=np.array(uv)
            if (tuple((R@S).ravel()),tuple((R@u+t)%den)) not in keys:raise Invalid("symmetry operations are not closed")
    sites=[]
    for i,site in enumerate(small.sites):
        seen=[]
        for op in operations:
            p=np.asarray(op.apply_to_xyz([site.fract.x,site.fract.y,site.fract.z]))%1
            if any(np.linalg.norm((p-q-np.round(p-q))@a)<1e-8 for q in seen): continue
            seen.append(p)
            sites.append(Site(id=f"s{i}:{len(seen)-1}",Z=site.element.atomic_number,coordinates=p.tolist(),occupancy=site.occ,parent_id=f"asymmetric-{i}"))
            if len(sites)>10000: raise ResourceLimit("CIF site count")
    # Periodic fractional KD tree yields candidate pairs; Cartesian metric filters them.
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from ase.geometry import find_mic
    if not sites:raise Invalid("empty CIF sites")
    coords=np.array([s.coordinates for s in sites])%1
    radius=1e-8*np.linalg.norm(np.linalg.inv(a),ord=2)
    if radius>.01:raise Invalid("ill-conditioned CIF cell")
    tree=cKDTree(coords,boxsize=1.)
    if tree.count_neighbors(tree,radius)>2_000_000:raise ResourceLimit("CIF coincident pair bound")
    pairs=tree.query_pairs(radius,output_type="ndarray")
    if len(pairs):
        _,dist=find_mic((coords[pairs[:,0]]-coords[pairs[:,1]])@a,a,pbc=True)
        pairs=pairs[dist<1e-8]
        graph=coo_matrix((np.ones(len(pairs)),(pairs[:,0],pairs[:,1])),shape=(len(sites),len(sites)))
        _,labels=connected_components(graph,directed=False)
        counts=np.bincount(labels)
        for i,s in enumerate(sites):
            if counts[labels[i]]>1:sites[i]=s.model_copy(update={"disorder_group":f"occupancy-{labels[i]}"})
    structure=Structure(mode="periodic",cell_A=a.tolist(),pbc=(True,True,True),sites=sites,label=b.name,provenance="CIF sha256:"+hashlib.sha256(raw).hexdigest())
    detected=None
    if structure.ordered:
        from .crystals import symmetry
        detected=symmetry(structure)
    return structure,{"original_tokens":tokens,"detected_symmetry":detected,"block":b.name,"sha256":hashlib.sha256(raw).hexdigest(),"declared_hm":small.spacegroup_hm,"declared_hall":b.find_value("_space_group_name_Hall"),"declared_number":b.find_value("_space_group_IT_number"),"operations":[op.triplet() for op in operations],"original_text":raw.decode("utf-8"),"parser":"Gemmi"}
def export_cif(s):
    s.require_bulk();s.require_ordered()
    from ase.data import chemical_symbols
    a=s.cell; lengths=np.linalg.norm(a,axis=1)
    angles=[math.degrees(math.acos(np.clip(a[i]@a[j]/(lengths[i]*lengths[j]),-1,1))) for i,j in [(1,2),(0,2),(0,1)]]
    lines=["data_aether","_space_group_name_H-M_alt 'P 1'"]
    for key,v in zip(["length_a","length_b","length_c","angle_alpha","angle_beta","angle_gamma"],[*lengths,*angles]): lines.append(f"_cell_{key} {v:.16g}")
    lines+=["loop_","_atom_site_label","_atom_site_type_symbol","_atom_site_fract_x","_atom_site_fract_y","_atom_site_fract_z","_atom_site_occupancy"]
    for t in s.sites: lines.append(f"{t.id} {chemical_symbols[t.Z]} "+" ".join(f"{x:.16g}" for x in t.coordinates)+" 1")
    return "\n".join(lines)+"\n"
