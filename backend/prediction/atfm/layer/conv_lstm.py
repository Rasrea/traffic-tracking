"""
卷积 LSTM / GRU 的实现（ConvLSTM / ConvGRU）。

与标准 LSTM 用全连接层做 input-to-state、state-to-state 变换不同，这里把
这两种变换替换为 3x3 卷积（保持 H x W 空间分辨率不变），因此状态本身保留
了空间结构，适合处理时空序列（如交通流量、气象数据）的预测任务。

本文件包含：
    - ConvGate     : 单个卷积门（负责一次 conv_x + conv_h 的变换）
    - ConvLSTMCell : 带 forget/input/cell/output 四个门的一步 ConvLSTM 单元
    - ConvGRUCell  : 一步 ConvGRU 单元（update/reset + 候选隐状态）
    - ConvLSTM     : 把单元沿时间维展开成序列模块，并处理 dropout、切分等
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

from .seq_adaptor import split_cpt


class ConvGate(nn.Module):
    """卷积门单元。

    计算形式为::

        gate = nonlinear( conv_x(x) + conv_h(h) [+ peephole(c)] )

    其中 conv_x / conv_h 都是 3x3、stride=1、padding=1 的卷积，输出通道数
    固定为 lstm_channels，因此输出与输入保持相同的空间尺寸。

    注意：``peephole_conn`` 这个标志被复用作了「门类型」的开关：
        - True  -> 使用 peephole 连接，激活函数为 sigmoid（f / i / o 门）
        - False -> 不使用 peephole 连接，激活函数为 tanh（候选 cell 状态）
    这样写是为了复用同一套卷积参数构造逻辑，阅读时需留意。

    Args:
        in_channels (int): 输入 x 的通道数。
        height (int): 特征图高度（仅用于初始化 peephole 参数形状）。
        width (int): 特征图宽度（仅用于初始化 peephole 参数形状）。
        lstm_channels (int): 隐藏状态通道数，即门的输出通道数。
        peephole_conn (bool): 是否引入 peephole 连接（cell state -> gate）。
    """

    def __init__(self, in_channels, height, width, lstm_channels=16, peephole_conn=True):
        super().__init__()
        self.in_channels = in_channels
        self.height = height
        self.width = width
        self.lstm_channels = lstm_channels
        self.peephole_conn = peephole_conn

        # 输入到状态的卷积变换，以及隐藏状态到状态的卷积变换
        self.conv_x = self._conv_layer(in_channels)
        self.conv_h = self._conv_layer(lstm_channels)

        if peephole_conn:
            # peephole 
            # (逐通道、逐位置)的仿射变换把 cell state 送入门
            self.w = nn.Parameter(torch.Tensor(lstm_channels, height, width))
            self.b = nn.Parameter(torch.Tensor(lstm_channels, 1, 1))
            nn.init.kaiming_normal_(self.w.data, a=0, mode='fan_in')

    def _linear(self, x):
        """peephole 的逐元素线性变换：x * w + b（broadcast 到 N 维）。"""
        return x * self.w + self.b

    def _conv_layer(self, in_channels):
        # 3x3 卷积，stride=1，padding=1：不改变空间尺寸；bias=True 相当于各门的偏置
        return nn.Conv2d(in_channels, self.lstm_channels, 3, 1, 1, bias=True) # has bias

    def forward(self, input, state):
        """前向计算一个门。

        Args:
            input: 当前时刻的外界输入，形状 (N, in_channels, H, W)。
            state: ``(hidden_state, cell_state)`` 二元组，均为 (N, lstm_channels, H, W)。

        Returns:
            门的输出，形状 (N, lstm_channels, H, W)。
        """
        hidden_state, cell_state = state
        convx = self.conv_x(input)          # x -> 状态
        convh = self.conv_h(hidden_state)   # h -> 状态
        if self.peephole_conn:
            # 有 peephole：f / i / o 门，使用 sigmoid 输出 (0, 1) 的权重
            conv = convx + convh + self._linear(cell_state)
            return torch.sigmoid(conv)
        else:
            # 无 peephole：候选 cell 状态，使用 tanh 输出 (-1, 1)
            conv = convx + convh
            return torch.tanh(conv)


class ConvLSTMCell(nn.Module):
    """单步 ConvLSTM 单元。

    计算过程（* 表示逐元素乘）::

        f_t = sigmoid(conv_x(x_t) + conv_h(h_{t-1}) + peephole(c_{t-1}))
        i_t = sigmoid(conv_x(x_t) + conv_h(h_{t-1}) + peephole(c_{t-1}))
        c_t = f_t * c_{t-1} + i_t * tanh(conv_x(x_t) + conv_h(h_{t-1}))
        o_t = sigmoid(conv_x(x_t) + conv_h(h_{t-1}) + peephole(c_t))
        h_t = o_t * tanh(c_t)

    Args:
        in_channels (int): 输入通道数。
        height (int): 特征图高度。
        width (int): 特征图宽度。
        lstm_channels (int): 隐藏状态通道数。
    """

    def __init__(self, in_channels, height, width, lstm_channels=16):
        super().__init__()
        self.in_channels = in_channels
        self.height = height
        self.width = width
        self.lstm_channels = lstm_channels

        # 四个门：遗忘门、输入门、候选 cell 状态、输出门
        self.f_gate = ConvGate(in_channels, height, width, lstm_channels)
        self.i_gate = ConvGate(in_channels, height, width, lstm_channels)
        # c_gate 命名容易误解：它实际是「候选记忆」的卷积计算（激活为 tanh），
        # 只是形式上与门相同，所以复用了 ConvGate，并关闭 peephole。
        self.c_gate = ConvGate(in_channels, height, width, lstm_channels, False)
        self.o_gate = ConvGate(in_channels, height, width, lstm_channels)

    def forward(self, input, state):
        """单步前向。

        Args:
            input: 当前时刻输入，形状 (N, in_channels, H, W)。
            state: (h_{t-1}, c_{t-1})，形状均为 (N, lstm_channels, H, W)。

        Returns:
            (h_t, c_t)，形状均为 (N, lstm_channels, H, W)。
        """
        hidden_pre, cell_pre = state
        f = self.f_gate(input, state)   # 遗忘门
        i = self.i_gate(input, state)   # 输入门
        # 新 cell 状态 = 旧状态按遗忘门衰减 + 候选状态按输入门写入
        cell_cur = f * cell_pre + i * self.c_gate(input, state)
        # 输出门使用更新后的 cell 状态（peephole），再与 tanh(c_t) 相乘得到隐状态
        o = self.o_gate(input, (hidden_pre, cell_cur))
        hidden_cur = o * torch.tanh(cell_cur)

        return hidden_cur, cell_cur


class ConvGRUCell(nn.Module):
    """单步 ConvGRU 单元。

    与 ConvLSTM 相比少了一个 cell state，只有隐状态 h；计算过程::

        z_t = sigmoid(conv([h_{t-1}, x_t]))          # 更新门
        r_t = sigmoid(conv([h_{t-1}, x_t]))          # 重置门
        h_hat = tanh(conv([r_t * h_{t-1}, x_t]))     # 候选隐状态
        h_t = (1 - z_t) * h_{t-1} + z_t * h_hat      # 线性插值更新

    Args:
        in_channels (int): 输入通道数。
        height (int): 特征图高度。
        width (int): 特征图宽度。
        lstm_channels (int): 隐藏状态通道数。
    """

    def __init__(self, in_channels, height, width, lstm_channels=16):
        super().__init__()

        self.in_channels = in_channels
        self.height = height
        self.width = width
        self.lstm_channels = lstm_channels

        # 三个卷积分别用于更新门 z、重置门 r、候选隐状态 h_hat；
        # 输入都是 [hidden, input] 拼接后的 in_channels + lstm_channels 个通道
        self.z_conv = self._conv_layer(in_channels+lstm_channels)
        self.r_conv = self._conv_layer(in_channels+lstm_channels)
        self.h_conv = self._conv_layer(in_channels+lstm_channels)

    def _conv_layer(self, in_channels):
        # 3x3 卷积，stride=1，padding=1：保持空间尺寸不变
        return nn.Conv2d(in_channels, self.lstm_channels, 3, 1, 1, bias=True) # has bias

    def forward(self, input, state):
        """单步前向。

        Args:
            input: 当前时刻输入，形状 (N, in_channels, H, W)。
            state: 上一时刻隐状态 h_{t-1}，形状 (N, lstm_channels, H, W)。

        Returns:
            当前隐状态 h_t，形状 (N, lstm_channels, H, W)。
        """
        hidden_pre = state
        # 沿通道维拼接 [h_{t-1}, x_t]
        mix_input = torch.cat([hidden_pre, input], dim=1)
        z_t = torch.sigmoid(self.z_conv(mix_input))  # 更新门
        r_t = torch.sigmoid(self.r_conv(mix_input))  # 重置门
        # 用重置门抑制上一时刻的部分信息，再与当前输入拼接计算候选隐状态
        mix_input = torch.cat([r_t * hidden_pre, input], dim=1)
        h_t_hat = torch.tanh(self.h_conv(mix_input)) # 候选隐状态
        # 更新门在新旧隐状态之间做逐元素线性插值
        h_t = (1 - z_t) * hidden_pre + z_t * h_t_hat
        return h_t

class ConvLSTM(nn.Module):
    """在时间维上展开的 ConvLSTM / ConvGRU 模块。

    输入 ``inputs`` 的通道维被视为若干帧沿通道拼接而成（每帧 ``in_channels``
    个通道），模块按帧逐个送入单元；默认只返回最后一帧的输出，
    也可通过 ``all_hidden`` 返回全部时刻拼接后的结果。

    Args:
        in_channels (int): 单个时间步输入的通道数。
        height (int): 特征图高度。
        width (int): 特征图宽度。
        lstm_channels (int): 隐藏状态通道数。
        all_hidden (bool): 为 True 时返回所有时间步的隐状态（按时间顺序拼接）；
            为 False 时仅返回最后一步（反向遍历后即最早输入对应时刻）的结果。
        mode (str): 'merge' 表示把整个输入作为一个序列处理；
            'cpt' 表示先用 ``cpt`` 把输入切分成多个子序列，分别过 LSTM 后拼接。
        cpt (list|None): mode='cpt' 时使用的切分点，含义见 ``split_cpt``。
        dropout_rate (float): 输入上的 Dropout2d 概率，<=0 表示不启用。
        last_conv (bool): 是否在每步 LSTM 输出后接一个 3x3 卷积，把
            ``lstm_channels`` 映射为 ``conv_channels``。
        conv_channels (int|None): last_conv=True 时的输出通道数。
        gru (bool): True 使用 ConvGRUCell，否则使用 ConvLSTMCell。
    """

    def __init__(self, in_channels, height, width, lstm_channels=16, all_hidden=False,
                 mode='merge', cpt=None, dropout_rate=0.5, last_conv=False, 
                 conv_channels=None, gru=False):
        super().__init__()

        self.in_channels = in_channels
        self.height = height
        self.width = width 
        self.lstm_channels = lstm_channels 
        self.all_hidden = all_hidden
        self.mode = mode
        self.cpt = cpt
        self.dropout_rate = dropout_rate
        self.last_conv = last_conv
        self.conv_channels = conv_channels
        self.gru = gru

        # 根据 gru 开关选择单元类型
        if gru:
            self._lstm_cell = ConvGRUCell(in_channels, height, width, lstm_channels)
        else:
            self._lstm_cell = ConvLSTMCell(in_channels, height, width, lstm_channels)

        # 可选的输出卷积：调整每步输出的通道数
        if last_conv:
            if self.conv_channels is None:
                 raise ValueError('Parameter Out Channel is needed to enable last_conv')
   
            self._conv_layer = nn.Conv2d(lstm_channels, conv_channels, 3, 1, 1, bias=True)

        # 只在 drop_rate > 0 时才创建，避免不必要的模块
        if dropout_rate > 0:
            self._dropout_layer = nn.Dropout2d(dropout_rate)

    def lstm_layer(self, inputs):
        """把 inputs 按 in_channels 沿时间维切分并顺序送入单元。

        Args:
            inputs: 形状 (N, T * in_channels, H, W) 的时序特征。

        Returns:
            若 all_hidden=False，返回最后一步（反向遍历后的最后一步，
            即序列中最早那一帧）的隐状态；
            若 all_hidden=True，返回所有时间步按时间顺序拼接的结果，
            通道数为 T * lstm_channels（或 T * conv_channels，若 last_conv）。
        """
        n_in, c_in, h_in, w_in = inputs.size()
        # 初始状态与输入使用相同设备和数据类型。
        if self.gru:
            state = inputs.new_zeros(n_in, self.lstm_channels, h_in, w_in)
        else:
            # LSTM 状态为 (hidden, cell) 二元组，GRU 只有隐状态
            state = (inputs.new_zeros(n_in, self.lstm_channels, h_in, w_in),
                     inputs.new_zeros(n_in, self.lstm_channels, h_in, w_in))
        # 沿通道维按 in_channels 切分成 T 个时间步的输入
        seq = torch.split(inputs, self.in_channels, dim=1)
        hiddent_list = []
        for idx, input in enumerate(seq[::-1]): # using reverse order
            # 注意：这里按「逆序」遍历时间步，最后一步对应输入序列中最靠前的帧
            state = self._lstm_cell(input, state)
            if self.gru:
                hidden = state
            else:
                hidden = state[0]

            # 可选的输出卷积，改变每步输出的通道数
            if self.last_conv:
                if self.conv_channels is None:
                    raise ValueError('Parameter Out Channel is needed to enable last_conv')
                hidden = self._conv_layer(hidden)

            hiddent_list.append(hidden)
        
        if not self.all_hidden:
            # 只返回最后一步（逆序遍历的终点）
            return hiddent_list[-1]
        else:
            # 逆序收集后需要翻回时间正序，再沿通道维拼接
            hiddent_list.reverse()
            return torch.cat(hiddent_list, 1)

    def forward(self, inputs):
        """模块前向。

        Args:
            inputs: 形状 (N, T * in_channels, H, W) 的输入序列。
        """
        # 先做空间 Dropout（Dropout2d 按通道整张特征图丢弃），再进入 LSTM
        if self.dropout_rate > 0:
            inputs = self._dropout_layer(inputs)
        if self.mode == 'merge':
            # 整个输入作为一条序列
            output = self.lstm_layer(inputs)
            return output
        elif self.mode == 'cpt':
            # 按 cpt 切分成多条子序列，分别过 LSTM 后沿通道维拼接
            if self.cpt is None:
                raise ValueError('Parameter \'cpt\' is required in mode \'cpt\' of ConvLSTM')
            cpt_seq = split_cpt(inputs, self.cpt)
            output_list = [
                self.lstm_layer(input_) for input_ in cpt_seq
            ] 
            output = torch.cat(output_list, 1)
            return output
        else:
            raise('Invalid LSTM mode: '+self.mode)
