def blended(edge, flow, alpha):
    """统一为等效公里。alpha 是距离权重，另一项为拥堵折算后的距离。"""
    km = edge['km']
    load = flow / edge['capacity']
    adjusted = km * (1 + load**2)
    return alpha * km + (1-alpha) * adjusted
