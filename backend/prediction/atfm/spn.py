"""
SPN（Sequence Prediction Network）主模型文件。

定义不同数据集对应的模型超参数配置类（ModelConfiguration*），
以及核心模型 ModelAttentionWithTimeaware：
  - 使用 ResNN 对多段时间序列做残差卷积特征提取
  - 使用 ExtNN 将外部特征（气象、时间编码等）映射到空间通道
  - 使用 ConvLSTM 计算空间注意力（spatial attention）
  - 使用 ConcatConv + 两个 ConvLSTM 分支分别对
    局部（close）和全局（period/trend）特征做注意力加权和
  - 使用时间感知外部特征（time_aware）对两条分支的输出进行软切换，
    最终输出预测值

模型结构：
    输入序列 (close + period + trend)  ──►  ResNN ──►  特征
    外部特征 x_ext                     ──►  ExtNN ──►  外部特征图
    特征 + 外部特征图                   ──►  全局 ConvLSTM ──►  注意力
    close 特征 × (1 + 注意力)           ──►  局部 ConvLSTM ──►  pred_c
    global 特征 × (1 + 注意力)          ──►  全局 ConvLSTM ──►  pred_t
    pred = α * pred_c + (1-α) * pred_t  ──►  tanh ──►  输出
    其中 α = sigmoid(time_aware)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

# 子网络模块
from .layer.resnn import ResNN          # 残差卷积网络：提取时空特征
from .layer.extnn import ExtNN          # 外部特征网络：将向量特征映射为空间通道
from .layer.concat_conv import ConcatConv  # 拼接卷积：计算注意力权重
from .layer.conv_lstm import ConvLSTM   # 卷积 LSTM：时序建模 + 注意力/预测


class ModelConfigurationTaxiBJ:
    """TaxiBJ 数据集对应的模型超参数配置。

    北京出租车数据空间分辨率较高（32×32）、序列较长，
    因此 res_repetation 设为 12（更多残差块以捕捉细粒度特征），
    lstm_dropout 为 0（数据量充足，不需要 dropout 正则化）。
    可根据实际实验需要自由修改本类。
    """
    res_repetation = 12       # 残差块重复次数
    res_nbfilter = 16         # 残差网络中间特征通道数
    res_bn = True             # 残差块内是否使用 BatchNorm
    res_split_mode = 'split'  # ResNN 拆分模式：
                              #   'split'       - 按时间步均匀拆分
                              #   'split-chans' - 按通道拆分
                              #   'cpt'         - 按 cut point 拆分（局部/全局分别处理）
                              #   'concat'      - 不拆分，整体卷积
                              #   'none'        - 不使用拆分

    first_extnn_inter_channels = 40   # ExtNN 中间层特征维度
    first_extnn_dropout = 0.5         # ExtNN dropout 比例

    merge_mode = 'fuse'      # 局部/全局特征融合方式：'LSTM'（用 LSTM 合并）或 'fuse'（直接加权）
    lstm_channels = 16       # ConvLSTM 的通道数
    lstm_dropout = 0         # ConvLSTM 后 dropout 比例（TaxiBJ 数据量大，设为 0）

    extnn = True             # 是否使用外部特征网络

class ModelConfigurationBikeNYC:
    """BikeNYC 数据集对应的模型超参数配置。

    纽约共享单车数据空间分辨率较低（16×8）、序列较短，
    res_repetation 仅需 2，lstm_dropout 设为 0.5 以增强正则化。
    """
    res_repetation = 2
    res_nbfilter = 16
    res_bn = True
    res_split_mode = 'split'

    first_extnn_inter_channels = 30
    first_extnn_dropout = 0.5

    merge_mode = 'fuse'
    lstm_channels = 16
    lstm_dropout = 0.5      # 小数据集，需要更强的 dropout 防止过拟合

    extnn = True


class ModelConfigurationTaxiNYC:
    """TaxiNYC 数据集对应的模型超参数配置。

    纽约出租车数据（15×5 网格），res_repetation 为 4，
    res_nbfilter 为 32（更大通道数以适应不同的空间分辨率）。
    """
    res_repetation = 4
    res_nbfilter = 32
    res_bn = True
    res_split_mode = 'split'

    first_extnn_inter_channels = 40
    first_extnn_dropout = 0.5

    merge_mode = 'fuse'
    lstm_channels = 16
    lstm_dropout = 0

    extnn = True

class ModelAttentionWithTimeaware(nn.Module):
    """带时间感知注意力的 SPN 主模型。

    网络结构概览：
      1. ResNN      - 对拼接的历史序列（close+period+trend）做残差卷积，提取时空特征
      2. ExtNN      - 将外部特征（气象/时间编码）映射为空间特征图，与 ResNN 输出相加
      3. 全局 ConvLSTM - 对融合后的全部特征运行（mode='cpt'），生成注意力门值
      4. ConcatConv - 对局部/全局特征分别计算空间注意力权重
      5. conv_lstm_c/conv_lstm_t - 对注意力加权的局部/全局特征分别建模
      6. time_aware_extnn - 根据目标侧外部特征计算局部/全局分支的软切换系数
      7. 输出 = sigmoid(ta) * pred_local + sigmoid(-ta) * pred_global → tanh

    Args:
        data_conf: DataConfiguration 实例，包含序列长度、空间尺寸、外部特征维度等信息。
    """

    def __init__(self, data_conf):
        super().__init__()

        # ---- 根据数据集名称选择对应的模型超参数配置 ----
        self.dconf = data_conf
        if self.dconf.name == 'BikeNYC':
            self.mconf = ModelConfigurationBikeNYC()
        elif self.dconf.name == 'TaxiNYC':
            self.mconf = ModelConfigurationTaxiNYC()
        else:
            self.mconf = ModelConfigurationTaxiBJ()

        # ---- 残差卷积网络（ResNN）----
        # 输入通道 = 2 * len_seq：nb_flow=2（流入+流出）× 时间步数
        # 输出通道 = lstm_channels * len_seq：每个时间步输出 lstm_channels 个特征通道
        self.resnn = ResNN(
            in_channels=2 * self.dconf.len_seq,
            out_channels=self.mconf.lstm_channels * self.dconf.len_seq,
            inter_channels=self.mconf.res_nbfilter,
            repetation=self.mconf.res_repetation,
            bnmode=self.mconf.res_bn,
            splitmode=self.mconf.res_split_mode,
            cpt=self.dconf.cpt   # 各段时间分界点，供 'split' 模式使用
        )

        # ---- 外部特征网络（ExtNN）----
        # 将每个时间步的外部特征向量（ext_dim 维）映射为 [lstm_channels, H, W] 的空间特征图
        # mode='inter'：逐时间步独立处理，输出维度 = lstm_channels * len_seq（与 ResNN 对齐）
        self.extnn = ExtNN(
            in_features=self.dconf.ext_dim,
            out_height=self.dconf.dim_h,
            out_width=self.dconf.dim_w,
            out_channels=self.mconf.lstm_channels,
            inter_features=self.mconf.first_extnn_inter_channels,
            mode='inter',
            dropout_rate=self.mconf.first_extnn_dropout
        )

        # ---- 局部/全局时间段划分 ----
        # 局部段 = close（近期历史）；全局段 = period + trend（周期性/趋势性）
        self.len_local = self.dconf.len_all_close
        self.len_global = self.dconf.len_all_period + self.dconf.len_all_trend

        # ---- 全局 ConvLSTM（生成空间注意力门值）----
        # mode='cpt'：按 cut point [len_local, len_global, 0] 将序列拆分为局部/全局两段
        #             分别运行 ConvLSTM，各段内取全部隐藏状态（all_hidden=True）
        # 输出通道 = lstm_channels * (len_local + len_global)
        self.conv_lstm = ConvLSTM(
            in_channels=self.mconf.lstm_channels,
            height=self.dconf.dim_h,
            width=self.dconf.dim_w,
            lstm_channels=self.mconf.lstm_channels,
            all_hidden=True,        # 保留所有时间步的隐藏状态
            mode='cpt',             # 按 cut point 分段处理
            cpt=[self.len_local, self.len_global, 0],
            dropout_rate=self.mconf.lstm_dropout,
            last_conv=False         # 不需要额外卷积层
        )

        # ---- 局部分支注意力网络 ----
        # 将局部特征（通道数 = 2*len_local）与局部 ConvLSTM 隐藏状态
        # （通道数 = lstm_channels*len_local）拼接后卷积，得到空间注意力权重
        # seq_len 不为 None：逐时间步独立卷积（每个时间步一个卷积层）
        self.concat_conv_c = ConcatConv(
            in_channels1=2 * self.len_local,
            in_channels2=self.mconf.lstm_channels * self.len_local,
            out_channels=self.mconf.lstm_channels * self.len_local,
            inter_channels=self.mconf.lstm_channels,
            relu_conv=True,
            seq_len=self.len_local
        )

        # ---- 全局分支注意力网络（结构同上，针对全局段）----
        self.concat_conv_t = ConcatConv(
            in_channels1=2 * self.len_global,
            in_channels2=self.mconf.lstm_channels * self.len_global,
            out_channels=self.mconf.lstm_channels * self.len_global,
            inter_channels=self.mconf.lstm_channels,
            relu_conv=True,
            seq_len=self.len_global
        )

        # ---- 局部分支 ConvLSTM（建模 close 段）----
        # 输入通道 = lstm_channels * len_local（每个时间步 lstm_channels 个通道）
        # all_hidden=False：只取最后一步的隐藏状态作为该段的表示
        # last_conv=True + conv_channels=2：输出 2 个通道（流入+流出），直接得到预测值
        self.conv_lstm_c = ConvLSTM(
            in_channels=self.mconf.lstm_channels,
            height=self.dconf.dim_h,
            width=self.dconf.dim_w,
            lstm_channels=self.mconf.lstm_channels,
            all_hidden=False,
            mode='merge',
            dropout_rate=self.mconf.lstm_dropout,
            last_conv=True,
            conv_channels=2,
        )

        # ---- 全局分支 ConvLSTM（建模 period + trend 段）----
        # 结构与局部分支对称，输出通道数随 len_global 变化
        self.conv_lstm_t = ConvLSTM(
            in_channels=self.mconf.lstm_channels,
            height=self.dconf.dim_h,
            width=self.dconf.dim_w,
            lstm_channels=self.mconf.lstm_channels,
            all_hidden=False,
            mode='merge',
            dropout_rate=self.mconf.lstm_dropout,
            last_conv=True,
            conv_channels=2,
        )

        # ---- 时间感知外部特征网络 ----
        # 根据目标时刻的外部特征（y_ext）输出一个标量（1×1×1），
        # 经 sigmoid 后作为局部/全局分支的软切换系数：
        #   值越正 → 更侧重局部（close）；值越负 → 更侧重全局（period/trend）
        # out_height=1, out_width=1, out_channels=1 → 输出为标量
        # mode='last'：只取最后一个时间步的外部特征
        # map=False, relu=False：不展开为空间图、不加激活（保留正负号信息）
        self.time_aware_extnn = ExtNN(
            in_features=self.dconf.ext_dim,
            out_height=1,
            out_width=1,
            out_channels=1,
            inter_features=32,
            map=False,
            relu=False,
            mode='last'
        )

    def forward(self, x, x_ext, y_ext):
        """前向传播：计算交通流量预测值。

        Args:
            x:     历史流量序列   [B, 2*len_seq, H, W]
                  按时间步拼接 close + period + trend，每个时间步有 2 个通道（流入+流出）
            x_ext: 输入侧外部特征 [B, ext_dim, len_seq, H, W]
                  每个时间步对应的外部特征（气象、时间编码等）
            y_ext: 目标侧外部特征 [B, ext_dim, 1, H, W]
                  目标时刻的外部特征，用于时间感知分支切换

        Returns:
            h: 预测值 [B, 2, H, W]，经过 tanh 激活（值域约 [-1, 1]，对应归一化后的流量）
        """

        # ---- 第 1 步：时空特征提取 ----
        # ResNN 对历史序列做残差卷积，输出通道 = lstm_channels * len_seq
        features = self.resnn(x)
        # ExtNN 将外部特征逐时间步映射为空间特征图，输出通道与 ResNN 对齐
        ext = self.extnn(x_ext)

        # 将外部特征叠加到流量特征上，增强模型对天气/时间信息的感知
        features = features + ext

        # ---- 第 2 步：全局 ConvLSTM 计算空间注意力 ----
        # 对全部融合特征运行 ConvLSTM（mode='cpt'），输出所有隐藏状态
        # 输出通道 = lstm_channels * (len_local + len_global)
        hidden_list = self.conv_lstm(features)

        # 按通道切分：前半段为局部（close），后半段为全局（period+trend）
        hidden_list_c = hidden_list[:, :self.mconf.lstm_channels * self.len_local]
        hidden_list_t = hidden_list[:, self.mconf.lstm_channels * self.len_local:]
        features_c = features[:, :self.mconf.lstm_channels * self.len_local]
        features_t = features[:, self.mconf.lstm_channels * self.len_local:]

        # ---- 第 3 步：计算空间注意力权重 ----
        # 将各段特征与对应隐藏状态拼接，经 ConcatConv 得到逐像素的注意力系数
        # 注意力可正可负（SELU 激活），用于对原始特征做加性调制
        attention_c = self.concat_conv_c(features_c, hidden_list_c)
        attention_t = self.concat_conv_t(features_t, hidden_list_t)

        # 缓存完整注意力图，可供外部可视化/分析
        self.spatial_attention = torch.cat([attention_c, attention_t], 1)

        # ---- 第 4 步：注意力加权调制 ----
        # (1 + attention) 实现残差式调制：attention=0 时保持原特征不变
        phase_c = features_c * (1 + attention_c)
        phase_t = features_t * (1 + attention_t)

        # ---- 第 5 步：分别建模局部与全局特征 ----
        # 各段独立运行 ConvLSTM，输出 2 个通道（流入+流出）的预测值
        pred_c = self.conv_lstm_c(phase_c)   # 局部分支预测 [B, 2, H, W]
        pred_t = self.conv_lstm_t(phase_t)    # 全局分支预测 [B, 2, H, W]

        # ---- 第 6 步：时间感知分支切换 ----
        # 根据目标时刻外部特征计算切换系数：
        #   time_aware 越正 → sigmoid(ta) 越大 → 侧重局部（close，近期）预测
        #   time_aware 越负 → sigmoid(-ta) 越大 → 侧重全局（period/trend，周期性）预测
        time_aware = self.time_aware_extnn(y_ext)

        self.time_aware_c = torch.sigmoid(time_aware)   # 局部权重
        self.time_aware_t = torch.sigmoid(-1 * time_aware)  # 全局权重（两者之和≈1）

        # 扩展为 [B, 1, 1, 1] 以便广播到空间维度
        time_aware_c = self.time_aware_c.view(-1, 1, 1, 1)
        time_aware_t = self.time_aware_t.view(-1, 1, 1, 1)

        # 软加权融合两个分支的预测值
        pred = time_aware_c * pred_c + time_aware_t * pred_t
        # tanh 将输出压缩到 [-1, 1]，与训练时归一化的流量值域对应
        h = torch.tanh(pred)

        return h
