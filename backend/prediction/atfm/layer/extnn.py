import torch
import torch.nn as nn

class ExtNN(nn.Module):
    """外部特征网络（External Neural Network）。

    作用：把「外部因素」这类非网格化的向量特征（气象、节假日、时间编码等）
    映射成与主流量特征图 [B, C, H, W] 完全对齐的空间特征图，
    以便在 ST-ResNet 主干中与 ResNN 的输出逐元素相加。

    本仓库中的两种典型用法：
      1. 输入侧（self.extnn）：x_ext [B, ext_dim, T, H, W] 逐时间步展开为 T 个向量，
         共享同一个 MLP，输出 [B, T*out_channels, H, W]（mode='inter'）。
      2. 目标侧（self.time_aware_extnn）：y_ext [B, ext_dim, 1, H, W] 整体前向，
         输出 [B, out_channels, H, W]，再经 sigmoid 得到一个标量，
         作为局部（近期）/全局（周期性）分支的软切换权重。

    网络结构很简单：Linear → (Dropout) → SELU → Linear → (SELU)，
    即一个两层感知机，负责完成「向量 → 空间张量」的维度重排与特征投影。
    """

    def __init__(self, in_features, out_height, out_width, out_channels,
                 inter_features=10, map=True, relu=True, mode='inter',
                 dropout_rate=0):
        """
        Args:
            in_features:    每个外部特征向量的维度（如气象指标 + 时间编码的个数）。
            out_height:     输出空间特征图的高度 H。
            out_width:      输出空间特征图的宽度 W。
            out_channels:   输出空间特征图的通道数，需与主干特征对齐（通常 = lstm_channels）。
            inter_features: 中间隐藏层维度（先投影到该维度，再展平到输出空间）。
            map:            是否把一维输出 reshape 成 [B, C, H, W] 的二维特征图。
            relu:           第二层 Linear 之后是否再加 SELU 激活。
            mode:           'inter' 表示沿通道维拆成多个外部特征分别前向（逐时间步）；
                            其他值表示整个特征一次性前向（目标侧通常用这种）。
            dropout_rate:   Dropout 概率，>0 时在第一层 Linear 后插入 Dropout 抑制过拟合。
        """
        super().__init__()
        # ---- 保存超参数，供 forward 与日志/可视化使用 ----
        self.in_features = in_features
        self.out_height = out_height
        self.out_width = out_width
        self.out_channels = out_channels
        self.inter_features = inter_features
        self.map = map
        self.relu = relu
        self.mode = mode
        self.dropout_rate = dropout_rate

        # 展平后的输出维度：把 [C, H, W] 视作一个长向量 C*H*W
        self.out_features = self.out_height * self.out_width * self.out_channels

        # 构建两层 MLP，把外部向量映射到展平后的空间维度
        self.model = self.external_block()
    
    def external_block(self):
        """构建两层 MLP：in_features → inter_features → out_features。"""
        layers = []
        # 第一层：把外部特征投影到中间维度 inter_features
        layers.append(nn.Linear(self.in_features, self.inter_features))
        # layers.append(nn.ReLU(inplace=True))
        # 可选 Dropout：仅在配置了 dropout_rate 时启用，缓解外部特征过拟合
        if self.dropout_rate > 0:
            layers.append(nn.Dropout(self.dropout_rate))
        # SELU 自带自归一化特性，比 ReLU 更适合这种浅层 MLP
        layers.append(nn.SELU(inplace=True))
        # 第二层：从中间维度直接映射到展平后的空间维度 (C*H*W)
        layers.append(nn.Linear(self.inter_features, self.out_features))
        # 根据 relu 开关决定输出前是否再激活一次
        if self.relu:
            # layers.append(nn.ReLU(inplace=True))
            layers.append(nn.SELU(inplace=True))

        return nn.Sequential(*layers)

    def forward(self, x):
        """前向传播：把外部特征（向量）映射成空间特征图。

        Args:
            x: mode='inter' 时形如 [B, N, in_features]（N 为时间步数）；
               mode='whole' 时形如 [B, in_features]。

        Returns:
            外部特征图：[B, N*out_channels, H, W] 或 [B, out_channels, H, W]。
        """
        if self.mode == 'inter':
            # 沿第 1 维拆成 N 份，每份是同一外部特征在不同时间步上的向量；
            # 它们共享下面同一个 self.model（权重共享，参数更少且时序语义一致）。
            inputs = torch.split(x, 1, dim=1)
            exts = []
            for input in inputs:
                input = input.squeeze(1)      # [B, 1, in_features] → [B, in_features]
                out = self.model(input)       # 映射到 [B, C*H*W]
                if self.map:
                    # 重排成空间特征图 [B, C, H, W]，与主干特征空间对齐
                    out = out.view(-1, self.out_channels, self.out_height, self.out_width)
                exts.append(out)
            # 把各时间步的结果在通道维拼回 [B, N*C, H, W]
            return torch.cat(exts, 1)
        else: # mode='last'
            # 整体一次性前向：外部特征作为单个向量输入（如目标时刻的 y_ext）
            out = self.model(x)
            if self.map:
                # 同样重排成空间特征图 [B, C, H, W]
                out = out.view(-1, self.out_channels, self.out_height, self.out_width)
            return out
