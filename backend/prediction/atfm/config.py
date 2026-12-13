class DataConfiguration:
    name = 'TaxiNYC'
    len_all_close = 4
    len_all_period = 2
    len_all_trend = 0
    cpt = [len_all_close, len_all_period, len_all_trend]
    len_seq = sum(cpt)
    ext_dim = 77
    dim_h = 15
    dim_w = 5


# 原版 NYC2014.h5 去掉末尾 28 天后的训练集范围为 [0, 1852]。
FLOW_MAX = 1852.0
