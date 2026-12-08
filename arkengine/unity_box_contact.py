"""Exact V079 Box2D sensor narrow phase for borderline ordinary range contacts."""
from math import hypot, sqrt

from .baked_mount import single

from .attack_range import BOX_QUERY_RADIUS,OVERLAP_DISTANCE_TOLERANCE


UNITY_SHA256="67a42a4222dd35284d77e3b0986e6153a8e893dbc0413d96432b1bca0d80aa30"


def range_boxes(data):
    """V079 RangeData starts row-major and grows each rectangle right, then up."""
    cells={(r["row"],r["col"]) for r in data["grids"]}
    remaining=cells.copy()
    boxes=[]
    for row,col in sorted(cells):
        if (row,col) not in remaining:
            continue
        top,right=row,col
        while (row,right+1) in cells:
            right+=1
        while all((top+1,x) in cells for x in range(col,right+1)):
            top+=1
        remaining.difference_update((y,x) for y in range(row,top+1) for x in range(col,right+1))
        boxes.append(((row+top)*.5,(col+right)*.5,top-row+1,right-col+1))
    return tuple(boxes)


def centered_range_boxes(data,placement):
    boxes=range_boxes(data)
    shapes={(height,width) for _,_,height,width in boxes}
    if any(row or col for row,col,_,_ in boxes) or shapes!={(width,height) for height,width in shapes}:
        raise ValueError("只支持 V079 林和卡涅利安的居中对称光环碰撞体")
    return tuple((placement["row"],placement["col"],height,width) for _,_,height,width in boxes)


def box_touches_circle(pos, radius, rect):
    """Axis-aligned Box2D distance witnesses. Round each operation to binary32."""
    point = tuple(map(single, pos))
    row, col, height, width = rect
    lo = (single(row-height*.5), single(col-width*.5))
    hi = (single(row+height*.5), single(col+width*.5))
    nearest = [min(max(p, a), b) for p, a, b in zip(point, lo, hi)]
    inside = [lo[i] < point[i] < hi[i] for i in range(2)]
    if all(inside):
        return True
    circle = point
    if any(inside):
        # b2Simplex.Solve2 forms two barycentric weights. Even the two
        # identical circle witnesses are multiplied and summed separately.
        axis = inside.index(True)
        w1, w2 = single(point[axis]-lo[axis]), single(point[axis]-hi[axis])
        edge = single(w2-w1)
        d1, d2 = single(w2*edge), single(-w1*edge)
        inv = single(1 / single(d1+d2))
        a, b = single(d1*inv), single(d2*inv)
        def blend(x, y):
            return single(single(a*x) + single(b*y))
        nearest = [blend(lo[i], hi[i]) if i == axis else blend(v, v) for i,v in enumerate(nearest)]
        circle = [blend(v, v) for v in point]
    dy, dx = (single(a-b) for a,b in zip(circle, nearest))
    distance = single(sqrt(single(single(dx*dx) + single(dy*dy))))
    return single(distance - single(single(radius) + BOX_QUERY_RADIUS)) < OVERLAP_DISTANCE_TOLERANCE


def range_sensor_contact(tables,pos,radius,boxes):
    limit=radius+BOX_QUERY_RADIUS+OVERLAP_DISTANCE_TOLERANCE
    near=[]
    for box in boxes:
        row,col,height,width=box
        distance=hypot(max(abs(pos[0]-row)-height*.5,0),max(abs(pos[1]-col)-width*.5,0))
        if distance<limit-1e-5:
            return True
        if distance<=limit+1e-5:
            near.append(box)
    if not near:
        return False
    tables.source["unity_box_sensor"]=dict(member="lib/arm64-v8a/libunity.so",sha256=UNITY_SHA256)
    return any(box_touches_circle(pos, radius, box) for box in near)
