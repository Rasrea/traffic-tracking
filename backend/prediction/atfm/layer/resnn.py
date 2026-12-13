import torch
import torch.nn as nn


class ResUnit(nn.Module):
    """残差单元（Residual Unit）。

    由两个 "BN → 激活 → 3×3 卷积" 的堆叠组成，
    并将输入通过恒等短接（identity shortcut）加到输出上：

        out = Conv(Act(BN(Conv(Act(BN(x)))))) + x

    由于卷积使用 same padding（stride=1, padding=1），
    输入与输出空间尺寸、通道数均保持不变，因此可以直接相加。

    Args:
        filters: 输入/输出通道数（残差单元内通道数不变）。
        bnmode:  是否使用 BatchNorm。关闭时结构退化为 "Act → Conv"。
    """

    def __init__(self, filters, bnmode=True):
        super().__init__()
        self.filters = filters
        self.bnmode = bnmode

        # 两个串联的 BN-Act-Conv 子层，第二个子层的输出与输入相加
        self.layer1 = self._bn_relu_conv()
        self.layer2 = self._bn_relu_conv()

    def _conv_layer(self):
        """构造一个 3×3、stride=1、padding=1 的卷积（保持特征图尺寸不变）。"""
        return nn.Conv2d(self.filters, self.filters, 3, 1, 1)

    def _bn_relu_conv(self):
        """构造单个 BN → 激活 → Conv 子层。

        注意：原实现使用 ReLU，现改为 SELU（自归一化激活函数），
        以便在较深的残差网络中保持激活值分布稳定。
        """
        layers = []
        if self.bnmode:
            layers.append(nn.BatchNorm2d(self.filters))
        # layers.append(nn.ReLU(inplace=True))
        layers.append(nn.SELU(inplace=True))
        layers.append(self._conv_layer())
        return nn.Sequential(*layers)

    def forward(self, x):
        """残差前向：两层变换结果加上输入本身（恒等短接）。"""
        residual = self.layer1(x)
        residual = self.layer2(residual)
        out = residual + x
        return out


