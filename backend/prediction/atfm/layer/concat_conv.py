import torch
import torch.nn as nn


class ConcatConv(nn.Module):
    """
    拼接卷积层（Concatenate + Convolution）。

    将两路特征 x、y 沿通道维（dim=1）拼接后送入卷积层，实现两路信息融合。
    支持两种使用方式：
    1. seq_len=None：整体拼接后做一次卷积，输出通道为 out_channels；
    2. seq_len 不为 None：把时间维展开到通道维的特征（通道数 = 每帧通道数 × seq_len）
       按帧拆开，逐帧分别拼接、卷积，最后再把各帧结果按通道维拼回，
       即每帧使用一个独立的卷积子模块（子模块不共享参数）。
    """

    def __init__(self, in_channels1, in_channels2, out_channels, inter_channels,
                 relu_conv=False, seq_len=None):
        """
        :param in_channels1: 输入 x 的通道数（若给定 seq_len，则为展平后的总通道数）
        :param in_channels2: 输入 y 的通道数（若给定 seq_len，则为展平后的总通道数）
        :param out_channels:  输出通道数（若给定 seq_len，则为展平后的总通道数）
        :param inter_channels: 中间层通道数，仅在 relu_conv=True 的两层卷积结构中使用
        :param relu_conv: True 时使用 "Conv -> SELU -> Conv" 两层结构，
                          False 时只使用单层 Conv
        :param seq_len: 时间步长；不为 None 时按帧拆分、逐帧卷积
        """
        super().__init__()
        # 记录原始（展平后的）输入/输出通道参数
        self.in_channels1 = in_channels1
        self.in_channels2 = in_channels2
        # 两路特征拼接后的总输入通道数
        self.in_channels = in_channels1 + in_channels2
        self.out_channels = out_channels
        self.inter_channels = inter_channels
        self.relu_conv = relu_conv
        self.seq_len = seq_len

        if seq_len is not None:
            # 展开到通道维之后，需要除以时间步长，得到"每帧"的实际通道数
            self.in_channels //= seq_len
            self.out_channels //= (seq_len)

            # 每个时间步对应一个独立的卷积子模块（参数不共享）
            self.model = nn.ModuleList()
            for _ in range(self.seq_len):
                self.model.append(self._layer())
        else:
            # 不分帧时只有一个卷积子模块
            self.model = self._layer()

    def _conv_layer(self, in_channels, out_channels):
        """构造 3x3 卷积，stride=1、padding=1，保证空间尺寸（H, W）不变。"""
        return nn.Conv2d(in_channels, out_channels, 3, 1, 1)

    def _layer(self):
        """
        根据 relu_conv 构造卷积子模块：
        - relu_conv=False：单层卷积；
        - relu_conv=True ：Conv(in -> inter) -> SELU -> Conv(inter -> out)。
        """
        if not self.relu_conv:
            return self._conv_layer(self.in_channels, self.out_channels)
        else:
            # 第一层卷积：把拼接后的通道压缩/映射到中间通道数
            conv1 = self._conv_layer(self.in_channels, self.inter_channels)
            # relu = nn.ReLU(inplace=True)
            # 使用 SELU 作为非线性激活（自归一化特性，inplace 以节省显存）
            selu = nn.SELU(inplace=True)
            # 第二层卷积：从中间通道数映射回目标输出通道数
            conv2 = self._conv_layer(self.inter_channels, self.out_channels)
            # return nn.Sequential(conv1, relu, conv2)
            return nn.Sequential(conv1, selu, conv2)

    def forward(self, x, y):
        """
        :param x: 特征张量 1，形状 (B, in_channels1, H, W)
        :param y: 特征张量 2，形状 (B, in_channels2, H, W)
        :return:  拼接卷积后的特征，形状 (B, out_channels, H, W)
        """
        if self.seq_len is not None:
            # 按"每帧通道数"沿通道维把两路特征各切成 seq_len 份
            x_splited_list = torch.split(x, self.in_channels1 // self.seq_len, dim=1)
            y_splited_list = torch.split(y, self.in_channels2 // self.seq_len, dim=1)

            outlist = []
            for i in range(self.seq_len):
                # 逐帧拼接两路特征，并用该帧对应的子模块做卷积
                input = torch.cat([x_splited_list[i], y_splited_list[i]], dim=1)
                outlist.append(self.model[i](input))
            # 把各帧的输出按通道维拼回完整的输出张量
            return torch.cat(outlist, dim=1)
        else:
            # 不分帧：直接沿通道维拼接后做一次卷积
            input = torch.cat([x, y], dim=1)
            return self.model(input)