class ResNN(nn.Module):
    """残差卷积网络（Residual Neural Network）。

    对输入特征图（通常是多段时间序列在通道维拼接而成）按时间步/通道做切分，
    每一段单独通过一个残差卷积子网络提取特征，最后再在通道维拼接。

    切分模式（splitmode）说明：
        'split'         : 按时间步均匀切分。序列共分 len_seq 段，
                          每段通道数 = in_channels / len_seq。
                          （spn.py 中 len_seq 通常等于 len_local + len_global）
        'split-chans'   : 在 'split' 基础上把通道数再细分（每段通道数减半，
                          分段数加倍），即按通道维度更细粒度地切分。
        'concat'        : 不切分，整个输入作为一个整体送入单个残差块。
        'cpt'           : 按 cut point（cpt）切分，各段包含的时间步数可以不同，
                          用于局部（close）与全局（period+trend）时间跨度不一致的场景。
                          每段通道数 = cpt[i] * (in_channels / sum(cpt))。
        'cpt-sameoutput': 与 'cpt' 类似，但每段残差块输出固定为 2 个通道
                          （流入 + 流出），便于各段直接得到预测。

    Args:
        in_channels:   输入通道总数。
        out_channels:  输出通道总数。
        inter_channels: 残差块内部中间特征通道数（瓶颈/扩展层）。
        repetation:   每个残差块内 ResUnit 的重复次数。
        bnmode:       残差单元内是否使用 BatchNorm。
        splitmode:    切分模式，见上。
        cpt:          cut point 列表，各段所占的时间步数（'cpt' 系列模式使用）。
    """

    def __init__(self, in_channels, out_channels, inter_channels, repetation=1, bnmode=True, splitmode='split', cpt=None):
        super().__init__()
        self.in_channels = in_channels
        self.out_channels = out_channels
        self.inter_channels = inter_channels
        self.repetation = repetation
        self.bnmode = bnmode

        # inlist 记录每一段在通道维上的长度（用于 forward 中的 torch.split）
        # resblocks 保存每一段对应的残差子网络
        self.inlist = []
        self.resblocks = nn.ModuleList()
        if splitmode == 'split':
            # 按时间步均匀切分：总段数 = sum(cpt)，每段通道数等分
            seq_num = sum(cpt)
            inscale = int(in_channels) // seq_num
            outscale = int(out_channels) // seq_num
            # 所有段共享同一个残差块结构（这里同一实例被重复 append，
            # 即各段实际共享权重，等价于逐通道的同一卷积）
            resblock = self.residual_block(inscale, outscale)
            for i in range(seq_num):
                self.inlist.append(inscale)
                self.resblocks.append(resblock)
        elif splitmode == 'split-chans':
            # 在时间步切分的基础上再按通道细分：段数翻倍，每段通道数减半
            seq_num = sum(cpt) * 2
            inscale = int(in_channels) // seq_num
            outscale = int(out_channels) // seq_num
            resblock = self.residual_block(inscale, outscale)
            for i in range(seq_num):
                self.inlist.append(inscale)
                self.resblocks.append(resblock)
        elif splitmode == 'concat':
            # 不切分：整个输入作为一段，输出通道数即 out_channels
            self.inlist.append(in_channels)
            self.resblocks.append(self.residual_block(in_channels, out_channels))
        elif splitmode == 'cpt':
            # 按 cut point 切分：各段长度不同，通道数按各自占比分配
            seq_num = sum(cpt)
            inscale = int(in_channels) // seq_num
            outscale = int(out_channels) // seq_num
            for i in cpt:
                if i > 0:  # 跳过空段（cpt 中可能有 0）
                    self.inlist.append(i * inscale)
                    self.resblocks.append(self.residual_block(i * inscale, i * outscale))
        elif splitmode == 'cpt-sameoutput':
            # 按 cut point 切分，但每段输出统一为 2 通道（流入 + 流出）
            seq_num = sum(cpt)
            inscale = int(in_channels) // seq_num
            for i in cpt:
                if i > 0:
                    self.inlist.append(i * inscale)
                    self.resblocks.append(self.residual_block(i * inscale, 2))
        else:
            raise ValueError('Invalid ResNN split mode')


    def residual_block(self, in_channels, out_channels):
        """构造单个残差子网络：降维/升维卷积 → 若干 ResUnit → 激活 → 输出卷积。

        结构为：
            Conv(in_channels → inter_channels)
            → [ResUnit(inter_channels)] × repetation
            → SELU
            → Conv(inter_channels → out_channels)
        """
        layers = []
        # 入口卷积：把该段输入映射到统一的中间通道数 inter_channels
        layers.append(nn.Conv2d(in_channels, self.inter_channels, 3, 1, 1))
        # 重复堆叠残差单元，加深网络以提取更丰富的时空特征
        for _ in range(self.repetation):
            layers.append(ResUnit(self.inter_channels, self.bnmode))
        # layers.append(nn.ReLU(inplace=True))
        layers.append(nn.SELU(inplace=True))
        # 出口卷积：把中间特征映射回该段期望的输出通道数
        layers.append(nn.Conv2d(self.inter_channels, out_channels, 3, 1, 1))
        return nn.Sequential(*layers)

    def forward(self, x):
        """按通道维切分输入，各段分别过残差块后再拼接输出。

        Args:
            x: 输入特征图 [B, in_channels, H, W]

        Returns:
            输出特征图 [B, out_channels, H, W]
        """
        # 按预先计算的各段通道数在通道维（dim=1）切分输入
        inputs = torch.split(x, split_size_or_sections=self.inlist, dim=1)
        # 校验切分段数与残差块数量一致，防止配置错误
        if len(inputs) != len(self.resblocks):
            raise ValueError('Input length and network in_channels are inconsistent')

        # 每一段独立通过对应的残差子网络
        outputs = []
        for i in range(len(inputs)):
            outputs.append(self.resblocks[i](inputs[i]))

        # 在通道维重新拼接各段输出
        return torch.cat(outputs, dim=1)
